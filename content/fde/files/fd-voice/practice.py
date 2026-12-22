# 3.9 Voice agents and realtime systems
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Find the end of the turn
# Write end_of_turn(pauses, threshold). pauses is a list of pause lengths in milliseconds, in the
# order they happened while the caller spoke. Return the index of the first pause that is at least
# threshold, which is where the turn ends. If no pause is long enough, return -1.
# Hint: Loop with enumerate and return as soon as one pause is long enough.

def end_of_turn(pauses, threshold):
    # your code here
    pass


# ================================================================== task 2: Word error rate
# Write wer(ref, hyp). Split both strings into lower case words. Compute the smallest number of word
# substitutions, deletions and insertions that turn the reference into the hypothesis, the edit
# distance on words. Return it divided by the number of reference words, rounded to 2 decimals. The
# reference always has at least one word.
# Hint: Keep one row of the edit distance table at a time.

def wer(ref, hyp):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the end of the turn", [('end_of_turn([200, 300, 700, 900], 600)', 2), ('end_of_turn([200, 300], 600)', -1), ('end_of_turn([600], 600)', 0), ('end_of_turn([], 500)', -1), ('end_of_turn([100, 800, 300], 500)', 1)]))
    results.append(check("Task 2: Word error rate", [('wer("move my delivery", "move my delivery")', 0.0), ('wer("cancel the blue sofa", "cancel the blue soda")', 0.25), ('wer("a b c d", "a c d")', 0.25), ('wer("a b", "a b c d")', 1.0), ('wer("Seven Seven Eight One", "seven seven eighty one")', 0.25)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
