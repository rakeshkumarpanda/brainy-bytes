# 2.2 Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people
# Example "scope" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Who needs what? Combine the mail log with proxy logs for visits to the fake site (made up users)
recipients = ["asha", "ben", "chen", "dev", "eli", "fay"]
proxy = [("ben", "GET"), ("chen", "GET"), ("chen", "POST"), ("fay", "GET")]   # requests to 0urco.example

clicked = sorted({user for user, method in proxy})
entered = sorted({user for user, method in proxy if method == "POST"})
print("received:", len(recipients), "people -> pull the email from every inbox")
print("clicked:", ", ".join(clicked), "-> check their devices with EDR")
print("sent a form:", ", ".join(entered), "-> reset password, revoke sessions, check MFA methods and inbox rules")
print("did not click:", ", ".join(u for u in recipients if u not in clicked), "-> thank them, no action")
