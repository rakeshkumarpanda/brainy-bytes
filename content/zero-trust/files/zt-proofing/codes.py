import hashlib

def h(code):
    return hashlib.sha256(code.encode()).hexdigest()

codes = ["7KQ2-9MZD", "P4TX-B8WN", "R6YH-3CJF"]       # shown to the person once, then forgotten by the server
stored = {h(c) for c in codes}

def use(code):
    key = h(code.strip().upper())
    if key in stored:
        stored.remove(key)
        return "accepted, " + str(len(stored)) + " left"
    return "rejected"

print("p4tx-b8wn ->", use("p4tx-b8wn"))
print("P4TX-B8WN again ->", use("P4TX-B8WN"))
print("1111-2222 ->", use("1111-2222"))
print("stored values look like:", h(codes[0])[:16] + "...")
