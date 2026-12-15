# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_dicts" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from typing import Final, Literal, NewType, NotRequired, ReadOnly, TypedDict


class Address(TypedDict):
    city: str
    pin: str
    landmark: NotRequired[str]                 # may be missing


class Product(TypedDict):
    sku: ReadOnly[str]                         # a checker forbids changing it (3.13+)
    price: float


Status = Literal["placed", "shipped", "delivered"]
UserId = NewType("UserId", int)                # an int that a checker treats as its own type
MAX_ITEMS: Final = 50


def label(a: Address) -> str:
    return a["city"] + " " + a["pin"] + (" near " + a["landmark"] if "landmark" in a else "")


home: Address = {"city": "Pune", "pin": "411001"}
print(label(home), label({"city": "Agra", "pin": "282001", "landmark": "Taj Mahal"}))
p: Product = {"sku": "TEA-1", "price": 120.0}
uid = UserId(42)
s: Status = "shipped"
print(p, uid, type(uid).__name__, s, MAX_ITEMS)
print(Address.__required_keys__, Address.__optional_keys__)
