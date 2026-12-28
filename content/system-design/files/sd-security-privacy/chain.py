# 7.8 Security and privacy architecture
# Program "chain.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The live system accepts an image only with a signed note that names exactly this image, this source and our build server.
import hashlib, json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def finger(data):
    return hashlib.sha256(data).hexdigest()

LOCK = {"tea-lib 2.1": finger(b"def brew(): return 'tea'")}          # written when we last read this library
build_key = Ed25519PrivateKey.generate()                             # only the build server has it
trusted = build_key.public_key()                                     # the live system knows this half

def build(source, libraries, key=build_key):
    for name, content in libraries.items():
        if LOCK.get(name) != finger(content):
            raise ValueError(f"library {name} has another fingerprint than the list")
    image = source + b"\n" + b"\n".join(libraries.values())
    note = json.dumps({"image": finger(image), "repository": "tea-shop", "branch": "main", "builder": "build-server"}).encode()
    return image, note, key.sign(note)

def admit(image, note, signature):
    try:
        trusted.verify(signature, note)
    except InvalidSignature:
        return "refused: the note was not signed by our build server"
    says = json.loads(note)
    if says["image"] != finger(image):
        return "refused: the note belongs to another image"
    if (says["repository"], says["branch"]) != ("tea-shop", "main"):
        return "refused: built from another source"
    return "started"

library = {"tea-lib 2.1": b"def brew(): return 'tea'"}
image, note, signature = build(b"print(brew())", library)
print("our image:              ", admit(image, note, signature))
print("changed in the registry:", admit(image + b"\nprint('hello')", note, signature))
laptop = Ed25519PrivateKey.generate()
print("built on a laptop:      ", admit(*build(b"print(brew())", library, laptop)))
print("note edited by hand:    ", admit(image + b"!", note.replace(finger(image).encode(), finger(image + b"!").encode()), signature))
try:
    build(b"print(brew())", {"tea-lib 2.1": b"def brew(): return 'tea with a surprise'"})
except ValueError as e:
    print("library replaced:        build stopped,", e)
