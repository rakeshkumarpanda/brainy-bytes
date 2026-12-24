# Chapter 3.3: two view geometry and depth. Disparity and Z = fB/d, depth resolution, epipolar geometry, the
# essential and fundamental matrices, the eight point algorithm (with Hartley normalisation) and the five point
# solver, rectification, block matching and semi global matching, and monocular depth networks.
# Sources: Hartley and Zisserman, Multiple View Geometry (2nd ed.), chapters 9 to 11, Longuet-Higgins 1981 (Nature,
# the essential matrix and eight points), Hartley 1997 (In defence of the eight point algorithm), Nister 2004
# (five point), Hirschmuller 2008 (semi global matching, TPAMI), Szeliski 2nd ed. chapter 12. OpenCV docs:
# findFundamentalMat (default FM_RANSAC, threshold 3, confidence 0.99), findEssentialMat (RANSAC, prob 0.999,
# threshold 1.0), recoverPose, reprojectImageTo3D, StereoSGBM (numDisparities divisible by 16, blockSize odd, 3 to
# 11 suggested, P1 = 8 cn b², P2 = 32 cn b², uniquenessRatio 5 to 15, speckle window 50 to 200, disparity scaled by
# 16 through DISP_SCALE). Google Research blog, Portrait mode on the Pixel 2 (October 2017): dual pixel views less
# than 1 mm apart, combined with a person segmentation network. Subaru press release, 14 March 2012: EyeSight uses
# two cameras at the top of the windshield and processes stereo images. Depth Anything V2 model card (arXiv
# 2406.09414, 13 June 2024, Apache 2.0 for the small model, transformers depth-estimation pipeline), Depth Anything
# 3 repository (released 14 November 2025, predicts depth and camera poses from any number of views).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('depth', r'''
# Depth from disparity, Z = f B / d, and how fast the error grows with distance
f, B = [float(v) for v in input("focal length in pixels and baseline in metres: ").split()]
print(" disparity d (px)   depth Z (m)   if d is off by 1 px")
for d in [64, 32, 16, 8, 4, 2]:
    Z = f * B / d
    Z_off = f * B / (d - 1)
    print(f"{d:10d}        {Z:8.2f}        {Z_off - Z:+.2f} m")
print("halving d doubles Z, and the error grows with Z squared: dZ is about Z * Z / (f * B) per pixel")
''', stdin='700 0.12\n')

K.code('epipolar', r'''
# Build E = [t]x R for a two camera rig and check the epipolar constraint x2' E x1 = 0
from math import cos, sin, radians

a = radians(float(input("right camera turned in by (degrees): ")))
B = 0.2                                               # cameras 20 cm apart, right camera at (B, 0, 0)
c, s = cos(a), sin(a)
R = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
t = [-c * B, 0.0, s * B]                              # t = -R C
# E = [t]x R, written out by hand
E = [[-t[2] * R[1][0] + t[1] * R[2][0], -t[2] * R[1][1] + t[1] * R[2][1], -t[2] * R[1][2] + t[1] * R[2][2]],
     [t[2] * R[0][0] - t[0] * R[2][0], t[2] * R[0][1] - t[0] * R[2][1], t[2] * R[0][2] - t[0] * R[2][2]],
     [-t[1] * R[0][0] + t[0] * R[1][0], -t[1] * R[0][1] + t[0] * R[1][1], -t[1] * R[0][2] + t[0] * R[1][2]]]

def view2(X):                                         # normalised coordinates in the right camera
    x = c * X[0] + s * X[2] + t[0]
    y = X[1]
    z = -s * X[0] + c * X[2] + t[2]
    return [x / z, y / z, 1.0]

def residual(p, q):                                   # q' E p
    l = [E[0][0] * p[0] + E[0][1] * p[1] + E[0][2], E[1][0] * p[0] + E[1][1] * p[1] + E[1][2], E[2][0] * p[0] + E[2][1] * p[1] + E[2][2]]
    return q[0] * l[0] + q[1] * l[1] + l[2], l

X = [0.3, -0.1, 2.5]                                  # a point 2.5 m in front of the left camera
x1 = [X[0] / X[2], X[1] / X[2], 1.0]
x2 = view2(X)
wrong = view2([0.1, 0.2, 3.0])                        # the image of some other point
r_true, l = residual(x1, x2)
r_wrong, _ = residual(x1, wrong)
print("true match:  x2' E x1 =", round(r_true, 6) + 0.0)
print("wrong match: x2' E x1 =", round(r_wrong, 6))
print(f"epipolar line in the right view: {l[0]:.4f} x + {l[1]:.4f} y + {l[2]:.4f} = 0")
''', stdin='5\n')

K.code('blockmatch', r'''
# 1D block matching: slide a window from the left row along the right row and keep the smallest SAD
left  = [10, 10, 12, 80, 90, 85, 20, 15, 60, 62, 61, 11, 10, 10, 10, 10]
right = [12, 80, 90, 85, 20, 15, 60, 62, 61, 11, 10, 10, 10, 10, 10, 10]   # everything moved 2 pixels left
r = int(input("window radius: "))
x = 5                                                   # the pixel we match in the left row
best = None
for d in range(0, 5):
    if x - d - r < 0:
        break
    sad = sum(abs(left[x + k] - right[x - d + k]) for k in range(-r, r + 1))
    print(f"d = {d}: SAD = {sad}")
    if best is None or sad < best[1]:
        best = (d, sad)
print("disparity at x =", x, "is", best[0])
''', stdin='1\n')

# ---------------------------------------------------------------- lessons
K.lesson('twoeyes', 'Two eyes, one depth: disparity and Z = fB ÷ d', f'''
<p>Hold a thumb up at arm's length. Close your left eye, then your right. The thumb jumps sideways against the far wall, while the wall itself hardly moves. The jump is called <b>disparity</b>, and your brain turns it into depth all day long. Near things jump a lot, far things hardly at all. Chapter 3.2 showed that one camera loses depth. Two cameras a known distance apart get it back.</p>
<p>Put two identical cameras side by side, looking the same way, a distance <i>B</i> apart. That distance is the <b>baseline</b>. A point at depth <i>Z</i> lands at x<sub>L</sub> = f X ÷ Z in the left picture and at x<sub>R</sub> = f (X − B) ÷ Z in the right one. Subtract, and X cancels out.</p>
{fxs(
    fx('Depth from disparity', '<i>d</i> = <i>x</i><sub>L</sub> − <i>x</i><sub>R</sub> = ' + frac('<i>f B</i>', '<i>Z</i>') + ', &nbsp; so &nbsp; <i>Z</i> = ' + frac('<i>f B</i>', '<i>d</i>'), 'f in pixels, B in metres, d in pixels, Z in metres. Only true for two parallel cameras, which rectification (lesson 4) arranges.', key=True),
    fx('Depth resolution', 'Δ<i>Z</i> ≈ ' + frac('<i>Z</i><sup>2</sup>', '<i>f B</i>') + ' Δ<i>d</i>', 'An error of one pixel in d costs Z² ÷ fB metres. Doubling the distance makes the depth error four times bigger.'))}
{viz('geo-disparity')}
{code('depth')}
<p>The two formulas explain almost every stereo design choice. A wider baseline or a longer focal length gives bigger disparities and finer depth, which is why stereo cameras on cars are spread across the windscreen. But a wide baseline also makes the two views look more different, so matching gets harder and close objects may be seen by one camera only. Far away, disparities shrink towards zero and depth gets very uncertain, so every stereo system has a useful range.</p>
{scene('portrait mode with less than a millimetre of baseline', '<p>In October 2017 Google explained how the Pixel 2 made its blurred background portraits with a single rear camera. Each pixel of its sensor is split into two halves that look through opposite sides of the lens. So one shot is really two pictures, taken from viewpoints less than 1 mm apart, about the width of the lens. That is a tiny baseline, so the disparities are tiny too, and the phone takes a burst of shots and averages them before matching. It also runs a neural network that finds the person, and combines that mask with the stereo depth to decide how much to blur each pixel. Other phones of the time used two separate cameras for the same job. The geometry is the one on this page, squeezed into a few millimetres.</p>')}
{note('Z = fB ÷ d is the same similar triangles rule as the pinhole camera, used twice. If you know any three of f, B, d and Z you can find the fourth.', 'tip')}
''', kw=['stereo', 'disparity', 'baseline', 'depth', 'Z = fB/d', 'depth from disparity', 'depth resolution', 'binocular vision', 'parallax', 'portrait mode', 'dual pixel', 'stereo camera'])

K.lesson('epipolar', 'Epipolar geometry: the match lies on a line', f'''
<p>To use Z = fB ÷ d you need to know which pixel in the right picture shows the same point as a pixel in the left one. Searching the whole picture would be slow and full of mistakes. Geometry cuts the search down from a whole picture to a single line.</p>
<p>Pick a pixel in the left picture. The 3D point that made it lies somewhere along the ray from the left camera through that pixel, at a depth we do not know yet. Now look at that ray from the right camera. A line in 3D seen by a camera is a line in the picture. So all the possible matches line up along one line in the right picture, the <b>epipolar line</b>. The real match must be on it.</p>
{steps('The names', [
    '<b>Baseline:</b> the line joining the two camera centres.',
    '<b>Epipolar plane:</b> the plane through both camera centres and the 3D point. Every point has one.',
    '<b>Epipolar lines:</b> where that plane cuts each picture. A point on one line can only match a point on the other.',
    '<b>Epipoles:</b> where the baseline pierces each picture, the image of the centre of the other camera. Every epipolar line passes through the epipole.'])}
{viz('geo-epipolar')}
<h3>The essential and fundamental matrices</h3>
<p>This rule fits into one small equation. Let the right camera sit at rotation R and translation t from the left one, and write points as normalised rays x = K<sup>−1</sup>(u, v, 1) (chapter 3.2). The left ray, the right ray and the baseline all lie in one plane, and that fact is written with the <b>essential matrix</b> E. With pixels instead of rays, K goes into the matrix and it becomes the <b>fundamental matrix</b> F.</p>
{fxs(
    fx('Essential matrix', '<b>x</b><sub>2</sub><sup>T</sup> <i>E</i> <b>x</b><sub>1</sub> = 0, &nbsp; <i>E</i> = [<i>t</i>]<sub>×</sub> <i>R</i>', 'x<sub>1</sub>, x<sub>2</sub> normalised rays. [t]<sub>×</sub> is the 3 × 3 matrix that does the cross product with t. E has 5 degrees of freedom.', key=True),
    fx('Fundamental matrix', '<b>p</b><sub>2</sub><sup>T</sup> <i>F</i> <b>p</b><sub>1</sub> = 0, &nbsp; <i>F</i> = <i>K</i><sub>2</sub><sup>−T</sup> <i>E K</i><sub>1</sub><sup>−1</sup>', 'p<sub>1</sub>, p<sub>2</sub> in pixels (u, v, 1). F has rank 2 and 7 degrees of freedom. The epipolar line of p<sub>1</sub> is F p<sub>1</sub>.'))}
{code('epipolar')}
<p>The difference matters in practice. If you know K for both cameras (you calibrated them), you work with E, and from E you can recover R and the direction of t. If you only have two photos from unknown cameras, for example two holiday pictures from the internet, you can still find F from matches alone, but not the true rotation and shift.</p>
{note('From two views alone, t is known only up to scale. A photo of a toy town and of a real town look the same. To get metres you need one real length: the baseline of a stereo rig, a known object, or a second sensor.', 'warn')}
''', kw=['epipolar geometry', 'epipolar line', 'epipole', 'epipolar plane', 'baseline', 'essential matrix', 'fundamental matrix', 'x2 E x1 = 0', 'cross product matrix', 'rank 2', 'scale ambiguity', 'correspondence'])

K.lesson('eightpoint', 'Finding F from matches: the eight point algorithm', f'''
<p>How do you get F from two photos? Find matches (chapter 2.4) and solve for the matrix that makes p<sub>2</sub><sup>T</sup>F p<sub>1</sub> = 0 for all of them. Write it out and each match gives one equation that is linear in the 9 entries of F.</p>
{fx('One match, one equation', '<i>u</i><sub>2</sub><i>u</i><sub>1</sub> <i>f</i><sub>11</sub> + <i>u</i><sub>2</sub><i>v</i><sub>1</sub> <i>f</i><sub>12</sub> + <i>u</i><sub>2</sub> <i>f</i><sub>13</sub> + <i>v</i><sub>2</sub><i>u</i><sub>1</sub> <i>f</i><sub>21</sub> + <i>v</i><sub>2</sub><i>v</i><sub>1</sub> <i>f</i><sub>22</sub> + <i>v</i><sub>2</sub> <i>f</i><sub>23</sub> + <i>u</i><sub>1</sub> <i>f</i><sub>31</sub> + <i>v</i><sub>1</sub> <i>f</i><sub>32</sub> + <i>f</i><sub>33</sub> = 0', 'Nine unknowns, but scale does not matter, so 8 matches are enough. Stack them into A f = 0.', key=True)}
{steps('The normalised eight point algorithm', [
    '<b>Normalise.</b> Shift and scale the points of each picture so they are centred at 0 with an average distance of √2 (Hartley, 1997). Without this the answer is badly unstable.',
    '<b>Solve.</b> Stack 8 or more equations into A and take the singular vector of the smallest singular value, exactly as for the homography in chapter 3.1.',
    '<b>Force rank 2.</b> A true F has rank 2, because all epipolar lines meet at the epipole. Take the SVD of the answer, set the smallest singular value to 0 and multiply back.',
    '<b>Undo the normalisation</b> to get F in pixel coordinates.'])}
<p>The idea goes back to Christopher Longuet-Higgins, who showed in 1981 that eight point matches fix the essential matrix. Real matches contain mistakes, so the solver runs inside RANSAC (chapter 3.1). With e = 0.5 an eight point sample needs 1,177 rounds for 99% confidence, which is why the smaller <b>seven point</b> solver (which uses the rank 2 rule directly) and, for calibrated cameras, the <b>five point</b> solver for E (Nistér, 2004) are preferred inside RANSAC.</p>
{local('two_view.py: F, E and the camera motion between two photos', """
import cv2
import numpy as np

a = cv2.imread("left.jpg", cv2.IMREAD_GRAYSCALE)
b = cv2.imread("right.jpg", cv2.IMREAD_GRAYSCALE)
sift = cv2.SIFT_create()
ka, da = sift.detectAndCompute(a, None)
kb, db = sift.detectAndCompute(b, None)
pairs = cv2.BFMatcher().knnMatch(da, db, k=2)
good = [m for m, n in pairs if m.distance < 0.75 * n.distance]
p1 = np.float32([ka[m.queryIdx].pt for m in good])
p2 = np.float32([kb[m.trainIdx].pt for m in good])

F, mask = cv2.findFundamentalMat(p1, p2, cv2.FM_RANSAC, 1.0, 0.99)
print("F =", F.round(6), "inliers", int(mask.sum()), "of", len(good))

data = np.load("camera.npz")                       # from chapter 3.2
K = data["K"]
E, mask = cv2.findEssentialMat(p1, p2, K, method=cv2.RANSAC, prob=0.999, threshold=1.0)
n, R, t, mask = cv2.recoverPose(E, p1, p2, K, mask=mask)
print("rotation between the views:\\n", R.round(3))
print("direction of travel (unit length, scale unknown):", t.ravel().round(3))

lines = cv2.computeCorrespondEpilines(p1[:10].reshape(-1, 1, 2), 1, F)   # epipolar lines in the right photo
""", why='recoverPose tries the four possible (R, t) splits of E and keeps the one that puts the points in front of both cameras. Its t always has length 1, the scale ambiguity from the last lesson.')}
{deep('why there are four answers', '<p>E = [t]<sub>×</sub>R can be split into R and t in four ways: t or −t, combined with R or a second rotation that turns the camera a half turn about the baseline. Only one puts the triangulated points in front of both cameras. This test is called the cheirality check. The epipolar constraint itself only says that the rays are in one plane, so it cannot tell a point in front of the camera from one behind it.</p>')}
''', kw=['eight point algorithm', 'Longuet-Higgins', 'Hartley normalisation', 'rank 2', 'SVD', 'seven point', 'five point', 'Nister', 'findFundamentalMat', 'findEssentialMat', 'recoverPose', 'cheirality', 'RANSAC'])

K.lesson('rectify', 'Rectification: make every match a horizontal search', f'''
<p>Searching along slanted epipolar lines is awkward for a computer, which likes rows. If the two cameras were exactly parallel, side by side with the same K, every epipolar line would be a horizontal row and a pixel in row 100 on the left would match a pixel in row 100 on the right. Then Z = fB ÷ d applies directly.</p>
<p>Real cameras are never exactly parallel. <b>Rectification</b> fixes this in software. It turns each picture with a homography (a pure rotation of the camera, H = K R K<sup>−1</sup>, chapter 3.1) so that both virtual cameras look the same way, at right angles to the baseline. After rectification the epipoles move off to infinity and all epipolar lines become matching rows.</p>
{steps('A stereo rig in OpenCV', [
    '<b>Calibrate each camera</b> (chapter 3.2) to get K and the distortion.',
    '<b>Calibrate the pair</b> with cv2.stereoCalibrate on checkerboard photos taken by both cameras at once. This gives R and T between them.',
    '<b>Compute the rectification</b> with cv2.stereoRectify. It returns a rotation and a new projection matrix for each camera, plus a 4 × 4 matrix Q that turns disparity into 3D.',
    '<b>Build the maps once</b> with cv2.initUndistortRectifyMap for each camera, which undistort and rectify in one table.',
    '<b>For every frame</b> run cv2.remap on both pictures, then match along rows.'])}
{local('rectify.py: undistort and rectify a stereo pair', """
import cv2
import numpy as np

# K1, d1, K2, d2 from calibrateCamera, R, T from stereoCalibrate, size = (width, height)
R1, R2, P1, P2, Q, roi1, roi2 = cv2.stereoRectify(K1, d1, K2, d2, size, R, T, alpha=0)
m1x, m1y = cv2.initUndistortRectifyMap(K1, d1, R1, P1, size, cv2.CV_32FC1)
m2x, m2y = cv2.initUndistortRectifyMap(K2, d2, R2, P2, size, cv2.CV_32FC1)

left = cv2.remap(cv2.imread("left.png"), m1x, m1y, cv2.INTER_LINEAR)
right = cv2.remap(cv2.imread("right.png"), m2x, m2y, cv2.INTER_LINEAR)
pair = np.hstack([left, right])
for y in range(0, pair.shape[0], 40):                 # draw rows: matching points should sit on the same line
    cv2.line(pair, (0, y), (pair.shape[1], y), (0, 255, 0), 1)
cv2.imwrite("rectified.png", pair)
""", why='Look at the green rows in rectified.png. A corner of a box should sit on the same row in both halves. If it is off by several rows, the stereo calibration is wrong.')}
{note('Without calibration you can still rectify from F alone with cv2.stereoRectifyUncalibrated. The rows line up, but depth comes out only up to an unknown scale and distortion is not removed.', 'tip')}
''', kw=['rectification', 'stereo rectification', 'stereoRectify', 'stereoCalibrate', 'initUndistortRectifyMap', 'remap', 'parallel cameras', 'horizontal epipolar lines', 'Q matrix', 'epipoles at infinity', 'stereoRectifyUncalibrated'])

K.lesson('matching', 'Block matching and semi global matching', f'''
<p>With rectified pictures, finding the disparity of a left pixel means sliding along the same row of the right picture and asking where it looks most alike. Comparing single pixels is hopeless, since many pixels share a colour. So we compare small <b>blocks</b> around them, as in template matching.</p>
{fx('Sum of absolute differences', 'SAD(<i>d</i>) = Σ<sub>(i, j) in window</sub> | <i>L</i>(<i>y</i> + <i>i</i>, <i>x</i> + <i>j</i>) − <i>R</i>(<i>y</i> + <i>i</i>, <i>x</i> + <i>j</i> − <i>d</i>) |, &nbsp; <i>d</i>* = argmin SAD(<i>d</i>)', 'Try every disparity d from 0 to the maximum, keep the smallest cost. Repeat for every pixel to get a disparity map.', key=True)}
{viz('geo-blockmatch')}
{code('blockmatch')}
<h3>Where it goes wrong</h3>
<ul>
<li><b>No texture.</b> A white wall looks the same at every shift, so the cost curve is flat and the answer is a guess.</li>
<li><b>Repeated patterns.</b> Railings and tiles give several equally good minima.</li>
<li><b>Occlusion.</b> Near the edge of a near object, some background is seen by one camera only. It has no true match at all.</li>
<li><b>Window size.</b> A small window is noisy, a large one blurs depth edges, the same trade off as blurring in chapter 2.3.</li>
</ul>
<p>Two cheap checks catch many errors. The <b>uniqueness</b> test rejects a pixel when the best cost is not clearly lower than the second best, the same idea as the ratio test. The <b>left right check</b> matches from right to left as well and keeps only pixels where both agree, which removes occluded pixels.</p>
<h3>Semi global matching</h3>
<p>Block matching decides each pixel alone. Neighbouring pixels usually have similar depth, except at object edges. <b>Semi global matching</b> (Hirschmüller, published in full in 2008) adds a small penalty P1 when the disparity changes by one between neighbours and a bigger penalty P2 for a larger jump, and adds up these costs along several straight paths through the picture. It is much better on weak texture and still fast enough for cars and robots, which made it the classic stereo method. In OpenCV it is cv2.StereoSGBM_create.</p>
{local('disparity.py: a depth map from a rectified pair', """
import cv2
import numpy as np

left = cv2.imread("left_rect.png", cv2.IMREAD_GRAYSCALE)
right = cv2.imread("right_rect.png", cv2.IMREAD_GRAYSCALE)
block = 5
sgbm = cv2.StereoSGBM_create(minDisparity=0, numDisparities=128,      # must be divisible by 16
                             blockSize=block,
                             P1=8 * 1 * block * block, P2=32 * 1 * block * block,
                             disp12MaxDiff=1, uniquenessRatio=10,
                             speckleWindowSize=100, speckleRange=2)
disp = sgbm.compute(left, right).astype(np.float32) / 16.0          # fixed point with 4 fractional bits
view = cv2.normalize(disp, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
cv2.imwrite("disparity.png", cv2.applyColorMap(view, cv2.COLORMAP_JET))

points = cv2.reprojectImageTo3D(disp, Q)                              # Q from stereoRectify, metres if T was
""", why='The P1 and P2 values follow the OpenCV docs advice of 8 and 32 times channels times blockSize squared. Divide by 16 because compute returns disparity in sixteenths of a pixel. Try the classic Middlebury stereo pairs if you have no rig of your own.')}
{deep('learned stereo', '<p>Since about 2015 neural networks have replaced the hand made cost. Networks build a cost volume from learned features for every disparity, then refine it with 3D convolutions or iterative updates, as in RAFT-Stereo. On public benchmarks such as KITTI and Middlebury they beat semi global matching clearly, especially on reflections and weak texture, but they need a GPU and can fail on scenes unlike their training data.</p>')}
''', kw=['block matching', 'SAD', 'sum of absolute differences', 'cost curve', 'disparity map', 'occlusion', 'textureless', 'uniqueness ratio', 'left right check', 'semi global matching', 'SGM', 'Hirschmuller', 'StereoSGBM', 'StereoBM', 'reprojectImageTo3D'])

K.lesson('mono', 'Depth from one photo, and where stereo is used', f'''
<p>Close one eye and you can still pour tea without spilling it. You use clues: things higher in the view are usually further away, far objects look hazier, familiar objects have known sizes, and lines meet at the horizon. <b>Monocular depth networks</b> learn such clues from millions of pictures and predict a depth value for every pixel of a single photo.</p>
<p>There is a catch that follows straight from chapter 3.2: one picture cannot tell a toy town from a real one. Many models therefore predict <b>relative depth</b>, the order and shape of the scene up to an unknown scale and shift. <b>Metric</b> models output metres, which they can only do by learning typical sizes and using the camera's focal length, so they are less reliable on unusual scenes.</p>
{table(['Model family', 'What it gives', 'Note (as of December 2026)'], [
    ['MiDaS (Intel researchers)', 'relative depth', 'trained on a mix of many datasets, an early zero shot model'],
    ['Depth Anything and Depth Anything V2 (2024)', 'relative depth, and metric versions', 'V2 small model is Apache 2.0 and runs through the transformers depth-estimation pipeline'],
    ['Depth Anything 3 (November 2025)', 'depth and camera poses from one or many views', 'some sizes Apache 2.0, the largest CC BY-NC 4.0, check before commercial use']], cls='')}
{local('mono_depth.py: depth from a single photo with Depth Anything V2', """
# pip install transformers torch pillow
from transformers import pipeline
from PIL import Image

pipe = pipeline(task="depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")
out = pipe(Image.open("street.jpg"))
out["depth"].save("depth.png")            # brighter means nearer for this model (relative depth)
print(out["predicted_depth"].shape)       # the raw tensor
""", why='The first run downloads the model weights. Relative depth is fine for blur effects and ordering objects. For measurements in metres use a stereo pair or a metric model and check it against a tape measure.')}
<h3>Where depth from cameras is used</h3>
<ul>
<li><b>Phones.</b> Portrait blur, and placing AR objects behind real furniture. Phones combine dual pixels, two cameras, motion and networks.</li>
<li><b>Cars.</b> Subaru's EyeSight driver assist, introduced in the US in 2012, uses two cameras at the top of the windscreen and processes the stereo images to find vehicles, obstacles and lanes. Other systems use one camera with networks, or add radar and lidar.</li>
<li><b>Robots and drones.</b> Stereo cameras give dense depth for avoiding obstacles indoors where lidar is costly.</li>
<li><b>Mapping and 3D scanning.</b> Many overlapping photos and multi view stereo build whole 3D models, the subject of the next chapter.</li>
</ul>
{lab('measure your desk with two photos', '<ol><li>Use the calibrated camera from chapter 3.2. Put a ruler on the desk as a reference.</li><li>Take one photo, slide the camera exactly 10 cm sideways along a book edge without turning it, and take another. You have made a stereo rig with B = 0.10 m.</li><li>Find the same corner of an object in both photos and read its x pixel in each. Compute d and Z = f × 0.10 ÷ d.</li><li>Measure the true distance with a tape. Repeat for something twice as far away and see the error grow.</li></ol>')}
{ladder(
    '<p>Two eyes see a near thing in slightly different places, and the bigger the jump, the closer it is. Two cameras do the same: depth = focal length × gap between cameras ÷ jump. To find the jump the computer only has to look along one line in the other picture, and after straightening the pictures that line is a simple row.</p>',
    '<p>Rectified stereo gives Z = fB ÷ d and ΔZ ≈ Z²Δd ÷ fB. In general the match of p<sub>1</sub> lies on the epipolar line F p<sub>1</sub>, with p<sub>2</sub><sup>T</sup>F p<sub>1</sub> = 0, F = K<sup>−T</sup>[t]<sub>×</sub>RK<sup>−1</sup>. F comes from 8 or more matches by the normalised eight point algorithm inside RANSAC, E from the five point solver, and recoverPose splits E into R and t. Block matching with SAD and semi global matching give dense disparity.</p>',
    '<p>F has 7 DOF (rank 2, scale free), E has 5 and its two non zero singular values are equal. Rectification applies H = K R<sub>rect</sub> K<sup>−1</sup> to each view so the epipoles go to infinity along x. SGM minimises an energy with data cost plus P1 and P2 smoothness terms by dynamic programming along 8 or 16 directions. Q from stereoRectify maps (x, y, d, 1) to homogeneous 3D.</p>',
    '<p>Current research merges these steps: learned stereo builds and refines cost volumes (RAFT-Stereo and its successors), foundation models predict relative and metric depth from one image, and newer models predict depth and camera poses jointly from any number of views, as Depth Anything 3 does. Open problems include transparent and reflective surfaces, thin structures, and honest uncertainty for safety critical uses.</p>')}
''', kw=['monocular depth', 'relative depth', 'metric depth', 'depth cues', 'MiDaS', 'Depth Anything', 'Depth Anything V2', 'Depth Anything 3', 'depth estimation pipeline', 'portrait mode', 'EyeSight', 'stereo uses', 'AR occlusion'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In stereo, a nearer object has', ['A smaller disparity', 'A larger disparity', 'No disparity', 'The same disparity as far objects'], 1,
       'Thumb at arm\'s length.', 'd = fB ÷ Z, so disparity grows as the depth Z shrinks.')
K.quiz('e', 'The baseline of a stereo rig is', ['The bottom row of the image', 'The distance between the two camera centres', 'The focal length', 'The maximum disparity'], 1,
       'B in fB ÷ d.', 'It is the gap between the cameras. A wider baseline gives bigger disparities and finer depth.')
K.quiz('e', 'After rectification, the match of a left pixel in row 120 is found', ['Anywhere in the right image', 'In row 120 of the right image', 'In column 120', 'In the same pixel'], 1,
       'Epipolar lines become rows.', 'Rectified views make every epipolar line horizontal and matching rows line up.')
K.quiz('e', 'Why does a white wall give bad stereo depth?', ['It is too bright', 'It has no texture, so every shift looks equally good', 'It is too far', 'Walls are flat'], 1,
       'Look at the cost curve.', 'Block matching needs something to match. A flat cost curve has no clear minimum.')
K.quiz('m', 'The epipolar line of a left pixel is', ['The row of that pixel', 'The image in the right view of the ray through that pixel', 'The baseline', 'Always vertical'], 1,
       'All the possible 3D points line up on one ray.', 'The ray from the left camera through the pixel projects to a line in the right view, and the match must lie on it.')
K.quiz('m', 'What is the difference between E and F?', ['There is none', 'E works on normalised rays and needs K, F works on pixels and needs no calibration', 'F is for colour images', 'E is 4 × 4'], 1,
       'F = K<sup>−T</sup> E K<sup>−1</sup>.', 'E encodes R and t for calibrated cameras. F folds the unknown K in and can be found from matches alone.')
K.quiz('m', 'How many point matches does the basic linear algorithm need to find F?', ['4', '5', '8', '12'], 2,
       'Nine entries, one equation per match, scale free.', 'Eight matches give the eight equations for F up to scale.')
K.quiz('m', 'cv2.StereoSGBM compute returns 320 at a pixel. What is the disparity?', ['320 pixels', '20 pixels', '32 pixels', '3.2 pixels'], 1,
       'DISP_SCALE.', 'OpenCV stores disparity in sixteenths of a pixel, so 320 ÷ 16 = 20.')
K.quiz('h', 'Why force F to have rank 2 after the linear solve?', ['To make it smaller', 'All epipolar lines must pass through one epipole, which a rank 3 matrix does not allow', 'OpenCV needs it', 'To remove outliers'], 1,
       'What is F e = 0?', 'The epipole spans the null space of F. Noise gives a full rank answer, so the smallest singular value is set to zero.')
K.quiz('h', 'From two photos with known K, recoverPose returns t with length 1. Why?', ['A bug', 'Two views fix the direction of motion but not its size, the scale ambiguity', 'The cameras moved 1 m', 'K is in metres'], 1,
       'A toy town and a real town.', 'Scaling the whole scene and the baseline together gives the same images, so only the direction of t is known.')
K.quiz('h', 'Doubling the distance to an object makes the stereo depth error per pixel of disparity', ['Twice as big', 'Four times as big', 'The same', 'Half as big'], 1,
       'ΔZ ≈ Z²Δd ÷ fB.', 'The error grows with Z squared, so twice as far gives four times the error.')
K.quiz('x', 'Semi global matching improves on block matching by', ['Using colour', 'Adding smoothness penalties P1 and P2 for disparity changes between neighbours, summed along many directions', 'Using bigger windows', 'Skipping rectification'], 1,
       'Neighbours usually share depth.', 'SGM approximates a 2D smoothness energy with dynamic programming along several 1D paths, which fills weak texture far better.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'f = 700 pixels, B = 0.12 m and d = 21 pixels. What is the depth Z in metres?', '4', 'Z = fB ÷ d.',
       ['f B = 700 × 0.12 = 84.', eq('Z = 84 ÷ 21 = 4 m'), 'At d = 42 the point would be 2 m away.'], check=4)
K.calc('e', 'A point is at x<sub>L</sub> = 412 and x<sub>R</sub> = 380 in a rectified pair. What is the disparity?', '32', 'd = x<sub>L</sub> − x<sub>R</sub>.',
       ['Same row, so only x matters.', eq('412 − 380 = 32 pixels'), 'Positive, as it should be for a point in front of both cameras.'], check=32)
K.calc('e', 'f = 1000, Z = 5 m, B = 0.1 m. What disparity in pixels?', '20', 'd = fB ÷ Z.',
       ['f B = 1000 × 0.1 = 100.', eq('d = 100 ÷ 5 = 20'), 'Twice as far gives 10 pixels.'], check=20)
K.calc('e', 'An SGBM disparity value is 512. What is the disparity in pixels?', '32', 'Divide by 16.',
       ['OpenCV stores 4 fractional bits.', '2<sup>4</sup> = 16.', eq('512 ÷ 16 = 32')], check=32)
K.calc('m', 'f = 800, B = 0.2 m. What is the depth error for a 1 pixel disparity error at Z = 10 m? Use ΔZ ≈ Z² ÷ fB.', '0.625', 'Put in the numbers.',
       ['Z² = 100.', 'f B = 160.', eq('100 ÷ 160 = 0.625 m')], check=0.625, tol=0.001)
K.calc('m', 'Same rig as before, f = 800, B = 0.2 m. What is ΔZ at Z = 20 m?', '2.5', 'Z² grows four times.',
       ['Z² = 400.', 'f B = 160.', eq('400 ÷ 160 = 2.5 m'), 'Four times the error at twice the distance.'], check=2.5, tol=0.001)
K.calc('m', 'A rig must see 0.5 m to 10 m with f = 700 and B = 0.12. What is the largest disparity needed, in pixels?', '168', 'The nearest point has the largest d.',
       ['d = fB ÷ Z with Z = 0.5.', 'f B = 84.', eq('84 ÷ 0.5 = 168'), 'numDisparities must be a multiple of 16, so you would use 176.'], check=168)
K.calc('m', 'How many degrees of freedom does the fundamental matrix have?', '7', '9 entries, minus scale, minus rank 2.',
       ['9 entries.', 'Minus 1 for scale and minus 1 for det F = 0.', eq('9 − 1 − 1 = 7')], check=7)
K.calc('h', 'With e = 0.5 and p = 0.99, how many RANSAC rounds does a 5 point solver need? Round up.', '146', 'N = log(1 − p) ÷ log(1 − (1 − e)<sup>s</sup>).',
       ['(1 − e)<sup>5</sup> = 0.03125.', 'log(0.01) ÷ log(0.96875) ≈ 145.06.', eq('N = 146'), 'The 8 point solver needs 1,177 for the same e.'], check=146)
K.calc('h', 'For t = (1, 0, 0), what is the entry in row 2, column 3 of [t]<sub>×</sub>? Use [[0, −t<sub>3</sub>, t<sub>2</sub>], [t<sub>3</sub>, 0, −t<sub>1</sub>], [−t<sub>2</sub>, t<sub>1</sub>, 0]].', '-1', 'Row 2 is [t<sub>3</sub>, 0, −t<sub>1</sub>].',
       ['t<sub>1</sub> = 1, t<sub>2</sub> = t<sub>3</sub> = 0.', 'Row 2 = [0, 0, −1].', eq('entry = −1')], check=-1)
K.calc('h', 'A 9 pixel wide block (SAD) is compared at 64 disparities for every pixel of a 640 × 480 image, with one row of the block only. About how many absolute differences is that, in millions? Round to 1 decimal.', '176.9', '640 × 480 × 64 × 9.',
       ['640 × 480 = 307,200 pixels.', '× 64 × 9 = 176,947,200.', eq('≈ 176.9 million')], check=176.9, tol=0.1)
K.calc('x', 'Two parallel cameras: f = 600, B = 0.1. A point projects to x<sub>L</sub> = 30 (from the principal point). Its depth is 3 m. What is X in metres?', '0.15', 'x<sub>L</sub> = f X ÷ Z.',
       ['Z = 3 from the disparity.', 'X = x<sub>L</sub> Z ÷ f.', eq('30 × 3 ÷ 600 = 0.15 m'), 'This is triangulation in the rectified case: depth first, then X and Y.'], check=0.15, tol=0.001)

# ---------------------------------------------------------------- assignments
K.assign('depthz', 'e', 'Depth from disparity',
         '<p>Write <code>depth(f, B, d)</code> that returns Z = f B ÷ d rounded to 3 decimals, or <code>None</code> when d ≤ 0 (no valid match).</p>',
         '''
def depth(f, B, d):
    # your code here
    pass
''', [('depth(700, 0.12, 21)', 4.0), ('depth(1000, 0.1, 3)', 33.333), ('depth(700, 0.12, 0)', None)],
         '''
def depth(f, B, d):
    if d <= 0:
        return None
    return round(f * B / d, 3)
''', 'Check d first so you never divide by zero.',
         '<p>Stereo matchers mark failed pixels with a disparity of 0 or less, which is why the check matters on real maps.</p>')
K.assign('sad', 'm', 'Block matching along a row',
         '<p>Write <code>disparity(left, right, x, r, maxd)</code> for two lists of numbers (one row each). Try d = 0 to maxd, compare the window left[x − r .. x + r] with right[x − d − r .. x − d + r] by the sum of absolute differences, skip any d whose window leaves the list, and return the d with the smallest SAD (the smallest d on a tie).</p>',
         '''
def disparity(left, right, x, r, maxd):
    # your code here
    pass
''', [('disparity([10, 10, 12, 80, 90, 85, 20, 15, 60, 62], [12, 80, 90, 85, 20, 15, 60, 62, 61, 11], 5, 1, 4)', 2),
      ('disparity([1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6], 3, 1, 2)', 0),
      ('disparity([0, 0, 0, 9, 0, 0, 0, 0], [0, 9, 0, 0, 0, 0, 0, 0], 3, 1, 5)', 2)],
         '''
def disparity(left, right, x, r, maxd):
    best = None
    for d in range(maxd + 1):
        if x - d - r < 0 or x + r >= len(left):
            continue
        sad = sum(abs(left[x + k] - right[x - d + k]) for k in range(-r, r + 1))
        if best is None or sad < best[1]:
            best = (d, sad)
    return best[0]
''', 'Loop over d, compute the SAD of the two windows, keep the smallest.',
         '<p>Doing this for every pixel and every d is a lot of work, which is why stereo runs on GPUs or special chips in cars.</p>')
K.assign('essential', 'h', 'The essential matrix',
         '<p>Write <code>essential(R, t)</code> that returns E = [t]<sub>×</sub> R as three rows, each entry rounded to 4 decimals. [t]<sub>×</sub> = [[0, −t3, t2], [t3, 0, −t1], [−t2, t1, 0]].</p>',
         '''
def essential(R, t):
    # your code here
    pass
''', [('essential([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [1, 0, 0])', [[0.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]),
      ('essential([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])', [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]),
      ('essential([[0, -1, 0], [1, 0, 0], [0, 0, 1]], [0, 2, 0])', [[0.0, 0.0, 2.0], [0.0, 0.0, 0.0], [0.0, 2.0, 0.0]])],
         '''
def essential(R, t):
    t1, t2, t3 = t
    T = [[0, -t3, t2], [t3, 0, -t1], [-t2, t1, 0]]
    return [[round(sum(T[i][k] * R[k][j] for k in range(3)), 4) + 0.0 for j in range(3)] for i in range(3)]
''', 'Build the cross product matrix, then multiply it by R.',
         '<p>The first test is a pure sideways move: E then says y<sub>2</sub> = y<sub>1</sub>, which is exactly the rectified case where matches share a row.</p>')
K.assign('residual', 'x', 'Check a match against F',
         '<p>Write <code>residual(F, p1, p2)</code> for pixel points p1 = (u1, v1) and p2 = (u2, v2). Return p2<sup>T</sup> F p1 with p written as (u, v, 1), rounded to 4 decimals. A true match gives a value near 0.</p>',
         '''
def residual(F, p1, p2):
    # your code here
    pass
''', [('residual([[0, 0, 0], [0, 0, -1], [0, 1, 0]], (10, 5), (3, 5))', 0.0),
      ('residual([[0, 0, 0], [0, 0, -1], [0, 1, 0]], (10, 5), (3, 8))', -3.0),
      ('residual([[1, 2, 3], [4, 5, 6], [7, 8, 9]], (1, 0), (0, 1))', 26.0)],
         '''
def residual(F, p1, p2):
    a = [p1[0], p1[1], 1]
    b = [p2[0], p2[1], 1]
    Fa = [sum(F[i][j] * a[j] for j in range(3)) for i in range(3)]
    return round(sum(b[i] * Fa[i] for i in range(3)), 4) + 0.0
''', 'Multiply F by p1 first. That gives the epipolar line of p1. Then take the dot product with p2.',
         '<p>F p1 is the line (a, b, c) with a u + b v + c = 0. The residual is how far p2 is from lying on it, before dividing by √(a² + b²) to get pixels.</p>')

# ---------------------------------------------------------------- summary
K.must('Disparity and depth', 'Rectified pair: d = x<sub>L</sub> − x<sub>R</sub> = fB ÷ Z, so Z = fB ÷ d. ΔZ ≈ Z²Δd ÷ fB. Wider B or longer f gives finer depth but harder matching.')
K.must('Epipolar geometry', 'The match of a pixel lies on its epipolar line, the image of its ray. All epipolar lines pass through the epipole. This turns a 2D search into a 1D one.')
K.must('E and F', 'x<sub>2</sub><sup>T</sup>E x<sub>1</sub> = 0, E = [t]<sub>×</sub>R (5 DOF, needs K). p<sub>2</sub><sup>T</sup>F p<sub>1</sub> = 0, F = K<sup>−T</sup>EK<sup>−1</sup> (7 DOF, rank 2, pixels only). t is known only up to scale.')
K.must('Estimation', 'Normalised eight point algorithm, rank 2 forced by SVD, inside RANSAC. Five point for E. cv2.findFundamentalMat, findEssentialMat, recoverPose (cheirality picks one of four splits).')
K.must('Rectification and matching', 'stereoCalibrate, stereoRectify, initUndistortRectifyMap, remap. Block matching with SAD along rows, uniqueness and left right checks. SGM adds P1 and P2 smoothness: cv2.StereoSGBM_create, disparity ÷ 16, reprojectImageTo3D with Q.')
K.must('Monocular depth', 'Networks predict relative depth (scale unknown) or metric depth from one image: MiDaS, Depth Anything V2 (2024), Depth Anything 3 (November 2025, also camera poses). Uses: portrait mode, AR, cars such as Subaru EyeSight, robots.')

T = K.topic(
    slug='stereo-depth', topic='stereo depth', step=(3, 'Cameras and 3D geometry', 'cv-geometry', 'How a camera turns the 3D world into a flat picture, how to undo it, stitch photos together, measure depth with two eyes and rebuild whole scenes.', 'College and masters'),
    title='Two eyes: epipolar geometry, stereo and depth', short='Stereo and depth', badge='3.3', minutes=60, added='2026-12-24',
    lead='Turn the jump of a point between two cameras into metres with Z = fB ÷ d, learn why every match lies on an epipolar line, find E and F from matches, rectify a pair so the search runs along rows, compute dense depth with block matching and SGM, and see what single image depth networks can and cannot do.',
    desc='Disparity and depth, depth resolution, epipolar geometry, the essential and fundamental matrices, the normalised eight point algorithm, the five point solver and recoverPose, stereo rectification in OpenCV, block matching, semi global matching with StereoSGBM, monocular depth networks such as Depth Anything, and real uses in phones and cars.',
    summary='Z = fB ÷ d, epipolar lines, E and F, the eight point algorithm, rectification, block matching, SGM and monocular depth.',
    keywords=['stereo', 'disparity', 'depth', 'epipolar geometry', 'essential matrix', 'fundamental matrix', 'eight point algorithm', 'rectification', 'block matching', 'semi global matching', 'StereoSGBM', 'monocular depth', 'Depth Anything'],
    recap='<p>Two cameras see a point at slightly different places, and Z = fB ÷ d turns that disparity into depth. Epipolar geometry limits each search to one line, E and F capture it in one equation, and rectification makes those lines into rows so block matching or SGM can fill a dense depth map. Single image networks give relative depth without a second camera, at the price of an unknown scale.</p>')
