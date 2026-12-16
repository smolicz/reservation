import pytest
from django.conf import settings
from django.core.cache import caches


@pytest.fixture(autouse=True)
def _clear_cache():
    for alias in settings.CACHES:  # the rate limits' own one too (Ruling 1242)
        caches[alias].clear()
    yield
    for alias in settings.CACHES:
        caches[alias].clear()
