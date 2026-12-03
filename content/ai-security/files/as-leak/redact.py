# 1.3 Data leakage and system prompts: keeping secrets secret
# Example "redact" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Redact personal data before text reaches a model, a log or a vendor
import re

RULES = [
    ("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.]+"),
    ("CARD", r"\b(?:\d{4}[ -]?){3}\d{4}\b"),
    ("PAN", r"\b[A-Z]{5}\d{4}[A-Z]\b"),          # Indian PAN card format
    ("PHONE", r"(?:\+91[ -]?)?\b[6-9]\d{9}\b"),
]

def redact(text):
    found = []
    for label, pattern in RULES:
        text, n = re.subn(pattern, f"[{label}]", text)
        if n:
            found.append(f"{label} x{n}")
    return text, found

msg = "Refund to card 4111 1111 1111 1111, PAN ABCDE1234F, mail ravi@example.in, call 9876543210."
clean, found = redact(msg)
print(clean)
print("removed:", found)
