# 2.2 Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types
# Example "csp_reports" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Read CSP violation reports and decide what needs attention (made up reports)
from collections import Counter

reports = [  # (page, blocked_source, directive)
    ("/blog/42", "inline", "script-src"), ("/blog/42", "inline", "script-src"),
    ("/shop", "https://cdn.example.net/widget.js", "script-src"),
    ("/blog/42", "inline", "script-src"), ("/home", "chrome-extension", "script-src"),
    ("/blog/77", "inline", "script-src"),
]
noise = {"chrome-extension", "moz-extension"}       # browser add ons cause harmless noise
real = [r for r in reports if r[1] not in noise]
by_page = Counter((page, src) for page, src, _ in real)
for (page, src), n in by_page.most_common():
    hint = "check this page for injected markup" if src == "inline" else "a new third party script: approve or remove"
    print(f"{page:10} {src:36} x{n}  -> {hint}")
