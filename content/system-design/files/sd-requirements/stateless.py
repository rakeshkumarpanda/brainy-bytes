# 1.4 Requirements, availability and scalability
# Program "stateless.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two app servers, six users, one crash. First the sessions live in the memory of each server, then in Redis.
import http.client
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import redis

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
PORTS = [PORT, PORT + 100]
store = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)


def app_server(port, shared):
    memory = {}                                        # the private memory of this one server

    class App(BaseHTTPRequestHandler):
        def do_GET(self):
            what, _, value = self.path.strip("/").partition("/")
            if what == "login":                        # value is the user name
                sid = uuid.uuid4().hex
                if shared:
                    store.set("session:" + sid, value, ex=1800)      # everyone can read it, for 30 minutes
                else:
                    memory[sid] = value
                self.answer(200, sid)
            else:                                      # /me/<session id>
                user = store.get("session:" + value) if shared else memory.get(value)
                self.answer(200, user) if user else self.answer(401, "please log in")

        def answer(self, status, text):
            self.send_response(status)
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text.encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), App)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def ask(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    return r.status, r.read().decode()


for shared in (False, True):
    print("sessions in", "Redis, shared by all servers" if shared else "the memory of each server")
    servers = {port: app_server(port, shared) for port in PORTS}
    users = {}
    for i, name in enumerate(["asha", "bilal", "chen", "dina", "emil", "farah"]):
        port = PORTS[i % 2]                            # the load balancer takes turns
        users[name] = (port, ask(port, "/login/" + name)[1])
    dead = servers.pop(PORTS[1])                      # the second server crashes
    dead.shutdown()
    dead.server_close()
    out = 0
    for name, (home, sid) in users.items():
        port = home if home in servers else PORTS[0]   # the load balancer uses a server that is alive
        status, text = ask(port, "/me/" + sid)
        moved = "moved" if port != home else "stays"
        out += status != 200
        print(f"  {name:6s} {moved}  -> {status} {text}")
    print(f"  logged out by the crash: {out} of {len(users)}")
    for s in servers.values():
        s.shutdown()
        s.server_close()
