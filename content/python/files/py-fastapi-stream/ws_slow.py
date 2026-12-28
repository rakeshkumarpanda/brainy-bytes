# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Example "ws_slow" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# One reader who does not read. A plain broadcast loop makes everybody wait for him. A small queue per reader does not.
# pip install "fastapi[standard]" httpx websockets
import asyncio
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx
import websockets

PORT = int(os.environ.get("APP_PORT", "8000"))
MAIN = '''
import asyncio
from contextlib import suppress

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()
plain: set[WebSocket] = set()
boxes: dict[WebSocket, asyncio.Queue] = {}
PRICE_LIST = "x" * 100_000                                             # one update is about 100 KB


@app.websocket("/plain")
async def plain_ws(ws: WebSocket):
    await ws.accept()
    plain.add(ws)
    with suppress(WebSocketDisconnect):
        await ws.receive_text()
    plain.discard(ws)


@app.websocket("/queued")
async def queued_ws(ws: WebSocket):
    await ws.accept()
    box = boxes[ws] = asyncio.Queue(maxsize=5)                         # at most 5 updates wait for this reader

    async def writer():
        while True:
            await ws.send_text(await box.get())

    task = asyncio.create_task(writer())
    with suppress(WebSocketDisconnect):
        await ws.receive_text()
    task.cancel()
    boxes.pop(ws, None)


@app.post("/broadcast/{way}")
async def broadcast(way: str, updates: int):
    dropped = 0
    for _ in range(updates):
        if way == "plain":
            for ws in list(plain):
                await ws.send_text(PRICE_LIST)                         # waits until this reader has room again
        else:
            for box in boxes.values():
                if box.full():
                    box.get_nowait()                                   # drop the oldest, the newest price counts
                    dropped += 1
                box.put_nowait(PRICE_LIST)
            await asyncio.sleep(0.005)                                 # the writers get a turn
    return {"dropped": dropped}
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log",
                           "--ws-per-message-deflate", "false", "--timeout-graceful-shutdown", "1"],
                          cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(100):
    try:
        httpx.get(f"http://127.0.0.1:{PORT}/openapi.json")
        break
    except httpx.ConnectError:
        time.sleep(0.1)


async def measure(way):
    url = f"ws://127.0.0.1:{PORT}/{way}"
    got = 0

    async def fast_reader(ws):
        nonlocal got
        async for _ in ws:
            got += 1

    # the slow one connects first and never calls recv(). His computer accepts a little, then no more
    async with websockets.connect(url, compression=None, max_queue=1, close_timeout=0.2) as slow, \
            websockets.connect(url, compression=None) as fast, httpx.AsyncClient() as http:
        task = asyncio.create_task(fast_reader(fast))
        try:
            r = await http.post(f"http://127.0.0.1:{PORT}/broadcast/{way}", params={"updates": 200}, timeout=3)
            result = f"finished, {'some' if r.json()['dropped'] > 50 else 'few'} old updates of the slow reader were dropped"
        except httpx.ReadTimeout:
            result = "still not finished after 3 s"
        await asyncio.sleep(0.3)
        print(f"{way:7} broadcast of 200 updates {result}")
        print(f"        the fast reader got {'all 200' if got == 200 else 'fewer than half'} of them")
        task.cancel()
        slow.transport.abort()                                           # he pulls the plug


async def main():
    await measure("plain")
    await measure("queued")


asyncio.run(main())
server.send_signal(signal.SIGTERM)
server.wait(timeout=15)
