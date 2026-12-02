# 2.3 Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum
# Example "tlsaudit" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Review TLS settings for a few of our own servers (made up scan results)
servers = [("www", ["TLSv1.2", "TLSv1.3"], 61), ("old-api", ["TLSv1.0", "TLSv1.1", "TLSv1.2"], 12),
           ("mail", ["TLSv1.2"], -3), ("intranet", ["SSLv3", "TLSv1.0"], 200)]
OLD = {"SSLv3", "TLSv1.0", "TLSv1.1"}
for name, versions, days_left in servers:
    notes = []
    bad = sorted(set(versions) & OLD)
    if bad: notes.append("turn off " + ", ".join(bad))
    if "TLSv1.3" not in versions: notes.append("add TLS 1.3")
    if days_left < 0: notes.append("certificate EXPIRED")
    elif days_left < 14: notes.append(f"certificate expires in {days_left} days")
    print(f"{name:9}", "ok" if not notes else "; ".join(notes))
