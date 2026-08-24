from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from app.services.cache import redis_client
import time

class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not redis_client:
            return await call_next(request)
        
        # Apply rate limiting only to specific expensive endpoints
        path = request.url.path
        if request.method == "POST" and path == "/api/issues" or path.endswith("/risk"):
            # Very basic fixed-window rate limiter per IP
            client_ip = request.client.host
            window = 60 # 60 seconds
            max_requests = 100
            
            key = f"rate_limit:{client_ip}:{int(time.time() // window)}"
            try:
                count = redis_client.incr(key)
                if count == 1:
                    redis_client.expire(key, window)
                
                if count > max_requests:
                    raise HTTPException(status_code=429, detail="Rate limit exceeded")
            except Exception as e:
                # If Redis fails during rate check, allow the request to proceed
                print(f"Rate limiting error: {e}")
                
        return await call_next(request)
