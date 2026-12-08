# 3.1 Identity for AI agents: delegation, MCP authorization and guardrails
# Model solutions. Try practice.py first.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Scopes for an agent
# Write grant(asked, allowed, user). Each argument is a string of scopes split by spaces. Return a
# sorted list of the scopes in all three.
# Why it works: The agent never gets more than both it and the person may have.

def grant(asked, allowed, user):
    return sorted(set(asked.split()) & set(allowed.split()) & set(user.split()))


# ================================================================== task 2: An MCP server token check
# Write status(token, me, need, now). token is a dict with aud, scope and exp. Return 401 if aud is
# not me or exp is less than now. Return 403 if need is not among the token scopes. Otherwise return
# 200.
# Why it works: A wrong audience is a 401 because the token is not valid here at all.

def status(token, me, need, now):
    if token["aud"] != me or token["exp"] < now:
        return 401
    if need not in token["scope"].split():
        return 403
    return 200


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Scopes for an agent", [('grant("a b c", "a c d", "a b c d")', ['a', 'c']), ('grant("mail:send", "mail:draft", "mail:send")', []), ('grant("x", "x", "x")', ['x'])]))
    results.append(check("Task 2: An MCP server token check", [('status({"aud": "s1", "scope": "a b", "exp": 10}, "s1", "a", 5)', 200), ('status({"aud": "s2", "scope": "a", "exp": 10}, "s1", "a", 5)', 401), ('status({"aud": "s1", "scope": "a", "exp": 4}, "s1", "a", 5)', 401), ('status({"aud": "s1", "scope": "b", "exp": 10}, "s1", "a", 5)', 403)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
