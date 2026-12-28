# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Example "ship_proxy" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Behind a proxy: whose address and which scheme does the app see, and what happens when it trusts everybody.
# pip install "fastapi[standard]" httpx
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = int(os.environ.get("APP_PORT", "8000"))
MAIN = '''
from fastapi import FastAPI, Request

app = FastAPI()


@app.get("/who")
async def who(request: Request):
    return {"client": request.client.host, "link": str(request.url_for("who")).split("/who")[0]}
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
# our proxy is 127.0.0.1. It adds the address it saw at the END of the list and says that the browser used https
FROM_PROXY = {"Host": "shop.example", "X-Forwarded-For": "203.0.113.9", "X-Forwarded-Proto": "https"}
LIAR = {**FROM_PROXY, "X-Forwarded-For": "10.0.0.1, 203.0.113.9"}         # the client had already written 10.0.0.1 himself


def case(title, trusted):
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log",
                               "--forwarded-allow-ips", trusted], cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            honest = httpx.get(f"http://127.0.0.1:{PORT}/who", headers=FROM_PROXY).json()
            break
        except httpx.ConnectError:
            time.sleep(0.1)
    lie = httpx.get(f"http://127.0.0.1:{PORT}/who", headers=LIAR).json()
    print(f"{title:28} honest client: {honest['client']:12} links begin with {honest['link']}")
    print(f"{'':28} lying client:  {lie['client']}")
    server.send_signal(signal.SIGTERM)
    server.wait(timeout=10)


case("trusts another address", "192.0.2.1")
case("trusts the proxy 127.0.0.1", "127.0.0.1")
case("trusts everybody (*)", "*")
