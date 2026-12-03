# 1.1 Prompt injection defence: containment patterns and layers
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Datamark untrusted text
# Write datamark(text, mark) that joins the words of text (split on any whitespace) with mark.
# Return an empty string for empty text.
# Why it works: Spotlighting helps the model see which text is data.

def datamark(text, mark):
    return mark.join(text.split())


# ================================================================== task 2: Check proposed actions against the plan
# Write blocked(plan, proposed). Return the actions in proposed that are not in plan, in order,
# keeping repeats.
# Why it works: Plan then execute blocks actions that untrusted text tries to add.

def blocked(plan, proposed):
    return [p for p in proposed if p not in plan]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Datamark untrusted text", [('datamark("sales rose 8 percent", "^")', 'sales^rose^8^percent'), ('datamark("  a   b ", "#")', 'a#b'), ('datamark("", "^")', '')]))
    results.append(check("Task 2: Check proposed actions against the plan", [('blocked(["read", "summarise"], ["read", "forward", "summarise"])', ['forward']), ('blocked(["a"], ["b", "b"])', ['b', 'b']), ('blocked(["a"], [])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
