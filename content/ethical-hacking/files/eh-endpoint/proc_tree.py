# 2.2 Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers
# Example "proc_tree" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Rebuild a process tree from Sysmon event 1 records and flag odd parent and child pairs (made up events)
events = [  # (process id, parent id, image)
    (100, 4, "explorer.exe"), (210, 100, "OUTLOOK.EXE"), (322, 210, "WINWORD.EXE"),
    (415, 322, "powershell.exe"), (520, 100, "chrome.exe"), (611, 100, "WINWORD.EXE")]
ODD = {("WINWORD.EXE", "powershell.exe"), ("EXCEL.EXE", "cmd.exe"), ("OUTLOOK.EXE", "mshta.exe")}
name = {pid: img for pid, _, img in events}
children = {}
for pid, ppid, img in events:
    children.setdefault(ppid, []).append(pid)

def show(pid, depth):
    img = name[pid]
    parent = next((name.get(pp) for p, pp, _ in events if p == pid), None)
    flag = "   <- unusual: Office started a script engine" if (parent, img) in ODD else ""
    print("    " * depth + img + flag)
    for ch in children.get(pid, []):
        show(ch, depth + 1)

show(100, 0)
