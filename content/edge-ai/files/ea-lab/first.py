# 2.2 Set up your edge AI practice lab
# Example "first" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Your first edge AI program: build a tiny model, save it as ONNX, run it with ONNX Runtime
import numpy as np
import onnx
import onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

w = np.array([[0.5, -1.0], [1.5, 2.0], [-0.5, 0.25]], dtype=np.float32)   # 3 inputs, 2 outputs
b = np.array([0.1, -0.2], dtype=np.float32)
graph = helper.make_graph(
    [helper.make_node("MatMul", ["x", "W"], ["xw"]), helper.make_node("Add", ["xw", "B"], ["y"])],
    "tiny_linear",
    [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3])],
    [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 2])],
    [numpy_helper.from_array(w, "W"), numpy_helper.from_array(b, "B")])
model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
onnx.checker.check_model(model)
onnx.save(model, "tiny.onnx")

session = ort.InferenceSession("tiny.onnx", providers=["CPUExecutionProvider"])
x = np.array([[1.0, 2.0, 3.0]], dtype=np.float32)
print("ONNX Runtime says:", session.run(None, {"x": x})[0])
print("NumPy says:       ", x @ w + b)
print("versions: onnx", onnx.__version__, " onnxruntime", ort.__version__)
