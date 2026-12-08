# 2.3 Durable agents: surviving crashes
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


# ================================================================== task 1: Replay from a history
# Write resume(steps, history). steps is a list of step names. history is a dict of finished step
# names to results. Return a tuple: the list of steps that still need to run (in order), and how
# many were skipped.
# Why it works: Durable engines do this for you on every restart.

def resume(steps, history):
    todo = [s for s in steps if s not in history]
    return (todo, len(steps) - len(todo))


# ================================================================== task 2: Run a saga
# Write saga(steps, fails). steps is a list of step names, fails is the name of the step that fails
# for good (or None). Run steps in order, logging "done X". At the failing step log "failed X", then
# log "undo Y" for every done step in reverse order, and stop. Return the log.
# Why it works: Every step that changes the world should have a planned undo.

def saga(steps, fails):
    log, done = [], []
    for s in steps:
        if s == fails:
            log.append("failed " + s)
            for d in reversed(done):
                log.append("undo " + d)
            return log
        log.append("done " + s)
        done.append(s)
    return log


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Replay from a history", [('resume(["train", "hotel", "pay", "email"], {"train": 1, "hotel": 2})', (['pay', 'email'], 2)), ('resume(["a"], {})', (['a'], 0)), ('resume(["a", "b"], {"a": 1, "b": 2})', ([], 2))]))
    results.append(check("Task 2: Run a saga", [('saga(["train", "hotel", "pay"], "hotel")', ['done train', 'failed hotel', 'undo train']), ('saga(["a", "b", "c"], "c")', ['done a', 'done b', 'failed c', 'undo b', 'undo a']), ('saga(["a", "b"], None)', ['done a', 'done b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
