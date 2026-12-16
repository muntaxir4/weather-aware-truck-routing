from .base import *  # noqa: F403

DEBUG = False
ALLOWED_HOSTS = ["testserver"]
TOMTOM_API_KEY = "test-key"
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
