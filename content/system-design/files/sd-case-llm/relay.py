# 8.12 Design an LLM gateway and the path to the GPU
# Program "relay.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A gateway that passes on words while they are made. Three fake models on real sockets: one refuses, one hangs, one works.
import itertools
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

made = {}                                                      # how many words each request cost at the model


class Quiet(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def body(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def begin(self, code):
        self.send_response(code)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

    def event(self, kind, data):
        self.wfile.write(f"event: {kind}\ndata: {json.dumps(data)}\n\n".encode())


class Model(Quiet):                                            # writes a word every 20 ms
    def do_POST(self):
        ask = self.body()
        if self.server.kind == "refuses":
            return self.begin(503)
        if self.server.kind == "hangs":
            return time.sleep(1.5)
        self.begin(200)
        try:
            for n in range(1, ask["words"] + 1):
                time.sleep(0.02)
                if n == ask.get("breaks_at"):
                    return                                     # the machine is gone in the middle of a sentence
                made[ask["id"]] = n
                self.event("word", f"w{n}")
            self.event("end", {"words": n})
        except OSError:                                        # nobody listens any more
            pass


def events(answer):
    kind = None
    for line in answer:
        name, _, value = line.decode().strip().partition(": ")
        if name == "event":
            kind = value
        elif name == "data":
            yield kind, json.loads(value)


def post(port, ask, timeout=5):
    q = urllib.request.Request(f"http://127.0.0.1:{port}/", json.dumps(ask).encode())
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=timeout)


class Gateway(Quiet):
    def do_POST(self):
        ask, tried = self.body(), []
        for name, port in models:
            try:
                answer = post(port, ask, timeout=0.4)          # wait 0.4 s for the beginning, then try the next one
                stream = events(answer)
                first = next(stream)
                break
            except (urllib.error.URLError, OSError, StopIteration) as e:
                tried.append(name)
        else:
            return self.begin(503)
        self.begin(200)
        self.event("model", {"name": name, "tried": tried})
        gone, last = False, first
        for last in itertools.chain([first], stream):
            try:
                if not gone:
                    self.event(*last)
            except OSError:                                    # the reader has left
                if ask.get("cancel", True):
                    return answer.close()                      # so the model must stop as well
                gone = True
        if last[0] != "end" and not gone:
            self.event("error", "the answer broke off, please ask again")


def serve(cls, kind=""):
    s = ThreadingHTTPServer(("127.0.0.1", 0), cls)
    s.kind, s.daemon_threads = kind, True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_port


models = [(k, serve(Model, k)) for k in ("refuses", "hangs", "works")]
door = serve(Gateway)


def client(**ask):
    start, words, first = time.monotonic(), 0, None
    with post(door, ask) as answer:
        for kind, data in events(answer):
            if kind == "model":
                print(f"  answered by {data['name']}, tried before: {data['tried']}")
            if kind == "word":
                words, first = words + 1, first or time.monotonic() - start
            if kind in ("end", "error"):
                print(f"  {kind}: {data}")
            if words == ask.get("leaves_after"):
                print("  the reader closes the window after", words, "words")
                break
    return words, first, time.monotonic() - start


print("a long answer")
words, first, whole = client(id="long", words=100)
print(f"  first word after {first:.1f} s, all {words} words after {whole:.1f} s")
models.sort(key=lambda m: m[0] != "works")                     # the gateway has learned who works
print("the same, asked again")
words, first, whole = client(id="again", words=100)
print(f"  first word after {first:.2f} s, all {words} words after {whole:.1f} s")
for cancel in (False, True):
    print("a reader who leaves,", "and the model is stopped" if cancel else "and nobody tells the model")
    client(id=f"left {cancel}", words=100, leaves_after=5, cancel=cancel)
    time.sleep(2.6)
    print("  words made by the model:", made[f"left {cancel}"])
print("a machine that dies after 7 words")
words, _, _ = client(id="broken", words=100, breaks_at=8)
print("  words that the reader got:", words)
