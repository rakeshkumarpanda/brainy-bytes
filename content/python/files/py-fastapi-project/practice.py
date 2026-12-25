# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Practice tasks. Fill in each function, then run this file.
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
# Hint: Go layer by layer: start with the default, replace it if the .env text has it, then environ,
# then the arguments. Convert at the end. Check bool before int, because True is an int in Python.

def load_settings(defaults, env_text, environ, prefix, **overrides):
    # read env_text lines into a dict, then apply the layers from weakest to strongest
    return dict(defaults)


# ================================================================== task 2: Build an RFC 9457 problem answer
# Write to_problem(status, code, path, detail="", errors=None) that returns a dict with type
# "https://bookshop.example/errors/" + code, title from the TITLES dict (or "Error" when the status
# is missing), status, detail, instance (the path), and an errors list only when errors is given.
# Also write validation_errors(raw) that turns Pydantic style errors, a list of dicts with "loc" (a
# tuple whose first item is "body", "query" or "path") and "msg", into a list of dicts with "field"
# (the rest of loc joined with dots) and "message".
# Hint: Build the dict with the five standard members first. Add errors only when it is not None.
# For the field, skip loc[0] and join the rest with dots.

TITLES = {400: "Bad request", 401: "Not logged in", 403: "Forbidden", 404: "Not found", 409: "Conflict", 422: "Invalid fields", 500: "Server error"}


def to_problem(status, code, path, detail="", errors=None):
    return {}


def validation_errors(raw):
    return []


# ================================================================== task 3: Join prefixes and dependencies like include_router
# Write a class Router(prefix="", deps=()) with add(path, name, deps=()) to add a route,
# include(child, prefix="", deps=()) to include another Router, and routes() that returns a sorted
# list of (full_path, name, all_deps). The full path is: the include prefix, then the child's own
# prefix, then the route path. all_deps lists the dependencies from the outside in: the outer
# router's deps, the include deps, the child's own deps, then the route's deps. Includes can nest.
# Hint: Store routes and children. Then walk recursively, carrying the prefix so far and the deps so
# far, and add each layer's own part as you go down. Remember to put demo_routes in your solution,
# built exactly as the test expects.

class Router:
    def __init__(self, prefix="", deps=()):
        self.prefix = prefix
        self.deps = list(deps)

    def add(self, path, name, deps=()):
        pass

    def include(self, child, prefix="", deps=()):
        pass

    def routes(self):
        return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Merge settings in the right order", [('load_settings({"debug": False, "pool": 5, "name": "shop"}, "APP_DEBUG=true\\nAPP_POOL=2", {}, "APP_")', {'debug': True, 'pool': 2, 'name': 'shop'}), ('load_settings({"debug": False, "pool": 5}, "APP_DEBUG=true", {"APP_DEBUG": "FALSE", "APP_POOL": "20"}, "APP_")', {'debug': False, 'pool': 20}), ('load_settings({"pool": 5}, "APP_POOL=2", {"APP_POOL": "20"}, "APP_", pool=1)', {'pool': 1}), ('load_settings({"name": "x"}, "# a comment\\n\\nOTHER_NAME=y", {}, "APP_")', {'name': 'x'})]))
    results.append(check("Task 2: Build an RFC 9457 problem answer", [('to_problem(404, "not-found", "/books/9")', {'type': 'https://bookshop.example/errors/not-found', 'title': 'Not found', 'status': 404, 'detail': '', 'instance': '/books/9'}), ('to_problem(418, "teapot", "/tea", "short and stout")["title"]', 'Error'), ('validation_errors([{"loc": ("body", "address", "zip"), "msg": "too short"}, {"loc": ("query", "limit"), "msg": "too big"}])', [{'field': 'address.zip', 'message': 'too short'}, {'field': 'limit', 'message': 'too big'}]), ('sorted(to_problem(422, "validation", "/orders", errors=[{"field": "qty", "message": "too big"}]))', ['detail', 'errors', 'instance', 'status', 'title', 'type'])]))
    results.append(check("Task 3: Join prefixes and dependencies like include_router", [('demo_routes()', [['/api/v1/admin/stats', 'stats', ['request_id', 'auth', 'admin']], ['/api/v1/books', 'list_books', ['request_id']], ['/api/v1/books/{id}', 'get_book', ['request_id', 'etag']], ['/healthz', 'healthz', ['request_id']]]), ('len(Router().routes())', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
