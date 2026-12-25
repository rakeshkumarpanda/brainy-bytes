# 1.2 Networking that changes designs
# Example "dnscache" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A resolver with a cache. Each lookup is (minute, name). The TTL says how long an answer may be kept.
ttl = 5                                   # minutes
lookups = [(0, "shop.example"), (1, "shop.example"), (3, "img.example"), (4, "shop.example"),
           (6, "shop.example"), (7, "img.example"), (12, "shop.example")]

cache = {}                                # name -> minute the cached answer expires
upstream = 0
for minute, name in lookups:
    if name in cache and minute < cache[name]:
        print(f"minute {minute:2d} {name:13s} from cache (expires at {cache[name]})")
    else:
        upstream += 1
        cache[name] = minute + ttl
        print(f"minute {minute:2d} {name:13s} asked the authoritative server")
print(f"{upstream} of {len(lookups)} lookups left the resolver")
