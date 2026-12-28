# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "bg_limits" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# FastAPI BackgroundTasks on a real uvicorn server: what they are good for, and the three limits that
# send real work to a queue. pip install "fastapi[standard]" httpx
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = int(os.environ.get("APP_PORT", "8000"))
MAIN = '''
import time
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()
T0 = time.perf_counter()


def log(text):
    print(f"[{time.perf_counter() - T0:4.1f} s] {text}", flush=True)


def send_email(to):
    time.sleep(0.5)                                   # a slow mail server
    log(f"task: email sent to {to}")


def broken_task():
    raise RuntimeError("the PDF service is down")


def long_report(n):
    for i in range(1, n + 1):
        time.sleep(0.4)
        log(f"task: report page {i} of {n}")


@app.post("/signup")
def signup(email: str, tasks: BackgroundTasks):
    tasks.add_task(send_email, email)
    log("endpoint: answered /signup")
    return {"ok": True}


@app.post("/invoice")
def invoice(tasks: BackgroundTasks):
    tasks.add_task(broken_task)
    return {"ok": True}                               # the client gets 200 even though the task will fail


@app.post("/report")
def report(tasks: BackgroundTasks):
    tasks.add_task(long_report, 20)
    return {"ok": True}
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log",
                           "--timeout-graceful-shutdown", "1"], cwd=folder,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
url = f"http://127.0.0.1:{PORT}"
for _ in range(100):
    try:
        httpx.get(url + "/docs")
        break
    except httpx.ConnectError:
        time.sleep(0.1)

t = time.perf_counter()
r = httpx.post(url + "/signup", params={"email": "ann@example.com"})
print(f"1. /signup answered {r.status_code} in {time.perf_counter() - t:.2f} s, the email goes out after the answer")
time.sleep(0.8)
r = httpx.post(url + "/invoice")
print(f"2. /invoice answered {r.status_code}, but its task fails (see the server log)")
time.sleep(0.3)
r = httpx.post(url + "/report")
print(f"3. /report answered {r.status_code}, then a deploy stops the server 1 s later")
time.sleep(1.0)
server.send_signal(signal.SIGTERM)
out, _ = server.communicate(timeout=15)
pages = sum("report page" in line for line in out.splitlines())
print(f"the report wrote {pages} of 20 pages, the other {20 - pages} are lost and nobody will retry them")
print("server log:")
for line in out.splitlines():
    if (line.startswith("[") and "page" not in line) or "RuntimeError" in line or "Exception in ASGI" in line or "Cancel" in line or "shutdown" in line.lower():
        print("  ", line[:90])
