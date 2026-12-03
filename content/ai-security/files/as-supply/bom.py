# 2.2 The AI supply chain: models, packages and tools you did not build
# Example "bom" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A tiny AI bill of materials check: every model in production must say where it came from
models = [
    {"name": "fraud-v3", "source": "internal", "hash": "9f2c", "license": "internal", "data": "transactions 2025"},
    {"name": "chat-small", "source": "hub/acme/chat-small", "hash": "", "license": "apache-2.0", "data": "unknown"},
]
REQUIRED = ["source", "hash", "license", "data"]

for m in models:
    missing = [k for k in REQUIRED if not m.get(k) or m[k] == "unknown"]
    print(m["name"], "OK" if not missing else "missing " + ", ".join(missing))
