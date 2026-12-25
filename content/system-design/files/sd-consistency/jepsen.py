# 4.3 Consistency: what readers may expect
# Program "jepsen.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A tiny test in the style of Jepsen: real Redis servers, a slow line between them, and a check of the recorded history.
import os
import socket
import subprocess
import threading
import time

import redis

BASE = int(os.environ.get("SD_HTTP_PORT", "8500"))
FIRST, SECOND, LINE = BASE + 1, BASE + 2, BASE + 3
line = {"delay": 0.0, "cut": False}


def start(port, *more):
    p = subprocess.Popen(["redis-server", "--port", str(port), "--save", "", "--loglevel", "warning", *more],
                         stdout=subprocess.DEVNULL)
    r = redis.Redis(port=port, decode_responses=True)
    while True:
        try:
            r.ping()
            return p, r
        except redis.ConnectionError:
            time.sleep(0.02)


def carry(src, dst):
    """Pass bytes on, late or not at all. This is our network."""
    try:
        while data := src.recv(65536):
            time.sleep(line["delay"])
            while line["cut"]:
                time.sleep(0.01)
            dst.sendall(data)
    except OSError:
        pass


def proxy():
    s = socket.create_server(("127.0.0.1", LINE))
    while True:
        a, _ = s.accept()
        b = socket.create_connection(("127.0.0.1", FIRST))
        for pair in ((a, b), (b, a)):
            threading.Thread(target=carry, args=pair, daemon=True).start()


def linearizable(history):
    """The search from the lesson on linearizability, for one register."""
    def search(todo, value):
        if not todo:
            return True
        first_end = min(end for *_, end in todo)
        return any(search(todo - {op}, op[2] if op[1] == "write" else value) for op in todo
                   if op[3] <= first_end and (op[1] == "write" or op[2] == value))
    return search(frozenset(history), "0")


def test(name, read_from, pause):
    first.set("x", 0)
    first.wait(1, 3000)
    history, begin = [], time.monotonic()

    def client(who, steps):
        for wait, kind, server, value in steps:
            time.sleep(wait)
            t = time.monotonic()
            got = server.set("x", value) and value if kind == "write" else server.get("x")
            history.append((who, kind, str(got), round((t - begin) * 1000), round((time.monotonic() - begin) * 1000)))

    jobs = [("writer", [(0.05, "write", first, "1"), (0.30, "write", first, "2")]),
            ("reader", [(0.10, "read", read_from[0], None), (pause, "read", read_from[1], None), (0.35, "read", read_from[1], None)])]
    threads = [threading.Thread(target=client, args=j) for j in jobs]
    [t.start() for t in threads]
    [t.join() for t in threads]
    told = [f"{who} {kind}s {v}" for who, kind, v, *_ in sorted(history, key=lambda op: op[3])]
    print(f"{name}: {', '.join(told)}")
    print("   linearizable:", linearizable(history))


p1, first = start(FIRST)
threading.Thread(target=proxy, daemon=True).start()
p2, second = start(SECOND, "--replicaof", "127.0.0.1", str(LINE), "--repl-diskless-sync-delay", "0")
while second.info("replication")["master_link_status"] != "up":
    time.sleep(0.05)
try:
    line["delay"] = 0.15
    test("all reads from the primary ", (first, first), 0.05)
    test("reads from both servers    ", (first, second), 0.05)

    first.set("n", 0)
    first.wait(1, 3000)
    line["cut"] = True                         # the line breaks, and the primary goes on confirming
    confirmed = [n for n in range(1, 11) if first.rpush("orders", n)]
    second.replicaof("NO", "ONE")              # an operator, or a watchman, makes the replica the new primary
    kept = second.lrange("orders", 0, -1)
    print(f"failover during a cut: {len(confirmed)} orders confirmed, {len(kept)} on the new primary")
finally:
    p1.kill()
    p2.kill()
