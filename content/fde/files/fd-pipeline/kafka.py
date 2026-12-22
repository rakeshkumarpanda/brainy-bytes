# 4.7 Data pipelines for FDEs
# Example "kafka" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny Kafka in plain Python: a topic with partitions, keys, a consumer group, offsets and a crash
import zlib

PARTITIONS = 3
topic = [[] for _ in range(PARTITIONS)]              # each partition is an append only log

def produce(key, value):
    p = zlib.crc32(key.encode()) % PARTITIONS          # same key, same partition, so order per key holds
    topic[p].append({"key": key, "value": value, "offset": len(topic[p])})
    return p

for i, (k, v) in enumerate([("A1", "created"), ("B7", "created"), ("A1", "paid"), ("K9", "created"),
                            ("B7", "paid"), ("A1", "shipped"), ("K9", "paid"), ("D2", "created")]):
    produce(k, f"evt{i}:{v}")
for p, log in enumerate(topic):
    print(f"partition {p}: " + ", ".join(f"{m['offset']}:{m['key']} {m['value']}" for m in log))

committed = [0] * PARTITIONS                           # the group's committed offset per partition
done = set()                                           # an idempotent consumer remembers event ids
side_effects = []

def assign(consumers):
    return {c: [p for p in range(PARTITIONS) if p % len(consumers) == i] for i, c in enumerate(consumers)}

def consume(owner, parts, crash_after=None):
    handled = 0
    for p in parts:
        while committed[p] < len(topic[p]):
            m = topic[p][committed[p]]
            eid = m["value"].split(":")[0]
            if eid in done:
                print(f"  {owner} skips {eid}, already done (without this check it would run twice)")
            else:
                side_effects.append(eid)
                done.add(eid)
            handled += 1
            if crash_after is not None and handled == crash_after:
                print(f"  {owner} crashes after doing {eid} but before committing offset {committed[p]} of p{p}")
                return False
            committed[p] += 1                          # commit after the work: at least once
    return True

group = assign(["c1", "c2"])
print("assignment:", group)
consume("c1", group["c1"], crash_after=2)
group = assign(["c2"])                                 # rebalance: c2 takes over every partition
print("after rebalance:", group)
consume("c2", group["c2"])
print("committed offsets:", committed, " lag:", [len(topic[p]) - committed[p] for p in range(PARTITIONS)])
print("side effects:", len(side_effects), "for", sum(len(l) for l in topic), "messages, duplicates:",
      len(side_effects) - len(set(side_effects)))
