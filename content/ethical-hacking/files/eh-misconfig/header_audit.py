# 1.2 Security misconfiguration and secure headers (OWASP A02:2025)
# Example "header_audit" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check one response's headers against a simple hardening list
headers = {
    "Server": "nginx/1.18.0",
    "Strict-Transport-Security": "max-age=86400",
    "X-Content-Type-Options": "nosniff",
    "Set-Cookie": "session=ab12; Path=/; HttpOnly",
}

def audit(h):
    found = []
    hsts = h.get("Strict-Transport-Security", "")
    if "max-age=" not in hsts:
        found.append("add Strict-Transport-Security")
    elif int(hsts.split("max-age=")[1].split(";")[0]) < 31536000:
        found.append("HSTS max-age should be at least 31536000")
    for need in ("Content-Security-Policy", "Referrer-Policy"):
        if need not in h:
            found.append("add " + need)
    if h.get("X-Content-Type-Options", "").lower() != "nosniff":
        found.append("add X-Content-Type-Options: nosniff")
    cookie = h.get("Set-Cookie", "")
    for flag in ("Secure", "HttpOnly", "SameSite"):
        if cookie and flag.lower() not in cookie.lower():
            found.append(f"cookie needs {flag}")
    if any(ch.isdigit() for ch in h.get("Server", "")):
        found.append("hide the server version (and keep it patched)")
    return found

for item in audit(headers):
    print("-", item)
