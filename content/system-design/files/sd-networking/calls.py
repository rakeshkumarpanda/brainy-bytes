# 1.2 Networking that changes designs
# Example "calls" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A checkout page makes six calls. Each needs some milliseconds and the results of other calls.
calls = {                       # name: (ms, calls it needs first)
    "user": (20, []),
    "cart": (30, ["user"]),
    "stock": (40, ["cart"]),
    "prices": (25, ["cart"]),
    "tax": (15, ["prices"]),
    "recommend": (60, ["user"]),
}

done = {}
for name, (ms, needs) in calls.items():
    start = max([done[n] for n in needs], default=0)   # wait for the slowest thing it needs
    done[name] = start + ms
    print(f"{name:10s} starts at {start:3d} ms, ready at {done[name]:3d} ms")
in_a_row = sum(ms for ms, _ in calls.values())
print(f"one after another {in_a_row} ms, as early as possible {max(done.values())} ms")
