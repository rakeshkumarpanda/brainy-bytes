# 2.1 Defence frameworks: MITRE ATT&CK, D3FEND, the Kill Chain, the Pyramid of Pain and NIST CSF 2.0
# Example "pyramid" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Place an indicator on the Pyramid of Pain: the higher it is, the more it hurts an attacker when you block it
import re, ipaddress

def level(ind):
    if re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", ind):
        return 1, "hash value (trivial for the attacker to change)"
    try:
        ipaddress.ip_address(ind)
        return 2, "IP address (easy to change)"
    except ValueError:
        pass
    if re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}", ind.lower()):
        return 3, "domain name (simple to change)"
    if ind.startswith(("registry:", "file:", "useragent:")):
        return 4, "network or host artefact (annoying to change)"
    if ind.startswith("tool:"):
        return 5, "tool (challenging to replace)"
    return 6, "behaviour, a TTP (tough: they must change how they work)"

for ind in ["44d88612fea8a8f36de82e1278abb02f", "203.0.113.50", "login-update.example",
            "useragent:Mozilla/4.0 (compatible)", "tool:remote admin kit", "sign in, then new mail forwarding rule"]:
    n, what = level(ind)
    print(f"level {n}  {what:55s} {ind}")
