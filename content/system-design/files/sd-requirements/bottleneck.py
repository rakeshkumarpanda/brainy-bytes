# 1.4 Requirements, availability and scalability
# Example "bottleneck" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Adding app servers helps until something they share is full. Here they share one database.
one_app = 500            # requests a second one app server can handle
database = 4_000         # queries a second the database can handle
queries_each = 2         # queries one request needs

for cache_hit in (0.0, 0.8):
    db_limit = database / (queries_each * (1 - cache_hit))   # only cache misses reach the database
    print(f"cache answers {cache_hit:.0%} of the queries, so the database allows {db_limit:,.0f} requests a second")
    for apps in (1, 2, 4, 8, 16, 32):
        served = min(apps * one_app, db_limit)
        full = "database" if apps * one_app > db_limit else "app servers"
        print(f"  {apps:2d} app servers -> {served:6,.0f} requests a second, limited by the {full}")
