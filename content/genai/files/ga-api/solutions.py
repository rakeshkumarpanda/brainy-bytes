# 2.1 LLM APIs: calling models from code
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


# ================================================================== task 1: Backoff schedule
# Write backoff(base, retries, cap). Return a list of the waits before each retry: base, 2 × base, 4
# × base and so on, each capped at cap. No jitter.
# Why it works: The SDK uses the same idea with jitter added.

def backoff(base, retries, cap):
    return [min(cap, base * 2 ** i) for i in range(retries)]


# ================================================================== task 2: Estimate a job’s cost
# Write job_cost(calls, input_tokens, output_tokens, price_in, price_out, batch). Prices are dollars
# per million tokens. Each call uses the given tokens. If batch is True, halve the total. Return the
# total rounded to 4 decimals.
# Why it works: Teams run this sum before launching any large job.

def job_cost(calls, input_tokens, output_tokens, price_in, price_out, batch):
    one = (input_tokens * price_in + output_tokens * price_out) / 1_000_000
    total = one * calls
    if batch:
        total /= 2
    return round(total, 4)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Backoff schedule", [('backoff(1, 4, 30)', [1, 2, 4, 8]), ('backoff(0.5, 3, 30)', [0.5, 1.0, 2.0]), ('backoff(2, 6, 20)', [2, 4, 8, 16, 20, 20]), ('backoff(1, 0, 10)', [])]))
    results.append(check("Task 2: Estimate a job’s cost", [('job_cost(1, 2000, 500, 4, 20, False)', 0.018), ('job_cost(10000, 2000, 500, 0.1, 0.5, True)', 2.25), ('job_cost(100, 1000, 1000, 2, 10, False)', 1.2)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
