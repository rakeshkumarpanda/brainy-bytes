# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Program "poll.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three pieces of news in three seconds. A client that asks every half second against one whose question stays open.
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
news, arrived, requests = [], threading.Condition(), 0


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):                                          # /news?after=2&wait=10
        global requests
        q = parse_qs(urlparse(self.path).query)
        after, wait = int(q["after"][0]), float(q["wait"][0])
        with arrived:
            requests += 1
            arrived.wait_for(lambda: len(news) > after, timeout=wait)      # wait=0 answers at once
            body = json.dumps(news[after:]).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def writer():                                                  # something happens after 0.7, 1.3 and 2.8 seconds
    for pause, text in ((0.7, "goal"), (0.6, "goal"), (1.5, "end")):
        time.sleep(pause)
        with arrived:
            news.append({"text": text, "at": time.monotonic()})
            arrived.notify_all()                               # wake every open question


def reader(pause, wait):
    global requests
    news.clear()
    requests, seen, delays = 0, 0, []
    threading.Thread(target=writer).start()
    while seen < 3:
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30)
        c.request("GET", f"/news?after={seen}&wait={wait}")
        new = json.loads(c.getresponse().read())
        delays += [time.monotonic() - n["at"] for n in new]
        seen += len(new)
        time.sleep(pause)
    return requests, [round(d, 1) + 0.0 for d in delays]


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()
for name, pause, wait in (("ask every 0.5 s", 0.5, 0), ("ask every 0.1 s", 0.1, 0), ("long polling", 0, 10)):
    count, delays = reader(pause, wait)
    print(f"{name:16s} about {count:2d} requests, the news arrived {delays} s late")
server.shutdown()
