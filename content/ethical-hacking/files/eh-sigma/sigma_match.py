# 1.2 Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain
# Example "sigma_match" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A tiny Sigma style matcher: selection and not filter, with endswith and contains modifiers (made up events)
rule = {
    "selection": {"ParentImage|endswith": ["\\WINWORD.EXE", "\\EXCEL.EXE"],
                  "Image|endswith": ["\\powershell.exe", "\\cmd.exe"]},
    "filter": {"CommandLine|contains": ["\\ApprovedAddin\\"]},
}

def field_ok(event, key, values):
    field, _, mod = key.partition("|")
    v = event.get(field, "").lower()
    tests = {"endswith": v.endswith, "contains": lambda s: s in v, "": lambda s: v == s}
    return any(tests[mod](x.lower()) for x in values)        # a list means OR

def block_ok(event, block):
    return all(field_ok(event, k, vals) for k, vals in block.items())   # keys mean AND

events = [
    {"ParentImage": "C:\\Program Files\\Office\\WINWORD.EXE", "Image": "C:\\Windows\\powershell.exe", "CommandLine": "powershell -w hidden"},
    {"ParentImage": "C:\\Program Files\\Office\\EXCEL.EXE", "Image": "C:\\Windows\\cmd.exe", "CommandLine": "cmd /c C:\\ApprovedAddin\\sync.bat"},
    {"ParentImage": "C:\\Windows\\explorer.exe", "Image": "C:\\Windows\\powershell.exe", "CommandLine": "powershell"},
]
for e in events:
    hit = block_ok(e, rule["selection"]) and not block_ok(e, rule["filter"])
    print(f"{e['ParentImage'].split(chr(92))[-1]:12} -> {e['Image'].split(chr(92))[-1]:15} {'ALERT' if hit else 'no alert'}")
