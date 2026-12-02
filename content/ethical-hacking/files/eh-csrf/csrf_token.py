# 2.3 CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors
# Example "csrf_token" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Synchroniser token pattern: a secret random token per session, checked on every state changing request
import secrets, hmac

sessions = {}                                     # session id -> token (made up server memory)

def new_session(sid):
    sessions[sid] = secrets.token_urlsafe(32)     # 32 random bytes, unguessable
    return sessions[sid]

def check(sid, sent_token):
    real = sessions.get(sid)
    if real is None or sent_token is None:
        return False
    return hmac.compare_digest(real, sent_token)  # constant time comparison

token = new_session("asha-session")
print("token placed in Asha's form:", token[:12] + "...")
print("real form post        ->", check("asha-session", token))
print("post with no token    ->", check("asha-session", None))
print("post with a guess     ->", check("asha-session", "guess123"))
