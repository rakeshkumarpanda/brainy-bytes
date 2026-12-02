# 3.1 Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)
# Example "pw_policy" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A password check in the spirit of NIST SP 800-63B-4: length and a blocklist, no silly composition rules
BLOCKLIST = {"password", "password123", "123456789012345", "qwertyuiopasdfg", "letmeinletmein1"}

def check_password(pw, has_second_factor):
    min_len = 8 if has_second_factor else 15
    if len(pw) < min_len:
        return f"too short: at least {min_len} characters"
    if len(pw) > 256:
        return "too long: this site allows up to 256 characters, well above the 64 NIST asks for"
    if pw.lower() in BLOCKLIST:
        return "refused: this password is known from breaches or is too common"
    return "ok"

for pw, mfa in [("Tr0ub4dor&3", False), ("Tr0ub4dor&3", True), ("correct horse battery staple", False),
                ("password123", True), ("qwertyuiopasdfg", False)]:
    print(f"{pw!r:32} mfa={mfa!s:5} -> {check_password(pw, mfa)}")
