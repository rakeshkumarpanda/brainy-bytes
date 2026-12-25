# 6.6 Anatomy of a production service
# Program "drain.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A real server process gets a real SIGTERM while requests arrive. A second copy takes over.
# The client plays the load balancer, and hears of the stop only half a second later.
import http.client
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Work(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        time.sleep(0.2)                                       # every request takes 0.2 s
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def serve(port, how):
    server = ThreadingHTTPServer(("127.0.0.1", port), Work)
    server.daemon_threads = False                             # threads may finish what they began

    def stop(signum, frame):
        if how == "at once":
            os._exit(1)                                       # gone, in the middle of everything
        threading.Thread(target=leave).start()

    def leave():
        if how == "wait and finish":
            time.sleep(0.8)                                   # the news needs time to spread
        server.shutdown()                                     # no new requests from now on

    signal.signal(signal.SIGTERM, stop)
    server.serve_forever()
    server.server_close()                                     # waits for the running threads


if len(sys.argv) > 1:
    serve(int(sys.argv[1]), sys.argv[2])
    sys.exit()


def ask(port, results):
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("GET", "/")
        c.getresponse().read()
        results.append("served")
    except ConnectionRefusedError:
        results.append("refused")
    except (ConnectionResetError, http.client.HTTPException, TimeoutError):
        results.append("cut off")


for how in ("at once", "finish", "wait and finish"):
    old, new = (subprocess.Popen([sys.executable, __file__, str(p), how]) for p in (PORT, PORT + 3))
    time.sleep(0.7)
    results, people, start, told = [], [], time.perf_counter(), False
    while time.perf_counter() - start < 1.5:
        now = time.perf_counter() - start
        if now > 0.4 and not told:
            old.send_signal(signal.SIGTERM)
            told = True
        target = PORT if now < 0.9 else PORT + 3               # the balancer knows it 0.5 s after the signal
        t = threading.Thread(target=ask, args=(target, results))
        t.start()
        people.append(t)
        time.sleep(0.05)
    for t in people:
        t.join()
    old.wait(timeout=5)
    new.kill()
    new.wait()
    lost = len(results) - results.count("served")
    print(f"{how:16s} refused: {'some' if results.count('refused') else 'none'}, cut off: "
          f"{'some' if results.count('cut off') else 'none'}, all requests served: {lost == 0}")
