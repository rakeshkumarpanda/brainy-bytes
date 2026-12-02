# 2.3 CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors
# Example "origin_log" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Spot cross site attempts on state changing endpoints in the application log (made up log)
from collections import Counter

log = [  # (endpoint, method, origin, result)
    ("/settings/email", "POST", "https://shop.example", "ok"),
    ("/settings/email", "POST", "https://other.example", "refused"),
    ("/settings/email", "POST", "https://other.example", "refused"),
    ("/cart/add", "POST", "https://shop.example", "ok"),
    ("/settings/email", "POST", "https://other.example", "refused"),
    ("/settings/password", "POST", "null", "refused"),
]
OWN = "https://shop.example"
bad = Counter((ep, o) for ep, m, o, r in log if m == "POST" and o != OWN)
for (ep, origin), n in bad.most_common():
    print(f"{ep:20} from {origin:24} x{n}", "-> look for the page sending these" if n >= 3 else "")
