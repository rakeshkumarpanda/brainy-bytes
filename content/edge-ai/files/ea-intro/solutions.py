# 1.1 What edge AI is: AI on the device in your hand
# Model solutions. Try practice.py first.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).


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


# ================================================================== task 1: Cloud round trip time
# Write cloud_ms(kb, mbps, rtt_ms, server_ms) that returns the total time in milliseconds to send kb
# kilobytes over an upload of mbps megabits per second, plus the round trip and the server time.
# Round to 1 decimal.
# Why it works: Upload time often dominates for photos and video on weak networks.

def cloud_ms(kb, mbps, rtt_ms, server_ms):
    upload = kb * 8 / (mbps * 1000) * 1000
    return round(rtt_ms + upload + server_ms, 1)


# ================================================================== task 2: BLERP verdict
# Write verdict(scores) for a list of five scores (0, 1 or 2) in BLERP order. Return "edge" if the
# total is 5 or more, or if latency or privacy (positions 1 and 4) score 2. Otherwise return
# "cloud".
# Why it works: Real decisions also weigh engineering cost, but BLERP is a good first filter.

def verdict(scores):
    if sum(scores) >= 5 or scores[1] == 2 or scores[4] == 2:
        return "edge"
    return "cloud"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Cloud round trip time", [('cloud_ms(300, 10, 50, 15)', 305.0), ('cloud_ms(100, 50, 20, 10)', 46.0), ('cloud_ms(1000, 1, 150, 20)', 8170.0)]))
    results.append(check("Task 2: BLERP verdict", [('verdict([2, 2, 1, 1, 2])', 'edge'), ('verdict([0, 0, 0, 0, 1])', 'cloud'), ('verdict([0, 2, 0, 0, 0])', 'edge'), ('verdict([1, 1, 1, 1, 0])', 'cloud')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
