# 1.3 Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections
# Example "odd_hours" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Built in admin tools run outside working hours or by unusual accounts (made up process events)
ADMIN_TOOLS = {"wmic.exe", "ntdsutil.exe", "netsh.exe", "psexec.exe"}
events = [("09:15", "it_ravi", "DC01", "netsh.exe"), ("03:02", "svc_backup", "DC01", "ntdsutil.exe"),
          ("14:40", "it_meena", "SRV07", "wmic.exe"), ("03:05", "svc_backup", "DC01", "netsh.exe"),
          ("11:00", "asha", "PC-12", "chrome.exe")]
for t, user, host, image in events:
    if image in ADMIN_TOOLS:
        hour = int(t[:2])
        odd = hour < 7 or hour >= 20
        svc = user.startswith("svc_")
        why = ", ".join(w for w, on in (("outside hours", odd), ("service account", svc)) if on)
        print(f"{t} {user:10} {host:6} {image:13} {'REVIEW: ' + why if why else 'normal'}")
