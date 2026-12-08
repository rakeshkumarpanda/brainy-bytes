# 1.2 ONNX Runtime: sessions, execution providers and fast start up
# Example "session" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Load a model in ONNX Runtime, ask what it expects, run it, and see which providers this machine has
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

rng = np.random.default_rng(0)
W = rng.normal(size=(4, 3)).astype(np.float32)
g = helper.make_graph([helper.make_node("MatMul", ["x", "W"], ["z"]), helper.make_node("Softmax", ["z"], ["p"], axis=1)],
                      "clf", [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["batch", 4])],
                      [helper.make_tensor_value_info("p", TensorProto.FLOAT, ["batch", 3])], [numpy_helper.from_array(W, "W")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "clf.onnx")

print("ONNX Runtime", ort.__version__, "providers here:", ort.get_available_providers())
sess = ort.InferenceSession("clf.onnx", providers=["CPUExecutionProvider"])
for i in sess.get_inputs():
    print("input :", i.name, i.shape, i.type)
for o in sess.get_outputs():
    print("output:", o.name, o.shape, o.type)
x = rng.normal(size=(2, 4)).astype(np.float32)
p = sess.run(None, {"x": x})[0]
print("probabilities:\n", p.round(3))
print("each row sums to", p.sum(axis=1).round(3))
