# 2.2 Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people
# Example "headers" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Read the Authentication-Results line that your mail server adds to every message (made up messages)
msgs = [("news@bank.example", "spf=pass dkim=pass dmarc=pass"),
        ("payroll@ourco.example", "spf=fail dkim=none dmarc=fail"),
        ("payroll@0urco.example", "spf=pass dkim=pass dmarc=pass"),
        ("hr@ourco.example", "spf=softfail dkim=pass dmarc=pass")]
for sender, line in msgs:
    r = dict(part.split("=") for part in line.split())
    domain = sender.split("@")[1]
    if r["dmarc"] == "fail":
        print(f"{sender:24} DMARC failed: quarantine or reject")
    else:
        print(f"{sender:24} authenticated as {domain}, now check it is the domain you expect")
print("DMARC passes when SPF or DKIM passes with a domain matching the From address. One is enough.")
