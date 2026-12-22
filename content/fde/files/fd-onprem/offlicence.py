# 5.3 On-prem, private cloud and air-gapped deployments
# Example "offlicence" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# An offline licence file: signed by the vendor, checked on site with no phone home, and it never stops a live site
# without warning. Real products sign with a public key scheme (the site holds only the public key). HMAC stands in.
import hmac, hashlib, json

VENDOR_KEY = b"made-up-signing-key"

def sign(body):
    raw = json.dumps(body, sort_keys=True).encode()
    return hmac.new(VENDOR_KEY, raw, hashlib.sha256).hexdigest()

def state(lic, today, warn_days=30, grace_days=30):
    if not hmac.compare_digest(sign(lic["body"]), lic["sig"]):
        return "invalid: keep running on the last valid licence and alert the admin"
    left = lic["body"]["expires_day"] - today
    if left > warn_days:
        return f"ok, {left} days left"
    if left > 0:
        return f"warn: banner for admins, {left} days left, send the renewal file"
    if left > -grace_days:
        return f"grace: everything still works, {grace_days + left} grace days left"
    return "expired: read only, no new jobs, existing data stays readable"

body = {"customer": "a made up agency", "features": ["chat", "search"], "expires_day": 400}
lic = {"body": body, "sig": sign(body)}
for today in (300, 380, 410, 440):
    print(f"day {today}: {state(lic, today)}")

tampered = {"body": dict(body, expires_day=9999), "sig": lic["sig"]}
print("edited file:", state(tampered, 300))
