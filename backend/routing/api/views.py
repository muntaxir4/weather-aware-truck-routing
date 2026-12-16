from django.conf import settings
from django.core.cache import cache
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ..domain.types import LatLon
from ..providers.open_meteo import OpenMeteoClient
from ..providers.tomtom import TomTomClient
from ..services.corridor_forecast import corridor_forecast
from ..services.plan_trip import TripRequest, plan_trip
from .serializers import (
    CorridorForecastSerializer,
    CorridorRequestSerializer,
    GeocodeQuerySerializer,
    PlaceSerializer,
    TripPlanRequestSerializer,
    TripPlanSerializer,
)

GEOCODE_CACHE_TTL_S = 24 * 60 * 60


def tomtom() -> TomTomClient:
    return TomTomClient(settings.TOMTOM_API_KEY)


class HealthView(APIView):
    @extend_schema(responses=inline_serializer("Health", {"status": serializers.CharField()}))
    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})


class GeocodeView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter("q", str, description="Place or address, 2+ characters")],
        responses=PlaceSerializer(many=True),
    )
    def get(self, request: Request) -> Response:
        query = GeocodeQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        text = query.validated_data["q"]

        key = f"geocode:{text.lower()}"
        places = cache.get(key)
        if places is None:
            places = PlaceSerializer(tomtom().search(text), many=True).data
            cache.set(key, places, timeout=GEOCODE_CACHE_TTL_S)
        return Response(places)


class TripPlanView(APIView):
    @extend_schema(request=TripPlanRequestSerializer, responses=TripPlanSerializer)
    def post(self, request: Request) -> Response:
        body = TripPlanRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data

        plan = plan_trip(
            TripRequest(
                origin=LatLon(data["origin"]["lat"], data["origin"]["lon"]),
                destination=LatLon(data["destination"]["lat"], data["destination"]["lon"]),
                departure_utc=data["departure_at"],
                load_lb=data["load_lb"],
                interval_mi=data["interval_mi"],
            ),
            routing=tomtom(),
            weather=OpenMeteoClient(),
        )
        return Response(TripPlanSerializer(plan).data)


class CorridorForecastView(APIView):
    @extend_schema(request=CorridorRequestSerializer, responses=CorridorForecastSerializer)
    def post(self, request: Request) -> Response:
        body = CorridorRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        forecast = corridor_forecast(
            data["lines"], data["departure_at"], data["load_lb"], weather=OpenMeteoClient()
        )
        return Response(CorridorForecastSerializer(forecast).data)
