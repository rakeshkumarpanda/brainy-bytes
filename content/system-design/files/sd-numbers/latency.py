# 1.3 Latency numbers, percentiles and estimation
# Example "latency" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Peter Norvig's approximate timings, and the same numbers if 1 nanosecond lasted 1 second.
table = [
    ("L1 cache read", 0.5), ("main memory read", 100), ("send 2 KB over 1 Gbps", 20_000),
    ("read 1 MB from memory", 250_000), ("disk seek", 8_000_000),
    ("read 1 MB from disk", 20_000_000), ("US to Europe and back", 150_000_000),
]

def human(seconds):
    for unit, size in (("years", 31_536_000), ("days", 86_400), ("hours", 3_600), ("minutes", 60)):
        if seconds >= size:
            return f"{seconds / size:.1f} {unit}"
    return f"{seconds:.1f} seconds"

for name, ns in table:
    print(f"{name:24s} {ns:>13,} ns   like {human(ns)}")
