# 2.1 Quantising with ONNX Runtime: QDQ, 4 bit weights and debugging
# Example "nbits" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Weight only 4 bit quantisation of a big MatMul with MatMulNBitsQuantizer, as used for language models
import os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization.matmul_nbits_quantizer import MatMulNBitsQuantizer

rng = np.random.default_rng(0)
W = rng.normal(0, 0.02, size=(1024, 1024)).astype(np.float32)
g = helper.make_graph([helper.make_node("MatMul", ["x", "W"], ["y"])], "proj",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 1024])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 1024])], [numpy_helper.from_array(W, "W")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 21)]), "proj.onnx")

x = rng.normal(size=(1, 1024)).astype(np.float32)
ref = ort.InferenceSession("proj.onnx", providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
print(f"float32: {os.path.getsize('proj.onnx'):8d} bytes")
for block in [32, 128]:
    q = MatMulNBitsQuantizer("proj.onnx", bits=4, block_size=block, is_symmetric=True)
    q.process()
    q.model.save_model_to_file(f"proj-int4-b{block}.onnx")
    m = onnx.load(f"proj-int4-b{block}.onnx")
    y = ort.InferenceSession(f"proj-int4-b{block}.onnx", providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
    rel = np.linalg.norm(y - ref) / np.linalg.norm(ref)
    print(f"int4, block {block:3d}: {os.path.getsize(f'proj-int4-b{block}.onnx'):8d} bytes, node {m.graph.node[0].op_type}, relative error {rel:.4f}")
