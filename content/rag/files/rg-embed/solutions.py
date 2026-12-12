# 2.1 Embeddings: turning meaning into numbers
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


# ================================================================== task 1: Average word vectors
# Write sentence_vector(words, table). table maps a word to a list of numbers, all the same length.
# Return the average vector of the words found in table, each number rounded to 3 decimals. Ignore
# unknown words. If no word is known, return None.
# Why it works: Averaging was the first way to embed sentences, before Sentence-BERT.

def sentence_vector(words, table):
    vecs = [table[w] for w in words if w in table]
    if not vecs:
        return None
    return [round(sum(v[i] for v in vecs) / len(vecs), 3) for i in range(len(vecs[0]))]


# ================================================================== task 2: The InfoNCE loss
# Write info_nce(sims, tau). sims is a list where sims[0] is the similarity to the right passage and
# the rest are negatives. Return −ln( esims[0]/tau / sum of es/tau over all s ), rounded to 4
# decimals.
# Why it works: Lower temperature makes the loss punish close negatives much harder.

import math

def info_nce(sims, tau):
    exps = [math.exp(s / tau) for s in sims]
    return round(-math.log(exps[0] / sum(exps)), 4)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Average word vectors", [('sentence_vector(["a", "b"], {"a": [1, 0], "b": [0, 1]})', [0.5, 0.5]), ('sentence_vector(["x"], {"a": [1, 2]})', None), ('sentence_vector(["a", "zz", "a"], {"a": [0.3, 0.6]})', [0.3, 0.6])]))
    results.append(check("Task 2: The InfoNCE loss", [('info_nce([2, 0, 0], 1)', 0.2395), ('info_nce([1, 1], 1)', 0.6931), ('info_nce([0.8, 0.2], 0.1)', 0.0025)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
