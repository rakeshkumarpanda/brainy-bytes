# 1.1 Cloud defence: shared responsibility, IAM, storage, logging and posture
# Example "keys" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Long lived access keys are a favourite target. Flag old and unused ones (made up keys, ages in days)
keys = [("ci-bot", 400, 1), ("asha", 35, 2), ("old-report", 210, 160), ("ben", 95, 0)]
for user, age, unused in keys:
    if unused > 45:
        action = "DISABLE: unused for " + str(unused) + " days"
    elif age > 90:
        action = "ROTATE: " + str(age) + " days old"
    else:
        action = "ok"
    print(f"{user:11} {action}")
print("Better still: replace keys with roles and short lived credentials, for example OIDC from your CI system.")
