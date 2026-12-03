# 1.3 Transparency and documentation: model cards, datasheets and system cards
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


# ================================================================== task 1: Find missing card sections
# Write missing_sections(card, required). card is a dict, required is a list. Return the list of
# required sections that are absent or whose text is empty after stripping spaces, in the order of
# required.
# Why it works: Run this in CI before every release.

def missing_sections(card, required):
    return [s for s in required if not str(card.get(s, "")).strip()]


# ================================================================== task 2: Score a datasheet
# Write datasheet_score(answers). answers maps questions to answer text. Return the percent of
# questions with a non empty answer, rounded to the nearest whole number. Return 0 for an empty
# dict.
# Why it works: Open questions are a to do list, not a failure.

def datasheet_score(answers):
    if not answers:
        return 0
    done = sum(1 for v in answers.values() if v.strip())
    return round(done * 100 / len(answers))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find missing card sections", [('missing_sections({"Use": "x", "Data": " "}, ["Use", "Data", "Limits"])', ['Data', 'Limits']), ('missing_sections({"A": "1"}, ["A"])', []), ('missing_sections({}, [])', [])]))
    results.append(check("Task 2: Score a datasheet", [('datasheet_score({"a": "yes", "b": "", "c": "no", "d": "x"})', 75), ('datasheet_score({})', 0), ('datasheet_score({"a": " "})', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
