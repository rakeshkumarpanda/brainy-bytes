# 3.1 Set up your AI security practice lab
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


# ================================================================== task 1: Pick a model that fits
# Write pick(ram_gb). Return "llama3.1:8b" for 16 GB or more, "llama3.2" for 8 GB or more, otherwise
# "llama3.2:1b".
# Why it works: Picking a model that fits keeps the lab fast and stable.

def pick(ram_gb):
    if ram_gb >= 16:
        return "llama3.1:8b"
    if ram_gb >= 8:
        return "llama3.2"
    return "llama3.2:1b"


# ================================================================== task 2: Is the target in scope?
# Write in_scope(url). Take the host part of a URL such as http://localhost:11434/api (drop the
# scheme, the path and the port) and return True only if it is "localhost" or "127.0.0.1".
# Why it works: A scope check in your scripts stops a typo from pointing a test at someone else’s
# system.

def in_scope(url):
    rest = url.split("://", 1)[-1]
    host = rest.split("/", 1)[0].split(":", 1)[0]
    return host in ("localhost", "127.0.0.1")


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick a model that fits", [('pick(32)', 'llama3.1:8b'), ('pick(16)', 'llama3.1:8b'), ('pick(8)', 'llama3.2'), ('pick(4)', 'llama3.2:1b')]))
    results.append(check("Task 2: Is the target in scope?", [('in_scope("http://localhost:11434")', True), ('in_scope("http://127.0.0.1:11434/v1")', True), ('in_scope("https://shop.example.com/chat")', False), ('in_scope("http://10.0.0.5:11434")', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
