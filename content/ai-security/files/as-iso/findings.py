# 1.3 ISO/IEC 42001 and the AI standards family
# Example "findings" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Audit findings: majors block certification until fixed, minors need a plan
findings = [("No internal audit of the AI management system", "major"),
            ("Two impact assessments missing sign off", "minor"),
            ("Training records incomplete for 3 staff", "minor")]
majors = [f for f, level in findings if level == "major"]
print("major findings:", len(majors))
print("certificate can be issued:", not majors)
