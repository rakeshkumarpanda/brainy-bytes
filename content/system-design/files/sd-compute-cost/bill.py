# 7.7 Compute, autoscaling and cost
# Example "bill" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same work for one month, once as a function and once as containers.
# Prices of AWS for N. Virginia, read on 25 December 2026, in dollars. The free amounts are left out.
from math import ceil

GB_SECOND = 0.0000166667            # function: one GB of memory for one second
PER_REQUEST = 0.20 / 1_000_000      # function: every request
CORE_HOUR, GB_HOUR = 0.04048, 0.004445     # container: one core, one GB, for one hour
HOURS = 730                         # an average month

def function(rate, seconds, gb):
    requests = rate * 3600 * HOURS
    return requests * (seconds * gb * GB_SECOND + PER_REQUEST)

def containers(rate, seconds, at_once):
    busy = rate * seconds           # Little's law: requests in work at the same moment
    count = max(2, ceil(busy / at_once))
    return count, count * (1 * CORE_HOUR + 2 * GB_HOUR) * HOURS

for rate in (0.1, 1, 10, 15, 100):
    f = function(rate, 0.1, 1)
    n, c = containers(rate, 0.1, 20)
    print(f"{rate:5} per second: function {f:7.2f}, {n} containers {c:6.2f}, cheaper: {'function' if f < c else 'containers'}")

always_busy = 2 * GB_SECOND * 3600 * HOURS          # a function with 2 GB that never rests
_, two = containers(0, 0, 1)
print(f"2 GB, busy all month: function {always_busy:.2f}, one container {two / 2:.2f}")
print(f"equal when the function is busy {two / 2 / always_busy:.0%} of the time")
