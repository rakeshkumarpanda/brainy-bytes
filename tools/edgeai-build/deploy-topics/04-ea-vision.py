# Deploying on devices 2.2: real time vision on edge cameras. Checked on 2026-12-08 against the Ultralytics YOLO26
# launch (press release of 14 January 2026: end to end NMS free design, DFL removal for easier export, up to 43 percent
# faster CPU inference claimed, detection, segmentation, classification, pose and oriented boxes), the Ultralytics export
# docs (ONNX, TensorRT, OpenVINO, LiteRT, Core ML, NCNN, int8), Google's MediaPipe Tasks pages (object detector, face and
# hand landmarkers), NVIDIA's Jetson Orin Nano Super developer kit (December 2024, 67 TOPS) and DeepStream SDK pages,
# Raspberry Pi's AI HAT+ (Hailo-8L 13 TOPS, Hailo-8 26 TOPS, October 2024) and AI Camera with the Sony IMX500 (September
# 2024), and Bewley et al., "Simple Online and Realtime Tracking" (SORT, 2016).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-vision')
K = Kit()

K.code('letterbox', r'''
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
''')

K.code('nms', r'''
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
''')

K.code('pipeline', r'''
# Run camera, model and drawing as a pipeline: each stage works on a different frame at the same time
stages = {"capture and resize": 6.0, "model": 22.0, "post process and draw": 5.0}   # ms per frame

serial = sum(stages.values())
pipelined = max(stages.values())                     # the slowest stage sets the pace
print(f"one after another: {serial:.0f} ms per frame = {1000 / serial:.1f} fps")
print(f"as a pipeline:     {pipelined:.0f} ms per frame = {1000 / pipelined:.1f} fps")
print(f"each frame still takes {serial:.0f} ms from camera to screen (the latency)")
''')

K.lesson('what', 'Cameras that understand what they see', f'''
{talk('Edge vision means the camera or a small box next to it understands the picture itself. A doorbell knows a parcel from a person, a car keeps its lane, a supermarket camera notices an empty shelf, a factory camera spots a scratched part, a drone follows a cyclist. Sending every frame to the cloud would need huge bandwidth, add delay and raise privacy worries, so the model runs on the device and only results, such as the count of people, leave it.')}
{wwh('Edge vision runs detection, segmentation, pose or tracking models on cameras, phones, boards or small boxes near the camera.',
     'Real time answers, little bandwidth, privacy, and it keeps working when the network does not.',
     'Choose a small model family, export it to the runtime of your hardware, build the whole pipeline from camera to output, and measure frames per second and latency on the device.')}
{budget([
    ['Raspberry Pi 5 with AI HAT+', 'Hailo-8L (13 TOPS) or Hailo-8 (26 TOPS)', '4 to 16 GB', 'About 10 W for the whole board', 'YOLO class detectors at video rates'],
    ['Raspberry Pi AI Camera', 'Sony IMX500 sensor with AI inside', 'Small, on the sensor', 'Very low', 'Tiny detectors and classifiers on the sensor itself'],
    ['NVIDIA Jetson Orin Nano Super', '67 TOPS GPU and accelerators', '8 GB shared', '7 to 25 W', 'Several camera streams, segmentation, tracking'],
    ['Phone', 'GPU and NPU', 'Shared with apps', 'Battery', 'Face, hand and object tasks with MediaPipe']])}
''', kw=['edge vision', 'smart camera', 'object detection', 'segmentation', 'pose', 'Jetson', 'Raspberry Pi AI HAT', 'Hailo', 'IMX500'])

K.lesson('models', 'Small, fast vision models', f'''
{talk('For detection, the YOLO family is the common choice on devices, with sizes from nano to extra large. Ultralytics released YOLO26 on 14 January 2026 with edge in mind: it predicts the final boxes directly, so the separate non maximum suppression step is no longer needed, and it drops a layer called DFL that made export to some chips hard. Ultralytics claims up to 43 percent faster CPU inference. Its tools export to ONNX, TensorRT, OpenVINO, LiteRT, Core ML and NCNN. For ready made phone features, MediaPipe Tasks gives object detection, face and hand landmarks and more with a few lines of code.')}
{tradeoff([
    ['Nano or small model', 'Real time on small boards', 'Misses small or rare objects more often'],
    ['Bigger input size (for example 960 instead of 640)', 'Sees small objects', 'About twice the work for 1.5 times the side'],
    ['NMS free model', 'Simpler, faster post processing, easier export', 'Newer, check support in your toolchain'],
    ['MediaPipe Tasks', 'Ready made, tested on phones', 'Fixed set of tasks and models']])}
{see('edge-ai', 'ea-mobilenet', 'Efficient backbones', 'Small models 1.1 explains the building blocks these detectors use.')}
''', kw=['YOLO', 'YOLO26', 'NMS free', 'DFL', 'Ultralytics export', 'MediaPipe Tasks', 'input size', 'nano model'])

K.lesson('pre', 'Before and after the model', f'''
{talk('A camera gives a 1920 by 1080 picture, but the model wants a 640 by 640 square. Stretching would squash faces, so we letterbox: shrink the picture keeping its shape and add grey bars. After the model, every box must be mapped back to camera pixels with the same scale and padding. Most detectors also give many overlapping boxes for one object. Non maximum suppression, NMS, keeps the box with the highest score and removes the others that overlap it more than a threshold, measured by intersection over union, IoU. Newer NMS free models such as YOLO26 skip this step.')}
{run('letterbox')}
{fx('Intersection over union', 'IoU = ' + frac('area of overlap', 'area of union'), '1 means the same box, 0 means no overlap.', key=True)}
{viz('eanms')}
{run('nms')}
{gotcha('Forgetting to map boxes back through the letterbox. The boxes then sit in the wrong place, shifted by the padding, and everyone blames the model.')}
''', kw=['letterbox', 'resize', 'normalise', 'NMS', 'non maximum suppression', 'IoU', 'intersection over union', 'post processing', 'box mapping'])

K.lesson('pipeline', 'Pipelines, streams and tracking', f'''
{talk('To reach a high frame rate, do not run capture, model and drawing one after another. Run them as a pipeline: while the model works on frame 2, the camera already grabs frame 3 and the screen draws frame 1. The slowest stage then sets the frame rate, though each frame still takes the full time from camera to screen. On Jetson, NVIDIA’s DeepStream builds such pipelines for many cameras at once on top of GStreamer. Tracking adds memory across frames: a tracker such as SORT links each new box to an object seen before, so you can count people crossing a line, and you can even run the detector on every second frame and let the tracker fill the gaps.')}
{run('pipeline')}
{steps('An edge camera pipeline', [
    'Decode the video on the hardware decoder, not the CPU.',
    'Resize and letterbox on the GPU when possible.',
    'Run the int8 or float16 model on the NPU or GPU.',
    'Decode boxes, apply NMS if the model needs it, map boxes back.',
    'Track objects across frames and apply the business rule, such as counting.',
    'Send only events or counts, not video, to the server.'])}
''', kw=['pipelining', 'throughput', 'latency', 'DeepStream', 'GStreamer', 'tracking', 'SORT', 'multiple streams', 'hardware decoder'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a YOLO demo on a webcam. A student exports a model to their board’s runtime, letterboxes and maps boxes correctly, and measures frames per second. A professional builds multi camera pipelines with tracking, quantised models and remote updates, and checks accuracy on their own scenes. An expert designs detectors and compilers for new vision chips.')}
{ladder(
    '<p>Run a webcam demo with a small detector.</p>',
    '<p>Export, letterbox, NMS, IoU, frames per second on a board.</p>',
    '<p>Pipelines, tracking, int8 on NPUs, many streams, field accuracy checks.</p>',
    '<p>New detector designs and vision accelerators.</p>')}
{grow('Run a demo.', 'Ship an edge camera product.', 'Design detectors and chips.')}
{deep('why NMS is hard for NPUs', '<p>NMS is a loop whose length depends on the data: how many boxes, how many overlap. NPUs love fixed size, regular maths. So NMS usually falls back to the CPU, which splits the graph. Models that predict one box per object directly remove that split.</p>')}
''', kw=['beginner', 'expert', 'NMS on NPU'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Edge vision</b>: understanding frames on the camera or a nearby board. Real time, private, little bandwidth.',
    '<b>Hardware</b>: Raspberry Pi with Hailo AI HAT+, IMX500 AI Camera, Jetson Orin Nano Super (67 TOPS), phones.',
    '<b>Models</b>: YOLO family (YOLO26, January 2026, NMS free), MediaPipe Tasks. Export to the runtime of your chip.',
    '<b>Pre and post</b>: letterbox, map boxes back, IoU, NMS.',
    '<b>Pipelines</b>: overlap stages for throughput, track across frames, send events not video.'],
    'Deploying on devices 3.1: AI PCs and NPUs.')}
{files('Two tasks: IoU and letterbox scale.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A big reason to run vision at the edge is', ['Bigger models', 'Less bandwidth and real time answers without sending video', 'More cables', 'Colour'], 1, 'Bandwidth and speed.', 'Also privacy.')
K.quiz('e', 'IoU of two identical boxes is', ['0', '0.5', '1', '2'], 2, 'Same box.', 'Overlap equals union.')
K.quiz('e', 'Letterboxing keeps', ['The picture’s shape by adding bars', 'Only the centre', 'The colours', 'The file size'], 0, 'No stretching.', 'Bars fill the rest.')
K.quiz('m', 'NMS removes', ['The best box', 'Lower scoring boxes that overlap a better one too much', 'All boxes', 'Small images'], 1, 'Duplicates.', 'By IoU threshold.')
K.quiz('m', 'YOLO26 is described as', ['A language model', 'An end to end, NMS free detector designed for edge', 'A GPU', 'A camera'], 1, 'January 2026.', 'No NMS step.')
K.quiz('m', 'In a pipeline, the frame rate is set by', ['The fastest stage', 'The slowest stage', 'The camera colour', 'The disk'], 1, 'Bottleneck.', 'Stages overlap.')
K.quiz('m', 'A tracker such as SORT', ['Trains the detector', 'Links boxes across frames to the same object', 'Resizes images', 'Compresses video'], 1, 'Identity over time.', 'Counting needs it.')
K.quiz('h', 'A higher IoU threshold in NMS keeps', ['Fewer boxes', 'More boxes, since only heavy overlaps are removed', 'No boxes', 'Only one box'], 1, 'Less strict.', 'More duplicates survive.')
K.quiz('h', 'Boxes are shifted by about 140 pixels down. Most likely?', ['A bad model', 'The letterbox padding was not removed when mapping back', 'Wrong camera', 'Too few frames'], 1, 'Padding.', 'Subtract pad, divide by scale.')
K.quiz('h', 'Why is NMS often slow on NPUs?', ['It uses floats', 'Its data dependent loop does not fit regular NPU maths, so it falls back to the CPU', 'It is too small', 'It needs Wi-Fi'], 1, 'Irregular.', 'Graph splits.')
K.quiz('x', 'Interview: count people entering a shop with a 25 W budget and no video leaving the store.', ['Stream video to the cloud', 'A small int8 detector on a Jetson or Pi with an NPU HAT, letterboxed input, NMS free or NMS on CPU, a tracker with a line crossing rule, hourly counts sent to the server, accuracy checked on the shop’s own footage', 'A language model', 'Only a motion sensor'], 1, 'Detect, track, count, send numbers.', 'Privacy by design.')

K.calc('e', 'Scale to fit 1920 by 1080 into 640 by 640? (4 decimals)', '0.3333', 'min(640 / 1920, 640 / 1080).', ['640 / 1920 = 0.3333.', '640 / 1080 = 0.5926.', eq('take the smaller: 0.3333')], check=0.33333, tol=0.0001)
K.calc('e', 'New height after scaling 1080 by 1/3?', '360', '1080 / 3.', ['Multiply by the scale.', '1080 &times; 1/3.', eq('360 pixels')], check=360)
K.calc('m', 'Padding on top in pixels?', '140', '(640 - 360) / 2.', ['640 - 360 = 280.', 'Split top and bottom.', eq('140 pixels')], check=140)
K.calc('m', 'Two 100 by 100 boxes overlap in a 50 by 100 strip. IoU? (3 decimals)', '0.333', '5000 / 15000.', ['Overlap: 5,000.', 'Union: 10,000 + 10,000 - 5,000 = 15,000.', eq('IoU = 0.333')], check=0.3333, tol=0.001)
K.calc('h', 'Stages of 6, 22 and 5 ms as a pipeline. Frames per second? (1 decimal)', '45.5', '1000 / 22.', ['Slowest stage: 22 ms.', '1000 / 22.', eq('about 45.5 fps')], check=45.45, tol=0.05)
K.calc('h', 'Going from 640 to 960 input, how many times more pixels? (2 decimals)', '2.25', '(960 / 640) squared.', ['Side ratio 1.5.', 'Area goes with the square.', eq('2.25 times the work')], check=2.25)

K.assign('iou', 'e', 'Intersection over union',
         '<p>Write <code>iou(a, b)</code> for boxes [x1, y1, x2, y2]. Return the IoU rounded to 3 decimals, and 0.0 if they do not overlap.</p>',
         '''
def iou(a, b):
    # your code here
    pass
''', [('iou([0, 0, 100, 100], [50, 0, 150, 100])', 0.333), ('iou([0, 0, 10, 10], [20, 20, 30, 30])', 0.0), ('iou([0, 0, 10, 10], [0, 0, 10, 10])', 1.0)],
         '''
def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return round(inter / union, 3) if union else 0.0
''', 'Overlap width times height.', '<p>NMS and tracking both use this.</p>')
K.assign('lbox', 'm', 'Letterbox numbers',
         '<p>Write <code>lbox(w, h, size)</code> returning [new width, new height, pad x, pad y] where the scale is min(size / w, size / h), new sizes are rounded, and the pads are (size - new) / 2 as floats.</p>',
         '''
def lbox(w, h, size):
    # your code here
    pass
''', [('lbox(1920, 1080, 640)', [640, 360, 0.0, 140.0]), ('lbox(480, 640, 320)', [240, 320, 40.0, 0.0])],
         '''
def lbox(w, h, size):
    r = min(size / w, size / h)
    nw, nh = round(w * r), round(h * r)
    return [nw, nh, (size - nw) / 2, (size - nh) / 2]
''', 'One scale for both sides.', '<p>Keep these numbers to map boxes back.</p>')

K.must('Edge vision', 'Detection, segmentation, pose and tracking on cameras and boards. Real time, private, low bandwidth.')
K.must('Hardware', 'Pi 5 with AI HAT+ (Hailo-8L 13 TOPS, Hailo-8 26 TOPS), IMX500 AI Camera, Jetson Orin Nano Super (67 TOPS), phones with MediaPipe.')
K.must('Models', 'YOLO family, YOLO26 (14 January 2026): NMS free, no DFL, export to ONNX, TensorRT, OpenVINO, LiteRT, Core ML, NCNN.')
K.must('Pre and post', 'Letterbox with one scale and padding, map boxes back, IoU = overlap / union, NMS with a threshold.')
K.must('Pipelines', 'Overlap stages: fps set by the slowest. Track across frames (SORT). Send events, not video.')

T = K.topic(
    slug='ea-vision', topic='ea-vision', step=(2, 'Tiny devices and cameras', 'ea-d2', 'Microcontrollers with kilobytes of memory, and real time vision pipelines.', 'Deploying on devices'),
    title='Edge vision: real time detection on cameras and boards', short='Edge vision', badge='2.2', minutes=55,
    lead='Make cameras understand what they see: edge hardware from Raspberry Pi AI HATs to Jetson, small detectors such as the NMS free YOLO26 and MediaPipe Tasks, letterboxing, IoU and non maximum suppression, and pipelines with tracking that send events instead of video.',
    desc='edge vision, object detection, YOLO, YOLO26, NMS free, MediaPipe, letterbox, IoU, non maximum suppression, pipeline, throughput, latency, DeepStream, tracking, SORT, Jetson Orin Nano, Raspberry Pi AI HAT, Hailo, IMX500',
    summary='Edge cameras, YOLO26, letterbox, NMS and pipelines with tracking.',
    keywords=['edge vision', 'YOLO', 'NMS', 'tracking'],
    recap='<p>Pick a small detector for your chip, letterbox and map boxes back, use NMS or an NMS free model, pipeline the stages, track objects and send only events.</p>',
    added='2026-12-08')
