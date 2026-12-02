# 2.2 DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains
# Example "lookalike" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find look alike domains of your own name using a similarity score (made up list of new registrations)
from difflib import SequenceMatcher

ours = "shopexample"
newly_registered = ["shop-example.co", "shopexamp1e.com", "weather-today.net", "shopexampel.com", "shoppexample.com"]
for d in newly_registered:
    label = d.split(".")[0].replace("-", "")            # ignore hyphens when comparing
    score = SequenceMatcher(None, ours, label).ratio()  # 1.0 means identical
    print(f"{d:22} similarity {score:.2f}", "-> look alike, watch it and consider blocking" if score >= 0.85 else "")
