# 3.4 The customer AI app skeleton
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


# ================================================================== task 1: Redact emails into tokens
# Write tokenise(text). Use the email pattern EMAIL given in the starter code. Replace each distinct
# email, in the order it first appears, with [EMAIL_1], [EMAIL_2] and so on. The same email twice
# gets the same token. Return the new text.
# Why it works: The same value always maps to the same token, so the model can still tell two people
# apart.

import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

def tokenise(text):
    for i, email in enumerate(dict.fromkeys(EMAIL.findall(text)), 1):
        text = text.replace(email, f"[EMAIL_{i}]")
    return text


# ================================================================== task 2: Apply the refund rule
# Write decide(raw, travelled). raw is the model’s reply as a string. If it is not valid JSON, or
# lacks any of the keys intent, answer and promise, return "FALLBACK". If intent is not "refund" or
# "baggage", return "HANDOFF topic". If promise is not "none" and travelled is True, return "HANDOFF
# promise". Otherwise return the answer.
# Why it works: Plain code with three checks would have stopped both the invented refund and the one
# dollar car.

import json

def decide(raw, travelled):
    try:
        data = json.loads(raw)
    except ValueError:
        return "FALLBACK"
    if not isinstance(data, dict) or not {"intent", "answer", "promise"} <= data.keys():
        return "FALLBACK"
    if data["intent"] not in ("refund", "baggage"):
        return "HANDOFF topic"
    if data["promise"] != "none" and travelled:
        return "HANDOFF promise"
    return data["answer"]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Redact emails into tokens", [('tokenise("mail a@x.com now")', 'mail [EMAIL_1] now'), ('tokenise("a@x.com and b@y.org and a@x.com")', '[EMAIL_1] and [EMAIL_2] and [EMAIL_1]'), ('tokenise("no personal data")', 'no personal data')]))
    results.append(check("Task 2: Apply the refund rule", [('decide(\'{"intent": "refund", "answer": "Ask before travel.", "promise": "none"}\', True)', 'Ask before travel.'), ('decide(\'{"intent": "refund", "answer": "Yes, refund.", "promise": "refund"}\', True)', 'HANDOFF promise'), ('decide(\'{"intent": "refund", "answer": "Yes, refund.", "promise": "refund"}\', False)', 'Yes, refund.'), ('decide(\'{"intent": "car", "answer": "Tahoe for $1", "promise": "discount"}\', False)', 'HANDOFF topic'), ('decide("Sure, happy to help!", True)', 'FALLBACK'), ('decide(\'{"intent": "refund"}\', True)', 'FALLBACK')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
