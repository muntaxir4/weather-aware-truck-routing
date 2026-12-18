from datetime import UTC, datetime

import httpx
import pytest
import respx
from django.core.cache import cache

from routing.domain.types import LatLon
from routing.domain.weather import HourlyForecast
from routing.providers.base import ProviderError, TruckSpec
from routing.providers.open_meteo import URL as OPEN_METEO_URL
from routing.providers.open_meteo import OpenMeteoClient, parse_forecast, snap
from routing.providers.tomtom import TomTomClient, parse_route


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


# --- HourlyForecast ----------------------------------------------------------------

T0 = 1_800_000_000 // 3600 * 3600


def forecast() -> HourlyForecast:
    return HourlyForecast(
        times=(T0, T0 + 3600, T0 + 7200),
        wind_mph=(10, 30, 50),
        gust_mph=(20, 40, 60),
        rain_in_hr=(0, 0.2, 0.4),
        snow_in_hr=(0, 0, 0),
    )


def at(seconds: float) -> datetime:
    return datetime.fromtimestamp(T0 + seconds, tz=UTC)


def test_forecast_interpolates_between_hours() -> None:
    sample = forecast().at(at(1800))
    assert sample.wind_mph == pytest.approx(20)
    assert sample.rain_in_hr == pytest.approx(0.1)


def test_forecast_clamps_outside_range_and_reports_coverage() -> None:
    f = forecast()
    assert f.at(at(-5000)).wind_mph == 10
    assert f.at(at(99_999)).wind_mph == 50
    assert f.covers(at(3600)) and not f.covers(at(99_999))


# --- Open-Meteo --------------------------------------------------------------------


def om_item(wind: list) -> dict:
    n = len(wind)
    return {
        "hourly": {
            "time": [T0 + i * 3600 for i in range(n)],
            "wind_speed_10m": wind,
            "wind_gusts_10m": [None] * n,
            "rain": [0.1] * n,
            "showers": [0.05] * n,
            "snowfall": [0.0] * n,
        }
    }


def test_parse_forecast_sums_rain_and_showers_and_fills_inner_gaps() -> None:
    f = parse_forecast(om_item([None, 12.0, None, 20.0]))
    assert f.wind_mph == (0.0, 12.0, 12.0, 20.0)
    assert f.gust_mph == (0.0, 0.0, 0.0, 0.0)  # gusts are all null: display-only, kept
    assert f.rain_in_hr == pytest.approx((0.15, 0.15, 0.15, 0.15))


def test_parse_forecast_ends_where_rated_values_stop() -> None:
    f = parse_forecast(om_item([10.0, 12.0, None, None]))
    assert f.wind_mph == (10.0, 12.0)
    assert len(f.times) == 2
    assert not f.covers(at(2 * 3600))  # so the plan flags those checkpoints


def test_parse_forecast_without_any_rated_hour_is_an_error() -> None:
    with pytest.raises(ProviderError):
        parse_forecast(om_item([None, None]))


def test_precipitation_is_centred_on_the_hour() -> None:
    item = om_item([10.0, 10.0, 10.0])
    # 0.3 in fell in the hour ending at T0+1h, nothing before or after it.
    item["hourly"].update(rain=[0.0, 0.3, 0.0], showers=[0.0, 0.0, 0.0], snowfall=[0, 0.6, 0])
    f = parse_forecast(item)
    assert f.rain_in_hr == pytest.approx((0.15, 0.15, 0.0))
    assert f.snow_in_hr == pytest.approx((0.3, 0.3, 0.0))


@respx.mock
def test_open_meteo_dedupes_nearby_points_and_caches() -> None:
    route = respx.get(OPEN_METEO_URL).mock(
        return_value=httpx.Response(200, json=[om_item([5.0]), om_item([25.0])])
    )
    client = OpenMeteoClient(http=httpx.Client())
    a, a_nearby, b = LatLon(41.001, -87.001), LatLon(41.004, -87.003), LatLon(39.7, -104.9)
    assert snap(a) == snap(a_nearby)

    first = client.hourly([a, a_nearby, b])
    assert [f.wind_mph[0] for f in first] == [5.0, 5.0, 25.0]
    assert route.call_count == 1
    sent = route.calls[0].request.url.params
    assert len(sent["latitude"].split(",")) == 2
    assert sent["wind_speed_unit"] == "mph" and sent["precipitation_unit"] == "inch"

    client.hourly([b, a])
    assert route.call_count == 1  # both cells now come from the cache


@respx.mock
def test_open_meteo_failure_becomes_provider_error() -> None:
    respx.get(OPEN_METEO_URL).mock(return_value=httpx.Response(500))
    with pytest.raises(ProviderError):
        OpenMeteoClient(http=httpx.Client()).hourly([LatLon(1, 1)])


@respx.mock
@pytest.mark.parametrize(
    ("reason", "advice"),
    [
        ("Minutely API request limit exceeded. Please try again in one minute.", "a minute"),
        ("Hourly API request limit exceeded. Please try again in the next hour.", "this hour"),
        ("Daily API request limit exceeded. Please try again tomorrow.", "tomorrow"),
    ],
)
def test_open_meteo_rate_limit_says_when_to_retry(reason: str, advice: str) -> None:
    respx.get(OPEN_METEO_URL).mock(
        return_value=httpx.Response(429, json={"reason": reason, "error": True})
    )
    with pytest.raises(ProviderError) as caught:
        OpenMeteoClient(http=httpx.Client()).hourly([LatLon(1, 1)])
    assert caught.value.code == "weather_rate_limited"
    assert caught.value.http_status == 503
    assert advice in caught.value.message


@respx.mock
def test_open_meteo_retries_a_server_error_once(monkeypatch) -> None:
    monkeypatch.setattr("routing.providers.open_meteo.RETRY_DELAY_S", 0)
    route = respx.get(OPEN_METEO_URL).mock(
        side_effect=[httpx.Response(502), httpx.Response(200, json=om_item([5.0]))]
    )
    forecasts = OpenMeteoClient(http=httpx.Client()).hourly([LatLon(1, 1)])
    assert route.call_count == 2
    assert forecasts[0].wind_mph == (5.0,)


@respx.mock
def test_open_meteo_outage_says_temporarily_unavailable(monkeypatch) -> None:
    monkeypatch.setattr("routing.providers.open_meteo.RETRY_DELAY_S", 0)
    respx.get(OPEN_METEO_URL).mock(return_value=httpx.Response(503))
    with pytest.raises(ProviderError) as caught:
        OpenMeteoClient(http=httpx.Client()).hourly([LatLon(1, 1)])
    assert caught.value.http_status == 503
    assert "temporarily unavailable" in caught.value.message


@respx.mock
def test_tomtom_timeout_says_it_took_too_long() -> None:
    respx.get(url__startswith="https://api.tomtom.com/routing").mock(
        side_effect=httpx.ReadTimeout("slow")
    )
    with pytest.raises(ProviderError) as caught:
        TomTomClient("k", http=httpx.Client()).routes(
            [LatLon(1, 1), LatLon(2, 2)], datetime.now(UTC), TruckSpec(50_000), alternatives=2
        )
    assert "took too long" in caught.value.message


# --- TomTom ------------------------------------------------------------------------


def tomtom_route(length_m: float = 160_934.4, seconds: float = 7200) -> dict:
    return {
        "summary": {"lengthInMeters": length_m, "travelTimeInSeconds": seconds},
        "legs": [
            {"points": [{"latitude": 0, "longitude": 0}, {"latitude": 0, "longitude": 0.7}]},
            {"points": [{"latitude": 0, "longitude": 0.7}, {"latitude": 0, "longitude": 1.45}]},
        ],
        "guidance": {
            "instructions": [
                {"routeOffsetInMeters": 0, "travelTimeInSeconds": 0},
                {"routeOffsetInMeters": 80_467.2, "travelTimeInSeconds": 2400},
                {"routeOffsetInMeters": 80_467.2, "travelTimeInSeconds": 2400},
                {"routeOffsetInMeters": length_m, "travelTimeInSeconds": seconds},
            ]
        },
    }


def test_parse_route_joins_legs_and_builds_time_profile() -> None:
    path = parse_route(tomtom_route())
    assert len(path.points) == 3  # shared leg join point appears once
    assert path.distance_mi == pytest.approx(100)
    assert path.time_profile == (
        (0.0, 0.0),
        (pytest.approx(50), 2400.0),
        (pytest.approx(100), 7200.0),
    )


def test_parse_route_without_guidance_falls_back_to_constant_speed() -> None:
    raw = tomtom_route()
    raw.pop("guidance")
    path = parse_route(raw)
    assert path.time_profile == ((0.0, 0.0), (pytest.approx(100), 7200.0))


@respx.mock
def test_tomtom_routes_sends_truck_parameters() -> None:
    call = respx.get(url__regex=r"https://api\.tomtom\.com/routing/1/calculateRoute/.*").mock(
        return_value=httpx.Response(200, json={"routes": [tomtom_route(), tomtom_route()]})
    )
    client = TomTomClient("k", http=httpx.Client())
    routes = client.routes(
        [LatLon(41.88, -87.63), LatLon(39.74, -104.99)],
        datetime(2030, 1, 1, 12, tzinfo=UTC),
        TruckSpec(gross_weight_lb=75_000),
        alternatives=2,
    )
    assert len(routes) == 2
    params = call.calls[0].request.url.params
    assert params["travelMode"] == "truck"
    assert params["vehicleWeight"] == str(round(75_000 / 2.20462))
    assert params["maxAlternatives"] == "2"
    assert params["departAt"] == "2030-01-01T12:00:00Z"
    assert "41.880000,-87.630000:39.740000,-104.990000" in str(call.calls[0].request.url)


@respx.mock
def test_tomtom_no_route_maps_to_422() -> None:
    respx.get(url__regex=r".*calculateRoute.*").mock(
        return_value=httpx.Response(
            400, json={"detailedError": {"code": "NO_ROUTE_FOUND", "message": "NO_ROUTE_FOUND"}}
        )
    )
    with pytest.raises(ProviderError) as err:
        TomTomClient("k", http=httpx.Client()).routes(
            [LatLon(0, 0), LatLon(1, 1)], datetime.now(UTC), TruckSpec(40_000), 2
        )
    assert err.value.http_status == 422 and err.value.code == "no_route"


@respx.mock
def test_tomtom_search_labels_cities_and_addresses() -> None:
    respx.get(url__regex=r".*/search/2/search/.*").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "type": "Geography",
                        "address": {"municipality": "Denver", "countrySubdivision": "CO"},
                        "position": {"lat": 39.74, "lon": -104.99},
                    },
                    {
                        "type": "Point Address",
                        "address": {"freeformAddress": "1 Main St, Dallas, TX 75201"},
                        "position": {"lat": 32.78, "lon": -96.8},
                    },
                ]
            },
        )
    )
    places = TomTomClient("k", http=httpx.Client()).search("den")
    assert [p.label for p in places] == ["Denver, CO", "1 Main St, Dallas, TX 75201"]


def test_missing_api_key_is_a_clear_error() -> None:
    with pytest.raises(ProviderError) as err:
        TomTomClient("")
    assert err.value.code == "not_configured"
