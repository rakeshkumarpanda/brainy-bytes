# 2.2 IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring
# Example "zones" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check flows against a zoned design: no direct path between business IT and the control levels (made up flows)
LEVEL = {"office-pc": 4, "dmz-jump": 3.5, "dmz-copy": 3.5, "historian": 3, "hmi-1": 2, "plc-7": 1}
flows = [("office-pc", "dmz-copy"), ("historian", "dmz-copy"), ("dmz-jump", "hmi-1"),
         ("office-pc", "plc-7"), ("hmi-1", "plc-7"), ("office-pc", "historian")]
for a, b in flows:
    la, lb = LEVEL[a], LEVEL[b]
    crosses = (la >= 4 and lb <= 3) or (lb >= 4 and la <= 3)
    print(f"{a:10} -> {b:10}", "BLOCK: IT to OT must go through the DMZ" if crosses else "allowed by zone rules")
