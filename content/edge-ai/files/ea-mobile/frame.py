# 1.1 Android and iOS: putting models inside apps
# Example "frame" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A camera app's frame budget: does pre processing + model + post processing + drawing fit in one frame?
def frame_ms(pre, model, post, draw):
    return pre + model + post + draw

fps = 30
budget = 1000 / fps
for name, model in [("float32 on CPU", 42.0), ("int8 on CPU", 16.0), ("int8 on NPU", 4.5)]:
    total = frame_ms(pre=3.0, model=model, post=2.0, draw=4.0)
    verdict = "fits" if total <= budget else f"misses, so only {1000 / total:.0f} frames per second"
    print(f"{name:15s} total {total:5.1f} ms of {budget:.1f} ms -> {verdict}")
