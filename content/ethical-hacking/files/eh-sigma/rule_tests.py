# 1.2 Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain
# Example "rule_tests" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Detection as code: every rule ships with test events that must and must not alert (made up tests)
def rule(e):
    return e["parent"].lower().endswith(("winword.exe", "excel.exe")) and e["child"].lower().endswith(("powershell.exe", "cmd.exe"))

must_alert = [{"parent": "WINWORD.EXE", "child": "powershell.exe"}, {"parent": "excel.exe", "child": "CMD.EXE"}]
must_not = [{"parent": "explorer.exe", "child": "powershell.exe"}, {"parent": "WINWORD.EXE", "child": "splwow64.exe"}]
fails = 0
for e in must_alert:
    if not rule(e):
        fails += 1
        print("FAIL should alert:", e)
for e in must_not:
    if rule(e):
        fails += 1
        print("FAIL should not alert:", e)
print(f"{len(must_alert) + len(must_not)} tests, {fails} failures -> {'ready to deploy' if fails == 0 else 'fix before deploying'}")
