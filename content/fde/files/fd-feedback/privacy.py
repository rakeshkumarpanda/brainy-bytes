# 6.3 The field to product feedback loop
# Example "privacy" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Privacy safe aggregation of field notes across customers before they leave the field team
import re
from collections import defaultdict

K_MIN = 3   # only report a theme when at least 3 different customers have it

notes = [
    ("Bank", "export", "Ana (ana@bank.example) cannot export report 4411"),
    ("Retailer", "export", "Export of 12000 rows times out for user 0098"),
    ("Logistics", "export", "csv export fails, phone 555 0100 for callbacks"),
    ("Hospital", "sso", "SSO loop for nurse after reset"),
    ("Bank", "sso", "SSO loop after password change"),
    ("Insurer", "theme", "Wants a purple theme"),
]

def scrub(text):
    text = re.sub(r"^[A-Z][a-z]+ \(\S+@\S+\)", "[person]", text)   # a name followed by an email
    text = re.sub(r"\S+@\S+", "[email]", text)
    return re.sub(r"\d[\d ]{2,}\d", "[number]", text)

themes = defaultdict(lambda: {"customers": set(), "examples": []})
for cust, theme, text in notes:
    themes[theme]["customers"].add(cust)
    themes[theme]["examples"].append(scrub(text))

for theme, t in themes.items():
    n = len(t["customers"])
    if n < K_MIN:
        print(f"{theme:7s} held back: only {n} customer(s), too easy to tell who it is")
        continue
    print(f"{theme:7s} {n} customers")
    for e in t["examples"]:
        print("   ", e)
