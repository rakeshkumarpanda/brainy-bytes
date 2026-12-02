# 2.1 Mobile app defence: MASVS, secrets, safe storage, network security and testing
# Example "perms" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Ask only for permissions the app really uses (made up app)
requested = ["CAMERA", "ACCESS_FINE_LOCATION", "READ_CONTACTS", "POST_NOTIFICATIONS", "READ_SMS"]
used_by_features = {"CAMERA": "scan cheque", "POST_NOTIFICATIONS": "payment alerts"}
for p in requested:
    if p in used_by_features:
        print(f"{p:22} keep, used for {used_by_features[p]}")
    else:
        print(f"{p:22} REMOVE, no feature uses it")
