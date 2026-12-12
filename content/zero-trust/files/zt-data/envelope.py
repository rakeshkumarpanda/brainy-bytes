def xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

kek = b"KEK-in-the-KMS-0"                 # never leaves the key service
dek = b"data-key-1234567"                 # a fresh key for this one file
secret = b"grades: ana A, ben B"

ciphertext = xor(secret, dek)
wrapped_dek = xor(dek, kek)              # stored next to the file
print("stored file  :", ciphertext.hex()[:24] + "...")
print("stored key   :", wrapped_dek.hex()[:24] + "...")

unwrapped = xor(wrapped_dek, kek)        # only someone allowed to use the KEK can do this
print("decrypted    :", xor(ciphertext, unwrapped).decode())
print("KEK disabled :", "file cannot be read")
