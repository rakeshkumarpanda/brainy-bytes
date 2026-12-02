# 2.3 CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors
# Example "samesite" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# When does the browser attach a cookie? A simplified model of the SameSite rules
def sends_cookie(samesite, cross_site, method, top_level_navigation):
    if not cross_site:
        return True
    if samesite == "Strict":
        return False
    if samesite == "Lax":
        return method == "GET" and top_level_navigation   # only safe top level link clicks
    return True                                           # None (must also be Secure)

cases = [("None", True, "POST", False), ("Lax", True, "POST", False), ("Lax", True, "GET", True),
         ("Strict", True, "GET", True), ("Lax", False, "POST", False)]
print(f"{'SameSite':8} {'cross':6} {'method':6} {'top nav':7} -> cookie sent?")
for c in cases:
    print(f"{c[0]:8} {str(c[1]):6} {c[2]:6} {str(c[3]):7} -> {sends_cookie(*c)}")
