# 1.1 Ethics, law and authorisation: testing only what you are allowed to
# Example "scope_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Is a target inside the written scope? (made up addresses from the documentation ranges)
import ipaddress

SCOPE = ["198.51.100.0/24", "203.0.113.10/32"]       # what the client signed
EXCLUDE = ["198.51.100.1/32"]                          # their router: never touch it

def in_scope(ip):
    addr = ipaddress.ip_address(ip)
    if any(addr in ipaddress.ip_network(n) for n in EXCLUDE):
        return "OUT (excluded by name in the contract)"
    if any(addr in ipaddress.ip_network(n) for n in SCOPE):
        return "IN scope"
    return "OUT (not listed, so not allowed)"

for ip in ["198.51.100.25", "198.51.100.1", "203.0.113.10", "203.0.113.11", "192.0.2.7"]:
    print(f"{ip:15s} {in_scope(ip)}")
