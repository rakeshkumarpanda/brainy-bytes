# 3.4 Encoding and schema evolution
# Example "avro" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A small Avro: no names and no tags in the data. The reader needs the schema of the writer.
def number(n):                                 # zigzag, then seven bits at a time
    n = n << 1 if n >= 0 else (-n << 1) - 1
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    return bytes(out) + bytes([n])

def read_number(data, at):
    n = shift = 0
    while True:
        byte = data[at]
        n |= (byte & 127) << shift
        at, shift = at + 1, shift + 7
        if byte < 128:
            return (n >> 1 if n % 2 == 0 else -(n + 1 >> 1)), at

def write(record, schema):
    out = b""
    for name, kind, *_ in schema:              # the order of the schema is the order of the bytes
        value = record[name]
        out += number(value) if kind == "int" else number(len(value.encode())) + value.encode()
    return out

def read(data, writer, reader):
    found, at = {}, 0
    for name, kind, *_ in writer:              # walk through the bytes with the writer's schema
        value, at = read_number(data, at)
        if kind == "string":
            value, at = data[at:at + value].decode(errors="replace"), at + value
        found[name] = value
    result = {}
    for name, kind, *default in reader:        # then answer in the shape that the reader expects
        if name in found:
            result[name] = found[name]
        elif default:
            result[name] = default[0]
        else:
            raise ValueError(f"no value and no default for {name}")
    return result

print("spec example:", write({"a": 27, "b": "foo"}, [("a", "int"), ("b", "string")]).hex(" "))
v1 = [("id", "int"), ("name", "string")]
v2 = [("id", "int"), ("name", "string"), ("city", "string", "unknown")]
v3 = [("name", "string"), ("id", "int"), ("age", "int")]
old, new = write({"id": 27, "name": "Asha"}, v1), write({"id": 27, "name": "Asha", "city": "Pune"}, v2)
print("old data, new reader:", read(old, v1, v2))
print("new data, old reader:", read(new, v2, v1))
try:
    read(old, v1, v3)
except ValueError as e:
    print("a new field without a default:", e)
swapped = [("name", "string"), ("id", "int")]
print("read with the wrong schema:", read(write({"id": 2, "name": "Asha"}, v1), swapped, v1))
