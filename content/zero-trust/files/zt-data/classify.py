# 2.2 Protecting data: discovery, labels, encryption keys and watching use
# Example "classify" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A first pass at finding sensitive data: simple patterns, then a person confirms
import re

PATTERNS = {
    "email": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "card (16 digits)": r"\b(?:\d{4}[ -]?){3}\d{4}\b",
    "india PAN": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
}
doc = "Contact ana@school.example. Card 4111 1111 1111 1111 on file. PAN ABCDE1234F."

found = {name: re.findall(p, doc) for name, p in PATTERNS.items()}
for name, hits in found.items():
    print(f"{name:16} {len(hits)} found")
label = "Confidential" if found["card (16 digits)"] or found["india PAN"] else "Internal"
print("suggested label:", label)
