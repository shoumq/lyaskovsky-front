from starlette.responses import JSONResponse


class CabinetBoundary:
    """Bound JSON uploads before parsing and prevent caching of private responses."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/cabinet/"):
            return await self.app(scope, receive, send)

        async def private(message):
            if message["type"] == "http.response.start":
                message["headers"] += [
                    (b"cache-control", b"private, no-store"),
                    (b"x-robots-tag", b"noindex"),
                ]
            await send(message)

        if scope["method"] != "POST":
            return await self.app(scope, receive, private)
        limit = 7_100_000 if scope["path"].endswith("/versions") else 32_768
        data = bytearray()
        while True:
            msg = await receive()
            if msg["type"] == "http.disconnect":
                return
            data.extend(msg.get("body", b""))
            if len(data) > limit:
                return await JSONResponse({"detail": "Превышен размер запроса"}, 413)(
                    scope, receive, private
                )
            if not msg.get("more_body"):
                break

        async def buffered():
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        await self.app(scope, buffered, private)
