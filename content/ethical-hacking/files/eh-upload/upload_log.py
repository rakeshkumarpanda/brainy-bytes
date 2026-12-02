# 2.4 Safe file uploads: allow lists, magic bytes, storage, scanning and serving
# Example "upload_log" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Watch upload refusals per account (made up log)
from collections import Counter

log = [  # (account, file_ext, result, reason)
    ("u17", "jpg", "ok", ""), ("u22", "jpg", "refused", "content mismatch"),
    ("u22", "png", "refused", "content mismatch"), ("u22", "php", "refused", "extension"),
    ("u22", "jpg", "refused", "content mismatch"), ("u31", "pdf", "refused", "too large"),
    ("u17", "pdf", "ok", ""), ("u45", "pdf", "refused", "scan: EICAR test file"),
]
refused = Counter(acct for acct, _, result, _ in log if result == "refused")
for acct, n in refused.items():
    reasons = sorted({r for a, _, res, r in log if a == acct and res == "refused"})
    flag = "-> review this account" if n >= 3 else ""
    print(f"{acct}: {n} refused ({', '.join(reasons)}) {flag}")
