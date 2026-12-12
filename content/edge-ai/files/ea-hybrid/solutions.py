# 1.1 Hybrid edge and cloud: cascades, routers and split computing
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


# ================================================================== task 1: Route by confidence
# Write route(confs, thr) that returns a list with "device" for each confidence at or above thr and
# "cloud" otherwise.
# Why it works: The threshold is the dial you tune.

def route(confs, thr):
    return ["device" if c >= thr else "cloud" for c in confs]


# ================================================================== task 2: Best cut point
# Layers are given as [ms on device, KB output]. Write best_cut(layers, input_kb, mbps, rtt). For
# cut k from 1 to len(layers) - 1, total = sum of the first k device times + KB of layer k output ×
# 8 / mbps + rtt. Return the k with the smallest total.
# Why it works: Neurosurgeon chose cuts like this from measured layer times.

def best_cut(layers, input_kb, mbps, rtt):
    best, best_t = None, None
    for k in range(1, len(layers)):
        t = sum(l[0] for l in layers[:k]) + layers[k - 1][1] * 8 / mbps + rtt
        if best_t is None or t < best_t:
            best, best_t = k, t
    return best


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Route by confidence", [('route([0.9, 0.5, 0.8], 0.8)', ['device', 'cloud', 'device']), ('route([], 0.5)', []), ('route([0.1], 0.0)', ['device'])]))
    results.append(check("Task 2: Best cut point", [('best_cut([[6, 800], [5, 400], [4, 200], [4, 50], [1, 4]], 1500, 10, 40)', 4), ('best_cut([[1, 10], [50, 5]], 100, 10, 10)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
