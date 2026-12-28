# 2.2 Observability for Python web services: logs, metrics, traces, load
# Example "obs_logs" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Logs that a machine can search: one JSON object per line, with the id of the request on every line.
# pip install "fastapi[standard]" httpx
import asyncio
import contextvars
import json
import logging
import sys
import uuid

import httpx
from fastapi import FastAPI

request_id = contextvars.ContextVar("request_id", default="-")       # one value per running request
log = logging.getLogger("shop")
SECRET = {"password", "token", "authorization", "card_number"}


class JsonFormatter(logging.Formatter):
    def format(self, record):
        line = {"level": record.levelname, "request_id": request_id.get(), "event": record.getMessage()}
        for name, value in getattr(record, "data", {}).items():
            line[name] = "***" if name in SECRET else value
        if record.exc_info:                                           # the whole traceback in one field, so in one line
            line["error"] = f"{record.exc_info[0].__name__}: {record.exc_info[1]}"
            line["traceback_lines"] = len(self.formatException(record.exc_info).splitlines())
        return json.dumps(line)                                       # a real formatter also writes the time


class RequestId:
    """A plain ASGI middleware: takes the id from the header or makes one, and gives it back in the answer."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        given = dict(scope["headers"]).get(b"x-request-id", b"").decode()
        rid = given if given.isalnum() and len(given) <= 40 else uuid.uuid4().hex
        token = request_id.set(rid)

        async def send_with_id(message):
            if message["type"] == "http.response.start":
                message["headers"].append((b"x-request-id", rid.encode()))
            await send(message)
        try:
            await self.app(scope, receive, send_with_id)
        finally:
            request_id.reset(token)


app = FastAPI(telemetry={"tracing": False, "metrics": False, "logs": False})
app.add_middleware(RequestId)


async def charge(card_number, amount):
    log.info("charging", extra={"data": {"amount": amount, "card_number": card_number}})
    await asyncio.sleep(0.02)                                         # other requests run here
    if amount > 100:
        raise ValueError("limit exceeded")


@app.post("/orders/{order_id}")
async def pay(order_id: int, amount: int):
    log.info("order received", extra={"data": {"order_id": order_id}})
    await asyncio.sleep(0.01)
    try:
        await charge("4111111111111111", amount)
    except ValueError:
        log.exception("payment failed", extra={"data": {"order_id": order_id}})
        return {"paid": False}
    log.info("payment done", extra={"data": {"order_id": order_id}})
    return {"paid": True}


async def two_orders():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        first, second = await asyncio.gather(
            client.post("/orders/1?amount=40", headers={"X-Request-ID": "aaa111"}),
            client.post("/orders/2?amount=900", headers={"X-Request-ID": "bbb222"}))
    return first, second


log.setLevel(logging.INFO)
log.propagate = False
lines = []


class Collect(logging.Handler):
    def emit(self, record):
        lines.append(self.format(record))


print("--- plain text")
plain = logging.StreamHandler(sys.stdout)
plain.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
plain.formatter.formatException = lambda info: f"Traceback ... {info[0].__name__}: {info[1]}"
log.handlers = [plain]
asyncio.run(two_orders())

print("--- JSON")
collect = Collect()
collect.setFormatter(JsonFormatter())
log.handlers = [collect]
first, second = asyncio.run(two_orders())
print("\n".join(lines))
print("--- only the request bbb222")
for line in map(json.loads, lines):
    if line["request_id"] == "bbb222":
        print(line["level"], line["event"], line.get("error", ""))
print("answer header X-Request-ID:", second.headers["x-request-id"])
