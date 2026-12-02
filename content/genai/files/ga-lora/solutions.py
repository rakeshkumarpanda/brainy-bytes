# 1.2 LoRA, QLoRA and efficient fine tuning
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


# ================================================================== task 1: Count LoRA parameters
# Write loracount(d, r, layers, per_layer) that returns the number of trainable LoRA parameters:
# layers × per_layer × 2 × d × r.
# Why it works: The PEFT library prints the same number with print_trainable_parameters().

def loracount(d, r, layers, per_layer):
    return layers * per_layer * 2 * d * r


# ================================================================== task 2: Pick a fine tuning method that fits
# Write vram(billions, gpu_gb). Estimated GB: full fine tuning 16 per billion parameters, LoRA on a
# 16 bit base 2 per billion, QLoRA 0.5 per billion, each times 1.3 for activations and extras.
# Return the first of "full", "lora", "qlora" whose estimate is at most gpu_gb, or "none".
# Why it works: Real needs also depend on sequence length and batch size.

def vram(billions, gpu_gb):
    for name, per in [("full", 16), ("lora", 2), ("qlora", 0.5)]:
        if billions * per * 1.3 <= gpu_gb:
            return name
    return "none"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count LoRA parameters", [('loracount(4096, 16, 32, 2)', 8388608), ('loracount(1024, 8, 1, 1)', 16384), ('loracount(8192, 4, 80, 4)', 20971520)]))
    results.append(check("Task 2: Pick a fine tuning method that fits", [('vram(1, 24)', 'full'), ('vram(8, 24)', 'lora'), ('vram(8, 16)', 'qlora'), ('vram(70, 24)', 'none')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
