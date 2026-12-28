# 7.5 Several regions and disaster recovery
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Choose the way back
# Write way_back(backups, gap, mistake). All times are minutes. backups is a list of the times at
# which base backups ended. The log is archived without a hole up to the time gap, or completely if
# gap is None. The mistake happened at the time mistake. We want the state one minute before it.
# Choose the latest backup that is not later than mistake − 1. Replay from there, but not over the
# gap if it lies at or after the chosen backup and before the target. Return a pair: the time of the
# backup and the time that is reached. Return None if no backup is early enough. A gap before the
# chosen backup does no harm.
# Why it works: The third test is the interesting one. The hole lies before the newest backup, and
# the newest backup already contains all of that time. So a fresh base backup also heals old holes
# in the archive, which is a good reason to make one each night. The fourth test shows that a backup
# taken in the minute of the mistake is of no use, since it already contains the damage.

def way_back(backups, gap, mistake):
    target = mistake - 1
    usable = [b for b in backups if b <= target]
    if not usable:
        return None
    base = max(usable)
    if gap is not None and base <= gap < target:
        return (base, gap)
    return (base, target)


# ================================================================== task 2: Pull at the hidden strings
# Write broken_steps(steps, needs, dead). steps is the plan, a list of names in order. needs is a
# dictionary from a name to the list of things it needs. These things may need other things again,
# which stand in the same dictionary. dead is a set of names that are gone. Return the list of
# steps, in the order of the plan, that cannot be done because they are dead or need something dead,
# directly or through others. The needs may form a circle, so do not run in it for ever.
# Why it works: In the first test the step called login does not mention the database at all. It
# needs the login service, and that one needs the database. Such strings of length two are the ones
# that people miss when they read a plan. The set called seen is what stops the walk in the third
# test, where two things need each other.

def broken_steps(steps, needs, dead):
    def hit(name):
        seen, todo = set(), [name]
        while todo:
            x = todo.pop()
            if x in dead:
                return True
            if x in seen:
                continue
            seen.add(x)
            todo.extend(needs.get(x, []))
        return False
    return [s for s in steps if hit(s)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Choose the way back", [('way_back([0, 1440], None, 2000)', (1440, 1999)), ('way_back([0, 1440], 1700, 2000)', (1440, 1700)), ('way_back([0, 1440], 900, 2000)', (1440, 1999)), ('way_back([0, 1440], None, 1440)', (0, 1439)), ('way_back([500], None, 300)', None)]))
    results.append(check("Task 2: Pull at the hidden strings", [("broken_steps(['login', 'promote', 'dns'], {'login': ['idp'], 'idp': ['db-a'], 'dns': ['control']}, {'db-a'})", ['login']), ("broken_steps(['login', 'promote', 'dns'], {'login': ['idp'], 'idp': ['db-a'], 'dns': ['control']}, {'db-a', 'control'})", ['login', 'dns']), ("broken_steps(['a'], {'a': ['b'], 'b': ['a']}, {'c'})", []), ("broken_steps(['a', 'b'], {}, {'b'})", ['b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
