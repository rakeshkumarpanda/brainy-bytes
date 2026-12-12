# 1.1 ONNX: the common format for models
# Example "infer" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Shape inference fills in the shape of every tensor between the nodes, which tools and runtimes need
import onnx
from onnx import helper, TensorProto, shape_inference

nodes = [helper.make_node("Conv", ["x", "w"], ["c"], pads=[1, 1, 1, 1]),
         helper.make_node("Relu", ["c"], ["r"]),
         helper.make_node("MaxPool", ["r"], ["p"], kernel_shape=[2, 2], strides=[2, 2]),
         helper.make_node("Flatten", ["p"], ["y"])]
graph = helper.make_graph(nodes, "g",
                          [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3, 32, 32]),
                           helper.make_tensor_value_info("w", TensorProto.FLOAT, [16, 3, 3, 3])],
                          [helper.make_tensor_value_info("y", TensorProto.FLOAT, None)])
model = shape_inference.infer_shapes(helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)]))
for v in list(model.graph.value_info) + list(model.graph.output):
    print(f"{v.name}: {[d.dim_value for d in v.type.tensor_type.shape.dim]}")
