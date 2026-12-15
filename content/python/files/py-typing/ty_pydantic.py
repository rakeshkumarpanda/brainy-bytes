# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_pydantic" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from pydantic import BaseModel, ValidationError


class Signup(BaseModel):
    name: str
    age: int
    email: str | None = None


print(Signup(name="Asha", age="15"))           # "15" is converted to 15
try:
    Signup(name="Ben", age="fifteen")
except ValidationError as e:
    print(e.error_count(), e.errors()[0]["type"], e.errors()[0]["loc"])
