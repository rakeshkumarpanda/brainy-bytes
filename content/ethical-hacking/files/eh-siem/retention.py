# 1.1 SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel
# Example "retention" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# How much log storage do we need? (made up daily volumes)
daily_gb = {"EDR": 40, "firewall": 25, "identity": 6, "DNS": 18, "cloud audit": 4, "email": 3}
hot_days, total_days = 30, 365
per_day = sum(daily_gb.values())
print(f"per day: {per_day} GB")
print(f"hot (fast search) for {hot_days} days: {per_day * hot_days:,} GB")
print(f"total kept for {total_days} days: {per_day * total_days:,} GB")
print("Keep identity, EDR and cloud audit longest. Many intrusions are found weeks or months later.")
