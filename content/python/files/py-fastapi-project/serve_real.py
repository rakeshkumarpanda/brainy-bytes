# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "serve_real" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Start the project with a real uvicorn server, send real HTTP requests, then stop it the way a deploy does.
# pip install "fastapi[standard]" httpx
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = int(os.environ.get("APP_PORT", "8000"))
MAIN = """
from contextlib import asynccontextmanager
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app):
    print("lifespan: open pools, load settings", flush=True)
    yield
    print("lifespan: close pools", flush=True)


app = FastAPI(lifespan=lifespan)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
"""

folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log"],
                          cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
url = f"http://127.0.0.1:{PORT}"
for _ in range(100):                                          # wait until the port answers
    try:
        r = httpx.get(url + "/healthz")
        break
    except httpx.ConnectError:
        time.sleep(0.1)
print("GET /healthz ->", r.status_code, r.json(), "| server header:", r.headers["server"])
print("GET /docs    ->", httpx.get(url + "/docs").status_code, "(Swagger UI)")
server.send_signal(signal.SIGTERM)                            # what Docker, systemd and Kubernetes send on a deploy
out, _ = server.communicate(timeout=10)
print("exit code", server.returncode, "(a negative code means: ended by that signal, 15 is SIGTERM)")
for line in out.splitlines():
    if "process [" not in line:                               # skip the lines with a process id, it changes each run
        print("  server:", line)
