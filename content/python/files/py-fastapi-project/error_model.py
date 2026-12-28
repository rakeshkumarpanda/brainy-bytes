# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "error_model" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# One error format for the whole API (RFC 9457 problem details), plus a request id and timing middleware.
# pip install "fastapi[standard]" httpx
import asyncio
import logging
import sys
import time
import uuid

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

logging.basicConfig(format="  log %(levelname)s %(message)s", level=logging.INFO, stream=sys.stdout)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("bookshop")
ORDER = []


class AppError(Exception):
    """An error the business code raises on purpose. The handler turns it into a problem answer."""
    def __init__(self, status: int, code: str, title: str, detail: str = ""):
        self.status, self.code, self.title, self.detail = status, code, title, detail


def problem(request: Request, status: int, code: str, title: str, detail: str = "", **extra):
    body = {"type": f"https://bookshop.example/errors/{code}", "title": title, "status": status,
            "detail": detail, "instance": request.url.path, "request_id": request.state.request_id, **extra}
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


app = FastAPI()


@app.middleware("http")                                     # added first, so it sits INSIDE the next one
async def timing(request: Request, call_next):
    ORDER.append("timing in")
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["Server-Timing"] = f"app;dur={(time.perf_counter() - start) * 1000:.0f}"
    ORDER.append("timing out")
    return response


@app.middleware("http")                                     # added last, so it runs FIRST (outermost)
async def request_id(request: Request, call_next):
    ORDER.append("request_id in")
    request.state.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:8]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    ORDER.append("request_id out")
    return response


@app.exception_handler(AppError)
async def on_app_error(request, exc: AppError):
    return problem(request, exc.status, exc.code, exc.title, exc.detail)


@app.exception_handler(RequestValidationError)
async def on_validation(request, exc: RequestValidationError):
    errors = [{"field": ".".join(map(str, e["loc"][1:])), "message": e["msg"]} for e in exc.errors()]
    return problem(request, 422, "validation", "Your request has invalid fields", errors=errors)


@app.exception_handler(StarletteHTTPException)              # 404 for unknown paths, 405, and HTTPException
async def on_http(request, exc: StarletteHTTPException):
    return problem(request, exc.status_code, f"http-{exc.status_code}", str(exc.detail))


@app.exception_handler(Exception)                            # the last net: a bug in our code
async def on_crash(request, exc: Exception):
    log.error("request %s crashed: %r", request.state.request_id, exc)      # the details go to the log only
    return problem(request, 500, "internal", "Something went wrong on our side",
                   "Quote the request id when you contact support.")


class Order(BaseModel):
    book_id: int
    quantity: int = Field(gt=0, le=5)


@app.post("/orders", status_code=201)
async def place_order(order: Order):
    ORDER.append("endpoint")
    if order.book_id == 404:
        raise AppError(409, "out-of-stock", "Book is out of stock", f"Book {order.book_id} has 0 copies left.")
    if order.book_id == 500:
        {}["missing"]                                         # a real bug: KeyError
    return {"order": 1}


async def main():
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/orders", json={"book_id": 7, "quantity": 1}, headers={"X-Request-ID": "abc123"})
        print(r.status_code, r.json(), "| X-Request-ID", r.headers["x-request-id"])
        print("order of work:", " > ".join(ORDER))
        for body in [{"book_id": 404, "quantity": 1}, {"book_id": "x", "quantity": 9}, {"book_id": 500, "quantity": 1}]:
            r = await client.post("/orders", json=body)
            p = r.json()
            print(r.status_code, r.headers["content-type"], p["title"], "|", p.get("errors") or p["detail"])
            print("    request id in body", p["request_id"], "| in header", r.headers.get("x-request-id"))
        r = await client.get("/nothing-here")
        print(r.status_code, r.json()["type"], r.json()["title"])


asyncio.run(main())
