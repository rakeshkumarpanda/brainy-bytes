# 1.2 Network detection with Suricata and Zeek: alerts, logs and hunting patterns
# Example "dns_entropy" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# DNS tunnelling and odd lookups: long names with random looking labels (made up dns.log queries)
import math
from collections import Counter

def entropy(s):
    counts = Counter(s)
    return sum(n / len(s) * math.log2(len(s) / n) for n in counts.values())

queries = ["www.example.com", "mail.google.com", "updates.vendor.example",
           "a9f3k2l0qz8x7v6b5n4m1p0o9i8u7y6t5r.data.example.net",
           "q8w7e6r5t4y3u2i1o0p9a8s7d6f5g4h3j2k1.data.example.net"]
for q in queries:
    first = q.split(".")[0]
    e = entropy(first)
    flag = len(first) > 25 and e > 3.5
    print(f"{q[:48]:50} label_len={len(first):2} entropy={e:.2f}", "-> look closer" if flag else "")
