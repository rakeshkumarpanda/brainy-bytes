# 2.2 IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring
# Example "passwords" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Mirai spread by trying a short list of factory passwords. Check your own devices against such a list (made up data)
FACTORY_DEFAULTS = {("admin", "admin"), ("root", "12345"), ("admin", "password"), ("user", "user")}
fleet = [("cam-01", "admin", "admin"), ("cam-02", "admin", "Q7!lake-river-19"), ("dvr-01", "root", "12345")]
weak = [d for d, u, p in fleet if (u, p) in FACTORY_DEFAULTS]
print("devices still on factory passwords:", ", ".join(weak) if weak else "none")
print(f"{len(weak)} of {len(fleet)} need a unique password today")
