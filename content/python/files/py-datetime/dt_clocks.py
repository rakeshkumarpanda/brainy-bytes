# 6.5 Dates, times and time zones
# Example "dt_clocks" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

import time
from datetime import datetime, UTC

print(time.gmtime(0)[:3])                      # the Unix epoch: 1 January 1970, UTC
stamp = 1_800_000_000                          # seconds since the epoch
print(datetime.fromtimestamp(stamp, UTC))
print(datetime(2026, 12, 15, tzinfo=UTC).timestamp())

start = time.perf_counter()                    # a stopwatch: only differences matter
total = sum(i * i for i in range(100))
took = time.perf_counter() - start
print(total, took > 0)

m1 = time.monotonic()                          # never jumps back, even if the clock is changed
time.sleep(0.05)
print(time.monotonic() - m1 >= 0.05)
print(2**31 - 1, datetime.fromtimestamp(2**31 - 1, UTC))   # the year 2038 limit of 32 bit time
