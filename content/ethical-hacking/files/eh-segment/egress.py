# 1.1 Segmentation, firewalls and zero trust: stopping one problem from spreading
# Example "egress" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Egress filtering: servers may only talk out to destinations on an allow list (made up flow log)
ALLOWED_OUT = {
    "web":  {("updates.vendor.example", 443)},
    "app":  {("payments.provider.example", 443), ("updates.vendor.example", 443)},
    "db":   set(),                                   # the database never needs the internet
}
flows = [("app", "payments.provider.example", 443), ("db", "files.unknown.example", 443),
         ("web", "updates.vendor.example", 443), ("web", "198.51.100.77", 4444)]
for zone, dest, port in flows:
    ok = (dest, port) in ALLOWED_OUT.get(zone, set())
    print(f"{zone:4} -> {dest}:{port:<5} {'allowed' if ok else 'BLOCKED and alerted'}")
