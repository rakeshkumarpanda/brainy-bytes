# 4.1 The trouble with distributed systems
# Program "lost_reply.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The money moves, and the answer gets lost. What does the client know, and what may it do?
import http.client, json, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
balance = {"asha": 1000}
answers = {}                                  # request key -> the answer that was given for it
lose_reply = set()                            # numbers of the requests whose answer gets lost
seen = 0


class Bank(BaseHTTPRequestHandler):
    def do_POST(self):
        global seen
        seen += 1
        number = seen
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = self.headers.get("Request-Key")
        if key in answers:
            text = answers[key]               # done before: repeat the old answer, do nothing else
        else:
            balance["asha"] -= order["amount"]
            text = json.dumps({"left": balance["asha"]})
            if key:
                answers[key] = text
        if number in lose_reply:
            self.close_connection = True      # the work is done, and the line breaks
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text.encode())

    def log_message(self, *args):
        pass


def pay(amount, key=None):
    line = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
    headers = {"Request-Key": key} if key else {}
    try:
        line.request("POST", "/pay", json.dumps({"amount": amount}), headers)
        return "answer " + line.getresponse().read().decode()
    except (TimeoutError, ConnectionError, http.client.HTTPException) as e:
        return "no answer (" + type(e).__name__ + ")"
    finally:
        line.close()


server = ThreadingHTTPServer(("127.0.0.1", PORT), Bank)
threading.Thread(target=server.serve_forever, daemon=True).start()

print("1. never reached:  ", end=" ")
try:
    http.client.HTTPConnection("127.0.0.1", PORT + 1, timeout=2).connect()
except ConnectionRefusedError:
    print("refused, so nothing happened. Balance", balance["asha"])

lose_reply.add(1)
print("2. pay 100:        ", pay(100), "| balance on the server", balance["asha"])
print("   tried again:    ", pay(100), "| balance on the server", balance["asha"])

balance["asha"] = 1000
lose_reply.add(3)
print("3. pay 100 with key", pay(100, "order-7"), "| balance on the server", balance["asha"])
print("   tried again:    ", pay(100, "order-7"), "| balance on the server", balance["asha"])
print("   a new order:    ", pay(100, "order-8"), "| balance on the server", balance["asha"])
server.shutdown()
server.server_close()
