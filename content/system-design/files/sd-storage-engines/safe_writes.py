# 3.3 Logs, LSM trees and B-trees
# Program "safe_writes.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# What does a safe write cost? 200 small records: one fsync for each of them, then one fsync for groups of 20.
import os
import tempfile
import time

path = os.path.join(tempfile.mkdtemp(), "log")
record = b"transaction 4711 committed".ljust(100)


def write_log(records, group):
    with open(path, "wb", buffering=0) as f:
        start = time.perf_counter()
        for i in range(1, records + 1):
            f.write(record)
            if i % group == 0:
                os.fsync(f.fileno())                 # wait until the disk says that it has the data
        return time.perf_counter() - start


def write_only(records):
    with open(path, "wb", buffering=0) as f:
        start = time.perf_counter()
        for _ in range(records):
            f.write(record)                          # the operating system has it, the disk perhaps not
        return time.perf_counter() - start


write_log(50, 1)                                     # warm up
one, grouped, unsafe = write_log(200, 1), write_log(200, 20), write_only(200)
print(f"one fsync for each record:   {one / 200 * 1e6:8,.1f} microseconds for each record")
print(f"one fsync for 20 records:    {grouped / 200 * 1e6:8,.1f} microseconds for each record")
print(f"no fsync, not safe:          {unsafe / 200 * 1e6:8,.1f} microseconds for each record")
