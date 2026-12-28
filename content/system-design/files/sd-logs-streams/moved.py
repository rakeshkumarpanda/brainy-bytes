# 5.1 Logs, Kafka and brokers
# Example "moved" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How many keys move to another partition when the number of partitions changes?
from zlib import crc32

keys = [f"order-{n}" for n in range(12000)]

def moved(old, new):
    return sum(crc32(k.encode()) % old != crc32(k.encode()) % new for k in keys)

for old, new in ((6, 7), (6, 8), (6, 12)):
    print(f"from {old} to {new:2d} partitions: {moved(old, new) / len(keys):.0%} of the keys move")
