# 2.2 Security metrics and reporting: good measures, risk in money and board reports
# Example "ale" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Annualised loss expectancy: ALE = SLE x ARO. Is a control worth it? (made up numbers)
sle = 400_000          # single loss expectancy: cost of one ransomware incident at this company
aro_before = 0.20      # annual rate of occurrence: about once in 5 years
aro_after = 0.05       # with offline backups and EDR: about once in 20 years
control_cost = 30_000  # per year
ale_before, ale_after = sle * aro_before, sle * aro_after
print(f"ALE before: {ale_before:,.0f}   ALE after: {ale_after:,.0f}")
print(f"risk reduced by {ale_before - ale_after:,.0f} a year for a cost of {control_cost:,}")
print("worth it" if ale_before - ale_after > control_cost else "not worth it on these numbers")
