# 1.1 ONNX: the common format for models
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


# ================================================================== task 1: Count the operators
# A graph is given as a list of operator names, such as ["Conv", "Relu", "Conv"]. Write
# count_ops(ops) that returns a dictionary from each operator name to how many times it appears,
# with the keys sorted by name.
# Why it works: This is the first thing to check after an export: what operators did the file get?

def count_ops(ops):
    out = {}
    for op in sorted(ops):
        out[op] = out.get(op, 0) + 1
    return out


# ================================================================== task 2: Pick the opset
# Each target runtime supports opsets up to some number. Write pick_opset(model_needs, runtimes)
# where model_needs is the lowest opset that has every operator your model uses, and runtimes is a
# list of the highest opset each target supports. Return the highest opset every runtime supports,
# or -1 if that is below model_needs.
# Why it works: The oldest device you must support usually sets the opset.

def pick_opset(model_needs, runtimes):
    best = min(runtimes)
    return best if best >= model_needs else -1


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count the operators", [('count_ops(["Conv", "Relu", "Conv"])', {'Conv': 2, 'Relu': 1}), ('count_ops([])', {}), ('count_ops(["Add", "MatMul", "Add", "Add"])', {'Add': 3, 'MatMul': 1})]))
    results.append(check("Task 2: Pick the opset", [('pick_opset(17, [21, 19, 28])', 19), ('pick_opset(23, [21, 28])', -1), ('pick_opset(13, [13])', 13)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
