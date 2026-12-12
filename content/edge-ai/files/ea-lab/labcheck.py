# 2.2 Set up your edge AI practice lab
# Example "labcheck" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A lab self check. Save it as labcheck.py and run it inside your lab environment.
# Here in the page some packages are missing, which is expected. On your computer every line should say OK.
import sys
import importlib.util

v = sys.version_info[:2]
print(f"Python {v[0]}.{v[1]}:", "OK" if v >= (3, 10) else "please install Python 3.12 or newer")
needed = {"numpy": "numbers", "onnx": "the model format", "onnxruntime": "running ONNX models",
          "torch": "training and export", "onnxscript": "the PyTorch ONNX exporter"}
found = 0
for module, job in needed.items():
    ok = importlib.util.find_spec(module) is not None
    found += ok
    print(f"{module:12s} ({job}):", "OK" if ok else "missing, install it with uv pip install " + module)
print(f"{found} of {len(needed)} ready")
