# 1.2 RAG end to end: from question to cited answer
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


# ================================================================== task 1: Build a numbered sources block
# Write sources_block(chunks). chunks is a list of strings. Return one string: the line <sources>,
# then one line per chunk as <source id="N">TEXT</source> with N from 1, then the line </sources>,
# joined by newlines.
# Hint: enumerate(chunks, 1) gives ids starting at 1.

def sources_block(chunks):
    # your code here
    pass


# ================================================================== task 2: Check citations
# Write citation_report(answer, n). Find every [number] in answer. Return a dict with "cited": the
# sorted list of distinct numbers, and "bad": the sorted list of distinct numbers outside 1 to n.
# Hint: A regex for [digits], then a set for distinct numbers.

import re

def citation_report(answer, n):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build a numbered sources block", [('sources_block(["A", "B"])', '<sources>\n<source id="1">A</source>\n<source id="2">B</source>\n</sources>'), ('sources_block([])', '<sources>\n</sources>')]))
    results.append(check("Task 2: Check citations", [('citation_report("Borrow 3 books [1]. Fine is 2 rupees [2][1].", 2)', {'cited': [1, 2], 'bad': []}), ('citation_report("See [4] and [0].", 3)', {'cited': [0, 4], 'bad': [0, 4]}), ('citation_report("No sources.", 3)', {'cited': [], 'bad': []})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
