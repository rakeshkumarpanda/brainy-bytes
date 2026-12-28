# 8.8 Design video streaming and file sync
# Program "sync.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two laptops share a folder. The server keeps blocks by their fingerprint, and a list of files with numbers.
import hashlib
import json
import os
import random
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

PORT, BLOCK = int(os.environ.get("SD_HTTP_PORT", "8601")), 4096
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE block (hash text PRIMARY KEY, data bytea NOT NULL)")
db.execute("CREATE TABLE file (path text PRIMARY KEY, number bigint NOT NULL, blocks text[] NOT NULL)")
db.execute("CREATE SEQUENCE journal")
lock = threading.Lock()                                        # one connection for all requests


def commit(path, blocks, parent):
    have = {h for h, in db.execute("SELECT hash FROM block WHERE hash = ANY(%s)", (blocks,))}
    need = [h for h in dict.fromkeys(blocks) if h not in have]
    if need:
        return {"need": need}
    if parent == 0:                                            # a new file
        sql = "INSERT INTO file VALUES (%s, nextval('journal'), %s) ON CONFLICT DO NOTHING RETURNING number"
        row = db.execute(sql, (path, blocks)).fetchone()
    else:                                                      # only if nobody was faster than we
        sql = "UPDATE file SET blocks = %s, number = nextval('journal') WHERE path = %s AND number = %s RETURNING number"
        row = db.execute(sql, (blocks, path, parent)).fetchone()
    return {"number": row[0]} if row else {"conflict": True}


def changes(after):
    return db.execute("SELECT path, number, blocks FROM file WHERE number > %s ORDER BY number", (after,)).fetchall()


class Server(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        with lock:
            if self.path == "/block":
                db.execute("INSERT INTO block VALUES (%s, %s) ON CONFLICT DO NOTHING", (hashlib.sha256(data).hexdigest(), data))
                answer = b"{}"
            elif self.path.startswith("/block/"):
                answer = db.execute("SELECT data FROM block WHERE hash = %s", (self.path[7:],)).fetchone()[0]
            else:
                answer = json.dumps({"/commit": commit, "/changes": changes}[self.path](*json.loads(data))).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(answer)

    def log_message(self, *a):
        pass


def call(path, data=b""):
    return urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", data).read()


def ask(path, *args):
    return json.loads(call(path, json.dumps(args).encode()))


class Laptop:
    def __init__(self, name):
        self.name, self.disk, self.synced, self.seen, self.store = name, {}, {}, 0, {}

    def cut(self, path):
        parts = [self.disk[path][i:i + BLOCK] for i in range(0, len(self.disk[path]), BLOCK)]
        self.store.update({hashlib.sha256(p).hexdigest(): p for p in parts})
        return [hashlib.sha256(p).hexdigest() for p in parts]

    def up(self, path):
        blocks, sent = self.cut(path), 0
        while "need" in (r := ask("/commit", path, blocks, self.synced.get(path, 0))):
            for h in r["need"]:
                call("/block", self.store[h])
                sent += 1
        if "conflict" in r:
            copy = path.replace(".", f" (copy of {self.name}).")
            self.disk[copy] = self.disk.pop(path)
            print(f"  {self.name}: somebody was faster, my version becomes '{copy}'")
            return self.up(copy)
        self.synced[path] = r["number"]
        print(f"  {self.name} up   {path}: {len(blocks)} blocks, {sent} sent, number {r['number']}")

    def down(self):
        for path, number, blocks in ask("/changes", self.seen):
            self.seen = number
            if self.synced.get(path) == number:
                continue
            missing = [h for h in dict.fromkeys(blocks) if h not in self.store]
            self.store.update({h: call("/block/" + h) for h in missing})
            self.disk[path], self.synced[path] = b"".join(self.store[h] for h in blocks), number
            print(f"  {self.name} down {path}: {len(missing)} blocks fetched, number {number}")


server = ThreadingHTTPServer(("127.0.0.1", PORT), Server)
threading.Thread(target=server.serve_forever, daemon=True).start()
asha, bela = Laptop("asha"), Laptop("bela")
text = bytearray(random.Random(7).randbytes(40_000))

print("a new file");           asha.disk["plan.doc"] = bytes(text); asha.up("plan.doc"); bela.down()
print("one word changed");     text[9000:9005] = b"hello";          asha.disk["plan.doc"] = bytes(text); asha.up("plan.doc"); bela.down()
print("a copy of the file");   bela.disk["old.doc"] = bela.disk["plan.doc"]; bela.up("old.doc")
print("both change it while they are offline")
asha.disk["plan.doc"] = bytes(text) + b"from asha";  bela.disk["plan.doc"] = bytes(text) + b"from bela"
asha.up("plan.doc"); bela.up("plan.doc"); bela.down(); asha.down()
print("  equal:", asha.disk == bela.disk, sorted(asha.disk))
print("one letter put in at the front"); asha.disk["plan.doc"] = b"X" + asha.disk["plan.doc"]; asha.up("plan.doc")
server.shutdown()
