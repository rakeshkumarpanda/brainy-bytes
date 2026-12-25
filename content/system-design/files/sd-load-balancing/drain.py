# 2.1 Load balancers, proxies and gateways
# Program "drain.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A release: server B is replaced while eight users keep sending requests that take 50 ms each.
# First B is simply switched off. Then it is drained: no new requests, finish the old ones, stop.
import http.client
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
A, B = BASE + 100, BASE + 200


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(0.05)
        if self.server.dead:                           # the process is gone, nobody answers
            self.close_connection = True
            return
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def start(port):
    s = ThreadingHTTPServer(("127.0.0.1", port), App)
    s.dead = False
    threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    return s


def release(polite):
    servers = {A: start(A), B: start(B)}
    pool = [A, B]                                      # where the balancer sends new requests
    open_on = {A: 0, B: 0}
    result = {"ok": 0, "failed": 0}
    lock = threading.Lock()
    stop = time.time() + 1.5

    def user(n):
        i = n
        while time.time() < stop:
            with lock:
                port = pool[i % len(pool)]
                open_on[port] += 1
            i += 1
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                c.request("GET", "/")
                good = c.getresponse().status == 200
                c.close()
            except (OSError, http.client.HTTPException):
                good = False
                time.sleep(0.05)
            with lock:
                open_on[port] -= 1
                result["ok" if good else "failed"] += 1

    users = [threading.Thread(target=user, args=(n,)) for n in range(8)]
    for u in users:
        u.start()
    time.sleep(0.4)
    if polite:
        pool.remove(B)                                 # 1. no new requests for B
        while open_on[B]:                              # 2. wait for the open ones
            time.sleep(0.005)
    servers[B].dead = True                             # 3. now B may stop
    servers[B].shutdown()
    servers[B].server_close()
    if not polite:
        time.sleep(0.3)                                # the health check needs a moment to notice
        pool.remove(B)
    for u in users:
        u.join()
    servers[A].shutdown()
    servers[A].server_close()
    return result


for polite in (False, True):
    r = release(polite)
    print("drained first" if polite else "switched off ", "->", "failed requests:", "none" if not r["failed"] else r["failed"],
          "of about", round(r["ok"] + r["failed"], -1))
