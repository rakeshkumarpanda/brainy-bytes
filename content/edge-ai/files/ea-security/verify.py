# 2.2 Securing models on devices: integrity, secrecy and robustness
# Example "verify" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Check a model file before loading it: a hash for corruption, and a keyed signature for tampering
import hashlib, hmac

model_bytes = b"ONNX model bytes would be here" * 100
key = b"secret key kept on the build server"          # real systems use public key signatures instead

sha = hashlib.sha256(model_bytes).hexdigest()
tag = hmac.new(key, model_bytes, hashlib.sha256).hexdigest()

def safe_to_load(data, expected_sha, expected_tag):
    if hashlib.sha256(data).hexdigest() != expected_sha:
        return "refuse: file is corrupted or replaced"
    if not hmac.compare_digest(hmac.new(key, data, hashlib.sha256).hexdigest(), expected_tag):
        return "refuse: signature does not match"
    return "ok: load the model"

print("original:   ", safe_to_load(model_bytes, sha, tag))
tampered = model_bytes[:-1] + b"X"
print("one byte changed:", safe_to_load(tampered, sha, tag))
