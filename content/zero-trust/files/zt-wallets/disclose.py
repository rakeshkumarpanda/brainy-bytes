import base64, hashlib, json

def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

salt = "2GLC42sKQveCfGfryNRN9w"
disclosure = b64u(json.dumps([salt, "age_over_18", True], separators=(",", ":")).encode())
digest = b64u(hashlib.sha256(disclosure.encode()).digest())
print("disclosure:", disclosure)
print("digest    :", digest)
print("in signed list:", digest in [digest, "some-other-hash"])
