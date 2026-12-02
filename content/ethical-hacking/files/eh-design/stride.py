# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
# Example "stride" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A tiny STRIDE threat model for a money transfer feature: list each threat and the design answer
STRIDE = {
    "Spoofing":               ("Someone pretends to be the account owner", "MFA, step up check before transfers"),
    "Tampering":              ("The amount is changed on the way", "Server decides the amount from its own records, TLS"),
    "Repudiation":            ("Owner says they never sent it", "Signed audit log with who, what, when"),
    "Information disclosure": ("Other people's balances leak", "Owner check on every account id"),
    "Denial of service":      ("Endless transfer requests", "Rate limits, queue limits"),
    "Elevation of privilege": ("A customer reaches admin functions", "Deny by default, role checks on the server"),
}
for letter, (threat, answer) in STRIDE.items():
    print(f"{letter[0]}  {letter:23} threat: {threat}")
    print(f"   {'':23} design: {answer}")
