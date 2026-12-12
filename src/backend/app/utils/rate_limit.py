"""Rate limiting utilities for API endpoints."""

from slowapi import Limiter
from slowapi.util import get_remote_address

# Create a limiter instance
limiter = Limiter(key_func=get_remote_address)

# Common rate limit strategies
RATE_LIMITS = {
    "auth_start": "5/minute",         # code requests per IP
    "auth_complete": "10/minute",     # sign-in attempts per IP
    "auth_logout": "10/minute",       # 10 per minute
    "account_create_family": "10/hour",  # 10 families per hour per user
    "account_invite": "20/hour",      # 20 invites per hour per user
    "planner_update": "30/minute",    # 30 updates per minute per family
}
