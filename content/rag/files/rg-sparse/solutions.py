# 5.1 Sparse vectors and learned keywords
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


# ================================================================== task 1: Sparse inner product
# Write sparse_ip(a, b) where a and b are dicts from slot to weight. Return the sum of a[i] × b[i]
# over slots in both, rounded to 4 decimals.
# Why it works: The same trick search engines use: touch only shared slots.

def sparse_ip(a, b):
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return round(sum(v * big.get(i, 0) for i, v in small.items()), 4)


# ================================================================== task 2: Word weights to sparsevec text
# Write to_sparsevec(weights, vocab, dims). weights maps words to weights. vocab maps words to
# positions starting at 1. Skip words not in vocab. Return text like {3:0.5,10:1.2}/dims with
# positions in increasing order and values written with f"{v:g}".
# Why it works: This is how you load learned sparse output into pgvector.

def to_sparsevec(weights, vocab, dims):
    pairs = sorted((vocab[w], v) for w, v in weights.items() if w in vocab)
    return "{" + ",".join(f"{i}:{v:g}" for i, v in pairs) + "}/" + str(dims)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Sparse inner product", [('sparse_ip({1: 2, 3: 1}, {3: 4, 5: 1})', 4), ('sparse_ip({17: 1.2, 900: 0.4}, {17: 1, 900: 1})', 1.6), ('sparse_ip({}, {1: 1})', 0)]))
    results.append(check("Task 2: Word weights to sparsevec text", [('to_sparsevec({"refund": 1.2, "time": 0.5, "zzz": 9}, {"time": 3, "refund": 10}, 50)', '{3:0.5,10:1.2}/50'), ('to_sparsevec({}, {}, 5)', '{}/5')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
