# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Example "ws_redis" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The same chat room in two server processes. Memory is not shared, so a message has to travel through Redis:
# pub/sub for whoever listens now, a stream for whoever comes back later. pip install "fastapi[standard]" httpx websockets redis
import asyncio
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time

import httpx
import websockets

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
MAIN = '''
import asyncio
import os
from contextlib import asynccontextmanager, suppress

import redis.asyncio as redis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

r = redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
here: set[WebSocket] = set()                                    # only the sockets of THIS process


async def tell_local(text):
    for ws in list(here):
        await ws.send_text(text)


async def listener():
    async with r.pubsub() as sub:
        await sub.subscribe("room")
        async for message in sub.listen():
            if message["type"] == "message":
                await tell_local(message["data"])


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(listener())                      # one listener per process, for all its sockets
    yield
    task.cancel()
    await r.aclose()


app = FastAPI(lifespan=lifespan)


@app.websocket("/ws/{way}")
async def chat(ws: WebSocket, way: str, last_id: str = "$"):
    await ws.accept()
    if way == "stream" and last_id != "$":                      # first what was missed, then the live messages
        for entry_id, fields in await r.xrange("room:log", min="(" + last_id):
            await ws.send_text(fields["text"])
    here.add(ws)
    with suppress(WebSocketDisconnect):
        while True:
            text = await ws.receive_text()
            if way == "memory":
                await tell_local(text)
            else:
                await r.xadd("room:log", {"text": text}, maxlen=1000, approximate=True)
                await r.publish("room", text)
    here.discard(ws)
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)


def start(name):
    with socket.socket() as s:                                  # ask the system for a free port
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--no-access-log"], cwd=folder,
                               env={**os.environ, "REDIS_URL": REDIS_URL}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            httpx.get(f"http://127.0.0.1:{port}/openapi.json")
            break
        except httpx.ConnectError:
            time.sleep(0.1)
    return process, f"ws://127.0.0.1:{port}/ws"


async def read(ws):
    try:
        return await asyncio.wait_for(ws.recv(), 0.5)
    except TimeoutError:
        return "(nothing)"


async def main(a, b):
    async with websockets.connect(f"{a}/memory") as ann, websockets.connect(f"{b}/memory") as bob:
        await ann.send("Hello from A")
        print("memory only:   ann on A reads:", await read(ann), "| bob on B reads:", await read(bob))

    async with websockets.connect(f"{a}/pubsub") as ann:
        async with websockets.connect(f"{b}/pubsub") as bob:
            await ann.send("Hello through Redis")
            print("Redis pub/sub: ann on A reads:", await read(ann), "| bob on B reads:", await read(bob))
        await asyncio.sleep(0.2)
        await ann.send("Bob, are you there?")                    # bob is in a tunnel now
        await ann.send("The parcel is at the door.")
        await asyncio.sleep(0.2)
        async with websockets.connect(f"{b}/pubsub") as bob:
            print("bob comes back, pub/sub gives him:", await read(bob))
    import redis.asyncio as redis
    r = redis.from_url(REDIS_URL, decode_responses=True)
    log = await r.xrange("room:log")
    await r.aclose()
    seen = log[0][0]                                             # the id of the last message bob has read
    async with websockets.connect(f"{b}/stream?last_id={seen}") as bob:
        print("bob comes back with his last id, the stream gives him:")
        print("   ", await read(bob))
        print("   ", await read(bob))


one, url_a = start("A")
two, url_b = start("B")
asyncio.run(main(url_a, url_b))
for process in (one, two):
    process.send_signal(signal.SIGTERM)
    process.wait(timeout=10)
