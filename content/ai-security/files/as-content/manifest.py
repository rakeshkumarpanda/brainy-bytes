# 2.1 Deepfakes, watermarks and content provenance
# Example "manifest" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A content credential in miniature: a signed record of who made a file and how, tied to the file's hash
import hashlib, hmac

SIGNING_KEY = b"camera-or-tool-private-key"     # real systems use public key certificates, not a shared secret
image = b"pixels of a picture"

manifest = {"made_by": "ImageTool 3", "ai_generated": True, "hash": hashlib.sha256(image).hexdigest()}
signature = hmac.new(SIGNING_KEY, str(manifest).encode(), "sha256").hexdigest()

def check(img, man, sig):
    if hmac.new(SIGNING_KEY, str(man).encode(), "sha256").hexdigest() != sig:
        return "record was changed"
    if hashlib.sha256(img).hexdigest() != man["hash"]:
        return "picture was changed after signing"
    return "valid: made by " + man["made_by"] + (", AI generated" if man["ai_generated"] else "")

print(check(image, manifest, signature))
print(check(b"edited pixels", manifest, signature))
