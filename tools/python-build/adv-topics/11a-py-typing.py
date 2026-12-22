# Advanced Python 3.4: type hints in depth. Checked against the Python 3.14 typing documentation and the typing
# specification (typing.python.org), PEP 484, PEP 544 (Protocol), PEP 589 and PEP 655 (TypedDict, NotRequired),
# PEP 586 (Literal), PEP 591 (Final), PEP 612 (ParamSpec), PEP 673 (Self), PEP 695 (type parameter syntax, 3.12),
# PEP 698 (override, 3.12), PEP 705 (ReadOnly, 3.13), PEP 742 (TypeIs, 3.13), PEP 649 and PEP 749 (deferred
# annotations and annotationlib, 3.14) and the Python 3.15 typing additions (PEP 728, PEP 747). Dropbox's story is
# from its 2019 engineering blog post on type checking 4 million lines of Python. The mypy outputs are real runs of
# mypy 2.4.1, and the pydantic output a real run of pydantic 2.14.4.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, lc, leet, files, grow, leet_items, show, term

chapter('py-typing')
K = Kit()

K.code('ty_basics', r'''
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
''')

K.code('ty_generics', r'''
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
''')

K.code('ty_protocol', r'''
from typing import Protocol, runtime_checkable


@runtime_checkable
class Sender(Protocol):                        # any class with this method fits, no inheritance needed
    def send(self, to: str, text: str) -> bool: ...


class Sms:
    def send(self, to: str, text: str) -> bool:
        print(f"SMS to {to}: {text}")
        return True


class Email:
    def send(self, to: str, text: str) -> bool:
        print(f"Email to {to}: {text}")
        return True


class Pigeon:
    def fly(self) -> None: ...


def notify(channel: Sender, to: str) -> bool:
    return channel.send(to, "Your parcel is out for delivery")


print(notify(Sms(), "98xxxxxx01"), notify(Email(), "asha@mail.com"))
print(isinstance(Sms(), Sender), isinstance(Pigeon(), Sender))   # only checks the method names
''')

K.code('ty_dicts', r'''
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
''')

K.code('ty_narrow', r'''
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
''')

K.code('ty_callables', r'''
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
''')

K.code('ty_runtime', r'''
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
''')

K.code('ty_pydantic', r'''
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
''')

ORDERS = '''from dataclasses import dataclass
from typing import Protocol, TypedDict, NotRequired, Literal


class Address(TypedDict):
    city: str
    pin: str
    landmark: NotRequired[str]


Status = Literal["placed", "shipped", "delivered"]


@dataclass
class Order:
    id: int
    status: Status
    address: Address


class Notifier(Protocol):
    def send(self, to: str, text: str) -> bool: ...


class Sms:
    def send(self, to: str, text: str) -> bool:
        return True


def ship(order: Order, via: Notifier) -> Order:
    order.status = "shiped"
    via.send(order.address["phone"], "On its way")
    return order


def find(orders: list[Order], id: int) -> Order | None:
    for o in orders:
        if o.id == id:
            return o
    return None


first = find([], 7)
print(first.status)
ship(Order(1, "placed", {"city": "Pune", "pin": 411001}), Sms())'''

SHELF = '''from collections.abc import Sequence


class Animal: ...
class Dog(Animal): ...


def feed_all(pets: list[Animal]) -> None:
    pets.append(Animal())


def count_all(pets: Sequence[Animal]) -> int:
    return len(pets)


dogs: list[Dog] = [Dog()]
feed_all(dogs)
print(count_all(dogs))


class Box[T]:
    def __init__(self, item: T) -> None:
        self.item = item

    def get(self) -> T:
        return self.item


b = Box(42)
reveal_type(b)
reveal_type(b.get())
text: str = b.get()'''

K.lesson('idea', 'Type hints in depth: why types help a dynamic language', f'''
{src('The Python 3.14 typing documentation, the typing specification at typing.python.org, PEP 484, 544, 586, 589, 591, 612, 649, 655, 673, 695, 698, 705, 742 and 749, the mypy and pydantic documentation. Checker outputs are real runs of mypy 2.4.1.')}
{wwh('A <b>type hint</b> is a note in your code that says what kind of value a name holds, such as <code>age: int</code> or <code>-&gt; str</code>. Python itself ignores the notes when it runs. Separate tools called <b>type checkers</b> (mypy, pyright, and newer ones such as ty and Pyrefly) read them and find mistakes <b>before</b> the program runs.',
     'Python lets any name hold any value, which is quick for small scripts. In a large program one wrong value, such as None where a name was expected, travels far before it crashes, often in front of a customer. Hints catch that class of bug while you type, make editors autocomplete correctly, and act as documentation that cannot go out of date because the checker tests it.',
     'Add hints to function parameters and return values first, run mypy or pyright in your editor and in CI, then add generics, Protocols and TypedDicts where the data has a shape. Use a runtime validator such as pydantic where data comes from outside (forms, JSON, files), because hints alone never check real input.')}
{scene('Dropbox and four million lines', '<p>Dropbox wrote its desktop and server code in Python. As the code grew to millions of lines, engineers spent more and more time just working out what each function expected. In 2019 the company described how it added type hints to about 4 million lines and checked them with mypy. New engineers could read the code faster, and whole groups of bugs were found before release. Instagram, Microsoft and many others took the same path.</p>')}
{viz('pytyping')}
{run('ty_basics')}
{note('From Python 3.14 annotations are <b>deferred</b> (PEP 649): Python stores them and works them out only when asked. That is why <code>later(x: Parcel)</code> works even though Parcel is defined below it. Read them with annotationlib.get_annotations.', 'tip')}
''', kw=['type hints', 'annotations', 'type checker', 'mypy', 'pyright', 'static typing', 'dynamic typing', 'PEP 484', 'PEP 649', 'deferred annotations', 'annotationlib'])

K.lesson('checker', 'Running a type checker: mypy finds four bugs', f'''
{show('orders.py', ORDERS, {31: 'A typo: "shiped" is not one of the three Literal values.', 32: 'Address has no "phone" key, so this would raise KeyError at run time.', 44: 'find may return None, and None has no .status. This is the most common bug a checker finds.', 45: 'pin must be a str, but 411001 is an int.'})}
{term(['$ pip install mypy', '$ mypy orders.py', 'orders.py:31: error: Incompatible types in assignment (expression has type "Literal[\'shiped\']", variable has type "Literal[\'placed\', \'shipped\', \'delivered\']")  [assignment]', 'orders.py:32: error: TypedDict "Address" has no key "phone"  [typeddict-item]', 'orders.py:44: error: Item "None" of "Order | None" has no attribute "status"  [union-attr]', 'orders.py:45: error: Incompatible types (expression has type "int", TypedDict item "pin" has type "str")  [typeddict-item]', 'Found 4 errors in 1 file (checked 1 source file)'], 'mypy 2.4.1 on orders.py (a real run)')}
{note('All four bugs would only show up at run time, one at a time, and maybe only for some customers. The checker found them in under a second without running anything.', 'tip')}
{table(['Setting', 'What it does'], [
    ['mypy file.py', 'Checks annotated functions. Unannotated functions are skipped by default'],
    ['mypy --strict', 'Also demands hints everywhere, forbids Any leaks and implicit Optional'],
    ['reveal_type(x)', 'Asks the checker to print the type it worked out for x'],
    ['# type: ignore[code]', 'Silences one error on one line. Always give the code'],
    ['[tool.mypy] in pyproject.toml', 'Settings for the whole project, such as strict = true']])}
''', kw=['mypy', 'pyright', 'strict mode', 'reveal_type', 'type: ignore', 'union-attr', 'CI', 'pyproject.toml', 'ty', 'Pyrefly'])

K.lesson('generics', 'Generics: one function or class for many types', f'''
{run('ty_generics')}
{table(['Syntax', 'Means'], [
    ['def first[T](xs: list[T]) -> T', 'Whatever type the list holds, the result has the same type'],
    ['class Stack[T]: ...', 'Stack[int] holds ints, Stack[str] holds strs'],
    ['[S: str]', 'An upper bound: S can be str or any subclass of str'],
    ['[N: (int, float)]', 'Constraints: N is exactly int or exactly float'],
    ['type Pair[K, V] = tuple[K, V]', 'A generic alias, worked out lazily'],
    ['T = TypeVar("T")', 'The older spelling from before 3.12, still common in libraries']])}
{show('shelf.py', SHELF)}
{term(['$ mypy shelf.py', 'shelf.py:17: error: Argument 1 to "feed_all" has incompatible type "list[Dog]"; expected "list[Animal]"  [arg-type]', 'shelf.py:17: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance', 'shelf.py:17: note: Consider using "Sequence" instead, which is covariant', 'shelf.py:30: note: Revealed type is "shelf.Box[int]"', 'shelf.py:31: note: Revealed type is "int"', 'shelf.py:32: error: Incompatible types in assignment (expression has type "int", variable has type "str")  [assignment]', 'Found 2 errors in 1 file (checked 1 source file)'], 'Variance and generics in mypy (a real run)')}
{steps('Why a list of dogs is not a list of animals', [
    'feed_all promises only that it receives a list of Animal objects.',
    'Inside, it appends a plain Animal. That is allowed for a list[Animal].',
    'If you could pass your list[Dog], your dog list would now hold a non dog, and code that expects every item to bark would crash.',
    'So list is <b>invariant</b>: list[Dog] and list[Animal] do not mix. Sequence is read only, so it is <b>covariant</b>: a Sequence[Dog] is a Sequence[Animal].'])}
''', kw=['generics', 'TypeVar', 'PEP 695', 'type parameter', 'bound', 'constraints', 'type alias', 'variance', 'invariant', 'covariant', 'contravariant', 'Sequence'])

K.lesson('protocol', 'Protocols: duck typing that a checker understands', f'''
{run('ty_protocol')}
{versus('Two ways to say "it can send"', ['', 'Abstract base class (ABC)', 'Protocol'], [
    ['How a class joins', 'It must inherit from the ABC', 'It only needs the right methods'],
    ['Checked', 'At run time, when you make an object', 'By the type checker, before running'],
    ['Good for', 'Your own class families', 'Code from other libraries you cannot change'],
    ['Called', 'Nominal typing (by name)', 'Structural typing (by shape)']],
    'use a Protocol to describe what a function needs, an ABC when you want to share code with subclasses.')}
{note('@runtime_checkable lets isinstance work with a Protocol, but it only checks that the method NAMES exist, not their parameters or return types.', 'warn')}
''', kw=['Protocol', 'structural typing', 'duck typing', 'nominal typing', 'runtime_checkable', 'ABC', 'PEP 544', 'interface'])

K.lesson('shapes', 'Shapes of data: TypedDict, Literal, Final and NewType', f'''
{run('ty_dicts')}
{table(['Tool', 'Use it when'], [
    ['TypedDict', 'A dict always has the same keys, such as JSON from an API'],
    ['NotRequired[X], Required[X]', 'One key may be missing (or must be there in a total=False dict)'],
    ['ReadOnly[X] (3.13+)', 'A key must not be changed after the dict is built'],
    ['Literal["a", "b"]', 'Only these exact values are allowed, such as order states'],
    ['Final', 'A name must never be assigned again, such as a limit'],
    ['NewType("UserId", int)', 'Keep two kinds of int apart, so an order id is never passed as a user id']])}
{note('Python 3.15 adds typed extra items to TypedDict (PEP 728) and TypeForm (PEP 747) for functions that take a type as a value. Both matter mostly to library authors.', 'tip')}
''', kw=['TypedDict', 'NotRequired', 'Required', 'ReadOnly', 'Literal', 'Final', 'NewType', 'JSON shape', 'PEP 589', 'PEP 655', 'PEP 705', 'PEP 728'])

K.lesson('narrow', 'Narrowing: None, isinstance, TypeIs and assert_never', f'''
{run('ty_narrow')}
{steps('How a checker narrows a type, line by line', [
    'name starts as str | None: it could be either.',
    'if name is None: inside this branch the checker knows name is None, and that branch returns.',
    'After the if, only one possibility is left, so name is str and .upper() is safe.',
    'isinstance, match with class patterns, and your own TypeIs functions narrow in the same way.',
    'assert_never(value) only type checks if every case was handled. Add a new type to the union and the checker points at the match you forgot to update.'])}
''', kw=['narrowing', 'Optional', 'None check', 'isinstance', 'TypeIs', 'TypeGuard', 'PEP 742', 'assert_never', 'exhaustiveness', 'match'])

K.lesson('callables', 'Functions as values: Callable, ParamSpec, overload, Self and override', f'''
{run('ty_callables')}
{table(['Tool', 'Solves'], [
    ['Callable[[int, str], bool]', 'A parameter that is a function taking int and str and returning bool'],
    ['[**P, R] with Callable[P, R]', 'A decorator that keeps the exact signature of the function it wraps'],
    ['@overload', 'One function whose return type depends on the argument type'],
    ['Self (3.11+)', 'A method that returns its own object, correct for subclasses too'],
    ['@override (3.12+)', 'Mark a method that must replace a parent method, so renames do not silently break'],
    ['Never, NoReturn', 'A function that never returns, such as one that always raises']])}
''', kw=['Callable', 'ParamSpec', 'decorator typing', 'overload', 'Self', 'override', 'PEP 612', 'PEP 673', 'PEP 698', 'Never', 'NoReturn'])

K.lesson('runtime', 'Types at run time: validation with dataclasses and pydantic', f'''
{run('ty_runtime')}
{local('ty_pydantic', 'pydantic is a compiled package from PyPI. Install it with pip install pydantic.')}
{versus('Where checking happens', ['', 'mypy or pyright', 'pydantic, msgspec, attrs validators'], [
    ['When', 'Before running, on your source code', 'While running, on real data'],
    ['Catches', 'Your own mistakes in the code', 'Bad input from users, files and APIs'],
    ['Cost', 'None at run time', 'A little time per object'],
    ['Used by', 'Every typed project', 'FastAPI, settings files, data pipelines']],
    'use both: the checker for your code, a validator at the edges where outside data comes in.')}
{deep('Typing in test automation', '<p>Typed page objects and API clients make test code safer to change: rename a method and the checker lists every test that used it. Typed fixtures in pytest tell the editor what each fixture returns. A TypedDict or pydantic model for each API response turns "the response looks wrong" into a precise failure that names the missing field.</p>')}
''', kw=['runtime validation', 'get_type_hints', 'dataclass', 'pydantic', 'BaseModel', 'ValidationError', 'FastAPI', 'msgspec', 'page objects'])

K.lesson('maths', 'The maths: types as sets', f'''
{fxs(fx('A type is a set of values', 'bool &sub; int, because True and False are ints', 'A value of a subtype can go wherever the bigger type is expected.', key=True),
     fx('A union is a set union', 'int | None = int &cup; {{None}}', 'Narrowing removes part of the set: after "is not None" only int is left.', key=True),
     fx('Literal sizes', '|Literal["a", "b", "c"]| = 3', 'A union of Literals is a small, finite set, which makes match statements checkable.'),
     fx('Covariance', 'Dog &le; Animal &rArr; Sequence[Dog] &le; Sequence[Animal]', 'Read only containers keep the direction.', key=True),
     fx('Contravariance', 'Dog &le; Animal &rArr; Callable[[Animal], R] &le; Callable[[Dog], R]', 'A function that accepts any animal can be used where one that accepts dogs is needed.'),
     fx('Invariance', 'list[Dog] and list[Animal] are unrelated', 'Containers you can both read and write keep no direction.'))}
{steps('Worked example: how many values does Literal["placed", "shipped", "delivered"] | None allow?', [
    'The Literal allows exactly 3 strings.',
    'None adds 1 more value.',
    'The union of two disjoint sets has 3 + 1 values.',
    eq('4 possible values')])}
''', kw=['type theory', 'subtyping', 'set of values', 'union', 'covariance', 'contravariance', 'invariance', 'Liskov'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Add hints to parameters and returns, use list[int], dict[str, int] and X | None, and read what your editor shows.</p>',
    '<p>Run mypy or pyright, fix Optional errors with narrowing, write TypedDicts, Literals and simple generics.</p>',
    '<p>Design with Protocols, generic classes with bounds, ParamSpec decorators, overloads and Self, and run the checker in strict mode in CI.</p>',
    '<p>Understand variance, the typing spec, how checkers infer types, gradual typing and Any, and write stub files (.pyi) for untyped libraries.</p>')}
{grow('Write hints.', 'Run a checker and fix what it finds.', 'Design typed APIs for others.')}
''', kw=['beginner', 'expert', 'gradual typing', 'Any', 'stub files', 'pyi'])

TREE = '''

class TreeNode:
    def __init__(self, val: int = 0, left: "TreeNode | None" = None, right: "TreeNode | None" = None) -> None:
        self.val, self.left, self.right = val, left, right


def tree(values: list[int | None]) -> TreeNode | None:
    """Build a tree from LeetCode's level order list."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue, i = [root], 1
    while queue and i < len(values):
        node = queue.pop(0)
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def level(root: TreeNode | None) -> list[int | None]:
    out: list[int | None] = []
    queue = [root]
    while queue:
        node = queue.pop(0)
        out.append(node.val if node else None)
        if node:
            queue += [node.left, node.right]
    while out and out[-1] is None:
        out.pop()
    return out
'''

LIST = '''

class ListNode:
    def __init__(self, val: int = 0, next: "ListNode | None" = None) -> None:
        self.val, self.next = val, next


def linked(values: list[int]) -> ListNode | None:
    head: ListNode | None = None
    for v in reversed(values):
        head = ListNode(v, head)
    return head


def values_of(head: ListNode | None) -> list[int]:
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out
'''

PLAY = '''

def play(cls, ops, args):
    """Run LeetCode style commands: make the object, then call each method by its name."""
    obj = cls(*args[0])
    results = [None]
    for name, arg in zip(ops[1:], args[1:]):
        results.append(getattr(obj, name)(*arg))
    return results
'''

lc(104, 'Maximum Depth of Binary Tree', 'maximum-depth-of-binary-tree', 'e', 'Recursion on TreeNode | None', 'The parameter type is TreeNode | None. Narrow it first: an empty tree has depth 0, otherwise 1 plus the deeper side.', r'''
def maxDepth(root: TreeNode | None) -> int:
    if root is None:
        return 0
    return 1 + max(maxDepth(root.left), maxDepth(root.right))
''' + TREE, [('maxDepth(tree([3, 9, 20, None, None, 15, 7]))', 3), ('maxDepth(tree([]))', 0)])
lc(100, 'Same Tree', 'same-tree', 'e', 'Narrow both sides together', 'If both are None they match. If only one is None they do not. After that both are TreeNode, so compare values and recurse.', r'''
def isSameTree(p: TreeNode | None, q: TreeNode | None) -> bool:
    if p is None or q is None:
        return p is q
    return p.val == q.val and isSameTree(p.left, q.left) and isSameTree(p.right, q.right)
''' + TREE, [('isSameTree(tree([1, 2, 3]), tree([1, 2, 3]))', True), ('isSameTree(tree([1, 2]), tree([1, None, 2]))', False)])
lc(226, 'Invert Binary Tree', 'invert-binary-tree', 'e', 'Swap children, return the same type', 'The function returns TreeNode | None, the same type it takes. Swap left and right after inverting each.', r'''
def invertTree(root: TreeNode | None) -> TreeNode | None:
    if root is not None:
        root.left, root.right = invertTree(root.right), invertTree(root.left)
    return root
''' + TREE, [('level(invertTree(tree([4, 2, 7, 1, 3, 6, 9])))', [4, 7, 2, 9, 6, 3, 1]), ('level(invertTree(tree([])))', [])])
lc(206, 'Reverse Linked List', 'reverse-linked-list', 'e', 'Three pointers, all ListNode | None', 'Keep prev, the current node and the next one. Each step points the current node back at prev.', r'''
def reverseList(head: ListNode | None) -> ListNode | None:
    prev: ListNode | None = None
    while head is not None:
        head.next, prev, head = prev, head, head.next
    return prev
''' + LIST, [('values_of(reverseList(linked([1, 2, 3, 4, 5])))', [5, 4, 3, 2, 1]), ('values_of(reverseList(linked([])))', [])])
lc(83, 'Remove Duplicates from Sorted List', 'remove-duplicates-from-sorted-list', 'e', 'Narrow node.next before reading it', 'While node and node.next both exist, skip node.next when it has the same value. The checker needs the "node.next is not None" test before .val.', r'''
def deleteDuplicates(head: ListNode | None) -> ListNode | None:
    node = head
    while node is not None and node.next is not None:
        if node.next.val == node.val:
            node.next = node.next.next
        else:
            node = node.next
    return head
''' + LIST, [('values_of(deleteDuplicates(linked([1, 1, 2, 3, 3])))', [1, 2, 3]), ('values_of(deleteDuplicates(linked([])))', [])])
lc(690, 'Employee Importance', 'employee-importance', 'm', 'A typed record and a dict by id', 'Make a dict from id to Employee, then add up the importance of the employee and everyone below them with a stack.', r'''
from dataclasses import dataclass, field


@dataclass
class Employee:
    id: int
    importance: int
    subordinates: list[int] = field(default_factory=list)


def getImportance(employees: list[Employee], id: int) -> int:
    by_id = {e.id: e for e in employees}
    total, stack = 0, [id]
    while stack:
        e = by_id[stack.pop()]
        total += e.importance
        stack.extend(e.subordinates)
    return total
''', [('getImportance([Employee(1, 5, [2, 3]), Employee(2, 3), Employee(3, 3)], 1)', 11), ('getImportance([Employee(1, 2, [5]), Employee(5, -3)], 5)', -3)])
lc(1166, 'Design File System', 'design-file-system', 'm', 'A dict from path to value', 'A path can be created only if its parent exists. The parent is everything before the last slash. Type the store as dict[str, int].', r'''
class FileSystem:
    def __init__(self) -> None:
        self.paths: dict[str, int] = {"": -1}

    def createPath(self, path: str, value: int) -> bool:
        parent = path[:path.rfind("/")]
        if path in self.paths or parent not in self.paths:
            return False
        self.paths[path] = value
        return True

    def get(self, path: str) -> int:
        return self.paths.get(path, -1)
''' + PLAY, [('play(FileSystem, ["FileSystem", "createPath", "createPath", "get", "createPath", "get"], [[], ["/leet", 1], ["/leet/code", 2], ["/leet/code"], ["/c/d", 1], ["/c"]])', [None, True, True, 2, False, -1])])
lc(2013, 'Detect Squares', 'detect-squares', 'm', 'A Counter of points', 'Count every added point. For a query, each stored point on the same row at a different x gives a side length, and the other two corners decide how many squares fit.', r'''
from collections import Counter


class DetectSquares:
    def __init__(self) -> None:
        self.points: Counter[tuple[int, int]] = Counter()

    def add(self, point: list[int]) -> None:
        self.points[(point[0], point[1])] += 1

    def count(self, point: list[int]) -> int:
        x, y = point
        total = 0
        for (px, py), n in list(self.points.items()):
            if py != y or px == x:
                continue
            side = px - x
            for ny in (y + side, y - side):
                total += n * self.points[(x, ny)] * self.points[(px, ny)]
        return total
''' + PLAY, [('play(DetectSquares, ["DetectSquares", "add", "add", "add", "count", "count", "add", "count"], [[], [[3, 10]], [[11, 2]], [[3, 2]], [[11, 10]], [[14, 8]], [[11, 2]], [[11, 10]]])', [None, None, None, None, 1, 0, None, 2])])
lc(3484, 'Design Spreadsheet', 'design-spreadsheet', 'm', 'A typed dict of cells and a small parser', 'Store only cells that were set, in a dict[str, int]. A formula is "=X+Y" where X and Y are numbers or cell names, and a missing cell is 0.', r'''
class Spreadsheet:
    def __init__(self, rows: int) -> None:
        self.cells: dict[str, int] = {}

    def setCell(self, cell: str, value: int) -> None:
        self.cells[cell] = value

    def resetCell(self, cell: str) -> None:
        self.cells.pop(cell, None)

    def getValue(self, formula: str) -> int:
        def value(part: str) -> int:
            return int(part) if part.isdigit() else self.cells.get(part, 0)
        left, right = formula[1:].split("+")
        return value(left) + value(right)
''' + PLAY, [('play(Spreadsheet, ["Spreadsheet", "getValue", "setCell", "getValue", "setCell", "getValue", "resetCell", "getValue"], [[3], ["=5+7"], ["A1", 10], ["=A1+6"], ["B2", 15], ["=A1+B2"], ["A1"], ["=A1+B2"]])', [None, 12, None, 16, None, 25, None, 15])])
lc(3408, 'Design Task Manager', 'design-task-manager', 'm', 'A dict plus a heap with lazy deletion', 'Keep task id to (user, priority) in a dict and push (-priority, -taskId) on a heap. When popping, skip heap entries that no longer match the dict.', r'''
import heapq


class TaskManager:
    def __init__(self, tasks: list[list[int]]) -> None:
        self.info: dict[int, tuple[int, int]] = {}
        self.heap: list[tuple[int, int]] = []
        for user, task, priority in tasks:
            self.add(user, task, priority)

    def add(self, userId: int, taskId: int, priority: int) -> None:
        self.info[taskId] = (userId, priority)
        heapq.heappush(self.heap, (-priority, -taskId))

    def edit(self, taskId: int, newPriority: int) -> None:
        self.add(self.info[taskId][0], taskId, newPriority)

    def rmv(self, taskId: int) -> None:
        del self.info[taskId]

    def execTop(self) -> int:
        while self.heap:
            p, t = heapq.heappop(self.heap)
            if self.info.get(-t, (None, None))[1] == -p:
                user = self.info.pop(-t)[0]
                return user
        return -1
''' + PLAY, [('play(TaskManager, ["TaskManager", "add", "edit", "execTop", "rmv", "add", "execTop"], [[[[1, 101, 10], [2, 102, 20], [3, 103, 15]]], [4, 104, 5], [102, 8], [], [101], [5, 105, 15], []])', [None, None, None, 3, None, None, 5])])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Trees and linked lists are where type hints help most, because every child or next pointer is "TreeNode | None" and forgetting the None case is the classic crash. Write each solution with hints and run mypy on it. The design problems practise typed fields such as dict[str, int], Counter[tuple[int, int]] and a typed heap.</p>'), kw=['LeetCode', 'binary tree', 'linked list', 'Optional', 'design', 'typed solutions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'Hints are notes for tools. Python ignores them at run time, mypy and pyright check them before.',
    'Generics (def f[T], class Box[T]) keep the link between input and output types. list is invariant, Sequence is covariant.',
    'Protocols describe what a value can do, without inheritance. TypedDict, Literal, Final and NewType describe data.',
    'Narrow X | None with is None, isinstance, match or TypeIs before using it. assert_never proves a match is complete.',
    'Callable, ParamSpec, overload, Self and override type functions, decorators and methods precisely.',
    'Check outside data at run time with a validator such as pydantic.'],
    'Next: packaging your code so other people can install it.')}
{files('Three tasks: add hints that make a checker happy, write a generic Stack with peek, and validate API data against a TypedDict.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does Python do when you run count: int = "three"?', ['Raises TypeError', 'Stores "three", hints are not checked at run time', 'Converts it to 3', 'Refuses to start'], 1, 'Hints are notes.', 'Only a type checker such as mypy would report it.')
K.quiz('e', 'How do you write "a str or None" in modern Python?', ['str or None', 'str | None', 'str & None', 'Maybe[str]'], 1, 'The bar means or.', 'X | None (PEP 604) replaced Optional[X] in new code.')
K.quiz('e', 'Which tool reads type hints and reports mistakes without running the code?', ['pip', 'mypy', 'black', 'venv'], 1, 'A type checker.', 'pyright, ty and Pyrefly do the same job.')
K.quiz('m', 'Which hint describes a dict that always has the keys city and pin?', ['dict[str, str]', 'TypedDict', 'Literal', 'NewType'], 1, 'A dict with a fixed shape.', 'dict[str, str] allows any keys. TypedDict lists the exact keys and their types.')
K.quiz('m', 'A class has send(self, to, text) but does not inherit from Sender(Protocol). Does it count as a Sender?', ['No, it must inherit', 'Yes, Protocols are matched by shape', 'Only with @dataclass', 'Only at run time'], 1, 'Structural typing.', 'That is the point of Protocol: duck typing that a checker can verify.')
K.quiz('m', 'mypy reports: Item "None" of "Order | None" has no attribute "status". What fixes it?', ['Add # type: ignore', 'Check that the value is not None before using it', 'Change Order to Any', 'Use list instead'], 1, 'Narrowing.', 'An if result is None branch (or raising) narrows the type to Order.')
K.quiz('m', 'What does def first[T](items: list[T]) -> T promise?', ['T is always int', 'The result has the same type as the list items', 'items is a tuple', 'Nothing'], 1, 'A type parameter.', 'first(["a"]) is a str, first([1]) is an int.')
K.quiz('h', 'Why does mypy reject passing list[Dog] to a parameter typed list[Animal]?', ['Dog is not an Animal', 'list is invariant, because the function could add a non dog to your list', 'A bug in mypy', 'Lists cannot be typed'], 1, 'Read and write.', 'Use Sequence[Animal] if the function only reads.')
K.quiz('h', 'Which tool keeps the exact parameters of a decorated function?', ['Callable[..., Any]', 'ParamSpec (def deco[**P, R])', 'overload', 'Final'], 1, 'Parameter specification.', 'Callable[..., Any] would lose every parameter type.')
K.quiz('h', 'From Python 3.14, when are annotations worked out?', ['When the def line runs', 'Only when someone asks for them (deferred, PEP 649)', 'Never', 'At import of typing'], 1, 'Lazy.', 'That is why a hint can name a class defined later without quotes.')
K.quiz('h', 'What is assert_never(value) for at the end of a match?', ['It raises at once', 'It makes the checker prove every case was handled', 'It logs a warning', 'It converts value to Never'], 1, 'Exhaustiveness.', 'If a new type is added to the union and not handled, the checker reports that line.')
K.quiz('x', 'In the style of a Stanford CS242 exam: if Dog is a subtype of Animal, which is a subtype of Callable[[Dog], None]?', ['Callable[[Animal], None]', 'Callable[[object, Dog], None]', 'Callable[[], Dog]', 'None of them'], 0, 'Parameters are contravariant.', 'A function that accepts any Animal can safely be called with a Dog.')

K.calc('e', 'How many values does Literal["placed", "shipped", "delivered"] allow?', '3', 'Count the strings.', ['Each listed string is one value.', 'Three strings.', eq('3')], check=3)
K.calc('e', 'mypy printed "Found 4 errors in 1 file". After you fix 3 of them, how many are left?', '1', '4 &minus; 3.', ['Each fix removes one error.', '4 &minus; 3.', eq('1')], check=1)
K.calc('e', 'How many values does bool | None allow?', '3', 'True, False, None.', ['bool has 2 values.', 'None adds 1.', eq('3')], check=3)
K.calc('m', 'Literal["a", "b", "c"] | Literal["b", "d"]: how many different values?', '4', 'A set union.', ['a, b, c and b, d.', 'b is counted once.', eq('4')], check=4)
K.calc('m', 'A TypedDict has 5 keys and 2 of them are NotRequired. How many keys must every value have?', '3', '5 &minus; 2.', ['Required keys must be there.', '5 &minus; 2.', eq('3')], check=3)
K.calc('m', 'A function takes two parameters, each Literal["on", "off"]. How many argument combinations exist?', '4', '2 &times; 2.', ['2 choices for the first.', '2 for the second.', eq('4')], check=4)
K.calc('m', 'A match handles int, str and list[int]. The union adds float. How many cases must the match now cover?', '4', 'One more member.', ['Three members before.', 'Plus float.', eq('4')], check=4)
K.calc('h', 'A project has 400 functions and 260 have full hints. What percentage is typed?', '65', '260 / 400.', ['260 / 400 = 0.65.', 'Times 100.', eq('65%')], check=65)
K.calc('h', 'Two type parameters each can be int, str or bytes (constraints). How many concrete versions of the function can a checker see?', '9', '3 &times; 3.', ['3 choices for the first.', '3 for the second.', eq('9')], check=9)
K.calc('x', 'In the style of a programming languages exam: the type Literal[1, 2] | Literal[2, 3] | None. How many values does it contain?', '4', 'Union of sets.', ['{{1, 2}} &cup; {{2, 3}} = {{1, 2, 3}}.', 'Plus None.', eq('4')], check=4)

K.assign('hints', 'e', 'Hints that make sense',
         '<p>The function <code>average(scores)</code> must take a list of ints and return a float, or None when the list is empty. Fix the body so it returns None for an empty list instead of crashing, and keep the hints <code>list[int]</code> and <code>float | None</code>.</p>',
         '''
def average(scores: list[int]) -> float | None:
    return sum(scores) / len(scores)
''', [('average([80, 90, 100])', 90.0), ('average([])', None), ('average([7])', 7.0)],
         '''
def average(scores: list[int]) -> float | None:
    if not scores:
        return None
    return sum(scores) / len(scores)
''', 'The return hint already says None is possible. The empty case must actually return it.', '<p>A checker reads float | None and forces every caller to handle the None case, which is exactly the bug the starter had.</p>')
K.assign('stack', 'm', 'A generic stack with peek',
         '<p>Write a generic class <code>Stack[T]</code> with push(item), pop() and peek(). pop and peek raise IndexError("empty stack") when there is nothing. Add <code>run(ops)</code> that takes a list like ["push 3", "push 5", "peek", "pop", "pop", "pop"], runs them on a Stack[int] and returns a list of results: the value for peek and pop, and "error" when they raise. push gives no result.</p>',
         '''
class Stack[T]:
    def __init__(self) -> None:
        self.items: list[T] = []

    def push(self, item: T) -> None:
        self.items.append(item)

    def pop(self) -> T:
        return self.items.pop()

    def peek(self) -> T:
        return self.items[0]


def run(ops: list[str]) -> list[int | str]:
    s = Stack[int]()
    out: list[int | str] = []
    for op in ops:
        if op.startswith("push"):
            s.push(int(op.split()[1]))
        elif op == "pop":
            out.append(s.pop())
        else:
            out.append(s.peek())
    return out
''', [('run(["push 3", "push 5", "peek", "pop", "pop", "pop"])', [5, 5, 3, 'error']), ('run(["peek"])', ['error']), ('run(["push 1", "push 2", "push 3", "pop", "peek"])', [3, 2])],
         '''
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
''', 'peek must look at the LAST item, the top of the stack. Both pop and peek check for an empty list first, and run catches IndexError.', '<p>class Stack[T] lets the checker know that Stack[int]().pop() returns an int, so callers get correct autocomplete and errors without any casts.</p>')
K.assign('shape', 'h', 'Check API data against a TypedDict',
         '<p>Write <code>problems(data, shape)</code> where shape is a TypedDict class. Return a sorted list of messages: "missing: key" for each required key that is absent, "extra: key" for each key the TypedDict does not declare, and "wrong: key" when a value is not an instance of the declared type (use typing.get_type_hints(shape) and isinstance, all declared types here are plain classes). Use shape.__required_keys__.</p>',
         '''
from typing import NotRequired, TypedDict, get_type_hints


class User(TypedDict):
    id: int
    name: str
    city: NotRequired[str]


def problems(data, shape):
    return [f"missing: {k}" for k in shape.__required_keys__ if k not in data]
''', [('problems({"id": 1, "name": "Asha"}, User)', []), ('problems({"id": "1", "city": "Pune"}, User)', ['missing: name', 'wrong: id']), ('problems({"id": 2, "name": "Ben", "age": 9}, User)', ['extra: age']), ('problems({"id": 3, "name": "Cy", "city": 5}, User)', ['wrong: city'])],
         '''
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
''', 'get_type_hints strips NotRequired and gives plain classes. Check required keys first, then walk the data for extra and wrong keys, and sort at the end.', '<p>This is a tiny version of what pydantic and FastAPI do for every request: compare real data with declared types and report every problem at once, so the caller can fix them all in one go.</p>')

K.must('Basics', 'Hints are not checked at run time. Parameters, return, X | None, list[int], dict[str, int]. Annotations are deferred from 3.14.')
K.must('Checkers', 'mypy, pyright (and ty, Pyrefly). --strict, reveal_type, # type: ignore[code], [tool.mypy] in pyproject.toml.')
K.must('Generics', 'def f[T], class Box[T], bounds [S: str], constraints [N: (int, float)], type aliases. list invariant, Sequence covariant.')
K.must('Shapes', 'Protocol (structural), TypedDict with NotRequired and ReadOnly, Literal, Final, NewType.')
K.must('Precision', 'Narrowing, TypeIs, assert_never, Callable, ParamSpec, overload, Self, override. Validate outside data with pydantic.')

T = K.topic(
    slug='py-typing', topic='py-typing', step=(3, 'Professional code: style, types, testing, logging and packaging', 'py-a3', 'Write code others can read, check it with types, prove it works with tests, find problems fast with logging, and ship it as a package.', 'Advanced'),
    title='Type hints in depth: generics, protocols and checkers', short='Type hints in depth', badge='3.4', minutes=80,
    lead='Use type hints the way large teams do. Run mypy and read its errors, write generic functions and classes, describe behaviour with Protocols and data with TypedDict and Literal, narrow optional values, type decorators with ParamSpec, and validate outside data at run time with pydantic.',
    desc='type hints, annotations, deferred annotations, annotationlib, mypy, pyright, ty, Pyrefly, strict mode, reveal_type, generics, TypeVar, PEP 695 type parameters, bounds and constraints, type aliases, variance, invariant, covariant, contravariant, Protocol, structural typing, runtime_checkable, TypedDict, NotRequired, ReadOnly, Literal, Final, NewType, narrowing, TypeIs, assert_never, Callable, ParamSpec, overload, Self, override, get_type_hints, pydantic, runtime validation, types as sets.',
    summary='mypy, generics, variance, Protocols, TypedDict, Literal, narrowing, ParamSpec, overload, pydantic.',
    keywords=['type hints', 'typing', 'mypy', 'pyright', 'generics', 'Protocol', 'TypedDict', 'Literal', 'narrowing', 'ParamSpec', 'pydantic', 'variance'],
    recap='<p>Hint the edges of every function, let a checker prove the code consistent, and validate outside data at run time.</p>',
    added='2026-12-15', leet=leet_items())
