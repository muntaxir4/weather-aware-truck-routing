"""Uniform JSON errors: every failure returns {"error": {"code", "message", "details"?}}."""

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from ..providers.base import ProviderError


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, ProviderError):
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
                "message": _first_message(response.data) or "Please check the request.",
                "details": response.data,
            }
        }
    else:
        data = response.data
        detail = data.get("detail", "Request failed.") if isinstance(data, dict) else data
        response.data = {"error": {"code": "error", "message": str(detail)}}
    return response


def _first_message(data: Any) -> str | None:
    """The first human-readable validation message, for a one-line toast."""
    if isinstance(data, str):
        return data
    if isinstance(data, list):
        for item in data:
            if (msg := _first_message(item)) is not None:
                return msg
    if isinstance(data, dict):
        for value in data.values():
            if (msg := _first_message(value)) is not None:
                return msg
    return None
