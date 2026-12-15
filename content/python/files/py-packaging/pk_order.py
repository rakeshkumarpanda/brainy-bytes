# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
# Example "pk_order" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from graphlib import TopologicalSorter

# each package and the packages it needs
needs = {
    "tipcalc": {"rich"},
    "rich": {"markdown-it-py", "pygments"},
    "markdown-it-py": {"mdurl"},
    "pygments": set(),
    "mdurl": set(),
}
order = list(TopologicalSorter(needs).static_order())
print(order)                                   # install the leaves first
print(order.index("mdurl") < order.index("markdown-it-py") < order.index("rich"))

needs["mdurl"] = {"tipcalc"}                   # a cycle: mdurl now needs tipcalc
try:
    list(TopologicalSorter(needs).static_order())
except Exception as e:
    print(type(e).__name__, e.args[0])
