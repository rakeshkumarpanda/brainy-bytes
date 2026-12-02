# 2.2 DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains
# Example "spf" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A tiny SPF checker: is the sending server's address allowed by the domain's SPF record? (made up records)
import ipaddress as ip

DNS = {
    "shop.example": "v=spf1 ip4:192.0.2.0/28 include:_spf.mailhost.example -all",
    "_spf.mailhost.example": "v=spf1 ip4:198.51.100.0/24 -all",
}

def spf(domain, sender_ip, depth=0):
    record = DNS.get(domain, "")
    if depth > 10 or not record.startswith("v=spf1"):
        return "none"
    for term in record.split()[1:]:
        if term.startswith("ip4:") and ip.ip_address(sender_ip) in ip.ip_network(term[4:]):
            return "pass"
        if term.startswith("include:") and spf(term[8:], sender_ip, depth + 1) == "pass":
            return "pass"
        if term in ("-all", "~all"):
            return "fail" if term == "-all" else "softfail"
    return "neutral"

for addr in ["192.0.2.5", "198.51.100.40", "203.0.113.9"]:
    print(f"mail from {addr:15} for shop.example -> SPF {spf('shop.example', addr)}")
