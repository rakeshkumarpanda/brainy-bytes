# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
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


# ================================================================== task 1: Merge settings in the right order
# Write load_settings(defaults, env_text, environ, prefix, **overrides). defaults is a dict of name
# to default value. env_text is the text of a .env file with lines NAME=value. environ is a dict
# like os.environ. A name is read as prefix + NAME in capitals. Arguments win over environ, environ
# over the .env text, and that over defaults. Convert each value to the type of its default: bool
# from "true" or "false" in any case, int from digits, str as it is. Return the dict.
# Why it works: This is the precedence pydantic-settings uses: init arguments, environment, dotenv,
# defaults. Converting with the default's type is a tiny version of what Pydantic does with the
# field type.

def convert(value, default):
    if isinstance(value, str):
        if isinstance(default, bool):
            return value.strip().lower() == "true"
        if isinstance(default, int):
            return int(value)
    return value


def load_settings(defaults, env_text, environ, prefix, **overrides):
    from_file = {}
    for line in env_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        from_file[name.strip()] = value.strip()
    out = {}
    for key, default in defaults.items():
        env_name = prefix + key.upper()
        value = default
        if env_name in from_file:
            value = from_file[env_name]
        if env_name in environ:
            value = environ[env_name]
        if key in overrides:
            value = overrides[key]
        out[key] = convert(value, default)
    return out


# ================================================================== task 2: Build an RFC 9457 problem answer
# Write to_problem(status, code, path, detail="", errors=None) that returns a dict with type
# "https://bookshop.example/errors/" + code, title from the TITLES dict (or "Error" when the status
# is missing), status, detail, instance (the path), and an errors list only when errors is given.
# Also write validation_errors(raw) that turns Pydantic style errors, a list of dicts with "loc" (a
# tuple whose first item is "body", "query" or "path") and "msg", into a list of dicts with "field"
# (the rest of loc joined with dots) and "message".
# Why it works: Clients parse one shape for every error. The errors list is an extension member,
# which RFC 9457 allows next to the standard ones.

TITLES = {400: "Bad request", 401: "Not logged in", 403: "Forbidden", 404: "Not found", 409: "Conflict", 422: "Invalid fields", 500: "Server error"}


def to_problem(status, code, path, detail="", errors=None):
    body = {"type": "https://bookshop.example/errors/" + code, "title": TITLES.get(status, "Error"),
            "status": status, "detail": detail, "instance": path}
    if errors is not None:
        body["errors"] = errors
    return body


def validation_errors(raw):
    out = []
    for e in raw:
        field = ".".join(str(part) for part in e["loc"][1:])
        out.append({"field": field, "message": e["msg"]})
    return out


# ================================================================== task 3: Join prefixes and dependencies like include_router
# Write a class Router(prefix="", deps=()) with add(path, name, deps=()) to add a route,
# include(child, prefix="", deps=()) to include another Router, and routes() that returns a sorted
# list of (full_path, name, all_deps). The full path is: the include prefix, then the child's own
# prefix, then the route path. all_deps lists the dependencies from the outside in: the outer
# router's deps, the include deps, the child's own deps, then the route's deps. Includes can nest.
# Why it works: This is the include context FastAPI combines when it expands an included router:
# prefixes join from the outside in and dependencies run in the same order, which is why a router
# level admin check runs before the route's own dependencies.

class Router:
    def __init__(self, prefix="", deps=()):
        self.prefix = prefix
        self.deps = list(deps)
        self.own = []
        self.children = []

    def add(self, path, name, deps=()):
        self.own.append((path, name, list(deps)))

    def include(self, child, prefix="", deps=()):
        self.children.append((child, prefix, list(deps)))

    def _walk(self, outer_prefix, outer_deps):
        here = outer_prefix + self.prefix
        deps = outer_deps + self.deps
        out = []
        for path, name, d in self.own:
            out.append([here + path, name, deps + d])
        for child, prefix, d in self.children:
            out.extend(child._walk(here + prefix, deps + d))
        return out

    def routes(self):
        return sorted(self._walk("", []))


def demo_routes():
    books = Router(prefix="/books")
    books.add("", "list_books")
    books.add("/{id}", "get_book", deps=["etag"])
    admin = Router(prefix="/admin", deps=["admin"])
    admin.add("/stats", "stats")
    v1 = Router(prefix="/api/v1")
    v1.include(books)
    v1.include(admin, deps=["auth"])
    app = Router(deps=["request_id"])
    app.include(v1)
    app.add("/healthz", "healthz")
    return app.routes()


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Merge settings in the right order", [('load_settings({"debug": False, "pool": 5, "name": "shop"}, "APP_DEBUG=true\\nAPP_POOL=2", {}, "APP_")', {'debug': True, 'pool': 2, 'name': 'shop'}), ('load_settings({"debug": False, "pool": 5}, "APP_DEBUG=true", {"APP_DEBUG": "FALSE", "APP_POOL": "20"}, "APP_")', {'debug': False, 'pool': 20}), ('load_settings({"pool": 5}, "APP_POOL=2", {"APP_POOL": "20"}, "APP_", pool=1)', {'pool': 1}), ('load_settings({"name": "x"}, "# a comment\\n\\nOTHER_NAME=y", {}, "APP_")', {'name': 'x'})]))
    results.append(check("Task 2: Build an RFC 9457 problem answer", [('to_problem(404, "not-found", "/books/9")', {'type': 'https://bookshop.example/errors/not-found', 'title': 'Not found', 'status': 404, 'detail': '', 'instance': '/books/9'}), ('to_problem(418, "teapot", "/tea", "short and stout")["title"]', 'Error'), ('validation_errors([{"loc": ("body", "address", "zip"), "msg": "too short"}, {"loc": ("query", "limit"), "msg": "too big"}])', [{'field': 'address.zip', 'message': 'too short'}, {'field': 'limit', 'message': 'too big'}]), ('sorted(to_problem(422, "validation", "/orders", errors=[{"field": "qty", "message": "too big"}]))', ['detail', 'errors', 'instance', 'status', 'title', 'type'])]))
    results.append(check("Task 3: Join prefixes and dependencies like include_router", [('demo_routes()', [['/api/v1/admin/stats', 'stats', ['request_id', 'auth', 'admin']], ['/api/v1/books', 'list_books', ['request_id']], ['/api/v1/books/{id}', 'get_book', ['request_id', 'etag']], ['/healthz', 'healthz', ['request_id']]]), ('len(Router().routes())', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
