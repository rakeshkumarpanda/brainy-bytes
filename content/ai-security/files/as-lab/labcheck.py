# 3.1 Set up your AI security practice lab
# Example "labcheck" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A lab self check. Save it as labcheck.py and run it inside your lab environment.
# Here in the page most tools are missing, which is expected. On your computer every line should say OK.
import sys
import importlib.util

need = [(3, 11), (3, 13)]          # garak needs 3.11 or newer, PyRIT supports up to 3.13
v = sys.version_info[:2]
good = need[0] <= v <= need[1]
print(f"Python {v[0]}.{v[1]}:", "OK" if good else "use Python 3.12 for the lab")

tools = {
    "numpy": "numbers", "sklearn": "classic ML", "fairlearn": "fairness",
    "shap": "explanations", "presidio_analyzer": "finding personal data",
    "art": "robustness tests", "opacus": "private training", "safetensors": "safe model files",
}
found = 0
for module, job in tools.items():
    here = importlib.util.find_spec(module) is not None
    found += here
    print(f"{module:18s} {job:22s}", "OK" if here else "missing")
print(f"{found} of {len(tools)} libraries found")
