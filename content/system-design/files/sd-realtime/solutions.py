# 6.2 Realtime: long polling, SSE, WebSockets and presence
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


# ================================================================== task 1: What does the returning client get?
# Write resume(memory, newest, last). memory is a list of pairs (number, text) in rising order
# without holes. It holds the newest events and can be empty. newest is the highest number ever
# given, and last is the last number the client has worked through. Return the text "load" if the
# client must load the present state, because it names a number that does not exist yet, or because
# something it needs is no longer in the memory. Otherwise return the list of texts it has missed,
# which may be empty.
# Why it works: The solution does not look at the oldest number at all. It knows how many events the
# client needs, namely newest minus last, and checks that it found as many. This also covers the
# empty memory, which is the case after a restart of the store and the one that most first attempts
# get wrong. The fourth test catches those who forget the client from the future.

def resume(memory, newest, last):
    if last > newest:
        return "load"
    missed = [text for number, text in memory if number > last]
    if len(missed) != newest - last:            # there must be exactly this many
        return "load"
    return missed


# ================================================================== task 2: Who has a green dot?
# Write online(signs, now, patience). signs is a list of triples (second, person, device) in any
# order. Signs from the future, with a second greater than now, must be ignored. A device is there
# if its last sign is less than patience seconds old. A person is online if at least one device is
# there. Return the sorted list of pairs (person, number of devices that are there), only for people
# who are online.
# Why it works: The third test gives the signs in the wrong order, as networks do. If you simply
# overwrite the last sign with whatever comes later in the list, Ben is offline. Signs from the
# future sound strange, but devices with a wrong clock send them, and one such sign would keep a dot
# green for hours. The safest way is to use the clock of the server and never the one of the device.

def online(signs, now, patience):
    last = {}
    for second, person, device in signs:
        if second <= now:
            key = (person, device)
            last[key] = max(second, last.get(key, second))
    count = {}
    for (person, device), second in last.items():
        if now - second < patience:
            count[person] = count.get(person, 0) + 1
    return sorted(count.items())


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: What does the returning client get?", [('resume([(4, "d"), (5, "e")], 5, 3)', ['d', 'e']), ('resume([(4, "d"), (5, "e")], 5, 5)', []), ('resume([(4, "d"), (5, "e")], 5, 2)', 'load'), ('resume([(4, "d"), (5, "e")], 5, 9)', 'load'), ('resume([], 5, 5)', []), ('resume([], 5, 4)', 'load'), ('resume([(4, "d"), (5, "e")], 5, 4)', ['e'])]))
    results.append(check("Task 2: Who has a green dot?", [('online([(0, "asha", "phone"), (5, "asha", "laptop"), (5, "ben", "phone")], 10, 25)', [('asha', 2), ('ben', 1)]), ('online([(0, "asha", "phone"), (20, "asha", "laptop"), (5, "ben", "phone")], 30, 25)', [('asha', 1)]), ('online([(20, "ben", "phone"), (0, "ben", "phone")], 30, 25)', [('ben', 1)]), ('online([(50, "ben", "phone")], 30, 25)', []), ('online([], 30, 25)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
