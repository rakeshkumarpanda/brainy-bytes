# 2.2 Set up your agent lab: Python, TypeScript, keys and local models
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


# ================================================================== task 1: Mask a secret
# Write mask(value). If value is empty return "missing". If it has 12 characters or fewer return
# "set". Otherwise return the first 7 characters, then "...", then the last 4.
# Why it works: Logs and screenshots should only ever show masked keys.

def mask(value):
    if not value:
        return "missing"
    if len(value) <= 12:
        return "set"
    return value[:7] + "..." + value[-4:]


# ================================================================== task 2: Pick a model from config
# Write pick(config, private). config is a dict with "hosted" and "local" model names. If private is
# True return config["local"] when it exists, else "refuse". If private is False return
# config["hosted"] when it exists, else config.get("local", "refuse").
# Why it works: Private data stays on local models. This rule belongs in config, not scattered in
# code.

def pick(config, private):
    if private:
        return config.get("local", "refuse")
    return config.get("hosted", config.get("local", "refuse"))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mask a secret", [('mask("")', 'missing'), ('mask("short")', 'set'), ('mask("sk-ant-api03-abcdefgh1234")', 'sk-ant-...1234')]))
    results.append(check("Task 2: Pick a model from config", [('pick({"hosted": "claude-haiku-5-5", "local": "llama3.2"}, True)', 'llama3.2'), ('pick({"hosted": "claude-haiku-5-5"}, True)', 'refuse'), ('pick({"hosted": "claude-haiku-5-5", "local": "llama3.2"}, False)', 'claude-haiku-5-5'), ('pick({"local": "llama3.2"}, False)', 'llama3.2')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
