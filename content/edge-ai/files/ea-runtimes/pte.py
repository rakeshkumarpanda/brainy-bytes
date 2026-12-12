# 2.3 The other runtimes: LiteRT, ExecuTorch, Core ML, TensorRT and more
# Example "pte" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Export a PyTorch model to ExecuTorch with the XNNPACK backend, save a .pte file, then run it with the ExecuTorch runtime
import os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import torch
from executorch.exir import to_edge_transform_and_lower
from executorch.backends.xnnpack.partition.xnnpack_partitioner import XnnpackPartitioner
from executorch.runtime import Runtime

class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.conv = torch.nn.Conv2d(3, 8, 3, padding=1)
        self.fc = torch.nn.Linear(8, 4)
    def forward(self, x):
        return self.fc(torch.relu(self.conv(x)).mean(dim=(2, 3)))

torch.manual_seed(0)
model = Tiny().eval()
x = torch.randn(1, 3, 32, 32)
exported = torch.export.export(model, (x,))                        # 1. capture the graph
program = to_edge_transform_and_lower(exported, partitioner=[XnnpackPartitioner()]).to_executorch()   # 2. lower
with open("tiny.pte", "wb") as f:                                   # 3. save
    f.write(program.buffer)
print("tiny.pte:", os.path.getsize("tiny.pte"), "bytes")

method = Runtime.get().load_program("tiny.pte").load_method("forward")   # 4. run, as the phone runtime would
out = method.execute([x])[0]
print("ExecuTorch:", out.numpy().round(4))
print("PyTorch:   ", model(x).detach().numpy().round(4))
print("same answer:", torch.allclose(out, model(x), atol=1e-4))
