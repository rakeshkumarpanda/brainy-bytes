# 2.2 Edge vision: real time detection on cameras and boards
# Example "letterbox" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Letterboxing: fit a camera frame into the model's square input without stretching it, and map boxes back
def letterbox(w, h, size):
    r = min(size / w, size / h)                      # one scale for both sides keeps the shape
    nw, nh = round(w * r), round(h * r)
    pad_x, pad_y = (size - nw) / 2, (size - nh) / 2  # grey bars on two sides
    return r, nw, nh, pad_x, pad_y

def to_frame(box, r, pad_x, pad_y):                  # a box from the model back to camera pixels
    x1, y1, x2, y2 = box
    return [round((x1 - pad_x) / r), round((y1 - pad_y) / r), round((x2 - pad_x) / r), round((y2 - pad_y) / r)]

r, nw, nh, px, py = letterbox(1920, 1080, 640)
print(f"scale {r:.4f}, resized to {nw} x {nh}, padding {px:.0f} left and right, {py:.0f} top and bottom")
print("model box [200, 220, 300, 400] is", to_frame([200, 220, 300, 400], r, px, py), "in the 1920 x 1080 frame")
