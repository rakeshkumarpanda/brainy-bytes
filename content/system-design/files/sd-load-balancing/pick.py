# 2.1 Load balancers, proxies and gateways
# Example "pick" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same nine requests, spread over three servers in two ways. Two of the requests are slow.
work = [900, 50, 50, 900, 50, 50, 50, 50, 50]      # ms each request needs
gap = 60                                           # a new request arrives every 60 ms

def spread(rule):
    busy = [[], [], []]                            # finish times of the open requests of each server
    turn = 0
    row = []
    for i, ms in enumerate(work):
        now = i * gap
        busy = [[t for t in b if t > now] for b in busy]      # finished requests leave
        if rule == "round robin":
            s = turn % 3
            turn += 1
        else:                                      # least connections, the first server wins a tie
            s = min(range(3), key=lambda k: len(busy[k]))
        start = max([now] + busy[s])               # each server works on one request at a time
        busy[s].append(start + ms)
        row.append((s + 1, start - now))
    return row

for rule in ("round robin", "least connections"):
    row = spread(rule)
    print(rule)
    print("  server :", " ".join(f"{s:4d}" for s, wait in row))
    print("  wait ms:", " ".join(f"{wait:4d}" for s, wait in row))
    print("  total waiting:", sum(wait for s, wait in row), "ms")
