# 2.2 Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers
# Example "coverage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Are all computers actually monitored? Compare the asset list with agents that reported in the last 24 hours (made up)
inventory = {"PC-01", "PC-02", "PC-03", "PC-04", "SRV-DB1", "SRV-WEB1", "SRV-WEB2", "KIOSK-1"}
reporting = {"PC-01", "PC-02", "PC-04", "SRV-DB1", "SRV-WEB1"}
missing = sorted(inventory - reporting)
print(f"coverage: {len(reporting)}/{len(inventory)} = {len(reporting) / len(inventory):.1%}")
print("no recent data from:", missing, "-> check the agent, it may be broken, removed or switched off")
