# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Example "ship_workers" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# One process or four: what more workers change for computing and for waiting, and what happens when one is killed.
# Needs Linux or macOS. pip install "fastapi[standard]" httpx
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
import os

from fastapi import FastAPI

app = FastAPI()
visits = 0


@app.get("/compute")
def compute():
    return sum(i * i for i in range(3_000_000)) % 7    # pure Python, 0.1 s or more of work


@app.get("/wait")
async def wait():
    await asyncio.sleep(0.05)
    return os.getpid()


@app.get("/count")
async def count():
    global visits
    visits += 1                                        # every process has its own number
    return visits
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
url = f"http://127.0.0.1:{PORT}"


def start(*extra, app="main:app"):
    return subprocess.Popen([sys.executable, "-m", "uvicorn", app, "--port", str(PORT), "--no-access-log", *extra],
                            cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)


async def many(path, n, at_once=40, pause=0.0):
    """n requests, each on a new connection. The workers share one port and take the connections as they can."""
    gate = asyncio.Semaphore(at_once)

    async def one(client):
        async with gate:
            try:
                return (await client.get(url + path)).json()
            except httpx.HTTPError:
                return "failed"
    begin = time.perf_counter()
    async with httpx.AsyncClient(timeout=30, limits=httpx.Limits(max_keepalive_connections=0)) as client:
        tasks = []
        for _ in range(n):
            tasks.append(asyncio.create_task(one(client)))
            await asyncio.sleep(pause)
        answers = await asyncio.gather(*tasks)
    return time.perf_counter() - begin, answers


async def ready():
    for _ in range(200):
        try:
            async with httpx.AsyncClient() as c:
                await c.get(url + "/wait")
            return
        except httpx.HTTPError:
            await asyncio.sleep(0.05)


async def main():
    seconds = {}
    for workers in (1, 4):
        server = start("--workers", str(workers))
        await ready()
        await asyncio.sleep(1)                         # let all workers start
        for path, n, at_once in (("/compute", 40, 8), ("/wait", 200, 40)):
            seconds[workers, path], _ = await many(path, n, at_once)
        if workers == 4:
            _, answers = await many("/count", 40)
            print("40 visits in total, the largest number any visitor was told:", "40" if max(answers) == 40 else "far below 40")
            _, pids = await many("/wait", 300)
            before = set(pids)
            busiest = max(pids.count(p) for p in before)
            print("300 requests at 40 a time: the busiest worker got", "more than its quarter" if busiest > 80 else "about a quarter")
            os.kill(min(before), signal.SIGKILL)       # as if the system had killed it for too much memory
            await asyncio.sleep(2)
            _, pids = await many("/wait", 300)
            after = set(pids)
            print(f"workers before the kill: {len(before)}, after: {len(after)}, new ones among them: {len(after - before)}")
            loading = asyncio.create_task(many("/wait", 1000, pause=0.01))
            await asyncio.sleep(0.3)
            server.send_signal(signal.SIGHUP)          # replace all workers, one at a time
            _, answers = await loading
            _, pids = await many("/wait", 300)
            print("1,000 requests while SIGHUP replaced the workers, failed:", "0 to 5" if answers.count("failed") <= 5 else "many",
                  "  all workers new:", not (after & set(pids)))
        server.send_signal(signal.SIGTERM)
        server.wait(timeout=15)
    for path in ("/compute", "/wait"):
        ratio = seconds[1, path] / seconds[4, path]
        print(f"{path}: 4 workers are {'clearly faster than' if ratio > 1.5 else 'about as fast as'} 1 worker")
    broken = start(app="main:typo")
    broken.communicate(timeout=20)
    print("an app that cannot start: exit code", broken.returncode)


asyncio.run(main())
