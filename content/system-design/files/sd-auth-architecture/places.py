# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
# Example "places" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One request passes a gateway and a service. Which check catches which mistake?
orders = {1: {"owner": "asha", "sum": 40}, 2: {"owner": "ben", "sum": 900}}
sessions = {"s-asha": "asha", "s-ben": "ben"}

def service(user, method, number, checks_owner):
    order = orders.get(number)
    if checks_owner and (order is None or order["owner"] != user):
        return "404"                                          # the same answer for foreign and for missing orders
    return f"200 sum {order['sum']}" if order else "404"

def gateway(session, method, number, checks_owner):
    user = sessions.get(session)
    if user is None:
        return "401"                                          # we do not know you
    if method == "DELETE":
        return "403"                                          # we know you, and customers may not do this
    return service(user, method, number, checks_owner)

for text, session, method, number in (("no login", None, "GET", 1), ("asha deletes", "s-asha", "DELETE", 1),
                                      ("asha, her own", "s-asha", "GET", 1), ("asha, the order of ben", "s-asha", "GET", 2),
                                      ("asha, no such order", "s-asha", "GET", 9)):
    print(f"{text:23s} gateway only: {gateway(session, method, number, False):12s} with the owner check: {gateway(session, method, number, True)}")
print("somebody inside calls the service directly:", service("nobody", "GET", 2, False), "|", service("nobody", "GET", 2, True))
