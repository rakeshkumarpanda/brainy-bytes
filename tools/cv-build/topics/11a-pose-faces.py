# Chapter 6.5: human pose and faces. Keypoints and heatmaps, top-down and bottom-up pose (OpenPose, HRNet,
# YOLO pose), the OKS metric, face detection and landmarks, face recognition with embeddings (FaceNet, ArcFace),
# cosine similarity and thresholds, and privacy.
# Sources: Cao et al. CVPR 2017 (OpenPose, part affinity fields), Sun et al. CVPR 2019 (HRNet), COCO keypoint
# evaluation (OKS and per keypoint sigmas), docs.ultralytics.com/tasks/pose (yolo26n-pose.pt, checked December 2026),
# Schroff et al. 2015 (FaceNet), Deng et al. CVPR 2019 (ArcFace), docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html
# (YuNet and SFace, cosine threshold 0.363), artificialintelligenceact.eu/article/5 (EU AI Act Article 5),
# michiganpublic.org and abcnews.go.com reports on Williams v. City of Detroit (June 2024).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('heatmap', r'''
# Read a keypoint from a small heatmap: peak cell, quarter cell nudge, then back to image pixels
heat = [[0.01, 0.05, 0.08, 0.03, 0.01],
        [0.04, 0.30, 0.62, 0.20, 0.03],
        [0.06, 0.45, 0.91, 0.70, 0.05],
        [0.02, 0.15, 0.40, 0.25, 0.02],
        [0.00, 0.02, 0.05, 0.03, 0.01]]
stride = int(input("Stride of the heatmap (try 4): "))

best = max((v, r, c) for r, row in enumerate(heat) for c, v in enumerate(row))
v, r, c = best
print("peak", v, "at row", r, "column", c)

def at(rr, cc):
    return heat[rr][cc] if 0 <= rr < len(heat) and 0 <= cc < len(heat[0]) else 0

dx = 0.25 if at(r, c + 1) > at(r, c - 1) else -0.25 if at(r, c + 1) < at(r, c - 1) else 0
dy = 0.25 if at(r + 1, c) > at(r - 1, c) else -0.25 if at(r + 1, c) < at(r - 1, c) else 0
x = (c + dx + 0.5) * stride
y = (r + dy + 0.5) * stride
print("nudge", dx, dy, "-> keypoint at x =", x, "y =", y, "pixels")
''', stdin='4\n')

K.code('oks', r'''
# Object Keypoint Similarity for one person, as in COCO
from math import exp

sigmas = {"nose": 0.026, "left_shoulder": 0.079, "right_shoulder": 0.079,
          "left_wrist": 0.062, "right_wrist": 0.062, "left_hip": 0.107}
errors = {"nose": 5, "left_shoulder": 8, "right_shoulder": 6,
          "left_wrist": 12, "right_wrist": 10, "left_hip": 9}      # pixels between label and prediction
area = float(input("Person area s^2 in pixels^2 (try 20000, then 5000): "))

total = 0.0
for name, sig in sigmas.items():
    k = 2 * sig
    score = exp(-errors[name] ** 2 / (2 * area * k * k))
    total += score
    print(f"{name:15s} d = {errors[name]:3d}  score {score:.3f}")
print("OKS =", round(total / len(sigmas), 3))
''', stdin='20000\n')

K.code('facecos', r'''
# Face verification with cosine similarity between embeddings
from math import sqrt

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (sqrt(sum(x * x for x in a)) * sqrt(sum(y * y for y in b)))

enrolled = [0.12, 0.80, -0.30, 0.45]          # stored when the owner set up face unlock
probe_owner = [0.10, 0.75, -0.25, 0.50]       # a new photo of the owner
probe_stranger = [0.60, -0.10, 0.40, 0.30]    # someone else

thr = float(input("Threshold (try 0.6): "))
for name, probe in (("owner", probe_owner), ("stranger", probe_stranger)):
    s = cosine(enrolled, probe)
    print(f"{name:8s} similarity {s:.3f} ->", "unlock" if s >= thr else "stay locked")
''', stdin='0.6\n')

L_POSE = r'''
# Human pose with Ultralytics YOLO (pip install ultralytics), checked December 2026
from ultralytics import YOLO

model = YOLO("yolo26n-pose.pt")              # 17 COCO keypoints per person
r = model("https://ultralytics.com/images/bus.jpg")[0]
xy = r.keypoints.xy                          # shape (people, 17, 2) in pixels
for person, pts in enumerate(xy.tolist()):
    nose, left_wrist = pts[0], pts[9]        # index 0 is the nose, 9 the left wrist
    print(f"person {person}: nose {nose}, left wrist {left_wrist}")
r.save("pose.jpg")                           # draws boxes and skeletons
'''

L_FACE = r'''
# Face detection, 5 landmarks, alignment and recognition with OpenCV's YuNet and SFace models
# pip install opencv-python. Download face_detection_yunet_2021dec.onnx and face_recognition_sface_2021dec.onnx
# from the OpenCV model zoo (github.com/opencv/opencv_zoo), as the OpenCV DNN face tutorial explains.
import cv2 as cv

det = cv.FaceDetectorYN.create("face_detection_yunet_2021dec.onnx", "", (320, 320), 0.9, 0.3, 5000)
rec = cv.FaceRecognizerSF.create("face_recognition_sface_2021dec.onnx", "")

def embed(path):
    img = cv.imread(path)
    det.setInputSize((img.shape[1], img.shape[0]))
    _, faces = det.detect(img)               # each row: x, y, w, h, 5 landmarks (10 numbers), score
    if faces is None:
        raise ValueError("no face found in " + path)
    aligned = rec.alignCrop(img, faces[0])   # rotate and crop using the eye, nose and mouth landmarks
    return rec.feature(aligned)

a, b = embed("me_1.jpg"), embed("me_2.jpg")
score = rec.match(a, b, cv.FaceRecognizerSF_FR_COSINE)
print("cosine", round(score, 3), "same person" if score >= 0.363 else "different people")   # threshold from the tutorial
'''

K.lesson('keypoints', 'Keypoints and heatmaps', f'''
<p>A box says there is a person here. A <b>pose</b> says much more: where the nose, shoulders, elbows, wrists, hips, knees and ankles are. Each of those named points is a <b>keypoint</b>. Joining them with lines gives a stick figure, the <b>skeleton</b>. The COCO dataset defines 17 keypoints per person: nose, two eyes, two ears, two shoulders, two elbows, two wrists, two hips, two knees and two ankles. Each label also has a visibility flag, because an arm behind the back cannot be seen.</p>
{table(['Use', 'What the keypoints give'], [
    ['Fitness and physio apps', 'Count squats, measure knee angle, warn when the back bends'],
    ['Cricket and sport coaching', 'Bowling arm angle, batting stance, the body position at release'],
    ['Animation and games', 'Copy a real dancer\'s motion onto a cartoon character without a motion capture suit'],
    ['Safety at work', 'Detect a person who has fallen, or who lifts with a bent back'],
    ['Sign language and gestures', 'Hand keypoints (21 per hand in common models) turn movements into commands']])}
<h3>Why heatmaps and not two numbers</h3>
<p>The obvious design is a network that outputs (x, y) for each keypoint. It works, but early attempts trained poorly. The design that won is a <b>heatmap</b>: for each keypoint the network outputs a small image, often 4 times smaller than the input, that should glow where the keypoint is. The training target is a little Gaussian blob centred on the labelled point. At test time you take the brightest cell.</p>
{fxs(
    fx('Target heatmap', '<i>H</i>(<i>x</i>, <i>y</i>) = exp(−' + frac('(<i>x</i> − <i>x</i><sub>0</sub>)² + (<i>y</i> − <i>y</i><sub>0</sub>)²', '2σ²') + ')', '(<i>x</i><sub>0</sub>, <i>y</i><sub>0</sub>) is the labelled keypoint in heatmap cells. σ of 1 to 2 cells is common.', key=True),
    fx('Back to image pixels', '<i>x</i><sub>img</sub> = (<i>j</i> + δ + 0.5) × stride', '<i>j</i> is the peak column, δ a small sub pixel nudge such as ±0.25 toward the higher neighbour.', key=True))}
{viz('kpheat')}
<p>Heatmaps help for two reasons. First, they keep the output in the same layout as the image, so a convolutional network can use the same filters everywhere, just as in segmentation. Second, a heatmap can show doubt. If the network is unsure whether a wrist is here or there, it can light up both places a little, and training gently fixes it. A direct (x, y) output has to commit to one answer.</p>
{code('heatmap')}
{note('The heatmap is smaller than the image, so every cell is several pixels wide. Without the sub pixel nudge, the error can never be smaller than about half a cell. At stride 4 that is up to 2 pixels, which matters for small or far away people.', 'warn')}
''', kw=['pose estimation', 'keypoint', 'skeleton', 'COCO keypoints', '17 keypoints', 'visibility', 'heatmap', 'Gaussian target', 'argmax', 'sub pixel', 'stride'])

K.lesson('topdown', 'Top-down and bottom-up pose: HRNet, OpenPose and YOLO pose', f'''
<p>With one person in the photo, pose is easy: find the 17 keypoints. With a crowd, there is a puzzle. Which left wrist belongs to which person? There are two ways to solve it.</p>
{table(['', 'Top-down', 'Bottom-up'], [
    ['Order', 'First detect each person with a box, then find the keypoints inside each box', 'First find every keypoint in the whole image, then group them into people'],
    ['Famous example', 'HRNet (2019) on detected person crops', 'OpenPose (2017) with part affinity fields'],
    ['Speed with many people', 'Slower, the pose network runs once per person', 'Almost the same for 2 or 20 people'],
    ['Accuracy', 'Usually higher, each person is seen at a good size', 'Can be lower for small people'],
    ['Weak spot', 'If the detector misses a person, their pose is lost', 'Grouping can fail when people overlap']])}
<h3>OpenPose: limbs as arrows</h3>
<p>OpenPose (Cao and colleagues, Carnegie Mellon University, CVPR 2017) was the first real time multi person system that many people used. Besides a heatmap for each keypoint, it predicts <b>part affinity fields</b>: for each limb, such as the left forearm, a small field of 2D arrows that point along the limb from elbow to wrist. To decide which elbow joins which wrist, it checks how well the arrows along the straight line between them point in the same direction. Pairs that line up are joined.</p>
<h3>HRNet: never throw away resolution</h3>
<p>Most backbones shrink the image step by step and then try to grow it back, losing fine detail. HRNet (High Resolution Net, Sun and colleagues, CVPR 2019) keeps a high resolution branch running through the whole network, with lower resolution branches beside it, and keeps swapping information between them. Keypoints need precise positions, so keeping resolution pays off, and HRNet became the standard top-down pose model.</p>
<h3>YOLO pose: one network, one pass</h3>
<p>Modern real time systems often fold pose into the detector itself. Ultralytics YOLO pose models predict, for every person box, the 17 keypoints with a confidence for each, in the same single pass as the box. As of December 2026 the docs list <code>yolo26n-pose.pt</code> up to <code>yolo26x-pose.pt</code>, trained on COCO keypoints. Since each set of keypoints is attached to its own box, the grouping problem disappears.</p>
{setup('pose on your computer', [
    ('Install', '<code>pip install ultralytics</code> in a virtual environment. It brings PyTorch and OpenCV.'),
    ('First run', 'The listing downloads <code>yolo26n-pose.pt</code> (a few megabytes) and a test photo.'),
    ('Webcam', 'Use <code>model(source=0, show=True)</code> for live pose from your webcam. Press q to stop.'),
    ('Privacy', 'Pose needs no faces. If you record, keep only the keypoints and delete the video.')])}
{local('17 keypoints per person with YOLO pose', L_POSE, 'python', 'keypoints.xy gives pixel positions and keypoints.xyn gives positions from 0 to 1. Per keypoint confidence is in keypoints.data alongside x and y.')}
{lab('count your squats', '<p>Run pose on your webcam. Take keypoints 11 and 12 (the hips) and 13 and 14 (the knees). When the average hip y comes close to the average knee y, you are at the bottom of a squat. Count each time it goes down and back up. Then try to fool it by turning sideways, and see which keypoints become unsure.</p>')}
''', kw=['top-down pose', 'bottom-up pose', 'OpenPose', 'part affinity fields', 'HRNet', 'high resolution', 'YOLO pose', 'yolo26n-pose', 'multi person pose', 'grouping'])

K.lesson('oksmetric', 'Scoring pose: Object Keypoint Similarity', f'''
<p>For boxes we used IoU. For keypoints, COCO defines <b>Object Keypoint Similarity</b> (OKS), which plays the same role. For each visible keypoint, it measures how far the prediction is from the label, and turns the distance into a score between 0 and 1. Then it averages over the keypoints.</p>
{fx('OKS', 'OKS = ' + frac('Σ<sub><i>i</i></sub> exp(−<i>d</i><sub><i>i</i></sub>² ÷ (2 <i>s</i>² <i>k</i><sub><i>i</i></sub>²)) · [<i>v</i><sub><i>i</i></sub> &gt; 0]', 'Σ<sub><i>i</i></sub> [<i>v</i><sub><i>i</i></sub> &gt; 0]'), '<i>d</i><sub><i>i</i></sub> is the pixel distance, <i>s</i>² the area of the person, <i>k</i><sub><i>i</i></sub> = 2σ<sub><i>i</i></sub> a per keypoint constant, and only labelled keypoints (<i>v</i><sub><i>i</i></sub> &gt; 0) count.', key=True)}
<p>Two clever ideas sit inside. Dividing by the person\'s size <i>s</i> means a 10 pixel miss on a tiny far away person counts as much worse than on a large close up person. And each keypoint has its own tolerance σ<sub><i>i</i></sub>, measured from how much human labellers disagreed with each other. People place a nose very consistently, so its σ is small (0.026). Hips are hidden under clothes and placed less consistently, so their σ is large (0.107).</p>
{table(['Keypoint', 'COCO σ', 'Why'], [
    ['Nose', '0.026', 'Easy to see and place'],
    ['Eyes', '0.025', 'Small and clear'],
    ['Ears', '0.035', 'Often partly hidden by hair'],
    ['Shoulders', '0.079', 'The exact joint is under clothing'],
    ['Elbows', '0.072', 'Clear bend, but under sleeves'],
    ['Wrists', '0.062', 'Fairly clear'],
    ['Hips', '0.107', 'Hardest to place, under clothing'],
    ['Knees', '0.087', 'Under trousers'],
    ['Ankles', '0.089', 'Often hidden by shoes or other people']])}
{viz('oks')}
{steps('One keypoint by hand', [
    'A nose prediction is 5 pixels from its label. The person\'s area is s² = 20,000 pixels².',
    'k = 2 × 0.026 = 0.052, so k² = 0.002704.',
    '2 s² k² = 2 × 20,000 × 0.002704 = 108.16.',
    'Score = exp(−25 ÷ 108.16) = exp(−0.231) ≈ 0.794.',
    'Do this for every visible keypoint and average to get the OKS of the person.'])}
{code('oks')}
<p>Once you have OKS, pose AP is computed exactly like box AP: a predicted pose is a true positive if its OKS with an unmatched label is above a threshold. COCO reports AP averaged over OKS thresholds from 0.50 to 0.95 in steps of 0.05, plus AP at 0.50 and 0.75. In Ultralytics this appears as mAPpose50-95 and mAPpose50.</p>
''', kw=['OKS', 'object keypoint similarity', 'keypoint sigma', 'COCO evaluation', 'pose AP', 'mAPpose50-95', 'per keypoint tolerance', 'person area'])

K.lesson('facedet', 'Finding faces and their landmarks', f'''
<p>Face systems run in a pipeline, and each step has its own job. First <b>detect</b> every face with a box. Then find a few <b>landmarks</b> on each face, such as the eyes, the tip of the nose and the corners of the mouth. Then <b>align</b> the face: rotate and scale it so the eyes always sit at the same place. Only then <b>recognise</b> it. Alignment matters because recognition is far easier when every face is upright and the same size.</p>
{table(['Detector', 'Year', 'Idea', 'Still used for'], [
    ['Viola Jones (Haar cascades)', '2001', 'Many tiny brightness patterns checked in a cascade, very fast on old hardware', 'Simple tasks in OpenCV, cheap cameras'],
    ['MTCNN', '2016', 'Three small CNNs in a row, also outputs 5 landmarks', 'Older face pipelines'],
    ['RetinaFace', '2019', 'A single stage detector with landmark outputs', 'Accurate face cropping in research and industry'],
    ['BlazeFace (MediaPipe)', '2019', 'Tiny network built for phone GPUs', 'Selfie filters and phone apps'],
    ['YuNet (OpenCV)', '2021', 'Very small CNN detector with 5 landmarks, shipped with OpenCV', 'Laptops and small boards']])}
<p>The 5 landmark set (two eyes, nose tip, two mouth corners) is enough for alignment. Richer sets, such as the 68 point layout from the 300-W benchmark or the dense meshes used by phone face filters, trace the jaw, eyebrows and lips, which is what you need for makeup filters, lip reading or driver drowsiness detection.</p>
{fx('Alignment by similarity transform', '[<i>x</i>′, <i>y</i>′] = <i>s</i> <b>R</b>(θ) [<i>x</i>, <i>y</i>] + <b>t</b>', 'Choose scale <i>s</i>, rotation θ and shift <b>t</b> so the detected eye and mouth points land on fixed template positions. A similarity transform keeps the face shape, it does not stretch it.', key=True)}
{steps('Levelling a tilted face', [
    'Left eye at (100, 120), right eye at (160, 100). The line between them rises by 20 over 60 pixels.',
    'Tilt angle = atan(−20 ÷ 60) ≈ −18.4°. Rotating by +18.4° makes the eyes level.',
    'Eye distance = √(60² + 20²) ≈ 63.2 pixels. If the template wants 40 pixels, scale by 40 ÷ 63.2 ≈ 0.63.',
    'Shift so the eye midpoint lands on the template spot, then crop a fixed size, for example 112 × 112.'])}
{note('Detectors trained mostly on frontal, well lit adult faces miss more often on side views, dark images, masks and children. Always test your detector on the faces your product will really see.', 'warn')}
''', kw=['face detection', 'Viola Jones', 'Haar cascade', 'MTCNN', 'RetinaFace', 'BlazeFace', 'MediaPipe', 'YuNet', 'facial landmarks', '5 point landmarks', '68 landmarks', 'face alignment', 'similarity transform'])

K.lesson('facerec', 'Face recognition with embeddings', f'''
<p>A face recognition network does not learn a list of names. It learns to turn any aligned face into an <b>embedding</b>, a list of numbers (often 128 or 512 of them), such that photos of the same person give nearby lists and photos of different people give distant ones. That way it works for people it has never seen in training. To add a new person, you store one embedding. Nothing is retrained.</p>
{table(['Task', 'Question', 'How it is done'], [
    ['Verification (1 to 1)', 'Is this the same person as the stored one?', 'Compare two embeddings with a threshold. Phone face unlock, airport e-gates'],
    ['Identification (1 to many)', 'Who is this, out of N people?', 'Find the closest stored embedding, then check it passes the threshold'],
    ['Clustering', 'Which photos show the same people?', 'Group embeddings by closeness, as in photo gallery apps']])}
{fxs(
    fx('Cosine similarity', 'cos(<b>a</b>, <b>b</b>) = ' + frac('<b>a</b> · <b>b</b>', '‖<b>a</b>‖ ‖<b>b</b>‖'), '1 means the same direction, 0 unrelated, −1 opposite. Most face systems normalise embeddings to length 1 and compare by cosine.', key=True),
    fx('Decision', 'same person ⟺ cos(<b>a</b>, <b>b</b>) ≥ <i>t</i>', 'The threshold <i>t</i> is chosen on a test set. OpenCV\'s SFace tutorial uses 0.363 for its model.', key=True))}
<h3>How the embedding is trained</h3>
<p><b>FaceNet</b> (Schroff and colleagues, Google, 2015) used a <b>triplet loss</b>: take an anchor photo, a photo of the same person and a photo of someone else, and push the distance to the same person below the distance to the other person by a margin. It works, but picking good triplets is fiddly. <b>ArcFace</b> (Deng and colleagues, CVPR 2019) made training simpler and stronger. It trains an ordinary classifier over thousands of identities, but on a sphere. Both the embedding and each identity\'s weight vector are normalised, so the logit is s cos θ, where θ is the angle between them. ArcFace then adds a margin <i>m</i> to the angle of the true identity during training. To still win, the network must squeeze every photo of a person tightly around that person\'s direction.</p>
{fx('ArcFace logit for the true class', '<i>s</i> · cos(θ<sub><i>y</i></sub> + <i>m</i>)', 'The paper uses a scale <i>s</i> = 64 and a margin <i>m</i> = 0.5 radians (about 28.6°). The other classes keep <i>s</i> cos θ<sub><i>j</i></sub>.', key=True)}
{viz('arcmargin')}
<h3>One threshold, two mistakes</h3>
<p>A <b>false accept</b> lets a stranger in. A <b>false reject</b> turns the real owner away. Raising the threshold lowers false accepts and raises false rejects. A banking app will choose a high threshold and ask the user to try again. A photo gallery that groups your holiday pictures can be much more relaxed. Systems are described by their false reject rate at a fixed false accept rate, for example 1 in 10,000.</p>
{viz('facematch')}
{code('facecos')}
{local('Detect, align and match faces with OpenCV', L_FACE, 'python', 'YuNet gives a box, five landmarks and a score per face. alignCrop uses the landmarks to level and crop the face before SFace makes its embedding.')}
''', kw=['face recognition', 'face verification', 'face identification', 'embedding', 'cosine similarity', 'threshold', 'FaceNet', 'triplet loss', 'ArcFace', 'angular margin', 'false accept', 'false reject', 'SFace'])

K.lesson('privacy', 'Faces, bias and privacy', f'''
<p>A face is not like a password. You cannot change it after a leak, you show it to every camera you pass, and it can reveal who you are to strangers. That makes face recognition one of the most sensitive tools in computer vision. Engineers need to know where the lines are.</p>
{scene('a wrongful arrest in Detroit', '<p>In January 2020, police in Detroit arrested Robert Williams at his home, in front of his wife and young daughters. He was accused of stealing watches from a shop two years earlier. According to reports on the case, the key evidence was a facial recognition match between an old driving licence photo of Williams and grainy shop camera footage of the real thief. He was not the thief, and the charges were dropped. In June 2024 the city settled his lawsuit, agreeing to pay 300,000 dollars and to change its rules: a facial recognition match can now only be used as a lead, never as the sole basis for naming someone a suspect, and defence lawyers must be told when the technology was used. The lesson for engineers is not only that models make errors. It is that a similarity score from blurry footage was treated as an identification. The threshold, the image quality and the human process around the model all matter.</p>')}
<h3>Bias</h3>
<p>A face model is only as fair as its data and its tests. If some groups of people are rare in the training set or the test set, error rates can differ between groups, and an overall accuracy number hides that. Good practice is to report false accept and false reject rates separately for groups such as age, sex and skin tone, on test photos taken in realistic conditions, and to set thresholds that keep the worst group acceptable, not just the average.</p>
<h3>The law in Europe</h3>
<p>The EU AI Act, whose Article 5 prohibitions apply from 2 February 2025, bans several face related uses outright. These include systems that build facial recognition databases by untargeted scraping of face images from the internet or CCTV, systems that infer emotions of people at work or in education (except for medical or safety reasons), and biometric categorisation that deduces sensitive traits such as race or religion. Real time remote biometric identification in public spaces for law enforcement is banned except for a short list of serious cases with prior authorisation. Other countries have their own rules, and many cities and companies have stricter policies.</p>
{table(['If you build...', 'Do this'], [
    ['Face unlock on a device', 'Keep the embedding on the device, never upload the face. Offer a non face fallback.'],
    ['Attendance or access control', 'Get clear consent, offer an alternative, delete embeddings when people leave.'],
    ['Photo grouping', 'Run it on the device or in the user\'s own account. Never match against outside databases.'],
    ['Anything for police or security', 'A match is a lead to be checked by people, not an identification. Record image quality and the score.'],
    ['Analytics in shops', 'Count with pose or body boxes. You almost never need identities.']])}
{ladder(
    '<p>A pose model finds the joints of a body, like dots on a stick figure. A face model turns a face into a list of numbers, so two photos of the same person give similar lists. Faces are private, so they must be used carefully and only with permission.</p>',
    '<p>Keypoints are predicted as heatmaps and read by argmax with a sub pixel nudge. Top-down pose (HRNet) detects people first, bottom-up pose (OpenPose) finds keypoints first and groups them. OKS scores keypoints with exp(−d² ÷ 2s²k²). Faces are detected, aligned with landmarks, embedded, and compared by cosine similarity against a threshold.</p>',
    '<p>OKS normalises by object scale and per keypoint labelling noise (σ from 0.025 for eyes to 0.107 for hips), and pose AP averages over OKS thresholds 0.50 to 0.95. ArcFace adds an additive angular margin m to the target logit, s·cos(θ + m), which gives more compact identity clusters than SoftMax or triplet loss. Verification is reported as false reject rate at a fixed false accept rate.</p>',
    '<p>Research directions include whole body pose with hands and face, 3D pose and mesh recovery from one camera, pose in crowds and in sport, fairness audits of face recognition across demographic groups, privacy preserving recognition (on device templates, template protection), and the legal limits set by laws such as the EU AI Act.</p>')}
''', kw=['privacy', 'biometrics', 'bias', 'fairness', 'false match', 'wrongful arrest', 'EU AI Act', 'Article 5', 'consent', 'on device', 'emotion recognition ban'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'How many keypoints does the COCO dataset define for a person?', ['5', '17', '21', '68'], 1,
       'Nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles.', '1 nose + 2 eyes + 2 ears + 2 shoulders + 2 elbows + 2 wrists + 2 hips + 2 knees + 2 ankles = 17.')
K.quiz('e', 'What does a pose network usually output for each keypoint?', ['A class name', 'A heatmap that glows where the keypoint is', 'A bounding box', 'A text description'], 1,
       'An image per keypoint.', 'Each keypoint gets a heatmap whose peak marks its position. The target is a small Gaussian blob.')
K.quiz('e', 'In face verification, what does a high cosine similarity between two embeddings mean?', ['Different people', 'Probably the same person', 'The photos are blurry', 'Nothing'], 1,
       '1 means the same direction.', 'Embeddings of the same person point in nearly the same direction, so their cosine is close to 1.')
K.quiz('m', 'What is the main difference between top-down and bottom-up pose?', ['Top-down uses colour', 'Top-down finds people first then keypoints, bottom-up finds all keypoints first then groups them', 'Bottom-up needs no network', 'They are the same'], 1,
       'Which comes first: people or points?', 'Top-down runs a person detector and then a pose network per box. Bottom-up finds every keypoint and assembles people afterwards.')
K.quiz('m', 'What are part affinity fields in OpenPose?', ['Face landmarks', 'Small fields of 2D arrows along each limb, used to decide which keypoints belong together', 'Bounding boxes for arms', 'A loss function'], 1,
       'Arrows from elbow to wrist.', 'Joining an elbow to a wrist is scored by how well the arrows along the line between them point the same way.')
K.quiz('m', 'Why does OKS divide by the person\'s size?', ['To make it faster', 'So a pixel error on a small far away person counts more than the same error on a large close person', 'Because COCO images are small', 'It does not'], 1,
       'Ten pixels on a giant or on a dot.', 'The tolerance scales with s, so OKS measures error relative to the person, not in raw pixels.')
K.quiz('m', 'Why is the nose σ in OKS much smaller than the hip σ?', ['Noses are bigger', 'Human labellers place noses very consistently, while hips are hidden by clothing and vary more', 'Hips are less important', 'It is random'], 1,
       'Where do the σ values come from?', 'The per keypoint σ values were set from how much different labellers disagreed on the same keypoint.')
K.quiz('h', 'What does face alignment do before recognition?', ['Changes the colour', 'Rotates, scales and shifts the face using landmarks so the eyes and mouth sit at fixed places', 'Detects the face', 'Removes the background only'], 1,
       'Make every face look the same way.', 'A similarity transform from 5 landmarks to a template removes tilt and size changes, which makes the embedding much more reliable.')
K.quiz('h', 'In ArcFace, what is added during training?', ['A margin to the distance in pixels', 'An angular margin m to the angle of the true class, so its logit becomes s·cos(θ + m)', 'More layers', 'Dropout on the embedding'], 1,
       'Additive angular margin.', 'Adding m to θ makes the true class harder to win, which forces tighter clusters per identity.')
K.quiz('h', 'A bank raises its face verification threshold. What happens?', ['Both errors fall', 'False accepts fall and false rejects rise', 'False accepts rise', 'Nothing changes'], 1,
       'A higher bar for saying yes.', 'Fewer strangers pass, but more genuine users fail to pass and must retry.')
K.quiz('x', 'Why does a 4 × downsampled heatmap need a sub pixel step?', ['To save memory', 'Taking only the peak cell limits accuracy to the cell grid, an error of up to about half a cell, which is 2 pixels at stride 4', 'Because heatmaps are noisy', 'To find more people'], 1,
       'How wide is one cell in image pixels?', 'A cell covers 4 pixels. Nudging toward the higher neighbour (or fitting a small curve) recovers position between cells.')
K.quiz('x', 'Under the EU AI Act Article 5 (applying from 2 February 2025), which use is prohibited?', ['Face unlock on your own phone', 'Building a facial recognition database by untargeted scraping of face images from the internet or CCTV', 'Counting people with body boxes', 'Blurring faces in video'], 1,
       'Scraping without a target.', 'Article 5 bans creating or expanding facial recognition databases through untargeted scraping, among other prohibited practices.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A heatmap with stride 4 peaks at column 14. Without a nudge, what x pixel does that give?', '58', 'x = (j + 0.5) × stride.',
       ['j = 14.', '14 + 0.5 = 14.5.', eq('14.5 × 4 = 58')], check=58)
K.calc('e', 'Same peak, but the right neighbour is higher, so nudge by +0.25 cells. What is x now?', '59', 'x = (j + 0.25 + 0.5) × stride.',
       ['14 + 0.25 + 0.5 = 14.75.', 'Multiply by the stride 4.', eq('14.75 × 4 = 59')], check=59)
K.calc('e', 'A face embedding is [0.6, 0.8]. What is its length?', '1', '√(0.6² + 0.8²).',
       ['0.36 + 0.64 = 1.', 'Square root.', eq('√1 = 1'), 'It is already normalised, as face embeddings usually are.'], check=1)
K.calc('m', 'What is the cosine similarity of [0.6, 0.8] and [0.8, 0.6]?', '0.96', 'Dot product of unit vectors.',
       ['0.6 × 0.8 = 0.48.', '0.8 × 0.6 = 0.48.', eq('0.48 + 0.48 = 0.96')], check=0.96, tol=1e-9)
K.calc('m', 'For the COCO nose, σ = 0.026. What is k = 2σ, and k²? Give k² to six decimals.', '0.002704', 'Square of 0.052.',
       ['k = 2 × 0.026 = 0.052.', 'k² = 0.052 × 0.052.', eq('k² = 0.002704')], check=0.002704, tol=1e-9)
K.calc('m', 'Nose error d = 5 px, person area s² = 20,000. What is its OKS score? Give three decimals.', '0.794', 'exp(−d² ÷ (2s²k²)).',
       ['2 s² k² = 2 × 20,000 × 0.002704 = 108.16.', 'd² = 25, and 25 ÷ 108.16 ≈ 0.2311.', eq('exp(−0.2311) ≈ 0.794')], check=2.718281828 ** (-25 / 108.16), tol=0.0006)
K.calc('m', 'Same nose error, but the person is far away with s² = 5,000. What is the score now? Give three decimals.', '0.397', 'Recompute 2s²k².',
       ['2 × 5,000 × 0.002704 = 27.04.', '25 ÷ 27.04 ≈ 0.9246.', eq('exp(−0.9246) ≈ 0.397'), 'The same 5 pixels count as a much bigger mistake on a small person.'], check=2.718281828 ** (-25 / 27.04), tol=0.0006)
K.calc('h', 'Five keypoints score 0.9, 0.8, 0.95, 0.6 and 0.75. What is the OKS?', '0.8', 'Average over the visible keypoints.',
       ['Sum: 0.9 + 0.8 + 0.95 + 0.6 + 0.75 = 4.0.', 'Divide by 5.', eq('OKS = 0.8')], check=0.8, tol=1e-9)
K.calc('h', 'A face is tilted: left eye (100, 120), right eye (160, 100). What is the distance between the eyes? Give one decimal.', '63.2', '√(Δx² + Δy²).',
       ['Δx = 60, Δy = −20.', '60² + 20² = 3,600 + 400 = 4,000.', eq('√4,000 ≈ 63.2 pixels')], check=4000 ** 0.5, tol=0.06)
K.calc('h', 'ArcFace with s = 64, θ = 30° and m = 30°. What is the true class logit s·cos(θ + m)?', '32', 'cos 60°.',
       ['θ + m = 60°.', 'cos 60° = 0.5.', eq('64 × 0.5 = 32'), 'Without the margin it would be 64 × cos 30° ≈ 55.4.'], check=32, tol=1e-6)
K.calc('h', 'At a threshold, 6 of 2,000 impostor pairs pass and 30 of 1,000 genuine pairs fail. What is the false accept rate in percent?', '0.3', 'Passing impostors ÷ all impostors.',
       ['6 ÷ 2,000 = 0.003.', 'As a percentage.', eq('0.3%'), 'The false reject rate is 30 ÷ 1,000 = 3%.'], check=0.3, tol=1e-9)
K.calc('x', 'A top-down pose model takes 4 ms per person after a 10 ms detector. How long for a frame with 12 people?', '58', 'Detector once, pose once per person.',
       ['Pose: 12 × 4 = 48 ms.', 'Plus the detector: 10 ms.', eq('48 + 10 = 58 ms'), 'That is under 20 frames per second. A bottom-up or YOLO pose model would cost about the same for 1 or 12 people.'], check=58)

# ---------------------------------------------------------------- assignments
K.assign('heat_peak', 'e', 'Peak of a heatmap in image pixels',
         '<p>Write <code>peak_to_pixels(heat, stride)</code>. Find the cell (row r, column c) with the highest value (the first one if there is a tie) and return <code>((c + 0.5) * stride, (r + 0.5) * stride)</code>.</p>',
         '''
def peak_to_pixels(heat, stride):
    # your code here
    pass
''', [('peak_to_pixels([[0, 0.2], [0.9, 0.1]], 4)', (2.0, 6.0)), ('peak_to_pixels([[0.1, 0.5, 0.2]], 8)', (12.0, 4.0)), ('peak_to_pixels([[1, 1], [0, 0]], 2)', (1.0, 1.0))],
         '''
def peak_to_pixels(heat, stride):
    best = None
    for r, row in enumerate(heat):
        for c, v in enumerate(row):
            if best is None or v > best[0]:
                best = (v, r, c)
    _, r, c = best
    return ((c + 0.5) * stride, (r + 0.5) * stride)
''', 'Loop over rows and columns, keep the best value and its position.',
         '<p>The +0.5 moves from the corner of a cell to its centre. Forgetting it shifts every keypoint by half a cell, a classic off by one bug in pose code.</p>')
K.assign('oks_person', 'm', 'OKS for one person',
         '<p>Write <code>oks(errors, sigmas, area, visible)</code>. All three lists have one value per keypoint. For each keypoint with <code>visible[i]</code> true, the score is exp(−d² ÷ (2·area·(2σ)²)). Return the average over visible keypoints, rounded to 3 decimals, or 0.0 if none is visible.</p>',
         '''
from math import exp

def oks(errors, sigmas, area, visible):
    # your code here
    pass
''', [('oks([5], [0.026], 20000, [True])', 0.794), ('oks([0, 50], [0.026, 0.107], 20000, [True, False])', 1.0), ('oks([5, 5], [0.026, 0.026], 20000, [False, False])', 0.0)],
         '''
from math import exp

def oks(errors, sigmas, area, visible):
    scores = []
    for d, s, v in zip(errors, sigmas, visible):
        if v:
            k = 2 * s
            scores.append(exp(-d * d / (2 * area * k * k)))
    return round(sum(scores) / len(scores), 3) if scores else 0.0
''', 'Skip invisible keypoints entirely: they add nothing to the top or the bottom of the average.',
         '<p>The second test shows why visibility matters: a hidden hip with a big error does not lower the score, because it was never labelled.</p>')
K.assign('verify_face', 'e', 'Verify a face',
         '<p>Write <code>verify(a, b, thr)</code> that returns <code>(similarity, decision)</code>: the cosine similarity of the two embeddings rounded to 3 decimals, and True if it is at least <code>thr</code>.</p>',
         '''
from math import sqrt

def verify(a, b, thr):
    # your code here
    pass
''', [('verify([0.6, 0.8], [0.8, 0.6], 0.9)', (0.96, True)), ('verify([1, 0], [0, 1], 0.3)', (0.0, False)), ('verify([2, 0], [1, 0], 0.99)', (1.0, True))],
         '''
from math import sqrt

def verify(a, b, thr):
    dot = sum(x * y for x, y in zip(a, b))
    s = dot / (sqrt(sum(x * x for x in a)) * sqrt(sum(y * y for y in b)))
    s = round(s, 3)
    return (s, s >= thr)
''', 'Divide the dot product by both lengths.',
         '<p>The last test shows that cosine ignores length: [2, 0] and [1, 0] point the same way. That is why embeddings are compared by direction.</p>')
K.assign('far_frr', 'h', 'False accept and false reject rates',
         '<p>Write <code>rates(genuine, impostor, thr)</code>. <code>genuine</code> holds similarity scores of same person pairs and <code>impostor</code> of different person pairs. Accept when score ≥ thr. Return <code>(far, frr)</code> as fractions rounded to 3 decimals.</p>',
         '''
def rates(genuine, impostor, thr):
    # your code here
    pass
''', [('rates([0.9, 0.8, 0.3, 0.7], [0.1, 0.5, 0.2, 0.0], 0.4)', (0.25, 0.25)), ('rates([0.9, 0.8], [0.1, 0.2], 0.5)', (0.0, 0.0)), ('rates([0.6], [0.6], 0.6)', (1.0, 0.0))],
         '''
def rates(genuine, impostor, thr):
    far = sum(1 for s in impostor if s >= thr) / len(impostor)
    frr = sum(1 for s in genuine if s < thr) / len(genuine)
    return (round(far, 3), round(frr, 3))
''', 'Count impostors that pass and genuine pairs that fail.',
         '<p>The last test is a tie at exactly the threshold: with ≥, the impostor is let in. Small details like ≥ against &gt; matter when you report error rates.</p>')

K.must('Keypoints and heatmaps', 'COCO pose has 17 keypoints. Networks predict one Gaussian heatmap per keypoint, take the peak, nudge by a sub pixel step and multiply by the stride: x = (j + δ + 0.5) × stride.')
K.must('Top-down and bottom-up', 'Top-down: detect people, then pose per box (HRNet), accurate but cost grows with people. Bottom-up: all keypoints, then group (OpenPose with part affinity fields). YOLO pose predicts keypoints per box in one pass.')
K.must('OKS', 'OKS = mean over visible keypoints of exp(−d² ÷ (2s²k²)), k = 2σ, s² the person area. Nose σ 0.026, hips 0.107. Pose AP averages over OKS 0.50 to 0.95.')
K.must('Face pipeline', 'Detect, find 5 landmarks, align with a similarity transform, embed, compare with cosine similarity against a threshold. ArcFace trains with s·cos(θ + m), s = 64, m = 0.5 rad.')
K.must('Errors and privacy', 'Raising the threshold lowers false accepts and raises false rejects. Report both, per group. A match is a lead, not an identification. EU AI Act Article 5 bans untargeted face scraping and more, from 2 February 2025.')

T = K.topic(
    slug='pose-faces', topic='pose', step=(6, 'Finding objects', 'cv-detection', 'Object detection from the ground up: anchors, losses, duplicate removal, the main architectures and how detectors are scored.', 'College and masters'),
    title='Human pose, keypoints and faces', short='Pose and faces', badge='6.5', minutes=55, added='2026-12-24',
    lead='Find the 17 joints of every person with heatmaps, compare top-down HRNet with bottom-up OpenPose and one pass YOLO pose, score poses with OKS, then detect, align and recognise faces with embeddings, ArcFace and a threshold, and learn where the privacy lines are.',
    desc='Keypoints and skeletons, heatmap targets and sub pixel decoding, top-down and bottom-up pose, OpenPose part affinity fields, HRNet, YOLO pose, OKS and pose AP, face detection, landmarks and alignment, FaceNet and ArcFace embeddings, cosine similarity, false accept and false reject rates, bias and the EU AI Act.',
    summary='Heatmap keypoints, top-down and bottom-up pose, OKS, face detection and alignment, embeddings with ArcFace, thresholds and privacy.',
    keywords=['pose estimation', 'keypoints', 'heatmap', 'OpenPose', 'HRNet', 'YOLO pose', 'OKS', 'face detection', 'facial landmarks', 'face alignment', 'face recognition', 'ArcFace', 'cosine similarity', 'false accept rate', 'privacy'],
    recap='<p>Pose models predict a heatmap per keypoint and read its peak. Top-down methods find people first, bottom-up methods find joints first, and OKS scores them relative to the person\'s size. Face systems detect, align, embed and compare with a cosine threshold that trades false accepts for false rejects, and because faces are personal, they come with real legal and ethical limits.</p>')
