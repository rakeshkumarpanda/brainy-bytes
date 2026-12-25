# 8.14 The low level design round
# Program "dead.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two employees move money between two boxes in opposite directions. Each needs both boxes at the same time.
import threading
import time


class Box:
    def __init__(self, name, cents):
        self.name, self.cents, self.lock = name, cents, threading.Lock()


def move(a, b, cents, in_order, answers):
    first, second = sorted((a, b), key=lambda box: box.name) if in_order else (a, b)
    with first.lock:
        time.sleep(0.05)                                   # enough time for the other one to take his first box
        if not second.lock.acquire(timeout=0.5):
            answers.append("gave up")
            return
        try:
            a.cents -= cents
            b.cents += cents
            answers.append("done")
        finally:
            second.lock.release()


for in_order in (False, True):
    north, south, answers = Box("north", 1000), Box("south", 1000), []
    jobs = [threading.Thread(target=move, args=(north, south, 300, in_order, answers)),
            threading.Thread(target=move, args=(south, north, 100, in_order, answers))]
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
    label = "always north first:" if in_order else "each his own order: "
    print(label, "at least one gave up" if "gave up" in answers else "both done",
          "" if not in_order else f"north {north.cents} south {south.cents}")
