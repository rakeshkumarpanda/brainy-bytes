# 4.3 Consistency: what readers may expect
# Example "checker" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Is this history linearizable? Try every order that respects real time.
def explain(history):
    """history: (who, kind, value, start, end). Returns one good order of the operations, or None."""
    def search(todo, value, order):
        if not todo:
            return order
        first_end = min(op[4] for op in todo)
        for op in todo:
            who, kind, v, start, end = op
            if start > first_end:              # another one was over before this one began
                continue
            if kind == "read" and v != value:  # a read must return the current value
                continue
            rest = [o for o in todo if o is not op]
            found = search(rest, v if kind == "write" else value, order + [op])
            if found:
                return found
        return None
    return search(history, 0, [])

stories = {
    "one":   [("Asha", "write", 1, 0, 6), ("Bilal", "read", 1, 2, 4), ("Chen", "read", 1, 5, 8)],
    "two":   [("Asha", "write", 1, 0, 6), ("Bilal", "read", 0, 1, 5), ("Chen", "read", 1, 2, 4)],
    "three": [("Asha", "write", 1, 0, 9), ("Bilal", "read", 1, 2, 4), ("Chen", "read", 0, 5, 8)],
}
for name, history in stories.items():
    order = explain(history)
    if order:
        print(name + ": ok,", ", ".join(f"{who} {kind}s {v}" for who, kind, v, *_ in order))
    else:
        print(name + ": NOT linearizable")
