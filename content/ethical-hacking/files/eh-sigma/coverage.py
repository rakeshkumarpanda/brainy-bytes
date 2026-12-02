# 1.2 Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain
# Example "coverage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Which ATT&CK techniques have at least one tested rule? (made up rule list)
priority = {"T1566.001": "Phishing attachment", "T1059.001": "PowerShell", "T1003.001": "LSASS memory",
            "T1021.001": "Remote desktop", "T1486": "Data encrypted for impact", "T1078": "Valid accounts",
            "T1053.005": "Scheduled task", "T1070.001": "Clear event logs"}
rules = [("office_child_script", "T1566.001", True), ("ps_encoded", "T1059.001", True), ("lsass_access", "T1003.001", False),
         ("log_cleared", "T1070.001", True), ("mass_rename", "T1486", True)]
tested = {tech for _, tech, ok in rules if ok}
for tech, name in priority.items():
    mark = "covered" if tech in tested else "untested rule" if any(t == tech for _, t, _ in rules) else "GAP"
    print(f"{tech:10} {name:26} {mark}")
print(f"tested coverage: {len(tested)}/{len(priority)} = {len(tested) / len(priority):.0%}")
