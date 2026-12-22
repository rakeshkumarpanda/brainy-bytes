# 2.5 Scope, estimates and the statement of work
# Example "sowgen" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Generate the skeleton of a statement of work in Markdown from structured data (kept in sow.yaml in the repo;
# the standard library has no YAML reader, so the same data is written here as a Python dict)
sow = {
    "title": "Claims form reader, phase 1",
    "outcome": "Claims paid in 6 days instead of 9 within 3 months of go live",
    "in_scope": ["Read scanned claim forms (14 fields)", "Policy status lookup", "Review screen for handlers"],
    "out_of_scope": ["Fraud scoring", "Motor policies", "Changes to the payment batch"],
    "milestones": [("M1 working skeleton on test data", 3, 20), ("M2 accuracy on the agreed test set", 6, 40),
                   ("M3 live for 12 handlers", 9, 40)],
    "customer": ["Read replica access by week 1", "4 hours a week of a senior handler", "Test set of 400 forms by week 3"],
}

lines = [f"# Statement of work: {sow['title']}", "", f"**Outcome:** {sow['outcome']}", "", "## In scope"]
lines += [f"- {x}" for x in sow["in_scope"]]
lines += ["", "## Out of scope"] + [f"- {x}" for x in sow["out_of_scope"]]
lines += ["", "## Milestones", "| Milestone | Week | Share of fee |", "|---|---|---|"]
lines += [f"| {m} | {w} | {pct}% |" for m, w, pct in sow["milestones"]]
lines += ["", "## Customer obligations"] + [f"- {x}" for x in sow["customer"]]
lines += ["", "A late customer obligation moves every later date by the same number of days."]
assert sum(m[2] for m in sow["milestones"]) == 100, "milestone shares must add up to 100"
print("\n".join(lines))
