from slowapi import Limiter
from slowapi.util import get_remote_address

# Shared Limiter instance -- imported by main.py (to register app.state.limiter
# + the RateLimitExceeded handler) and by the routers that apply @limiter.limit.
# In-memory storage (slowapi's default): fine for a single-process local/
# Docker-compose deployment, not a multi-instance one -- Redis-backed storage
# would be the next step if this ever needs to scale out.
limiter = Limiter(key_func=get_remote_address)
