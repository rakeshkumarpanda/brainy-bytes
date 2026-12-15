# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_basics" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

def greet(name: str, times: int = 1) -> str:
    return ("Hi " + name + "! ") * times


print(greet("Asha", 2))
print(greet.__annotations__)
print(greet(["not", "a", "str"][0]))           # fine: the item is a str
print(greet("Ben", times=True))                # runs: True is an int (1), a checker would allow it too

count: int = "three"                           # Python does NOT check hints when it runs
print(count, type(count).__name__)


def later(x: Parcel) -> Parcel:                # Parcel is defined below: fine in 3.14
    return x


class Parcel:
    pass


import annotationlib
print(annotationlib.get_annotations(later, format=annotationlib.Format.STRING))
