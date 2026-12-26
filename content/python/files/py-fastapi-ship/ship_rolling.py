# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Example "ship_rolling" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Replacing a running version in three ways, while 50 requests per second come in.
# The balancer learns half a second late that a server is gone, as in real clusters. pip install "fastapi[standard]" httpx
import asyncio
import os
import signal
import socket
import subprocess
import sys
import tempfile

import httpx

MAIN = '''
import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app):
    await asyncio.sleep(0.5)                       # open the pool, load settings
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def version():
    await asyncio.sleep(0.1)
    return os.environ["VERSION"]
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, version, *extra):
        self.port = free_port()
        self.process = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(self.port), "--no-access-log", *extra],
                                        cwd=folder, env={**os.environ, "VERSION": version}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    async def ready(self):
        async with httpx.AsyncClient() as c:
            while True:
                try:
                    await c.get(f"http://127.0.0.1:{self.port}/")
                    return
                except httpx.HTTPError:
                    await asyncio.sleep(0.05)

    def stop(self):
        self.process.send_signal(signal.SIGTERM)


async def traffic(targets, seconds, seen):
    async with httpx.AsyncClient(timeout=5, limits=httpx.Limits(max_keepalive_connections=0)) as client:
        async def one(server):
            try:
                seen.append((await client.get(f"http://127.0.0.1:{server.port}/")).json())
            except httpx.HTTPError:
                seen.append("failed")
        tasks = []
        for i in range(int(seconds * 50)):
            tasks.append(asyncio.create_task(one(targets[i % len(targets)])))
            await asyncio.sleep(0.02)
        await asyncio.gather(*tasks)


async def deploy(title, way):
    lame = ("--timeout-lame-duck", "1") if way == "careful" else ()
    old = [Server("v1", *lame), Server("v1", *lame)]
    await asyncio.gather(*[s.ready() for s in old])
    targets, seen = list(old), []
    load = asyncio.create_task(traffic(targets, 7, seen))
    await asyncio.sleep(0.5)
    new = []
    for s in old:                                            # one after the other
        fresh = Server("v2", *lame)
        new.append(fresh)
        if way == "all at once":
            s.stop()
            targets[targets.index(s)] = fresh                # sends to it although it is not ready yet
            continue
        await fresh.ready()                                  # first the new one answers its readiness check
        s.stop()                                             # careful: the old one still serves for a second
        await asyncio.sleep(0.5)                             # the news reaches the balancer
        targets[targets.index(s)] = fresh
    await load
    failed = seen.count("failed")
    print(f"{title:44} {len(seen)} requests, failed: {0 if not failed else 'more than 10' if failed > 10 else 'a few'}, last answer from {seen[-1]}")
    for s in new:
        s.stop()
    for s in old + new:
        s.process.wait(timeout=15)


async def main():
    await deploy("1. stop the old, start the new", "all at once")
    await deploy("2. new one first, old one stops at once", "one by one")
    await deploy("3. new one first, old one serves 1 s longer", "careful")


asyncio.run(main())
