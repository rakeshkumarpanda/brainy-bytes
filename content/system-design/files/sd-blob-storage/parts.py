# 2.4 Object and blob storage
# Program "parts.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small object store that accepts a file in parts. The connection breaks once, and only one part is sent again.
import hashlib
import http.client
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
MB = 1024 * 1024
PART = 5 * MB
objects, uploads = {}, {}                                   # finished objects, and uploads that are still open
received = 0
break_once = {3}                                            # part 3 breaks the first time


class Store(BaseHTTPRequestHandler):
    def reply(self, status, data=b""):
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def ask(self):
        u = urlparse(self.path)
        return u.path, {k: v[0] for k, v in parse_qs(u.query, keep_blank_values=True).items()}

    def do_POST(self):
        path, q = self.ask()
        if "uploads" in q:                                  # step 1: open an upload
            uploads["u1"] = {}
            return self.reply(200, b"u1")
        listed = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        parts = uploads[q["uploadId"]]                      # step 3: put the parts together
        if any(n not in parts or hashlib.md5(parts[n]).hexdigest() != tag for n, tag in listed):
            return self.reply(400, b"a part is missing or different")
        objects[path] = b"".join(parts[n] for n, _ in listed)
        del uploads[q["uploadId"]]
        self.reply(200, hashlib.sha256(objects[path]).hexdigest().encode())

    def do_PUT(self):                                       # step 2: one part, in any order
        global received
        path, q = self.ask()
        n, size = int(q["partNumber"]), int(self.headers["Content-Length"])
        if n in break_once:
            break_once.discard(n)
            received += len(self.rfile.read(size // 2))
            self.close_connection = True
            return self.connection.close()                  # half of the part has arrived, then silence
        data = self.rfile.read(size)
        received += len(data)
        if hashlib.md5(data).hexdigest() != self.headers["X-MD5"]:
            return self.reply(400, b"damaged on the way")
        uploads[q["uploadId"]][n] = data
        self.reply(200, hashlib.md5(data).hexdigest().encode())

    def do_GET(self):
        path, q = self.ask()
        self.reply(200 if path in objects else 404, objects.get(path, b"no such object"))

    def log_message(self, *args):
        pass


def call(method, path, body=b"", headers={}):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
    c.request(method, path, body=body, headers=headers)
    r = c.getresponse()
    return r.status, r.read()


server = ThreadingHTTPServer(("127.0.0.1", PORT), Store)
threading.Thread(target=server.serve_forever, daemon=True).start()
video = b"".join(hashlib.sha256(str(i).encode()).digest() for i in range(22 * MB // 32))
print(f"the video has {len(video) // MB} MB")
upload = call("POST", "/video.mp4?uploads")[1].decode()
tags = []
for n in range(1, -(-len(video) // PART) + 1):
    piece = video[(n - 1) * PART:n * PART]
    for attempt in (1, 2, 3):
        try:
            status, tag = call("PUT", f"/video.mp4?partNumber={n}&uploadId={upload}", piece, {"X-MD5": hashlib.md5(piece).hexdigest()})
            print(f"  part {n}, {len(piece) // MB} MB, attempt {attempt}: {status}")
            tags.append((n, tag.decode()))
            break
        except (OSError, http.client.HTTPException):
            print(f"  part {n}, attempt {attempt}: the connection broke")
print("before the last step:", call("GET", "/video.mp4")[0])
status, digest = call("POST", f"/video.mp4?uploadId={upload}", json.dumps(tags).encode())
print("complete:", status, " after it:", call("GET", "/video.mp4")[0])
print("same content:", digest.decode() == hashlib.sha256(video).hexdigest())
print(f"sent {received / MB:.1f} MB for a file of {len(video) // MB} MB")
server.shutdown()
server.server_close()
