# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_callables" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from collections.abc import Callable
from functools import wraps
from typing import Self, overload, override


def logged[**P, R](fn: Callable[P, R]) -> Callable[P, R]:   # ParamSpec keeps the signature
    @wraps(fn)
    def inner(*args: P.args, **kwargs: P.kwargs) -> R:
        print("calling", fn.__name__, args, kwargs)
        return fn(*args, **kwargs)
    return inner


@logged
def pay(amount: float, upi: str) -> str:
    return f"paid {amount} to {upi}"


@overload
def double(x: int) -> int: ...
@overload
def double(x: str) -> str: ...
def double(x: int | str) -> int | str:        # one body, two precise signatures
    return x * 2


class Query:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def where(self, cond: str) -> Self:        # Self: subclasses get their own type back
        self.parts.append(cond)
        return self


class Base:
    def area(self) -> float:
        return 0.0


class Square(Base):
    @override                                  # a checker errors if Base has no area()
    def area(self) -> float:
        return 4.0


print(pay(250.0, upi="shop@upi"))
print(double(21), double("ab"))
print(Query().where("age > 12").where("city = 'Pune'").parts, Square().area())
