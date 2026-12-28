# 4.2 Time, order and unique ids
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


# ================================================================== task 1: Throw away only what is really old
# A vector clock is a dictionary from a name to a number, and a missing name counts as 0. Write
# relation(a, b), which returns "equal", "before", "after" or "concurrent", seen from a. Then write
# keep(versions). It gets a list of pairs (clock, value) and returns the list of values that are not
# older than any other version, in the order of the input. If two versions have equal clocks, keep
# only the first of them.
# Why it works: The third test is the trap. A name with the number 0 and a missing name mean the
# same, so comparing the dictionaries directly would call them different. In the fifth test one
# version knows both others and replaces them. That is the version that somebody wrote after
# merging.

def relation(a, b):
    names = a.keys() | b.keys()
    less = all(a.get(n, 0) <= b.get(n, 0) for n in names)
    more = all(a.get(n, 0) >= b.get(n, 0) for n in names)
    if less and more:
        return "equal"
    return "before" if less else "after" if more else "concurrent"


def keep(versions):
    good = []
    for i, (clock, value) in enumerate(versions):
        older = any(relation(clock, other) == "before" for other, _ in versions)
        twin = any(relation(clock, other) == "equal" for other, _ in versions[:i])
        if not older and not twin:
            good.append(value)
    return good


# ================================================================== task 2: An id maker for a clock that goes back
# Write make_ids(times, machine, patience). times are the readings of the clock in milliseconds, one
# for each request. The id is time * 1024 + machine * 16 + counter, so there are 64 machines and 16
# ids for each millisecond. If the clock went back by at most patience ms since the last id, pretend
# that it still shows the time of the last id and go on counting. If it went back further, add None
# to the result and do not change anything. If the counter would become 16, use the next millisecond
# with the counter 0. Return the list of ids.
# Why it works: In the fourth test the counter is full, and the maker borrows the next millisecond
# from the future. After that its own time is ahead of the clock, and the next request with time 1
# looks like a clock that went back. The patience of 1 ms covers this. With a patience of 0 the same
# request would get None, although the clock did nothing wrong. So a maker that borrows from the
# future needs at least a little patience.

def make_ids(times, machine, patience):
    last, counter, out = -1, 0, []
    for now in times:
        if last - now > patience:
            out.append(None)
            continue
        if now > last:
            last, counter = now, 0
        else:
            counter += 1
            if counter == 16:
                last, counter = last + 1, 0
        out.append(last * 1024 + machine * 16 + counter)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Throw away only what is really old", [('relation({"p": 1}, {"p": 2})', 'before'), ('relation({"p": 2}, {"p": 1, "l": 1})', 'concurrent'), ('relation({"p": 1, "l": 0}, {"p": 1})', 'equal'), ('keep([({"p": 1}, "milk"), ({"p": 2}, "tea"), ({"p": 1, "l": 1}, "rice")])', ['tea', 'rice']), ('keep([({"p": 2, "l": 1}, "all"), ({"p": 2}, "tea"), ({"p": 1, "l": 1}, "rice")])', ['all']), ('keep([({"p": 1}, "a"), ({"p": 1}, "b")])', ['a'])]))
    results.append(check("Task 2: An id maker for a clock that goes back", [('make_ids([5, 5, 6], 3, 0)', [5168, 5169, 6192]), ('make_ids([10, 8, 10], 0, 5)', [10240, 10241, 10242]), ('make_ids([10, 2, 11], 0, 5)', [10240, None, 11264]), ('make_ids([1] * 18, 1, 1)[-3:]', [1055, 2064, 2065]), ('len(set(make_ids([1] * 100, 1, 99)))', 100)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
