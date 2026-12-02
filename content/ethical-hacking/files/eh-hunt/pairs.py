# 1.3 Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections
# Example "pairs" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Long tail of parent and child process pairs across the fleet: the rarest pairs are where hunts start (made up counts)
from collections import Counter

pairs = Counter({("explorer.exe", "chrome.exe"): 41200, ("explorer.exe", "outlook.exe"): 9800,
                 ("services.exe", "svchost.exe"): 88000, ("winword.exe", "splwow64.exe"): 310,
                 ("excel.exe", "cmd.exe"): 2, ("w3wp.exe", "cmd.exe"): 1, ("svchost.exe", "taskhostw.exe"): 5200})
total = sum(pairs.values())
for (parent, child), n in sorted(pairs.items(), key=lambda kv: kv[1])[:2]:
    print(f"{parent:13} -> {child:13} {n:6} times ({n / total:.5%})  <- rare, investigate")
print("A web server process (w3wp.exe) starting cmd.exe is a well known warning sign.")
