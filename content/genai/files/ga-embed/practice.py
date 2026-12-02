# 1.3 Embeddings: vectors that carry meaning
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


# ================================================================== task 1: Cosine similarity by hand
# Write cos_sim(a, b) for two lists of numbers of the same length, without NumPy. Return the cosine
# similarity rounded to 3 decimals. If either vector is all zeros, return 0.0.
# Hint: Dot product over the product of the two lengths.

def cos_sim(a, b):
    # your code here
    pass


# ================================================================== task 2: Top k semantic search
# Write top_k(query, docs, k). docs is a dict from title to vector. Return the titles of the k
# documents with the highest cosine similarity to query, best first. Break ties by title in
# alphabetical order.
# Hint: Score every document, sort by score descending then title, slice k.

def top_k(query, docs, k):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Cosine similarity by hand", [('cos_sim([1, 0], [1, 1])', 0.707), ('cos_sim([1, 2], [2, 4])', 1.0), ('cos_sim([0, 0], [1, 1])', 0.0), ('cos_sim([1, 0], [-1, 0])', -1.0)]))
    results.append(check("Task 2: Top k semantic search", [('top_k([1, 0], {"a": [1, 0], "b": [0, 1], "c": [1, 1]}, 2)', ['a', 'c']), ('top_k([0, 1], {"x": [2, 2], "y": [0, 5]}, 1)', ['y']), ('top_k([1, 1], {"p": [1, 1], "q": [2, 2]}, 2)', ['p', 'q'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
