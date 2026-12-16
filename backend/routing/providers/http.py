from functools import cache

import httpx


@cache
def http_client() -> httpx.Client:
    """One pooled client per process, shared by the provider adapters (thread-safe)."""
    return httpx.Client(
        timeout=httpx.Timeout(20.0, connect=5.0),
        transport=httpx.HTTPTransport(retries=2),
        headers={"User-Agent": "weather-aware-truck-routing/1.0"},
    )
