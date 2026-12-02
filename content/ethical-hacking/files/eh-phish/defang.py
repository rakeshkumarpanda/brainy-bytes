# 2.2 Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people
# Example "defang" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Defang links and addresses before pasting them into a ticket or chat, so nobody clicks them by accident
iocs = ["https://0urco.example/login?next=payroll", "http://203.0.113.7/a.html", "payroll@0urco.example"]

def defang(s):
    return s.replace("http", "hxxp").replace(".", "[.]").replace("@", "[@]")

def refang(s):
    return s.replace("hxxp", "http").replace("[.]", ".").replace("[@]", "@")

for x in iocs:
    print(defang(x))
print("round trip works:", all(refang(defang(x)) == x for x in iocs))
