# 2.1 Mobile app defence: MASVS, secrets, safe storage, network security and testing
# Example "manifest" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Review Android manifest settings that often cause trouble (made up app)
manifest = {"debuggable": True, "allowBackup": True, "usesCleartextTraffic": True,
            "components": [("MainActivity", True, None), ("PaymentActivity", True, None),
                           ("SyncService", False, None), ("ShareReceiver", True, "com.shop.permission.SHARE")]}
if manifest["debuggable"]: print("debuggable=true: never ship a debug build to the store")
if manifest["allowBackup"]: print("allowBackup=true: exclude tokens and private files from backups")
if manifest["usesCleartextTraffic"]: print("cleartext traffic allowed: remove it, use HTTPS only")
for name, exported, permission in manifest["components"]:
    if exported and name != "MainActivity" and not permission:
        print(f"{name}: exported with no permission, other apps can start it")
