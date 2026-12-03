# 1.1 Fine tuning: when and how
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Clean a dataset
# Write clean(rows). rows is a list of [prompt, answer] pairs. Drop a row if the prompt or the
# answer is empty after removing spaces, or if the same pair appeared earlier. Return the kept rows
# in order.
# Hint: Use a set of (prompt, answer) tuples to spot duplicates.

def clean(rows):
    # your code here
    pass


# ================================================================== task 2: Find the early stopping point
# Write beststop(losses, patience). losses are validation losses for epochs 1, 2, 3 and so on. Track
# the best (lowest) loss. Stop when patience epochs in a row do not beat the best, or when the list
# ends. Return [best_epoch, stop_epoch].
# Hint: Reset the wait counter whenever a new best appears.

def beststop(losses, patience):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Clean a dataset", [('clean([["hi", "Hello!"], ["hi", "Hello!"], ["x", " "], ["where?", "Pune"]])', [['hi', 'Hello!'], ['where?', 'Pune']]), ('clean([])', []), ('clean([["", "a"], ["b", "c"]])', [['b', 'c']])]))
    results.append(check("Task 2: Find the early stopping point", [('beststop([1.9, 1.3, 1.05, 0.98, 1.01, 1.07, 1.15], 2)', [4, 6]), ('beststop([3.0, 2.0, 1.0], 1)', [3, 3]), ('beststop([1.0, 1.2, 0.9, 1.1], 1)', [1, 2])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
