# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Example "ship_block" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# What one blocking line does to everybody else on the event loop, and how the thread pool helps.
# pip install "fastapi[standard]" httpx
import asyncio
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
import time

from fastapi import FastAPI

app = FastAPI()


@app.get("/async-blocking")
async def async_blocking():
    time.sleep(0.2)                       # requests, boto3, a slow query with a sync driver: all look like this
    return "ok"


@app.get("/def-blocking")
def def_blocking():                       # plain def: FastAPI runs it in a thread
    time.sleep(0.2)
    return "ok"


@app.get("/async-waiting")
async def async_waiting():
    await asyncio.sleep(0.2)              # gives the loop back while it waits
    return "ok"


@app.get("/healthz")
async def healthz():
    return "ok"
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
url = f"http://127.0.0.1:{PORT}"


def start(debug):
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log", "--loop", "asyncio"],
                              cwd=folder, env={**os.environ, "PYTHONASYNCIODEBUG": debug},
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    for _ in range(100):
        try:
            httpx.get(url + "/healthz")
            break
        except httpx.ConnectError:
            time.sleep(0.1)
    return server


async def crowd(client, path, n):
    async def timed(p, wait=0.0):
        await asyncio.sleep(wait)
        start = time.perf_counter()
        await client.get(url + p)
        return time.perf_counter() - start
    start = time.perf_counter()
    health = asyncio.create_task(timed("/healthz", 0.05))        # somebody asks for something tiny in the middle
    await asyncio.gather(*[timed(path) for _ in range(n)])
    total = time.perf_counter() - start
    quick = await health
    print(f"{n:3} x {path:16} done after {total:4.1f} s   /healthz meanwhile: {'quick' if quick < 0.1 else f'{quick:.1f} s'}")


async def main():
    async with httpx.AsyncClient(limits=httpx.Limits(max_keepalive_connections=0), timeout=30) as client:
        for path in ("/async-blocking", "/def-blocking", "/async-waiting"):
            await crowd(client, path, 10)
        await crowd(client, "/def-blocking", 100)
        await crowd(client, "/async-waiting", 100)


server = start("")
asyncio.run(main())
server.send_signal(signal.SIGTERM)
server.communicate(timeout=10)

server = start("1")                                              # debug mode: the loop reports each step over 0.1 s
httpx.get(url + "/async-blocking")
httpx.get(url + "/async-waiting")
server.send_signal(signal.SIGTERM)
slow = [line for line in server.communicate(timeout=10)[1].splitlines() if line.startswith("Executing")]
print("in debug mode the loop complained", len(slow), "time about 1 blocking and 1 waiting request:")
print("   Executing <Task ...> took 0." + slow[0].split("took 0.")[1][0] + ".. seconds")
