# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
# Example "fail_closed" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Fail closed: any error inside a security check means "no", and it is logged with context
import logging, json
logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("authz")

def ask_permission_service(user, doc):          # stands in for a network call that might fail
    if doc == 88:
        raise TimeoutError("permission service did not answer in 5 s")
    return doc in {10, 11}

def may_view(user, doc):
    try:
        return ask_permission_service(user, doc) is True     # only an explicit True allows
    except Exception as e:
        log.warning(json.dumps({"event": "authz_error", "user": user, "doc": doc, "error": type(e).__name__, "action": "deny"}))
        return False                                          # fail closed

for d in [10, 12, 88]:
    print(f"may ravi view {d}? {may_view('ravi', d)}")
