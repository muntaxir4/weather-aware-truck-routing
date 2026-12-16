"""Uniform JSON errors: every failure returns {"error": {"code", "message", "details"?}}."""

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class UpstreamServiceError(Exception):
    """An external provider (routing, geocoding, weather) failed or returned nothing usable."""

    def __init__(self, message: str, *, code: str = "upstream_error", http_status: int = 502):
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, UpstreamServiceError):
        return Response(
            {"error": {"code": exc.code, "message": exc.message}}, status=exc.http_status
        )

    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    if response.status_code == status.HTTP_400_BAD_REQUEST:
        response.data = {
            "error": {
                "code": "invalid_request",
                "message": "Please check the highlighted fields.",
                "details": response.data,
            }
        }
    else:
        detail = (
            response.data.get("detail", "Request failed.")
            if isinstance(response.data, dict)
            else response.data
        )
        response.data = {"error": {"code": "error", "message": str(detail)}}
    return response
