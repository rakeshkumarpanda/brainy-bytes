# 2.2 IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring
# Example "baseline" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# OT traffic is very regular. Learn the normal pattern, then alert on anything new (made up Modbus traffic)
normal = {("hmi-1", "plc-7", 3), ("hmi-1", "plc-7", 6), ("historian", "plc-7", 3)}   # (source, target, function code)
NAMES = {3: "read registers", 6: "write one register", 16: "write many registers", 8: "diagnostics"}
today = [("hmi-1", "plc-7", 3), ("historian", "plc-7", 3), ("eng-laptop", "plc-7", 16), ("hmi-1", "plc-7", 8)]
for src, dst, fc in today:
    known = (src, dst, fc) in normal
    print(f"{src:10} -> {dst} {NAMES[fc]:20}", "normal" if known else "NEW: check with the plant team before anything else")
