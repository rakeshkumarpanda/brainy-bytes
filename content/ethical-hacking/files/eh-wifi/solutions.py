# 2.1 WiFi defence: WPA3, Enterprise certificates, frame protection and rogue detection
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


# ================================================================== task 1: Rogue access point checker
# Write rogues(approved, heard). approved is a dict from each approved BSSID (radio address) to its
# SSID (network name). heard is a list of (bssid, ssid) pairs from a scan. Return the sorted list of
# distinct BSSIDs that are not approved but use one of the SSIDs found in approved.
# Why it works: This is the core of evil twin detection in every WIDS.

def rogues(approved, heard):
    names = set(approved.values())
    return sorted({b for b, s in heard if b not in approved and s in names})


# ================================================================== task 2: WiFi profile auditor
# Write audit(profile). profile is a dict with keys eap, validate_server_cert, server_name and pmf.
# Return a sorted list of problem codes: "no_cert_check" if validate_server_cert is False, "no_name"
# if it is True but server_name is empty or None, "not_tls" if eap is not "EAP-TLS", "pmf" if pmf is
# not "required".
# Why it works: Run checks like this over every managed device’s profile.

def audit(profile):
    out = []
    if not profile["validate_server_cert"]:
        out.append("no_cert_check")
    elif not profile["server_name"]:
        out.append("no_name")
    if profile["eap"] != "EAP-TLS":
        out.append("not_tls")
    if profile["pmf"] != "required":
        out.append("pmf")
    return sorted(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Rogue access point checker", [('rogues({"a": "Staff"}, [("a", "Staff"), ("b", "Staff"), ("c", "Cafe")])', ['b']), ('rogues({}, [("x", "Any")])', []), ('rogues({"a": "Staff", "b": "Guest"}, [("z", "Guest"), ("y", "Staff")])', ['y', 'z'])]))
    results.append(check("Task 2: WiFi profile auditor", [('audit({"eap": "EAP-TLS", "validate_server_cert": True, "server_name": "r.x", "pmf": "required"})', []), ('audit({"eap": "PEAP", "validate_server_cert": False, "server_name": None, "pmf": "optional"})', ['no_cert_check', 'not_tls', 'pmf']), ('audit({"eap": "EAP-TLS", "validate_server_cert": True, "server_name": "", "pmf": "required"})', ['no_name'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
