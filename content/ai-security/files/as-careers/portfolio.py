# 2.3 Careers in AI security and responsible AI, and revision
# Example "portfolio" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Portfolio ideas that show defensive skill, each with the evidence a hiring manager can check
projects = [
    ("Guarded RAG demo", "threat model, injection tests, logs", "sandbox with public documents"),
    ("Fairness audit notebook", "impact ratios, TPR gaps, mitigation", "public dataset"),
    ("Model card and AI BOM generator", "CI check that blocks missing sections", "own model"),
    ("EU AI Act triage tool", "tier logic with sources", "made up use cases"),
]
for name, evidence, data in projects:
    print(f"{name}: shows {evidence} (uses {data})")
