# 4.2 SSO, provisioning and service accounts
# Example "scimusers" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny SCIM style /Users endpoint over an in memory store, the calls an identity provider really makes.
import json

STORE, SESSIONS, NEXT = {}, {}, [1]

def handle(method, path, body=None):
    if method == "GET" and path.startswith("/Users?filter="):
        value = path.split(" eq ")[1].strip('"')
        hits = [u for u in STORE.values() if u["userName"] == value]
        return 200, {"totalResults": len(hits)}
    if method == "POST" and path == "/Users":
        if any(u["userName"] == body["userName"] for u in STORE.values()):
            return 409, {"detail": "userName already exists"}
        uid = str(NEXT[0])
        NEXT[0] += 1
        STORE[uid] = {"id": uid, "userName": body["userName"], "active": body.get("active", True)}
        return 201, STORE[uid]
    if method == "PATCH" and path.startswith("/Users/"):
        uid = path.split("/")[2]
        if uid not in STORE:
            return 404, {"detail": "no such user"}
        for op in body["Operations"]:
            if op["op"].lower() == "replace" and "active" in op["value"]:
                STORE[uid]["active"] = op["value"]["active"]
                if not STORE[uid]["active"]:
                    SESSIONS.pop(STORE[uid]["userName"], None)
        return 200, STORE[uid]
    return 400, {"detail": "not supported in this sketch"}

def show(label, result):
    print(f"{label:34s} {result[0]} {json.dumps(result[1])}")

show("IdP looks the user up", handle("GET", '/Users?filter=userName eq "priya@bank.example"'))
show("IdP creates the user", handle("POST", "/Users", {"userName": "priya@bank.example"}))
show("IdP retries the create", handle("POST", "/Users", {"userName": "priya@bank.example"}))
SESSIONS["priya@bank.example"] = "session-abc"
off = {"Operations": [{"op": "replace", "value": {"active": False}}]}
show("Priya leaves, IdP deactivates", handle("PATCH", "/Users/1", off))
print("Open sessions after deactivation:", list(SESSIONS))
