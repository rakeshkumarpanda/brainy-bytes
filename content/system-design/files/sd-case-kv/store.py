# 8.11 Design a distributed key value store
# Program "store.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

N, W, R, NAMES = 3, 2, 2, "ABCDEF"


def call(port, path, body):                                    # one message to one machine, None if nobody answers
    ask = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode())
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=3) as r:
            return json.load(r)
    except (urllib.error.URLError, OSError):
        return None


def merge(versions):                                           # throw away every version that another one already knows
    out = []
    for v in versions:                                         # a version is [names of all versions behind it, value]
        if v not in out and not any(set(v[0]) < set(o[0]) for o in versions):
            out.append(v)
    return sorted(out, key=lambda v: v[1])


def node(me, ports, folder):
    path, data, hints = f"{folder}/{me}.log", {}, {}

    def take(owner, key, versions):
        if owner == me:
            data[key] = merge(data.get(key, []) + versions)
        else:
            hints.setdefault(owner, []).append([key, versions])      # kept apart for its real owner

    if os.path.exists(path):                                   # after a restart: read the own diary again
        for line in open(path):
            take(*json.loads(line))
    diary = open(path, "a")

    def keep(*what):
        take(*what)
        diary.write(json.dumps(what) + "\n")
        diary.flush()
        os.fsync(diary.fileno())                               # only now may we say yes

    def answer(path, q):
        if path == "/copy":
            keep(q.get("for", me), q["key"], q["versions"])
            return {"ok": True}
        if path == "/look":
            mine = data.get(q["key"], [])
            kept = [v for box in hints.values() for k, vs in box if k == q["key"] for v in vs]
            return merge(mine + kept) if q.get("hints") else mine
        if path == "/deliver":                                 # give the kept copies to owners that are back
            done = []
            for owner in list(hints):
                if all(call(ports[owner], "/copy", {"key": k, "versions": vs}) for k, vs in hints[owner]):
                    done.append(f"{me} gives {len(hints.pop(owner))} to {owner}")
            return done
        start = zlib.crc32(q["key"].encode()) % len(NAMES)     # here every machine has one piece of the ring
        walk = [NAMES[(start + i) % len(NAMES)] for i in range(len(NAMES))]
        homes, others = walk[:N], walk[N:]
        if path == "/homes":
            return homes
        if path == "/get":
            replies = [a for n in walk if (a := call(ports[n], "/look", {"key": q["key"], "hints": True})) is not None][:R]
            return merge([v for a in replies for v in a])
        new = q.get("context", []) + [f"{me}{time.time_ns()}"]  # /put: what the client had seen, and a new name
        said, copy = [], {"key": q["key"], "versions": [[new, q["value"]]]}
        for home in homes:
            if call(ports[home], "/copy", copy):
                said.append(home)
            elif not q.get("strict"):                          # the owner is silent: the next machine keeps it with a note
                other = next((o for o in others if call(ports[o], "/copy", copy | {"for": home})), None)
                if other:
                    others.remove(other)
                    said.append(f"{other} for {home}")
        return {"ok": len(said) >= W, "stored": said}

    class Web(BaseHTTPRequestHandler):
        def do_POST(self):
            text = json.dumps(answer(self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"]))))).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text)

        def log_message(self, *a):
            pass

    ThreadingHTTPServer(("127.0.0.1", ports[me]), Web).serve_forever()


if len(sys.argv) > 1:                                          # this process is one of the six machines
    node(sys.argv[1], json.loads(sys.argv[2]), sys.argv[3])

socks = [socket.create_server(("127.0.0.1", 0)) for _ in NAMES]     # six free ports
ports = {n: s.getsockname()[1] for n, s in zip(NAMES, socks)}
[s.close() for s in socks]
folder, proc = tempfile.mkdtemp(), {}


def start(n):
    proc[n] = subprocess.Popen([sys.executable, "-I", __file__, n, json.dumps(ports), folder])
    while call(ports[n], "/look", {"key": ""}) is None:
        time.sleep(0.05)


def kill(n):
    proc[n].send_signal(signal.SIGKILL)
    proc[n].wait()


try:
    [start(n) for n in NAMES]
    key = "cart:mia"
    homes = call(ports["A"], "/homes", {"key": key})
    front = next(n for n in NAMES if n not in homes)           # we always talk to a machine that will not be killed
    ask = lambda path, **q: call(ports[front], path, {"key": key} | q)
    values = lambda versions: [v for _, v in versions]
    print("homes of", key, "are", homes, "and we talk to", front)
    print("put tea:             ", ask("/put", value=["tea"]))
    context = ask("/get")[0][0]

    kill(homes[0]), kill(homes[1])
    print(f"\n{homes[0]} and {homes[1]} are killed")
    print("strict put:          ", ask("/put", value=["tea", "salt"], context=context, strict=True))
    print("put tea and milk:    ", ask("/put", value=["tea", "milk"], context=context))
    both = ask("/get")
    print("get:                 ", values(both))
    union, seen = sorted({x for v in values(both) for x in v}), sorted({n for names, _ in both for n in names})
    print("put the union:       ", ask("/put", value=union, context=seen))
    print("get:                 ", values(ask("/get")))

    start(homes[0]), start(homes[1])
    print(f"\n{homes[0]} and {homes[1]} are back")
    look = lambda: {n: values(call(ports[n], "/look", {"key": key})) for n in homes}
    print("what the homes hold: ", look())
    print("delivery:            ", [d for n in NAMES for d in call(ports[n], "/deliver", {})])
    print("what the homes hold: ", look())
finally:
    [p.kill() for p in proc.values()]
