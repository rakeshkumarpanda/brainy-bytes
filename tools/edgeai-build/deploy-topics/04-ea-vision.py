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
<h3>A doorman who describes and does not film</h3>
<p>At the entrance of a building there are two kinds of doormen. The first films everybody and sends the film to head office, where somebody watches it. The second looks for themselves and writes in the evening, &ldquo;Today 412 people came in, most of them between 8 and 9.&rdquo; The head office learns what it wants to know. And nobody&rsquo;s face has left the entrance.</p>
<p>Edge vision is the second doorman. The camera, or a small box next to it, understands the picture itself. Only the result goes out.</p>
{wwh('Edge vision runs detection, segmentation, pose or tracking models on cameras, phones, boards or small boxes near the camera.',
     'Real time answers, little bandwidth, privacy, and it keeps working when the network does not.',
     'Choose a small model family, export it to the runtime of your hardware, build the whole pipeline from camera to output, and measure frames per second and latency on the device.')}
<h3>Why not simply send the video</h3>
<p>Let us calculate for a supermarket with 20 cameras. A compressed video in good quality needs about 4 megabits per second. Twenty of them are 80, day and night. That is 864 gigabytes a day. Many shops do not even have a connection that manages this. If only &ldquo;shelf 7 is empty&rdquo; is sent, it is a few kilobytes a day.</p>
<p>The second reason is time. A machine that punches out metal parts has to stop if a hand is in the way. It cannot wait for an answer from the internet. The third is people. Nobody likes the idea that a film of their shopping is lying on somebody else&rsquo;s computer. If the picture is deleted after 30 milliseconds and only a number remains, this is easier to explain, and in many countries easier to justify in law as well.</p>
{budget([
    ['Raspberry Pi 5 with AI HAT+', 'Hailo-8L (13 TOPS) or Hailo-8 (26 TOPS)', '4 to 16 GB', 'About 10 W for the whole board', 'YOLO class detectors at video rates'],
    ['Raspberry Pi AI Camera', 'Sony IMX500 sensor with AI inside', 'Small, on the sensor', 'Very low', 'Tiny detectors and classifiers on the sensor itself'],
    ['NVIDIA Jetson Orin Nano Super', '67 TOPS GPU and accelerators', '8 GB shared', '7 to 25 W', 'Several camera streams, segmentation, tracking'],
    ['Phone', 'GPU and NPU', 'Shared with apps', 'Battery', 'Face, hand and object tasks with MediaPipe']])}
<p>Compare the first two lines of the table. The first is a small computer with an additional chip for a normal camera. In the second the network sits inside the image sensor itself, directly behind the lens. The picture does not have to be carried anywhere at all. From outside only the information comes, &ldquo;there is a person at the left&rdquo;. The third is for harder cases, several cameras at the same time. It needs up to 25 watts, so it needs a socket and a fan.</p>
''', kw=['edge vision', 'smart camera', 'object detection', 'segmentation', 'pose', 'Jetson', 'Raspberry Pi AI HAT', 'Hailo', 'IMX500'])

K.lesson('models', 'Small, fast vision models', f'''
<h3>What do you want to know</h3>
<p>Before you look for a model, formulate the question. There are four kinds, and each is more laborious than the one before.</p>
<p>&ldquo;What is in the picture?&rdquo; One word for the whole picture, that is classification. For checking a screw, right or broken, this is enough. &ldquo;What is where?&rdquo; A box around every thing, that is detection. &ldquo;Exactly which dots belong to it?&rdquo; That is segmentation, for example to cut out a person from the background. &ldquo;How are they standing?&rdquo; Points on shoulders, elbows, knees, that is pose estimation.</p>
<p>Beginners almost always take detection, because the boxes look nice. If you only want to know whether a parking space is free, cut the space out of the picture and classify it: free or occupied. This is ten times cheaper and more exact.</p>
<h3>The YOLO family</h3>
<p>For detection most people take a model from the YOLO family. The name means &ldquo;you only look once&rdquo;. Older methods looked at the picture thousands of times, piece by piece. This one looks once and says all the boxes together. There are several sizes, from nano to extra large.</p>
<p>In January 2026 YOLO26 appeared, which was made for small devices. It no longer needs a certain step for tidying up afterwards, which you will meet in the next lesson. This is good because many NPUs cannot do this step.</p>
{tradeoff([
    ['Nano or small model', 'Real time on small boards', 'Misses small or rare objects more often'],
    ['Bigger input size (for example 960 instead of 640)', 'Sees small objects', 'About twice the work for 1.5 times the side'],
    ['NMS free model', 'Simpler, faster post processing, easier export', 'Newer, check support in your toolchain'],
    ['MediaPipe Tasks', 'Ready made, tested on phones', 'Fixed set of tasks and models']])}
<p>Look at the second line, since it answers the most frequent question. &ldquo;My model does not see small things. Do I need a larger one?&rdquo; Usually not. You need a larger picture. Let us calculate: a parcel is 60 dots wide in a picture with 1,920. At 640 it is 20 dots, at 960 it is 30. The work grows with the area: (960 ÷ 640)² = 2.25. So for a bit more than twice the work the parcel becomes one and a half times as large for the model.</p>
<p>There is a cheaper trick. If the parcels always lie in the lower right corner, cut out this corner and give it to the model at full size. The rest of the picture is only a wall.</p>
{see('edge-ai', 'ea-mobilenet', 'Efficient backbones', 'Small models 1.1 explains the building blocks these detectors use.')}
<h3>A choice with real numbers</h3>
<p>A town wants to count how many bicycles use a new path. There is a small computer with a chip of 13 TOPS on the lamp post, and it needs its electricity from a solar panel.</p>
<p>Three sizes are tried out with 300 pictures from the real camera. The nano version finds 88 per cent of the bicycles and manages 60 pictures per second. The small one 93 per cent at 35. The medium one 95 at 14. One does not need more than 10 pictures per second, since a bicycle takes three seconds to cross the picture. So all three are fast enough.</p>
<p>Then somebody asks what the question really was. The town wants to know whether it is 200 or 2,000 bicycles a day. An error of 7 per cent does not matter for this. But it makes a difference whether the solar panel has to deliver 4 watts or 9. So they take the small one, and let it run at only 8 pictures per second. In between the chip sleeps. The right choice was not the best model but the one that is good enough and saves electricity.</p>
''', kw=['YOLO', 'YOLO26', 'NMS free', 'DFL', 'Ultralytics export', 'MediaPipe Tasks', 'input size', 'nano model'])

K.lesson('pre', 'Before and after the model', f'''
<h3>Getting into the frame</h3>
<p>You have a photo in landscape format and a square frame. You can stretch the photo until it fits, and then everybody has a thin face. Or you make it smaller until the width fits, and put grey strips above and below. The faces stay right.</p>
<p>The model wants 640 by 640. The camera gives 1,920 by 1,080. The second way is called letterbox.</p>
{run('letterbox')}
<p>Follow the numbers. 640 ÷ 1,920 = 0.3333. The height becomes 1,080 × 0.3333 = 360. 280 are missing, so 140 at the top and 140 at the bottom.</p>
<p>Now the model finds something: a box from (200, 220) to (300, 400). These are places in the square picture. On the screen you want to draw it in the large one. So go back: x is 200 ÷ 0.3333 = 600. With y you first have to take away the strip: (220 − 140) ÷ 0.3333 = 240. If you forget to subtract the 140, all the boxes hang too low. You will see this mistake in your own first project, and then you will think of this paragraph.</p>
<h3>Six people shout &ldquo;cat&rdquo;</h3>
<p>If you ask a class what is in the picture, not one child answers but ten, all at once. Everybody means the same cat. A detector does exactly this. For one cat it gives several boxes, slightly shifted.</p>
<p>So one has to tidy up. For this you need a measure of whether two boxes mean the same thing.</p>
{fx('Intersection over union', 'IoU = ' + frac('area of overlap', 'area of union'), '1 means the same box, 0 means no overlap.', key=True)}
<p>IoU is the overlap divided by everything that both cover together. An example: two boxes of 10 by 10, one shifted by 2 to the right. The overlap is 8 × 10 = 80. Together they cover 100 + 100 − 80 = 120. 80 ÷ 120 = 0.67. So quite similar. Two boxes that do not touch have 0, and two identical ones have 1.</p>
{viz('eanms')}
<p>The rule is called non maximum suppression, NMS, and it is simple. Take the box with the highest score. Delete all the others that overlap it by more than 0.5. Take the next best of the rest, and do the same. In the animation there are six boxes. The first with 0.92 stays, and two disappear, with 0.66 and 0.76 overlap. Then the one with 0.8 stays, and one disappears. Then there is one more with 0.35. So there are three left.</p>
<p>Move the control for the IoU to 0.9. Now almost nothing is similar enough any more, and the double boxes stay. Then very low, 0.1. Now two different cats that sit close together would become one. So there is no perfect value. In a crowd you take a higher one, and with single objects a lower one.</p>
{run('nms')}
<p>The program shows the same as numbers: with 0.5 two boxes remain, with 0.9 all five.</p>
{gotcha('Forgetting to map boxes back through the letterbox. The boxes then sit in the wrong place, shifted by the padding, and everyone blames the model.')}
''', kw=['letterbox', 'resize', 'normalise', 'NMS', 'non maximum suppression', 'IoU', 'intersection over union', 'post processing', 'box mapping'])

K.lesson('pipeline', 'Pipelines, streams and tracking', f'''
<h3>The car wash</h3>
<p>In a car wash three cars are inside at the same time. While one is being dried, the second is being washed, and the third is being soaped. Every car needs ten minutes, and still a clean one comes out every three to four.</p>
<p>If a camera works one step after another, it takes a picture, calculates, draws, and only then takes the next one. Meanwhile two of three helpers are always idle.</p>
{run('pipeline')}
<p>In the program the three steps together need 33 milliseconds, and the slowest of them 22. One after the other that makes 30 pictures per second. As a car wash it is 45, since every 22 milliseconds one is finished. The slowest station sets the pace. If you want to become faster, you have to improve precisely that one. Making one of the others faster brings nothing at all.</p>
<p>But notice the last line. Each single picture still takes 33 milliseconds from the camera to the screen. The car wash does not make washing any faster. For counting people this does not matter. For a robot that has to dodge, it is the only thing that counts. So always ask: do I need many pictures, or do I need them soon?</p>
{steps('An edge camera pipeline', [
    'Decode the video on the hardware decoder, not the CPU.',
    'Resize and letterbox on the GPU when possible.',
    'Run the int8 or float16 model on the NPU or GPU.',
    'Decode boxes, apply NMS if the model needs it, map boxes back.',
    'Track objects across frames and apply the business rule, such as counting.',
    'Send only events or counts, not video, to the server.'])}
<h3>A memory across pictures</h3>
<p>A detector has no memory. In each picture it sees everything for the first time. If a person is in 300 pictures, it reports 300 times &ldquo;person&rdquo;. If you count these, you have 300 visitors.</p>
<p>A tracker connects them. It notices where somebody was and in which direction they were walking. In the next picture it looks for the box that is closest to the expected place. This is how the person gets a number, say 17, and keeps it. If 17 crosses a line on the floor, you count one more.</p>
<p>This also saves work. A person moves perhaps 5 dots from one picture to the next. The tracker can guess that. So let the detector run only for every second or third picture, and let the tracker fill the gaps. From one device that manages one camera you then get one for two or three.</p>
<p>It becomes difficult if two people meet and cover each other. Then the tracker sometimes swaps the numbers. For counting this is usually no problem. If you absolutely have to know who is who, you need more, and you should ask first whether you are allowed to know it at all.</p>
<h3>The night is different</h3>
<p>One thing is forgotten in almost every project. The model was tested during the day. At night the camera makes the exposure time longer, and moving things become blurred. Rain leaves streaks on the lens, and a spider builds its web directly in front of it, because insects come to the light.</p>
<p>So plan for a sign of life. Once an hour the box reports: average brightness, number of detections, temperature, time per picture. If a camera that otherwise counts 80 bicycles an hour suddenly counts zero at noon, then somebody should go and look. In most cases it is the spider.</p>
''', kw=['pipelining', 'throughput', 'latency', 'DeepStream', 'GStreamer', 'tracking', 'SORT', 'multiple streams', 'hardware decoder'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run a webcam demo with a small detector.</p>',
    '<p>Export, letterbox, NMS, IoU, frames per second on a board.</p>',
    '<p>Pipelines, tracking, int8 on NPUs, many streams, field accuracy checks.</p>',
    '<p>New detector designs and vision accelerators.</p>')}
{grow('Run a demo.', 'Ship an edge camera product.', 'Design detectors and chips.')}
{deep('why NMS is hard for NPUs', '<p>NMS is a loop whose length depends on the data: how many boxes, how many overlap. NPUs love fixed size, regular maths. So NMS usually falls back to the CPU, which splits the graph. Models that predict one box per object directly remove that split.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;In the test pictures it had 95 per cent, so it works with my camera too.&rdquo; The test pictures were sharp, bright and taken at eye level. Your camera hangs at a height of three metres, looks down from above, and at 5 o&rsquo;clock the sun shines into it. Collect 200 pictures from your real camera at different times of day and test with these. It is often much less, and a few hundred of these pictures for further training usually bring it back.</p>
''', kw=['beginner', 'expert', 'NMS on NPU'])

K.lesson('recap', 'Chapter summary', f'''
<p>A camera gives 1,280 by 720, and the model wants 320 by 320. Calculate the scale, the new height and the strips. (0.25, 180, and 70 at the top and at the bottom.) The model reports a box from (80, 120) to (160, 200). Where is it in the original? (320, 200) to (640, 520). Then calculate the IoU of two boxes of 10 by 10, one shifted by 5: 50 ÷ 150 = 0.33. If everything is right, you can build a camera application without the boxes hanging in the wrong place.</p>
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
