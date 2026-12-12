# 2.2 Edge vision: real time detection on cameras and boards
# Model solutions. Try practice.py first.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Intersection over union
# Write iou(a, b) for boxes [x1, y1, x2, y2]. Return the IoU rounded to 3 decimals, and 0.0 if they
# do not overlap.
# Why it works: NMS and tracking both use this.

def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return round(inter / union, 3) if union else 0.0


# ================================================================== task 2: Letterbox numbers
# Write lbox(w, h, size) returning [new width, new height, pad x, pad y] where the scale is min(size
# / w, size / h), new sizes are rounded, and the pads are (size - new) / 2 as floats.
# Why it works: Keep these numbers to map boxes back.

def lbox(w, h, size):
    r = min(size / w, size / h)
    nw, nh = round(w * r), round(h * r)
    return [nw, nh, (size - nw) / 2, (size - nh) / 2]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Intersection over union", [('iou([0, 0, 100, 100], [50, 0, 150, 100])', 0.333), ('iou([0, 0, 10, 10], [20, 20, 30, 30])', 0.0), ('iou([0, 0, 10, 10], [0, 0, 10, 10])', 1.0)]))
    results.append(check("Task 2: Letterbox numbers", [('lbox(1920, 1080, 640)', [640, 360, 0.0, 140.0]), ('lbox(480, 640, 320)', [240, 320, 40.0, 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
