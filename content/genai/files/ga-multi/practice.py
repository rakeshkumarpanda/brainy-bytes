# 1.3 Multi agent systems and memory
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


# ================================================================== task 1: Compact a history
# Write compact(turns, limit, keep). turns is a list of token counts per turn. If the total is at
# most limit, or there are at most keep turns, return turns unchanged. Otherwise replace all but the
# last keep turns with one summary of 600 tokens and return the new list, summary first.
# Hint: Check the two easy cases first, then build the new list.

def compact(turns, limit, keep):
    # your code here
    pass


# ================================================================== task 2: Recall memories by tags
# Write recall(memories, request, k). memories is a list of [fact, tags]. Split request into lower
# case words (remove "?" and "."). Score each memory by how many of its tags are in those words.
# Return up to k facts with score above 0, highest score first, keeping the original order on ties.
# Hint: Score with set intersection, keep the index for stable ties, then sort.

def recall(memories, request, k):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Compact a history", [('compact([1500] * 8, 10000, 2)', [600, 1500, 1500]), ('compact([1000, 1000], 10000, 2)', [1000, 1000]), ('compact([5000, 6000], 10000, 2)', [5000, 6000]), ('compact([4000, 4000, 4000], 10000, 1)', [600, 4000])]))
    results.append(check("Task 2: Recall memories by tags", [('recall([["veg food", ["food", "dinner"]], ["after 9 am", ["flight"]]], "Book dinner food.", 2)', ['veg food']), ('recall([["a", ["x"]], ["b", ["x", "y"]]], "x y", 1)', ['b']), ('recall([["a", ["x"]]], "nothing", 3)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
