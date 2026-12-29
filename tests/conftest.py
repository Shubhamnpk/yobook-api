"""Keep independent tests from consuming one another's Flask request quota."""
import pytest

from api import RATE_LIMIT_BUCKETS


@pytest.fixture(autouse=True)
def reset_rate_limit_buckets():
    RATE_LIMIT_BUCKETS.clear()
    yield
    RATE_LIMIT_BUCKETS.clear()
