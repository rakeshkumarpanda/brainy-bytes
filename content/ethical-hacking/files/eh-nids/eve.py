# 1.2 Network detection with Suricata and Zeek: alerts, logs and hunting patterns
# Example "eve" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Read Suricata EVE JSON alerts and summarise them (made up lines in the real EVE format)
import json
from collections import Counter

eve = """
{"timestamp":"2026-12-02T09:01:12Z","event_type":"alert","src_ip":"10.0.4.21","dest_ip":"203.0.113.50","proto":"TCP","alert":{"signature_id":1000001,"signature":"LAB policy: internal host to blocked domain","severity":2}}
{"timestamp":"2026-12-02T09:02:40Z","event_type":"dns","src_ip":"10.0.4.21","dns":{"rrname":"updates.vendor.example"}}
{"timestamp":"2026-12-02T09:05:03Z","event_type":"alert","src_ip":"10.0.4.21","dest_ip":"203.0.113.50","proto":"TCP","alert":{"signature_id":1000001,"signature":"LAB policy: internal host to blocked domain","severity":2}}
{"timestamp":"2026-12-02T09:07:55Z","event_type":"alert","src_ip":"10.0.4.33","dest_ip":"10.0.3.30","proto":"TCP","alert":{"signature_id":1000002,"signature":"LAB policy: office zone to database port","severity":1}}
""".strip().splitlines()

alerts = [json.loads(l) for l in eve if json.loads(l)["event_type"] == "alert"]
for (sig, sev), n in Counter((a["alert"]["signature"], a["alert"]["severity"]) for a in alerts).most_common():
    print(f"severity {sev}  x{n}  {sig}")
print("Hosts with alerts:", sorted({a["src_ip"] for a in alerts}))
