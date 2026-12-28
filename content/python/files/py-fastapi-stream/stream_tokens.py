# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Example "stream_tokens" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Streaming an answer word by word on a real uvicorn server: when the first word arrives, what an error in the middle
# looks like, and what happens to the work when the reader leaves. pip install "fastapi[standard]" httpx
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
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()
WORDS = "Dune is a long story about a desert planet and its spice".split()


async def fake_model(name, fail_at=None):
    """Stands for a language model. One word every 0.1 s, and each word costs money."""
    made = 0
    try:
        for word in WORDS:
            await asyncio.sleep(0.1)
            if made == fail_at:
                raise RuntimeError("the model crashed")
            made += 1
            yield word + " "
    finally:                                              # runs at the end, on an error and when it is cancelled
        print(f"{name}: the model made {made} of {len(WORDS)} words", flush=True)


@app.get("/full")
async def full():
    return {"text": "".join([word async for word in fake_model("full")])}


@app.get("/stream", response_class=StreamingResponse)
async def stream() -> AsyncIterator[str]:
    async for word in fake_model("stream"):
        yield word                                        # each yield goes to the client at once


@app.get("/broken", response_class=StreamingResponse)
async def broken() -> AsyncIterator[str]:
    async for word in fake_model("broken", fail_at=4):
        yield word
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log"],
                          cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
client = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=10)
for _ in range(100):
    try:
        client.get("/openapi.json")
        break
    except httpx.ConnectError:
        time.sleep(0.1)


def read(path, leave_after=None):
    start, first, pieces, end = time.perf_counter(), None, [], "complete"
    with client.stream("GET", path) as r:
        try:
            for piece in r.iter_text():
                first = first or time.perf_counter() - start
                pieces.append(piece)
                if len(pieces) == leave_after:
                    end = "the reader left"
                    break
        except httpx.RemoteProtocolError:
            end = "cut off in the middle"
    print(f"{path:8} status {r.status_code}  first piece after {first:.1f} s  {len(pieces):2} pieces  "
          f"finished after {time.perf_counter() - start:.1f} s  {end}")
    return r


r = read("/full")
print("         headers: content-length =", r.headers.get("content-length"))
r = read("/stream")
print("         headers: transfer-encoding =", r.headers.get("transfer-encoding"))
read("/broken")
read("/stream", leave_after=3)
time.sleep(1.5)
server.send_signal(signal.SIGTERM)
print("server log:")
for line in server.communicate(timeout=10)[0].splitlines():
    print("  ", line)
