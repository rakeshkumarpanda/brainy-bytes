# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Example "breaking" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A tiny guard for an API. It compares two versions of the contract and names every change that can break a client.
old = {"request": {"cups": ("int", True), "note": ("text", False)},
       "answer": {"id": "int", "state": "text", "verified": "bool"}}
new = {"request": {"cups": ("int", True), "note": ("text", False), "town": ("text", True), "gift": ("bool", False)},
       "answer": {"id": "text", "state": "text", "status": "text"}}

def compare(old, new):
    found = []
    for name, (kind, needed) in new["request"].items():
        if name not in old["request"]:
            found.append((needed, f"request: new field {name}" + (", required" if needed else ", optional")))
        elif needed and not old["request"][name][1]:
            found.append((True, f"request: {name} became required"))
    for name, kind in old["answer"].items():
        if name not in new["answer"]:
            found.append((True, f"answer: {name} is gone"))
        elif new["answer"][name] != kind:
            found.append((True, f"answer: {name} was {kind}, is {new['answer'][name]}"))
    for name in new["answer"]:
        if name not in old["answer"]:
            found.append((False, f"answer: new field {name}"))
    return found

changes = compare(old, new)
for breaks, text in changes:
    print("BREAKS" if breaks else "ok    ", text)
print("the build", "stops" if any(b for b, _ in changes) else "goes on")
