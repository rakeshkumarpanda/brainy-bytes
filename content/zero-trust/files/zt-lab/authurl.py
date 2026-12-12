from urllib.parse import urlencode

base = "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth"
params = {
    "client_id": "myclient",
    "response_type": "code",
    "redirect_uri": "https://www.keycloak.org/app/",
    "scope": "openid email",
    "state": "af0ifjsldkj",
    "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
    "code_challenge_method": "S256",
}
url = base + "?" + urlencode(params)
print(url[:60] + "...")
print("parameters:", len(params))
print("has PKCE:", "code_challenge=" in url)
