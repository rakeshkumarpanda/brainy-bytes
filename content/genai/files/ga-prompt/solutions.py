# 1.1 Prompt engineering: clear instructions that work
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


# ================================================================== task 1: Fill a prompt template
# Write fill(template, values). Replace every {name} in template with values[name]. If a name in the
# template is missing from values, raise KeyError. Return the filled string.
# Why it works: Real apps keep prompt templates in files and fill them per request.

def fill(template, values):
    return template.format(**values)


# ================================================================== task 2: A prompt building block checker
# Write missing_blocks(prompt). Check (case insensitive) for: role (contains "you are"), format
# (contains any of "bullet", "json", "table", "words"), boundary (contains "if" and "not sure", or
# "do not"), delimiter (contains "<" and ">"). Return the sorted list of missing block names from
# "boundary", "delimiter", "format", "role".
# Why it works: Teams often lint prompts like code before they reach review.

def missing_blocks(prompt):
    p = prompt.lower()
    found = {
        "role": "you are" in p,
        "format": any(w in p for w in ["bullet", "json", "table", "words"]),
        "boundary": ("if" in p and "not sure" in p) or "do not" in p,
        "delimiter": "<" in p and ">" in p,
    }
    return sorted(k for k, ok in found.items() if not ok)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Fill a prompt template", [('fill("Hi {who}, you are {age}.", {"who": "Asha", "age": 12})', 'Hi Asha, you are 12.'), ('fill("No fields", {})', 'No fields'), ('fill("{a}{a}", {"a": "x"})', 'xx')]))
    results.append(check("Task 2: A prompt building block checker", [('missing_blocks("Summarise this.")', ['boundary', 'delimiter', 'format', 'role']), ('missing_blocks("You are a tutor. Use 3 bullet points. Do not guess. <doc>x</doc>")', []), ('missing_blocks("you are kind. If you are not sure, ask.")', ['delimiter', 'format'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
