# 2.2 Mapping the customer’s systems and data
# Example "piiscan" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Tag columns that may hold personal data before any copy leaves the customer, by name and by sample values
import re

NAME_HINTS = ["name", "email", "phone", "dob", "birth", "address", "postcode", "iban"]
VALUE_RULES = {
    "an email": re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I),
    "a date": re.compile(r"^\d{4}-\d{2}-\d{2}$"),
}
PHONE_IN_TEXT = re.compile(r"\+?\d[\d ]{9,}")

columns = {
    "claim_id": ["C1", "C2", "C3"],
    "holder": ["Ann Example", "Bo Sample", "Cy Test"],
    "contact": ["ann@example.com", "bo@example.org", "cy@example.net"],
    "dob": ["1980-01-01", "1975-06-30", "1990-12-12"],
    "notes": ["call back on +44 20 7946 0000", "ok", "paid"],
    "amount": ["1200", "800", "950"],
}

for col, values in columns.items():
    tags = [h for h in NAME_HINTS if h in col.lower()]
    for kind, rule in VALUE_RULES.items():
        if sum(1 for v in values if rule.match(v)) * 2 > len(values):
            tags.append("values look like " + kind)
    if any(PHONE_IN_TEXT.search(v) for v in values):
        tags.append("text holds a phone number")
    print(f"{col:9s} {'SENSITIVE: ' + ', '.join(tags) if tags else 'no sign of personal data'}")
print("holder was missed: a name in values needs a list of known names or a human check")
