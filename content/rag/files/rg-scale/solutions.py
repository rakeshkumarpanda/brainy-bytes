# 4.3 Scaling vector search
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


# ================================================================== task 1: Merge shard results
# Write merge(lists, k). Each list holds (id, distance) pairs. Return the ids of the k pairs with
# the smallest distance across all lists, ties by id.
# Why it works: The coordinator step of every sharded search.

def merge(lists, k):
    allhits = [h for l in lists for h in l]
    return [i for i, d in sorted(allhits, key=lambda h: (h[1], h[0]))[:k]]


# ================================================================== task 2: Estimate HNSW memory
# Write hnsw_gib(n, dims, bytes_per_num, m=16) returning (n × dims × bytes_per_num + n × 2 × m × 8)
# / 2**30, rounded to 1 decimal.
# Why it works: A planning number. Always confirm with pg_relation_size.

def hnsw_gib(n, dims, bytes_per_num, m=16):
    return round((n * dims * bytes_per_num + n * 2 * m * 8) / 2**30, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Merge shard results", [('merge([[(4, 0.11), (8, 0.3)], [(1, 0.05), (9, 0.42)], [(6, 0.2)]], 3)', [1, 4, 6]), ('merge([[], [(2, 0.5)]], 5)', [2])]))
    results.append(check("Task 2: Estimate HNSW memory", [('hnsw_gib(10_000_000, 1024, 4)', 40.5), ('hnsw_gib(10_000_000, 1024, 2)', 21.5), ('hnsw_gib(1_000_000, 384, 4, 8)', 1.5)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
