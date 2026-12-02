# 2.2 Security metrics and reporting: good measures, risk in money and board reports
# Example "vanity" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Activity numbers versus outcome numbers (made up)
activity = {"firewall blocks": 1_284_551, "tickets closed": 412, "training videos watched": 2_310}
outcome = {"admins with strong MFA (%)": 86, "KEV fixed on time (%)": 91, "median hours to contain": 6}
print("Activity (busy, not necessarily safer):")
for k, v in activity.items(): print(f"  {k:28} {v:,}")
print("Outcomes (tell leaders about risk):")
for k, v in outcome.items(): print(f"  {k:28} {v}")
