# 1.1 Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers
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


# ================================================================== task 1: A PBKDF2 verifier
# Write verify(pw, stored). stored looks like "pbkdf2_sha256$ITER$SALTHEX$HASHHEX". Recompute
# hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(SALTHEX), int(ITER)) and compare its hex
# with HASHHEX using hmac.compare_digest. Return True or False.
# Why it works: Storing the settings with the hash is what makes later upgrades possible.

import hashlib, hmac

def verify(pw, stored):
    _, it, salt_hex, dk_hex = stored.split("$")
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), int(it))
    return hmac.compare_digest(dk.hex(), dk_hex)


# ================================================================== task 2: A secret finder
# Write find_keys(text). Return the list of every substring of text that matches the pattern
# AKIA[0-9A-Z]{16}, in order.
# Why it works: Tools like gitleaks run hundreds of such patterns on every commit.

import re

def find_keys(text):
    return re.findall(r"AKIA[0-9A-Z]{16}", text)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A PBKDF2 verifier", [('verify("abc", "pbkdf2_sha256$1000$00$" + __import__("hashlib").pbkdf2_hmac("sha256", b"abc", bytes.fromhex("00"), 1000).hex())', True), ('verify("abd", "pbkdf2_sha256$1000$00$" + __import__("hashlib").pbkdf2_hmac("sha256", b"abc", bytes.fromhex("00"), 1000).hex())', False)]))
    results.append(check("Task 2: A secret finder", [('find_keys("key: AKIAABCDEFGHIJKLMNOP end")', ['AKIAABCDEFGHIJKLMNOP']), ('find_keys("nothing here")', []), ('find_keys("AKIA0000000000000000 AKIA1111111111111111")', ['AKIA0000000000000000', 'AKIA1111111111111111'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
