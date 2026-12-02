# 2.2 Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers
# Example "stacking" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Stacking (least frequency analysis): a program seen on almost every laptop is probably fine, one seen on 1 is worth a look
from collections import Counter

fleet = {
    "PC-01": ["chrome.exe", "teams.exe", "onedrive.exe"], "PC-02": ["chrome.exe", "teams.exe", "onedrive.exe"],
    "PC-03": ["chrome.exe", "teams.exe", "onedrive.exe", "svch0st.exe"], "PC-04": ["chrome.exe", "teams.exe"],
    "PC-05": ["chrome.exe", "teams.exe", "onedrive.exe", "zoom.exe"]}
count = Counter(p for progs in fleet.values() for p in set(progs))
for prog, n in sorted(count.items(), key=lambda kv: kv[1]):
    hosts = [h for h, progs in fleet.items() if prog in progs]
    print(f"{prog:13} on {n} of {len(fleet)} {'-> look closer: ' + ', '.join(hosts) if n == 1 else ''}")
print("Rare is not always bad: zoom.exe may be one person's approved app. svch0st.exe, with a zero, imitates svchost.exe.")
