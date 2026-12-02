# 2.1 Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned
# Example "metrics" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Incident metrics for a quarter: how fast did we detect, contain and recover? (made up incidents, hours)
incidents = [("phish-114", 0.5, 1.0, 8), ("laptop-77", 0.2, 0.5, 4), ("malware-12", 6.0, 9.0, 30), ("phish-119", 0.3, 0.8, 6)]
n = len(incidents)
print(f"mean time to detect:  {sum(i[1] for i in incidents) / n:.1f} h")
print(f"mean time to contain: {sum(i[2] for i in incidents) / n:.1f} h")
print(f"mean time to recover: {sum(i[3] for i in incidents) / n:.1f} h")
worst = max(incidents, key=lambda i: i[2])
print(f"slowest containment: {worst[0]} ({worst[2]} h) -> review that playbook first")
