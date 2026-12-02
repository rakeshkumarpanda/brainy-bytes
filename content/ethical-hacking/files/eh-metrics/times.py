# 2.2 Security metrics and reporting: good measures, risk in money and board reports
# Example "times" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Mean time to detect and to respond, from incident timestamps in hours (made up incidents)
incidents = [("phish-21", 0.0, 0.4, 2.0), ("malware-7", 0.0, 5.0, 9.0), ("cloud-3", 0.0, 30.0, 34.0), ("phish-22", 0.0, 0.2, 1.5)]
# (name, started, detected, contained)
detect = [d - s for _, s, d, _ in incidents]
respond = [c - d for _, _, d, c in incidents]
print(f"MTTD: {sum(detect) / len(detect):.1f} h   MTTR: {sum(respond) / len(respond):.1f} h")
slowest = max(incidents, key=lambda i: i[2] - i[1])
print("slowest to detect:", slowest[0], f"({slowest[2] - slowest[1]:.0f} h) -> look at logging for that area")
