# Chapter 3.2: the camera model and calibration. The pinhole model and similar triangles, focal length in pixels,
# the intrinsic matrix K, extrinsics R and t, the projection matrix P = K[R|t], radial and tangential lens
# distortion, checkerboard calibration with Zhang's method, and reprojection error.
# Sources: Hartley and Zisserman, Multiple View Geometry (2nd ed.), chapter 6 (camera models), Szeliski, Computer
# Vision: Algorithms and Applications (2nd ed.), chapter 2 and section 11.1, Zhang, "A flexible new technique for
# camera calibration", IEEE TPAMI 22(11), 2000, and the Microsoft Research project page (a planar pattern at a few,
# at least two, orientations, replacing apparatus of two or three orthogonal planes). OpenCV 4.x Python calibration
# tutorial (docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html): distortion order (k1, k2, p1, p2, k3), the
# radial and tangential formulas, cornerSubPix criteria (30 iterations, 0.001), at least 10 test patterns,
# getOptimalNewCameraMatrix alpha 0 and 1, undistort, initUndistortRectifyMap and remap, projectPoints for the error.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('project', r'''
# Project a 3D point to a pixel with P = K [R | t]
from math import cos, sin, radians

fx, fy, cx, cy = 800, 800, 640, 360           # a 1280 x 720 camera
yaw = radians(float(input("camera turned left by (degrees): ")))
t = [0.0, 0.0, 0.0]                           # camera at the world origin

R = [[cos(yaw), 0, sin(yaw)],                 # turning the camera left moves the world right in the picture
     [0, 1, 0],
     [-sin(yaw), 0, cos(yaw)]]

def to_camera(Xw):
    return [sum(R[i][j] * Xw[j] for j in range(3)) + t[i] for i in range(3)]

def to_pixel(Xc):
    X, Y, Z = Xc
    if Z <= 0:
        return None                           # behind the camera
    return fx * X / Z + cx, fy * Y / Z + cy

points = {"door handle": [0.5, 0.2, 4.0], "lamp": [-1.0, -0.8, 3.0], "far tree": [2.0, -1.0, 20.0]}
for name, Xw in points.items():
    Xc = to_camera(Xw)
    px = to_pixel(Xc)
    where = "behind the camera" if px is None else f"pixel ({px[0]:.1f}, {px[1]:.1f})"
    inside = px is not None and 0 <= px[0] < 1280 and 0 <= px[1] < 720
    print(f"{name:12s} camera coords ({Xc[0]:.2f}, {Xc[1]:.2f}, {Xc[2]:.2f}) -> {where}{'' if inside else ', outside the picture'}")
''', stdin='10\n')

K.code('distort', r'''
# Radial and tangential lens distortion, and undoing it by fixed point iteration
k1, k2, p1, p2, k3 = [float(v) for v in input("k1 k2 p1 p2 k3: ").split()]

def distort(x, y):
    r2 = x * x + y * y
    radial = 1 + k1 * r2 + k2 * r2 * r2 + k3 * r2 ** 3
    xd = x * radial + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
    yd = y * radial + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    return xd, yd

def undistort(xd, yd, rounds=10):
    x, y = xd, yd                             # first guess: no distortion
    for i in range(rounds):
        r2 = x * x + y * y
        radial = 1 + k1 * r2 + k2 * r2 * r2 + k3 * r2 ** 3
        dx = 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
        dy = p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
        x, y = (xd - dx) / radial, (yd - dy) / radial
    return x, y

for x, y in [(0.0, 0.0), (0.2, 0.0), (0.4, 0.3), (0.6, 0.4)]:   # normalised coordinates X/Z, Y/Z
    xd, yd = distort(x, y)
    ux, uy = undistort(xd, yd)
    print(f"ideal ({x:.2f}, {y:.2f}) -> lens puts it at ({xd:.4f}, {yd:.4f}) -> undone ({ux:.4f}, {uy:.4f})")
print("k1 < 0 pulls points in (barrel), k1 > 0 pushes them out (pincushion)")
''', stdin='-0.28 0.07 0.001 -0.0005 0\n')

K.code('calib1d', r'''
# A tiny calibration: fit fx and cx from known 3D points by least squares, then report the reprojection error
import random

random.seed(int(input("random seed: ")))
true_fx, true_cx = 900.0, 640.0
noise = 0.5                                    # pixels of detection noise
board = [(x * 0.03, 0.0, 0.6 + z * 0.1) for x in range(-3, 4) for z in range(2)]   # corners 3 cm apart
obs = [true_fx * X / Z + true_cx + random.gauss(0, noise) for X, Y, Z in board]

# u = fx * a + cx with a = X / Z is a straight line in a, so ordinary least squares finds fx and cx
a = [X / Z for X, Y, Z in board]
n = len(a)
ma, mu = sum(a) / n, sum(obs) / n
fx = sum((ai - ma) * (ui - mu) for ai, ui in zip(a, obs)) / sum((ai - ma) ** 2 for ai in a)
cx = mu - fx * ma
err = [(fx * ai + cx - ui) for ai, ui in zip(a, obs)]
rms = (sum(e * e for e in err) / n) ** 0.5
print(f"{n} corners seen")
print(f"estimated fx = {fx:.1f} (true {true_fx}), cx = {cx:.1f} (true {true_cx})")
print(f"RMS reprojection error = {rms:.3f} pixels (the noise was {noise})")
''', stdin='4\n')

# ---------------------------------------------------------------- lessons
K.lesson('pinhole', 'The pinhole camera: why far things look small', f'''
<p>Make a small hole in one side of a dark box and hold it towards a sunny window. An upside down picture of the window appears on the far wall of the box. People have known this trick, the <b>camera obscura</b>, for over two thousand years, and every camera model in computer vision still starts from it. Light from each point of the scene travels in a straight line through the tiny hole and lands at exactly one spot on the back wall.</p>
<p>Put the hole at the origin and let the back wall sit a distance <i>f</i> behind it. A point in front of the camera at sideways position <i>X</i> and distance <i>Z</i> lands at height <i>x</i> on the wall. The two triangles, one outside the box and one inside, have the same angles, so their sides keep the same ratio. That is all the maths a camera does.</p>
{fxs(
    fx('Pinhole projection', '<i>x</i> = <i>f</i> ' + frac('<i>X</i>', '<i>Z</i>') + ', &nbsp; <i>y</i> = <i>f</i> ' + frac('<i>Y</i>', '<i>Z</i>'), 'Similar triangles. Doubling the distance Z halves the size in the picture. We flip the image plane to the front of the hole so the picture is the right way up.', key=True),
    fx('Focal length in pixels', '<i>f</i><sub>px</sub> = <i>f</i><sub>mm</sub> × ' + frac('image width in pixels', 'sensor width in mm'), 'Vision works in pixels, so the lens focal length is turned into pixels with the sensor size.'),
    fx('Field of view', 'FOV = 2 atan(' + frac('<i>W</i>', '2 <i>f</i><sub>px</sub>') + ')', 'W is the image width in pixels. A shorter focal length gives a wider view.'))}
{viz('geo-pinhole')}
<p>Two lessons hide in that little formula. First, the picture loses depth. A small car near you and a big lorry far away can make exactly the same shape on the sensor, because only the ratio X ÷ Z survives. Getting depth back needs a second view (chapter 3.3) or prior knowledge. Second, size in the picture falls as 1 ÷ Z. This is why a cricket ball bowled at you seems to grow faster and faster as it gets close, and why railway lines meet at the horizon.</p>
{code('project')}
<h3>Why a real camera has a lens</h3>
<p>A pinhole lets in so little light that a picture would take ages. A lens gathers light from a big opening and bends it back to the same spot, so it acts like a pinhole with a much larger hole. As long as the scene is in focus, the pinhole model still describes where each point lands. What the lens adds is a small bending of straight lines near the edges, which we fix later in this chapter.</p>
{note('Phone makers quote an "equivalent" focal length such as 26 mm. That number is for a full frame 36 mm wide sensor, not the real lens. For vision you want the focal length in pixels, which calibration measures for you.', 'tip')}
''', kw=['pinhole camera', 'camera obscura', 'similar triangles', 'perspective projection', 'focal length', 'focal length in pixels', 'field of view', 'FOV', 'depth ambiguity', 'image plane', 'lens', 'equivalent focal length'])

K.lesson('intrinsics', 'The intrinsic matrix K', f'''
<p>The pinhole formula puts the picture centre at zero. Pixel numbers in an image start at the top left corner. Pixels may also not be perfectly square. The <b>intrinsic matrix</b> <i>K</i> collects these facts about the inside of the camera into one 3 × 3 table, so that projection becomes a single matrix product in homogeneous coordinates (chapter 2.6).</p>
{fx('Intrinsic matrix', '<i>K</i> = ' + mat([['<i>f<sub>x</sub></i>', '<i>s</i>', '<i>c<sub>x</sub></i>'], ['0', '<i>f<sub>y</sub></i>', '<i>c<sub>y</sub></i>'], ['0', '0', '1']]) + ', &nbsp; ' + mat([['<i>u</i>′'], ['<i>v</i>′'], ['<i>w</i>′']]) + ' = <i>K</i> ' + mat([['<i>X</i>'], ['<i>Y</i>'], ['<i>Z</i>']]), 'Then u = u′ ÷ w′ and v = v′ ÷ w′. Here w′ = Z, so u = f<sub>x</sub> X ÷ Z + c<sub>x</sub>.', key=True)}
{table(['Entry', 'Name', 'What it means', 'Typical value'], [
    ['f<sub>x</sub>, f<sub>y</sub>', 'focal length in pixels', 'how strongly the camera magnifies, along x and along y', 'nearly equal, since modern pixels are square'],
    ['c<sub>x</sub>, c<sub>y</sub>', 'principal point', 'the pixel where the optical axis hits the sensor', 'close to the image centre, but rarely exactly on it'],
    ['s', 'skew', 'how far the pixel grid is from a right angle', '0 for almost every modern camera']], cls='')}
<p>So a camera has four or five <b>intrinsic</b> numbers. They belong to the camera and lens, not to where you hold it. They change only if you zoom, refocus a lot, or change the lens. A phone camera with automatic focus moves its lens a little, so precise work locks the focus before calibrating.</p>
<h3>Going backwards: from a pixel to a ray</h3>
<p>K can also be undone. <i>K</i><sup>−1</sup> turns a pixel (u, v, 1) into a direction (X ÷ Z, Y ÷ Z, 1), the ray of all 3D points that could have made that pixel. These are called <b>normalised coordinates</b>, the picture a camera with f = 1 and its centre at 0 would have taken. Much of 3D vision, including the essential matrix of chapter 3.3, works with rays like this instead of raw pixels.</p>
{fx('Pixel to ray', frac('<i>u</i> − <i>c<sub>x</sub></i>', '<i>f<sub>x</sub></i>') + ' = ' + frac('<i>X</i>', '<i>Z</i>'), 'With zero skew, each pixel coordinate is shifted by the principal point and divided by the focal length.')}
{note('If you resize an image by a factor s, multiply f<sub>x</sub>, f<sub>y</sub>, c<sub>x</sub> and c<sub>y</sub> by the same s. A K measured on 4,000 pixel wide photos is wrong for the same camera at 1,280 pixels until you scale it.', 'warn')}
''', kw=['intrinsic matrix', 'camera matrix', 'K', 'intrinsics', 'principal point', 'focal length in pixels', 'skew', 'square pixels', 'normalised coordinates', 'ray', 'inverse K', 'resize'])

K.lesson('extrinsics', 'Extrinsics R and t, and the projection matrix P', f'''
<p>K describes the inside of the camera. The <b>extrinsics</b> describe where the camera stands and which way it looks. They are a rotation <i>R</i> (3 × 3) and a translation <i>t</i> (3 numbers). Together they move a point from <b>world coordinates</b>, say metres measured from the corner of a room, into <b>camera coordinates</b>, where the camera sits at the origin and looks along Z.</p>
{steps('From a world point to a pixel', [
    '<b>World to camera.</b> X<sub>c</sub> = R X<sub>w</sub> + t. Now the point is measured from the camera, with Z the distance in front of it.',
    '<b>Project.</b> Divide by depth: (X<sub>c</sub> ÷ Z<sub>c</sub>, Y<sub>c</sub> ÷ Z<sub>c</sub>). This is where perspective happens.',
    '<b>Distort.</b> A real lens bends the ray a little (next lesson).',
    '<b>To pixels.</b> Multiply by K: u = f<sub>x</sub> x + c<sub>x</sub>, v = f<sub>y</sub> y + c<sub>y</sub>.'])}
{fx('The projection matrix', '<i>P</i> = <i>K</i> [<i>R</i> | <i>t</i>], &nbsp; ' + mat([['<i>u</i>′'], ['<i>v</i>′'], ['<i>w</i>′']]) + ' = <i>P</i> ' + mat([['<i>X</i>'], ['<i>Y</i>'], ['<i>Z</i>'], ['1']]), 'P is 3 × 4. [R | t] is R with t glued on as a fourth column. Without lens distortion, one matrix takes any world point to its pixel.', key=True)}
{viz('geo-kproj')}
<p>Count the numbers. R has 3 degrees of freedom (three angles), t has 3, and K has 5, so P has 11. It has 12 entries, but as with the homography only the ratios matter. Each known 3D point and its pixel give 2 equations, so 6 points are enough to find P with the same DLT idea as chapter 3.1. This is the oldest form of calibration, using a 3D object with known marks.</p>
<h3>Where is the camera?</h3>
<p>A common trap: t is <b>not</b> the camera position. It is where the world origin appears in camera coordinates. The camera centre C in world coordinates is the point that maps to the camera origin, so R C + t = 0, which gives C = −R<sup>T</sup> t. OpenCV stores R as a short <b>rotation vector</b> (rvec): its direction is the axis and its length is the angle in radians. cv2.Rodrigues converts between the two forms.</p>
{local('pose_from_points.py: where is the camera? solvePnP', """
import cv2
import numpy as np

K = np.array([[800, 0, 640], [0, 800, 360], [0, 0, 1]], dtype=np.float64)
dist = np.zeros(5)
# four corners of an A4 page lying flat on a table, in metres, and where they appear in the photo
obj = np.array([[0, 0, 0], [0.297, 0, 0], [0.297, 0.210, 0], [0, 0.210, 0]], dtype=np.float64)
img = np.array([[512, 402], [802, 398], [840, 560], [470, 566]], dtype=np.float64)

ok, rvec, tvec = cv2.solvePnP(obj, img, K, dist)
R, _ = cv2.Rodrigues(rvec)                 # rotation vector -> 3 x 3 matrix
C = -R.T @ tvec                            # camera centre in page coordinates
print("camera is at", C.ravel().round(3), "metres from the page corner")
back, _ = cv2.projectPoints(obj, rvec, tvec, K, dist)
print("reprojected corners:", back.reshape(-1, 2).round(1))
""", why='solvePnP finds R and t when K is known and you have at least four 3D points with their pixels. This is how AR apps place a 3D model on a marker, the step chapter 3.1 left for later.')}
''', kw=['extrinsics', 'rotation', 'translation', 'R and t', 'world coordinates', 'camera coordinates', 'projection matrix', 'P = K[R|t]', '11 degrees of freedom', 'camera centre', 'Rodrigues', 'rotation vector', 'solvePnP', 'pose'])

K.lesson('distortion', 'Lens distortion: when straight lines bend', f'''
<p>Look at a photo from a wide action camera or a car dashcam. Lamp posts near the edge bow outwards like the sides of a barrel. This is <b>radial distortion</b>: the lens bends rays more the further they are from the centre. Wide lenses usually show <b>barrel</b> distortion (points pulled in towards the centre, so lines bulge out) and some telephoto lenses show <b>pincushion</b> (points pushed out, so lines pinch in). A homography or the pinhole model alone cannot describe either, because they keep straight lines straight.</p>
{fxs(
    fx('Radial distortion', '<i>x</i><sub>d</sub> = <i>x</i> (1 + <i>k</i><sub>1</sub><i>r</i><sup>2</sup> + <i>k</i><sub>2</sub><i>r</i><sup>4</sup> + <i>k</i><sub>3</sub><i>r</i><sup>6</sup>), &nbsp; <i>r</i><sup>2</sup> = <i>x</i><sup>2</sup> + <i>y</i><sup>2</sup>', 'x and y are normalised coordinates (X ÷ Z, Y ÷ Z). The same factor scales y. k<sub>1</sub> &lt; 0 gives barrel, k<sub>1</sub> &gt; 0 gives pincushion.', key=True),
    fx('Tangential distortion', '<i>x</i><sub>d</sub> += 2<i>p</i><sub>1</sub><i>xy</i> + <i>p</i><sub>2</sub>(<i>r</i><sup>2</sup> + 2<i>x</i><sup>2</sup>), &nbsp; <i>y</i><sub>d</sub> += <i>p</i><sub>1</sub>(<i>r</i><sup>2</sup> + 2<i>y</i><sup>2</sup>) + 2<i>p</i><sub>2</sub><i>xy</i>', 'Caused by a lens that is not exactly parallel to the sensor. It is usually much smaller than the radial part.'))}
<p>OpenCV stores these five numbers in the order <b>(k1, k2, p1, p2, k3)</b>, the <code>dist</code> vector you get from calibration. Distortion is applied to the normalised coordinates, after dividing by Z and before multiplying by K. So the full chain is world, camera, divide, distort, K.</p>
{viz('geo-distort')}
{code('distort')}
<h3>Undistorting a picture</h3>
<p>Going forward through the formula is easy. Going backwards, from a distorted pixel to the ideal one, has no neat formula, so it is done by iteration, as in the program above: guess, see how far the guess lands from the target, correct, repeat. For a whole picture, OpenCV uses inverse warping (chapter 2.6): for every pixel of the straight output picture it works out where that pixel lies in the distorted photo and reads it there. cv2.undistort does it in one call. For video, cv2.initUndistortRectifyMap builds the lookup table once and cv2.remap applies it to every frame quickly.</p>
{note('Undistorting stretches the corners, so the straight picture either has curved black borders or must be cropped. cv2.getOptimalNewCameraMatrix chooses: alpha = 0 crops to keep only valid pixels, alpha = 1 keeps every source pixel with black borders.', 'tip')}
{deep('very wide lenses', '<p>The polynomial model works for ordinary lenses. Fisheye lenses that see 180 degrees or more bend rays so strongly that the polynomial in r breaks down. OpenCV has a separate cv2.fisheye module whose model uses the angle θ of the incoming ray: the distorted radius is θ (1 + k<sub>1</sub>θ<sup>2</sup> + k<sub>2</sub>θ<sup>4</sup> + k<sub>3</sub>θ<sup>6</sup> + k<sub>4</sub>θ<sup>8</sup>). Calibrate a fisheye camera with cv2.fisheye.calibrate, not with cv2.calibrateCamera.</p>')}
''', kw=['lens distortion', 'radial distortion', 'tangential distortion', 'barrel distortion', 'pincushion distortion', 'k1 k2 k3', 'p1 p2', 'distortion coefficients', 'undistort', 'initUndistortRectifyMap', 'remap', 'getOptimalNewCameraMatrix', 'fisheye'])

K.lesson('zhang', 'Calibrating with a checkerboard: Zhang\'s method', f'''
<p>To use any of this you need the real K and distortion of your camera. Finding them is <b>calibration</b>. The modern way needs nothing more than a printed checkerboard.</p>
{scene('a printed page that replaced a lab rig', '<p>Calibration used to mean an expensive object: two or three flat plates at exact right angles, covered with marks whose 3D positions were measured very precisely. Few people outside a lab had one. Around 1998 Zhengyou Zhang at Microsoft Research showed a far simpler way, published in IEEE Transactions on Pattern Analysis and Machine Intelligence in 2000. Print a pattern, stick it on something flat, and photograph it at a few different tilts. Neither the camera motion nor the board positions need to be known. The method also models radial lens distortion. Its ideas sit inside cv2.calibrateCamera, and it is why calibrating a webcam now takes a sheet of paper and ten minutes.</p>')}
<p>Why does a flat board work? Each board is a plane, so its view is a homography (chapter 3.1). For a plane at Z = 0 the projection P = K[r<sub>1</sub> r<sub>2</sub> r<sub>3</sub> t] loses the third column and becomes H = K[r<sub>1</sub> r<sub>2</sub> t]. The columns r<sub>1</sub> and r<sub>2</sub> of a rotation are at right angles and have the same length. Those two facts give two equations about K for every view. K has five unknowns, so three views are enough in theory, and two when the skew is taken as 0.</p>
{steps('What calibrateCamera does', [
    '<b>Find the corners.</b> In each photo find the inner corners of the board and refine them to a fraction of a pixel.',
    '<b>One homography per view.</b> The board corners have known positions (square size times grid index, Z = 0). Fit H for each photo.',
    '<b>Solve for K.</b> Each H gives two linear equations from the right angle and equal length rules. Solve them together.',
    '<b>Pose per view.</b> With K known, split each H into that view\'s R and t.',
    '<b>Refine everything.</b> Starting from this guess, adjust K, the distortion and every pose together with Levenberg-Marquardt to make the reprojection error as small as possible.'])}
{viz('geo-calib')}
{setup('a calibration on your own webcam or phone', [
    ('Install.', '<code>pip install opencv-python numpy</code> in the environment from chapter 1.3.'),
    ('Print the board.', 'Print a checkerboard such as the one in the OpenCV docs (search for pattern.png in the OpenCV repository), at 100% scale. Measure one square with a ruler, for example 25 mm.'),
    ('Make it flat.', 'Tape the page to a stiff board or a window. A bent page gives a wrong answer that looks fine.'),
    ('Take the photos.', 'Lock the focus and zoom. Take 15 to 20 photos with the board tilted different ways, close and far, and reaching the corners of the frame, not only the middle. The OpenCV tutorial asks for at least 10 good ones.'),
    ('Run calibrate.py.', 'Put the photos in a folder called calib and run the script below. Count your inner corners: a board of 10 × 7 squares has 9 × 6 inner corners.')])}
{local('calibrate.py: calibrate a camera from checkerboard photos', """
import glob
import cv2
import numpy as np

cols, rows, square = 9, 6, 0.025               # inner corners and square size in metres
objp = np.zeros((rows * cols, 3), np.float32)
objp[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square
criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

obj_pts, img_pts = [], []
for name in sorted(glob.glob("calib/*.jpg")):
    grey = cv2.cvtColor(cv2.imread(name), cv2.COLOR_BGR2GRAY)
    found, corners = cv2.findChessboardCorners(grey, (cols, rows), None)
    if not found:
        print("no board in", name)
        continue
    corners = cv2.cornerSubPix(grey, corners, (11, 11), (-1, -1), criteria)
    obj_pts.append(objp)
    img_pts.append(corners)

size = grey.shape[::-1]                          # (width, height)
rms, K, dist, rvecs, tvecs = cv2.calibrateCamera(obj_pts, img_pts, size, None, None)
print("views used:", len(obj_pts))
print("RMS reprojection error (pixels):", round(rms, 3))
print("K =\\n", K.round(1))
print("dist (k1, k2, p1, p2, k3) =", dist.ravel().round(4))
np.savez("camera.npz", K=K, dist=dist)
""", why='The first value calibrateCamera returns is the RMS reprojection error in pixels. Keep camera.npz, since every 3D step later needs K and dist.')}
''', kw=['camera calibration', 'Zhang', 'checkerboard', 'chessboard', 'calibrateCamera', 'findChessboardCorners', 'cornerSubPix', 'planar pattern', 'homography per view', 'Levenberg-Marquardt', 'intrinsics estimation', 'calibration photos'])

K.lesson('reproj', 'Reprojection error, and how to trust a calibration', f'''
<p>How do you know a calibration is right? You cannot see K. What you can do is use it: take the board corners in 3D, project them back into each photo with the estimated K, distortion and pose, and measure how far each projected corner lands from the corner the detector found. That gap is the <b>reprojection error</b>. It is the same score that the refinement step pushes down.</p>
{fx('RMS reprojection error', 'RMS = ' + sqrt(frac('1', '<i>N</i>') + ' Σ ‖ <b>x</b><sub>i</sub> − π(<i>K</i>, <i>d</i>, <i>R</i>, <i>t</i>, <b>X</b><sub>i</sub>) ‖<sup>2</sup>'), 'x<sub>i</sub> the detected corner, π the full projection with distortion d, X<sub>i</sub> the 3D corner, N the number of corners over all views.', key=True)}
{code('calib1d')}
<p>A small error is necessary but not enough. A calibration from ten photos all taken straight on, in the middle of the frame, can have a tiny error and still be wrong, because those photos never tested the lens edges or the depth effect. Good habits:</p>
<ul>
<li><b>Cover the frame.</b> Distortion is strongest at the edges, so put the board there.</li>
<li><b>Tilt the board.</b> Zhang's equations need different orientations. Parallel views add nothing.</li>
<li><b>Look at each view.</b> cv2.projectPoints gives the reprojected corners per photo. One photo with a much bigger error than the rest usually has motion blur or a wrong detection, and should be dropped.</li>
<li><b>Check with a straight line.</b> Undistort a photo of a door frame near the image edge. It should come out straight.</li>
</ul>
{local('check_calibration.py: per view error and an undistorted photo', """
import cv2
import numpy as np

# continue in calibrate.py after calibrateCamera
for i, (op, ip) in enumerate(zip(obj_pts, img_pts)):
    proj, _ = cv2.projectPoints(op, rvecs[i], tvecs[i], K, dist)
    e = np.sqrt(np.mean(np.sum((proj - ip) ** 2, axis=2)))
    print(f"view {i:2d}: {e:.3f} px")

img = cv2.imread("calib/test.jpg")
h, w = img.shape[:2]
newK, roi = cv2.getOptimalNewCameraMatrix(K, dist, (w, h), 1, (w, h))
straight = cv2.undistort(img, K, dist, None, newK)
x, y, rw, rh = roi
cv2.imwrite("undistorted.png", straight[y:y + rh, x:x + rw])
""", why='Sort the views by error. If one stands out, delete that photo and calibrate again.')}
<h3>Where calibration is used</h3>
<p>Every 3D task needs it: measuring a parcel from a photo, putting a virtual sofa on your floor in a shopping app, a robot arm grabbing a part, a car fusing its cameras with its radar. Stereo rigs (next chapter) calibrate both cameras and the rotation and shift between them with cv2.stereoCalibrate. Many devices are calibrated at the factory and store their K, so phone AR frameworks can hand the app the camera intrinsics for every frame.</p>
{ladder(
    '<p>A camera is like a box with a tiny hole. Things twice as far away look half as big. The camera has a few secret numbers: how much it zooms and where its centre is. We find them by photographing a printed checkerboard from different angles. Then the computer can tell where any point in the room will appear in the photo, and can straighten the bent lines a wide lens makes.</p>',
    '<p>Pinhole model x = fX ÷ Z. Intrinsics K hold f<sub>x</sub>, f<sub>y</sub>, c<sub>x</sub>, c<sub>y</sub> and skew. Extrinsics R, t move world points into the camera frame, so P = K[R | t] (11 DOF) maps world points to pixels. Distortion (k1, k2, p1, p2, k3) acts on normalised coordinates. Zhang\'s method fits one homography per checkerboard view, solves K from the orthonormality of r<sub>1</sub>, r<sub>2</sub>, and refines all parameters by minimising reprojection error.</p>',
    '<p>With B = K<sup>−T</sup>K<sup>−1</sup> (the image of the absolute conic), each view gives h<sub>1</sub><sup>T</sup>Bh<sub>2</sub> = 0 and h<sub>1</sub><sup>T</sup>Bh<sub>1</sub> = h<sub>2</sub><sup>T</sup>Bh<sub>2</sub>, two linear constraints on the 6 entries of the symmetric B up to scale. K follows by Cholesky. The final step is a nonlinear least squares problem over intrinsics, distortion and 6 pose parameters per view, solved with Levenberg-Marquardt. Uncertainty in the estimates comes from the inverse of JᵀJ at the solution.</p>',
    '<p>Research and industry go beyond the checkerboard: ChArUco boards survive partial views, self calibration recovers K from ordinary video without any pattern, rolling shutter and generic ray based models handle phone sensors and unusual optics, and learned methods estimate focal length and distortion from a single photo. Multi sensor rigs in cars calibrate cameras, lidar and IMU together, and keep checking the calibration online while driving.</p>')}
''', kw=['reprojection error', 'RMS error', 'projectPoints', 'calibration quality', 'per view error', 'getOptimalNewCameraMatrix', 'undistort', 'stereoCalibrate', 'factory calibration', 'ChArUco', 'self calibration'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In the pinhole model, an object moves from 5 m to 10 m away. Its size in the picture', ['Doubles', 'Halves', 'Stays the same', 'Drops to a quarter'], 1,
       'x = f X ÷ Z.', 'Size goes as 1 ÷ Z, so twice the distance gives half the size.')
K.quiz('e', 'Which numbers are intrinsic to a camera?', ['Its position in the room', 'Focal length and principal point', 'The rotation of the camera', 'The number of photos'], 1,
       'Inside the camera.', 'Intrinsics f<sub>x</sub>, f<sub>y</sub>, c<sub>x</sub>, c<sub>y</sub> and skew belong to the camera and lens. Position and rotation are extrinsics.')
K.quiz('e', 'The principal point is', ['The brightest pixel', 'The pixel where the optical axis meets the sensor', 'The top left pixel', 'The focal length'], 1,
       'c<sub>x</sub>, c<sub>y</sub>.', 'It is usually near the image centre, but calibration measures the exact spot.')
K.quiz('e', 'Wide angle lenses typically show', ['Pincushion distortion', 'Barrel distortion', 'No distortion', 'Colour distortion only'], 1,
       'Lines near the edge bow outwards.', 'Barrel distortion pulls points towards the centre more strongly as r grows, so k<sub>1</sub> is negative.')
K.quiz('m', 'The projection matrix P = K[R | t] has size', ['3 × 3', '3 × 4', '4 × 4', '2 × 3'], 1,
       'It takes (X, Y, Z, 1).', 'K is 3 × 3 and [R | t] is 3 × 4, so P is 3 × 4.')
K.quiz('m', 'In OpenCV the distortion vector from calibrateCamera is ordered', ['k1, k2, k3, p1, p2', 'k1, k2, p1, p2, k3', 'p1, p2, k1, k2, k3', 'k1, p1, k2, p2, k3'], 1,
       'The odd one out is at the end.', 'OpenCV uses (k1, k2, p1, p2, k3). k3 comes last because it was added later and is often 0.')
K.quiz('m', 'Why does Zhang\'s method photograph the board at several tilts?', ['To get more light', 'Each view gives only two equations about K, and parallel views repeat the same ones', 'To make the board bigger', 'Because the board moves'], 1,
       'Count the unknowns.', 'K has 5 unknowns and each view gives 2 constraints, so you need at least 3 views at different orientations.')
K.quiz('m', 'You calibrate a camera at 4000 × 3000 and then run your code on 1000 × 750 frames. What must you do to K?', ['Nothing', 'Divide f<sub>x</sub>, f<sub>y</sub>, c<sub>x</sub>, c<sub>y</sub> by 4', 'Multiply them by 4', 'Recalibrate the distortion only'], 1,
       'K is in pixels.', 'The image is 4 times smaller, so every pixel measure in K shrinks by 4. The distortion coefficients use normalised coordinates and stay the same.')
K.quiz('h', 'The camera centre in world coordinates is', ['t', '−R<sup>T</sup> t', 'R t', 'K t'], 1,
       'The centre maps to the camera origin.', 'R C + t = 0, so C = −R<sup>−1</sup> t = −R<sup>T</sup> t, since a rotation\'s inverse is its transpose.')
K.quiz('h', 'A calibration has an RMS error of 0.1 pixels, but all photos were taken straight on in the middle of the frame. What is the risk?', ['None, the error is small', 'The distortion near the edges and the focal length are poorly constrained, so the model may be wrong elsewhere', 'The error is too small to be real', 'The board was too big'], 1,
       'Small error on the data you showed it.', 'Reprojection error only checks the views used. Edges and tilts must be covered for the parameters to be trustworthy.')
K.quiz('h', 'How many 3D point and pixel pairs are needed at least to find P with the DLT?', ['4', '6', '8', '11'], 1,
       'P has 11 DOF, each pair gives 2 equations.', '11 ÷ 2 = 5.5, so 6 pairs, as long as they are not all on one plane.')
K.quiz('x', 'For a board at Z = 0, why is H = K[r<sub>1</sub> r<sub>2</sub> t]?', ['Because K is diagonal', 'Z = 0 multiplies the third column r<sub>3</sub> by zero, so it drops out', 'Because t is zero', 'Because the board is square'], 1,
       'Write out P (X, Y, 0, 1).', 'P(X, Y, 0, 1) = K(X r<sub>1</sub> + Y r<sub>2</sub> + t), a 3 × 3 map of (X, Y, 1). The orthonormality of r<sub>1</sub>, r<sub>2</sub> then constrains K.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'f = 500 pixels. A person 1.8 m tall stands 10 m away. How tall are they in the picture, in pixels?', '90', 'x = f X ÷ Z.',
       ['X = 1.8, Z = 10.', eq('500 × 1.8 ÷ 10 = 90'), 'At 20 m they would be 45 pixels tall.'], check=90)
K.calc('e', 'f<sub>x</sub> = 800, c<sub>x</sub> = 640. A point has X = 0.5, Z = 4 in camera coordinates. What is u?', '740', 'u = f<sub>x</sub> X ÷ Z + c<sub>x</sub>.',
       ['X ÷ Z = 0.125.', '800 × 0.125 = 100.', eq('u = 100 + 640 = 740')], check=740)
K.calc('e', 'A phone lens has f = 4 mm. The sensor is 6.4 mm wide and the photo 4000 pixels wide. What is f in pixels?', '2500', 'f<sub>px</sub> = f<sub>mm</sub> × width ÷ sensor width.',
       ['The sensor is 6.4 mm wide and holds 4000 pixels.', '4000 ÷ 6.4 = 625 pixels per mm.', eq('4 × 625 = 2500')], check=2500)
K.calc('e', 'How many numbers are in OpenCV\'s standard distortion vector?', '5', 'k1, k2, p1, p2, k3.',
       ['Three radial: k1, k2, k3.', 'Two tangential: p1, p2.', eq('3 + 2 = 5')], check=5)
K.calc('m', 'A 1920 pixel wide image has f<sub>x</sub> = 960. What is the horizontal field of view in degrees?', '90', 'FOV = 2 atan(W ÷ 2f).',
       ['W ÷ 2f = 1920 ÷ 1920 = 1.', 'atan(1) = 45 degrees.', eq('FOV = 90°')], check=90)
K.calc('m', 'A pixel is at u = 900 with f<sub>x</sub> = 800, c<sub>x</sub> = 640. What is X ÷ Z for its ray?', '0.325', '(u − c<sub>x</sub>) ÷ f<sub>x</sub>.',
       ['900 − 640 = 260.', eq('260 ÷ 800 = 0.325'), 'Any point with X = 0.325 Z lands on this pixel column.'], check=0.325, tol=0.001)
K.calc('m', 'Radial distortion only, k1 = −0.2, k2 = k3 = 0. Where does the normalised point x = 0.5, y = 0 land? Give x<sub>d</sub>.', '0.475', 'x<sub>d</sub> = x (1 + k<sub>1</sub>r<sup>2</sup>).',
       ['r<sup>2</sup> = 0.25.', '1 + (−0.2)(0.25) = 0.95.', eq('x<sub>d</sub> = 0.5 × 0.95 = 0.475'), 'Pulled in towards the centre: barrel distortion.'], check=0.475, tol=0.001)
K.calc('m', 'How many degrees of freedom does the projection matrix P have?', '11', 'Count K, R and t, or 12 entries minus scale.',
       ['K: 5 (f<sub>x</sub>, f<sub>y</sub>, c<sub>x</sub>, c<sub>y</sub>, s).', 'R: 3, t: 3.', eq('5 + 3 + 3 = 11'), 'The same as 12 entries minus 1 for scale.'], check=11)
K.calc('h', 'A camera has R = I and t = (0, 0, 5). Where is the camera centre on the Z axis?', '-5', 'C = −R<sup>T</sup> t.',
       ['R<sup>T</sup> = I.', eq('C = −(0, 0, 5) = (0, 0, −5)'), 'The camera stands 5 units behind the world origin, looking at it.'], check=-5)
K.calc('h', 'A camera is calibrated at 4000 pixels wide with f<sub>x</sub> = 3200. What is f<sub>x</sub> for frames resized to 1280 pixels wide?', '1024', 'Scale by 1280 ÷ 4000.',
       ['K is measured in pixels, so it scales with the image.', 'Scale s = 1280 ÷ 4000 = 0.32.', eq('3200 × 0.32 = 1024'), 'c<sub>x</sub>, c<sub>y</sub> and f<sub>y</sub> scale by the same 0.32.'], check=1024)
K.calc('h', 'Detected corners differ from reprojected ones by 0.3, 0.4, 0.0 and 0.5 pixels. What is the RMS error? Round to 3 decimals.', '0.354', 'Square, average, square root.',
       ['Squares: 0.09, 0.16, 0, 0.25. Sum 0.5.', 'Mean 0.125.', eq('√0.125 ≈ 0.354')], check=0.354, tol=0.001)
K.calc('x', 'Zhang\'s method with zero skew leaves 4 unknowns in K. Each view gives 2 equations. How many views at least?', '2', 'Divide and round up.',
       ['4 unknowns ÷ 2 per view = 2.', eq('2 views'), 'With the skew free (5 unknowns) you need 3 views. In practice use 10 or more for accuracy.'], check=2)

# ---------------------------------------------------------------- assignments
K.assign('project', 'e', 'Project a point with K',
         '<p>Write <code>project(K, P)</code> where <code>K</code> is a 3 × 3 list and <code>P</code> = (X, Y, Z) is already in camera coordinates. Return (u, v) rounded to 2 decimals, or <code>None</code> if Z ≤ 0.</p>',
         '''
def project(K, P):
    # your code here
    pass
''', [('project([[800, 0, 640], [0, 800, 360], [0, 0, 1]], (0.5, 0.2, 4))', (740.0, 400.0)),
      ('project([[500, 0, 320], [0, 500, 240], [0, 0, 1]], (0, 0, 2))', (320.0, 240.0)),
      ('project([[500, 0, 320], [0, 500, 240], [0, 0, 1]], (1, 1, -2))', None)],
         '''
def project(K, P):
    X, Y, Z = P
    if Z <= 0:
        return None
    u = K[0][0] * X / Z + K[0][1] * Y / Z + K[0][2]
    v = K[1][1] * Y / Z + K[1][2]
    return (round(u, 2), round(v, 2))
''', 'Divide by Z first, then multiply by K. Remember the skew term in the first row.',
         '<p>A point on the optical axis (X = Y = 0) always lands on the principal point, whatever its depth.</p>')
K.assign('radial', 'm', 'Apply lens distortion',
         '<p>Write <code>distort(x, y, k1, k2, p1, p2, k3)</code> for normalised coordinates, using OpenCV\'s model: radial factor 1 + k1 r² + k2 r⁴ + k3 r⁶ and the tangential terms from the lesson. Return (xd, yd) rounded to 4 decimals.</p>',
         '''
def distort(x, y, k1, k2, p1, p2, k3):
    # your code here
    pass
''', [('distort(0.5, 0.0, -0.2, 0, 0, 0, 0)', (0.475, 0.0)),
      ('distort(0.0, 0.0, -0.3, 0.1, 0.01, 0.01, 0.0)', (0.0, 0.0)),
      ('distort(0.3, 0.4, 0.1, 0, 0.01, 0, 0)', (0.3099, 0.4157))],
         '''
def distort(x, y, k1, k2, p1, p2, k3):
    r2 = x * x + y * y
    f = 1 + k1 * r2 + k2 * r2 ** 2 + k3 * r2 ** 3
    xd = x * f + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
    yd = y * f + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    return (round(xd, 4) + 0.0, round(yd, 4) + 0.0)
''', 'Work out r² once. The radial factor multiplies, the tangential terms add.',
         '<p>The centre never moves, whatever the coefficients. Distortion grows with distance from the centre, which is why the board must reach the frame edges during calibration.</p>')
K.assign('rms', 'm', 'Reprojection error',
         '<p>Write <code>rms_error(detected, projected)</code> for two lists of (u, v) pixels of the same length. Return the root mean square of the distances between matching points, rounded to 3 decimals.</p>',
         '''
def rms_error(detected, projected):
    # your code here
    pass
''', [('rms_error([(0, 0), (10, 10)], [(3, 4), (10, 10)])', 3.536),
      ('rms_error([(1, 1)], [(1, 1)])', 0.0),
      ('rms_error([(0, 0), (0, 0), (0, 0)], [(1, 0), (0, 2), (2, 2)])', 2.082)],
         '''
def rms_error(detected, projected):
    s = sum((a - c) ** 2 + (b - d) ** 2 for (a, b), (c, d) in zip(detected, projected))
    return round((s / len(detected)) ** 0.5, 3)
''', 'Sum the squared distances, divide by the number of points, take the square root.',
         '<p>This is the number cv2.calibrateCamera returns first. Squaring makes a few bad corners count heavily, which is exactly why it reveals a blurred photo.</p>')
K.assign('fov', 'h', 'Focal length from field of view',
         '<p>A spec sheet gives a horizontal field of view in degrees. Write <code>focal_from_fov(width, fov_deg)</code> that returns f<sub>x</sub> in pixels, rounded to 1 decimal, using FOV = 2 atan(W ÷ 2f).</p>',
         '''
def focal_from_fov(width, fov_deg):
    # your code here
    pass
''', [('focal_from_fov(1920, 90)', 960.0),
      ('focal_from_fov(640, 60)', 554.3),
      ('focal_from_fov(1280, 120)', 369.5)],
         '''
from math import tan, radians

def focal_from_fov(width, fov_deg):
    return round(width / (2 * tan(radians(fov_deg) / 2)), 1)
''', 'Solve the FOV formula for f: f = W ÷ (2 tan(FOV ÷ 2)).',
         '<p>This gives a rough K with no calibration, handy for a first test. The principal point is then guessed as the image centre, and distortion is ignored.</p>')

# ---------------------------------------------------------------- summary
K.must('Pinhole model', 'x = f X ÷ Z, y = f Y ÷ Z. Size falls as 1 ÷ Z and depth is lost. f<sub>px</sub> = f<sub>mm</sub> × image width ÷ sensor width. FOV = 2 atan(W ÷ 2f).')
K.must('Intrinsics K', '[[f<sub>x</sub>, s, c<sub>x</sub>], [0, f<sub>y</sub>, c<sub>y</sub>], [0, 0, 1]]. u = f<sub>x</sub> X ÷ Z + c<sub>x</sub>. K<sup>−1</sup> turns a pixel into a ray. Scale f and c with the image size.')
K.must('Extrinsics and P', 'X<sub>c</sub> = R X<sub>w</sub> + t. P = K[R | t], 3 × 4, 11 DOF. Camera centre C = −R<sup>T</sup> t. solvePnP finds R, t from 3D to 2D pairs. cv2.Rodrigues converts rvec and R.')
K.must('Distortion', 'Radial 1 + k<sub>1</sub>r² + k<sub>2</sub>r⁴ + k<sub>3</sub>r⁶ (barrel k<sub>1</sub> &lt; 0), tangential p<sub>1</sub>, p<sub>2</sub>. OpenCV order (k1, k2, p1, p2, k3) on normalised coordinates. cv2.undistort, or initUndistortRectifyMap plus remap for video. cv2.fisheye for very wide lenses.')
K.must('Zhang calibration', 'Flat checkerboard at several tilts. One H = K[r<sub>1</sub> r<sub>2</sub> t] per view, 2 equations on K per view, then Levenberg-Marquardt over everything. findChessboardCorners, cornerSubPix, calibrateCamera.')
K.must('Reprojection error', 'RMS distance between detected and reprojected corners, returned first by calibrateCamera. Small is needed but not enough: cover the frame edges, tilt the board, drop outlier views.')

T = K.topic(
    slug='camera-calibration', topic='camera calibration', step=(3, 'Cameras and 3D geometry', 'cv-geometry', 'How a camera turns the 3D world into a flat picture, how to undo it, stitch photos together, measure depth with two eyes and rebuild whole scenes.', 'College and masters'),
    title='The camera model and calibration', short='Camera calibration', badge='3.2', minutes=60, added='2026-12-24',
    lead='See how a pinhole camera turns a 3D point into a pixel, write it as P = K[R | t], model how a real lens bends straight lines, and measure your own camera with a printed checkerboard and Zhang\'s method.',
    desc='The pinhole model and similar triangles, focal length in pixels and field of view, the intrinsic matrix K, extrinsics R and t, the projection matrix and camera centre, solvePnP, radial and tangential lens distortion and undistortion, checkerboard calibration with Zhang\'s method in OpenCV, and reprojection error.',
    summary='Pinhole projection, K, R and t, P = K[R | t], lens distortion, Zhang checkerboard calibration and reprojection error.',
    keywords=['camera model', 'pinhole', 'intrinsics', 'extrinsics', 'projection matrix', 'focal length', 'principal point', 'lens distortion', 'calibration', 'checkerboard', 'Zhang', 'reprojection error', 'calibrateCamera', 'solvePnP'],
    recap='<p>A camera maps a 3D point to a pixel by moving it into the camera frame with R and t, dividing by depth, bending it with lens distortion and scaling it with K. Zhang\'s method measures K and the distortion from a few tilted views of a flat checkerboard, and the reprojection error tells you how well the model explains what the camera saw.</p>')
