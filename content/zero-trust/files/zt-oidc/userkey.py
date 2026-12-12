accounts = {}

def sign_in(claims):
    key = claims["iss"] + "|" + claims["sub"]          # stable, unique per provider
    if key not in accounts:
        accounts[key] = {"email": claims.get("email")}
        return "new account " + key
    return "existing account " + key

print(sign_in({"iss": "https://id.example", "sub": "1001", "email": "ana@school.example"}))
print(sign_in({"iss": "https://id.example", "sub": "1001", "email": "ana.new@school.example"}))
print(sign_in({"iss": "https://other-idp.example", "sub": "77", "email": "ana@school.example"}))
print("accounts:", len(accounts))
