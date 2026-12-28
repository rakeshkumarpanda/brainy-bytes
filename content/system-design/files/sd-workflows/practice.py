# 5.3 Sagas, durable execution, event sourcing and CQRS
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: A saga that reports every call
# Write saga(steps). Each step is a tuple (name, ok, tries). ok says whether the step succeeds.
# tries is the number of calls its undo needs until it works, and None means that there is no undo.
# Return a list with all calls in order: "do x" for each step that is tried, including the failing
# one, then for the way back "undo x" once for each call, the last finished step first. For a
# finished step without an undo write "person x". After a failing step no further step is tried.
# Hint: Keep a list of finished steps. The failing step does not belong to it.

def saga(steps):
    # your code here
    return []


# ================================================================== task 2: Replay a journal
# Write run(program, journal, crash). program is a list of step names, journal a dictionary from
# step number, starting with 1, to the name of the finished step. A worker goes through the program
# from the beginning. If the journal has an entry for the number and the name is the same, the step
# is skipped. If the name differs, the worker stops at once. If there is no entry, it calls the
# step. If the step is the one with the number crash, it dies after the call and before the note.
# Otherwise it notes it. Return (calls, journal, end) where calls is the list of called names,
# journal the new journal as a new dictionary, and end is "done", "dead" or "mismatch".
# Hint: Three cases for each step: known and equal, known and different, unknown.

def run(program, journal, crash=None):
    # your code here
    return [], dict(journal), "done"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A saga that reports every call", [('saga([("flight", True, 1), ("hotel", True, 1)])', ['do flight', 'do hotel']), ('saga([("flight", True, 1), ("hotel", True, 2), ("car", False, 1)])', ['do flight', 'do hotel', 'do car', 'undo hotel', 'undo hotel', 'undo flight']), ('saga([("mail", True, None), ("car", False, 1)])', ['do mail', 'do car', 'person mail']), ('saga([("flight", False, 3), ("hotel", True, 1)])', ['do flight']), ('saga([])', []), ('saga([("a", True, 1), ("b", True, None), ("c", True, 1), ("d", False, None)])', ['do a', 'do b', 'do c', 'do d', 'undo c', 'person b', 'undo a'])]))
    results.append(check("Task 2: Replay a journal", [('run(["a", "b"], {})', (['a', 'b'], {1: 'a', 2: 'b'}, 'done')), ('run(["a", "b", "c"], {}, 2)', (['a', 'b'], {1: 'a'}, 'dead')), ('run(["a", "b", "c"], {1: "a"})', (['b', 'c'], {1: 'a', 2: 'b', 3: 'c'}, 'done')), ('run(["x", "a", "b"], {1: "a"})', ([], {1: 'a'}, 'mismatch')), ('run(["a", "b"], {1: "a", 2: "b"}, 1)', ([], {1: 'a', 2: 'b'}, 'done'))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
