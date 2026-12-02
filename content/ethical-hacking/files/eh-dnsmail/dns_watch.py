# 2.2 DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains
# Example "dns_watch" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Watch your own DNS records for unexpected changes (made up snapshots from yesterday and today)
yesterday = {("shop.example", "MX"): "10 mail.mailhost.example.", ("www.shop.example", "A"): "192.0.2.10",
             ("shop.example", "NS"): "ns1.dnsprovider.example."}
today = {("shop.example", "MX"): "10 mail.mailhost.example.", ("www.shop.example", "A"): "203.0.113.66",
         ("shop.example", "NS"): "ns1.unknown-dns.example."}
for key in sorted(set(yesterday) | set(today)):
    a, b = yesterday.get(key), today.get(key)
    if a != b:
        level = "CRITICAL" if key[1] in ("NS", "MX") else "HIGH"
        print(f"{level}: {key[0]} {key[1]} changed from {a} to {b}")
