# 2.2 Stateless MCP: the 2026-07-28 revision
# Example "mrtr" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Multi Round-Trip Request: the server asks for input by returning a result, then the client retries.
import hmac, hashlib, json

SECRET = b"server-only-key"      # demo only: real servers load this from a secret store

def sign(state):
    body = json.dumps(state, sort_keys=True)
    return body + "." + hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()[:16]

def unsign(token):
    body, tag = token.rsplit(".", 1)
    if hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()[:16] != tag:
        raise ValueError("requestState was changed")
    return json.loads(body)

def delete_files(params):
    answers = params.get("inputResponses", {})
    if "confirm" not in answers:
        return {"resultType": "input_required",
                "inputRequests": {"confirm": {"method": "elicitation/create", "params": {"message": "Delete 3 files?"}}},
                "requestState": sign({"files": 3, "user": "asha"})}
    state = unsign(params["requestState"])
    if answers["confirm"]["action"] != "accept":
        return {"resultType": "complete", "content": "nothing deleted"}
    return {"resultType": "complete", "content": str(state["files"]) + " files deleted for " + state["user"]}

first = delete_files({"id": 1})
print(first["resultType"], "->", first["inputRequests"]["confirm"]["params"]["message"])
retry = {"id": 2, "inputResponses": {"confirm": {"action": "accept"}}, "requestState": first["requestState"]}
print(delete_files(retry))
tampered = first["requestState"].replace('"files": 3', '"files": 300')
try:
    delete_files({"id": 3, "inputResponses": {"confirm": {"action": "accept"}}, "requestState": tampered})
except ValueError as e:
    print("rejected:", e)
