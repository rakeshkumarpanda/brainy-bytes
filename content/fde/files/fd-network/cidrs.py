# 4.1 Corporate networks, proxies and certificates
# Example "cidrs" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Can two networks be joined? Peering needs address ranges that do not overlap.
import ipaddress

VENDOR = {"vendor app": "10.0.0.0/16", "vendor tools": "172.16.0.0/20"}
CUSTOMER = {"claims": "10.0.0.0/16", "analytics": "10.20.0.0/16", "lab": "172.16.8.0/24"}

def clashes(cidr, others):
    net = ipaddress.ip_network(cidr)
    return [name for name, o in others.items() if net.overlaps(ipaddress.ip_network(o))]

def free_range(taken, prefix=16):
    nets = [ipaddress.ip_network(t) for t in taken]
    for second in range(0, 256):
        cand = ipaddress.ip_network(f"10.{second}.0.0/{prefix}")
        if not any(cand.overlaps(n) for n in nets):
            return str(cand)
    return None

for name, cidr in CUSTOMER.items():
    hit = clashes(cidr, VENDOR)
    if hit:
        print(f"{name:10s} {cidr:15s} overlaps {', '.join(hit)}: peering is refused, use PrivateLink or renumber")
    else:
        print(f"{name:10s} {cidr:15s} no overlap: peering or a transit gateway can work")
taken = list(VENDOR.values()) + list(CUSTOMER.values())
print("First free /16 for a new vendor network:", free_range(taken))
