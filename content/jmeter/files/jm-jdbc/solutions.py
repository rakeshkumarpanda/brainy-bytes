# 2.3 Database testing with JDBC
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


# ================================================================== task 1: Rows into variables
# Write to_vars(names, rows). names is a list of variable names, where an empty string skips that
# column. rows is a list of tuples. Return a dictionary with name_# and name_1, name_2 and so on,
# all as text.
# Why it works: Exactly the rule from the JDBC Request reference.

def to_vars(names, rows):
    out = {}
    for col, name in enumerate(names):
        if not name:
            continue
        out[f"{name}_#"] = str(len(rows))
        for r, row in enumerate(rows, 1):
            out[f"{name}_{r}"] = str(row[col])
    return out


# ================================================================== task 2: Pool wait
# Write average_ms(threads, size, query_ms). All threads ask at once. size 0 means one connection
# per thread. Return the average time a thread sees, waiting plus query.
# Why it works: Pool 0 means nobody waits.

def average_ms(threads, size, query_ms):
    size = threads if size == 0 else min(size, threads)
    times = [(i // size) * query_ms + query_ms for i in range(threads)]
    return sum(times) / threads


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Rows into variables", [('to_vars(["a", "", "c"], [(1, 2, 3), (4, 5, 6)])', {'a_#': '2', 'a_1': '1', 'a_2': '4', 'c_#': '2', 'c_1': '3', 'c_2': '6'}), ('to_vars(["x"], [])', {'x_#': '0'})]))
    results.append(check("Task 2: Pool wait", [('average_ms(6, 2, 40)', 80.0), ('average_ms(4, 0, 40)', 40.0), ('average_ms(3, 1, 10)', 20.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
