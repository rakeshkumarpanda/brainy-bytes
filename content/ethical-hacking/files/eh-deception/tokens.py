# 1.4 Deception: honeypots, honeytokens and honey accounts that catch intruders early
# Example "tokens" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Honeytokens: give every placement its own unique fake secret, so an alert also says WHERE it was found (made up)
import hashlib

places = ["finance share /Q4/passwords.xlsx", "laptop PC-12 browser bookmarks", "old wiki page 'server list'",
          "git repo infra-scripts config.yml"]
tokens = {}
for p in places:
    tok = "AKIAFAKE" + hashlib.sha256(p.encode()).hexdigest()[:12].upper()      # looks like a cloud key, works nowhere
    tokens[tok] = p
    print(f"{tok}  placed in: {p}")

seen_in_cloud_log = "AKIAFAKE" + hashlib.sha256(b"git repo infra-scripts config.yml").hexdigest()[:12].upper()
print("\nALERT: someone tried", seen_in_cloud_log)
print("It was planted in:", tokens[seen_in_cloud_log], "-> that repository has leaked or been read by an intruder")
