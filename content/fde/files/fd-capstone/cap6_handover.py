# 6.7 Capstone: a full simulated engagement
# Example "cap6_handover" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Capstone step 6 of 6: is it ready to hand over, and what goes back to the product team?
from datetime import date

today = date(2026, 6, 26)
handover = {
    "runbook": "docs/runbook.md",
    "service owner": "Mei (claims IT)",
    "prompt and eval owner": "Mei (claims IT)",
    "on call rota": "claims IT, 3 people",
    "restore drill": date(2026, 6, 19),
    "credentials rotated at exit": False,
    "eval suite runs weekly": True,
}
problems = []
for item, value in handover.items():
    if value in ("", None, False):
        problems.append(f"{item}: not done")
if (today - handover["restore drill"]).days > 30:
    problems.append("restore drill: older than 30 days")
print("READY TO HAND OVER" if not problems else "NOT READY:")
for p in problems:
    print("  -", p)

report = f"""Field report, {today}
Customer: Brightfield Mutual (made up). Use case: claims inbox triage.
Evidence: time to first read fell from about 9 days to 1 in an 8 week pilot.
Pattern: third customer this year that needed a shared inbox connector built by hand.
Ask: a product connector for shared inboxes, with group based permissions.
Not a promise to the customer: the roadmap decision sits with the product team."""
print(report)
