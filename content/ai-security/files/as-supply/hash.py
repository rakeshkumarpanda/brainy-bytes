# 2.2 The AI supply chain: models, packages and tools you did not build
# Example "hash" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Pin the exact file you reviewed: record its SHA-256 hash in a lock file and compare before every load
import hashlib

reviewed = b"model weights version 1"
lock_file = {"sentiment-model.safetensors": hashlib.sha256(reviewed).hexdigest()}

def safe_to_load(name, data):
    return hashlib.sha256(data).hexdigest() == lock_file.get(name)

print("same file:   ", safe_to_load("sentiment-model.safetensors", b"model weights version 1"))
print("swapped file:", safe_to_load("sentiment-model.safetensors", b"model weights version 1 changed"))
print("unknown file:", safe_to_load("other.safetensors", b"anything"))
