# 2.2 Set up your edge AI practice lab
# Example "export" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Export a small PyTorch model to ONNX and check that ONNX Runtime gives the same answer
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import torch
import onnxruntime as ort

torch.manual_seed(0)
model = torch.nn.Sequential(torch.nn.Linear(4, 8), torch.nn.ReLU(), torch.nn.Linear(8, 3)).eval()
x = torch.randn(1, 4)

torch.onnx.export(model, (x,), "small.onnx", dynamo=True, verbose=False,
                  input_names=["features"], output_names=["scores"])
session = ort.InferenceSession("small.onnx", providers=["CPUExecutionProvider"])
got = session.run(None, {"features": x.numpy()})[0]
want = model(x).detach().numpy()
print("PyTorch:     ", np.round(want, 4))
print("ONNX Runtime:", np.round(got, 4))
print("largest difference:", float(np.abs(got - want).max()) < 1e-5)
print("torch", torch.__version__.split("+")[0])
