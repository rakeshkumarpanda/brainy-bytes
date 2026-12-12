# 2.3 Computer use and browser agents
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Find by role and name
# Write find(page, role, text). page is a list of dicts with "role" and "name". Return the name of
# the single element whose role matches and whose name contains text (case does not matter). If
# there is not exactly one, return "error: N matches" with the count.
# Hint: Filter with a list comprehension and check the length.

def find(page, role, text):
    # your code here
    pass


# ================================================================== task 2: Gate risky actions
# Write run_actions(actions, risky, approved). actions is a list of names. For each: if it is in
# risky and not in approved, add "paused NAME" to the output and stop. Otherwise add "done NAME".
# Return the list.
# Hint: Stop the loop with break once a risky action is paused.

def run_actions(actions, risky, approved):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find by role and name", [('find([{"role": "button", "name": "Add to cart"}, {"role": "button", "name": "Buy now"}], "button", "cart")', 'Add to cart'), ('find([{"role": "button", "name": "Add to cart"}, {"role": "button", "name": "Buy now"}], "button", "o")', 'error: 2 matches'), ('find([], "link", "x")', 'error: 0 matches')]))
    results.append(check("Task 2: Gate risky actions", [('run_actions(["search", "add_to_cart", "buy_now", "logout"], {"buy_now", "pay"}, set())', ['done search', 'done add_to_cart', 'paused buy_now']), ('run_actions(["buy_now"], {"buy_now"}, {"buy_now"})', ['done buy_now']), ('run_actions([], {"x"}, set())', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
