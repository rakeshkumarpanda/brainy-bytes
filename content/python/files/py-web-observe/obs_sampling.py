# 2.2 Observability for Python web services: logs, metrics, traces, load
# Example "obs_sampling" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Which traces to keep. Keeping 1 percent by chance loses nearly every error. Deciding at the end keeps what matters.
import random

random.seed(3)
traces = []
for i in range(100_000):                                   # one hour of a small service
    slow, error = random.random() < 0.002, random.random() < 0.0005
    traces.append({"id": random.getrandbits(128), "ms": 2500 if slow else 40, "error": error})


def head(t):
    """Decide at the start, from the id alone. Every service makes the same choice without asking."""
    return t["id"] % 100 == 0


def tail(t):
    """Decide at the end, when the whole trace is known: all errors, all slow ones, and 1 percent of the rest."""
    return t["error"] or t["ms"] > 1000 or t["id"] % 100 == 0


errors = sum(t["error"] for t in traces)
slow = sum(t["ms"] > 1000 for t in traces)
print(f"all traces: {len(traces):,}, with an error: {errors}, slow: {slow}")
for name, rule in (("at the start", head), ("at the end", tail)):
    kept = [t for t in traces if rule(t)]
    print(f"decided {name:12} kept {len(kept):5,}  errors kept {sum(t['error'] for t in kept):2} of {errors}  "
          f"slow kept {sum(t['ms'] > 1000 for t in kept):3} of {slow}")
