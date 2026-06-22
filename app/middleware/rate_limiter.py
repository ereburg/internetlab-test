import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings


class RateLimiterMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = None, window: int = 60):
        super().__init__(app)
        self.max_requests = max_requests or settings.max_requests_per_minute
        self.window = window
        self._storage: dict[str, list[float]] = {}
        self._check_counter = 0

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/api/health",):
            return await call_next(request)

        ip = getattr(request.state, "real_ip", request.client.host)
        now = time.time()

        self._check_counter += 1
        if self._check_counter % 100 == 0:
            self._cleanup(now)

        timestamps = self._storage.get(ip, [])
        timestamps = [t for t in timestamps if now - t < self.window]

        if len(timestamps) >= self.max_requests:
            return JSONResponse(
                {"success": False, "error": "Too many requests. Try again later."},
                status_code=429,
            )

        timestamps.append(now)
        self._storage[ip] = timestamps

        return await call_next(request)

    def _cleanup(self, now: float):
        cutoff = now - self.window * 2
        expired = [ip for ip, ts in self._storage.items() if not ts or ts[-1] < cutoff]
        for ip in expired:
            del self._storage[ip]
