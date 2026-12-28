# 2.2 Observability for Python web services: logs, metrics, traces, load
# Example "load_test" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Two ways to put load on a server, and why one of them cannot see a bad moment.
# The endpoint can serve 4 requests at a time and needs 50 ms for each, so its limit is 80 per second.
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
pool = asyncio.Semaphore(4)                                      # like a pool with 4 database connections
frozen = asyncio.Event()
frozen.set()


@app.get("/work")
async def work():
    await frozen.wait()
    async with pool:
        await asyncio.sleep(0.05)
    return {"ok": True}


@app.post("/freeze")
async def freeze(seconds: float):
    frozen.clear()                                               # stands for a lock or a long pause
    asyncio.get_running_loop().call_later(seconds, frozen.set)
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log"],
                          cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
url = f"http://127.0.0.1:{PORT}"
for _ in range(100):
    try:
        httpx.get(url + "/openapi.json")
        break
    except httpx.ConnectError:
        time.sleep(0.1)


async def one(client, times, planned=None):
    start = planned or time.perf_counter()
    await client.get(url + "/work")
    times.append(time.perf_counter() - start)


async def arrive(client, rate, seconds):
    """Open: a new request starts every 1/rate seconds, whatever the server does. Real users are like this."""
    times, tasks, begin = [], [], time.perf_counter()
    for i in range(int(rate * seconds)):
        planned = begin + i / rate
        await asyncio.sleep(max(0, planned - time.perf_counter()))
        tasks.append(asyncio.create_task(one(client, times, planned)))
    await asyncio.gather(*tasks)
    return times


async def loop_users(client, users, seconds):
    """Closed: each user sends the next request only when the last answer is there."""
    times, end = [], time.perf_counter() + seconds

    async def user():
        while time.perf_counter() < end:
            await one(client, times)
    await asyncio.gather(*[user() for _ in range(users)])
    return times


def p(times, q):
    return sorted(times)[int(q * (len(times) - 1))]


def about(t):
    return f"{round(t * 20) / 20:.2f} s" if t < 0.3 else f"{round(t * 2) / 2:.1f} s"


async def main():
    async with httpx.AsyncClient(limits=httpx.Limits(max_connections=None), timeout=30) as client:
        await arrive(client, 20, 1)                              # warm up, not counted
        print("requests arrive at a fixed rate for 5 s:")
        for rate in (20, 60, 76, 120):
            times = await arrive(client, rate, 5)
            print(f"  {rate:3} per second   half are done in {about(p(times, 0.5))}   99 of 100 in {about(p(times, 0.99))}")
        print("the server freezes for 1 s in the middle of 5 s:")
        for name, load in (("4 users in a loop", loop_users(client, 4, 5)), ("40 arrive per second", arrive(client, 40, 5))):
            task = asyncio.create_task(load)
            await asyncio.sleep(2)
            await client.post(url + "/freeze", params={"seconds": 1})
            times = await task
            slow = sum(t > 0.2 for t in times)
            print(f"  {name:21} slow requests: {'only ' if slow < 10 else 'about '}{slow if slow < 10 else round(slow, -1)}"
                  f"   95 of 100 in {about(p(times, 0.95))}")


asyncio.run(main())
server.send_signal(signal.SIGTERM)
server.wait(timeout=10)
