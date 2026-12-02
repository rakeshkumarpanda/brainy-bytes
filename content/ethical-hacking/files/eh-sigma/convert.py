# 1.2 Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain
# Example "convert" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# What a Sigma converter does: turn one rule into each SIEM's own query language (simplified)
selection = {"ParentImage|endswith": ["\\WINWORD.EXE", "\\EXCEL.EXE"], "Image|endswith": ["\\powershell.exe", "\\cmd.exe"]}

def splunk(sel):
    parts = []
    for key, vals in sel.items():
        field = key.split("|")[0]
        parts.append("(" + " OR ".join(f'{field}="*{v}"' for v in vals) + ")")
    return " ".join(parts)

def kql(sel):
    parts = []
    for key, vals in sel.items():
        field = key.split("|")[0]
        parts.append("(" + " or ".join(f'{field} endswith @"{v}"' for v in vals) + ")")
    return "DeviceProcessEvents | where " + " and ".join(parts)

print("Splunk:", splunk(selection))
print("KQL:   ", kql(selection))
print("Real tools: sigma convert -t splunk -p sysmon rule.yml (pySigma does the field mapping for you)")
