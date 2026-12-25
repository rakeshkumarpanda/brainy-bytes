# 8.9 Design a web crawler and a job scheduler
# Example "polite" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Twelve pages on four sites. One fetch takes 1 second, and a site may be asked again only after 10 seconds.
import heapq

pages = {"big": 6, "news": 3, "blog": 2, "shop": 1}
FETCH, GAP = 1, 10

# One line for all: take the next address, and wait if its site needs a rest.
now, rested = 0, {}
for site in [s for s, n in pages.items() for _ in range(n)]:
    now = max(now, rested.get(site, 0))
    rested[site] = now + GAP
    now += FETCH
print("one line for all:     ", now, "seconds")

# One line for each site, and a heap that knows which site may be asked first.
left = dict(pages)
heap = [(0, site) for site in pages]
now, order = 0, []
while heap:
    ready, site = heapq.heappop(heap)
    now = max(now, ready)
    order.append(site)
    left[site] -= 1
    if left[site]:
        heapq.heappush(heap, (now + GAP, site))
    now += FETCH
print("one line for each site:", now, "seconds")
print("order:", " ".join(order))
