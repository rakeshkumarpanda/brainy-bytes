# 1.3 Security and access control
# Example "redact" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Redact personal data before it is chunked, embedded and logged
import re

text = "Ticket 4471: Priya (priya.k@example.com, +91 98765 43210) asked about refund for card ending 4242."
rules = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]"),
    (r"\+?\d[\d ]{8,}\d", "[phone]"),
    (r"card ending \d{4}", "card ending [last4]"),
]
for pattern, label in rules:
    text = re.sub(pattern, label, text)
print(text)
