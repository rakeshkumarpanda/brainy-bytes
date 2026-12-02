# 1.1 SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel
# Example "correlate" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A correlation rule: several failures and then a success from the same address within 10 minutes (made up events)
events = [(0, "203.0.113.7", "fail"), (1, "203.0.113.7", "fail"), (2, "203.0.113.7", "fail"), (3, "198.51.100.20", "fail"),
          (4, "203.0.113.7", "fail"), (5, "203.0.113.7", "fail"), (6, "198.51.100.20", "success"), (8, "203.0.113.7", "success")]
N, WINDOW = 5, 10          # minutes
fails = {}
for t, ip, outcome in events:
    recent = [x for x in fails.get(ip, []) if t - x <= WINDOW]
    if outcome == "fail":
        fails[ip] = recent + [t]
    elif len(recent) >= N:
        print(f"minute {t}: ALERT {ip} succeeded after {len(recent)} failures in {WINDOW} minutes")
    else:
        print(f"minute {t}: {ip} success, earlier failures in window: {len(recent)}, normal")
