# 8.8 Design video streaming and file sync
# Program "cdc.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
import hashlib
import random

dice = random.Random(1)
file = dice.randbytes(60_000)
gear = [dice.getrandbits(32) for _ in range(256)]        # one random number for each possible byte


def fixed(data, size=2048):
    return [data[i:i + size] for i in range(0, len(data), size)]


def by_content(data, low=512, high=8192):
    parts, start, h = [], 0, 0
    for i, byte in enumerate(data):
        h = ((h << 1) + gear[byte]) & 0xFFFFFFFF         # only the last 32 bytes have a say
        long_enough = i + 1 - start >= low
        if long_enough and h >> 21 == 0 or i + 1 - start == high:       # true for about 1 of 2,048 places
            parts.append(data[start:i + 1])
            start = i + 1
    if start < len(data):
        parts.append(data[start:])
    return parts


def again(cut, old, new):
    known = {hashlib.sha256(p).digest() for p in cut(old)}
    fresh = [p for p in cut(new) if hashlib.sha256(p).digest() not in known]
    return f"{len(cut(new))} blocks, {len(fresh)} to send, {sum(map(len, fresh))} bytes"


changes = {"one byte at the front": b"X" + file, "ten bytes in the middle": file[:30_000] + b"0123456789" + file[30_000:],
           "one byte replaced": file[:30_000] + b"X" + file[30_001:]}
for name, new in changes.items():
    print(name)
    print("   equal size:", again(fixed, file, new))
    print("   by content:", again(by_content, file, new))
