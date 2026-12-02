# 2.2 Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people
# Example "rules" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# After a stolen password, look for inbox rules that forward or hide mail (made up rules)
rules = [("asha", "Move newsletters", "move to Newsletters", None),
         ("chen", ".", "forward", "chen.backup@freemail.example"),
         ("chen", "x", "move to RSS Feeds, mark as read", None),
         ("dev", "Boss mail", "forward", "dev.phone@ourco.example")]
for user, name, action, target in rules:
    flags = []
    if target and not target.endswith("@ourco.example"):
        flags.append("forwards outside the company")
    if "RSS" in action or "delete" in action:
        flags.append("hides mail where nobody looks")
    if len(name) <= 1:
        flags.append("one character name")
    print(f"{user:5} rule {name!r:20}", " + ".join(flags) if flags else "looks normal")
