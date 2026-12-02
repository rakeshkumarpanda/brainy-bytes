# 1.2 Tokens and tokenizers: how text becomes pieces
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


# ================================================================== task 1: Count neighbour pairs
# Write pair_counts(seqs). seqs is a dict that maps a tuple of symbols to how many times that word
# appears. Return a dict that maps each pair of neighbouring symbols, written as the string a + " "
# + b, to its total weighted count.
# Why it works: This is the counting half of BPE training. The other half merges the winner.

def pair_counts(seqs):
    out = {}
    for s, n in seqs.items():
        for a, b in zip(s, s[1:]):
            key = a + " " + b
            out[key] = out.get(key, 0) + n
    return out


# ================================================================== task 2: Apply merge rules
# Write apply_merges(symbols, merges). symbols is a list of strings, merges a list of (a, b) pairs
# in learned order. For each rule in order, replace every neighbouring a, b (left to right, no
# overlaps) with a + b. Return the final list.
# Why it works: This is exactly how a BPE tokenizer encodes new text.

def apply_merges(symbols, merges):
    s = list(symbols)
    for a, b in merges:
        out, i = [], 0
        while i < len(s):
            if i + 1 < len(s) and s[i] == a and s[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(s[i])
                i += 1
        s = out
    return s


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count neighbour pairs", [('pair_counts({("l", "o", "w"): 2, ("l", "o"): 1})', {'l o': 3, 'o w': 2}), ('pair_counts({("a",): 5})', {}), ('pair_counts({})', {})]))
    results.append(check("Task 2: Apply merge rules", [('apply_merges(["l", "o", "w"], [("l", "o"), ("lo", "w")])', ['low']), ('apply_merges(["a", "a", "a"], [("a", "a")])', ['aa', 'a']), ('apply_merges(["x", "y"], [])', ['x', 'y'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
