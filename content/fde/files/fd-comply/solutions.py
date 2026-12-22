# 4.4 Privacy and compliance for vendor engineers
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


# ================================================================== task 1: Keep, delete or hold
# Write decide(age_days, keep_days, legal_hold). Return "hold" when legal_hold is True, otherwise
# "delete" when age_days is greater than keep_days, otherwise "keep".
# Why it works: The order of the checks is the whole rule: legal hold, then retention.

def decide(age_days, keep_days, legal_hold):
    if legal_hold:
        return "hold"
    return "delete" if age_days > keep_days else "keep"


# ================================================================== task 2: Plan a data subject request
# Write dsr_plan(email, stores). stores is a dictionary from store name to a list of records, each a
# dictionary with keys "id", "email" and "hold" (True or False). Return a list of strings, one per
# matching record, in store order and then record order, in the form "store:id:delete", or
# "store:id:hold" when hold is True. Records of other people are skipped.
# Why it works: A plan that lists every store, including the ones with nothing to do, is what turns
# a deletion promise into proof.

def dsr_plan(email, stores):
    out = []
    for store, records in stores.items():
        for r in records:
            if r["email"] == email:
                out.append(f"{store}:{r['id']}:{'hold' if r['hold'] else 'delete'}")
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Keep, delete or hold", [('decide(40, 30, False)', 'delete'), ('decide(40, 30, True)', 'hold'), ('decide(10, 30, False)', 'keep'), ('decide(30, 30, False)', 'keep'), ('decide(5, 30, True)', 'hold')]))
    results.append(check("Task 2: Plan a data subject request", [('dsr_plan("ana@x.com", {"db": [{"id": 1, "email": "ana@x.com", "hold": False}, {"id": 2, "email": "ben@x.com", "hold": False}]})', ['db:1:delete']), ('dsr_plan("ana@x.com", {"db": [{"id": 1, "email": "ana@x.com", "hold": True}], "logs": [{"id": 7, "email": "ana@x.com", "hold": False}]})', ['db:1:hold', 'logs:7:delete']), ('dsr_plan("zoe@x.com", {"db": [{"id": 1, "email": "ana@x.com", "hold": False}]})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
