from slowapi import Limiter
from slowapi.util import get_remote_address

# Global limiter instance — imported by main.py (to register the error handler)
# and by any router that needs per-route limits
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
