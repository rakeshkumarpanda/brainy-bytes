# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Program "shop_api.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small REST API for orders, with real status codes and errors in the format of RFC 9457.
import http.client
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
orders = {1: {"id": 1, "cups": 2, "state": "paid"}}


class Problem(Exception):
    def __init__(self, status, kind, title, **more):
        self.status, self.body = status, {"type": f"https://shop.example/problems/{kind}", "title": title, "status": status, **more}


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def answer(self, status, body=None, kind="application/json", **headers):
        raw = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        if raw:
            self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def order(self):
        number = int(re.fullmatch(r"/orders/(\d+)", self.path)[1])
        if number not in orders:
            raise Problem(404, "no-such-order", "There is no such order", instance=self.path)
        return orders[number]

    def do_GET(self):
        self.answer(200, self.order())

    def do_POST(self):                                              # POST /orders makes a new order
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        except ValueError:
            raise Problem(400, "not-json", "The body is not valid JSON")
        errors = []
        if type(data.get("cups")) is not int or not 1 <= data["cups"] <= 20:
            errors.append({"field": "cups", "problem": "must be a whole number from 1 to 20"})
        if not data.get("town"):
            errors.append({"field": "town", "problem": "is missing"})
        if errors:
            raise Problem(422, "invalid-order", "The order has mistakes", errors=errors)
        number = max(orders) + 1
        orders[number] = {"id": number, "cups": data["cups"], "state": "new"}
        self.answer(201, orders[number], Location=f"/orders/{number}")

    def do_DELETE(self):
        order = self.order()
        if order["state"] == "paid":
            raise Problem(409, "already-paid", "A paid order cannot be deleted", detail="Ask for a refund.", state="paid")
        del orders[order["id"]]
        self.answer(204)

    def handle_one_request(self):                                   # one place that turns every Problem into an answer
        try:
            super().handle_one_request()
        except Problem as p:
            self.answer(p.status, p.body, "application/problem+json")

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()


def call(method, path, body=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request(method, path, body if isinstance(body, str) else json.dumps(body) if body else None)
    r = c.getresponse()
    text = r.read().decode()
    print(f"{method} {path}\n   {r.status} {r.reason}" + (f", Location {r.getheader('Location')}" if r.getheader("Location") else ""))
    if text:
        print("  ", text)


call("GET", "/orders/1")
call("POST", "/orders", {"cups": 3, "town": "Pune"})
call("GET", "/orders/2")
call("POST", "/orders", {"cups": 500})
call("POST", "/orders", "{cups: 3")
call("DELETE", "/orders/1")
call("DELETE", "/orders/2")
call("DELETE", "/orders/2")
server.shutdown()
