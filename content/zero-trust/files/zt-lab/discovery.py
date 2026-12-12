# 3.1 Your identity lab: Docker, Keycloak and developer tools
# Example "discovery" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Read a discovery document: the IdP tells apps where everything is
import json

doc = json.loads("""{
  "issuer": "http://localhost:8080/realms/myrealm",
  "authorization_endpoint": "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth",
  "token_endpoint": "http://localhost:8080/realms/myrealm/protocol/openid-connect/token",
  "jwks_uri": "http://localhost:8080/realms/myrealm/protocol/openid-connect/certs",
  "userinfo_endpoint": "http://localhost:8080/realms/myrealm/protocol/openid-connect/userinfo",
  "code_challenge_methods_supported": ["plain", "S256"],
  "id_token_signing_alg_values_supported": ["RS256", "ES256", "PS256", "EdDSA"]
}""")
for key in ["issuer", "authorization_endpoint", "token_endpoint", "jwks_uri"]:
    print(f"{key:23} {doc[key].replace('http://localhost:8080', '')}")
print("PKCE S256 supported:", "S256" in doc["code_challenge_methods_supported"])
