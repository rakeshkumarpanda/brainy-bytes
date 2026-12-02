# 1.3 Chunking: preparing documents for retrieval
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Fixed size chunks with overlap
# Write windows(words, size, overlap). words is a list of strings. Return a list of chunks (each a
# list of words). Chunk i starts at i × (size − overlap). Stop after the first chunk that reaches
# the end. An empty list gives [].
# Hint: range with a step of size minus overlap, and break once a chunk reaches the end.

def windows(words, size, overlap):
    # your code here
    pass


# ================================================================== task 2: Add heading paths
# Write with_headings(lines). lines is a list of strings from a Markdown file. A line starting with
# "# " sets the level 1 heading (and clears level 2). A line starting with "## " sets the level 2
# heading. Any other non empty line becomes a chunk "H1 > H2: text", or "H1: text" when there is no
# level 2 heading, or just "text" when there is no heading. Return the list of chunks.
# Hint: Track the current level 1 and level 2 headings as you walk the lines.

def with_headings(lines):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Fixed size chunks with overlap", [('windows(list("abcdefg"), 3, 1)', [['a', 'b', 'c'], ['c', 'd', 'e'], ['e', 'f', 'g']]), ('windows(list("abcde"), 2, 0)', [['a', 'b'], ['c', 'd'], ['e']]), ('windows([], 3, 1)', []), ('windows(list("ab"), 5, 2)', [['a', 'b']])]))
    results.append(check("Task 2: Add heading paths", [('with_headings(["# Returns", "Keep the box.", "## Electronics", "7 days."])', ['Returns: Keep the box.', 'Returns > Electronics: 7 days.']), ('with_headings(["Hello", "", "# A", "## B", "x", "# C", "y"])', ['Hello', 'A > B: x', 'C: y'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
