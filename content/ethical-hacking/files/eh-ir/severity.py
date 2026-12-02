# 2.1 Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned
# Example "severity" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Give each incident a priority from impact and urgency, so the right people are woken up (made up incidents)
IMPACT = {"one user": 1, "one team": 2, "whole company": 3}
URGENCY = {"contained": 1, "spreading slowly": 2, "spreading fast": 3}
incidents = [("lost laptop, encrypted", "one user", "contained"), ("phishing, 12 users", "one team", "spreading slowly"),
             ("ransomware on file server", "whole company", "spreading fast")]
for name, imp, urg in incidents:
    score = IMPACT[imp] * URGENCY[urg]
    level = "P1 call everyone now" if score >= 6 else "P2 respond within the hour" if score >= 3 else "P3 next working day"
    print(f"{name:28} impact {IMPACT[imp]} x urgency {URGENCY[urg]} = {score} -> {level}")
