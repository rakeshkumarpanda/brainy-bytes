# 3.4 The customer AI app skeleton
# Example "pseudo" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Reversible pseudonymisation: swap personal data for tokens before the model,
# keep the map inside the customer's boundary, and put the real values back after.
import re

PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "PHONE": re.compile(r"\+?\d[\d ]{8,}\d"),
    "POLICY": re.compile(r"\bPOL-\d{6}\b"),
}

def pseudonymise(text):
    vault, counts = {}, {}
    for kind, pat in PATTERNS.items():
        for value in dict.fromkeys(pat.findall(text)):      # each distinct value once
            counts[kind] = counts.get(kind, 0) + 1
            token = f"[{kind}_{counts[kind]}]"
            vault[token] = value
            text = text.replace(value, token)
    return text, vault

def restore(text, vault):
    for token, value in vault.items():
        text = text.replace(token, value)
    return text

msg = ("Hi, this is Maria Lopez, policy POL-123456. Email maria.l@example.com "
       "or call +44 20 7946 0000. My neighbour Tom at 4 Elm Road saw the crash.")
safe, vault = pseudonymise(msg)
print("to the model:", safe)
reply = "Thanks, we will email [EMAIL_1] about [POLICY_1] today."
print("to the user: ", restore(reply, vault))
print("missed by the patterns:", [w for w in ["Maria Lopez", "Tom", "4 Elm Road"] if w in safe])
