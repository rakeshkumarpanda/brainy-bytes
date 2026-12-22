# 5.3 On-prem, private cloud and air-gapped deployments
# Example "licencecheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Read an SBOM style list of parts with licences and flag what the customer's legal team must look at.
# Policy rules are made up for the example. Your legal team writes the real ones.
PARTS = [
    ("fastapi", "library", "MIT"),
    ("uvicorn", "library", "BSD-3-Clause"),
    ("numpy", "library", "BSD-3-Clause"),
    ("pymupdf", "library", "AGPL-3.0"),
    ("model-l", "model", "Llama 3.3 Community License"),
    ("model-g", "model", "Apache-2.0"),
    ("pdf-fonts", "data", "UNKNOWN"),
]
PERMISSIVE = {"MIT", "BSD-3-Clause", "BSD-2-Clause", "Apache-2.0", "ISC"}
COPYLEFT = {"GPL-2.0", "GPL-3.0", "LGPL-3.0", "AGPL-3.0"}
MODEL_TERMS = {
    "Llama 3.3 Community License": "check the 700 million monthly user clause, show 'Built with Llama', start derived model names with Llama",
}

def review(parts):
    for name, kind, lic in parts:
        if lic in PERMISSIVE:
            verdict = "ok, keep the notice file"
        elif lic == "AGPL-3.0":
            verdict = "FLAG: network use can oblige you to offer source. Ask legal, or buy the commercial licence"
        elif lic in COPYLEFT:
            verdict = "FLAG: copyleft, ask legal how it is linked and shipped"
        elif lic in MODEL_TERMS:
            verdict = "FLAG: model licence terms: " + MODEL_TERMS[lic]
        else:
            verdict = "BLOCK: licence unknown, find it before this ships"
        yield name, kind, lic, verdict

for name, kind, lic, verdict in review(PARTS):
    print(f"{name:10s} {kind:8s} {lic:28s} {verdict}")
