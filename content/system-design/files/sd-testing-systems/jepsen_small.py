# 6.9 Testing distributed systems
# Program "jepsen_small.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
import os
import random
import subprocess
import sys
import tempfile

STORE = """
import sys
path, mode = sys.argv[1:]
waiting = []
f = open(path, "a")
for line in sys.stdin:
    word, _, n = line.strip().partition(" ")
    if word == "read":
        f.write("".join(waiting)); f.flush(); waiting = []
        print(",".join(open(path).read().split()), flush=True)
        continue
    waiting.append(n + "\\n")
    if mode == "late" or len(waiting) == 5:          # late: write first, confirm afterwards
        f.write("".join(waiting)); f.flush(); waiting = []
    print("ok", flush=True)
"""


def start(path, mode):
    return subprocess.Popen([sys.executable, "-c", STORE, path, mode], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True)


def say(p, text):
    p.stdin.write(text + "\n")
    p.stdin.flush()
    return p.stdout.readline().strip()


def test(mode, seed):
    rng = random.Random(seed)
    path = os.path.join(tempfile.mkdtemp(), "store.txt")
    p, history = start(path, mode), []
    for n in range(1, 101):
        if rng.random() < 0.05:                              # the saboteur
            p.stdin.write(f"add {n}\n")
            p.stdin.flush()
            p.kill()                                         # no goodbye, the process is gone
            p.wait()
            history.append((n, "unknown"))                   # we do not know, and we say so
            p = start(path, mode)
        else:
            history.append((n, say(p, f"add {n}")))
    final = {int(x) for x in say(p, "read").split(",")}
    p.stdin.close()
    p.wait()
    return history, final


def examine(history, final):
    ok = {n for n, answer in history if answer == "ok"}
    unknown = {n for n, answer in history if answer == "unknown"}
    return {"confirmed": len(ok), "unknown": len(unknown), "lost": sorted(ok - final),
            "invented": sorted(final - ok - unknown)}


for mode in ("early", "late"):
    print(mode, examine(*test(mode, seed=7)))
