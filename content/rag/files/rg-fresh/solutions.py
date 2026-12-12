# 1.1 Keeping the index fresh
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


# ================================================================== task 1: Stale hours for a schedule
# Write stale_hours(edit, every). Syncs run at hour 0 and then every every hours. Return the hours
# from edit to the first sync strictly after it.
# Why it works: Swap in your own schedule to estimate old answers.

def stale_hours(edit, every):
    nxt = (edit // every + 1) * every
    return nxt - edit


# ================================================================== task 2: Plan a backfill
# Write batches(ids, size) that splits the ids still to backfill into lists of at most size, in
# order. Return the list of lists.
# Why it works: Small batches keep the database responsive during the backfill.

def batches(ids, size):
    return [ids[i:i + size] for i in range(0, len(ids), size)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Stale hours for a schedule", [('stale_hours(9, 24)', 15), ('stale_hours(9, 1)', 1), ('stale_hours(5, 4)', 3)]))
    results.append(check("Task 2: Plan a backfill", [('batches([1, 2, 3, 4, 5], 2)', [[1, 2], [3, 4], [5]]), ('batches([], 3)', []), ('batches([7], 10)', [[7]])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
