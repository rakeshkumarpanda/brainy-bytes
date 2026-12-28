# 7.7 Compute, autoscaling and cost
# Program "functions.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A tiny function platform: it starts a process when no free one is there, keeps it warm, and uses it again.
import subprocess, sys, threading, time

WORKER = """
import sys, time
time.sleep(0.4)                    # load libraries, open connections: the start that somebody must wait for
print('ready', flush=True)
for line in sys.stdin:             # then one request after another
    time.sleep(0.1)
    print('done', flush=True)
"""

class Platform:
    def __init__(self, prepared=0):
        self.free, self.lock, self.started = [], threading.Lock(), 0
        for _ in range(prepared):
            self.free.append(self.start())

    def start(self):
        self.started += 1
        p = subprocess.Popen([sys.executable, "-c", WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        p.stdout.readline()                                 # wait until it says ready
        return p

    def call(self):
        with self.lock:
            p = self.free.pop() if self.free else None      # one request in one process at a time
        cold = p is None
        p = p or self.start()
        p.stdin.write("go\n"); p.stdin.flush()
        p.stdout.readline()
        with self.lock:
            self.free.append(p)
        return cold

    def close(self):
        for p in self.free:
            p.stdin.close(); p.wait()

def crowd(platform, n):
    results = []
    def one():
        t = time.perf_counter()
        cold = platform.call()
        results.append((cold, time.perf_counter() - t))
    threads = [threading.Thread(target=one) for _ in range(n)]
    for t in threads: t.start()
    for t in threads: t.join()
    return sum(c for c, _ in results), max(s for _, s in results)

for prepared in (0, 4):
    platform = Platform(prepared)
    print(f"{prepared} processes were started beforehand")
    for name, n in (("a first visitor", 1), ("the next one", 1), ("a crowd of 4", 4), ("the same crowd again", 4), ("a crowd of 6", 6)):
        cold, slowest = crowd(platform, n)
        print(f"   {name:21} cold starts: {cold}, slowest answer {'above' if slowest > 0.4 else 'below'} 0.4 s")
    print(f"   processes started in all: {platform.started}")
    platform.close()
