# 3.4 Encoding and schema evolution
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Varints in both directions
# Write encode(numbers), which turns a list of whole numbers from 0 on into one bytes object, each
# number as a varint: seven bits in each byte, lowest group first, top bit 1 if more bytes follow.
# Then write decode(data), which returns the list again. If the data ends in the middle of a number,
# raise a ValueError. The function safe is given and is used by the tests.
# Why it works: The fourth test cuts a number in the middle, as a broken connection does. After the
# last byte the top bit has promised more, and nothing came. A decoder that gives back 22 here would
# hide the damage. Real libraries also limit the length to ten bytes, so that hostile data with
# endless top bits cannot keep a server busy.

def encode(numbers):
    out = bytearray()
    for n in numbers:
        while n > 127:
            out.append(n & 127 | 128)
            n >>= 7
        out.append(n)
    return bytes(out)


def decode(data):
    numbers, n, shift = [], 0, 0
    for byte in data:
        n |= (byte & 127) << shift
        if byte > 127:
            shift += 7
        else:
            numbers.append(n)
            n = shift = 0
    if shift:
        raise ValueError("the data ends inside a number")
    return numbers


def safe(data):
    try:
        return decode(data)
    except ValueError:
        return "broken"


# ================================================================== task 2: Find the changes that break a reader
# A schema is a dictionary from field name to a dictionary with type and, if there is one, default.
# Write breaks(writer, reader), which returns the sorted list of field names on which the reader
# fails: fields of the reader that the writer does not have and that have no default, and fields
# with a different type. A default of None counts as a default. Then write mode(old, new), which
# returns "FULL", "BACKWARD", "FORWARD" or "NONE".
# Why it works: The second test has a default of None. Whoever writes if not field.get("default")
# treats it as missing, and the same mistake hits 0 and the empty text. Ask whether the key is
# there, not whether its value is true. A real registry also knows that some types can be widened,
# such as int to long.

def breaks(writer, reader):
    bad = []
    for name, field in reader.items():
        if name not in writer:
            if "default" not in field:
                bad.append(name)
        elif writer[name]["type"] != field["type"]:
            bad.append(name)
    return sorted(bad)


def mode(old, new):
    backward = not breaks(old, new)
    forward = not breaks(new, old)
    if backward and forward:
        return "FULL"
    if backward:
        return "BACKWARD"
    return "FORWARD" if forward else "NONE"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Varints in both directions", [('encode([150]).hex()', '9601'), ('encode([0, 127, 128]).hex()', '007f8001'), ('decode(encode([5, 300, 2_000_000, 0]))', [5, 300, 2000000, 0]), ('safe(b"\\x96")', 'broken'), ('decode(b"")', [])]))
    results.append(check("Task 2: Find the changes that break a reader", [('breaks({"id": {"type": "int"}}, {"id": {"type": "int"}, "city": {"type": "string"}, "age": {"type": "int"}})', ['age', 'city']), ('breaks({"id": {"type": "int"}}, {"id": {"type": "string"}, "city": {"type": "string", "default": None}})', ['id']), ('mode({"id": {"type": "int"}}, {"id": {"type": "int"}, "city": {"type": "string", "default": ""}})', 'FULL'), ('mode({"id": {"type": "int"}, "mail": {"type": "string"}}, {"id": {"type": "int"}})', 'BACKWARD'), ('mode({"id": {"type": "int"}}, {"id": {"type": "int"}, "mail": {"type": "string"}})', 'FORWARD'), ('mode({"name": {"type": "string"}}, {"full_name": {"type": "string"}})', 'NONE')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
