# 2.1 Load balancers, proxies and gateways
# Program "l4l7.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
import http.client
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
FRONT, APPS = BASE, [BASE + 100, BASE + 200]


class App(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"                      # keep the connection open between requests
    wbufsize = -1

    def do_GET(self):
        name = "A" if self.server.server_port == APPS[0] else "B"
        body = f"{name} sees client {self.headers.get('X-Forwarded-For', 'unknown, only the balancer')}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def pump(src, dst):                                    # copy bytes one way until the sender stops
    while data := src.recv(65536):
        dst.sendall(data)
    dst.close()


def layer4(listener):                                  # decides once per connection, never reads the content
    for i in range(2):
        client, _ = listener.accept()
        app = socket.create_connection(("127.0.0.1", APPS[i % 2]))
        threading.Thread(target=pump, args=(client, app), daemon=True).start()
        threading.Thread(target=pump, args=(app, client), daemon=True).start()


class Layer7(BaseHTTPRequestHandler):                  # reads each request and decides again
    protocol_version = "HTTP/1.1"
    wbufsize = -1
    turn = 0

    def do_GET(self):
        port = APPS[Layer7.turn % 2]
        Layer7.turn += 1
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("GET", self.path, headers={"X-Forwarded-For": self.client_address[0]})
        r = c.getresponse()
        body = r.read()
        c.close()
        self.send_response(r.status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def client(title):
    print(title)
    for n in (1, 2):
        c = http.client.HTTPConnection("127.0.0.1", FRONT, timeout=5)
        for r in range(3):
            c.request("GET", "/menu")
            print(f"  connection {n}, request {r + 1}: {c.getresponse().read().decode()}")
        c.close()


for port in APPS:
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), App).serve_forever, daemon=True).start()

listener = socket.create_server(("127.0.0.1", FRONT))
threading.Thread(target=layer4, args=(listener,), daemon=True).start()
client("layer 4 balancer")
listener.close()

front = ThreadingHTTPServer(("127.0.0.1", FRONT), Layer7)
threading.Thread(target=front.serve_forever, daemon=True).start()
client("layer 7 balancer")
