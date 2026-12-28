# 2.7 Search and typeahead
# Model solutions. Try practice.py first.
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
# Why it works: The first test is the example that we did by hand. In the third k1 is 0, and the
# page with three a gets no more than the page with one. This solution reads all pages, so it is
# slow. With the inverted index of the first lesson you would only touch the pages in the lists of
# the words, and you would store f beside each number in the list.

from math import log

def search(pages, question, k1=1.2, b=0.75):
    if not pages:
        return []
    texts = [page.split() for page in pages]
    average = sum(len(t) for t in texts) / len(texts)
    scores = [0.0] * len(texts)
    for word in set(question.split()):
        n = sum(word in t for t in texts)
        idf = log(1 + (len(texts) - n + 0.5) / (n + 0.5))
        for i, t in enumerate(texts):
            f = t.count(word)
            if f:
                scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / average))
    hits = [(i, round(s, 3)) for i, s in enumerate(scores) if s > 0]
    return sorted(hits, key=lambda hit: (-hit[1], hit[0]))


# ================================================================== task 2: Merge the hits of the shards, with a bookmark
# Write next_page(shards, size, after). shards is a list of lists. Each inner list has the hits of
# one shard as pairs (score, page), the highest score first, and for equal scores the smaller page
# number first. after is None or the last hit that the user has seen, as such a pair. Return the
# next size hits over all shards in the same order. Take at most size hits from each shard.
# Why it works: The third test is the reason for the page number in the bookmark. Three hits have
# the score 5. A bookmark that only says below 5 would jump over pages 2 and 3, and nobody would
# ever see them. One that says 5 or below would show page 1 again. A real shard does not go through
# its list to find the place. It uses the bookmark as a border while it collects hits.

def next_page(shards, size, after=None):
    def place(hit):
        return (-hit[0], hit[1])
    sent = []
    for hits in shards:
        later = [h for h in hits if after is None or place(h) > place(after)]
        sent += later[:size]
    return sorted(sent, key=place)[:size]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write BM25 and sort the pages", [("search(['red teapot', 'teapot with red lid and cup', 'red red red scarf', 'green tea for two'], 'red teapot')", [(0, 1.32), (1, 0.872), (2, 0.56)]), ("search(['a b', 'a b'], 'b b')", [(0, 0.182), (1, 0.182)]), ("search(['a a a', 'a b c'], 'a', 0, 0.75)", [(0, 0.182), (1, 0.182)]), ("search(['x y'], 'z')", []), ("search([], 'red')", [])]))
    results.append(check("Task 2: Merge the hits of the shards, with a bookmark", [('next_page([[(9, 1), (5, 4)], [(8, 2), (7, 3)]], 2)', [(9, 1), (8, 2)]), ('next_page([[(9, 1), (5, 4)], [(8, 2), (7, 3)]], 2, (8, 2))', [(7, 3), (5, 4)]), ('next_page([[(5, 1), (5, 3)], [(5, 2), (4, 9)]], 2, (5, 1))', [(5, 2), (5, 3)]), ('next_page([[], [(1, 7)]], 5)', [(1, 7)]), ('next_page([[(3, 1)]], 2, (3, 1))', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
