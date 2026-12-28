# 3.4 Encoding and schema evolution
# Example "jsontrap" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# JSON looks harmless. Four small surprises, and what each format weighs.
import json
import struct

order = {"id": 9007199254740993, "price": 0.1, "tags": ("new", "gift"), 7: "seven"}
text = json.dumps(order)
print(text)
print("same again?", json.loads(text) == order, "->", json.loads(text))

# JavaScript keeps every number as a 64 bit float. We let Python read whole numbers in the same way.
browser = json.loads(text, parse_int=float)
print(f"a browser reads the id as {browser['id']:.0f}")
print("sent as text it is safe:", json.loads('{"id": "9007199254740993"}')["id"])

try:
    json.dumps({"photo": b"\x89PNG"})
except TypeError as e:
    print("bytes:", e)

reading = {"sensor": 1201, "at": 1766620800, "celsius": 21.5}
as_text = json.dumps(reading, separators=(",", ":")).encode()
as_bytes = struct.pack("<iif", 1201, 1766620800, 21.5)       # two whole numbers and a float, 4 bytes each
print(len(as_text), "bytes as JSON,", len(as_bytes), "bytes packed:", as_bytes.hex(" "))
