# 1.1 Segmentation, firewalls and zero trust: stopping one problem from spreading
# Example "shadow" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find "shadowed" rules: a later rule that can never match because an earlier, wider rule already decides
import ipaddress as ip

RULES = [
    ("10.0.0.0/16", "10.0.3.0/24", 5432, "allow"),
    ("10.0.9.0/24", "10.0.3.0/24", 5432, "deny"),     # meant to block the vendor zone, but too late
    ("0.0.0.0/0",   "0.0.0.0/0",   None, "deny"),
]

def covers(a, b):
    return (ip.ip_network(b[0]).subnet_of(ip.ip_network(a[0])) and ip.ip_network(b[1]).subnet_of(ip.ip_network(a[1]))
            and (a[2] is None or a[2] == b[2]))

for j, later in enumerate(RULES):
    for i in range(j):
        if covers(RULES[i], later) and RULES[i][3] != later[3]:
            print(f"rule {j+1} {later} is shadowed by rule {i+1}: move it above, or narrow rule {i+1}")
