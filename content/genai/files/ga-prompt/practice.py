# 1.1 Prompt engineering: clear instructions that work
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Fill a prompt template
# Write fill(template, values). Replace every {name} in template with values[name]. If a name in the
# template is missing from values, raise KeyError. Return the filled string.
# Hint: str.format with ** unpacking does exactly this and raises KeyError for missing names.

def fill(template, values):
    # your code here
    pass


# ================================================================== task 2: A prompt building block checker
# Write missing_blocks(prompt). Check (case insensitive) for: role (contains "you are"), format
# (contains any of "bullet", "json", "table", "words"), boundary (contains "if" and "not sure", or
# "do not"), delimiter (contains "<" and ">"). Return the sorted list of missing block names from
# "boundary", "delimiter", "format", "role".
# Hint: A dict of checks, then keep the names that failed.

def missing_blocks(prompt):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Fill a prompt template", [('fill("Hi {who}, you are {age}.", {"who": "Asha", "age": 12})', 'Hi Asha, you are 12.'), ('fill("No fields", {})', 'No fields'), ('fill("{a}{a}", {"a": "x"})', 'xx')]))
    results.append(check("Task 2: A prompt building block checker", [('missing_blocks("Summarise this.")', ['boundary', 'delimiter', 'format', 'role']), ('missing_blocks("You are a tutor. Use 3 bullet points. Do not guess. <doc>x</doc>")', []), ('missing_blocks("you are kind. If you are not sure, ask.")', ['delimiter', 'format'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
