# 2.3 Cost and latency
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Input tokens of a loop
# Write loop_tokens(steps, start, grow). Step 1 sends start tokens, and each later step sends grow
# more than the step before. Return the total input tokens over all steps.
# Why it works: Input grows with every step, so long loops get expensive fast.

def loop_tokens(steps, start, grow):
    return sum(start + i * grow for i in range(steps))


# ================================================================== task 2: Budget guard
# Write within_budget(step_tokens, max_tokens, max_steps). Go through the list in order. Before each
# step, stop if you have already done max_steps steps, or if adding this step would pass max_tokens.
# Return a tuple (steps_done, tokens_used).
# Why it works: Stopping before the limit, not after, keeps the bill predictable.

def within_budget(step_tokens, max_tokens, max_steps):
    used, done = 0, 0
    for t in step_tokens:
        if done >= max_steps or used + t > max_tokens:
            break
        used += t
        done += 1
    return (done, used)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Input tokens of a loop", [('loop_tokens(4, 5000, 1500)', 29000), ('loop_tokens(1, 5000, 1500)', 5000), ('loop_tokens(0, 5000, 1500)', 0)]))
    results.append(check("Task 2: Budget guard", [('within_budget([5000, 6500, 8000], 60000, 20)', (3, 19500)), ('within_budget([30000, 40000], 60000, 20)', (1, 30000)), ('within_budget([1, 1, 1, 1], 100, 2)', (2, 2))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
