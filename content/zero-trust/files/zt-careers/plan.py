# 2.2 Careers in identity and zero trust: roles, certificates and proof
# Example "plan" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A 12 week study plan for a first identity job, 6 hours a week
topics = [("Directory, groups, MFA basics", 2), ("SSO with SAML and OIDC", 3),
          ("OAuth flows and tokens", 2), ("Conditional access and devices", 2),
          ("Cloud IAM: AWS, Azure, GCP", 2), ("Lab project and write up", 1)]
week = 1
for name, weeks in topics:
    end = week + weeks - 1
    print(f"weeks {week:2}-{end:2}  {weeks * 6:2} h  {name}")
    week = end + 1
print("total hours:", sum(w for _, w in topics) * 6)
