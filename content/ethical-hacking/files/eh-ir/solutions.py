# 2.1 Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A UTC timeline builder
# Write timeline(events). Each event is (text_time, offset_minutes, what), where text_time looks
# like "2026-12-02 14:41" and offset_minutes is the source’s offset from UTC (330 for IST, −300 for
# US Eastern). Return a list of (utc_text, what) sorted by time, with utc_text in the same format.
# Why it works: Every investigation starts with a single, correct timeline.

from datetime import datetime, timedelta

def timeline(events):
    out = []
    for text, off, what in events:
        t = datetime.strptime(text, "%Y-%m-%d %H:%M") - timedelta(minutes=off)
        out.append((t, what))
    return [(t.strftime("%Y-%m-%d %H:%M"), w) for t, w in sorted(out)]


# ================================================================== task 2: A severity scorer
# Write priority(impact, urgency) where both are 1, 2 or 3. Multiply them. Return "P1" for 6 or
# more, "P2" for 3 to 5, otherwise "P3".
# Why it works: Clear priorities decide who is woken up at night.

def priority(impact, urgency):
    s = impact * urgency
    return "P1" if s >= 6 else "P2" if s >= 3 else "P3"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A UTC timeline builder", [('timeline([("2026-12-02 14:41", 330, "b"), ("2026-12-02 08:55", 0, "a")])', [('2026-12-02 08:55', 'a'), ('2026-12-02 09:11', 'b')]), ('timeline([("2026-12-01 21:03", -300, "x")])', [('2026-12-02 02:03', 'x')]), ('timeline([])', [])]))
    results.append(check("Task 2: A severity scorer", [('priority(3, 3)', 'P1'), ('priority(2, 3)', 'P1'), ('priority(1, 3)', 'P2'), ('priority(1, 2)', 'P3')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
