# 2.1 Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery
# Example "paths" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find the shortest path from an ordinary account to Domain Admins in a small made up graph, so defenders can cut it
from collections import deque

edges = {"hd_meena": [("member of", "Helpdesk")], "Helpdesk": [("admin to", "LAPTOP-114")],
         "LAPTOP-114": [("session of", "da_asha")], "da_asha": [("member of", "Domain Admins")],
         "srv_ravi": [("member of", "Server Admins")], "Server Admins": [("admin to", "APP07")]}

def shortest(start, goal):
    q, seen = deque([[start]]), {start}
    while q:
        path = q.popleft()
        if path[-1] == goal:
            return path
        for rel, nxt in edges.get(path[-1], []):
            if nxt not in seen:
                seen.add(nxt)
                q.append(path + [nxt])

p = shortest("hd_meena", "Domain Admins")
print(" -> ".join(p))
print("Cut it: da_asha must never sign in to a Tier 2 laptop. Then the path disappears.")
print("srv_ravi to Domain Admins:", shortest("srv_ravi", "Domain Admins"))
