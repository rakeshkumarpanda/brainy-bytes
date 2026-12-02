# 1.1 Ethics, law and authorisation: testing only what you are allowed to
# Example "roe_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A rules of engagement checklist: every box must be filled before work starts
roe = {
    "client legal name": "Example Shop Pvt Ltd",
    "who signed (name and role)": "A. Rao, Head of IT",
    "scope list attached": True,
    "out of scope list attached": True,
    "testing dates and hours": "7 to 11 Dec, 09:00 to 18:00",
    "allowed test types": "web app only, no denial of service",
    "emergency contact (24 hours)": "",
    "what to do with personal data found": "stop, record the location, do not copy",
    "how reports are sent": "encrypted, to the security team only",
}

missing = [k for k, v in roe.items() if v in ("", None, False)]
if missing:
    print("NOT READY. Fill these first:")
    for k in missing:
        print("  -", k)
else:
    print("Ready to start.")
