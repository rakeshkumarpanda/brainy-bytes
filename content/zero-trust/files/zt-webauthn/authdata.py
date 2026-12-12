import hashlib

rp_id = "login.example"
auth_data = hashlib.sha256(rp_id.encode()).digest() + bytes([0x1D]) + (7).to_bytes(4, "big")

rp_hash, flags, counter = auth_data[:32], auth_data[32], int.from_bytes(auth_data[33:37], "big")
print("length:", len(auth_data), "bytes")
print("rpIdHash ok:", rp_hash == hashlib.sha256(b"login.example").digest())
print("rpIdHash for a look alike:", rp_hash == hashlib.sha256(b"login-example.test").digest())
for name, bit in [("UP", 0x01), ("UV", 0x04), ("BE", 0x08), ("BS", 0x10), ("AT", 0x40)]:
    print(f"{name}: {'yes' if flags & bit else 'no'}")
print("sign count:", counter)
