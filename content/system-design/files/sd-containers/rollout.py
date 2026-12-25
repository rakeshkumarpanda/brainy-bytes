# 7.6 Containers and Kubernetes from zero
# Program "rollout.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A tiny Deployment and Service: three copies of a real web server are replaced while customers keep asking.
import http.client, os, subprocess, sys, threading, time

FIRST = int(os.environ.get("SD_HTTP_PORT", "8601"))

SERVER = """
import sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, version, warm_up = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
born = time.time()
class H(BaseHTTPRequestHandler):
    wbufsize = -1
    def do_GET(self):
        warm = time.time() - born > warm_up               # it loads its data first
        text = version.encode()
        self.send_response(200 if warm else 503)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
"""

def ask(port):
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
        c.request("GET", "/")
        r = c.getresponse()
        return r.status, r.read().decode()
    except OSError:
        return 0, ""

class Pod:
    count = 0
    def __init__(self, version):
        self.port, self.version = FIRST + Pod.count % 8, version
        Pod.count += 1
        self.process = subprocess.Popen([sys.executable, "-c", SERVER, str(self.port), version, "0.6"])
    def ready(self):
        return ask(self.port)[0] == 200                    # the readiness probe
    def wait_ready(self):
        while not self.ready():
            time.sleep(0.05)

def rollout(careful):
    pods = [Pod("v1") for _ in range(3)]
    for p in pods:
        p.wait_ready()
    listed = list(pods)                                    # the Service: who may get requests
    good, bad, going = {"v1": 0, "v2": 0}, 0, True

    def customers():
        nonlocal bad
        n = 0
        while going:
            n += 1
            status, text = ask(listed[n % len(listed)].port)
            if status == 200:
                good[text] += 1
            else:
                bad += 1
            time.sleep(0.01)

    t = threading.Thread(target=customers)
    t.start()
    for old in pods:                                       # one after another
        new = Pod("v2")
        if careful:
            new.wait_ready()                               # only a warm copy is put on the list
        listed[listed.index(old)] = new
        time.sleep(0.2)                                    # let running requests finish
        old.process.terminate()
        old.process.wait()
    time.sleep(0.3)
    going = False
    t.join()
    for p in listed:
        p.process.terminate()
        p.process.wait()
    return good, bad

for careful in (False, True):
    good, bad = rollout(careful)
    print("with a readiness probe:   " if careful else "without a readiness probe:",
          "served by v1 and by v2:", good["v1"] > 0 and good["v2"] > 0, "  failed requests:", "none" if bad == 0 else "dozens" if bad > 20 else bad)
