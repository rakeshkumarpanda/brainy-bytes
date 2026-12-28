# 6.8 Monolith to microservices and back
# Example "boundaries" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A guard for a modular monolith. It reads the imports and compares them with what the teams have agreed.
import ast

PROGRAM = {
    "orders/api.py":        "from catalogue.api import price\nfrom orders.rules import check",
    "orders/rules.py":      "import datetime",
    "catalogue/api.py":     "from catalogue.tables import Book",
    "catalogue/tables.py":  "import json",
    "payment/api.py":       "from orders.api import total",
    "reports/monthly.py":   "from payment.tables import Card\nfrom orders.api import total",
}
MAY_USE = {"orders": ["catalogue"], "catalogue": [], "payment": ["orders"], "reports": ["orders"]}

def imports(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (n.name for n in node.names)

def check(program):
    found = []
    for path, source in program.items():
        me = path.split("/")[0]
        for target in imports(source):
            other, _, inside = target.partition(".")
            if other == me or other not in MAY_USE:
                continue                                   # own module, or a library
            if inside != "api":
                found.append(f"{path}: {target} is private, use {other}.api")
            if other not in MAY_USE[me]:
                found.append(f"{path}: {me} may not use {other}")
    return found

for line in check(PROGRAM):
    print(line)
PROGRAM["orders/rules.py"] = "from payment.api import paid"      # somebody is in a hurry
print("--- after the next commit")
for line in check(PROGRAM):
    print(line)
