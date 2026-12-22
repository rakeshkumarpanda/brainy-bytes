# 4.5 Getting safe access to customer data
# Example "masker" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Masking and tokenisation: the same patient gets the same token in every table, so joins still work
import hmac, hashlib

KEY = b"pilot-key-kept-in-the-customer-vault"   # a made up key. A real one lives in the customer's secrets manager

def token(value):
    mac = hmac.new(KEY, value.encode(), hashlib.sha256).hexdigest()
    return "tok_" + mac[:12]

def mask_email(email):
    user, domain = email.split("@")
    return user[0] + "***@" + domain

def generalise_dob(dob):
    return dob[:4]                                 # keep the year only

def district(postcode):
    return postcode.split()[0]                     # keep the outward part only

patients = [{"nhs_no": "900 000 0001", "email": "ana@example.com", "dob": "1990-04-12", "postcode": "AB1 2CD"},
            {"nhs_no": "900 000 0002", "email": "ben@example.com", "dob": "1966-11-30", "postcode": "AB3 9ZZ"}]
visits = [{"nhs_no": "900 000 0001", "ward": "cardiology"}, {"nhs_no": "900 000 0001", "ward": "x-ray"},
          {"nhs_no": "900 000 0002", "ward": "dermatology"}]

safe_patients = [{"pid": token(p["nhs_no"]), "email": mask_email(p["email"]), "birth_year": generalise_dob(p["dob"]),
                  "district": district(p["postcode"])} for p in patients]
safe_visits = [{"pid": token(v["nhs_no"]), "ward": v["ward"]} for v in visits]

for p in safe_patients:
    print(p)
joined = [(v["pid"], v["ward"]) for v in safe_visits if v["pid"] in {p["pid"] for p in safe_patients}]
print("visits that still join:", len(joined), "of", len(safe_visits))
print("same input, same token:", token("900 000 0001") == token("900 000 0001"))
