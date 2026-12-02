# 3.3 WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice
# Example "golden" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Watch the four golden signals and flag an error rate spike (made up minute by minute numbers)
from statistics import mean, pstdev

minutes = [  # (requests, errors_5xx, p95_latency_ms)
    (1200, 6, 180), (1180, 5, 175), (1250, 7, 190), (1220, 6, 185), (1210, 4, 182),
    (1190, 6, 178), (1230, 5, 188), (1240, 71, 640),
]
rates = [e / r for r, e, _ in minutes]
base, spread = mean(rates[:-1]), pstdev(rates[:-1])
now = rates[-1]
z = (now - base) / spread if spread else 0
print(f"normal 5xx rate {base:.2%}, now {now:.2%}, z = {z:.1f}")
print("ALERT: error spike with slower responses, check WAF and app logs together" if z > 4 else "normal")
