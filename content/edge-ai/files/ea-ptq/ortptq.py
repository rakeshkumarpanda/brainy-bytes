# 1.2 Post training quantisation: calibration, per channel scales and debugging
# Example "ortptq" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Real post training quantisation with ONNX Runtime: dynamic and static, then compare size and accuracy
import os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization import quantize_dynamic, quantize_static, QuantType, CalibrationDataReader, QuantFormat

rng = np.random.default_rng(0)
X = rng.normal(size=(2000, 32)).astype(np.float32)
W1 = rng.normal(0, 0.3, size=(32, 64)).astype(np.float32); W2 = rng.normal(0, 0.3, size=(64, 4)).astype(np.float32)
y = (np.maximum(X @ W1, 0) @ W2).argmax(1)              # the float model's own answers are the labels
g = helper.make_graph([helper.make_node("MatMul", ["x", "W1"], ["h"]), helper.make_node("Relu", ["h"], ["r"]),
                       helper.make_node("MatMul", ["r", "W2"], ["out"])], "mlp",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["n", 32])],
                      [helper.make_tensor_value_info("out", TensorProto.FLOAT, ["n", 4])],
                      [numpy_helper.from_array(W1, "W1"), numpy_helper.from_array(W2, "W2")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "fp32.onnx")

class Reader(CalibrationDataReader):                    # feeds a few hundred typical inputs
    def __init__(self): self.it = iter([{"x": X[i:i + 50]} for i in range(0, 300, 50)])
    def get_next(self): return next(self.it, None)

quantize_dynamic("fp32.onnx", "dyn.onnx", weight_type=QuantType.QInt8)
quantize_static("fp32.onnx", "static.onnx", Reader(), quant_format=QuantFormat.QDQ, per_channel=True)
for f in ["fp32.onnx", "dyn.onnx", "static.onnx"]:
    s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
    agree = (s.run(None, {"x": X})[0].argmax(1) == y).mean()
    print(f"{f:12s} {os.path.getsize(f):6d} bytes   agrees with float32 on {agree:.1%} of 2000 inputs")
