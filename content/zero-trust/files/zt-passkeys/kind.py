def classify(flags, admin):
    up, uv, be = bool(flags & 0x01), bool(flags & 0x04), bool(flags & 0x08)
    if not (up and uv):
        return "refuse: user not verified"
    if be and admin:
        return "step up: admin needs a device bound key"
    return "allow: " + ("synced passkey" if be else "device bound passkey")

for flags, admin in [(0x1D, False), (0x1D, True), (0x05, True), (0x01, False)]:
    print(hex(flags), "admin" if admin else "user ", "->", classify(flags, admin))
