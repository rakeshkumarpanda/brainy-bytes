# 1.3 Software supply chain defence: SBOMs, lockfiles, signing and SLSA (OWASP A03:2025)
# Example "sbom_match" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Match a software bill of materials (SBOM) against advisories (all names and versions made up)
sbom = {"web-framework": "4.2.0", "tiny-logger": "2.14.1", "date-helper": "3.3.1", "http-client": "5.0.2"}
advisories = [
    {"id": "ADV-1", "pkg": "tiny-logger", "bad_from": "2.0.0", "fixed": "2.17.1", "sev": "critical"},
    {"id": "ADV-2", "pkg": "date-helper", "bad_from": "1.0.0", "fixed": "3.0.0", "sev": "low"},
    {"id": "ADV-3", "pkg": "http-client", "bad_from": "5.0.0", "fixed": "5.0.3", "sev": "high"},
]

def v(s):
    return tuple(int(x) for x in s.split("."))

for a in advisories:
    have = sbom.get(a["pkg"])
    if have and v(a["bad_from"]) <= v(have) < v(a["fixed"]):
        print(f'{a["sev"]:8s} {a["id"]}: {a["pkg"]} {have} is affected, upgrade to {a["fixed"]} or later')
    elif have:
        print(f'ok       {a["id"]}: {a["pkg"]} {have} is not affected')
