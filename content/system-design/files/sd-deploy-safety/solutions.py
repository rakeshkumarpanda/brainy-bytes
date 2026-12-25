# 7.3 Changing code and settings safely
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Judge the canary
# Write judge(canary, control, enough). canary and control are tuples (requests, errors) from the
# same period. enough is the number of requests that the canary must have seen. Return "wait" if the
# canary has seen fewer. Otherwise compute how many errors you would expect at the canary if it were
# as good as the control: requests of the canary × errors of the control ÷ requests of the control.
# Return "back" if the errors of the canary are greater than the expected number plus 3 times its
# square root, and also greater than the expected number plus 2. Return "go on" otherwise.
# Why it works: The first canary looks terrible, but 100 requests are too few by the rule that was
# agreed. A total failure is caught by other alarms. In the second and third test 9 errors are
# expected and the limit is 18, so 20 is too many and 15 is not. The last two show why there is a
# second limit. If the control has no errors at all, the scatter is computed as zero, and a single
# unlucky request would take the release back. The two extra errors protect against that.

def judge(canary, control, enough):
    seen, errors = canary
    if seen < enough:
        return "wait"
    expected = seen * control[1] / control[0]
    if errors > expected + 3 * expected ** 0.5 and errors > expected + 2:
        return "back"
    return "go on"


# ================================================================== task 2: The dial of a flag
# Write is_on(flag, user, settings). settings is a dictionary: flag name to a dictionary with
# "percent" (0 to 100) and, if wanted, "always" and "never", two lists of users. An unknown flag is
# off. A user in never is off, even if he is also in always. A user in always is on. For all others
# compute the number int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100. The flag
# is on if this number is smaller than percent. The value of percent is missing or no number between
# 0 and 100: treat it as 0.
# Why it works: User u1 has the number 7, as the program in the lesson printed. So he is on with a
# dial of 8 and off with 7. The last test is the most important one. A settings file with 900
# percent is damaged. A careless program would switch the function on for everybody. Ours falls back
# to the known behaviour, which is what the lesson on settings asks for. That never beats always is
# a choice for safety, and it should be written down, because half of all people guess it the other
# way round.

import hashlib

def is_on(flag, user, settings):
    rule = settings.get(flag)
    if rule is None or user in rule.get("never", []):
        return False
    if user in rule.get("always", []):
        return True
    percent = rule.get("percent", 0)
    if not isinstance(percent, (int, float)) or not 0 <= percent <= 100:
        percent = 0
    number = int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100
    return number < percent


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Judge the canary", [('judge((100, 9), (2000, 10), 500)', 'wait'), ('judge((1800, 20), (34200, 171), 500)', 'back'), ('judge((1800, 15), (34200, 171), 500)', 'go on'), ('judge((1000, 2), (20000, 0), 500)', 'go on'), ('judge((1000, 3), (20000, 0), 500)', 'back')]))
    results.append(check("Task 2: The dial of a flag", [("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 8}})", True), ("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 7}})", False), ("is_on('other', 'u1', {'new-checkout': {'percent': 100}})", False), ("is_on('new-checkout', 'u3', {'new-checkout': {'percent': 0, 'always': ['u3']}})", True), ("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 100, 'always': ['u1'], 'never': ['u1']}})", False), ("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 900}})", False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
