# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Program "sse.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Server-sent events over one open HTTP answer. The line breaks once, and the client goes on where it stopped.
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
log = [f"order 12 is {s}" for s in ("paid", "packed", "on the way", "at the door", "delivered")]


class Api(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        start = int(self.headers.get("Last-Event-ID", 0))      # 0 for somebody new
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.close_connection = True
        try:
            self.wfile.write(b"retry: 2000\n\n")                # try again after 2 seconds
            for number in range(start + 1, len(log) + 1):
                time.sleep(0.05)                               # in real life: wait until something happens
                self.wfile.write(f"id: {number}\ndata: {log[number - 1]}\n\n".encode())
            self.wfile.write(b": nothing new, but the line is alive\n\n")
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


def listen(last, stop_after=None):
    s = socket.create_connection(("127.0.0.1", PORT), timeout=5)
    head = f"GET /orders/12/events HTTP/1.1\r\nHost: shop.example\r\nAccept: text/event-stream\r\n"
    s.sendall((head + (f"Last-Event-ID: {last}\r\n" if last else "") + "\r\n").encode())
    lines = s.makefile("r", encoding="utf-8")
    while lines.readline().strip():                            # skip the headers
        pass
    event, got = {}, 0
    for line in lines:
        line = line.rstrip("\n")
        if line.startswith(":"):
            print("   a comment:", line[1:].strip())
        elif line:
            field, _, value = line.partition(": ")
            event[field] = value
        elif "data" in event:                                  # an empty line ends the event
            last = event["id"]
            print(f"   event {last}: {event['data']}")
            event, got = {}, got + 1
            if got == stop_after:
                print("   the tunnel begins, the line is dead")
                break
    s.close()
    return last


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("first connection")
last = listen(None, stop_after=2)
print(f"second connection, with Last-Event-ID: {last}")
last = listen(last)
print("last event seen:", last)
server.shutdown()
