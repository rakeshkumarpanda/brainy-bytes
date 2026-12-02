# 1.1 Cloud defence: shared responsibility, IAM, storage, logging and posture
# Example "buckets" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Audit storage buckets against a few CIS style checks (made up buckets)
buckets = [{"name": "web-site",       "public": True,  "encrypted": True,  "versioning": True,  "logging": True,  "meant_public": True},
           {"name": "hr-exports",     "public": True,  "encrypted": True,  "versioning": False, "logging": False, "meant_public": False},
           {"name": "backups-2026",   "public": False, "encrypted": True,  "versioning": True,  "logging": True,  "meant_public": False},
           {"name": "test-data-old",  "public": False, "encrypted": False, "versioning": False, "logging": False, "meant_public": False}]
for b in buckets:
    problems = []
    if b["public"] and not b["meant_public"]: problems.append("PUBLIC by mistake")
    if not b["encrypted"]: problems.append("not encrypted")
    if not b["versioning"]: problems.append("no versioning")
    if not b["logging"]: problems.append("no access logs")
    print(f"{b['name']:14}", ", ".join(problems) if problems else "ok")
