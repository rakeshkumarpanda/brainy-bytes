# 2.1 Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned
# Example "volatility" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Collect evidence in order of volatility (RFC 3227): the things that vanish first are collected first
evidence = [("disk image", 5), ("running processes and network connections", 2), ("memory (RAM)", 1),
            ("temporary files", 3), ("logs already sent to the SIEM", 6), ("cloud audit logs", 6), ("ARP and routing tables", 2)]
for i, (item, order) in enumerate(sorted(evidence, key=lambda e: e[1]), 1):
    print(f"{i}. {item}")
print("Write down who collected what, when, and where it is stored: that record is the chain of custody.")
