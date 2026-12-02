# 2.1 Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery
# Example "rc4_tickets" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Service tickets (event 4769) that still use old RC4 encryption point to service accounts worth fixing (made up events)
ENC = {"0x12": "AES256", "0x11": "AES128", "0x17": "RC4"}
events = [("svc_web", "0x12"), ("svc_sql", "0x17"), ("svc_sql", "0x17"), ("svc_backup", "0x12"), ("svc_print", "0x17")]
pwd_age_days = {"svc_web": 25, "svc_sql": 2190, "svc_backup": 12, "svc_print": 900}
seen = {}
for acct, enc in events:
    seen.setdefault(acct, set()).add(ENC[enc])
for acct, encs in seen.items():
    tips = []
    if "RC4" in encs:
        tips.append("allow AES only")
    if pwd_age_days[acct] > 365:
        tips.append(f"password is {pwd_age_days[acct]} days old, move to a gMSA")
    print(f"{acct:11} {sorted(encs)} {'-> ' + ', '.join(tips) if tips else 'fine'}")
