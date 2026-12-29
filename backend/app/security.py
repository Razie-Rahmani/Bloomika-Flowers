"""Request size limit, rate limit and security headers."""
import time
from collections import defaultdict, deque

from fastapi.responses import JSONResponse

_hits: dict[str, deque] = defaultdict(deque)


def too_many(key: str, limit: int, seconds: int) -> bool:
    now, q = time.monotonic(), _hits[key]
    while q and now - q[0] > seconds:
        q.popleft()
    q.append(now)
    return len(q) > limit


def harden(app) -> None:
    @app.middleware("http")
    async def guard(request, call_next):
        path, post = request.url.path, request.method == "POST"
        ip = request.client.host if request.client else "?"
        if post:
            size = request.headers.get("content-length", "")
            if not size.isdigit() or int(size) > 1_000_000:
                return JSONResponse({"detail": "Request too large"}, 413)
        if post and path.startswith("/orders") and too_many("o" + ip, 10, 60):
            return JSONResponse({"detail": "Too many requests"}, 429)
        if post and path == "/admin/login" and too_many("a" + ip, 5, 300):
            return JSONResponse({"detail": "Try again in a few minutes"}, 429)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if path.startswith("/admin"):
            response.headers["X-Frame-Options"] = "DENY"
        return response
