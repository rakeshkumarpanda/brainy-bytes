# 8.13 Object oriented design and patterns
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


# ================================================================== task 1: A card with a daily limit
# Write a class LimitCard(cents, limit) with the methods top_up(cents), pay(cents), new_day() and
# balance(). The method pay takes the money and returns True only if the amount is above zero, there
# is enough on the card, and the sum paid since the last new_day does not go above limit. Otherwise
# it returns False and changes nothing. The method top_up returns True and adds the amount if it is
# above zero, else it returns False. The function play(card, steps) is given. It runs a list of
# steps and returns the answers.
# Why it works: The three conditions stand together in one line, before the first change. A solution
# that takes the money first and gives it back when the limit is reached also passes these tests,
# but it is wrong for a moment, and another thread may look in that moment. In the first test the
# 2.50 are refused and must not count for the day, otherwise the 1.50 would be refused as well.

class LimitCard:
    def __init__(self, cents, limit):
        self._cents, self._limit, self._today = cents, limit, 0

    def top_up(self, cents):
        if cents <= 0:
            return False
        self._cents += cents
        return True

    def pay(self, cents):
        if cents <= 0 or cents > self._cents or self._today + cents > self._limit:
            return False
        self._cents -= cents
        self._today += cents
        return True

    def new_day(self):
        self._today = 0

    def balance(self):
        return self._cents


def play(card, steps):
    return [getattr(card, name)(*args) for name, *args in steps]


# ================================================================== task 2: Put the wrappers on in the given order
# A service is a function that takes a key and returns a value or raises ConnectionError. Write
# wrap(service, names, log). names lists wrappers from the outside to the inside and may contain
# "log", "cache" and "retry". The wrapper log appends the key to the list log and passes on. The
# wrapper cache remembers values by key and never remembers an error. The wrapper retry tries up to
# 3 times and then lets the last error through. Return the wrapped function. The helper trial(names,
# failures, keys) is given. It returns the answers, the log and the number of real calls.
# Why it works: Each wrapper takes a function and returns a function of the same kind. That is the
# whole decorator pattern, and here it needs no class. The makers stand in a table, which is a small
# factory. In the third test the first question fails and must not be remembered, otherwise the
# cache would repeat the error for ever.

def wrap(service, names, log):
    def with_log(inner):
        def f(key):
            log.append(key)
            return inner(key)
        return f

    def with_cache(inner):
        kept = {}
        def f(key):
            if key not in kept:
                kept[key] = inner(key)
            return kept[key]
        return f

    def with_retry(inner):
        def f(key):
            for n in range(3):
                try:
                    return inner(key)
                except ConnectionError:
                    if n == 2:
                        raise
        return f

    makers = {"log": with_log, "cache": with_cache, "retry": with_retry}
    for name in reversed(names):
        service = makers[name](service)
    return service


def trial(names, failures, keys):
    calls, left, log = [], [failures], []

    def service(key):
        calls.append(key)
        if left[0] > 0:
            left[0] -= 1
            raise ConnectionError
        return key.upper()

    f, answers = wrap(service, names, log), []
    for key in keys:
        try:
            answers.append(f(key))
        except ConnectionError:
            answers.append("error")
    return answers, log, len(calls)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A card with a daily limit", [('play(LimitCard(2000, 800), [("pay", 650), ("pay", 250), ("pay", 150), ("balance",)])', [True, False, True, 1200]), ('play(LimitCard(2000, 800), [("pay", 800), ("pay", 1), ("new_day",), ("pay", 800), ("balance",)])', [True, False, None, True, 400]), ('play(LimitCard(100, 800), [("pay", 200), ("pay", -5), ("top_up", -5), ("top_up", 200), ("pay", 300), ("balance",)])', [False, False, False, True, True, 0])]))
    results.append(check("Task 2: Put the wrappers on in the given order", [('trial(["log", "cache", "retry"], 2, ["a", "a", "b"])', [['A', 'A', 'B'], ['a', 'a', 'b'], 4]), ('trial(["cache", "retry", "log"], 2, ["a", "a", "b"])', [['A', 'A', 'B'], ['a', 'a', 'a', 'b'], 4]), ('trial(["cache", "log"], 1, ["a", "a", "a"])', [['error', 'A', 'A'], ['a', 'a'], 2]), ('trial(["retry"], 5, ["a", "a"])', [['error', 'A'], [], 6])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
