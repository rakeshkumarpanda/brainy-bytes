# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_narrow" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from typing import TypeIs, assert_never


def shout(name: str | None) -> str:
    if name is None:                           # after this, a checker knows name is a str
        return "NOBODY"
    return name.upper()


def is_str_list(xs: list[object]) -> TypeIs[list[str]]:   # 3.13+: a custom narrowing check
    return all(isinstance(x, str) for x in xs)


def describe(value: int | str | list[int]) -> str:
    match value:
        case int():
            return f"number {value + 1}"
        case str():
            return f"text {value.title()}"
        case list():
            return f"list of {len(value)}"
        case _:
            assert_never(value)               # a checker proves this line can never run


print(shout(None), shout("asha"))
data: list[object] = ["a", "b"]
if is_str_list(data):
    print(", ".join(data))
print(describe(41), describe("hello world"), describe([1, 2, 3]))
