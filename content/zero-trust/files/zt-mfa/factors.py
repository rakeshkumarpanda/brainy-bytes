# 1.2 MFA and one time codes: factors, TOTP, push fatigue and assurance levels
# Example "factors" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Count factor TYPES, not factors: two passwords are still one type
KIND = {"password": "know", "PIN": "know", "security question": "know",
        "phone app code": "have", "security key": "have", "SMS code": "have",
        "fingerprint": "are", "face": "are"}

def is_mfa(used):
    kinds = {KIND[f] for f in used}
    return len(kinds) >= 2, sorted(kinds)

for used in [["password"], ["password", "PIN"], ["password", "phone app code"], ["security key", "fingerprint"]]:
    ok, kinds = is_mfa(used)
    print(f"{' + '.join(used):28} kinds={kinds} -> {'MFA' if ok else 'not MFA'}")
