# 2.6 Rate limiting and load shedding
# Program "polite.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A server with a limit and two clients that each need 10 answers. One reads the waiting time, one does not.
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8000"))
SIZE, RATE = 4, 2                                        # 4 at once, then 2 per second
buckets, lock = {}, threading.Lock()


class Shop(BaseHTTPRequestHandler):
    wbufsize = -1                                        # headers and body leave together

    def do_GET(self):
        who, now = self.headers["X-Api-Key"], time.monotonic()
        with lock:
            tokens, last = buckets.get(who, (SIZE, now))
            tokens = min(SIZE, tokens + (now - last) * RATE)
            ok = tokens >= 1
            buckets[who] = (tokens - 1 if ok else tokens, now)
        self.send_response(200 if ok else 429)
        if not ok:
            seconds = (1 - tokens) / RATE
            self.send_header("Retry-After", str(int(seconds) + 1))    # whole seconds, rounded up
        body = b"here you are" if ok else b"too many requests"
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def ask(who):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}/", headers={"X-Api-Key": who})
    try:
        with urllib.request.urlopen(request) as answer:
            return answer.status, None
    except urllib.error.HTTPError as e:
        return e.code, int(e.headers["Retry-After"])


def client(who, patient):
    good = refused = 0
    start = time.monotonic()
    while good < 10:
        status, seconds = ask(who)
        if status == 200:
            good += 1
        else:
            refused += 1
            time.sleep(seconds if patient else 0.01)
    return good, refused, time.monotonic() - start


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
for who, patient in (("patient", True), ("hasty", False)):
    good, refused, seconds = client(who, patient)
    shown = refused if patient else f"more than {refused // 100 * 100}"
    print(f"{who:8s} {good} answers, refused {shown} times, finished after about {round(seconds)} s")
server.shutdown()
