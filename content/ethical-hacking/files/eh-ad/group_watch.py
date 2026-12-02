# 2.1 Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery
# Example "group_watch" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Compare privileged group members today with yesterday, a simple but very useful daily check (made up data)
yesterday = {"Domain Admins": {"da_asha", "da_kiran"}, "Enterprise Admins": {"da_asha"}, "Backup Operators": {"svc_backup"}}
today = {"Domain Admins": {"da_asha", "da_kiran", "temp_vendor"}, "Enterprise Admins": {"da_asha"}, "Backup Operators": set()}
for group in yesterday:
    added, removed = today[group] - yesterday[group], yesterday[group] - today[group]
    for m in sorted(added):
        print(f"ALERT {group}: {m} added -> check the change ticket now")
    for m in sorted(removed):
        print(f"note  {group}: {m} removed")
print("Ideally Domain Admins is empty most of the time, with rights granted just in time.")
