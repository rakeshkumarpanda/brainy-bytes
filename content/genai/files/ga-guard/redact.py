# 1.2 Guardrails and LLM security
# Example "redact" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Remove personal data before text goes to a model or a log
import re

PATTERNS = [
    ("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.]+"),
    ("PHONE", r"(?:\+91[ -]?)?[6-9]\d{9}\b"),
    ("AADHAAR", r"\b\d{4} \d{4} \d{4}\b"),
]

def redact(text):
    for label, pat in PATTERNS:
        text = re.sub(pat, f"[{label}]", text)
    return text

msg = "Call me on +91 9876543210 or mail asha.k@example.in. My Aadhaar is 1234 5678 9012."
print(redact(msg))
