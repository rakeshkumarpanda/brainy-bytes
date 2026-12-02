# 2.2 DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains
# Example "dmarc" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Parse a DMARC record and decide what a receiver does when a message fails (made up record)
def parse(record):
    return dict(part.strip().split("=", 1) for part in record.split(";") if "=" in part)

rec = parse("v=DMARC1; p=quarantine; pct=100; rua=mailto:dmarc-reports@shop.example; adkim=s; aspf=r")
print("policy:", rec["p"], "| reports to:", rec["rua"], "| DKIM alignment:", "strict" if rec.get("adkim") == "s" else "relaxed")

def outcome(spf_aligned, dkim_aligned, policy):
    if spf_aligned or dkim_aligned:
        return "DMARC pass -> deliver"
    return {"none": "fail -> deliver, report only", "quarantine": "fail -> spam folder", "reject": "fail -> refuse"}[policy]

for s, d in [(True, True), (False, True), (False, False)]:
    print(f"spf aligned={s!s:5} dkim aligned={d!s:5} -> {outcome(s, d, rec['p'])}")
