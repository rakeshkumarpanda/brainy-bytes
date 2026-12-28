# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Example "ship_limits" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Too many requests for 4 seconds: a server that takes everything against one that says no.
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

from fastapi import FastAPI

app = FastAPI()
places = asyncio.Semaphore(5)              # like a pool with 5 connections


@app.get("/")
async def page():
    async with places:
        await asyncio.sleep(0.1)           # 5 places, 0.1 s each: 50 requests per second at most
    return "ok"
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
url = f"http://127.0.0.1:{PORT}/"


async def rush(rate, seconds):
    results = []
    async with httpx.AsyncClient(timeout=30, limits=httpx.Limits(max_keepalive_connections=0)) as client:
        async def one():
            begin = time.perf_counter()
            status = (await client.get(url)).status_code
            results.append((status, time.perf_counter() - begin))
        tasks = []
        for _ in range(rate * seconds):
            tasks.append(asyncio.create_task(one()))
            await asyncio.sleep(1 / rate)
        await asyncio.gather(*tasks)
    return results


def case(title, *extra):
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log", *extra],
                              cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            httpx.get(url)
            break
        except httpx.ConnectError:
            time.sleep(0.1)
    results = asyncio.run(rush(100, 4))
    good = sorted(t for status, t in results if status == 200)
    refused = sorted(t for status, t in results if status == 503)
    print(title)
    print(f"   answered with 200: {'all' if len(good) == len(results) else 'about half'}   the slowest of them: {'about 4 s' if good[-1] > 3 else 'under 0.6 s' if good[-1] < 0.6 else good[-1]}")
    print(f"   refused with 503:  {'none' if not refused else 'about half, each within ' + ('0.1 s' if refused[-1] < 0.1 else f'{refused[-1]:.1f} s')}")
    server.send_signal(signal.SIGTERM)
    server.wait(timeout=10)


print("100 requests per second for 4 s, the server can do 50")
case("without a limit")
case("with --limit-concurrency 20", "--limit-concurrency", "20")
