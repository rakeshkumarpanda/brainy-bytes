# 1.1 Access control and IDOR defence (OWASP A01:2025, with SSRF)
# Example "egress_guard" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# SSRF defence: the server may only fetch from an allow list, and never from internal addresses
import ipaddress
from urllib.parse import urlsplit

ALLOWED_HOSTS = {"images.partner.example", "cdn.partner.example"}

def may_fetch(url, resolved_ip):
    u = urlsplit(url)
    if u.scheme != "https":
        return "refuse: https only"
    if u.hostname not in ALLOWED_HOSTS:
        return "refuse: host not on the allow list"
    ip = ipaddress.ip_address(resolved_ip)
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
        return f"refuse: {ip} is internal (possible DNS trick)"
    return "allow"

tests = [("https://images.partner.example/a.png", "93.184.215.14"),
         ("https://images.partner.example/a.png", "10.0.0.5"),
         ("https://intranet.local/admin", "10.0.0.8"),
         ("http://cdn.partner.example/x.js", "93.184.215.15")]
for url, ip in tests:
    print(f"{url:42s} {ip:14s} {may_fetch(url, ip)}")
