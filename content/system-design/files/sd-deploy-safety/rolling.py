# 7.3 Changing code and settings safely
# Program "rolling.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three real copies of a program behind a small balancer. We replace them one by one while customers keep coming.
import http.client
import os
import signal
import subprocess
import sys
import threading
import time

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))

APP = """
import signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, version = int(sys.argv[1]), sys.argv[2]
time.sleep(0.4)                                          # start up: load code, fill caches

class App(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = not (self.path == "/ready" and version == "v3")      # v3 never becomes ready
        time.sleep(0.03 if self.path == "/" else 0)
        body = version.encode()
        self.send_response(200 if ok else 503)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args): pass

server = ThreadingHTTPServer(("127.0.0.1", port), App)
server.daemon_threads = False                            # let running answers finish
signal.signal(signal.SIGTERM, lambda *a: threading.Thread(target=server.shutdown).start())
server.serve_forever()
server.server_close()
"""


def start(port, version):
    return subprocess.Popen([sys.executable, "-c", APP, str(port), version])


def ask(port, path="/"):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        c.request("GET", path)
        r = c.getresponse()
        return r.status, r.read().decode()
    except OSError:
        return 0, "nobody"
    finally:
        c.close()


def ready(port, patience=2.0):
    end = time.time() + patience
    while time.time() < end:
        if ask(port, "/ready")[0] == 200:
            return True
        time.sleep(0.05)
    return False


def rollout(title, new, careful):
    copies = {BASE + i: start(BASE + i, "v1") for i in range(3)}
    assert all(ready(p) for p in copies)
    in_use, seen, stop, turn = list(copies), [], threading.Event(), [0]         # in_use is the list of the balancer

    def customer():
        while not stop.is_set():
            turn[0] += 1
            seen.append(ask(in_use[turn[0] % len(in_use)]))

    people = [threading.Thread(target=customer) for _ in range(6)]
    for p in people:
        p.start()
    time.sleep(0.3)
    result = "finished"
    for i in range(3):
        old_port, new_port = BASE + i, BASE + 4 + i
        if not careful:
            copies.pop(old_port).send_signal(signal.SIGKILL)       # pull the plug
            copies[old_port] = start(old_port, new)                # the balancer knows nothing of all this
            time.sleep(0.8)
            continue
        copies[new_port] = start(new_port, new)                    # one more copy, so that nobody is missing
        if not ready(new_port):
            result = "stopped, the new copy never became ready"
            break
        in_use.append(new_port)
        in_use.remove(old_port)                                    # no new customers for the old copy
        time.sleep(0.2)                                            # drain: answers that have begun may finish
        copies.pop(old_port).terminate()
    stop.set()
    for p in people:
        p.join()
    for c in copies.values():
        c.kill()
        c.wait()
    lost = sum(status != 200 for status, _ in seen)
    print(f"{title}: {result}")
    print(f"   answers from {sorted({who for s, who in seen if s == 200})}, failed: {f'{lost / len(seen):.0%}' if lost else 'none'}")


rollout("pull the plug             ", "v2", careful=False)
rollout("ready first, then drain   ", "v2", careful=True)
rollout("a version that is not well", "v3", careful=True)
