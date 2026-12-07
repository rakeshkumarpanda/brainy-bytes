# 1.1 What identity and access management is
# Example "aaa" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The four A's in a tiny office: identify, authenticate, authorise, account (log)
users = {"ana": "sunflower-42", "ben": "blue-river-7"}
rooms = {"ana": {"lobby", "lab"}, "ben": {"lobby"}}
log = []

def enter(name, password, room):
    if name not in users:                       # identification: who do you say you are?
        result = "unknown person"
    elif users[name] != password:               # authentication: prove it
        result = "wrong password"
    elif room not in rooms[name]:               # authorisation: are you allowed in here?
        result = "not allowed"
    else:
        result = "welcome"
    log.append((name, room, result))            # accounting: write down what happened
    return result

print(enter("ana", "sunflower-42", "lab"))
print(enter("ben", "blue-river-7", "lab"))
print(enter("ben", "oops", "lobby"))
print(enter("eve", "guess", "lobby"))
print(len(log), "log lines")
