# 1.2 ONNX Runtime: sessions, execution providers and fast start up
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


# ================================================================== task 1: Assign nodes to providers
# Write assign(ops, providers). ops is a list of operator names. providers is a list of [name, set
# of supported ops] in order of preference. Each op goes to the first provider that supports it,
# else to "CPU". Return the list of provider names.
# Why it works: This is the core of how ORT partitions a graph.

def assign(ops, providers):
    out = []
    for op in ops:
        name = "CPU"
        for p, supported in providers:
            if op in supported:
                name = p
                break
        out.append(name)
    return out


# ================================================================== task 2: Count the switches
# Write switches(assigned) that returns how many times neighbouring nodes in the list run on
# different providers. Each switch means a data copy.
# Why it works: Fewer switches usually means a faster graph.

def switches(assigned):
    return sum(1 for a, b in zip(assigned, assigned[1:]) if a != b)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Assign nodes to providers", [('assign(["Conv", "Relu", "TopK"], [["NPU", {"Conv", "Relu"}]])', ['NPU', 'NPU', 'CPU']), ('assign(["Add"], [])', ['CPU']), ('assign(["A", "B"], [["GPU", {"B"}], ["NPU", {"A", "B"}]])', ['NPU', 'GPU'])]))
    results.append(check("Task 2: Count the switches", [('switches(["NPU", "NPU", "CPU", "NPU"])', 2), ('switches(["CPU"])', 0), ('switches([])', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
