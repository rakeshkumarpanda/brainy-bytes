# 1.1 Segmentation, firewalls and zero trust: stopping one problem from spreading
# Example "first_match" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A firewall reads rules from the top and the first match decides (made up rules and addresses)
import ipaddress as ip

RULES = [  # (source network, destination network, port, action)
    ("0.0.0.0/0",     "10.0.1.0/24", 443,  "allow"),   # anyone to the web zone on HTTPS
    ("10.0.1.0/24",   "10.0.2.0/24", 8080, "allow"),   # web zone to app zone
    ("10.0.2.0/24",   "10.0.3.0/24", 5432, "allow"),   # app zone to database zone
    ("0.0.0.0/0",     "0.0.0.0/0",   None, "deny"),    # default deny, always last
]

def decide(src, dst, port):
    for i, (s, d, p, act) in enumerate(RULES, 1):
        if ip.ip_address(src) in ip.ip_network(s) and ip.ip_address(dst) in ip.ip_network(d) and p in (None, port):
            return f"rule {i}: {act}"

for flow in [("203.0.113.5", "10.0.1.10", 443), ("10.0.1.10", "10.0.2.20", 8080),
             ("10.0.9.7", "10.0.3.30", 5432), ("203.0.113.5", "10.0.3.30", 5432)]:
    print(f"{flow[0]:12} -> {flow[1]:10} :{flow[2]:<5} {decide(*flow)}")
