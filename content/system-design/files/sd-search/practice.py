# 2.7 Search and typeahead
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Write BM25 and sort the pages
# Write search(pages, question, k1, b). pages is a list of texts, question is a text. Words are
# separated by spaces, and everything is in small letters. Score each page with BM25 as in the third
# lesson. Return a list of pairs (position of the page, score rounded to 3 digits), the best first.
# Pages with a score of 0 are left out. If two pages have the same rounded score, the smaller
# position comes first. A word that appears twice in the question counts once.
# Hint: Compute the weight of each word once, before you go through the pages.

from math import log

def search(pages, question, k1=1.2, b=0.75):
    # your code here
    return []


# ================================================================== task 2: Merge the hits of the shards, with a bookmark
# Write next_page(shards, size, after). shards is a list of lists. Each inner list has the hits of
# one shard as pairs (score, page), the highest score first, and for equal scores the smaller page
# number first. after is None or the last hit that the user has seen, as such a pair. Return the
# next size hits over all shards in the same order. Take at most size hits from each shard.
# Hint: Turn a hit into something that sorts the right way: (minus score, page).

def next_page(shards, size, after=None):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write BM25 and sort the pages", [("search(['red teapot', 'teapot with red lid and cup', 'red red red scarf', 'green tea for two'], 'red teapot')", [(0, 1.32), (1, 0.872), (2, 0.56)]), ("search(['a b', 'a b'], 'b b')", [(0, 0.182), (1, 0.182)]), ("search(['a a a', 'a b c'], 'a', 0, 0.75)", [(0, 0.182), (1, 0.182)]), ("search(['x y'], 'z')", []), ("search([], 'red')", [])]))
    results.append(check("Task 2: Merge the hits of the shards, with a bookmark", [('next_page([[(9, 1), (5, 4)], [(8, 2), (7, 3)]], 2)', [(9, 1), (8, 2)]), ('next_page([[(9, 1), (5, 4)], [(8, 2), (7, 3)]], 2, (8, 2))', [(7, 3), (5, 4)]), ('next_page([[(5, 1), (5, 3)], [(5, 2), (4, 9)]], 2, (5, 1))', [(5, 2), (5, 3)]), ('next_page([[], [(1, 7)]], 5)', [(1, 7)]), ('next_page([[(3, 1)]], 2, (3, 1))', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
