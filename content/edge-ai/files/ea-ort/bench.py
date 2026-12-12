# 1.2 ONNX Runtime: sessions, execution providers and fast start up
# Example "bench" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Measure latency the right way: warm up first, run many times, report the median and the slow tail
import time
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

rng = np.random.default_rng(2)
W1 = rng.normal(size=(256, 512)).astype(np.float32); W2 = rng.normal(size=(512, 10)).astype(np.float32)
g = helper.make_graph([helper.make_node("MatMul", ["x", "W1"], ["h"]), helper.make_node("Relu", ["h"], ["r"]),
                       helper.make_node("MatMul", ["r", "W2"], ["y"])], "mlp",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 256])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 10])],
                      [numpy_helper.from_array(W1, "W1"), numpy_helper.from_array(W2, "W2")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "mlp.onnx")

so = ort.SessionOptions()
so.intra_op_num_threads = 1                     # one thread, like a small device core
sess = ort.InferenceSession("mlp.onnx", so, providers=["CPUExecutionProvider"])
x = rng.normal(size=(1, 256)).astype(np.float32)
t0 = time.perf_counter(); sess.run(None, {"x": x}); first = (time.perf_counter() - t0) * 1000
for _ in range(20):                             # warm up caches
    sess.run(None, {"x": x})
times = []
for _ in range(300):
    t0 = time.perf_counter(); sess.run(None, {"x": x}); times.append((time.perf_counter() - t0) * 1000)
p50, p90, p99 = np.percentile(times, [50, 90, 99])
print(f"first run {first:.3f} ms (includes one time setup)")
print(f"median {p50:.4f} ms, 90th percentile {p90:.4f} ms, 99th percentile {p99:.4f} ms over 300 runs")
print("the exact numbers depend on the machine that built this page")
