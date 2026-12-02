# 2.3 CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors
# Example "frame_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check whether a response protects itself against being framed by other sites (clickjacking)
def frame_protection(headers):
    csp = headers.get("Content-Security-Policy", "")
    for part in csp.split(";"):
        part = part.strip()
        if part.startswith("frame-ancestors"):
            return "protected by CSP: " + part
    xfo = headers.get("X-Frame-Options", "").upper()
    if xfo in ("DENY", "SAMEORIGIN"):
        return "protected by X-Frame-Options: " + xfo
    return "NOT protected: any site can frame this page"

pages = {
    "/login":    {"Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'"},
    "/settings": {"X-Frame-Options": "SAMEORIGIN"},
    "/delete":   {"Content-Type": "text/html"},
}
for page, h in pages.items():
    print(f"{page:10} {frame_protection(h)}")
