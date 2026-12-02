# 2.1 Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery
# Example "tier_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find sign ins that break the tier rule: an account must not sign in to a computer of a lower tier (made up events)
account_tier = {"da_asha": 0, "srv_ravi": 1, "hd_meena": 2}
host_tier = {"DC01": 0, "APP07": 1, "LAPTOP-114": 2}
signins = [("da_asha", "DC01"), ("srv_ravi", "APP07"), ("da_asha", "LAPTOP-114"), ("hd_meena", "LAPTOP-114"), ("srv_ravi", "LAPTOP-114")]
for acct, host in signins:
    a, h = account_tier[acct], host_tier[host]
    if a < h:
        print(f"VIOLATION {acct} (Tier {a}) signed in to {host} (Tier {h}) -> block with policy, reset {acct}'s password")
    else:
        print(f"ok        {acct} on {host}")
