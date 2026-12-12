# 2.1 Quantising with ONNX Runtime: QDQ, 4 bit weights and debugging
# Example "formats" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Quantise one network two ways, QDQ and QOperator, and look at the operators each file contains
import collections, os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization import quantize_static, QuantFormat, QuantType, CalibrationDataReader

rng = np.random.default_rng(0)
w = numpy_helper.from_array(rng.normal(0, 0.3, size=(8, 1, 3, 3)).astype(np.float32), "w")
fc = numpy_helper.from_array(rng.normal(0, 0.3, size=(8, 4)).astype(np.float32), "fc")
nodes = [helper.make_node("Conv", ["x", "w"], ["c"], pads=[1, 1, 1, 1]), helper.make_node("Relu", ["c"], ["r"]),
         helper.make_node("GlobalAveragePool", ["r"], ["p"]), helper.make_node("Flatten", ["p"], ["f"]),
         helper.make_node("MatMul", ["f", "fc"], ["y"])]
g = helper.make_graph(nodes, "net", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 1, 8, 8])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 4])], [w, fc])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "fp32.onnx")

X = rng.random(size=(64, 1, 1, 8, 8)).astype(np.float32)
class Reader(CalibrationDataReader):
    def __init__(self): self.it = iter({"x": x} for x in X[:32])
    def get_next(self): return next(self.it, None)

for fmt in [QuantFormat.QDQ, QuantFormat.QOperator]:
    out = f"{fmt.name.lower()}.onnx"
    quantize_static("fp32.onnx", out, Reader(), quant_format=fmt, activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8)
    ops = collections.Counter(n.op_type for n in onnx.load(out).graph.node)
    print(f"{fmt.name:9s} {os.path.getsize(out):5d} bytes  {dict(ops)}")

ref = ort.InferenceSession("fp32.onnx", providers=["CPUExecutionProvider"])
for f in ["qdq.onnx", "qoperator.onnx"]:
    s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
    err = np.mean([np.abs(s.run(None, {"x": x})[0] - ref.run(None, {"x": x})[0]).max() for x in X[32:]])
    print(f"{f:15s} average largest error against float32: {err:.4f}")
