# 2.1 Mobile app defence: MASVS, secrets, safe storage, network security and testing
# Example "storage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Pick the right place for each kind of data (made up items)
items = [("sign in refresh token", "secret"), ("theme colour", "public"), ("cached account statement", "personal"),
         ("encryption key for the local database", "key"), ("crash log", "public")]
PLACE = {"secret": "Keystore or Keychain, or encrypted with a key held there",
         "key": "generated inside Keystore or Keychain, never written to a file",
         "personal": "app private storage, encrypted, excluded from backup, deleted on sign out",
         "public": "normal app private storage is fine"}
for item, kind in items:
    print(f"{item:38} -> {PLACE[kind]}")
