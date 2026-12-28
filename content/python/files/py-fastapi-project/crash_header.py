# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "crash_header" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Why a 500 answer loses the header that middleware adds, and the one line that puts it back.
# pip install "fastapi[standard]" httpx
import asyncio

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


def create_app(fixed: bool) -> FastAPI:
    app = FastAPI()

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = "abc123"
        response = await call_next(request)                    # a crash leaves here as an exception
        response.headers["X-Request-ID"] = "abc123"            # so this line never runs for it
        return response

    @app.exception_handler(Exception)
    async def on_crash(request: Request, exc: Exception):
        headers = {"X-Request-ID": request.state.request_id} if fixed else None
        return JSONResponse({"title": "Something went wrong"}, 500, headers=headers)

    @app.get("/ok")
    async def ok():
        return "fine"

    @app.get("/boom")
    async def boom():
        return 1 / 0

    return app


async def main():
    for fixed in (False, True):
        app = create_app(fixed)
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for path in ("/ok", "/boom"):
                r = await client.get(path)
                print(f"handler sets the header: {fixed!s:5} {path:5} {r.status_code} X-Request-ID: {r.headers.get('x-request-id')}")
    app.build_middleware_stack()
    layer, names = app.middleware_stack, []
    while hasattr(layer, "app"):                               # walk from the outside to the inside
        names.append(type(layer).__name__)
        layer = layer.app
    print("layers:", " > ".join(names))


asyncio.run(main())
