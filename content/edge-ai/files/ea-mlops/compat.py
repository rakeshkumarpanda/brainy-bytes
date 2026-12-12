# 2.1 Edge MLOps: shipping and watching models on device fleets
# Example "compat" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Which devices can take the new model? Check runtime version, opset, memory and accelerator for each group
fleet = [  # (device group, devices, runtime version, highest opset, free RAM MB, has NPU)
    ("2025 flagships", 120_000, (1, 32), 28, 3000, True),
    ("2023 mid range", 450_000, (1, 20), 21, 900, False),
    ("2021 budget",    200_000, (1, 16), 17, 400, False),
]
model = {"needs_runtime": (1, 18), "opset": 17, "ram_mb": 350, "variants": {"npu": "int8 QDQ", "cpu": "int8 dynamic"}}

for name, n, rt, opset, ram, npu in fleet:
    ok = rt >= model["needs_runtime"] and opset >= model["opset"] and ram >= model["ram_mb"]
    variant = model["variants"]["npu" if npu else "cpu"] if ok else "keep the old model"
    reason = "" if ok else ("runtime too old" if rt < model["needs_runtime"] else "opset" if opset < model["opset"] else "not enough RAM")
    print(f"{name:15s} {n:7,d} devices -> {variant} {reason}")
