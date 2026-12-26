# 4.1 The trouble with distributed systems
# Program "frozen.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A program checks that it may work, is frozen by the operating system, and then works on without noticing.
import multiprocessing as mp
import os
import signal
import time


def worker(until, line, careful):
    """May work until a moment on the shared clock. Checks first, then writes."""
    if time.monotonic() < until:                      # the check: yes, I still have the right
        line.send("checked")
        a = time.monotonic()
        while time.monotonic() - a < 0.3:             # prepares the write. The freeze happens in here
            pass
        now = time.monotonic()
        if careful and now >= until:
            line.send(f"checked once more, {now - until:.1f} s too late, and did not write")
        else:
            late = now - until
            line.send(f"wrote {late:.1f} s after its right had ended" if late > 0 else "wrote in time")


def trial(freeze, careful):
    here, there = mp.Pipe()
    until = time.monotonic() + 1.0                    # the right lasts one second
    child = mp.Process(target=worker, args=(until, there, careful))
    child.start()
    here.recv()                                       # it has checked
    if freeze:
        os.kill(child.pid, signal.SIGSTOP)            # as a full garbage collection or a paused VM would do
        time.sleep(freeze)
        os.kill(child.pid, signal.SIGCONT)
    said = here.recv()
    child.join()
    return said


if __name__ == "__main__":
    print("not frozen:             ", trial(0, False))
    print("frozen for 2 s:         ", trial(2, False))
    print("frozen, checks again:   ", trial(2, True))
