# 1.3 Software supply chain defence: SBOMs, lockfiles, signing and SLSA (OWASP A03:2025)
# Example "hash_verify" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# What a lockfile with hashes does: refuse any download whose fingerprint is not the reviewed one
import hashlib

reviewed = b"def log(msg): print(msg)\n"                       # the package you checked
lock = {"tiny-logger==1.0.3": hashlib.sha256(reviewed).hexdigest()}

downloads = {
    "tiny-logger==1.0.3 (from the registry)": reviewed,
    "tiny-logger==1.0.3 (from a tampered mirror)": reviewed + b"import os  # extra hidden line\n",
}
for name, data in downloads.items():
    got = hashlib.sha256(data).hexdigest()
    ok = got == lock["tiny-logger==1.0.3"]
    print(f"{name:45s} {'install' if ok else 'REFUSE: hash does not match the lockfile'}")
