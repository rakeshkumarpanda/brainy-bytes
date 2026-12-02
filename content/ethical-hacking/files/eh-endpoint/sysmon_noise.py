# 2.2 Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers
# Example "sysmon_noise" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A good Sysmon config keeps useful events and drops noise. Count what survives simple rules (made up hourly counts).
counts = {(1, "chrome.exe"): 900, (1, "powershell.exe"): 12, (3, "chrome.exe"): 5200, (3, "powershell.exe"): 4,
          (11, "onedrive.exe"): 3100, (11, "WINWORD.EXE"): 40, (22, "chrome.exe"): 8000, (22, "powershell.exe"): 6}
EXCLUDE = {(3, "chrome.exe"), (11, "onedrive.exe"), (22, "chrome.exe")}   # busy, well known, low value
before = sum(counts.values())
after = sum(n for key, n in counts.items() if key not in EXCLUDE)
print(f"events per hour before: {before}, after: {after}, kept {after / before:.1%}")
print("kept examples:", [k for k in counts if k not in EXCLUDE and k[1] == "powershell.exe"])
