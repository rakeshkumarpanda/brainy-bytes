# 4.3 Passing the customer’s security review
# Example "logscrub" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Scrub secrets and personal data before a line reaches a log, a trace or a prompt.
import re

PATTERNS = [
    ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("bearer", re.compile(r"(?i)bearer\s+[a-z0-9._~+/=-]{12,}")),
    ("password", re.compile(r"(?i)(password|passwd|pwd)=\S+")),
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
]

def scrub(line):
    found = []
    for name, rx in PATTERNS:
        if rx.search(line):
            found.append(name)
            line = rx.sub(f"[{name.upper()} REMOVED]", line)
    return line, found

lines = [
    "calling claims API with Authorization: Bearer eyJhbGciOiJSUzI1NiJ9.example",
    "boto3 client created with key AKIAIOSFODNN7EXAMPLE",
    "retry for priya@bank.example after timeout",
    "db connect host=10.20.4.15 user=svc_claims password=Example123",
]
for raw in lines:
    clean, found = scrub(raw)
    print(clean, "   removed:", ", ".join(found) or "nothing")
