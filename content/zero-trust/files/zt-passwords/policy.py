# 1.1 Passwords done right: NIST SP 800-63B-4, safe storage and leak checks
# Example "policy" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A password check that follows NIST SP 800-63B-4
BLOCKLIST = {"password123456", "qwertyuiopasdf", "iloveyou123456", "123456789012345"}

def check(pw, part_of_mfa=False):
    need = 8 if part_of_mfa else 15
    if len(pw) < need:
        return f"too short: at least {need} characters"
    if len(pw) > 64:
        return "fine (we accept up to 64 or more)"
    if pw.lower() in BLOCKLIST:
        return "on the blocklist of common or leaked passwords"
    return "fine"

for pw, mfa in [("Tr0ub4dor&3", False), ("Tr0ub4dor&3", True), ("password123456", False),
                ("correct horse battery staple", False)]:
    print(f"{pw:30} mfa={mfa!s:5} -> {check(pw, mfa)}")
