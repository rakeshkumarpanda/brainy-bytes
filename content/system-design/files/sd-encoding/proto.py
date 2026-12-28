# 3.4 Encoding and schema evolution
# Example "proto" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The wire format of Protocol Buffers by hand: numbers and texts, each with a tag in front.
def varint(n):
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)              # seven bits, and the top bit says: more follows
        n >>= 7
    out.append(n)
    return bytes(out)

def read_varint(data, at):
    n = shift = 0
    while True:
        byte = data[at]
        n |= (byte & 127) << shift
        at, shift = at + 1, shift + 7
        if byte < 128:
            return n, at

def encode(message, schema):                   # schema: name -> field number
    out = b""
    for name, value in message.items():
        if isinstance(value, int):
            out += varint(schema[name] << 3 | 0) + varint(value)
        else:
            raw = value.encode()
            out += varint(schema[name] << 3 | 2) + varint(len(raw)) + raw
    return out

def decode(data, schema):
    names = {number: name for name, number in schema.items()}
    message, unknown, at = {}, b"", 0
    while at < len(data):
        start = at
        tag, at = read_varint(data, at)
        number, kind = tag >> 3, tag & 7
        value, at = read_varint(data, at)
        if kind == 2:                          # the number was a length, the text follows
            value, at = data[at:at + value].decode(), at + value
        if number in names:
            message[names[number]] = value
        else:
            unknown += data[start:at]          # not in my schema: keep the bytes as they are
    return message, unknown

print("150 as a varint:", varint(150).hex(" "))
old = {"id": 1, "name": 2}
new = {"id": 1, "full_name": 2, "city": 4}     # renamed field 2, new field 4
data = encode({"id": 150, "full_name": "Asha", "city": "Pune"}, new)
print(len(data), "bytes:", data.hex(" "))
message, unknown = decode(data, old)
print("old program sees", message, "and keeps", unknown)
again = encode(message, old) + unknown
print("passed on, the new program reads", decode(again, new)[0])
print("new program reads old data:", decode(encode({"id": 7, "name": "Bilal"}, old), new)[0])
wrong = {"id": 1, "phone": 2}                  # somebody gives number 2 to another field
print("number 2 used again:", decode(data, wrong)[0])
