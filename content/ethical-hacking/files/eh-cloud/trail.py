# 1.1 Cloud defence: shared responsibility, IAM, storage, logging and posture
# Example "trail" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Read cloud audit events and raise the ones a SOC must look at (made up events, CloudTrail style)
events = [("asha", "ConsoleLogin", {"mfa": True}), ("root", "ConsoleLogin", {"mfa": False}),
          ("ci-bot", "PutObject", {}), ("old-admin", "StopLogging", {}),
          ("old-admin", "CreateAccessKey", {"for": "ben"}), ("ben", "PutBucketPolicy", {"public": True})]
for who, what, extra in events:
    alert = ""
    if who == "root": alert = "root account used"
    if what == "ConsoleLogin" and not extra.get("mfa"): alert += " without MFA"
    if what == "StopLogging": alert = "audit logging turned off"
    if what == "CreateAccessKey" and extra.get("for") != who: alert = "key created for another user"
    if what == "PutBucketPolicy" and extra.get("public"): alert = "bucket made public"
    print(f"{who:9} {what:16}", "ALERT: " + alert.strip() if alert else "")
