# 9.1 What is new in Python: from 3.12 to 3.15
# Example "wn_314b" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

import uuid
from compression import zstd                   # 3.14 (PEP 784): Zstandard in the standard library

data = ("order,city,amount\n" + "1042,Pune,450\n" * 200).encode()
packed = zstd.compress(data)
print(len(data), len(packed), zstd.decompress(packed) == data)

u = uuid.uuid7()                               # 3.14: UUID version 7 starts with a timestamp, so ids sort by time
print(u.version, len(str(u)))
ids = [uuid.uuid7() for _ in range(3)]
print(ids == sorted(ids))
