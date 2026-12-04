# 2.2 REST API testing with JSON
# Example "rest" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# The REST shape in plain Python: one address, many methods, each with its own answer code
cart = {"cartId": "C77f0e1a", "productId": 1, "qty": 2}
def call(method, body=None):
    if method == "GET":
        return 200, dict(cart)
    if method in ("PUT", "PATCH"):
        if not isinstance(body.get("qty"), int) or body["qty"] < 1:
            return 400, {"error": "qty must be a whole number from 1"}
        cart["qty"] = body["qty"]
        return 200, dict(cart)
    if method == "DELETE":
        return 204, None
    return 405, {"error": "method not allowed"}
for m, b in [("GET", None), ("PUT", {"qty": 3}), ("PATCH", {"qty": "two"}), ("DELETE", None), ("POST", None)]:
    print(m.ljust(6), *call(m, b))
