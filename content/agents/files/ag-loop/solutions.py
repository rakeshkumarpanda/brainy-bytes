# 1.2 The agent loop and its harness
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


# ================================================================== task 1: Route every stop reason
# Write next_step(stop_reason) that returns "run_tools" for tool_use, "done" for end_turn and
# stop_sequence, "continue" for max_tokens and pause_turn, "tell_user" for refusal, "trim" for
# model_context_window_exceeded, and "unknown" for anything else.
# Why it works: Every production harness has this switch somewhere.

def next_step(stop_reason):
    table = {"tool_use": "run_tools", "end_turn": "done", "stop_sequence": "done",
             "max_tokens": "continue", "pause_turn": "continue", "refusal": "tell_user",
             "model_context_window_exceeded": "trim"}
    return table.get(stop_reason, "unknown")


# ================================================================== task 2: Tokens sent by a run
# Write sent(fixed, per_step, calls) that returns a list with the input tokens of each call (call k
# sends fixed + per_step × (k − 1)) and the total as the last item.
# Why it works: This is how you predict the cost of a long agent run.

def sent(fixed, per_step, calls):
    out = [fixed + per_step * k for k in range(calls)]
    return out + [sum(out)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Route every stop reason", [('next_step("tool_use")', 'run_tools'), ('next_step("end_turn")', 'done'), ('next_step("stop_sequence")', 'done'), ('next_step("max_tokens")', 'continue'), ('next_step("pause_turn")', 'continue'), ('next_step("refusal")', 'tell_user'), ('next_step("model_context_window_exceeded")', 'trim'), ('next_step("x")', 'unknown')]))
    results.append(check("Task 2: Tokens sent by a run", [('sent(100, 10, 3)', [100, 110, 120, 330]), ('sent(1500, 400, 2)', [1500, 1900, 3400]), ('sent(5, 5, 0)', [0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
