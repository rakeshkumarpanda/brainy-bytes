# 2.3 The other runtimes: LiteRT, ExecuTorch, Core ML, TensorRT and more
# Example "pick" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A first guess at the runtime for a job, from the target and the kind of model
def pick(target, model):
    if model == "llm":
        return {"android": "LiteRT-LM or llama.cpp", "ios": "Core ML or llama.cpp / MLC LLM",
                "pc": "llama.cpp, ONNX Runtime GenAI or Windows ML", "browser": "Transformers.js or WebLLM",
                "jetson": "TensorRT-LLM or llama.cpp"}.get(target, "llama.cpp")
    return {"android": "LiteRT, ExecuTorch or ONNX Runtime", "ios": "Core ML or ExecuTorch",
            "pc": "ONNX Runtime or Windows ML, OpenVINO on Intel", "browser": "ONNX Runtime Web",
            "jetson": "TensorRT", "microcontroller": "LiteRT for Microcontrollers or ExecuTorch on Arm Ethos-U"}.get(target, "ONNX Runtime")

for t, m in [("android", "vision"), ("ios", "vision"), ("pc", "llm"), ("jetson", "vision"), ("microcontroller", "vision"), ("browser", "llm")]:
    print(f"{t:16s} {m:7s} -> {pick(t, m)}")
