"""Rate limiting for credential endpoints (slowapi).

Limits are keyed by client IP. They can be disabled with
RATE_LIMIT_ENABLED=false (the test suite does this in conftest.py).
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    enabled=settings.RATE_LIMIT_ENABLED,
)
