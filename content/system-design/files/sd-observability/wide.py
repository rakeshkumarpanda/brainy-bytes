# 7.1 Observability: seeing inside a running system
# Example "wide" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same eight requests, once as sentences and once as events with fields.
sentences = [
    "order 71 done", "order 72 done", "could not finish order 73", "order 74 done",
    "ERROR order 75", "order 76 done", "order 77 done", "payment refused for 78",
]
keys = ["order", "status", "ms", "version", "country", "trace"]
rows = [(71, 200, 80, "v41", "DE", "a1"), (72, 200, 95, "v41", "IN", "b7"), (73, 500, 31, "v42", "IN", "c2"),
        (74, 200, 88, "v41", "US", "d9"), (75, 500, 29, "v42", "DE", "e4"), (76, 200, 90, "v41", "IN", "f0"),
        (77, 200, 85, "v42", "US", "a8"), (78, 500, 33, "v42", "IN", "b3")]
events = [dict(zip(keys, row)) for row in rows]

print("sentences with the word error:", sum("error" in s.lower() for s in sentences))
bad = [e for e in events if e["status"] >= 500]
print("events with status 500       :", len(bad))

for field in ("version", "country"):
    print("failures by", field)
    for value in sorted({e[field] for e in events}):
        group = [e for e in events if e[field] == value]
        print(f"  {value}: {sum(e in bad for e in group)} of {len(group)}")
print("traces to open:", [e["trace"] for e in bad])
