# 2.4 Safe file uploads: allow lists, magic bytes, storage, scanning and serving
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: Magic byte checker
# Write matches(filename, data). Allowed extensions (any case): jpg and jpeg must start with bytes
# b"\xff\xd8\xff", png with b"\x89PNG", pdf with b"%PDF-". Return True only if the extension is
# allowed and data starts with its signature.
# Hint: Lower case the extension, look it up, then compare the first bytes.

def matches(filename, data):
    # your code here
    pass


# ================================================================== task 2: Zip Slip path checker
# Write safe_paths(names). names is a list of paths inside an archive. Return the list of names
# that, after posixpath.normpath(posixpath.join("out", name)), still start with "out/", in the same
# order.
# Hint: Join, normalise, then check the result is still inside the folder.

import posixpath

def safe_paths(names):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Magic byte checker", [('matches("a.JPG", b"\\xff\\xd8\\xff\\xe0")', True), ('matches("a.jpg", b"hello")', False), ('matches("a.pdf", b"%PDF-1.7")', True), ('matches("a.exe", b"MZ")', False), ('matches("noext", b"%PDF-")', False)]))
    results.append(check("Task 2: Zip Slip path checker", [('safe_paths(["a.txt", "../b.txt", "d/e.txt"])', ['a.txt', 'd/e.txt']), ('safe_paths(["d/../../x"])', []), ('safe_paths([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
