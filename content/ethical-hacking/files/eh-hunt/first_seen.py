# 1.3 Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections
# Example "first_seen" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Domains seen today that no computer in the company ever contacted before (made up DNS data)
history = {"office.example", "updates.vendor.example", "mail.company.example", "news.example"}
today = [("PC-1", "office.example"), ("PC-2", "news.example"), ("PC-3", "q7x-cdn.example"),
         ("PC-3", "q7x-cdn.example"), ("PC-9", "newpartner.example"), ("PC-4", "office.example")]
new = {}
for host, dom in today:
    if dom not in history:
        new.setdefault(dom, set()).add(host)
for dom, hosts in sorted(new.items()):
    print(f"first seen: {dom:20} from {sorted(hosts)} -> check who owns it and when it was registered")
