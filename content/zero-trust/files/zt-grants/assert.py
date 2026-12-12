import json

def client_assertion_claims(client_id, token_endpoint, now, jti):
    return {
        "iss": client_id,          # the client itself
        "sub": client_id,
        "aud": token_endpoint,     # the authorization server's token endpoint
        "iat": now,
        "exp": now + 60,           # one minute is plenty
        "jti": jti,                # unique, so it cannot be replayed
    }

c = client_assertion_claims("billing-job", "https://id.example/token", 1700000000, "a1b2c3")
print(json.dumps(c, indent=None))
print("lifetime seconds:", c["exp"] - c["iat"])
