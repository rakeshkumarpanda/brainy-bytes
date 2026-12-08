# 2.1 Quantising with ONNX Runtime: QDQ, 4 bit weights and debugging
# Example "debug" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Find the layer that loses the most: compare float and quantised weights layer by layer with SQNR in decibels
import warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization import quantize_static, QuantFormat, CalibrationDataReader
from onnxruntime.quantization.qdq_loss_debug import create_weight_matching, compute_weight_error

rng = np.random.default_rng(3)
W1 = rng.normal(0, 0.1, size=(16, 32)).astype(np.float32)
W2 = rng.normal(0, 0.1, size=(32, 32)).astype(np.float32); W2[0, 0] = 40.0          # one huge outlier weight
W3 = rng.normal(0, 0.1, size=(32, 4)).astype(np.float32)
nodes = [helper.make_node("MatMul", ["x", "W1"], ["a"], name="layer1"), helper.make_node("Relu", ["a"], ["b"]),
         helper.make_node("MatMul", ["b", "W2"], ["c"], name="layer2"), helper.make_node("Relu", ["c"], ["d"]),
         helper.make_node("MatMul", ["d", "W3"], ["y"], name="layer3")]
g = helper.make_graph(nodes, "mlp", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 16])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 4])],
                      [numpy_helper.from_array(W1, "W1"), numpy_helper.from_array(W2, "W2"), numpy_helper.from_array(W3, "W3")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "mlp.onnx")

class Reader(CalibrationDataReader):
    def __init__(self): self.it = iter({"x": rng.normal(size=(1, 16)).astype(np.float32)} for _ in range(20))
    def get_next(self): return next(self.it, None)

for per_channel in [False, True]:
    quantize_static("mlp.onnx", "mlp-qdq.onnx", Reader(), quant_format=QuantFormat.QDQ, per_channel=per_channel)
    errors = compute_weight_error(create_weight_matching("mlp.onnx", "mlp-qdq.onnx"))
    worst = min(errors, key=errors.get)
    print("per channel" if per_channel else "per tensor ", "  ".join(f"{k}: {v:5.1f} dB" for k, v in errors.items()), f"  weakest: {worst}")
