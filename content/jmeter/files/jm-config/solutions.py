# 2.2 Configure JMeter: properties, variables, logs and plugins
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


# ================================================================== task 1: Which value wins?
# Write resolve(sources). sources is a list of dictionaries in the order JMeter reads them. Return
# one dictionary where a later value replaces an earlier one.
# Why it works: This is the rule behind jmeter.properties, user.properties, -q and -J.

def resolve(sources):
    out = {}
    for s in sources:
        out.update(s)
    return out


# ================================================================== task 2: Write __P
# Write P(props, text). text looks like ${__P(name,default)} or ${__P(name)}. Return the property
# value, or the default, or an empty string when there is no default.
# Why it works: JMeter does the same when it sees the function in a field.

def P(props, text):
    inner = text[len("${__P("):-2]
    name, _, default = inner.partition(",")
    return props.get(name, default)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which value wins?", [('resolve([{"users": "1"}, {"users": "10"}, {"users": "50"}])', {'users': '50'}), ('resolve([{"a": "1", "b": "2"}, {"b": "3"}])', {'a': '1', 'b': '3'}), ('resolve([])', {})]))
    results.append(check("Task 2: Write __P", [('P({"users": "4"}, "${__P(users,1)}")', '4'), ('P({}, "${__P(users,1)}")', '1'), ('P({}, "${__P(host)}")', ''), ('P({"host": "shop.local"}, "${__P(host,localhost)}")', 'shop.local')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
