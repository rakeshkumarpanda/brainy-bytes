# 4.6 Enterprise integrations: APIs, webhooks, files and legacy
# Example "graphql" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A GraphQL client that follows cursor connections and checks the errors list, against a stand in server
import base64, json

ORDERS = [{"id": i, "total": i * 10} for i in range(1, 8)]
QUERY = """query Orders($first: Int!, $after: String) {
  orders(first: $first, after: $after) {
    edges { cursor node { id total } }
    pageInfo { hasNextPage endCursor }
  }
}"""

def cursor_of(i):
    return base64.b64encode(f"order:{i}".encode()).decode()

def fake_server(query, variables):
    first, after = variables["first"], variables.get("after")
    if first > 3:   # many servers cap page size, and GraphQL reports it in errors with HTTP 200
        return 200, {"data": None, "errors": [{"message": "first must be at most 3"}]}
    start = int(base64.b64decode(after).decode().split(":")[1]) if after else 0
    page = [o for o in ORDERS if o["id"] > start][:first]
    edges = [{"cursor": cursor_of(o["id"]), "node": o} for o in page]
    more = bool(page) and page[-1]["id"] < ORDERS[-1]["id"]
    return 200, {"data": {"orders": {"edges": edges, "pageInfo": {"hasNextPage": more, "endCursor": edges[-1]["cursor"] if edges else None}}}}

def fetch_all(first):
    after, nodes = None, []
    while True:
        status, body = fake_server(QUERY, {"first": first, "after": after})
        if body.get("errors"):                    # status is 200 here, so always read the errors list
            raise RuntimeError(json.dumps(body["errors"]))
        conn = body["data"]["orders"]
        nodes += [e["node"] for e in conn["edges"]]
        if not conn["pageInfo"]["hasNextPage"]:
            return nodes
        after = conn["pageInfo"]["endCursor"]

try:
    fetch_all(first=10)
except RuntimeError as e:
    print("HTTP 200 but failed:", e)
got = fetch_all(first=3)
print("fetched", [n["id"] for n in got], "sum of totals", sum(n["total"] for n in got))
