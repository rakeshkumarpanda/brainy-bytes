# 2.2 Your home defence lab: VirtualBox, Wazuh, Sysmon, Suricata and safe training apps
# Example "snapshot_plan" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Snapshots let you undo mistakes. Keep a clean one, and prune old working ones.
snapshots = ["clean-install", "sysmon-added", "work-01", "work-02", "work-03", "work-04", "work-05"]
KEEP_WORK = 2

base = [s for s in snapshots if not s.startswith("work-")]
work = [s for s in snapshots if s.startswith("work-")]
keep = base + work[-KEEP_WORK:]
drop = [s for s in snapshots if s not in keep]
print("keep:", keep)
print("delete:", drop)
