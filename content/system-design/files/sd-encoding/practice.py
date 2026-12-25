# 3.4 Encoding and schema evolution
# Practice tasks. Fill in each function, then run this file.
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
# Hint: n & 127 gives the lowest seven bits, n >> 7 removes them.

def encode(numbers):
    # your code here
    return b""


def decode(data):
    # your code here
    return []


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
# Hint: Backward: the old one writes and the new one reads. Forward: the other way round.

def breaks(writer, reader):
    # your code here
    return []


def mode(old, new):
    # your code here
    return "NONE"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Varints in both directions", [('encode([150]).hex()', '9601'), ('encode([0, 127, 128]).hex()', '007f8001'), ('decode(encode([5, 300, 2_000_000, 0]))', [5, 300, 2000000, 0]), ('safe(b"\\x96")', 'broken'), ('decode(b"")', [])]))
    results.append(check("Task 2: Find the changes that break a reader", [('breaks({"id": {"type": "int"}}, {"id": {"type": "int"}, "city": {"type": "string"}, "age": {"type": "int"}})', ['age', 'city']), ('breaks({"id": {"type": "int"}}, {"id": {"type": "string"}, "city": {"type": "string", "default": None}})', ['id']), ('mode({"id": {"type": "int"}}, {"id": {"type": "int"}, "city": {"type": "string", "default": ""}})', 'FULL'), ('mode({"id": {"type": "int"}, "mail": {"type": "string"}}, {"id": {"type": "int"}})', 'BACKWARD'), ('mode({"id": {"type": "int"}}, {"id": {"type": "int"}, "mail": {"type": "string"}})', 'FORWARD'), ('mode({"name": {"type": "string"}}, {"full_name": {"type": "string"}})', 'NONE')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
