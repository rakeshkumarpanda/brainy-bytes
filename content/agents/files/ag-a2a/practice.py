# 2.1 Agent to agent with A2A
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Allowed state change
# Write can_move(state, new). Final states are "COMPLETED", "FAILED", "CANCELED" and "REJECTED":
# from them nothing is allowed. From "INPUT_REQUIRED" only "WORKING" and "CANCELED" are allowed.
# From any other state, anything that is not "SUBMITTED" is allowed. Return True or False.
# Hint: Check the final states first.

def can_move(state, new):
    # your code here
    pass


# ================================================================== task 2: Find a skill in an Agent Card
# Write find_skill(card, tag). card is a dict with a "skills" list, each skill a dict with "id" and
# "tags". Return the id of the first skill whose tags contain tag, or None.
# Hint: Loop and return early.

def find_skill(card, tag):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Allowed state change", [('can_move("WORKING", "COMPLETED")', True), ('can_move("COMPLETED", "WORKING")', False), ('can_move("INPUT_REQUIRED", "COMPLETED")', False), ('can_move("INPUT_REQUIRED", "WORKING")', True), ('can_move("WORKING", "SUBMITTED")', False)]))
    results.append(check("Task 2: Find a skill in an Agent Card", [('find_skill({"skills": [{"id": "book_room", "tags": ["hotel"]}, {"id": "cancel", "tags": ["hotel", "cancel"]}]}, "cancel")', 'cancel'), ('find_skill({"skills": [{"id": "book_room", "tags": ["hotel"]}]}, "hotel")', 'book_room'), ('find_skill({"skills": []}, "hotel")', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
