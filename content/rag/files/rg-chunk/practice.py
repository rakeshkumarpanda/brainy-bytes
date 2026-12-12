# 1.2 Chunking strategies
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Pack sentences into chunks
# Write pack(sentences, size). Add sentences to the current chunk, joined by one space, while the
# result stays within size characters. When the next sentence would not fit, start a new chunk. A
# single long sentence becomes its own chunk. Return the list of chunks.
# Hint: Build the next string first, then decide whether to flush.

def pack(sentences, size):
    # your code here
    pass


# ================================================================== task 2: Fixed size chunks with overlap
# Write fixed(text, size, overlap). Chunks start at 0, then every size - overlap characters, and
# each is text[start:start + size]. Stop after the chunk that reaches the end of the text.
# Hint: Loop on the start position and stop once a chunk reaches the end.

def fixed(text, size, overlap):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pack sentences into chunks", [('pack(["Aa.", "Bb.", "Cc."], 7)', ['Aa. Bb.', 'Cc.']), ('pack(["A very long one.", "B."], 5)', ['A very long one.', 'B.']), ('pack([], 10)', [])]))
    results.append(check("Task 2: Fixed size chunks with overlap", [('fixed("abcdefghij", 4, 1)', ['abcd', 'defg', 'ghij']), ('fixed("abc", 5, 0)', ['abc']), ('fixed("abcdef", 3, 0)', ['abc', 'def'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
