# 5.3 On-prem, private cloud and air-gapped deployments
# Example "bundlemanifest" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Build a manifest of sha256 checksums for an offline bundle, then verify it on the far side of the air gap.
# The files are small made up byte strings so the program runs anywhere.
import hashlib

def sha256(data):
    return hashlib.sha256(data).hexdigest()

bundle = {
    "images/app-1.4.1.tar": b"app image layers " * 1000,
    "images/model-server-2.0.0.tar": b"model server layers " * 1000,
    "charts/fde-1.4.1.tgz": b"helm chart",
    "models/model-m-q4.gguf": b"weights " * 5000,
    "sbom/bundle.cdx.json": b'{"bomFormat": "CycloneDX"}',
}
manifest = {name: sha256(data) for name, data in bundle.items()}
print("SHA256SUMS written on the connected side:")
for name, digest in manifest.items():
    print(f"  {digest[:16]}...  {name}")

# On the disconnected side one file was cut short when it was copied, and one never arrived
arrived = dict(bundle)
arrived["models/model-m-q4.gguf"] = bundle["models/model-m-q4.gguf"][:-100]
del arrived["sbom/bundle.cdx.json"]

def verify(manifest, files):
    report = []
    for name, digest in manifest.items():
        if name not in files:
            report.append((name, "MISSING"))
        elif sha256(files[name]) != digest:
            report.append((name, "BAD CHECKSUM"))
        else:
            report.append((name, "ok"))
    return report

print("Verify on the disconnected side:")
for name, state in verify(manifest, arrived):
    print(f"  {state:12s} {name}")
bad = [n for n, s in verify(manifest, arrived) if s != "ok"]
print("Do not install. Ask for these again:" if bad else "All good, install.", ", ".join(bad))
