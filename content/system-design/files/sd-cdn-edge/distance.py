# 2.3 CDNs and the edge
# Example "distance" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The least time that light in a glass fibre needs, there and back. Nothing can beat these numbers.
km_per_ms = 200                         # light in glass travels about 200,000 km in a second
round_trips = 3                         # TCP, TLS 1.3 and the request itself

for place, km in (("same city", 50), ("next country", 800), ("across an ocean", 6000), ("other side of the world", 17000)):
    rtt = 2 * km / km_per_ms
    print(f"{place:24s} {km:6,d} km   round trip {rtt:6.1f} ms   first byte {rtt * round_trips:6.1f} ms")
