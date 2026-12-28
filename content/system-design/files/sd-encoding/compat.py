# 3.4 Encoding and schema evolution
# Example "compat" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Which programs must be updated first? We try every pair of writer and reader.
def problem(writer, reader):
    for name, (kind, has_default) in reader.items():
        if name not in writer and not has_default:
            return f"{name} is missing and has no default"
        if name in writer and writer[name][0] != kind:
            return f"{name} was {writer[name][0]}, now {kind}"
    return None

v1 = {"id": ("int", False), "email": ("string", False)}
changes = {
    "add city with a default":     {**v1, "city": ("string", True)},
    "add city without a default":  {**v1, "city": ("string", False)},
    "remove email":                {"id": ("int", False)},
    "rename email to mail":        {"id": ("int", False), "mail": ("string", False)},
    "change id to a string":       {**v1, "id": ("string", False)},
}
for change, v2 in changes.items():
    backward = problem(writer=v1, reader=v2) is None         # new reader, old data
    forward = problem(writer=v2, reader=v1) is None          # old reader, new data
    name = {(1, 1): "full", (1, 0): "backward", (0, 1): "forward", (0, 0): "none"}[backward, forward]
    first = {"full": "any order", "backward": "readers first", "forward": "writers first", "none": "needs a plan"}[name]
    print(f"{change:27s} {name:9s} {first}")
