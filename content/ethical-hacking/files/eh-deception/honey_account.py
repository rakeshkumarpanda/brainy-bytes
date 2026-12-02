# 1.4 Deception: honeypots, honeytokens and honey accounts that catch intruders early
# Example "honey_account" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A honey account in Active Directory: attractive name, never used, so any event about it is an alert (made up events)
HONEY = {"svc_sql_admin_old"}
events = [("4624", "asha", "PC-12"), ("4768", "svc_sql_admin_old", "PC-31"), ("4625", "ravi", "PC-07"),
          ("4769", "svc_sql_admin_old", "PC-31"), ("4624", "it_meena", "SRV07")]
NAMES = {"4624": "sign in", "4625": "failed sign in", "4768": "Kerberos ticket requested", "4769": "service ticket requested"}
for eid, acct, host in events:
    if acct in HONEY:
        print(f"ALERT {eid} {NAMES[eid]} for honey account {acct} from {host} -> investigate {host} now")
print("Normal work never touches this account, so false alarms are very rare.")
