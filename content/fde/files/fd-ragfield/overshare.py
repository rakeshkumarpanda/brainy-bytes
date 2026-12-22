# 3.6 RAG on the customer’s messy documents
# Example "overshare" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# An oversharing check to run before launch: which documents in the index are open to very broad groups
# and look sensitive? The owner reviews the list and fixes the permission in the SOURCE system.
BROAD = {"everyone", "all-staff", "everyone-except-external"}
SENSITIVE = {"salary": "pay data", "passport": "identity document", "diagnosis": "health data",
             "password": "credential", "acquisition": "deal under NDA"}

index = [  # (path, groups from the source ACL, first words of the text)
    ("hr/pay-bands-2026.xlsx", {"everyone-except-external"}, "salary bands by grade"),
    ("it/vpn-howto.md", {"all-staff"}, "install the vpn client"),
    ("legal/project-blue.docx", {"legal", "execs"}, "acquisition terms draft"),
    ("ops/shared-logins.txt", {"everyone"}, "password for the shared printer account"),
    ("hr/sick-notes/2025.pdf", {"hr-team"}, "diagnosis and fit note scans"),
]

findings = []
for path, groups, text in index:
    broad = groups & BROAD
    hits = [label for word, label in SENSITIVE.items() if word in text]
    if broad and hits:
        findings.append((path, sorted(broad)[0], hits[0]))

print(f"checked {len(index)} documents, {len(findings)} need the owner before launch")
for path, group, why in findings:
    print(f"  FIX IN SOURCE  {path:26s} open to {group:26s} looks like {why}")
print("decision: launch only after every finding is fixed or signed off by the data owner")
