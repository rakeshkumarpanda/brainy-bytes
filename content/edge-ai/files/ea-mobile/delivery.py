# 1.1 Android and iOS: putting models inside apps
# Example "delivery" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Choose how to ship the model: inside the app, right after install, or when the user first needs it
def delivery(model_mb, needed_at_launch, used_by_few):
    if model_mb > 1500:
        return "too big for one AI pack (1.5 GB): split it, shrink it, or host it yourself"
    if needed_at_launch:
        return "install-time: guaranteed present, but the store download grows"
    if used_by_few:
        return "on-demand: downloaded only by users who open the feature"
    return "fast-follow: downloads in the background right after install"

for mb, launch, few in [(8, True, False), (300, False, False), (900, False, True), (2400, False, False)]:
    print(f"{mb:5d} MB -> {delivery(mb, launch, few)}")
