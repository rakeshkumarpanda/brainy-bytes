# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
# Example "good_logs" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Security logging: structured events with who, what, when, where and outcome, and secrets removed
import json, re, datetime

SECRET_KEYS = {"password", "token", "card_number", "session"}

def redact(d):
    return {k: ("[removed]" if k in SECRET_KEYS else v) for k, v in d.items()}

def clean(text):
    return re.sub(r"[\r\n]", " ", str(text))        # stop fake extra lines in the log

def security_event(event, user, ip, outcome, **extra):
    rec = {"ts": datetime.datetime(2026, 12, 2, 9, 30, tzinfo=datetime.timezone.utc).isoformat(),
           "event": event, "user": clean(user), "ip": ip, "outcome": outcome}
    rec.update(redact(extra))
    return json.dumps(rec)

print(security_event("authn_login_fail", "asha", "198.51.100.4", "fail", password="hunter2", reason="bad_password"))
print(security_event("authz_fail", "ravi\nadmin login ok", "192.0.2.20", "deny", resource="/payslips/88"))
