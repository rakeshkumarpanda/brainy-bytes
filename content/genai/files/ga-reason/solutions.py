# 1.2 Advanced prompting: reasoning, voting and prompt chains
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


# ================================================================== task 1: Parse the final answer
# Write final_answer(text). Look at the lines of text from the last to the first. Return the part
# after the first colon of the last line that starts with “answer:” (case insensitive, ignore spaces
# around it). Return None if no such line exists.
# Why it works: Every reasoning pipeline needs a reliable way to read the final answer.

def final_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().lower().startswith("answer:"):
            return line.split(":", 1)[1].strip()
    return None


# ================================================================== task 2: Self consistency vote
# Write majority(answers). Ignore None values. Return the answer that appears most often. If two
# answers tie, return the one that appeared first in the list. Return None for an empty list or all
# None.
# Why it works: This is the voting step of self consistency.

def majority(answers):
    counts, first = {}, {}
    for i, a in enumerate(answers):
        if a is None:
            continue
        counts[a] = counts.get(a, 0) + 1
        first.setdefault(a, i)
    if not counts:
        return None
    return max(counts, key=lambda a: (counts[a], -first[a]))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Parse the final answer", [('final_answer("4 x 6 = 24\\n24 - 6 = 18\\nAnswer: 18")', '18'), ('final_answer("answer: 3\\nThen more\\nANSWER:  7 ")', '7'), ('final_answer("no idea")', None)]))
    results.append(check("Task 2: Self consistency vote", [('majority(["18", "20", "18", "16"])', '18'), ('majority(["7", "5", "5", "7"])', '7'), ('majority([None, "3", None])', '3'), ('majority([])', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
