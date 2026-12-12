# 1.2 ONNX Runtime: sessions, execution providers and fast start up
# Example "levels" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Graph optimisation levels: let ONNX Runtime fuse Conv + BatchNorm + Relu, save the result and count the nodes
import collections
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

rng = np.random.default_rng(1)
inits = [numpy_helper.from_array(rng.normal(size=(8, 3, 3, 3)).astype(np.float32), "w")]
for n, v in [("g", 1.0), ("b", 0.0), ("m", 0.1), ("v", 1.0)]:
    inits.append(numpy_helper.from_array(np.full(8, v, np.float32), n))
nodes = [helper.make_node("Conv", ["x", "w"], ["c"], pads=[1, 1, 1, 1]),
         helper.make_node("BatchNormalization", ["c", "g", "b", "m", "v"], ["bn"]),
         helper.make_node("Relu", ["bn"], ["y"])]
g = helper.make_graph(nodes, "block", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3, 16, 16])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 8, 16, 16])], inits)
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "block.onnx")

x = rng.normal(size=(1, 3, 16, 16)).astype(np.float32)
ref = None
for name, level in [("disabled", ort.GraphOptimizationLevel.ORT_DISABLE_ALL),
                    ("basic", ort.GraphOptimizationLevel.ORT_ENABLE_BASIC),
                    ("extended", ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED)]:
    so = ort.SessionOptions()
    so.graph_optimization_level = level
    so.optimized_model_filepath = f"block-{name}.onnx"
    out = ort.InferenceSession("block.onnx", so, providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
    ref = out if ref is None else ref
    ops = collections.Counter(n.op_type for n in onnx.load(f"block-{name}.onnx").graph.node)
    print(f"{name:9s} nodes: {dict(ops)}   same answer: {np.allclose(out, ref, atol=1e-4)}")
