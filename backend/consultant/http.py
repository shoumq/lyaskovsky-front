import ipaddress
import json
from time import monotonic

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError


class Problem(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


def browser_origin(request: Request, settings):
    if not settings.valid_origin or request.headers.getlist("origin") != [settings.site_origin]:
        raise Problem(403, "forbidden origin")


def source_ip(request: Request, settings):
    if settings.trust_proxy_headers:
        try:
            return str(ipaddress.ip_address(request.headers.get("x-real-ip", "").strip()))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


async def parse_body(request, model, limit=32768):
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise Problem(415, "expected JSON")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > limit:
            raise Problem(400, "invalid request")
        raw.extend(chunk)
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        raise Problem(400, "invalid request") from None
    try:
        return model.model_validate(data, strict=True)
    except ValidationError as exc:
        status = 400 if any(item["type"] not in {"missing"} for item in exc.errors(include_input=False)) else 422
        raise Problem(status, "invalid request") from None


def json_response(data, status=200):
    return JSONResponse(data, status_code=status, headers={
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    })


class RateLimit:
    def __init__(self, maximum, seconds, capacity=4096, clock=monotonic):
        self.maximum = maximum
        self.seconds = seconds
        self.capacity = capacity
        self.clock = clock
        self.hits = {}

    def allow(self, key):
        cutoff = self.clock() - self.seconds
        for ip, hits in list(self.hits.items()):
            if hits[-1] <= cutoff:
                del self.hits[ip]
        if key not in self.hits and len(self.hits) >= self.capacity:
            return False
        hits = [instant for instant in self.hits.get(key, []) if instant > cutoff]
        if len(hits) >= self.maximum:
            return False
        self.hits[key] = [*hits, self.clock()]
        return True
