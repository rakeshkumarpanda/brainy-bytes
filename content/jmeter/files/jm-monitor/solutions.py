# 2.2 Live monitoring with InfluxDB and Grafana
# Model solutions. Try practice.py first.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.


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


# ================================================================== task 1: Parse a line
# Write parse(line) for a line like jmeter,transaction=Home,statut=ok count=25,avg=22.5
# 1796347407613000000. Return a dictionary with tags (dict of text), fields (dict of float) and
# seconds (int).
# Why it works: Real lines can escape spaces with a backslash. This simple version is enough for
# most JMeter lines.

def parse(line):
    head, fields, stamp = line.split(" ")
    tags = dict(t.split("=") for t in head.split(",")[1:])
    vals = {k: float(v) for k, v in (f.split("=") for f in fields.split(","))}
    return {"tags": tags, "fields": vals, "seconds": int(stamp) // 10**9}


# ================================================================== task 2: Error percent per interval
# Write errors(rows). rows is a list of (count, countError) pairs, one per interval. Return a list
# of error percents rounded to 1 place, 0.0 when count is 0.
# Why it works: A Grafana panel does the same math live.

def errors(rows):
    return [round(100 * e / c, 1) if c else 0.0 for c, e in rows]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Parse a line", [('parse("jmeter,transaction=Home,statut=ok count=25,avg=22.5 1796347407613000000")', {'tags': {'transaction': 'Home', 'statut': 'ok'}, 'fields': {'count': 25.0, 'avg': 22.5}, 'seconds': 1796347407})]))
    results.append(check("Task 2: Error percent per interval", [('errors([(50, 3), (64, 4), (0, 0)])', [6.0, 6.2, 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
