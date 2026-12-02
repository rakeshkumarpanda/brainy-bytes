# 2.3 Ransomware readiness: prevention, backups, early detection and recovery
# Example "backup321" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check backup plans against the 3-2-1-1-0 rule (made up organisations)
plans = {"small shop": {"copies": 2, "media": 1, "offsite": 0, "offline": 0, "tested": False},
         "school":     {"copies": 3, "media": 2, "offsite": 1, "offline": 0, "tested": False},
         "clinic":     {"copies": 3, "media": 2, "offsite": 1, "offline": 1, "tested": True}}
for name, p in plans.items():
    gaps = []
    if p["copies"] < 3: gaps.append("3 copies")
    if p["media"] < 2: gaps.append("2 kinds of storage")
    if p["offsite"] < 1: gaps.append("1 copy off site")
    if p["offline"] < 1: gaps.append("1 offline or immutable copy")
    if not p["tested"]: gaps.append("a test restore with 0 errors")
    print(f"{name:11}", "meets 3-2-1-1-0" if not gaps else "still needs " + ", ".join(gaps))
