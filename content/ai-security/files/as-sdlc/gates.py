# 2.2 The secure AI lifecycle: from design to retirement
# Example "gates" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Security gates in an AI pipeline: each stage lists the checks that must pass before the next stage
pipeline = [
    ("design", {"threat model": True, "abuse cases": True}),
    ("data", {"source verified": True, "personal data scan": False}),
    ("build", {"pinned dependencies": True, "safe model format": True}),
    ("test", {"security test suite": True, "evaluation gate": True}),
    ("deploy", {"auth on endpoint": True, "rate limits": True, "logging": True}),
]
for stage, checks in pipeline:
    failed = [c for c, ok in checks.items() if not ok]
    print(stage.ljust(7), "PASS" if not failed else "BLOCKED by " + ", ".join(failed))
    if failed:
        break
