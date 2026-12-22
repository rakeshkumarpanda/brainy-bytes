# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
# Example "pk_spec" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

import operator

OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq, "!=": operator.ne}


def parse(v):
    return tuple(int(x) for x in v.split("."))


def allowed(version, spec):
    """Check a version against a specifier like ">=13,<15" (a small part of PEP 440)."""
    for rule in spec.split(","):
        rule = rule.strip()
        op = next(o for o in sorted(OPS, key=len, reverse=True) if rule.startswith(o))
        if not OPS[op](parse(version), parse(rule[len(op):])):
            return False
    return True


available = ["12.6.0", "13.0.0", "13.9.4", "14.1.0", "15.0.0"]
print([v for v in available if allowed(v, ">=13,<15")])
print([v for v in available if allowed(v, ">=13.9,!=14.1.0")])
best = max((v for v in available if allowed(v, ">=13,<15")), key=parse)
print("resolver picks", best)                  # the newest version that fits every rule
