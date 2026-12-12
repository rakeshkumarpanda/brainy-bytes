accounts = [
    {"email": "web@grades.iam.gserviceaccount.com", "user_keys": 0, "roles": ["roles/storage.objectViewer"]},
    {"email": "123-compute@developer.gserviceaccount.com", "user_keys": 0, "roles": ["roles/editor"]},
    {"email": "etl@grades.iam.gserviceaccount.com", "user_keys": 2, "roles": ["roles/bigquery.dataEditor"]},
]
BASIC = {"roles/owner", "roles/editor", "roles/viewer"}

for a in accounts:
    issues = []
    if a["user_keys"]:
        issues.append(f"{a['user_keys']} user managed keys")
    if BASIC & set(a["roles"]):
        issues.append("basic role")
    if a["email"].endswith("-compute@developer.gserviceaccount.com"):
        issues.append("default compute account in use")
    print(a["email"].split("@")[0], "->", "; ".join(issues) if issues else "ok")
