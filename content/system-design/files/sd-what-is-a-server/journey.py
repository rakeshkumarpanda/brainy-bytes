# 1.1 What happens when you open a link
# Example "journey" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One request, hop by hop. Change the numbers and see where the time goes.
rtt = 40                 # ms for one round trip between you and the server
dns_cached = False       # does the browser already know the address
reuse = False            # is a connection to the server already open
cache_hit = False        # is the answer already in the cache

hops = []
if not dns_cached:
    hops.append(("DNS lookup", rtt + 20))
if not reuse:
    hops.append(("TCP connect", rtt))
    hops.append(("TLS 1.3 handshake", rtt))
hops.append(("request travels out", rtt / 2))
hops.append(("load balancer and app code", 6))
hops.append(("cache lookup", 1))
if not cache_hit:
    hops.append(("database query", 10))
hops.append(("response travels back", rtt / 2))

total = 0
for name, ms in hops:
    total += ms
    print(f"{name:28s} {ms:5.0f} ms   running total {total:5.0f} ms")
network = sum(ms for name, ms in hops if name in ("DNS lookup", "TCP connect", "TLS 1.3 handshake",
                                                  "request travels out", "response travels back"))
print(f"network share {network / total:.0%} of {total:.0f} ms")
