"""
Rate limiter configuration using slowapi.
"""
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Initialize limiter with remote address key function
limiter = Limiter(key_func=get_remote_address)
