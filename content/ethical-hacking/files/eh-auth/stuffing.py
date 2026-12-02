# 3.1 Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)
# Example "stuffing" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Detect credential stuffing in sign in logs (made up log): one address, many accounts, mostly failures
from collections import defaultdict

log = [("203.0.113.9", f"user{i}", "fail") for i in range(40)] + [("203.0.113.9", "user7", "ok")]
log += [("198.51.100.4", "ravi", "fail"), ("198.51.100.4", "ravi", "ok"), ("192.0.2.20", "asha", "ok")]

by_ip = defaultdict(lambda: {"accounts": set(), "fail": 0, "ok": 0})
for ip, user, result in log:
    s = by_ip[ip]; s["accounts"].add(user); s[result] += 1
for ip, s in by_ip.items():
    rate = s["fail"] / (s["fail"] + s["ok"])
    alert = len(s["accounts"]) >= 10 and rate > 0.9
    print(f"{ip:14} accounts={len(s['accounts']):3} fail_rate={rate:.0%}", "-> ALERT: likely credential stuffing" if alert else "")
