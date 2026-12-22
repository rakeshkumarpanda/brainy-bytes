# 1.6 Writing for customers and your own team
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Pick the status colour
# Write rag(states). states is a list of strings, each "done", "on track", "late" or "blocked".
# Return "RED" if any state is blocked or two or more are late, "AMBER" if exactly one is late,
# otherwise "GREEN".
# Why it works: A colour that comes from a rule cannot be painted green by hope.

def rag(states):
    if "blocked" in states or states.count("late") >= 2:
        return "RED"
    return "AMBER" if "late" in states else "GREEN"


# ================================================================== task 2: Build the recap
# Write recap_lines(items). Each item is (kind, text, owner, date) where kind is "decision",
# "action" or "question". Return one string with three sections in this order, each a heading line
# then one line per item in input order: Decisions with lines "N. text" numbered from 1, Actions
# with lines "- text (owner, date)", and Open questions with lines "- text (owner)". Join every line
# with a newline and leave out a section that has no items.
# Why it works: A recap built the same way every time is quick to write and easy to scan.

def recap_lines(items):
    out = []
    dec = [t for k, t, o, d in items if k == "decision"]
    act = [(t, o, d) for k, t, o, d in items if k == "action"]
    que = [(t, o) for k, t, o, d in items if k == "question"]
    if dec:
        out.append("Decisions")
        out += [f"{i}. {t}" for i, t in enumerate(dec, 1)]
    if act:
        out.append("Actions")
        out += [f"- {t} ({o}, {d})" for t, o, d in act]
    if que:
        out.append("Open questions")
        out += [f"- {t} ({o})" for t, o in que]
    return "\n".join(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick the status colour", [('rag(["done", "on track"])', 'GREEN'), ('rag(["done", "late"])', 'AMBER'), ('rag(["late", "late", "done"])', 'RED'), ('rag(["on track", "blocked"])', 'RED'), ('rag([])', 'GREEN')]))
    results.append(check("Task 2: Build the recap", [('recap_lines([("decision", "Go live 12 May", "", ""), ("action", "Approve FW-112", "Dr Lee", "Friday")])', 'Decisions\n1. Go live 12 May\nActions\n- Approve FW-112 (Dr Lee, Friday)'), ('recap_lines([("question", "Who owns support", "sponsor", "")])', 'Open questions\n- Who owns support (sponsor)'), ('recap_lines([("decision", "A", "", ""), ("decision", "B", "", ""), ("question", "C", "Sam", "")])', 'Decisions\n1. A\n2. B\nOpen questions\n- C (Sam)'), ('recap_lines([])', '')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
