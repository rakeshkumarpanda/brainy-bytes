# 1.1 SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel
# Example "base_rate" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Why a "99% accurate" rule can still mostly raise false alarms: the base rate (worked example)
events = 1_000_000           # sign ins per day
bad_rate = 1 / 10_000        # 1 in 10,000 is really an attack
detect = 0.99                # the rule catches 99% of attacks
false_pos = 0.01             # and wrongly flags 1% of normal sign ins

bad = events * bad_rate
true_alerts = bad * detect
false_alerts = (events - bad) * false_pos
precision = true_alerts / (true_alerts + false_alerts)
print(f"real attacks: {bad:.0f}, caught: {true_alerts:.0f}")
print(f"false alarms: {false_alerts:,.0f}")
print(f"share of alerts that are real: {precision:.2%}")
print("Fix it with more context (device, location, MFA result), not by asking analysts to work faster.")
