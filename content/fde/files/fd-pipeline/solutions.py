# 4.7 Data pipelines for FDEs
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Pick a partition for a key
# Write partition_for(key, partitions). Add up the character codes of the key with ord, and return
# the total modulo partitions. This stand in hash keeps the rule that the same key always lands in
# the same partition.
# Why it works: Real clients use a stronger hash, but the rule is the same: one key, one partition,
# so its events stay in order.

def partition_for(key, partitions):
    return sum(ord(ch) for ch in key) % partitions


# ================================================================== task 2: Apply a type 2 change
# Write apply_scd2(rows, key, city, day). rows is a list of dicts with key, city, valid_from and
# valid_to, where valid_to is None for the current version. Find the current row for key. If its
# city equals city, return rows unchanged. Otherwise set its valid_to to day and append a new
# current row. If the key has no row yet, append one. Return the list.
# Why it works: This is the core of every type 2 snapshot, including the ones dbt builds for you.

def apply_scd2(rows, key, city, day):
    for r in rows:
        if r["key"] == key and r["valid_to"] is None:
            if r["city"] == city:
                return rows
            r["valid_to"] = day
            break
    rows.append({"key": key, "city": city, "valid_from": day, "valid_to": None})
    return rows


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick a partition for a key", [('partition_for("A1", 3)', 0), ('partition_for("A1", 3) == partition_for("A1", 3)', True), ('partition_for("B7", 4)', 1), ('partition_for("", 5)', 0)]))
    results.append(check("Task 2: Apply a type 2 change", [('apply_scd2([], "C1", "York", "2026-01-01")', [{'key': 'C1', 'city': 'York', 'valid_from': '2026-01-01', 'valid_to': None}]), ('apply_scd2([{"key": "C1", "city": "York", "valid_from": "2026-01-01", "valid_to": None}], "C1", "York", "2026-02-01")', [{'key': 'C1', 'city': 'York', 'valid_from': '2026-01-01', 'valid_to': None}]), ('apply_scd2([{"key": "C1", "city": "York", "valid_from": "2026-01-01", "valid_to": None}], "C1", "Leeds", "2026-03-01")', [{'key': 'C1', 'city': 'York', 'valid_from': '2026-01-01', 'valid_to': '2026-03-01'}, {'key': 'C1', 'city': 'Leeds', 'valid_from': '2026-03-01', 'valid_to': None}]), ('len(apply_scd2([{"key": "C2", "city": "Bath", "valid_from": "2026-01-01", "valid_to": None}], "C1", "Hull", "2026-01-05"))', 2)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
