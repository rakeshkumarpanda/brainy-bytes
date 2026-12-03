# 2.1 Responsible AI principles: from values to checks
# Example "check" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A responsible AI checklist for a loan approval model, scored against the seven NIST characteristics
NIST = ["valid and reliable", "safe", "secure and resilient", "accountable and transparent",
        "explainable and interpretable", "privacy enhanced", "fair with harmful bias managed"]

evidence = {
    "valid and reliable": "accuracy measured on new data",
    "secure and resilient": "pen test and rate limits",
    "fair with harmful bias managed": "approval rates compared across groups",
    "explainable and interpretable": "top reasons shown to each applicant",
}
for c in NIST:
    print(("OK  " if c in evidence else "GAP ") + c + (": " + evidence[c] if c in evidence else ""))
print(f"{len(evidence)} of {len(NIST)} characteristics have evidence")
