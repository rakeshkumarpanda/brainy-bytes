# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Example "repeat" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The answer got lost, so the client sends the same request a second time. What does the shop look like then?
import copy

def handle(shop, method, order, body=None):
    if method == "PUT":                                  # this is how order 7 shall look
        shop["orders"][order] = body
    elif method == "DELETE":                             # order 7 shall not exist
        shop["orders"].pop(order, None)
    elif method == "PATCH":                              # change a part, here: add to the amount
        shop["orders"][order]["cups"] += body["add"]
    elif method == "POST":                               # make a new one, the server picks the number
        shop["next"] += 1
        shop["orders"][shop["next"]] = body

start = {"next": 7, "orders": {7: {"cups": 2}}}
for method, body in (("PUT", {"cups": 5}), ("DELETE", None), ("PATCH", {"add": 1}), ("POST", {"cups": 1})):
    shop = copy.deepcopy(start)
    handle(shop, method, 7, body)
    once = copy.deepcopy(shop["orders"])
    handle(shop, method, 7, body)
    twice = shop["orders"]
    print(f"{method:6s} once {once}")
    print(f"       twice {twice}   {'the same' if once == twice else 'NOT the same'}")
