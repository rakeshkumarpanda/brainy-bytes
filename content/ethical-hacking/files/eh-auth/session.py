# 3.1 Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)
# Example "session" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Session basics: random ids, rotation at sign in, idle and absolute timeouts (made up clock in minutes)
import secrets

SESSIONS = {}
IDLE, ABSOLUTE = 30, 8 * 60

def start(user, now):
    sid = secrets.token_urlsafe(32)                   # 256 random bits, unguessable
    SESSIONS[sid] = {"user": user, "created": now, "seen": now}
    return sid

def valid(sid, now):
    s = SESSIONS.get(sid)
    if not s:
        return False
    if now - s["seen"] > IDLE or now - s["created"] > ABSOLUTE:
        SESSIONS.pop(sid); return False
    s["seen"] = now; return True

anon = start(None, 0)
SESSIONS.pop(anon)                                    # rotate: throw away the pre sign in id
sid = start("ravi", 0)
print("old id still valid?", valid(anon, 1))
for now in [10, 35, 70]:
    print(f"minute {now:3}: session valid? {valid(sid, now)}")
