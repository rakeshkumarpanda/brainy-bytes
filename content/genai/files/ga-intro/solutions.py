# 1.1 What generative AI is: models that make new things
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Build a next word table
# Write next_table(words). words is a list of strings. Return a dict that maps each word to a dict
# of the words that came right after it and how many times. The last word has nothing after it.
# Why it works: This is the training step of a bigram model. An LLM learns a far richer version of
# the same table inside its weights.

def next_table(words):
    table = {}
    for a, b in zip(words, words[1:]):
        table.setdefault(a, {})
        table[a][b] = table[a].get(b, 0) + 1
    return table


# ================================================================== task 2: Greedy text from a table
# Write greedy(table, start, n). Starting from start, add up to n words, each time the most common
# next word (break ties by the alphabetically first word). Stop early if a word has no next words.
# Return the words as one string joined by spaces.
# Why it works: Greedy decoding always takes the top choice. The Sampling chapter shows why real
# systems often add a little randomness.

def greedy(table, start, n):
    out = [start]
    for _ in range(n):
        options = table.get(out[-1])
        if not options:
            break
        best = sorted(options.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        out.append(best)
    return " ".join(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build a next word table", [('next_table(["a", "b", "a", "b", "c"])', {'a': {'b': 2}, 'b': {'a': 1, 'c': 1}}), ('next_table(["x"])', {}), ('next_table(["x", "x"])', {'x': {'x': 1}})]))
    results.append(check("Task 2: Greedy text from a table", [('greedy({"a": {"b": 2, "c": 1}, "b": {"a": 1}}, "a", 3)', 'a b a b'), ('greedy({"a": {"c": 1, "b": 1}}, "a", 5)', 'a b'), ('greedy({}, "z", 2)', 'z')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
