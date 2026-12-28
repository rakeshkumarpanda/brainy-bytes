# 3.1 Database basics for design
# Example "pairs" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two ways to join. The nested loop compares every pair. The hash join builds a small phone book first.
customers = [(1, "Asha"), (2, "Bilal"), (3, "Chen"), (4, "Dina")]
orders = [(101, 1), (102, 1), (103, 2), (104, 4), (105, 2), (106, 1)]

looks = 0
nested = []
for order_id, customer_id in orders:
    for cid, name in customers:
        looks += 1
        if cid == customer_id:
            nested.append((order_id, name))
print("nested loop:", nested)
print("  comparisons:", looks)

phone_book = {}                              # customer id -> name
for cid, name in customers:
    phone_book[cid] = name
hashed = [(order_id, phone_book[customer_id]) for order_id, customer_id in orders]
print("hash join gives the same result:", hashed == nested)
print("  rows touched:", len(customers) + len(orders))

big_c, big_o = 10_000, 200_000
print(f"with {big_c:,} customers and {big_o:,} orders: {big_c * big_o:,} comparisons against {big_c + big_o:,} rows touched")
