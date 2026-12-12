# 2.2 Edge vision: real time detection on cameras and boards
# Example "nms" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Non maximum suppression: keep the best box, drop boxes that overlap it too much, repeat
import numpy as np

boxes = np.array([[50, 50, 150, 150], [60, 55, 160, 155], [200, 80, 280, 190], [55, 60, 145, 160], [210, 90, 290, 200]], float)
scores = np.array([0.92, 0.85, 0.80, 0.60, 0.75])

def iou(a, b):
    x1, y1 = np.maximum(a[0], b[:, 0]), np.maximum(a[1], b[:, 1])
    x2, y2 = np.minimum(a[2], b[:, 2]), np.minimum(a[3], b[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = lambda r: (r[..., 2] - r[..., 0]) * (r[..., 3] - r[..., 1])
    return inter / (area(a) + area(b) - inter)

def nms(boxes, scores, thr):
    order, keep = np.argsort(-scores), []
    while order.size:
        best = order[0]
        keep.append(int(best))
        rest = order[1:]
        order = rest[iou(boxes[best], boxes[rest]) < thr]
    return keep

for thr in [0.5, 0.9]:
    print(f"IoU threshold {thr}: keep boxes {nms(boxes, scores, thr)}")
