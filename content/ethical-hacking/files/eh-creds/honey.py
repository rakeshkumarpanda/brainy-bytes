# 1.1 Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers
# Example "honey" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Honey credentials: fake accounts that no real person ever uses, so any sign in attempt is an alert (made up log)
HONEY = {"svc_backup_old", "admin_legacy"}
events = [("09:01", "asha", "success"), ("09:14", "admin_legacy", "fail"), ("09:15", "admin_legacy", "fail"),
          ("09:20", "ravi", "success"), ("10:02", "svc_backup_old", "success")]
for t, user, result in events:
    if user in HONEY:
        print(f"{t} ALERT: honey account {user} used ({result}) -> someone is trying stolen or discovered credentials")
