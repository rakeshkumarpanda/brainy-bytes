# 1.1 One agent or many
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


# ================================================================== task 1: Team or single agent
# Write use_team(parts, dependent, worth_it). Return "team" only if parts is at least 3, dependent
# is False and worth_it is True. Otherwise return "single".
# Why it works: The default is one agent. A team must earn its place.

def use_team(parts, dependent, worth_it):
    if parts >= 3 and not dependent and worth_it:
        return "team"
    return "single"


# ================================================================== task 2: Count the team’s tokens
# Write team_tokens(base, per_part, summary, parts). The lead uses base plus parts times summary.
# Each helper uses base plus per_part. Return the total for the lead and all helpers.
# Why it works: Every helper pays the base cost again. That is part of why teams use more tokens.

def team_tokens(base, per_part, summary, parts):
    lead = base + parts * summary
    helpers = parts * (base + per_part)
    return lead + helpers


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Team or single agent", [('use_team(5, False, True)', 'team'), ('use_team(5, True, True)', 'single'), ('use_team(2, False, True)', 'single'), ('use_team(8, False, False)', 'single')]))
    results.append(check("Task 2: Count the team’s tokens", [('team_tokens(8000, 45000, 2000, 5)', 283000), ('team_tokens(1000, 10000, 500, 1)', 12500), ('team_tokens(0, 0, 0, 3)', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
