# 1.1 ONNX: the common format for models
# Example "build" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Build an ONNX model by hand: a tiny layer y = relu(x W + b), then check it and look inside
import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto

W = np.array([[0.5, -1.0], [1.5, 2.0], [-0.5, 0.25]], dtype=np.float32)
b = np.array([0.1, -0.2], dtype=np.float32)
nodes = [helper.make_node("MatMul", ["x", "W"], ["xw"], name="matmul"),
         helper.make_node("Add", ["xw", "b"], ["z"], name="add"),
         helper.make_node("Relu", ["z"], ["y"], name="relu")]
graph = helper.make_graph(nodes, "tiny",
                          [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["batch", 3])],
                          [helper.make_tensor_value_info("y", TensorProto.FLOAT, ["batch", 2])],
                          [numpy_helper.from_array(W, "W"), numpy_helper.from_array(b, "b")])
model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
onnx.checker.check_model(model)                      # raises an error if the graph is broken

print("IR version:", model.ir_version, " opset:", model.opset_import[0].version)
print("inputs:", [i.name for i in model.graph.input], " outputs:", [o.name for o in model.graph.output])
print("weights stored inside:", [t.name for t in model.graph.initializer])
for n in model.graph.node:
    print(f"  node {n.name:7s} {n.op_type:7s} {list(n.input)} -> {list(n.output)}")
print("file size:", len(model.SerializeToString()), "bytes")
