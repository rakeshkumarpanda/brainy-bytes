# 4.4 Privacy and compliance for vendor engineers
# Example "sbomlic" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Check the licences in a software bill of materials against a simple company policy.
COMPONENTS = [
    ("acme-web", "MIT", "package"),
    ("acme-pdf", "AGPL-3.0", "package"),
    ("acme-yaml", None, "package"),
    ("llama-3.1-8b-instruct", "Llama 3.1 Community License", "model"),
    ("mistral-7b-instruct", "Apache-2.0", "model"),
]
POLICY = {
    "MIT": "allowed",
    "Apache-2.0": "allowed, keep the NOTICE file",
    "AGPL-3.0": "blocked for a hosted product until legal approves",
    "Llama 3.1 Community License": "review: acceptable use policy, Built with Llama notice, 700M user clause",
}

for name, lic, kind in COMPONENTS:
    verdict = POLICY.get(lic, "unknown licence, find it before shipping") if lic else "no licence found, do not ship"
    print(f"{kind:8s} {name:24s} {lic or '-':28s} {verdict}")
