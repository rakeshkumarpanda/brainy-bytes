# 1.1 Purple team exercises: plan, run harmless tests, measure and improve
# Example "heat" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A tiny text heat map of detection by ATT&CK tactic (made up counts: detected / tested)
tactics = [("Initial Access", 2, 4), ("Execution", 5, 6), ("Persistence", 1, 5), ("Privilege Escalation", 2, 4),
           ("Credential Access", 3, 5), ("Lateral Movement", 1, 3), ("Exfiltration", 1, 2), ("Impact", 2, 2)]
for name, found, tested in tactics:
    share = found / tested
    bar = "#" * round(share * 10) + "." * (10 - round(share * 10))
    print(f"{name:21} {bar} {found}/{tested}")
