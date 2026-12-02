# 1.3 Software supply chain defence: SBOMs, lockfiles, signing and SLSA (OWASP A03:2025)
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: SBOM advisory matcher
# Write affected(sbom, advisories). sbom maps package names to version strings like "2.14.1". Each
# advisory is a dict with pkg, bad_from and fixed. Return the sorted list of package names whose
# version v satisfies bad_from <= v < fixed, comparing versions as tuples of integers.
# Why it works: This is the core of every dependency scanner. Real ones also handle pre release tags
# and different version schemes.

def affected(sbom, advisories):
    v = lambda s: tuple(int(x) for x in s.split("."))
    out = set()
    for a in advisories:
        have = sbom.get(a["pkg"])
        if have and v(a["bad_from"]) <= v(have) < v(a["fixed"]):
            out.add(a["pkg"])
    return sorted(out)


# ================================================================== task 2: Lockfile hash verifier
# Write verify(lock, files). lock maps a name to a SHA-256 hex digest, files maps a name to bytes.
# Return a sorted list of names to refuse: any file whose name is not in lock or whose hash differs.
# Why it works: pip and npm do exactly this check when hashes are present, which is why a tampered
# mirror cannot slip a changed file in.

import hashlib

def verify(lock, files):
    bad = []
    for name, data in files.items():
        if lock.get(name) != hashlib.sha256(data).hexdigest():
            bad.append(name)
    return sorted(bad)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: SBOM advisory matcher", [('affected({"a": "2.14.1"}, [{"pkg": "a", "bad_from": "2.0.0", "fixed": "2.17.1"}])', ['a']), ('affected({"a": "2.9.0"}, [{"pkg": "a", "bad_from": "2.10.0", "fixed": "3.0.0"}])', []), ('affected({"a": "1.0.0", "b": "5.0.2"}, [{"pkg": "b", "bad_from": "5.0.0", "fixed": "5.0.3"}, {"pkg": "c", "bad_from": "1.0.0", "fixed": "2.0.0"}])', ['b'])]))
    results.append(check("Task 2: Lockfile hash verifier", [('verify({"a": hashlib.sha256(b"x").hexdigest()}, {"a": b"x"})', []), ('verify({"a": hashlib.sha256(b"x").hexdigest()}, {"a": b"y"})', ['a']), ('verify({}, {"b": b"z"})', ['b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
