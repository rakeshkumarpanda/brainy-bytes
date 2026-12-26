# 7.7 Compute, autoscaling and cost
# Example "unit" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# From a pile of bills to one number that means something: the cost of one order.
bill = [("orders", "server", 5200), ("orders", "database", 3900), ("search", "server", 2600), ("photos", "traffic", 3100),
        ("shared", "network", 1500), (None, "server", 1700)]          # team tag, kind, dollars in this month
orders = {"May": 400_000, "June": 520_000}
total = {"May": 16_000, "June": sum(x[2] for x in bill)}

for month in orders:
    print(f"{month}: {total[month]} dollars, {orders[month]} orders, {100 * total[month] / orders[month]:.2f} cents per order")

direct = {}
for team, kind, dollars in bill:
    direct[team] = direct.get(team, 0) + dollars
unknown, shared = direct.pop(None), direct.pop("shared")
print(f"without a tag: {unknown / total['June']:.0%} of the bill")
base = sum(direct.values())
for team, dollars in direct.items():
    part = shared * dollars / base                                    # shared costs follow the direct ones
    print(f"{team}: {dollars} + {part:.0f} shared = {dollars + part:.0f}")
