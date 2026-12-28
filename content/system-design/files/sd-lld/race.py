# Program "race" in Python, from the Brainy Bytes System Design subject.

import threading
import time


class Lot:
    def __init__(self, free, guarded):
        self.free, self.inside = free, 0
        self.lock = threading.Lock() if guarded else None

    def enter(self):
        if self.lock is None:
            return self._look_then_take()
        with self.lock:                              # one at a time from here to the end of the block
            return self._look_then_take()

    def _look_then_take(self):
        if self.free <= 0:
            return False
        time.sleep(0.05)                             # printing the ticket. The others are not waiting
        self.free -= 1
        self.inside += 1
        return True


def rush(lot, cars):
    answers = []
    threads = [threading.Thread(target=lambda: answers.append(lot.enter())) for _ in range(cars)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return answers.count(True)


for guarded in (False, True):
    lot = Lot(1, guarded)
    print("with a lock:" if guarded else "without:", rush(lot, 8), "of 8 cars got the last spot")
