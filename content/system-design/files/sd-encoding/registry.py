# 3.4 Encoding and schema evolution
# Program "registry.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small schema registry over HTTP: it gives every schema a number and refuses changes that break readers.
import json
import os
import struct
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
schemas, history = [], []                                       # all schemas, and the numbers in order


def breaks(old, new):                                           # can a new reader read old data?
    known = {f["name"] for f in old["fields"]}
    return [f["name"] for f in new["fields"] if f["name"] not in known and "default" not in f]


class Registry(BaseHTTPRequestHandler):
    def answer(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_POST(self):
        new = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if new in schemas:                                      # known already: the same number again
            return self.answer(200, {"id": schemas.index(new)})
        if history and (bad := breaks(schemas[history[-1]], new)):
            return self.answer(409, {"error": f"not backward compatible: {', '.join(bad)} has no default"})
        schemas.append(new)
        history.append(len(schemas) - 1)
        self.answer(200, {"id": len(schemas) - 1})

    def do_GET(self):
        self.answer(200, schemas[int(self.path.rsplit("/", 1)[1])])

    def log_message(self, *args):
        pass


def call(path, body=None):
    data = json.dumps(body).encode() if body else None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", data) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


server = HTTPServer(("127.0.0.1", PORT), Registry)
threading.Thread(target=server.serve_forever, daemon=True).start()

v1 = {"name": "Order", "fields": [{"name": "id", "type": "int"}, {"name": "item", "type": "string"}]}
v2 = {"name": "Order", "fields": v1["fields"] + [{"name": "city", "type": "string"}]}
v3 = {"name": "Order", "fields": v1["fields"] + [{"name": "city", "type": "string", "default": "unknown"}]}
for name, schema in (("version 1", v1), ("city, no default", v2), ("city, default", v3)):
    print(f"{name:17s}", *call("/schemas", schema))

# A message carries one marker byte, the number of its schema in 4 bytes, and then the data.
number = call("/schemas", v3)[1]["id"]
message = b"\x00" + struct.pack(">I", number) + b"\x36\x08rice\x08Pune"
print("message:", message.hex(" "))
marker, found = struct.unpack(">bI", message[:5])
print("the reader asks for schema", found, "->", [f["name"] for f in call(f"/schemas/{found}")[1]["fields"]])
server.shutdown()
