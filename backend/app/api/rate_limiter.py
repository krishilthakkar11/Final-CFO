import time
from fastapi import Request, HTTPException, status
from collections import defaultdict
import threading

class IPRateLimiter:
    def __init__(self, max_attempts: int = 10, window_seconds: int = 900, message: str = "Too many login attempts from this IP. Please try again in 15 minutes."):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.message = message
        self.attempts = defaultdict(list)
        self.lock = threading.Lock()

    def __call__(self, request: Request):
        ip = request.client.host if request.client else "127.0.0.1"
        now = time.time()
        
        with self.lock:
            # Filter attempts to keep only those within the window
            self.attempts[ip] = [t for t in self.attempts[ip] if now - t < self.window_seconds]
            
            if len(self.attempts[ip]) >= self.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=self.message
                )
            
            self.attempts[ip].append(now)

# Global rate limiter instance for the login route
login_rate_limiter = IPRateLimiter(max_attempts=10, window_seconds=900)
