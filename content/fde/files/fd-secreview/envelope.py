# 4.3 Passing the customer’s security review
# Example "envelope" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Envelope encryption with a customer managed key, as a toy. The cipher is a SHA-256 keystream, for learning only.
# Real systems use AES-GCM and a cloud KMS or HSM. The pattern is what matters: data key, wrapped data key, revoke.
import hashlib

def keystream(key, n):
    out, i = b"", 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(4, "big")).digest()
        i += 1
    return out[:n]

def xor(key, data):
    return bytes(a ^ b for a, b in zip(data, keystream(key, len(data))))

KMS = {"cmk-bank-01": b"master key that never leaves the bank KMS"}

def kms_wrap(key_id, data_key):
    if key_id not in KMS:
        raise PermissionError(f"{key_id} is disabled by the customer")
    return xor(KMS[key_id], data_key)

kms_unwrap = kms_wrap

record = b"Claim 1001: water damage, policy H-22, payout 4,000"
data_key = b"data-key-0001-for-claim-store"
stored = {"cipher": xor(data_key, record), "wrapped_key": kms_wrap("cmk-bank-01", data_key)}
del data_key
print("Stored cipher text:", stored["cipher"].hex()[:32], "...")
key = kms_unwrap("cmk-bank-01", stored["wrapped_key"])
print("Read back:", xor(key, stored["cipher"]).decode())

del KMS["cmk-bank-01"]
try:
    kms_unwrap("cmk-bank-01", stored["wrapped_key"])
except PermissionError as err:
    print("After the bank disables its key:", err, "so the data can no longer be read")
