# 3.2 Demos that land
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Score a demo run
# Write trust(beats, hit, fallback_points). Each beat that runs cleanly scores 2. hit is the number
# of the beat where a failure happened, or 0 for none. The failed beat scores fallback_points
# instead of 2. Return the total.
# Why it works: Scoring a rehearsal makes the cost of a bad fallback visible before the real
# meeting.

def trust(beats, hit, fallback_points):
    if hit == 0:
        return 2 * beats
    return 2 * (beats - 1) + fallback_points


# ================================================================== task 2: Run a preflight
# Write preflight(laptop, checks). laptop is a dictionary with keys seed, cache, video,
# notifications (True or False) and width (a number). checks is a list of names among "seed",
# "cache", "video", "quiet" and "screen". seed, cache and video pass when the key is True. quiet
# passes when notifications is False. screen passes when width is 1280 or more. Return the list of
# failing check names in the order given.
# Why it works: A checklist in code runs the same way every time, even when you are nervous.

def preflight(laptop, checks):
    rules = {
        "seed": lambda l: l["seed"],
        "cache": lambda l: l["cache"],
        "video": lambda l: l["video"],
        "quiet": lambda l: not l["notifications"],
        "screen": lambda l: l["width"] >= 1280,
    }
    return [name for name in checks if not rules[name](laptop)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Score a demo run", [('trust(4, 0, 0)', 8), ('trust(4, 3, 1)', 7), ('trust(4, 2, -2)', 4), ('trust(5, 5, 2)', 10)]))
    results.append(check("Task 2: Run a preflight", [('preflight({"seed": True, "cache": False, "video": True, "notifications": True, "width": 1920}, ["seed", "cache", "quiet"])', ['cache', 'quiet']), ('preflight({"seed": True, "cache": True, "video": True, "notifications": False, "width": 1920}, ["seed", "cache", "video", "quiet", "screen"])', []), ('preflight({"seed": False, "cache": True, "video": False, "notifications": False, "width": 1024}, ["screen", "video", "seed"])', ['screen', 'video', 'seed'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
