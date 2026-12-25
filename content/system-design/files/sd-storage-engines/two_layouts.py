# 3.3 Logs, LSM trees and B-trees
# Program "two_layouts.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 200,000 orders in two files: row after row, and column after column. One report needs only two of the columns.
import os
import random
import struct
import tempfile
import zlib

random.seed(7)
N = 200_000
COUNTRIES = [b"IN", b"DE", b"US", b"BR", b"JP"]
orders = []
for i in range(N):
    orders.append((1_000_000 + i,                               # order number, 8 bytes
                   20_000 + i // 2_000,                         # day, 4 bytes, the orders arrive in order of time
                   random.choices(COUNTRIES, [60, 15, 15, 7, 3])[0],      # 2 bytes
                   random.randint(100, 5_000),                  # amount, 4 bytes
                   random.getrandbits(256).to_bytes(32, "big")))          # a comment, 32 bytes of noise

folder = tempfile.mkdtemp()
row_path = os.path.join(folder, "rows")
with open(row_path, "wb") as f:
    for o in orders:
        f.write(struct.pack("<qi2si32s", *o))
names, formats = ["number", "day", "country", "amount", "comment"], ["<q", "<i", "2s", "<i", "32s"]
for j, (name, fmt) in enumerate(zip(names, formats)):
    with open(os.path.join(folder, name), "wb") as f:
        f.write(b"".join(struct.pack(fmt, o[j]) for o in orders))

size = {name: os.path.getsize(os.path.join(folder, name)) for name in names}
print(f"row file {os.path.getsize(row_path):,} bytes, column files {sum(size.values()):,} bytes")

data = open(row_path, "rb").read()                              # question: total amount for India
from_rows = sum(amount for _, _, country, amount, _ in struct.iter_unpack("<qi2si32s", data) if country == b"IN")
country = open(os.path.join(folder, "country"), "rb").read()
amount = struct.unpack(f"<{N}i", open(os.path.join(folder, "amount"), "rb").read())
from_columns = sum(a for i, a in enumerate(amount) if country[2 * i:2 * i + 2] == b"IN")
print("same answer:", from_rows == from_columns)
print(f"bytes read: rows {len(data):,}, columns {size['country'] + size['amount']:,}")

print("compressed with zlib")
print(f"  row file   {len(zlib.compress(data)) / len(data):6.1%} of its size")
for name in names:
    raw = open(os.path.join(folder, name), "rb").read()
    print(f"  {name:9s}  {len(zlib.compress(raw)) / len(raw):6.1%} of its size")
