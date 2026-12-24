# Chapter 3.1: homographies. What a homography is and when it applies, the direct linear transform from 4 point
# pairs, RANSAC and the number of iterations it needs, panorama stitching, document scanning and AR overlays.
# Sources: Hartley and Zisserman, Multiple View Geometry (2nd ed.), chapter 4, Hartley 1997 (In defence of the
# eight point algorithm, for normalisation), Fischler and Bolles 1981 (CACM), Brown and Lowe 2007 (IJCV),
# OpenCV docs for findHomography (defaults: ransacReprojThreshold 3, maxIters 2000, confidence 0.995),
# getPerspectiveTransform, warpPerspective, Stitcher and the aruco module. The 1st and Ten broadcast fact is from
# the Wikipedia page on the 1st and Ten graphics system (first aired on ESPN, 27 September 1998).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('applyH', r'''
# Apply a homography to points, and undo it with the inverse
H = [[0.9, 0.12, 40],
     [-0.05, 0.85, 30],
     [0.0004, 0.0003, 1]]

def apply(M, x, y):
    X = M[0][0] * x + M[0][1] * y + M[0][2]
    Y = M[1][0] * x + M[1][1] * y + M[1][2]
    W = M[2][0] * x + M[2][1] * y + M[2][2]
    return X / W, Y / W

def inverse(M):
    (a, b, c), (d, e, f), (g, h, i) = M
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
            [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
            [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]

x, y = [float(v) for v in input("a point on the page (x y): ").split()]
u, v = apply(H, x, y)
print("in the photo:", round(u, 2), round(v, 2))
back = apply(inverse(H), u, v)
print("back on the page:", round(back[0], 2), round(back[1], 2))
for corner in [(0, 0), (210, 0), (210, 297), (0, 297)]:            # an A4 page in millimetres
    print(corner, "->", tuple(round(t, 1) for t in apply(H, *corner)))
''', stdin='105 148\n')

K.code('dlt', r'''
# The direct linear transform: 4 point pairs -> 8 equations -> H (with h33 = 1)
src = [(0, 0), (1, 0), (1, 1), (0, 1)]                 # corners of a flat poster
dst = [(60, 40), (210, 70), (200, 200), (50, 230)]      # where the photo shows them

A, b = [], []
for (x, y), (u, v) in zip(src, dst):
    A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
    A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)

# Gaussian elimination with partial pivoting
n = 8
M = [row + [rhs] for row, rhs in zip(A, b)]
for c in range(n):
    p = max(range(c, n), key=lambda r: abs(M[r][c]))
    M[c], M[p] = M[p], M[c]
    for r in range(n):
        if r != c:
            k = M[r][c] / M[c][c]
            M[r] = [a - k * q for a, q in zip(M[r], M[c])]
h = [M[i][n] / M[i][i] for i in range(n)] + [1.0]
H = [h[0:3], h[3:6], h[6:9]]
for row in H:
    print([round(t, 4) for t in row])

x, y = [float(t) for t in input("a poster point (x y, 0 to 1): ").split()]
W = H[2][0] * x + H[2][1] * y + 1
print("lands at", round((H[0][0] * x + H[0][1] * y + H[0][2]) / W, 2),
      round((H[1][0] * x + H[1][1] * y + H[1][2]) / W, 2))
''', stdin='0.5 0.5\n', long=True)

K.code('ransac', r'''
# RANSAC line fit with a fixed random seed, then the number of rounds it needed
import random
from math import log, ceil

random.seed(int(input("random seed: ")))
pts = [(x, 2 * x + 1 + random.uniform(-0.3, 0.3)) for x in range(10)]     # 10 points on y = 2x + 1
pts += [(random.uniform(0, 9), random.uniform(0, 20)) for _ in range(6)]  # 6 outliers
thr = 0.5
best = (0, None)
for it in range(1, 16):
    (x1, y1), (x2, y2) = random.sample(pts, 2)
    if x1 == x2:
        continue
    m = (y2 - y1) / (x2 - x1)
    c = y1 - m * x1
    inliers = [p for p in pts if abs(p[1] - (m * p[0] + c)) < thr]
    if len(inliers) > best[0]:
        best = (len(inliers), (m, c), inliers)
        print(f"round {it:2d}: line y = {m:.2f}x + {c:.2f}, {len(inliers)} inliers, new best")

n, (m, c), inl = best
mx = sum(p[0] for p in inl) / n
my = sum(p[1] for p in inl) / n
m = sum((p[0] - mx) * (p[1] - my) for p in inl) / sum((p[0] - mx) ** 2 for p in inl)
print(f"refit on {n} inliers: y = {m:.3f}x + {my - m * mx:.3f}")

e, s, p = 6 / 16, 2, 0.99
print("rounds needed for 99% confidence:", ceil(log(1 - p) / log(1 - (1 - e) ** s)))
''', stdin='3\n')

# ---------------------------------------------------------------- lessons
K.lesson('homography', 'What a homography is, and when it is enough', f'''
<p>Photograph a poster on the wall from the side. The rectangle becomes a four sided shape whose far edge looks shorter. Chapter 2.6 called the map from the flat poster to the photo a <b>perspective transform</b>. Its proper name in geometry is a <b>homography</b>: a 3 × 3 matrix <i>H</i> that sends every point of one plane to its place in another.</p>
{fxs(
    fx('Homography', mat([['<i>u</i>′'], ['<i>v</i>′'], ['<i>w</i>′']]) + ' = <i>H</i> ' + mat([['<i>x</i>'], ['<i>y</i>'], ['1']]) + ', &nbsp; (<i>u</i>, <i>v</i>) = (<i>u</i>′ ÷ <i>w</i>′, <i>v</i>′ ÷ <i>w</i>′)', 'Nine numbers, but only their ratios matter, so 8 degrees of freedom. Usually h<sub>33</sub> is set to 1.', key=True),
    fx('Undo it', '(<i>x</i>, <i>y</i>) from <i>H</i><sup>−1</sup> (<i>u</i>, <i>v</i>, 1)', 'A homography is invertible as long as the plane is not seen exactly edge on.'))}
<h3>When does one homography describe two photos?</h3>
<p>Only in two cases, and it pays to remember them. First, when the scene <b>is a plane</b>: a poster, a page, a football pitch, a building front seen as a flat face. Second, when the camera only <b>rotates</b> about its own centre and does not move sideways, which is what you try to do when you turn on the spot for a panorama. In both cases every point keeps the same relation between the two photos, so one <i>H</i> fits all of them.</p>
<p>When the camera moves sideways and the scene has depth, near things shift more than far things. This is <b>parallax</b>, the effect you see when you close one eye and then the other. No single homography can model it, and a panorama taken while walking shows ghosts and doubled edges for exactly this reason. Chapters 3.3 and 3.4 handle scenes with depth.</p>
{code('applyH')}
{scene('the yellow line that is not on the pitch', '<p>On 27 September 1998, ESPN viewers of an American football game saw something new: a yellow line across the field marking where the attacking team had to reach. The line was not painted on the grass. The 1st and Ten system from Sportvision drew it into the live picture. Before each game the field was measured. During play, sensors on each broadcast camera reported its pan, tilt and zoom many times a second, so the computer knew how the flat field mapped into the current picture, a homography for the field plane at every frame. The line was drawn through that map so it stayed glued to the grass as the camera moved, and a colour key kept players drawn over it. The same idea now draws distance circles on football free kicks and pitch maps in cricket coverage.</p>')}
{note('A homography between two photos of a 3D scene is not a bug when the camera only rotated. It is the reason phone panoramas tell you to turn in place and not to walk.', 'tip')}
''', kw=['homography', 'projective transform', 'perspective', 'plane', 'pure rotation', 'parallax', '8 degrees of freedom', 'inverse homography', 'planar scene', 'broadcast graphics', 'first down line'])

K.lesson('dlt', 'Finding H from four point pairs: the DLT', f'''
<p>Suppose you know four points on the poster and where each one appears in the photo. That is enough to find <i>H</i>. The method is called the <b>direct linear transform</b> (DLT). The idea is to rewrite the projection so that the unknown numbers of <i>H</i> appear in plain linear equations, then solve them.</p>
{steps('From one point pair to two equations', [
    'The pair is (x, y) on the poster and (u, v) in the photo.',
    'The projection says u = (h<sub>11</sub>x + h<sub>12</sub>y + h<sub>13</sub>) ÷ (h<sub>31</sub>x + h<sub>32</sub>y + 1).',
    'Multiply out the bottom: h<sub>11</sub>x + h<sub>12</sub>y + h<sub>13</sub> − u h<sub>31</sub>x − u h<sub>32</sub>y = u. That is linear in the h values.',
    'The same for v gives a second equation. So each pair gives 2 equations, and 4 pairs give the 8 equations needed for the 8 unknowns.'])}
{fx('DLT rows for one pair', mat([['<i>x</i>', '<i>y</i>', '1', '0', '0', '0', '−<i>ux</i>', '−<i>uy</i>'], ['0', '0', '0', '<i>x</i>', '<i>y</i>', '1', '−<i>vx</i>', '−<i>vy</i>']]) + ' <b>h</b> = ' + mat([['<i>u</i>'], ['<i>v</i>']]), '<b>h</b> = (h<sub>11</sub>, h<sub>12</sub>, h<sub>13</sub>, h<sub>21</sub>, h<sub>22</sub>, h<sub>23</sub>, h<sub>31</sub>, h<sub>32</sub>). Stack four pairs into an 8 × 8 system.', key=True)}
{viz('geo-homog')}
{code('dlt')}
<h3>More than four points</h3>
<p>With exactly four pairs the equations are solved exactly. Real matches are a little noisy, so in practice you use dozens or hundreds of pairs and find the <i>H</i> that fits them all best. The usual form writes all 9 entries as unknowns, stacks two rows per pair into a matrix <i>A</i>, and solves <i>A</i><b>h</b> = 0 with the singular value decomposition: <b>h</b> is the singular vector with the smallest singular value. One more trick matters a lot: first shift and scale each point set so it is centred at the origin with an average distance of √2. Hartley showed in 1997 that this <b>normalisation</b> makes the answer far more accurate, because pixel values like 1,000 and 1 no longer sit in the same equations.</p>
{note('Four points with three of them on one straight line give no answer. The equations become dependent, like trying to fix a table top on three legs standing in a row. Spread the points out.', 'warn')}
{deep('why the SVD gives the answer', '<p>With n pairs, A is 2n × 9 and we want a unit vector h that makes |Ah| as small as possible. |Ah|² = hᵀ AᵀA h, which is smallest along the eigenvector of AᵀA with the smallest eigenvalue. That vector is the last right singular vector of A. Fixing |h| = 1 instead of h<sub>33</sub> = 1 also handles the rare case where the true h<sub>33</sub> is 0. The algebraic error |Ah| is not a distance in pixels, so OpenCV follows it with a Levenberg-Marquardt refinement that minimises the true reprojection distance on the inliers.</p>')}
''', kw=['DLT', 'direct linear transform', 'linear equations', 'point pairs', 'four points', 'SVD', 'singular value decomposition', 'normalisation', 'Hartley', 'least squares', 'collinear points', 'getPerspectiveTransform'])

K.lesson('ransac', 'RANSAC: fitting when many matches are wrong', f'''
<p>Feature matching from chapter 2.4 is never perfect. Even after the ratio test, a tenth or even half of the matches can be wrong. Fit a homography to all of them with least squares and the wrong ones drag the answer far away, like one person on a seesaw much heavier than everyone else. You need a method that finds the model the <b>majority</b> agrees on and simply ignores the rest.</p>
<p>That method is <b>RANSAC</b>, random sample consensus, published by Fischler and Bolles in 1981. Its idea is almost childlike.</p>
{steps('One RANSAC loop', [
    '<b>Sample.</b> Pick the smallest set of matches that fixes the model at random: 2 points for a line, 4 pairs for a homography.',
    '<b>Fit.</b> Work out the model from just those few.',
    '<b>Score.</b> Count how many of all the matches agree with it, meaning their error is below a threshold (a few pixels). These are the inliers.',
    '<b>Keep the best.</b> Remember the model with the most inliers so far, and repeat from step 1.',
    '<b>Refit.</b> After enough rounds, fit the model again with least squares on all inliers of the best round.'])}
{viz('geo-ransac')}
<p>Why does this work? A sample that contains even one wrong match gives a silly model, and a silly model gets few votes. A sample of only good matches gives a model close to the truth, and every good match agrees with it. So you only need to be lucky once. The wrong matches never have to be identified in advance.</p>
{code('ransac')}
{local('find_homography.py: ORB matches, RANSAC, and a check', """
import cv2
import numpy as np

a = cv2.imread("poster.jpg", cv2.IMREAD_GRAYSCALE)
b = cv2.imread("poster_on_wall.jpg", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(2000)
ka, da = orb.detectAndCompute(a, None)
kb, db = orb.detectAndCompute(b, None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(da, db, k=2)
good = [m for m, n in (p for p in pairs if len(p) == 2) if m.distance < 0.75 * n.distance]

src = np.float32([ka[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
dst = np.float32([kb[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
H, mask = cv2.findHomography(src, dst, cv2.RANSAC, ransacReprojThreshold=3.0)
print("inliers:", int(mask.sum()), "of", len(good))

h, w = a.shape
box = cv2.perspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2), H)
out = cv2.polylines(cv2.cvtColor(b, cv2.COLOR_GRAY2BGR), [np.int32(box)], True, (0, 255, 0), 3)
cv2.imwrite("found.png", out)
""", why='mask marks each match as inlier (1) or outlier (0). The defaults are a 3 pixel threshold, up to 2,000 rounds and 0.995 confidence. Newer OpenCV versions also offer improved RANSAC variants through flags such as cv2.USAC_MAGSAC.')}
''', kw=['RANSAC', 'random sample consensus', 'outliers', 'inliers', 'minimal sample', 'consensus', 'threshold', 'Fischler and Bolles', 'robust fitting', 'findHomography', 'mask', 'least squares'])

K.lesson('iterations', 'How many rounds does RANSAC need?', f'''
<p>RANSAC is random, so it can fail: by bad luck every sample might contain a wrong match. How many rounds make that risk small enough? The answer comes from a short chain of probabilities, and it is one of the most asked numbers in vision interviews and exams.</p>
{steps('Building the formula', [
    'Let e be the share of wrong matches (outliers). A single match picked at random is good with chance 1 − e.',
    'A sample of s matches is all good with chance (1 − e)<sup>s</sup>, because the picks are (nearly) independent.',
    'So one sample is spoiled with chance 1 − (1 − e)<sup>s</sup>, and all N samples are spoiled with chance (1 − (1 − e)<sup>s</sup>)<sup>N</sup>.',
    'We want that failure chance to be at most 1 − p, where p is the confidence, say 0.99.',
    'Take logs of both sides and solve for N.'])}
{fx('RANSAC iterations', '<i>N</i> = ' + frac('log(1 − <i>p</i>)', 'log(1 − (1 − <i>e</i>)<sup><i>s</i></sup>)'), 'Round up. <i>p</i> confidence, <i>e</i> outlier share, <i>s</i> sample size. With <i>p</i> = 0.99, <i>s</i> = 4 and <i>e</i> = 0.5, N = 72.', key=True)}
{viz('geo-ransacn')}
{table(['Sample size s', 'e = 10%', 'e = 30%', 'e = 50%', 'e = 70%'], [
    ['2 (line)', '3', '7', '17', '49'],
    ['4 (homography)', '5', '17', '72', '567'],
    ['7 (fundamental, 7 point)', '8', '54', '588', '20,233'],
    ['8 (fundamental, 8 point)', '9', '78', '1,177', '67,450']], cls='')}
<p>The table shows two lessons. RANSAC copes with many outliers when the sample is small, but the cost explodes as s grows, which is why researchers work so hard on <b>minimal solvers</b> that need the fewest points (for example 5 points for the essential matrix in chapter 3.3). And a good matcher before RANSAC pays twice: cutting outliers from 50% to 30% cuts the rounds for a homography from 72 to 17.</p>
<h3>Adaptive stopping</h3>
<p>You rarely know e in advance. The common trick is to start with a pessimistic guess, and every time a better model is found, update e from its inlier count and recompute N. The loop stops early when the matches are clean. OpenCV does this inside findHomography.</p>
{deep('better scores and smarter sampling', '<p>Plain RANSAC counts inliers, so every inlier scores the same and the threshold matters a lot. MSAC scores each inlier by its error (capped at the threshold), which picks more accurate models. PROSAC samples the best ranked matches first, which finds a good model much sooner when the ratio test scores are informative. MAGSAC and its successors remove the hard threshold by averaging over a range of noise levels. The USAC framework (Raguram and colleagues, 2013) packages these ideas, and OpenCV exposes several of them as USAC flags.</p>')}
''', kw=['RANSAC iterations', 'number of trials', 'confidence', 'outlier ratio', 'sample size', 'minimal solver', 'adaptive RANSAC', 'MSAC', 'PROSAC', 'MAGSAC', 'USAC', 'probability'])

K.lesson('stitching', 'Panorama stitching: from many photos to one', f'''
<p>Every phone can sweep a wide view into one long picture. Under the hood is the pipeline Brown and Lowe described in 2007 (their AutoStitch program), and it reuses everything from the last chapters.</p>
{steps('The stitching pipeline', [
    '<b>Features.</b> Find keypoints and descriptors in every photo (SIFT, ORB or a learned detector).',
    '<b>Match.</b> Match descriptors between overlapping photos, with the ratio test.',
    '<b>Robust model.</b> For each overlapping pair, run RANSAC to find the homography and its inliers. Pairs with too few inliers are not neighbours.',
    '<b>Bundle adjustment.</b> With many photos, small errors add up, so all camera rotations and focal lengths are refined together to agree with all matches at once (chapter 3.4).',
    '<b>Warp.</b> Project every photo onto one shared surface. For wide views a plane stretches the edges badly, so a cylinder or sphere is used.',
    '<b>Blend.</b> Correct exposure differences and blend the overlaps so no seam shows.'])}
{viz('geo-stitch')}
<h3>Hiding the seams</h3>
<p>Even perfectly aligned photos differ in brightness, because the camera changed its exposure as you turned. A hard cut shows a line in the sky. <b>Feathering</b> fades from one photo to the other across the overlap. Better still is <b>multi band blending</b> (Burt and Adelson, chapter 2.6): split each photo into a Laplacian pyramid, blend the coarse levels over a wide area and the fine levels over a narrow one, then rebuild. Broad colour changes fade smoothly while edges stay sharp. People who walked through the scene while you turned are another problem: they show up twice or as half ghosts, and stitchers try to put the seam where nothing moved.</p>
{local('stitch.py: the built in OpenCV stitcher', """
import cv2

files = ["pano1.jpg", "pano2.jpg", "pano3.jpg"]
images = [cv2.imread(f) for f in files]
stitcher = cv2.Stitcher_create(cv2.Stitcher_PANORAMA)     # or cv2.Stitcher_SCANS for flat documents
status, pano = stitcher.stitch(images)
if status == cv2.Stitcher_OK:
    cv2.imwrite("panorama.jpg", pano)
else:
    print("stitching failed, status", status)             # usually: not enough overlap or matches
""", why='Take the photos turning on the spot, with about a third of each frame overlapping the next. Status 1 means not enough matched features were found.')}
{lab('stitch your own room', '<ol><li>Stand still and take three photos of your room, turning about 30 degrees between them so each overlaps the next by about a third.</li><li>Run stitch.py. Look closely at the seams and at straight lines near the edges.</li><li>Now take three photos while walking a step sideways between them. Stitch again. Find the ghosts and bent edges near objects close to the camera, the parallax that no homography can explain.</li><li>Try cv2.Stitcher_SCANS on photos of a long poster or a whiteboard taken while sliding the phone along it.</li></ol>')}
''', kw=['panorama', 'stitching', 'AutoStitch', 'Brown and Lowe', 'bundle adjustment', 'cylindrical projection', 'spherical projection', 'blending', 'feathering', 'multi band blending', 'exposure compensation', 'ghosting', 'Stitcher_create'])

K.lesson('apps', 'Document scanners and AR overlays', f'''
<p>Two everyday apps run on homographies alone.</p>
<h3>A document scanner</h3>
<p>Scanner apps find the page in your photo and turn it into a flat, straight copy. The page is a plane, so a homography is exactly the right model. The steps join three chapters: find the page edges (Canny, 2.4), find the largest contour with four corners (approxPolyDP, 2.5), then map those four corners to a clean rectangle and warp (this chapter). A final adaptive threshold (2.5) makes the text crisp.</p>
{local('scan.py: a tiny document scanner', """
import cv2
import numpy as np

img = cv2.imread("receipt.jpg")
grey = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
edges = cv2.Canny(grey, 50, 150)
edges = cv2.dilate(edges, np.ones((3, 3), np.uint8))           # close small gaps in the border
contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
page = max(contours, key=cv2.contourArea)
quad = cv2.approxPolyDP(page, 0.02 * cv2.arcLength(page, True), True).reshape(-1, 2)
if len(quad) != 4:
    raise SystemExit("no four cornered page found")

s, d = quad.sum(1), np.diff(quad, axis=1).ravel()               # order: TL, TR, BR, BL
src = np.float32([quad[s.argmin()], quad[d.argmin()], quad[s.argmax()], quad[d.argmax()]])
W, H = 800, 1100
dst = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
M = cv2.getPerspectiveTransform(src, dst)
flat = cv2.warpPerspective(img, M, (W, H))
text = cv2.adaptiveThreshold(cv2.cvtColor(flat, cv2.COLOR_BGR2GRAY), 255,
                             cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15)
cv2.imwrite("scan.png", text)
""", why='The corner ordering trick: the top left corner has the smallest x + y, the bottom right the largest, the top right the smallest y − x and the bottom left the largest.')}
<h3>Augmented reality on a flat target</h3>
<p>Point your phone at a magazine page and a video plays on it, glued to the paper as you move. The page is a plane, so each frame needs one homography from the stored page to the live view. Find it with features and RANSAC, or with a printed square marker that is easy to detect. Then warp the video frame through <i>H</i> and paste it over the page. To draw 3D objects standing on the page, you also need the camera's focal length, which is the subject of the next chapter: with it, <i>H</i> can be split into the camera's rotation and position.</p>
{local('ar_overlay.py: paste a picture onto a detected marker', """
import cv2
import numpy as np

frame = cv2.imread("frame.jpg")
art = cv2.imread("art.jpg")
d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
detector = cv2.aruco.ArucoDetector(d)                  # OpenCV 4.7 and later
corners, ids, _ = detector.detectMarkers(frame)
if ids is not None:
    h, w = art.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    H, _ = cv2.findHomography(src, corners[0].reshape(4, 2))
    warped = cv2.warpPerspective(art, H, (frame.shape[1], frame.shape[0]))
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), H, (frame.shape[1], frame.shape[0]))
    frame[mask > 0] = warped[mask > 0]
cv2.imwrite("ar.jpg", frame)
""", why='Print a 4 × 4 ArUco marker from the OpenCV docs. Older OpenCV versions used cv2.aruco.detectMarkers(frame, d) without the detector object.')}
{ladder(
    '<p>When you photograph something flat, like a poster or a page, from the side, it looks squashed. A homography is a 3 × 3 table of numbers that undoes that squash. Four matching corners are enough to find it. If some matches are wrong, RANSAC keeps trying small random groups and trusts the answer most matches agree with.</p>',
    '<p>H maps plane to plane in homogeneous coordinates and has 8 DOF. It holds for planar scenes or a purely rotating camera. The DLT turns each pair into 2 linear equations, so 4 pairs give H. With noisy data, solve Ah = 0 by SVD after Hartley normalisation. RANSAC needs N = log(1 − p) ÷ log(1 − (1 − e)<sup>s</sup>) rounds. Stitching chains features, matching, RANSAC, bundle adjustment, warping and blending.</p>',
    '<p>A plane induced homography between two calibrated views is H = K′(R − t nᵀ ÷ d)K<sup>−1</sup>, and for pure rotation H = K R K<sup>−1</sup>, which is why panoramas can be built from rotations and focal lengths alone. The DLT minimises algebraic error, so it is refined by minimising symmetric transfer or reprojection error with Levenberg-Marquardt. Degenerate configurations (collinear points) make A rank deficient.</p>',
    '<p>Learned matchers and robust estimators are now combined end to end: differentiable RANSAC variants train the matcher with the geometric loss, and networks regress homographies directly for low texture scenes. Large panoramas and maps use global optimisation over thousands of images, and seam finding uses graph cuts. Gigapixel and 360 degree video stitching push all of these to real time on GPUs.</p>')}
''', kw=['document scanner', 'scanner app', 'warpPerspective', 'corner ordering', 'augmented reality', 'AR', 'ArUco', 'marker', 'planar target', 'overlay', 'approxPolyDP'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'How many degrees of freedom does a homography have?', ['6', '8', '9', '4'], 1,
       'Nine numbers, but scale does not matter.', 'Multiplying H by any number gives the same map, so 9 − 1 = 8.')
K.quiz('e', 'How many point pairs are needed to fix a homography?', ['2', '3', '4', '8'], 2,
       'Each pair gives two equations.', '8 unknowns ÷ 2 equations per pair = 4 pairs.')
K.quiz('e', 'RANSAC stands for', ['Random sample consensus', 'Rapid scan and correct', 'Robust affine sampling', 'Ranked sample count'], 0,
       'Random samples, then a vote.', 'Fischler and Bolles named it random sample consensus in 1981.')
K.quiz('e', 'A document scanner app can use one homography because', ['The page is a plane', 'Phones have two cameras', 'Text is black', 'The page is small'], 0,
       'When is one H enough?', 'Points on one plane map between two views by a single homography.')
K.quiz('m', 'You take panorama photos while walking sideways past nearby trees. What goes wrong?', ['Nothing', 'Parallax: near and far things shift differently, so no single homography fits and ghosts appear', 'The colours change', 'RANSAC runs forever'], 1,
       'Close one eye, then the other.', 'A homography only fits a plane or a purely rotating camera. Sideways motion with depth breaks it.')
K.quiz('m', 'In RANSAC, what makes a match an inlier?', ['It has the highest descriptor score', 'Its error under the current model is below a threshold', 'It was in the sample', 'It is near the image centre'], 1,
       'Agreement with the model.', 'The model is scored by how many matches it predicts within a few pixels.')
K.quiz('m', 'Why does RANSAC sample the minimum number of points (4 for a homography) rather than, say, 20?', ['It is required by law', 'The chance that a sample has no outlier falls fast with sample size, so small samples succeed far more often', 'Big samples are slower to store', 'Twenty points cannot define a homography'], 1,
       'Look at (1 − e) to the power s.', 'With half the matches wrong, 4 good picks happen 1 time in 16, 20 good picks about once in a million.')
K.quiz('m', 'What does the DLT do with each point pair?', ['Averages them', 'Multiplies out the division to get two linear equations in the entries of H', 'Rejects it if it is far', 'Rotates it'], 1,
       'Make it linear.', 'u (h31 x + h32 y + 1) = h11 x + h12 y + h13 is linear in the h values, and the same for v.')
K.quiz('h', 'With p = 0.99, s = 4 and e = 0.5, about how many RANSAC rounds are needed?', ['17', '72', '588', '5'], 1,
       'N = log(0.01) ÷ log(1 − 0.0625).', 'log(0.01) ÷ log(0.9375) ≈ 71.4, so 72 rounds.')
K.quiz('h', 'Why normalise point coordinates before the DLT?', ['To make H smaller', 'Pixel coordinates like 1,000 and the constant 1 sit in the same equations, which makes the system badly conditioned. Centring and scaling fixes it', 'To remove outliers', 'Because OpenCV needs floats'], 1,
       'Hartley 1997.', 'Normalised DLT gives much more accurate homographies and fundamental matrices for the same data.')
K.quiz('x', 'For a camera that only rotates, the homography between two views is', ['H = R', 'H = K R K<sup>−1</sup>', 'H = K t', 'H = I'], 1,
       'Map pixels to rays, rotate the rays, map back.', 'K<sup>−1</sup> turns pixels into ray directions, R turns them, K projects again. No depth is needed, which is why rotation only panoramas work.')
K.quiz('x', 'Multi band blending beats simple feathering because', ['It is faster', 'It blends coarse detail over a wide area and fine detail over a narrow one, so colours fade smoothly while edges do not ghost', 'It uses fewer images', 'It needs no alignment'], 1,
       'Laplacian pyramid levels.', 'Each pyramid level gets its own blend width, avoiding both visible seams and blurred double edges.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Each point pair gives 2 equations. How many equations do 4 pairs give?', '8', 'Multiply.',
       ['Pairs: 4.', 'Equations per pair: 2.', eq('4 × 2 = 8'), 'Exactly the 8 unknowns of H with h33 = 1.'], check=8)
K.calc('e', 'H = [[2, 0, 10], [0, 2, 20], [0, 0, 1]]. Where does (5, 5) go? Give u.', '20', 'W = 1 here.',
       ['X = 2 × 5 + 0 + 10 = 20.', 'W = 1.', eq('u = 20'), 'And v = 2 × 5 + 20 = 30. This H is an affine scale and shift.'], check=20)
K.calc('e', 'With p = 0.99, s = 2 (a line) and e = 0.5, how many RANSAC rounds? Round up.', '17', 'N = log(1 − p) ÷ log(1 − (1 − e)<sup>s</sup>).',
       ['(1 − e)<sup>2</sup> = 0.25, so 1 − 0.25 = 0.75.', 'log(0.01) ÷ log(0.75) = −4.605 ÷ −0.2877 ≈ 16.01.', eq('N = 17')], check=17)
K.calc('m', 'With p = 0.99, s = 4 and e = 0.5, how many rounds? Round up.', '72', '(1 − e)<sup>4</sup> = 0.0625.',
       ['1 − 0.0625 = 0.9375.', 'log(0.01) ÷ log(0.9375) = −4.605 ÷ −0.06454 ≈ 71.4.', eq('N = 72')], check=72)
K.calc('m', 'With p = 0.99, s = 4 and e = 0.3, how many rounds? Round up.', '17', '(0.7)<sup>4</sup> = 0.2401.',
       ['1 − 0.2401 = 0.7599.', 'log(0.01) ÷ log(0.7599) = −4.605 ÷ −0.2746 ≈ 16.8.', eq('N = 17')], check=17)
K.calc('m', 'H has bottom row [0.001, 0, 1] and top rows [[1, 0, 0], [0, 1, 0]]. Where does (500, 300) land? Give v to two decimals.', '200', 'Find W.',
       ['W = 0.001 × 500 + 1 = 1.5.', 'Y = 300.', eq('v = 300 ÷ 1.5 = 200'), 'And u = 500 ÷ 1.5 ≈ 333.33. Points further right shrink more.'], check=200)
K.calc('m', 'A RANSAC model is tested on 200 matches and 150 agree within 3 pixels. What is the estimated outlier share e?', '0.25', 'Outliers are the matches that do not agree.',
       ['Inliers: 150.', 'Outliers: 200 − 150 = 50.', eq('e = 50 ÷ 200 = 0.25'), 'Adaptive RANSAC now recomputes N with this e and may stop early.'], check=0.25)
K.calc('h', 'With p = 0.99, s = 8 and e = 0.5, how many rounds? Round up.', '1177', '(0.5)<sup>8</sup> = 1 ÷ 256.',
       ['1 − 1 ÷ 256 = 0.99609.', 'log(0.01) ÷ log(0.99609) = −4.605 ÷ −0.003914 ≈ 1,176.6.', eq('N = 1,177'), 'Sixteen times more than s = 4, from just four extra points per sample.'], check=1177)
K.calc('h', 'What is the chance that a 4 point sample has no outlier when e = 0.4? Give four decimals.', '0.1296', '(1 − e)<sup>s</sup>.',
       ['1 − e = 0.6.', '0.6<sup>4</sup> = 0.36 × 0.36.', eq('= 0.1296'), 'About 1 sample in 8 is clean.'], check=0.6 ** 4, tol=0.00006)
K.calc('h', 'You can afford 50 rounds, s = 4, e = 0.5. What confidence p do you get? Give three decimals.', '0.960', 'p = 1 − (1 − (1 − e)<sup>s</sup>)<sup>N</sup>.',
       ['1 − 0.0625 = 0.9375.', '0.9375<sup>50</sup> = e<sup>50 ln 0.9375</sup> = e<sup>−3.227</sup> ≈ 0.0397.', eq('p ≈ 1 − 0.0397 = 0.960')], check=1 - 0.9375 ** 50, tol=0.0006)
K.calc('h', 'A panorama uses 5 photos and every neighbouring pair overlaps. How many pairwise homographies link them in a chain?', '4', 'One per neighbouring pair.',
       ['Photos 1 and 2, 2 and 3, 3 and 4, 4 and 5.', eq('4 homographies'), 'Chaining them adds up small errors, which is why bundle adjustment refines all at once.'], check=4)
K.calc('x', 'For a rotating camera H = K R K<sup>−1</sup>. With f = 1000 pixels and a pan of 5° about the vertical axis, how far does the image centre move horizontally? Give one decimal.', '87.5', 'The centre ray turns by 5°, so it lands f tan 5° away.',
       ['tan 5° ≈ 0.08749.', 'Shift = f × tan 5° = 1000 × 0.08749.', eq('≈ 87.5 pixels'), 'Phones use the gyroscope to guess this shift and then refine it with features.'], check=87.5, tol=0.06)

# ---------------------------------------------------------------- assignments
K.assign('ransacN', 'e', 'RANSAC rounds',
         '<p>Write <code>ransac_rounds(p, e, s)</code> that returns N = log(1 − p) ÷ log(1 − (1 − e)<sup>s</sup>) rounded up to a whole number. If e is 0, return 1.</p>',
         '''
from math import log, ceil


def ransac_rounds(p, e, s):
    # your code here
    pass
''', [('ransac_rounds(0.99, 0.5, 4)', 72), ('ransac_rounds(0.99, 0.5, 2)', 17), ('ransac_rounds(0.99, 0.5, 8)', 1177), ('ransac_rounds(0.99, 0.0, 4)', 1)],
         '''
from math import log, ceil


def ransac_rounds(p, e, s):
    if e == 0:
        return 1
    return ceil(log(1 - p) / log(1 - (1 - e) ** s))
''', 'math.log and math.ceil do the work. Guard e = 0, where the bottom log would be log(0).',
         '<p>These three numbers, 17, 72 and 1,177, are worth remembering: a line, a homography and an 8 point fundamental matrix at 50% outliers.</p>')
K.assign('inliers', 'e', 'Count inliers of a line',
         '<p>Write <code>inliers(m, c, pts, thr)</code> that returns how many points (x, y) have a vertical error |y − (m x + c)| below <code>thr</code>.</p>',
         '''
def inliers(m, c, pts, thr):
    # your code here
    pass
''', [('inliers(2, 1, [(0, 1), (1, 3.2), (2, 9)], 0.5)', 2), ('inliers(0, 5, [(0, 5), (9, 5.4), (3, 4)], 0.5)', 2), ('inliers(1, 0, [], 1)', 0)],
         '''
def inliers(m, c, pts, thr):
    return sum(1 for x, y in pts if abs(y - (m * x + c)) < thr)
''', 'One line with a generator inside sum.',
         '<p>This score is the heart of RANSAC. The rest is picking samples and keeping the best count.</p>')
K.assign('shift', 'm', 'RANSAC for a pure shift',
         '<p>Two photos differ by a shift (dx, dy). <code>matches</code> is a list of ((x1, y1), (x2, y2)) pairs, some wrong. A shift needs one match, so try every match as the sample. Write <code>best_shift(matches, thr)</code> that returns (dx, dy, count) for the shift with the most matches whose error |x2 − x1 − dx| + |y2 − y1 − dy| is at most <code>thr</code>. On a tie keep the first.</p>',
         '''
def best_shift(matches, thr):
    # your code here
    pass
''', [('best_shift([((0, 0), (40, 0)), ((5, 5), (45, 5)), ((9, 2), (49, 3)), ((3, 3), (10, 30))], 2)', (40, 0, 3)),
      ('best_shift([((1, 1), (2, 2))], 0)', (1, 1, 1)),
      ('best_shift([((0, 0), (5, 5)), ((1, 0), (9, 9)), ((2, 0), (7, 5))], 0)', (5, 5, 2))],
         '''
def best_shift(matches, thr):
    best = None
    for (x1, y1), (x2, y2) in matches:
        dx, dy = x2 - x1, y2 - y1
        count = sum(1 for (a, b), (c, d) in matches if abs(c - a - dx) + abs(d - b - dy) <= thr)
        if best is None or count > best[2]:
            best = (dx, dy, count)
    return best
''', 'Each match proposes a shift. Score it against all matches and keep the best.',
         '<p>When the sample size is 1 you can simply try every match. For a homography you would need every set of 4, far too many, which is why RANSAC samples at random.</p>')
K.assign('dlt4', 'h', 'Homography from four pairs',
         '<p>Write <code>homography(src, dst)</code> for four pairs of points. Build the 8 × 8 DLT system with h33 = 1, solve it (Gaussian elimination is fine), and return H as three rows with every entry rounded to 4 decimals.</p>',
         '''
def homography(src, dst):
    # your code here
    pass
''', [('homography([(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 0), (2, 0), (2, 2), (0, 2)])', [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 1.0]]),
      ('homography([(0, 0), (1, 0), (1, 1), (0, 1)], [(10, 20), (11, 20), (11, 21), (10, 21)])', [[1.0, 0.0, 10.0], [0.0, 1.0, 20.0], [0.0, 0.0, 1.0]]),
      ('homography([(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 0), (1, 0), (2 / 3, 2 / 3), (0, 1)])', [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0], [1.0, 1.0, 1.0]])],
         '''
def homography(src, dst):
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    n = 8
    M = [row + [r] for row, r in zip(A, b)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                k = M[r][c] / M[c][c]
                M[r] = [a - k * q for a, q in zip(M[r], M[c])]
    h = [M[i][n] / M[i][i] for i in range(n)] + [1.0]
    return [[round(v, 4) + 0.0 for v in h[i:i + 3]] for i in (0, 3, 6)]
''', 'Two rows per pair, as in the lesson. Pick the largest pivot in each column to avoid dividing by zero.',
         '<p>The third test pulls the corner (1, 1) in to (2/3, 2/3) while the other three corners stay. Only a perspective H can do that, and its bottom row [1, 1, 1] is where the squeeze lives: at (1, 1), W = x + y + 1 = 3, so 2 ÷ 3 lands at two thirds.</p>')

# ---------------------------------------------------------------- summary
K.must('Homography', '3 × 3 H, (u, v) = (H x)₁₂ ÷ (H x)₃. 8 DOF. Valid for a planar scene or a purely rotating camera. Sideways motion with depth gives parallax that no H can fit.')
K.must('DLT', 'Each pair gives 2 linear equations, 4 pairs fix H (no 3 collinear). With many pairs solve Ah = 0 by SVD after Hartley normalisation, then refine the pixel error.')
K.must('RANSAC', 'Sample a minimal set, fit, count inliers under a threshold, keep the best, refit on its inliers. cv2.findHomography(src, dst, cv2.RANSAC, 3.0) returns H and an inlier mask.')
K.must('RANSAC rounds', 'N = log(1 − p) ÷ log(1 − (1 − e)^s). p = 0.99, e = 0.5: s = 2 gives 17, s = 4 gives 72, s = 8 gives 1,177. Fewer outliers and smaller samples cut N.')
K.must('Stitching', 'Features, ratio test matching, RANSAC homographies, bundle adjustment, warping onto a plane, cylinder or sphere, exposure compensation and multi band blending. cv2.Stitcher_create().')
K.must('Applications', 'Document scanner: Canny, largest 4 corner contour, getPerspectiveTransform, warpPerspective, adaptive threshold. AR on a plane: marker or features, H per frame. Broadcast graphics such as the 1st and Ten line (1998).')

T = K.topic(
    slug='homography-stitching', topic='homography', step=(3, 'Cameras and 3D geometry', 'cv-geometry', 'How a camera turns the 3D world into a flat picture, how to undo it, stitch photos together, measure depth with two eyes and rebuild whole scenes.', 'College and masters'),
    title='Homographies, RANSAC and panorama stitching', short='Homography and RANSAC', badge='3.1', minutes=60, added='2026-12-24',
    lead='Find the 3 × 3 homography that maps one plane into a photo from four point pairs, make it robust to wrong matches with RANSAC and know how many rounds that takes, then use it to stitch panoramas, scan documents and paste pictures onto the world.',
    desc='Homographies and their 8 degrees of freedom, when one homography is enough, the direct linear transform, normalisation and SVD, RANSAC and its iteration formula, adaptive stopping and modern variants, the panorama stitching pipeline and blending, document scanning and AR overlays.',
    summary='Homographies from 4 pairs with the DLT, RANSAC and its iteration count, panoramas, document scanners and AR.',
    keywords=['homography', 'DLT', 'RANSAC', 'outliers', 'findHomography', 'panorama', 'stitching', 'blending', 'document scanner', 'augmented reality', 'ArUco', 'perspective transform'],
    recap='<p>A homography maps one plane to another and is fixed by four point pairs through the DLT. Real matches contain mistakes, so RANSAC fits many tiny random samples and trusts the model most matches agree with, needing N = log(1 − p) ÷ log(1 − (1 − e)<sup>s</sup>) rounds. Chained and blended, homographies stitch panoramas, flatten documents and anchor AR content to flat surfaces.</p>')
