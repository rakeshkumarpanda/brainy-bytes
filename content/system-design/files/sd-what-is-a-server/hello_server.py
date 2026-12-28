# 1.1 What happens when you open a link
# Program "hello_server.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A real web server in about 40 lines: it listens on a port, reads requests and answers them.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Kitchen(BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"Hello from the server. You asked for {self.path}\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("server saw:", self.command, self.path, "from", self.client_address[0])


server = ThreadingHTTPServer(("127.0.0.1", PORT), Kitchen)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("server is listening on 127.0.0.1 port", PORT)

conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
conn.request("GET", "/menu?table=7")
resp = conn.getresponse()
print("client got:", resp.status, resp.reason)
print("content type:", resp.getheader("Content-Type"))
print("body:", resp.read().decode().strip())
conn.close()

try:
    other = http.client.HTTPConnection("127.0.0.1", PORT + 1, timeout=2)
    other.request("GET", "/")
except ConnectionRefusedError:
    print("port", PORT + 1, "answered: connection refused, no program listens there")
server.shutdown()
server.server_close()
