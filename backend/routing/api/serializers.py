"""Request validation and response shapes. Response serializers read straight from the
service's dataclasses, so the OpenAPI schema and the JSON can't drift apart."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from ..domain.geo import haversine_mi
from ..domain.types import LatLon, RiskLevel

MAX_LOAD_LB = 80_000
INTERVAL_CHOICES = (10, 25, 50)
DEPARTURE_PAST_GRACE = timedelta(hours=1)
DEPARTURE_MAX_AHEAD = timedelta(days=7)
RISK_LEVEL_NAMES = [level.name for level in RiskLevel]


# --- requests ------------------------------------------------------------------------


class PointInSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    label = serializers.CharField(required=False, allow_blank=True, max_length=200)


class TripPlanRequestSerializer(serializers.Serializer):
    origin = PointInSerializer()
    destination = PointInSerializer()
    departure_at = serializers.DateTimeField(
        help_text="ISO 8601 with a UTC offset. From 1 hour ago up to 7 days ahead."
    )
    load_lb = serializers.FloatField(min_value=0, max_value=MAX_LOAD_LB)
    interval_mi = serializers.ChoiceField(choices=INTERVAL_CHOICES, default=25)

    def validate_departure_at(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise serializers.ValidationError("Include a timezone offset.")
        now = datetime.now(UTC)
        if value < now - DEPARTURE_PAST_GRACE:
            raise serializers.ValidationError("Departure can't be in the past.")
        if value > now + DEPARTURE_MAX_AHEAD:
            raise serializers.ValidationError("Departure must be within the next 7 days.")
        return value.astimezone(UTC)

    def validate(self, attrs: dict) -> dict:
        o, d = attrs["origin"], attrs["destination"]
        if haversine_mi(LatLon(o["lat"], o["lon"]), LatLon(d["lat"], d["lon"])) < 1:
            raise serializers.ValidationError(
                {"destination": "Destination must be at least 1 mile from the origin."}
            )
        return attrs


class GeocodeQuerySerializer(serializers.Serializer):
    q = serializers.CharField(min_length=2, max_length=120, trim_whitespace=True)


# --- responses -----------------------------------------------------------------------


@extend_schema_field(serializers.ChoiceField(choices=RISK_LEVEL_NAMES))
class RiskLevelField(serializers.Field):
    def to_representation(self, value: RiskLevel) -> str:
        return value.name


class RoundedFloat(serializers.FloatField):
    def __init__(self, digits: int = 2, **kwargs):
        self.digits = digits
        super().__init__(**kwargs)

    def to_representation(self, value: float) -> float:
        return round(float(value), self.digits)


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField()
    lat = RoundedFloat(5, source="position.lat")
    lon = RoundedFloat(5, source="position.lon")


class WeatherSerializer(serializers.Serializer):
    wind_mph = RoundedFloat(1)
    gust_mph = RoundedFloat(1)
    rain_in_hr = RoundedFloat(3)
    snow_in_hr = RoundedFloat(2)


class CheckpointSerializer(serializers.Serializer):
    index = serializers.IntegerField(source="checkpoint.index")
    mile = RoundedFloat(1, source="checkpoint.mile")
    lat = RoundedFloat(5, source="checkpoint.position.lat")
    lon = RoundedFloat(5, source="checkpoint.position.lon")
    eta = serializers.DateTimeField(source="checkpoint.eta_utc")
    covered_mi = RoundedFloat(2, source="checkpoint.covered_mi")
    weather = WeatherSerializer()
    level = RiskLevelField(source="risk.level")
    wind_level = RiskLevelField(source="risk.wind_level")
    rain_level = RiskLevelField(source="risk.rain_level")
    snow_level = RiskLevelField(source="risk.snow_level")
    drivers = serializers.ListField(child=serializers.CharField(), source="risk.drivers")
    forecast_available = serializers.BooleanField()


class MilesByLevelSerializer(serializers.Serializer):
    LOW = RoundedFloat(1)
    MODERATE = RoundedFloat(1)
    HIGH = RoundedFloat(1)
    SEVERE = RoundedFloat(1)
    NO_TRAVEL = RoundedFloat(1)

    def to_representation(self, instance: dict[RiskLevel, float]) -> dict:
        return {level.name: round(miles, 1) for level, miles in instance.items()}


class RouteSummarySerializer(serializers.Serializer):
    miles_by_level = MilesByLevelSerializer()
    avg_risk = RoundedFloat(2)
    max_level = RiskLevelField()


class RouteSerializer(serializers.Serializer):
    label = serializers.CharField()
    rank = serializers.IntegerField()
    recommended = serializers.BooleanField()
    reasons = serializers.ListField(child=serializers.CharField())
    distance_mi = RoundedFloat(1, source="path.distance_mi")
    duration_s = serializers.IntegerField(source="path.duration_s")
    arrival_at = serializers.DateTimeField(source="arrival_utc")
    coordinates = serializers.SerializerMethodField(help_text="[lon, lat] pairs (GeoJSON order).")
    summary = RouteSummarySerializer()
    checkpoints = CheckpointSerializer(many=True)

    @extend_schema_field(
        serializers.ListField(child=serializers.ListField(child=serializers.FloatField()))
    )
    def get_coordinates(self, obj) -> list[list[float]]:
        return [[round(p.lon, 5), round(p.lat, 5)] for p in obj.map_points]


class TripPlanSerializer(serializers.Serializer):
    recommended_label = serializers.CharField()
    warnings = serializers.ListField(child=serializers.CharField())
    routes = RouteSerializer(many=True)
