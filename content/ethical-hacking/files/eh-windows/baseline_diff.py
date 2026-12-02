# 1.3 Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging
# Example "baseline_diff" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Compare a computer's settings with a security baseline, like Microsoft's Policy Analyzer does (made up values)
baseline = {"SMB1 protocol": "Disabled", "LLMNR": "Disabled", "PowerShell 2.0": "Removed",
            "Office macros from internet": "Blocked", "LSA protection": "Enabled", "Firewall inbound default": "Block",
            "Command line in event 4688": "Enabled"}
laptop = {"SMB1 protocol": "Enabled", "LLMNR": "Enabled", "PowerShell 2.0": "Removed",
          "Office macros from internet": "Blocked", "LSA protection": "Disabled", "Firewall inbound default": "Block",
          "Command line in event 4688": "Disabled"}
gaps = [k for k in baseline if laptop[k] != baseline[k]]
for k in baseline:
    mark = "GAP" if k in gaps else "ok "
    print(f"{mark} {k:28} laptop: {laptop[k]:9} baseline: {baseline[k]}")
print(f"{len(baseline) - len(gaps)} of {len(baseline)} match. Fix the gaps through Group Policy or Intune, not by hand.")
