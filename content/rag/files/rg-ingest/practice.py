# 6.1 Ingesting documents
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Remove a repeated header
# Write strip_header(pages). Each page is a string with lines separated by \n. If every page has the
# same first line, remove it from every page. Return the list of pages.
# Hint: Collect the first lines in a set. One value means a shared header.

def strip_header(pages):
    # your code here
    pass


# ================================================================== task 2: Sort files for a sync
# Write plan(stored, today). Both are dicts of source to hash. Return a dict with keys new, changed,
# gone, each a sorted list of sources.
# Hint: Three comprehensions over the two dicts.

def plan(stored, today):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Remove a repeated header", [('strip_header(["H\\na", "H\\nb"])', ['a', 'b']), ('strip_header(["H\\na", "X\\nb"])', ['H\na', 'X\nb']), ('strip_header(["T\\nx\\ny"])', ['x\ny'])]))
    results.append(check("Task 2: Sort files for a sync", [('plan({"a": "1", "b": "2"}, {"a": "1", "b": "3", "c": "4"})', {'new': ['c'], 'changed': ['b'], 'gone': []}), ('plan({"a": "1"}, {})', {'new': [], 'changed': [], 'gone': ['a']})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
