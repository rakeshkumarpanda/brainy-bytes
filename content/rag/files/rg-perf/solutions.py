# 1.2 Speed and cost
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Time to first word
# Write first_word_ms(serial, parallel). serial is a list of stage times that run one after another.
# parallel is a list of stage times that all run at the same time, as one more stage. Return the
# total.
# Why it works: This is the budget program as a function.

def first_word_ms(serial, parallel):
    return sum(serial) + (max(parallel) if parallel else 0)


# ================================================================== task 2: Vector memory
# Write vector_gb(rows, dims, kind) using pgvector sizes: vector 4 × dims + 8 bytes, halfvec 2 ×
# dims + 8, bit dims // 8 + 8. Return GB (bytes / 1e9) rounded to 3 decimals.
# Why it works: Indexes need memory on top of this.

def vector_gb(rows, dims, kind):
    per = {"vector": 4 * dims + 8, "halfvec": 2 * dims + 8, "bit": dims // 8 + 8}[kind]
    return round(rows * per / 1e9, 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Time to first word", [('first_word_ms([30, 300, 600], [25, 35])', 965), ('first_word_ms([100], [])', 100), ('first_word_ms([], [5, 9, 7])', 9)]))
    results.append(check("Task 2: Vector memory", [('vector_gb(1000000, 768, "vector")', 3.08), ('vector_gb(1000000, 768, "halfvec")', 1.544), ('vector_gb(1000000, 768, "bit")', 0.104)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
