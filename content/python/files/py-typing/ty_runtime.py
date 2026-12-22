# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_runtime" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from dataclasses import dataclass, fields
from typing import get_type_hints


@dataclass
class Signup:
    name: str
    age: int


def validate(obj) -> list[str]:
    """Check each field against its hint at run time (a tiny pydantic)."""
    problems = []
    for f in fields(obj):
        want = get_type_hints(type(obj))[f.name]
        got = getattr(obj, f.name)
        if not isinstance(got, want):
            problems.append(f"{f.name}: expected {want.__name__}, got {type(got).__name__}")
    return problems


print(validate(Signup("Asha", 15)))
print(validate(Signup("Ben", "fifteen")))      # the dataclass happily stores the wrong type
