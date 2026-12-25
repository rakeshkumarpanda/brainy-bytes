# 8.16 Mock interviews and the final exam
# Program "partner.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import json, os, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
ORDERS = [dict(id=i, version=1, cents=c) for i, c in enumerate([1200, 800, 2500, 400, 1900, 3000, 700], start=1)]
ORDERS.insert(5, dict(id=2, version=2, cents=950))       # order 2 was corrected and comes again
trouble = {2: 429, 4: 500}                               # the 2nd and the 4th request go wrong
count = 0

class Partner(BaseHTTPRequestHandler):
    def do_GET(self):
        global count
        count += 1
        status = trouble.get(count, 200)
        at = int(self.path.split("after=")[1])
        more = at + 3 < len(ORDERS)
        body = dict(orders=ORDERS[at:at + 3], next=at + 3 if more else None) if status == 200 else dict(error="try later")
        data = json.dumps(body).encode()
        self.send_response(status)
        if status == 429:
            self.send_header("Retry-After", "1")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *args): pass

def get(after):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/orders?after={after}", timeout=5) as r:
            return r.status, r.headers, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.headers, json.load(e)

def hasty():                                             # reads the first page, adds up, hopes
    status, headers, body = get(0)
    total = sum(o["cents"] for o in body["orders"])
    while body.get("next"):
        status, headers, body = get(body["next"])
        total += sum(o["cents"] for o in body.get("orders", []))
    return total

def careful(store):
    while store["after"] is not None:
        for attempt in range(5):
            status, headers, body = get(store["after"])
            if status == 200:
                break
            if status != 429 and status < 500:
                raise RuntimeError(f"our own mistake: {status}")
            wait = float(headers.get("Retry-After", 0.1 * 2 ** attempt))
            print(f"  {status}, waiting {wait} s")
            time.sleep(wait)
        else:
            raise RuntimeError("the partner is down, go on later from " + str(store["after"]))
        for o in body["orders"]:
            old = store["orders"].get(o["id"])
            if old is None or o["version"] > old["version"]:
                store["orders"][o["id"]] = o
        store["after"] = body["next"]                    # only now, after the page is stored
    return sum(o["cents"] for o in store["orders"].values())

server = HTTPServer(("127.0.0.1", PORT), Partner)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("hasty:  ", hasty(), "cents after", count, "requests")
count = 0
total = careful(store := {"after": 0, "orders": {}})
print("careful:", total, "cents after", count, "requests,", len(store["orders"]), "orders")
server.shutdown()
