role = {"IAM engineer": ["sso", "mfa", "oidc", "saml", "scim", "conditional access"]}
have = {"mfa", "sso", "oidc"}

need = role["IAM engineer"]
missing = [s for s in need if s not in have]
print("ready:", round(100 * (len(need) - len(missing)) / len(need)), "percent")
print("learn next:", ", ".join(missing))
