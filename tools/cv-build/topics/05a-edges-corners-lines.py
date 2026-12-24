# Chapter 2.4: image gradients, the Canny edge detector, Harris and Shi-Tomasi corners, the Hough transform for
# lines and circles, FAST, BRIEF and ORB, and feature matching with the ratio test.
# Sources: Canny 1986 (IEEE PAMI), Harris and Stephens 1988 (Alvey Vision Conference), Shi and Tomasi 1994 (CVPR),
# Duda and Hart 1972 (CACM), Rosten and Drummond 2006 (ECCV), Rublee and colleagues 2011 (ICCV), Lowe 2004 (IJCV),
# OpenCV docs for Canny, cornerHarris, goodFeaturesToTrack, HoughLinesP, HoughCircles, ORB_create and BFMatcher.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('hysteresis', r'''
# Canny's last two stages on a tiny gradient map (already thinned by NMS)
mag = [[0,  30,  0,   0,   0, 0],
       [0, 120, 60,  0,   0, 0],
       [0,   0, 220, 90,  0, 0],
       [0,   0,  0, 140, 70, 0],
       [0,   0,  0,   0, 55, 0],
       [40,  0,  0,   0,  0, 0]]
low, high = [int(v) for v in input("low and high threshold: ").split()]

H, W = len(mag), len(mag[0])
strong = [(y, x) for y in range(H) for x in range(W) if mag[y][x] >= high]
weak = {(y, x) for y in range(H) for x in range(W) if low <= mag[y][x] < high}
print("strong:", strong)
print("weak:", sorted(weak))

edge = set(strong)
todo = list(strong)
while todo:                                  # grow from strong pixels
    y, x = todo.pop()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nb = (y + dy, x + dx)
            if nb in weak and nb not in edge:   # a weak pixel touching the edge joins it
                edge.add(nb)
                todo.append(nb)

for y in range(H):
    print("".join("#" if (y, x) in edge else "." for x in range(W)))
print("dropped weak pixels:", sorted(weak - edge))
''', stdin='50 130\n')

K.code('harris', r'''
# Harris response for three 3 x 3 windows of gradients (Ix, Iy)
k = float(input("Harris k: "))

windows = {
    "flat":   ([0, 1, 0, 0, 1, 0, 0, 0, 1], [1, 0, 0, 0, 0, 1, 0, 1, 0]),
    "edge":   ([9, 10, 9, 10, 11, 10, 9, 10, 9], [0, 1, 0, 0, 0, 1, 0, 0, 0]),
    "corner": ([9, 10, 0, 10, 8, 0, 0, 1, 0], [0, 0, 9, 1, 8, 10, 9, 10, 8]),
}
for name, (ix, iy) in windows.items():
    a = sum(v * v for v in ix)                 # sum of Ix squared
    c = sum(v * v for v in iy)                 # sum of Iy squared
    b = sum(p * q for p, q in zip(ix, iy))     # sum of Ix times Iy
    det = a * c - b * b
    trace = a + c
    R = det - k * trace ** 2
    print(f"{name:7s} M = [[{a}, {b}], [{b}, {c}]]  det = {det}  trace = {trace}  R = {R:.1f}")
''', stdin='0.05\n')

K.code('hough', r'''
# Hough voting: five edge points, theta in steps of 15 degrees, rho rounded to whole numbers
from math import cos, sin, radians

points = [(10, 0), (10, 5), (10, 12), (10, 20), (3, 7)]   # four on the line x = 10, one stray
step = int(input("theta step in degrees: "))

votes = {}
for x, y in points:
    for t in range(0, 180, step):
        rho = round(x * cos(radians(t)) + y * sin(radians(t)))
        votes[(t, rho)] = votes.get((t, rho), 0) + 1

best = sorted(votes.items(), key=lambda kv: -kv[1])[:3]
for (t, rho), n in best:
    print("theta", t, "rho", rho, "votes", n)
''', stdin='15\n')

# ---------------------------------------------------------------- lessons
K.lesson('gradrecap', 'Edges are where brightness changes fast', f'''
<p>Look at a cartoon. An artist draws only the outlines, and you still know it is a cat, a car or a cricket bat. Outlines are where one surface ends and another begins, and in a photo that is where the brightness changes quickly. Finding those places is the job of an <b>edge detector</b>. Chapter 1.2 met the first tool for it, the image <b>gradient</b>. This chapter builds the full set of classic tools that turn gradients into clean edges, corners, lines and matches between photos.</p>
{fxs(
    fx('Gradient', '∇<i>I</i> = (<i>I</i><sub><i>x</i></sub>, <i>I</i><sub><i>y</i></sub>)', '<i>I</i><sub><i>x</i></sub> is how fast brightness changes going right, <i>I</i><sub><i>y</i></sub> going down. Sobel kernels estimate both.', key=True),
    fx('Magnitude and direction', '|∇<i>I</i>| = ' + sqrt('<i>I</i><sub><i>x</i></sub>² + <i>I</i><sub><i>y</i></sub>²') + ', &nbsp; θ = atan2(<i>I</i><sub><i>y</i></sub>, <i>I</i><sub><i>x</i></sub>)', 'The arrow points from dark to bright. The edge itself runs at right angles to it.', key=True),
    fx('Sobel x kernel', mat([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]), 'Right column minus left column, with the middle row counted twice. Its transpose gives <i>I</i><sub><i>y</i></sub>.'))}
<p>A gradient on its own is not an edge map yet. It has three problems. Noise makes small random gradients everywhere. A real edge gives a thick ridge of large values, three or four pixels wide, because the change is spread out by the lens. And there is no clear line between big enough and too small. Canny's detector fixes all three, and you will step through it in the next lesson.</p>
{table(['What you find', 'What it is', 'Classic tool', 'Used for'], [
    ['Edges', 'Lines of fast change', 'Canny', 'Outlines, lane markings, document borders'],
    ['Corners', 'Points that change in every direction', 'Harris, Shi-Tomasi, FAST', 'Tracking, stitching, 3D'],
    ['Straight lines and circles', 'Shapes made of many edge pixels', 'Hough transform', 'Lanes, coins, pupils, road signs'],
    ['Descriptors', 'A fingerprint of the patch around a point', 'SIFT, ORB', 'Matching the same point in two photos']])}
{scene('the classic lane finder', '<p>Early lane keeping demos, and countless student projects since, use the same recipe: turn the dash camera frame grey, run Canny, keep only a triangle in front of the car, and run the Hough transform to find the two strongest straight lines. On a sunny highway with fresh white paint it works beautifully. Then the real world arrives. Tree shadows make strong edges that are not lanes. Worn paint makes weak ones. A car in front hides the markings, and at night the headlight glare floods the gradient. Modern driver assistance systems learn lane shapes with neural networks for exactly these reasons. But every one of those networks still starts by learning edge detectors in its first layer, and the classic pipeline remains the fastest way to understand what the network has to solve.</p>')}
{note('Smoothing first is not optional. A derivative makes noise louder, because noise changes quickly from pixel to pixel. Canny and Sobel both blur before or while they differentiate.', 'tip')}
''', kw=['edge', 'gradient', 'Sobel', 'magnitude', 'direction', 'atan2', 'edge map', 'lane detection', 'noise', 'smoothing'])

K.lesson('canny', 'The Canny edge detector', f'''
<p>In 1986 John Canny wrote down what a good edge detector should do. It should find all the real edges and few fake ones. It should put each edge in the right place. And it should mark each edge once, not as a thick band. Then he worked out a recipe that does this well, and it is still the default edge detector four decades later. It has four stages.</p>
{steps('Canny in four stages', [
    '<b>Smooth.</b> Blur with a Gaussian so single noisy pixels do not look like edges.',
    '<b>Gradient.</b> Run Sobel to get the magnitude and direction of change at every pixel.',
    '<b>Non maximum suppression (NMS).</b> Look across the edge, along the gradient direction. Keep a pixel only if it is larger than its two neighbours on that line. The thick ridge becomes a line one pixel wide.',
    '<b>Double threshold and hysteresis.</b> Pixels above the high threshold are strong edges. Pixels below the low threshold are dropped. Pixels in between are weak, and they are kept only if they connect to a strong pixel, directly or through other weak pixels.'])}
{viz('geo-canny')}
<h3>Why two thresholds</h3>
<p>With one threshold you face a bad choice. Set it high and a faint part of a real outline vanishes, so the edge breaks into dashes. Set it low and noise sneaks in. Hysteresis uses the idea of a <b>trusted friend</b>. A weak pixel on its own could be noise, but a weak pixel that touches a strong edge is probably the same edge getting fainter, so it is let in. Isolated weak pixels have no strong friend and are thrown away. Canny suggested a high threshold two to three times the low one.</p>
{fx('Direction bins for NMS', 'θ → 0°, 45°, 90° or 135°', 'The gradient angle is rounded to the nearest of four directions, so the two neighbours to compare are always real pixels.', key=True)}
{code('hysteresis')}
{local('canny_demo.py: edges of your own photo', """
import cv2

img = cv2.imread("photo.jpg", cv2.IMREAD_GRAYSCALE)
blur = cv2.GaussianBlur(img, (5, 5), 1.4)
edges = cv2.Canny(blur, 50, 150)              # low threshold, high threshold
cv2.imwrite("edges.png", edges)               # white edges on black

# a common rule of thumb: thresholds around the median brightness
import numpy as np
m = np.median(blur)
auto = cv2.Canny(blur, int(max(0, 0.66 * m)), int(min(255, 1.33 * m)))
cv2.imwrite("edges_auto.png", auto)
""", why='cv2.Canny also takes apertureSize (the Sobel size, 3 by default) and L2gradient=True, which uses the true √(Ix² + Iy²) instead of the faster |Ix| + |Iy|.')}
{note('Students often think NMS here is the same as NMS for detection boxes in chapter 6.3. The idea is the same, keep the local maximum and drop its neighbours, but here it runs along one gradient line per pixel instead of over overlapping boxes.', 'warn')}
''', kw=['Canny', 'non maximum suppression', 'NMS', 'double threshold', 'hysteresis', 'strong edge', 'weak edge', 'cv2.Canny', 'L2gradient', 'apertureSize', 'edge thinning'])

K.lesson('harris', 'Corners: Harris and Shi-Tomasi', f'''
<p>Imagine looking at a wall through a small cardboard tube. If you see plain paint, sliding the tube a little changes nothing. If you see the edge of a door frame, sliding along the frame changes nothing, but sliding across it changes everything. If you see the corner of a picture frame, sliding in <b>any</b> direction changes the view. That is a corner, and it is the most useful kind of point for a computer, because you can find exactly the same spot again in another photo.</p>
<h3>The structure tensor, in plain words</h3>
<p>Harris and Stephens turned the tube idea into a formula in 1988. Take a small window around a pixel. At every pixel in it you have a gradient arrow (<i>I</i><sub><i>x</i></sub>, <i>I</i><sub><i>y</i></sub>). Add up three things over the window: the squares of the x parts, the squares of the y parts, and the x part times the y part. Those three sums fill a 2 × 2 table called the <b>structure tensor</b> <i>M</i>. It is just a summary of which ways the arrows in the window point and how long they are.</p>
{fxs(
    fx('Structure tensor', '<i>M</i> = Σ<sub>window</sub> ' + mat([['<i>I</i><sub><i>x</i></sub>²', '<i>I</i><sub><i>x</i></sub><i>I</i><sub><i>y</i></sub>'], ['<i>I</i><sub><i>x</i></sub><i>I</i><sub><i>y</i></sub>', '<i>I</i><sub><i>y</i></sub>²']]), 'Often each term is weighted by a Gaussian so pixels near the centre count more.', key=True),
    fx('Harris response', '<i>R</i> = det(<i>M</i>) − <i>k</i> · (trace <i>M</i>)²', 'det = <i>ac</i> − <i>b</i>², trace = <i>a</i> + <i>c</i> for <i>M</i> = [[<i>a</i>, <i>b</i>], [<i>b</i>, <i>c</i>]]. <i>k</i> is usually 0.04 to 0.06.', key=True),
    fx('Shi-Tomasi score', '<i>R</i> = min(λ<sub>1</sub>, λ<sub>2</sub>)', 'The smaller eigenvalue of <i>M</i>. A corner needs both to be large.'))}
<p>The two <b>eigenvalues</b> λ<sub>1</sub> and λ<sub>2</sub> of <i>M</i> are the amount of change when the window slides in its most changing direction and in its least changing direction. You do not need to compute them. Harris noticed that det(<i>M</i>) = λ<sub>1</sub>λ<sub>2</sub> and trace(<i>M</i>) = λ<sub>1</sub> + λ<sub>2</sub>, so <i>R</i> can be read straight from the three sums.</p>
{table(['λ<sub>1</sub>', 'λ<sub>2</sub>', 'Window shows', 'Harris R'], [
    ['small', 'small', 'Flat area', 'Near 0'],
    ['large', 'small', 'Edge', 'Negative (the trace term wins)'],
    ['large', 'large', 'Corner', 'Large and positive']])}
{viz('geo-harris')}
{code('harris')}
<p>In 1994 Shi and Tomasi asked which points a tracker can follow best, and showed that the smaller eigenvalue is the right score. Their detector is OpenCV's <code>cv2.goodFeaturesToTrack</code>, the usual first step of the Lucas-Kanade tracker from chapter 4.1.</p>
{local('corners.py: Harris and Shi-Tomasi in OpenCV', """
import cv2
import numpy as np

img = cv2.imread("photo.jpg")
grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

R = cv2.cornerHarris(np.float32(grey), blockSize=2, ksize=3, k=0.04)
img[R > 0.01 * R.max()] = (0, 0, 255)                  # mark strong corners red

pts = cv2.goodFeaturesToTrack(grey, maxCorners=200, qualityLevel=0.01, minDistance=10)
for x, y in pts.reshape(-1, 2):
    cv2.circle(img, (int(x), int(y)), 4, (0, 255, 0), 1)
cv2.imwrite("corners.png", img)
""", why='blockSize is the window size, ksize the Sobel size. qualityLevel keeps corners whose score is at least that fraction of the best one.')}
''', kw=['corner', 'Harris', 'Shi-Tomasi', 'structure tensor', 'second moment matrix', 'eigenvalue', 'determinant', 'trace', 'cornerHarris', 'goodFeaturesToTrack', 'k parameter'])

K.lesson('hough', 'The Hough transform: lines and circles by voting', f'''
<p>Canny gives you edge pixels, but a road lane or the side of a building is a <b>straight line</b> made of hundreds of them, with gaps where paint is worn and extra pixels from noise. How do you find the line? The Hough transform, from a 1962 patent by Paul Hough and put in its modern form by Duda and Hart in 1972, answers with an election.</p>
<h3>Every point votes</h3>
<p>Through any one edge point pass endless lines at every angle. Write each line by two numbers: the angle θ of its normal and its distance ρ from the corner of the image. One point therefore votes for a whole curve of (θ, ρ) pairs, a wave shaped curve. Two points on the same line both vote for that line's (θ, ρ), so their waves cross there. A hundred points on a lane all cross in one cell, which collects a hundred votes. Noise points vote too, but their votes scatter and never pile up.</p>
{fxs(
    fx('Normal form of a line', 'ρ = <i>x</i> cos θ + <i>y</i> sin θ', 'θ from 0° to 180°, ρ can be negative. Unlike <i>y</i> = <i>mx</i> + <i>b</i>, it also works for vertical lines, where the slope <i>m</i> would be infinite.', key=True),
    fx('Accumulator size', 'cells = (180° ÷ Δθ) × (2ρ<sub>max</sub> ÷ Δρ + 1)', 'ρ<sub>max</sub> is the image diagonal. Finer steps give exact lines but cost memory and time.'),
    fx('Circle', '(<i>x</i> − <i>a</i>)² + (<i>y</i> − <i>b</i>)² = <i>r</i>²', 'Three unknowns, so votes go into a 3D accumulator. OpenCV uses the gradient direction to cut the work.'))}
{viz('geo-hough')}
{code('hough')}
{steps('Find the line through (10, 0) and (10, 20)', [
    'For θ = 0°: ρ = 10 × 1 + 0 = 10 for the first point and 10 × 1 + 20 × 0 = 10 for the second. Same cell, 2 votes.',
    'For θ = 90°: ρ = 0 for the first and 20 for the second. Different cells, 1 vote each.',
    'The winner is θ = 0°, ρ = 10, which is the vertical line x = 10. The slope form y = mx + b could not even write it.'])}
{local('hough_demo.py: lines and coins', """
import cv2
import numpy as np

img = cv2.imread("road.jpg")
grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
edges = cv2.Canny(cv2.GaussianBlur(grey, (5, 5), 0), 50, 150)

lines = cv2.HoughLinesP(edges, rho=1, theta=np.pi / 180, threshold=60,
                        minLineLength=40, maxLineGap=10)
for x1, y1, x2, y2 in (lines.reshape(-1, 4) if lines is not None else []):
    cv2.line(img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)

circles = cv2.HoughCircles(cv2.medianBlur(grey, 5), cv2.HOUGH_GRADIENT, dp=1.2,
                           minDist=20, param1=100, param2=30, minRadius=10, maxRadius=60)
if circles is not None:
    for x, y, r in np.round(circles[0]).astype(int):
        cv2.circle(img, (int(x), int(y)), int(r), (0, 0, 255), 2)
cv2.imwrite("hough.png", img)
""", why='HoughLinesP returns segments with end points, which is what you usually want. In HoughCircles, param1 is the high Canny threshold and param2 is the vote threshold: lower it to find more circles.')}
''', kw=['Hough transform', 'accumulator', 'voting', 'rho', 'theta', 'normal form', 'HoughLines', 'HoughLinesP', 'HoughCircles', 'lane detection', 'circles', 'coins'])

K.lesson('orb', 'Fast keypoints and binary descriptors: FAST, BRIEF and ORB', f'''
<p>SIFT from chapter 1.2 is accurate but slow, and for many years it was patented. Phones, drones and robots needed something that runs many times a second on a small chip. Three ideas from 2006 to 2011 gave them that.</p>
<h3>FAST: is this a corner? Ask a ring of 16 pixels</h3>
<p>Draw a circle of 16 pixels around a candidate pixel <i>p</i>. If at least <i>n</i> of them in a row are all brighter than <i>p</i> plus a threshold <i>t</i>, or all darker than <i>p</i> minus <i>t</i>, call <i>p</i> a corner. Rosten and Drummond (2006) made this extremely quick by checking a few ring pixels first and rejecting most candidates straight away. With <i>n</i> = 9 the detector is called FAST-9, the OpenCV default.</p>
<h3>BRIEF: a fingerprint made of yes and no answers</h3>
<p>To describe the patch around a keypoint, BRIEF (2010) asks 256 tiny questions: is pixel <i>a</i> brighter than pixel <i>b</i>? Each answer is one bit. The descriptor is 256 bits, only 32 bytes, compared with 128 numbers for SIFT. Two descriptors are compared by the <b>Hamming distance</b>, the number of bits that differ. A computer does that with one XOR and a bit count, which is far faster than the square roots SIFT needs.</p>
{fxs(
    fx('Hamming distance', '<i>d</i>(<i>a</i>, <i>b</i>) = popcount(<i>a</i> XOR <i>b</i>)', 'The number of positions where the bits differ. 0 means identical, 128 out of 256 is what two random strings give on average.', key=True),
    fx('FAST test', 'corner if <i>n</i> contiguous ring pixels are all &gt; <i>I</i><sub><i>p</i></sub> + <i>t</i> or all &lt; <i>I</i><sub><i>p</i></sub> − <i>t</i>', '16 pixels on a circle of radius 3. <i>n</i> = 9 or 12.'))}
<h3>ORB: oriented FAST and rotated BRIEF</h3>
<p>Plain BRIEF breaks when the picture rotates, and plain FAST has no sense of size. ORB, by Rublee and colleagues at Willow Garage in 2011, fixes both and was built as a free alternative to SIFT and SURF. It finds FAST corners on a pyramid of smaller and smaller copies of the image, which handles scale. It ranks them with the Harris score and keeps the best. It works out an angle for each from the centre of brightness of the patch, and turns the BRIEF questions by that angle, which handles rotation.</p>
{table(['', 'SIFT', 'ORB'], [
    ['Keypoints', 'Difference of Gaussians extrema', 'FAST-9 on an image pyramid, ranked by Harris'],
    ['Descriptor', '128 numbers (512 bytes as float32)', '256 bits (32 bytes)'],
    ['Distance', 'Euclidean (L2)', 'Hamming'],
    ['Speed', 'Slower', 'Real time on a phone'],
    ['Licence', 'Patent expired in 2020, now in main OpenCV as cv2.SIFT_create', 'Free from the start, cv2.ORB_create'],
    ['Robustness', 'Better under big changes of scale and light', 'Good enough for tracking, SLAM and stitching']])}
<p>ORB is the feature inside ORB-SLAM, the well known open source visual SLAM system you will meet in chapter 3.4.</p>
{deep('learned features: SuperPoint, LoFTR and LightGlue', '<p>Since about 2018, networks learn both the keypoints and the descriptors. SuperPoint (DeTone, Malisiewicz and Rabinovich, 2018) trains a small network to output corner heat maps and descriptors from synthetic shapes and warped photos. LoFTR (2021) matches whole images densely with a transformer and works even on blank walls with few corners. LightGlue (2023) is a fast learned matcher that replaces the ratio test with attention between the two sets of points. Classic ORB is still used where compute is tiny or the result must be fully predictable.</p>')}
''', kw=['FAST', 'FAST-9', 'BRIEF', 'ORB', 'binary descriptor', 'Hamming distance', 'XOR', 'popcount', 'image pyramid', 'orientation', 'SIFT', 'SURF', 'SuperPoint', 'LoFTR', 'LightGlue', 'ORB-SLAM'])

K.lesson('matching', 'Matching features and the ratio test', f'''
<p>Now you have keypoints and descriptors in two photos, say a poster on your wall and a phone photo of it taken from the side. Which point on the left is which on the right? The simplest answer is <b>brute force</b>: compare every descriptor on the left with every one on the right and pick the closest. With 500 points on each side that is 250,000 comparisons, which is nothing for a computer when each one is a Hamming distance.</p>
<h3>Closest is not enough</h3>
<p>Think of a building with forty identical windows. The closest match for one window might be the wrong window, simply because they all look alike. David Lowe's answer, published with SIFT in 2004, is to compare the <b>best</b> distance with the <b>second best</b>. If the best is clearly better, the match is distinctive and probably right. If the two are nearly equal, the point is ambiguous, so throw it away.</p>
{fx('Lowe ratio test', 'keep the match if ' + frac('<i>d</i><sub>1</sub>', '<i>d</i><sub>2</sub>') + ' &lt; τ, &nbsp; τ ≈ 0.7 to 0.8', '<i>d</i><sub>1</sub> is the distance to the nearest neighbour, <i>d</i><sub>2</sub> to the second nearest. Lowe reported that 0.8 removed about 90% of false matches while losing under 5% of correct ones.', key=True)}
{viz('geo-ratio')}
{table(['Filter', 'How it works', 'In OpenCV'], [
    ['Ratio test', 'Best distance must be clearly smaller than the second best', '<code>knnMatch(d1, d2, k=2)</code>, then compare'],
    ['Cross check', 'Keep a pair only if each is the other\'s nearest neighbour', '<code>cv2.BFMatcher(norm, crossCheck=True)</code>'],
    ['Geometry (RANSAC)', 'Keep matches that agree with one transform between the photos', '<code>cv2.findHomography(..., cv2.RANSAC)</code>, chapter 3.1']])}
{local('orb_match.py: match a poster in two photos', """
import cv2

a = cv2.imread("poster.jpg", cv2.IMREAD_GRAYSCALE)
b = cv2.imread("poster_on_wall.jpg", cv2.IMREAD_GRAYSCALE)

orb = cv2.ORB_create(nfeatures=1000)
kp_a, des_a = orb.detectAndCompute(a, None)
kp_b, des_b = orb.detectAndCompute(b, None)

bf = cv2.BFMatcher(cv2.NORM_HAMMING)          # Hamming for binary descriptors
pairs = bf.knnMatch(des_a, des_b, k=2)
good = [m for m, n in (p for p in pairs if len(p) == 2) if m.distance < 0.75 * n.distance]
print(len(kp_a), "and", len(kp_b), "keypoints,", len(good), "good matches")

out = cv2.drawMatches(a, kp_a, b, kp_b, good[:60], None,
                      flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS)
cv2.imwrite("matches.png", out)
""", why='Use cv2.NORM_HAMMING for ORB and BRIEF, cv2.NORM_L2 for SIFT. For hundreds of thousands of points, a FLANN matcher finds approximate neighbours much faster.')}
{ladder(
    '<p>Edges are where a picture changes from dark to light. Canny draws them as thin, tidy lines. Corners are spots that look different whichever way you move, so they are easy to find again. Hough finds straight lines by letting every edge dot vote. To match two photos, each corner gets a short barcode, and you pair barcodes that look alike, but only when the best pair is clearly better than the next best.</p>',
    '<p>Canny: Gaussian blur, Sobel, NMS along the gradient, double threshold with hysteresis. Harris: R = det M − k (trace M)², with M the windowed sum of gradient products. Shi-Tomasi uses min(λ<sub>1</sub>, λ<sub>2</sub>). Hough lines use ρ = x cos θ + y sin θ and an accumulator. ORB is FAST on a pyramid plus rotated 256 bit BRIEF, matched with Hamming distance and Lowe\'s ratio test.</p>',
    '<p>Canny\'s detector is the optimum of a trade off between detection, localisation and single response for step edges in white noise, and its first derivative of Gaussian is a close approximation. The structure tensor is the Hessian of the window\'s sum of squared differences under a small shift, so its eigenvectors are the principal directions of change. The ratio test approximates a likelihood ratio between the correct match and the background distribution of distances.</p>',
    '<p>Learned detectors and matchers (SuperPoint with SuperGlue or LightGlue, LoFTR, and dense matchers built on large pretrained backbones) now lead image matching benchmarks for wide baselines and night to day changes. Research also studies matching for 3D: features that stay consistent across many views feed structure from motion, where the final filter is always geometric verification with RANSAC.</p>')}
''', kw=['feature matching', 'brute force', 'BFMatcher', 'knnMatch', 'ratio test', 'Lowe', 'nearest neighbour', 'second nearest', 'cross check', 'FLANN', 'drawMatches', 'NORM_HAMMING', 'repeated pattern'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'An edge in a photo is a place where', ['The colour is red', 'Brightness changes quickly', 'The image ends', 'The picture is blurred'], 1,
       'Think of a cartoon outline.', 'Edges are where one surface meets another, which shows up as a fast change in brightness.')
K.quiz('e', 'What does the first stage of Canny do?', ['Thresholds the image', 'Smooths it with a Gaussian', 'Finds lines', 'Matches descriptors'], 1,
       'Derivatives make noise louder.', 'Blurring first stops single noisy pixels from looking like edges.')
K.quiz('e', 'Which kind of point is easiest to find again in another photo?', ['A point on a flat wall', 'A point on a straight edge', 'A corner', 'A blurry point'], 2,
       'Slide a small window. Where does it change in every direction?', 'A corner changes in every direction, so its position is fixed in both x and y.')
K.quiz('e', 'An ORB descriptor is made of', ['128 floating point numbers', '256 bits', 'One colour', 'A histogram of 9 bins'], 1,
       'Yes or no questions.', 'Each of 256 brightness comparisons gives one bit, 32 bytes in all.')
K.quiz('m', 'Why does Canny use two thresholds?', ['To run twice as fast', 'So faint parts of a real edge survive when they connect to strong parts, while isolated faint pixels are dropped', 'To find colours', 'To make edges thicker'], 1,
       'Weak pixels need a strong friend.', 'Hysteresis keeps weak pixels only when they link to a strong edge, so edges stay connected without letting noise in.')
K.quiz('m', 'Non maximum suppression in Canny compares each pixel with', ['All 8 neighbours', 'Its two neighbours along the gradient direction', 'The pixel above only', 'The image average'], 1,
       'Look across the edge.', 'Only the peak of the ridge across the edge survives, which thins the edge to one pixel.')
K.quiz('m', 'For a window on a straight edge, the eigenvalues of M are', ['Both small', 'One large, one small', 'Both large', 'Both negative'], 1,
       'Sliding along the edge changes nothing.', 'Change is large across the edge and near zero along it, so R comes out negative.')
K.quiz('m', 'Why does the Hough transform use ρ and θ instead of y = mx + b?', ['It is shorter', 'A vertical line has infinite slope m, while ρ and θ stay finite for every line', 'It needs fewer votes', 'It only works for circles'], 1,
       'Try writing x = 10 as y = mx + b.', 'Every line has a finite angle and distance, so the accumulator can be a simple finite grid.')
K.quiz('h', 'Which distance should you use to match ORB descriptors?', ['Euclidean', 'Hamming', 'Cosine', 'Manhattan on floats'], 1,
       'They are bit strings.', 'cv2.BFMatcher(cv2.NORM_HAMMING) counts differing bits with XOR and popcount.')
K.quiz('h', 'A query point has best distance 40 and second best 44. With a ratio of 0.8, the match is', ['Kept', 'Rejected', 'Kept twice', 'Undefined'], 1,
       '40 ÷ 44 ≈ 0.91.', '0.91 is above 0.8, so the two candidates are too similar and the match is thrown away as ambiguous.')
K.quiz('x', 'Harris writes R = det M − k (trace M)². Why not compute the eigenvalues directly?', ['They do not exist', 'det M = λ1λ2 and trace M = λ1 + λ2 give the same information without square roots', 'Eigenvalues are always equal', 'k replaces them'], 1,
       'Products and sums of eigenvalues.', 'Avoiding the square root in the eigenvalue formula made the detector cheaper on 1988 hardware, and it still is.')
K.quiz('x', 'Which problem does ORB fix that plain BRIEF has?', ['Colour', 'Rotation, by turning the comparison pattern by each keypoint\'s orientation', 'Memory', 'It needs no keypoints'], 1,
       'The O and the R in ORB.', 'ORB measures an orientation from the intensity centroid and steers the BRIEF tests, so a rotated patch gives the same bits.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'At a pixel, Ix = 30 and Iy = 40. What is the gradient magnitude?', '50', '√(Ix² + Iy²).',
       ['Ix² = 900, Iy² = 1,600.', 'Sum: 2,500.', eq('√2,500 = 50')], check=50)
K.calc('e', 'Same pixel. What is the gradient direction θ = atan2(Iy, Ix) in degrees? Give one decimal.', '53.1', 'atan2(40, 30).',
       ['Iy ÷ Ix = 40 ÷ 30 ≈ 1.333.', 'atan(1.333) ≈ 53.13°.', eq('θ ≈ 53.1°'), 'NMS rounds this to the 45° bin and compares the diagonal neighbours.'], check=53.1, tol=0.06)
K.calc('e', 'Canny uses low = 50 and high = 150. A pixel after NMS has magnitude 90. What class is it? Answer 0 for dropped, 1 for weak, 2 for strong.', '1', 'Compare with both thresholds.',
       ['90 is not below 50, so it is not dropped.', '90 is below 150, so it is not strong.', eq('50 ≤ 90 &lt; 150, weak = 1'), 'It survives only if it connects to a strong pixel.'], check=1)
K.calc('m', 'A window gives M = [[100, 0], [0, 100]] and k = 0.05. What is the Harris response R?', '8000', 'det − k × trace².',
       ['det = 100 × 100 − 0 = 10,000.', 'trace = 200, trace² = 40,000.', eq('R = 10,000 − 0.05 × 40,000 = 8,000'), 'Large and positive: a corner.'], check=8000)
K.calc('m', 'A window gives M = [[200, 0], [0, 2]] and k = 0.05. What is R?', '-1640.2', 'det − k × trace².',
       ['det = 200 × 2 = 400.', 'trace = 202, trace² = 40,804.', eq('R = 400 − 0.05 × 40,804 = 400 − 2,040.2 = −1,640.2'), 'Negative: an edge.'], check=400 - 0.05 * 202 ** 2, tol=0.01)
K.calc('m', 'What is the Shi-Tomasi score for M = [[200, 0], [0, 2]]?', '2', 'The smaller eigenvalue. M is diagonal.',
       ['For a diagonal matrix the eigenvalues are the diagonal entries.', 'λ<sub>1</sub> = 200, λ<sub>2</sub> = 2.', eq('min(200, 2) = 2'), 'Small, so not a good point to track.'], check=2)
K.calc('m', 'The point (3, 4) votes in a Hough accumulator. What is ρ at θ = 90°?', '4', 'ρ = x cos θ + y sin θ.',
       ['cos 90° = 0, sin 90° = 1.', 'ρ = 3 × 0 + 4 × 1.', eq('ρ = 4')], check=4)
K.calc('m', 'Same point (3, 4). What is ρ at θ = 45°? Give two decimals.', '4.95', 'cos 45° = sin 45° ≈ 0.7071.',
       ['ρ = 3 × 0.7071 + 4 × 0.7071.', '= 7 × 0.7071.', eq('ρ ≈ 4.95')], check=7 * 0.70710678, tol=0.006)
K.calc('h', 'A 640 × 480 image is searched with Δθ = 1° (180 bins) and Δρ = 1 pixel, ρ from −800 to 800. How many accumulator cells? (The diagonal is 800.)', '288180', '180 × number of ρ values.',
       ['ρ values: 800 − (−800) + 1 = 1,601.', 'θ values: 180.', eq('180 × 1,601 = 288,180 cells'), 'Each edge pixel adds 180 votes, one per θ.'], check=180 * 1601)
K.calc('h', 'Two ORB descriptors differ in their first byte only: 10110010 against 10011011. What is the Hamming distance?', '3', 'XOR, then count the ones.',
       ['XOR: 10110010 XOR 10011011 = 00101001.', 'Count the 1s: positions 3, 5 and 8.', eq('distance = 3')], check=bin(0b10110010 ^ 0b10011011).count('1'))
K.calc('h', 'Brute force matching of 1,000 ORB descriptors against 1,200. How many Hamming distances are computed?', '1200000', 'Every pair once.',
       ['Left: 1,000.', 'Right: 1,200.', eq('1,000 × 1,200 = 1,200,000'), 'Each is a few XOR and popcount instructions, so this still takes only milliseconds.'], check=1200000)
K.calc('x', 'A SIFT descriptor is 128 float32 numbers and an ORB descriptor is 256 bits. How many times more memory does SIFT need per keypoint?', '16', 'Bytes per descriptor.',
       ['SIFT: 128 × 4 = 512 bytes.', 'ORB: 256 ÷ 8 = 32 bytes.', eq('512 ÷ 32 = 16'), 'For 10,000 keypoints that is 5.1 MB against 320 KB.'], check=16)

# ---------------------------------------------------------------- assignments
K.assign('hyst', 'm', 'Hysteresis thresholding',
         '<p>Write <code>hysteresis(mag, low, high)</code>. <code>mag</code> is a list of rows of gradient magnitudes. Return a list of rows of 0 and 1: 1 for pixels that are strong (≥ high), or weak (≥ low and &lt; high) and connected to a strong pixel through a chain of weak or strong pixels using 8 neighbours.</p>',
         '''
def hysteresis(mag, low, high):
    # your code here
    pass
''', [('hysteresis([[0, 200, 80, 0]], 50, 150)', [[0, 1, 1, 0]]),
      ('hysteresis([[80, 0, 0, 200]], 50, 150)', [[0, 0, 0, 1]]),
      ('hysteresis([[200, 0], [0, 60], [60, 0]], 50, 150)', [[1, 0], [0, 1], [1, 0]]),
      ('hysteresis([[10, 20], [30, 40]], 50, 150)', [[0, 0], [0, 0]])],
         '''
def hysteresis(mag, low, high):
    H, W = len(mag), len(mag[0])
    out = [[0] * W for _ in range(H)]
    todo = [(y, x) for y in range(H) for x in range(W) if mag[y][x] >= high]
    for y, x in todo:
        out[y][x] = 1
    while todo:
        y, x = todo.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and not out[yy][xx] and mag[yy][xx] >= low:
                    out[yy][xx] = 1
                    todo.append((yy, xx))
    return out
''', 'Start a to do list with every strong pixel, then keep adding weak neighbours of pixels already in the edge.',
         '<p>The third test is a diagonal chain: the weak pixels at (1, 1) and (2, 0) join because each touches the edge diagonally. With only 4 neighbours the chain would break.</p>')
K.assign('harrisR', 'e', 'Harris response from gradients',
         '<p>Write <code>harris_r(ix, iy, k)</code>. <code>ix</code> and <code>iy</code> are lists with the gradients of every pixel in a window. Build a = Σ ix², b = Σ ix·iy, c = Σ iy², and return det − k·trace² rounded to 2 decimals.</p>',
         '''
def harris_r(ix, iy, k):
    # your code here
    pass
''', [('harris_r([10, 0], [0, 10], 0.05)', 8000.0), ('harris_r([10, 10], [0, 0], 0.05)', -2000.0), ('harris_r([0, 0], [0, 0], 0.04)', 0.0), ('harris_r([3, 1], [1, 3], 0.04)', 48.0)],
         '''
def harris_r(ix, iy, k):
    a = sum(v * v for v in ix)
    c = sum(v * v for v in iy)
    b = sum(p * q for p, q in zip(ix, iy))
    return round(a * c - b * b - k * (a + c) ** 2, 2)
''', 'Three sums, then det = ac − b² and trace = a + c.',
         '<p>The first test is a corner (gradients in two directions), the second an edge (both gradients point the same way), the third flat. Sign alone tells them apart.</p>')
K.assign('ratiotest', 'm', 'Match with the ratio test',
         '<p>Write <code>match(dist, ratio)</code>. <code>dist[i][j]</code> is the distance from query <code>i</code> to candidate <code>j</code> (at least two candidates). Return a list of <code>(i, j)</code> pairs for the queries whose best distance is less than <code>ratio</code> times the second best, with <code>j</code> the best candidate.</p>',
         '''
def match(dist, ratio):
    # your code here
    pass
''', [('match([[10, 40, 50], [30, 32, 90]], 0.8)', [(0, 0)]),
      ('match([[5, 1, 9], [7, 8, 2]], 0.8)', [(0, 1), (1, 2)]),
      ('match([[30, 32, 90]], 1.0)', [(0, 0)]),
      ('match([[4, 4]], 0.9)', [])],
         '''
def match(dist, ratio):
    out = []
    for i, row in enumerate(dist):
        order = sorted(range(len(row)), key=lambda j: row[j])
        best, second = order[0], order[1]
        if row[best] < ratio * row[second]:
            out.append((i, best))
    return out
''', 'Sort the candidate indices of each row by distance and compare the first two.',
         '<p>Query 1 in the first test (30 against 32) is the repeated window case. A ratio of 1.0 would keep it, and in a real building it would often be the wrong window.</p>')
K.assign('hamming', 'e', 'Hamming distance of binary descriptors',
         '<p>Write <code>hamming(a, b)</code> for two equal length lists of bytes (whole numbers 0 to 255). Return the number of bits that differ.</p>',
         '''
def hamming(a, b):
    # your code here
    pass
''', [('hamming([0], [255])', 8), ('hamming([178], [155])', 3), ('hamming([1, 2, 3], [1, 2, 3])', 0), ('hamming([15, 240], [0, 0])', 8)],
         '''
def hamming(a, b):
    return sum(bin(x ^ y).count("1") for x, y in zip(a, b))
''', 'x ^ y is XOR in Python, and bin(...).count("1") counts the ones.',
         '<p>178 and 155 are the bytes 10110010 and 10011011 from the worked problem. A full ORB descriptor is 32 such bytes.</p>')

# ---------------------------------------------------------------- summary
K.must('Gradients', '|∇I| = √(Ix² + Iy²), θ = atan2(Iy, Ix). Arrows point dark to bright, edges run across them. Smooth before you differentiate.')
K.must('Canny', 'Gaussian blur, Sobel, NMS along the gradient (4 direction bins), double threshold, hysteresis. High about 2 to 3 times low. cv2.Canny(img, low, high).')
K.must('Harris and Shi-Tomasi', 'M = Σ [[Ix², IxIy], [IxIy, Iy²]]. R = det − k trace², k 0.04 to 0.06. Corner R large, edge R negative, flat near 0. Shi-Tomasi min(λ1, λ2), cv2.goodFeaturesToTrack.')
K.must('Hough', 'ρ = x cos θ + y sin θ. Each edge point votes along a curve, the fullest cell is the line. Circles need (a, b, r). HoughLinesP gives segments.')
K.must('ORB', 'FAST-9 corners on a pyramid, Harris ranking, orientation from the intensity centroid, 256 bit rotated BRIEF. Match with Hamming distance.')
K.must('Ratio test', 'Keep a match if d1 ÷ d2 &lt; 0.7 to 0.8. Lowe: 0.8 removes about 90% of false matches and under 5% of correct ones. Then verify with RANSAC.')

T = K.topic(
    slug='edges-corners-lines', topic='edges-corners', step=(2, 'Images as numbers', 'cv-image-basics', 'How pictures are stored, coloured, compressed, measured and cleaned before any recognition happens.', 'School and college'),
    title='Edges, corners, lines and feature matching', short='Edges, corners and lines', badge='2.4', minutes=55, added='2026-12-24',
    lead='Turn gradients into clean one pixel edges with Canny, find corners with Harris and Shi-Tomasi, find lines and circles by Hough voting, and match points between photos with ORB descriptors and the ratio test.',
    desc='Image gradients and Sobel, the Canny pipeline with non maximum suppression and hysteresis, the structure tensor and the Harris response, Shi-Tomasi, the Hough transform for lines and circles, FAST, BRIEF and ORB, Hamming distance, brute force matching, the Lowe ratio test and learned matchers.',
    summary='Canny edges, Harris and Shi-Tomasi corners, Hough lines and circles, ORB descriptors and ratio test matching.',
    keywords=['Canny', 'edge detection', 'hysteresis', 'non maximum suppression', 'Harris', 'Shi-Tomasi', 'structure tensor', 'Hough transform', 'FAST', 'BRIEF', 'ORB', 'Hamming distance', 'ratio test', 'feature matching'],
    recap='<p>Canny turns noisy gradients into thin connected edges by blurring, thinning across the edge and keeping weak pixels only when they touch strong ones. Corners are where a window changes in every direction, which the structure tensor measures. Hough finds lines and circles by voting. ORB gives fast binary fingerprints, and the ratio test keeps only matches that are clearly better than the runner up.</p>')
