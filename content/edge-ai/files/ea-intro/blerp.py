# 1.1 What edge AI is: AI on the device in your hand
# Example "blerp" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The BLERP checklist: score a use case from 0 (no need) to 2 (strong need) on each reason to run on the device
reasons = ["Bandwidth", "Latency", "Economics", "Reliability", "Privacy"]

cases = {
    "smart doorbell": [2, 2, 1, 1, 2],
    "spam filter for a website": [0, 0, 0, 0, 1],
    "car emergency braking": [1, 2, 0, 2, 0],
}
for name, scores in cases.items():
    total = sum(scores)
    strong = [r for r, s in zip(reasons, scores) if s == 2]
    verdict = "edge" if total >= 5 else "cloud is fine"
    print(f"{name:26s} score {total}/10  strong: {', '.join(strong) or 'none':32s} -> {verdict}")
