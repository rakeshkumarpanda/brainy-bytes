# 3.3 WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice
# Example "waf_summary" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Summarise a day of WAF events for review (made up events)
from collections import Counter

events = [  # (rule_group, path, client, action)
    ("quote", "/signup", "c1", "log"), ("quote", "/signup", "c2", "log"), ("quote", "/signup", "c3", "log"),
    ("html_tag", "/comment", "c4", "log"), ("sql_pattern", "/search", "c9", "log"),
    ("sql_pattern", "/search", "c9", "log"), ("sql_pattern", "/products", "c9", "log"),
]
by_rule_path = Counter((r, p) for r, p, _, _ in events)
by_client = Counter(c for _, _, c, _ in events)
print("Rule and path pairs (many different clients on one pair often means a false positive):")
for (r, p), n in by_rule_path.most_common():
    clients = {c for rr, pp, c, _ in events if (rr, pp) == (r, p)}
    print(f"  {r:12} {p:10} x{n}  from {len(clients)} clients")
print("Clients hitting many rules (one client, many hits, many paths often means probing):")
for c, n in by_client.most_common(2):
    print(f"  {c}: {n} events")
