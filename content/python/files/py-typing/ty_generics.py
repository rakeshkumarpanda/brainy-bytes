# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_generics" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from typing import TypeVar

T = TypeVar("T")                               # the old way (still works)


def first_old(items: list[T]) -> T:
    return items[0]


def first[T](items: list[T]) -> T:            # the new way (Python 3.12+, PEP 695)
    return items[0]


class Stack[T]:                                # a generic class
    def __init__(self) -> None:
        self.items: list[T] = []

    def push(self, item: T) -> None:
        self.items.append(item)

    def pop(self) -> T:
        return self.items.pop()


def biggest[N: (int, float)](a: N, b: N) -> N:   # T restricted to int or float
    return a if a > b else b


def longest[S: str](a: S, b: S) -> S:          # S must be str or a subclass (an upper bound)
    return a if len(a) >= len(b) else b


type Pair[K, V] = tuple[K, V]                  # a generic type alias (3.12+)

s = Stack[int]()
s.push(3)
s.push(8)
print(s.pop(), first([5, 6]), first_old(["a"]), biggest(2.5, 1.0), longest("tea", "coffee"))
pair: Pair[str, int] = ("age", 15)
print(pair, Stack.__type_params__, Pair.__value__)
