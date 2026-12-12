# 3.1 Sessions after sign in: cookies, timeouts, token theft and device binding
# Example "cookie" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Build a safe session cookie header, then check one that is missing protections
GOOD = {"HttpOnly", "Secure", "SameSite=Lax", "Path=/"}

def make(name, value, max_age):
    parts = [f"{name}={value}", "Path=/", f"Max-Age={max_age}", "HttpOnly", "Secure", "SameSite=Lax"]
    return "; ".join(parts)

def missing(header):
    have = {p.strip() for p in header.split(";")[1:]}
    have = {h for h in have if not h.startswith("Max-Age")}
    return sorted(GOOD - have)

safe = make("__Host-sid", "k3Jv9...", 3600)
weak = "sid=k3Jv9...; Path=/"
print("Set-Cookie:", safe)
print("safe is missing:", missing(safe))
print("weak is missing:", missing(weak))
print("__Host- prefix ok:", safe.startswith("__Host-") and "Secure" in safe and "Path=/" in safe and "Domain" not in safe)
