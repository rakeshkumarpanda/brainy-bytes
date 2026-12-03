# 1.3 ISO/IEC 42001 and the AI standards family
# Example "soa" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A Statement of Applicability: for each Annex A style control, is it applied, and if not, why not?
soa = [
    ("AI policy", True, ""),
    ("Roles and responsibilities", True, ""),
    ("Impact assessment of AI systems", True, ""),
    ("Data quality and provenance", True, ""),
    ("Third party and customer relationships", False, "We build no AI for customers"),
    ("Responsible use guidance for users", False, ""),
]
for control, applied, reason in soa:
    if applied:
        print("APPLIED  ", control)
    elif reason:
        print("EXCLUDED ", control, "-", reason)
    else:
        print("PROBLEM  ", control, "- excluded with no reason")
