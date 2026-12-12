# 1.1 ONNX: the common format for models
# Example "opsets" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Which version of each operator does an opset give you? Ask the ONNX schema registry
import onnx
from onnx import defs

print("this onnx package:", onnx.__version__, " newest opset:", defs.onnx_opset_version(), " IR version:", onnx.IR_VERSION)
for op in ["Conv", "Relu", "Softmax", "LayerNormalization", "Attention", "RMSNormalization"]:
    try:
        s = defs.get_schema(op, defs.onnx_opset_version())
        print(f"{op:20s} newest change in opset {s.since_version}")
    except Exception:
        print(f"{op:20s} not a standard operator")
