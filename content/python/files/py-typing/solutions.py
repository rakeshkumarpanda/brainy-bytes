# 3.4 Type hints in depth: generics, protocols and checkers
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: Hints that make sense
# The function average(scores) must take a list of ints and return a float, or None when the list is
# empty. Fix the body so it returns None for an empty list instead of crashing, and keep the hints
# list[int] and float | None.
# Why it works: A checker reads float | None and forces every caller to handle the None case, which
# is exactly the bug the starter had.

def average(scores: list[int]) -> float | None:
    if not scores:
        return None
    return sum(scores) / len(scores)


# ================================================================== task 2: A generic stack with peek
# Write a generic class Stack[T] with push(item), pop() and peek(). pop and peek raise
# IndexError("empty stack") when there is nothing. Add run(ops) that takes a list like ["push 3",
# "push 5", "peek", "pop", "pop", "pop"], runs them on a Stack[int] and returns a list of results:
# the value for peek and pop, and "error" when they raise. push gives no result.
# Why it works: class Stack[T] lets the checker know that Stack[int]().pop() returns an int, so
# callers get correct autocomplete and errors without any casts.

class Stack[T]:
    def __init__(self) -> None:
        self.items: list[T] = []

    def push(self, item: T) -> None:
        self.items.append(item)

    def pop(self) -> T:
        if not self.items:
            raise IndexError("empty stack")
        return self.items.pop()

    def peek(self) -> T:
        if not self.items:
            raise IndexError("empty stack")
        return self.items[-1]


def run(ops: list[str]) -> list[int | str]:
    s = Stack[int]()
    out: list[int | str] = []
    for op in ops:
        if op.startswith("push"):
            s.push(int(op.split()[1]))
            continue
        try:
            out.append(s.pop() if op == "pop" else s.peek())
        except IndexError:
            out.append("error")
    return out


# ================================================================== task 3: Check API data against a TypedDict
# Write problems(data, shape) where shape is a TypedDict class. Return a sorted list of messages:
# "missing: key" for each required key that is absent, "extra: key" for each key the TypedDict does
# not declare, and "wrong: key" when a value is not an instance of the declared type (use
# typing.get_type_hints(shape) and isinstance, all declared types here are plain classes). Use
# shape.__required_keys__.
# Why it works: This is a tiny version of what pydantic and FastAPI do for every request: compare
# real data with declared types and report every problem at once, so the caller can fix them all in
# one go.

from typing import NotRequired, TypedDict, get_type_hints


class User(TypedDict):
    id: int
    name: str
    city: NotRequired[str]


def problems(data, shape):
    hints = get_type_hints(shape)
    out = [f"missing: {k}" for k in shape.__required_keys__ if k not in data]
    for key, value in data.items():
        if key not in hints:
            out.append(f"extra: {key}")
        elif not isinstance(value, hints[key]):
            out.append(f"wrong: {key}")
    return sorted(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Hints that make sense", [('average([80, 90, 100])', 90.0), ('average([])', None), ('average([7])', 7.0)]))
    results.append(check("Task 2: A generic stack with peek", [('run(["push 3", "push 5", "peek", "pop", "pop", "pop"])', [5, 5, 3, 'error']), ('run(["peek"])', ['error']), ('run(["push 1", "push 2", "push 3", "pop", "peek"])', [3, 2])]))
    results.append(check("Task 3: Check API data against a TypedDict", [('problems({"id": 1, "name": "Asha"}, User)', []), ('problems({"id": "1", "city": "Pune"}, User)', ['missing: name', 'wrong: id']), ('problems({"id": 2, "name": "Ben", "age": 9}, User)', ['extra: age']), ('problems({"id": 3, "name": "Cy", "city": 5}, User)', ['wrong: city'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
