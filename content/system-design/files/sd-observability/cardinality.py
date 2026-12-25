# 7.1 Observability: seeing inside a running system
# Program "cardinality.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
import itertools
import tracemalloc
from array import array

SHOPS = [f"/api/v1/endpoint-{i}" for i in range(20)]
CODES = ["200", "400", "404", "500", "503"]
PODS = [f"orders-7c9f-{i:03d}" for i in range(10)]
USERS = [f"user-{i:06d}" for i in range(100)]          # only 100 of them, for this small test


def store(labels):
    """Create every series that these labels can produce and measure the memory."""
    tracemalloc.start()
    series = {}
    for values in itertools.product(*labels.values()):
        series[tuple(zip(labels, values))] = array("d", [0.0] * 60)      # the last hour, one value per minute
    used, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return len(series), used


labels = {}
each = 0
for name, values in (("route", SHOPS), ("status", CODES), ("pod", PODS), ("user", USERS)):
    labels[name] = values
    n, used = store(labels)
    each = used / n
    print(f"+ {name:7s} {len(values):4d} values   {n:8,d} series   about {round(used / 1000, -1):8,.0f} KB")

print(f"one series costs about {round(each, -2):.0f} bytes here")
real = 20 * 5 * 10 * 1_000_000
print(f"with a million real users: {real:,} series, about {real * each / 1e12:.1f} TB")
