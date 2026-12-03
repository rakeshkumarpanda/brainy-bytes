# 2.3 Impact assessments and the AI risk register
# Example "triggers" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Which assessments does a system need? A first screen before talking to legal and privacy teams.
def needed(system):
    out = []
    if system["personal_data"] and system["high_risk_processing"]:
        out.append("DPIA (GDPR Article 35)")
    if system["eu_high_risk"] and system["deployer_type"] in {"public body", "credit", "insurance"}:
        out.append("FRIA (AI Act Article 27)")
    if system["affects_people"]:
        out.append("AI impact assessment (ISO/IEC 42005 style)")
    return out

loan_bot = {"personal_data": True, "high_risk_processing": True, "eu_high_risk": True,
            "deployer_type": "credit", "affects_people": True}
print(needed(loan_bot))
