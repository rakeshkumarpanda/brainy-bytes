# 2.1 Mobile app defence: MASVS, secrets, safe storage, network security and testing
# Example "pinning" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Public key pinning with a backup pin, so certificate renewal does not break the app (made up hashes)
PINS = {"sha256/AAAAcurrentKEYhash=", "sha256/BBBBbackupKEYhash="}
servers = [("today", "sha256/AAAAcurrentKEYhash="), ("after planned key rotation", "sha256/BBBBbackupKEYhash="),
           ("network with a fake certificate", "sha256/ZZZZunknownKEYhash=")]
for when, presented in servers:
    print(f"{when:32}", "connect" if presented in PINS else "REFUSE: key not pinned")
print("Always ship at least two pins, and plan rotations, or a renewal can lock every user out.")
