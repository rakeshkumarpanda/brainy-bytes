# 1.1 What RAG is and why language models need it
# Model solutions. Try practice.py first.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Build a prompt with numbered sources
# Write build_prompt(question, chunks). chunks is a list of strings. Return one string made of the
# line Answer only from the sources below. Cite them like [1]., then one line per chunk written as
# [n] text starting at 1, then the line Question: followed by the question. Join lines with a
# newline.
# Why it works: Numbered sources let the model cite and let your code check the citations.

def build_prompt(question, chunks):
    lines = ["Answer only from the sources below. Cite them like [1]."]
    lines += [f"[{i}] {c}" for i, c in enumerate(chunks, 1)]
    lines.append("Question: " + question)
    return "\n".join(lines)


# ================================================================== task 2: Check the citations in an answer
# Write bad_citations(answer, n_sources). Find every citation written as [number] in answer. Return
# a sorted list of the distinct numbers that are not between 1 and n_sources. Use the re module.
# Why it works: A citation to a source that was never given is a sure sign of a made up claim.

import re

def bad_citations(answer, n_sources):
    nums = {int(x) for x in re.findall(r"\[(\d+)\]", answer)}
    return sorted(n for n in nums if not 1 <= n <= n_sources)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build a prompt with numbered sources", [('build_prompt("When?", ["Opens at 8."])', 'Answer only from the sources below. Cite them like [1].\n[1] Opens at 8.\nQuestion: When?'), ('build_prompt("Q", ["a", "b"]).splitlines()[2]', '[2] b'), ('build_prompt("Q", []).splitlines()', ['Answer only from the sources below. Cite them like [1].', 'Question: Q'])]))
    results.append(check("Task 2: Check the citations in an answer", [('bad_citations("Open at 8 [1]. Closed Sunday [3].", 2)', [3]), ('bad_citations("No cites.", 3)', []), ('bad_citations("[0] [2] [2] [5]", 4)', [0, 5])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
