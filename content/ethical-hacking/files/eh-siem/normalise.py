# 1.1 SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel
# Example "normalise" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Three log formats, one common shape: the first job of every SIEM (made up lines, ECS style field names)
import json, re

linux = "Dec  2 09:00:05 web1 sshd[811]: Failed password for root from 203.0.113.7 port 50122 ssh2"
windows = json.dumps({"EventID": 4625, "TargetUserName": "admin", "IpAddress": "203.0.113.7", "Computer": "PC-12"})
firewall = "2026-12-02T09:00:07Z,deny,203.0.113.7,10.0.0.5,3389"

def from_linux(line):
    m = re.search(r"(\S+) sshd\[\d+\]: Failed password for (\S+) from (\S+)", line)
    return {"host.name": m[1], "user.name": m[2], "source.ip": m[3], "event.outcome": "failure"}

def from_windows(text):
    e = json.loads(text)
    return {"host.name": e["Computer"], "user.name": e["TargetUserName"], "source.ip": e["IpAddress"],
            "event.outcome": "failure" if e["EventID"] == 4625 else "success"}

def from_firewall(line):
    ts, action, src, dst, port = line.split(",")
    return {"source.ip": src, "destination.ip": dst, "destination.port": int(port), "event.outcome": action}

for rec in (from_linux(linux), from_windows(windows), from_firewall(firewall)):
    print(rec)
print("Now one search for source.ip 203.0.113.7 finds all three.")
