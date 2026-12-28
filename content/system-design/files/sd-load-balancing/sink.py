# 2.1 Load balancers, proxies and gateways
# Program "sink.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Four servers, one of them broken. It answers every request with an error, and it does so very quickly.
def simulate(rule, eject=False):
    busy = [[], [], [], []]                  # finish times of the open requests on each server
    strikes, errors, turn = 0, 0, 0
    out = False                              # has the broken server been taken out
    for i in range(2000):
        now = i * 5                          # a request arrives every 5 ms
        busy = [[t for t in b if t > now] for b in busy]
        pool = [0, 1, 2] if out else [0, 1, 2, 3]
        if rule == "round robin":
            s = pool[turn % len(pool)]
            turn += 1
        else:
            s = min(pool, key=lambda k: len(busy[k]))
        if s == 3:                           # the broken one: an error after 2 ms
            busy[s].append(now + 2)
            errors += 1
            strikes += 1
            if eject and strikes == 5:       # five errors in a row
                out = True
        else:                                # a healthy one: a good answer after 100 ms
            busy[s].append(now + 100)
    return errors

for rule in ("round robin", "least connections"):
    print(f"{rule:18s} {simulate(rule) / 2000:4.0%} of the users get an error")
print("least connections, server removed after 5 errors:", simulate("least connections", True), "errors in total")
