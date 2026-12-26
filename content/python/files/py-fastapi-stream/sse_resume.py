# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Example "sse_resume" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Server-Sent Events in FastAPI: what travels on the wire, and how a client continues after a cut connection.
# pip install "fastapi[standard]" httpx
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = int(os.environ.get("APP_PORT", "8000"))
MAIN = '''
import asyncio
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import FastAPI, Header
from fastapi.sse import EventSourceResponse, ServerSentEvent

app = FastAPI()
STEPS = ["paid", "packed", "handed to the carrier", "in your city", "delivered"]    # in real life: rows of a table


@app.get("/orders/{order_id}/events", response_class=EventSourceResponse)
async def order_events(order_id: int, last_event_id: Annotated[int | None, Header()] = None) -> AsyncIterable[ServerSentEvent]:
    start = last_event_id or 0
    yield ServerSentEvent(comment=f"order {order_id}, starting after event {start}", retry=2000)
    for number in range(start + 1, len(STEPS) + 1):
        await asyncio.sleep(0.2)
        yield ServerSentEvent(id=str(number), event="status", data={"status": STEPS[number - 1]})
    yield ServerSentEvent(event="end", data=None, raw_data="bye")
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log"],
                          cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
client = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=10)
for _ in range(100):
    try:
        client.get("/openapi.json")
        break
    except httpx.ConnectError:
        time.sleep(0.1)


def follow(last_id=None, cut_after=None):
    """A small EventSource: reads fields, fires at the empty line, remembers the last id."""
    headers = {"Last-Event-ID": last_id} if last_id else {}
    with client.stream("GET", "/orders/7/events", headers=headers) as r:
        event = {}
        for line in r.iter_lines():
            print("   |", line)
            if line == "":                                  # an empty line ends the event
                last_id = event.get("id", last_id)
                if event.get("event") == "end":
                    return last_id, True
                if cut_after and last_id == cut_after:
                    return last_id, False                   # the train enters a tunnel
                event = {}
            elif not line.startswith(":"):                  # a line that starts with a colon is a comment
                name, _, value = line.partition(": ")
                event[name] = value


with client.stream("GET", "/orders/7/events") as r:
    for name in ("content-type", "cache-control", "x-accel-buffering"):
        print(f"{name}: {r.headers[name]}")
print("first connection:")
last_id, done = follow(cut_after="3")
print("connection lost. last id =", last_id, " finished =", done)
print("second connection, with the header Last-Event-ID:", last_id)
last_id, done = follow(last_id)
print("last id =", last_id, " finished =", done)
server.send_signal(signal.SIGTERM)
server.wait(timeout=10)
