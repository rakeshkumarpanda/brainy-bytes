# 2.1 Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure
# Example "securitytxt" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check a security.txt file against RFC 9116: Contact and Expires are required, and Expires must be in the future
from datetime import datetime, timezone
text = """Contact: mailto:security@shop.example
Contact: https://shop.example/report
Expires: 2027-06-30T00:00:00Z
Policy: https://shop.example/security-policy
Preferred-Languages: en, hi"""
fields = {}
for line in text.splitlines():
    name, value = line.split(":", 1)
    fields.setdefault(name.strip(), []).append(value.strip())
now = datetime(2026, 12, 2, tzinfo=timezone.utc)
expires = datetime.fromisoformat(fields["Expires"][0].replace("Z", "+00:00"))
print(f"Contact present: {'Contact' in fields} ({len(fields['Contact'])} ways to reach us)")
print("Expires in future:", expires > now, f"({(expires - now).days} days left)")
print("Policy link:", fields.get("Policy", ["missing"])[0])
