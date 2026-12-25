# 5.1 Logs, Kafka and brokers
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


# ================================================================== task 1: Deal out the partitions, and move as few as possible
# Write rebalance(old, members, partitions). old is a dictionary from member to its list of
# partitions, members is the list of members that are alive now, and partitions is the number of
# partitions, numbered from 0. Return a new dictionary from member to a sorted list. Every partition
# has exactly one member. The counts differ by at most 1, and members that come earlier in members
# get the larger counts. A member keeps its lowest old partitions, up to its new count. The free
# partitions are dealt out in increasing order to the members in the order of the list, each being
# filled up before the next.
# Why it works: The last test shows why this is worth the trouble. Member b has died, and a and c
# keep everything they had. Only the two partitions of b move. A simple deal by turns would be
# shorter to write, and it would move partitions between healthy members, which then have to stop,
# save their places and begin somewhere else. The usual mistake is to forget the last member with
# zero partitions, which must still appear in the result.

def rebalance(old, members, partitions):
    base, extra = divmod(partitions, len(members))
    count = {m: base + (i < extra) for i, m in enumerate(members)}
    new = {m: sorted(old.get(m, []))[:count[m]] for m in members}
    taken = {p for ps in new.values() for p in ps}
    free = [p for p in range(partitions) if p not in taken]
    for m in members:
        while len(new[m]) < count[m]:
            new[m].append(free.pop(0))
        new[m].sort()
    return new


# ================================================================== task 2: What a crash repeats
# A worker reads events 0, 1, 2 and so on, one after another. Write handled(total, every, crashes).
# The worker saves its place after each every events that it has handled since it started or since
# the last saving. crashes is a list of numbers. The first run of the worker crashes after it has
# handled that many events and before it could save them, the second run after the second number,
# and so on. After the list no run crashes. Every run starts at the saved place. Return a list with
# the number of times that each event was handled. If a crash number is larger than what is left,
# the run simply finishes.
# Why it works: In the fourth test the place is saved after every single event, and still event 1 is
# handled twice. The worker did the work, and the crash came before the saving. Saving more often
# makes the repetition smaller, and it never makes it zero. In the fifth test the whole list is
# handled three times, because the worker never gets far enough to save. This happens in real
# systems when a batch is larger than what a worker can finish between two restarts.

def handled(total, every, crashes):
    times = [0] * total
    saved = 0
    for crash in [*crashes, None]:
        place, since = saved, 0
        done = 0
        while place < total:
            times[place] += 1
            place += 1
            done += 1
            since += 1
            if done == crash:
                break
            if since == every:
                saved, since = place, 0
        else:
            return times
    return times


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Deal out the partitions, and move as few as possible", [('rebalance({}, ["a"], 4)', {'a': [0, 1, 2, 3]}), ('rebalance({"a": [0, 1, 2, 3]}, ["a", "b"], 4)', {'a': [0, 1], 'b': [2, 3]}), ('rebalance({"a": [0, 1], "b": [2, 3]}, ["b"], 4)', {'b': [0, 1, 2, 3]}), ('rebalance({"a": [0, 1], "b": [2, 3]}, ["a", "b", "c"], 4)', {'a': [0, 1], 'b': [2], 'c': [3]}), ('rebalance({"a": [0], "b": [1]}, ["a", "b", "c"], 2)', {'a': [0], 'b': [1], 'c': []}), ('rebalance({"a": [0, 3], "b": [1, 4], "c": [2, 5]}, ["a", "c"], 6)', {'a': [0, 1, 3], 'c': [2, 4, 5]})]))
    results.append(check("Task 2: What a crash repeats", [('handled(5, 2, [])', [1, 1, 1, 1, 1]), ('handled(5, 2, [3])', [1, 1, 2, 1, 1]), ('handled(6, 3, [2, 2])', [3, 3, 1, 1, 1, 1]), ('handled(6, 1, [2])', [1, 2, 1, 1, 1, 1]), ('handled(4, 10, [4, 4])', [3, 3, 3, 3]), ('handled(3, 2, [9])', [1, 1, 1])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
