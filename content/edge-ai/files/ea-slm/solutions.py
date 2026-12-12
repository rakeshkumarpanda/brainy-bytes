# 1.2 Small language models: big ideas in a few billion parameters
# Model solutions. Try practice.py first.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).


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


# ================================================================== task 1: Share of embeddings
# Write emb_share(vocab, d, total) returning the share of the total parameters taken by one tied
# embedding table of size vocab × d, as a percent rounded to 1 decimal.
# Why it works: In big models the embedding is tiny. In small ones it is a big slice.

def emb_share(vocab, d, total):
    return round(vocab * d / total * 100, 1)


# ================================================================== task 2: Largest model that fits
# Write largest(models, budget_mb, bits, extra_mb). models is a list of (name, billions). Return the
# name of the largest model whose weights (billions × 109 × bits / 8 bytes, in MB of 106) plus
# extra_mb fit in budget_mb, or None.
# Why it works: Then test the winners on your own task.

def largest(models, budget_mb, bits, extra_mb):
    best, size = None, -1
    for name, b in models:
        need = b * 1e9 * bits / 8 / 1e6 + extra_mb
        if need <= budget_mb and b > size:
            best, size = name, b
    return best


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Share of embeddings", [('emb_share(128256, 2048, 1.24e9)', 21.2), ('emb_share(49152, 576, 135e6)', 21.0), ('emb_share(32000, 4096, 7e9)', 1.9)]))
    results.append(check("Task 2: Largest model that fits", [('largest([("a", 0.5), ("b", 1.0), ("c", 3.0)], 1500, 4, 400)', 'b'), ('largest([("a", 0.5), ("b", 1.0)], 500, 4, 400)', None), ('largest([("x", 3.8), ("y", 1.7)], 3000, 4, 500)', 'x')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
