# 7.1 Observability: seeing inside a running system
# Program "profiler.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A sampling profiler in a few lines. A second thread looks 200 times a second at what the first one is doing.
import collections
import sys
import threading
import time


def tax(price):
    return sum(price * i % 7 for i in range(60))


def format_line(item):
    text = ""
    for i in range(400):                                   # builds a text letter by letter, a slow habit
        text += chr(65 + (item + i) % 26)
    return text


def report(items):
    total = 0
    for item in items:
        total += tax(item)
        format_line(item)
    return total


main = threading.get_ident()
seen = collections.Counter()
done = threading.Event()


def look():
    while not done.wait(0.005):
        frame, stack = sys._current_frames()[main], []
        while frame:
            if frame.f_code.co_name in ("tax", "format_line", "report"):
                stack.append(frame.f_code.co_name)
            frame = frame.f_back
        if stack:
            seen[" > ".join(reversed(stack))] += 1


watcher = threading.Thread(target=look)
watcher.start()
end = time.perf_counter() + 2
while time.perf_counter() < end:
    report(range(50))
done.set()
watcher.join()
total = sum(seen.values())
print("samples: about", round(total, -2))
for stack, n in seen.most_common():
    print(f"{n / total:5.0%}  {stack}")
