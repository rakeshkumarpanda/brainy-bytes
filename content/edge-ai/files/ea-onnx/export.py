# 1.1 ONNX: the common format for models
# Example "export" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Export a small PyTorch network to ONNX with the default exporter (dynamo=True), then list what came out
import collections, os
import torch, onnx

class Net(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.conv = torch.nn.Conv2d(1, 8, 3, padding=1)
        self.bn = torch.nn.BatchNorm2d(8)
        self.fc = torch.nn.Linear(8, 10)
    def forward(self, x):
        x = torch.relu(self.bn(self.conv(x)))
        return self.fc(x.mean(dim=(2, 3)))

torch.manual_seed(0)
net = Net().eval()
x = torch.randn(1, 1, 28, 28)
batch = torch.export.Dim("batch", min=1, max=64)
prog = torch.onnx.export(net, (x,), dynamic_shapes={"x": {0: batch}}, verbose=False)
prog.save("net.onnx")

m = onnx.load("net.onnx")
print("opset:", [(o.domain or "ai.onnx", o.version) for o in m.opset_import])
print("input shape:", [d.dim_param or d.dim_value for d in m.graph.input[0].type.tensor_type.shape.dim])
print("operators:", dict(collections.Counter(n.op_type for n in m.graph.node)))
print("size:", os.path.getsize("net.onnx"), "bytes")
