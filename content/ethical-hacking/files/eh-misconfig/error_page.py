# 1.2 Security misconfiguration and secure headers (OWASP A02:2025)
# Example "error_page" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A safe error handler: a short message and a reference for the user, full details only in the server log
import traceback, uuid

def handle(func):
    try:
        return 200, func()
    except Exception:
        ref = uuid.uuid4().hex[:8]
        server_log = f"[{ref}] " + traceback.format_exc().splitlines()[-1]
        print("server log:", server_log)            # stays on the server
        return 500, f"Something went wrong. Please quote reference {ref}."

def broken():
    return {"total": 10 / 0}

status, body = handle(broken)
print("user sees :", status, body.split("reference")[0] + "reference ********")
