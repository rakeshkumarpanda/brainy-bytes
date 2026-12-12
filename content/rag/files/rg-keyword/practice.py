# 1.2 Keyword search: inverted indexes, TF-IDF and BM25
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


# ================================================================== task 1: Build an inverted index
# Write inverted(pages). pages is a list of strings. Lower case each page and split on spaces.
# Return a dict that maps each word to a sorted list of the page numbers (starting at 0) that
# contain it, with no repeats.
# Hint: Loop over pages with enumerate and use a set of words per page.

def inverted(pages):
    # your code here
    pass


# ================================================================== task 2: Lucene IDF
# Write lucene_idf(n_docs, df) that returns ln(1 + (n_docs − df + 0.5) / (df + 0.5)) rounded to 4
# decimals. Use math.log.
# Hint: Follow the formula exactly, then round.

import math

def lucene_idf(n_docs, df):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build an inverted index", [('inverted(["a b", "b c"])', {'a': [0], 'b': [0, 1], 'c': [1]}), ('inverted(["Refund refund"])', {'refund': [0]}), ('inverted([])', {})]))
    results.append(check("Task 2: Lucene IDF", [('lucene_idf(4, 1)', 1.204), ('lucene_idf(10, 10)', 0.0465), ('lucene_idf(1000, 1)', 6.5033)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
