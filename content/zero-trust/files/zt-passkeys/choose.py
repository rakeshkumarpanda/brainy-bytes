# 2.2 Passkeys: synced and device bound keys, autofill, hybrid sign in and rollout
# Example "choose" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Which sign in options should a site show this person right now?
def options(has_passkey, on_device_with_passkey, passkey_synced, needs_aal3):
    shown = []
    if has_passkey and on_device_with_passkey:
        shown.append("passkey in the autofill list")
    if has_passkey and not on_device_with_passkey:
        shown.append("use a phone nearby (QR code, hybrid)")
    if needs_aal3 and passkey_synced:
        shown.append("ask for a device bound security key")
    if not has_passkey:
        shown.append("password, then offer to create a passkey")
    return shown

people = [
    ("Ana on her own phone", (True, True, True, False)),
    ("Ana on a library PC", (True, False, True, False)),
    ("Admin with synced key", (True, True, True, True)),
    ("New user", (False, False, False, False)),
]
for name, args in people:
    print(name, "->", options(*args))
