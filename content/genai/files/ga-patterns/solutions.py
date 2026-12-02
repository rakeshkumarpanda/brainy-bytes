# 1.2 Workflow patterns: chain, route, parallel, orchestrate, evaluate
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


# ================================================================== task 1: A keyword router
# Write route(msg, rules, default). rules is a list of [label, keywords] pairs checked in order.
# Return the first label whose keywords include a word that appears in msg (case insensitive
# substring match), otherwise default.
# Why it works: A keyword router is a good baseline before using a model to classify.

def route(msg, rules, default):
    m = msg.lower()
    for label, words in rules:
        if any(w.lower() in m for w in words):
            return label
    return default


# ================================================================== task 2: Evaluator loop with a limit
# Write refine(scores, bar, max_rounds). scores lists the score each successive draft would get. Go
# through the rounds up to max_rounds. Return [round, score] for the first draft with score at least
# bar. If none passes within the limit, return [best_round, best_score] for the highest score seen
# (the earliest on ties) with the word "flag" added as a third item. Return [] if no rounds run.
# Why it works: Every evaluator loop needs this stop rule.

def refine(scores, bar, max_rounds):
    tried = scores[:max_rounds]
    if not tried:
        return []
    for i, s in enumerate(tried, start=1):
        if s >= bar:
            return [i, s]
    best = max(range(len(tried)), key=lambda i: (tried[i], -i))
    return [best + 1, tried[best], "flag"]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A keyword router", [('route("I was CHARGED twice", [["billing", ["charged", "refund"]], ["tech", ["crash"]]], "general")', 'billing'), ('route("App crash", [["billing", ["refund"]], ["tech", ["crash"]]], "general")', 'tech'), ('route("Hello", [["billing", ["refund"]]], "general")', 'general')]))
    results.append(check("Task 2: Evaluator loop with a limit", [('refine([0.5, 0.7, 0.92], 0.9, 4)', [3, 0.92]), ('refine([0.5, 0.8, 0.6], 0.9, 3)', [2, 0.8, 'flag']), ('refine([0.95], 0.9, 1)', [1, 0.95]), ('refine([0.4, 0.99], 0.9, 1)', [1, 0.4, 'flag']), ('refine([], 0.9, 3)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
