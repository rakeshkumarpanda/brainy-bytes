# 2.2 Multimodal models: images, audio and video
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


# ================================================================== task 1: Count image patches
# Write patches(w, h, p) that returns how many whole p by p patches fit in a w by h image: (w // p)
# × (h // p).
# Why it works: Real models resize or pad the image so the patches fit exactly.

def patches(w, h, p):
    return (w // p) * (h // p)


# ================================================================== task 2: Zero shot label
# Write zeroshot(image, labels). image is a list of numbers. labels maps a label to a list of
# numbers. Return the label whose cosine similarity with image is highest.
# Why it works: CLIP does exactly this, with vectors of hundreds of numbers.

import math

def zeroshot(image, labels):
    def cos(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))
    return max(labels, key=lambda t: cos(image, labels[t]))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count image patches", [('patches(224, 224, 16)', 196), ('patches(448, 224, 14)', 512), ('patches(100, 50, 32)', 3)]))
    results.append(check("Task 2: Zero shot label", [('zeroshot([1, 0], {"dog": [0.9, 0.1], "mango": [0, 1]})', 'dog'), ('zeroshot([0.1, 1], {"dog": [1, 0], "mango": [0.2, 0.9]})', 'mango'), ('zeroshot([1, 1], {"a": [1, 0], "b": [2, 2]})', 'b')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
