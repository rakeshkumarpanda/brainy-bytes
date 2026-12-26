# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Example "ship_signal" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Who gets the stop signal? The same server started through a shell and started with exec, as in a container.
# Needs Linux, macOS or WSL. pip install "fastapi[standard]" httpx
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
from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app):
    yield
    print("lifespan: pool closed", flush=True)


app = FastAPI(lifespan=lifespan)


@app.get("/slow")
async def slow():
    await asyncio.sleep(1)
    return "finished"
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
UVICORN = f"{sys.executable} -m uvicorn main:app --port {PORT} --no-access-log"
url = f"http://127.0.0.1:{PORT}"


def answers():
    try:
        httpx.get(url + "/openapi.json", timeout=1)
        return True
    except httpx.HTTPError:
        return False


def case(title, script):
    print(title)
    process = subprocess.Popen(["sh", "-c", script], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                               start_new_session=True)
    while not answers():
        time.sleep(0.1)
    client = subprocess.Popen([sys.executable, "-c", f"import httpx; print(httpx.get('{url}/slow').json())"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    time.sleep(0.6)                                         # the slow request is in the middle now
    process.send_signal(signal.SIGTERM)                     # what docker stop and Kubernetes do to process number 1
    reply = client.communicate()[0].strip() or "connection lost"
    time.sleep(0.5)
    print("   the request that was running:", reply)
    still = answers()
    print("   is the server still there one second later:", "yes, nobody told it to stop" if still else "no")
    os.killpg(process.pid, signal.SIGKILL) if still else None
    out = process.communicate()[0].strip()
    print("   the server said:", out or "(nothing)")


case('start.sh:  uvicorn main:app; echo "done"', f'{UVICORN}; echo "done"')
case("start.sh:  exec uvicorn main:app", f"exec {UVICORN}")
