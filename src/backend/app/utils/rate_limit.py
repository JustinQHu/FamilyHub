"""Rate limiting utilities for API endpoints."""

from slowapi import Limiter
from slowapi.util import get_remote_address

# Create a limiter instance
limiter = Limiter(key_func=get_remote_address)

# Common rate limit strategies
RATE_LIMITS = {
    "auth_request_link": "1/minute",  # 1 request per minute per IP
    "auth_confirm_link": "5/minute",  # 5 attempts per minute per IP
    "auth_logout": "10/minute",       # 10 per minute
    "account_create_family": "10/hour",  # 10 families per hour per user
    "account_invite": "20/hour",      # 20 invites per hour per user
    "planner_update": "30/minute",    # 30 updates per minute per family
}
