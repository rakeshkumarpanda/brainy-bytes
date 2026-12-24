# Chapter 3.4: rebuilding whole scenes. Triangulation and the triangulation angle, structure from motion and the
# COLMAP pipeline, bundle adjustment, visual SLAM with loop closure, point clouds and dense reconstruction, NeRF and
# 3D Gaussian splatting.
# Sources: Hartley and Zisserman, Multiple View Geometry (2nd ed.), chapter 12 (triangulation) and 18, Szeliski 2nd
# ed. chapter 11 (SfM and SLAM), 13 and 14, Triggs and colleagues 1999 (Bundle adjustment, a modern synthesis),
# Snavely, Seitz and Szeliski 2006 (Photo Tourism), Schonberger and Frahm 2016 (Structure from motion revisited,
# COLMAP) and the COLMAP command line docs (feature_extractor, exhaustive_matcher, mapper, image_undistorter,
# patch_match_stereo, stereo_fusion, automatic_reconstructor). ORB-SLAM: Mur-Artal, Montiel and Tardos, IEEE T-RO
# 2015, ORB-SLAM2 2017, ORB-SLAM3 (Campos and colleagues, IEEE T-RO, December 2021, GPLv3). NeRF project page
# (ECCV 2020: a fully connected network maps a 3D location and viewing direction to density and view dependent
# colour, rendered by volume rendering, trained from posed images). 3D Gaussian Splatting project page (SIGGRAPH
# 2023, ACM TOG, real time at 1080p, at least 100 fps, starts from the sparse SfM points). nerfstudio docs
# (ns-process-data images, ns-train nerfacto, ns-train splatfacto, ns-export gaussian-splat). Hawk-Eye: first used
# by Channel 4 on 21 May 2001, England v Pakistan at Lord's, up to ten cameras, ball positions triangulated across
# at least two cameras. iRobot press release, 16 September 2015: Roomba 980 with visual SLAM navigation. Google
# blog, 8 February 2023: immersive view fuses billions of Street View and aerial images, using NeRF.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('triangulate', r'''
# Midpoint triangulation: two rays that should meet, but miss a little because of noise
import random

random.seed(int(input("random seed: ")))
noise = 0.002                                           # direction noise, about 1 pixel at f = 500
c1, c2 = [0.0, 0.0, 0.0], [0.5, 0.0, 0.0]               # two cameras 50 cm apart
X = [0.2, 0.1, 4.0]                                     # the true point, 4 m away

def ray(c):
    d = [X[i] - c[i] for i in range(3)]
    n = sum(v * v for v in d) ** 0.5
    return [v / n + random.gauss(0, noise) for v in d]

def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

d1, d2 = ray(c1), ray(c2)
w = [c1[i] - c2[i] for i in range(3)]
a, b, c, d, e = dot(d1, d1), dot(d1, d2), dot(d2, d2), dot(d1, w), dot(d2, w)
s = (b * e - c * d) / (a * c - b * b)                   # closest points c1 + s d1 and c2 + t d2
t = (a * e - b * d) / (a * c - b * b)
p1 = [c1[i] + s * d1[i] for i in range(3)]
p2 = [c2[i] + t * d2[i] for i in range(3)]
mid = [(p1[i] + p2[i]) / 2 for i in range(3)]
gap = sum((p1[i] - p2[i]) ** 2 for i in range(3)) ** 0.5
print("estimate:", [round(v, 3) for v in mid], " true:", X)
print(f"the rays miss each other by {gap * 1000:.1f} mm, depth error {abs(mid[2] - X[2]) * 100:.1f} cm")
''', stdin='1\n')

K.code('gaussnewton', r'''
# Nonlinear triangulation in a flat 2D world: three 1D cameras look at one point. Gauss-Newton moves the guess
# until the reprojection error is as small as it can be. Bundle adjustment does this for everything at once.
f = 500.0
cams = [(-1.0, 0.0), (0.0, 0.0), (1.0, 0.0)]            # camera positions (x, z), all looking along +z
true = (0.3, 5.0)
obs = [f * (true[0] - cx) / (true[1] - cz) + n for (cx, cz), n in zip(cams, [0.4, -0.3, 0.2])]

x, z = [float(v) for v in input("first guess x z: ").split()]
for it in range(6):
    JtJ = [[0.0, 0.0], [0.0, 0.0]]
    Jtr = [0.0, 0.0]
    err2 = 0.0
    for (cx, cz), u in zip(cams, obs):
        dx, dz = x - cx, z - cz
        r = f * dx / dz - u                              # residual in pixels
        J = [f / dz, -f * dx / (dz * dz)]                # derivative of the projection
        err2 += r * r
        for i in range(2):
            Jtr[i] += J[i] * r
            for j in range(2):
                JtJ[i][j] += J[i] * J[j]
    det = JtJ[0][0] * JtJ[1][1] - JtJ[0][1] * JtJ[1][0]
    step_x = (JtJ[1][1] * Jtr[0] - JtJ[0][1] * Jtr[1]) / det
    step_z = (JtJ[0][0] * Jtr[1] - JtJ[1][0] * Jtr[0]) / det
    print(f"round {it}: guess ({x:.3f}, {z:.3f}), RMS error {(err2 / 3) ** 0.5:.3f} px")
    x, z = x - step_x, z - step_z
print("true point:", true)
''', stdin='0 3\n')

K.code('posegraph', r'''
# Loop closure on a square drive: odometry drifts, then the robot recognises its start and the error is spread out
from math import cos, sin, radians

bias = radians(float(input("heading error per turn (degrees): ")))
moves = [(1.0, 0.0)] * 4 + [(1.0, 90.0)] + [(1.0, 0.0)] * 3 + [(1.0, 90.0)] + [(1.0, 0.0)] * 3 + [(1.0, 90.0)] + [(1.0, 0.0)] * 3
x, y, h = 0.0, 0.0, 0.0
heads = []
for dist, turn in moves:
    h += radians(turn) + (bias if turn else 0.0)
    x, y = x + dist * cos(h), y + dist * sin(h)
    heads.append(h)
print(f"after {len(moves)} moves odometry says ({x:.2f}, {y:.2f}), the truth is (0, 0)")

# the loop closure says: back at the start, heading 270 degrees. Spread the heading error over the steps first
n = len(moves)
dh = heads[-1] - radians(270)
x, y = 0.0, 0.0
path = [(x, y)]
for i in range(n):
    hc = heads[i] - dh * (i + 1) / n
    x, y = x + moves[i][0] * cos(hc), y + moves[i][0] * sin(hc)
    path.append((x, y))
# then spread what is left of the position error evenly (least squares for equal weights)
fixed = [(px - x * i / n, py - y * i / n) for i, (px, py) in enumerate(path)]
print(f"heading error {dh * 57.3:.1f} degrees spread out, position error left ({x:.3f}, {y:.3f}) spread out")
print("corner after 8 moves:", tuple(round(v, 2) for v in fixed[8]), " true corner: (4, 4)")
''', stdin='4\n')

# ---------------------------------------------------------------- lessons
K.lesson('triangulate', 'Triangulation: two rays make a point', f'''
<p>Chapter 3.3 found depth for two parallel cameras. The general case is just as simple to picture. Each camera turns a pixel into a ray in space (chapter 3.2). If two cameras see the same point, the point is where their rays meet. Finding it is <b>triangulation</b>, the same idea surveyors used for centuries to map land from two hilltops.</p>
{scene('the ball tracker that settles cricket arguments', '<p>On 21 May 2001, in the Test match between England and Pakistan at Lord’s, the broadcaster Channel 4 showed viewers a new graphic: the path of each ball, drawn in 3D. The Hawk-Eye system uses up to ten fast cameras, usually mounted under the stadium roof. In every frame it finds the ball in each camera and compares where at least two cameras saw it at the same moment. Each sighting is a ray from a calibrated camera, and where the rays meet is the ball. A string of these points makes the trajectory, and the system extends it to predict whether the ball would have hit the stumps. That is triangulation, run many times a second.</p>')}
{fxs(
    fx('Linear triangulation', '<b>x</b><sub>1</sub> × (<i>P</i><sub>1</sub><b>X</b>) = 0, &nbsp; <b>x</b><sub>2</sub> × (<i>P</i><sub>2</sub><b>X</b>) = 0', 'Each view gives 2 independent linear equations in the 4 homogeneous unknowns of X. Stack them as A X = 0 and solve by SVD, like the DLT.', key=True),
    fx('Midpoint method', '<b>X</b> = ½ (<b>c</b><sub>1</sub> + <i>s</i> <b>d</b><sub>1</sub> + <b>c</b><sub>2</sub> + <i>t</i> <b>d</b><sub>2</sub>)', 'Noisy rays in 3D usually miss each other. Take the middle of the shortest segment that joins them.'))}
{viz('geo-triangulate')}
{code('triangulate')}
<p>The figure shows the most important practical lesson: the <b>triangulation angle</b>. When the two rays cross at a wide angle, a small pixel error moves the point only a little. When they are nearly parallel, because the cameras are close together or the point is far away, the same error slides the point a long way along the rays. Structure from motion programs therefore refuse to triangulate points seen only at a tiny angle.</p>
{local('triangulate.py: OpenCV triangulation from two projection matrices', """
import cv2
import numpy as np

K = np.array([[800, 0, 640], [0, 800, 360], [0, 0, 1]], dtype=np.float64)
P1 = K @ np.hstack([np.eye(3), np.zeros((3, 1))])                 # left camera at the origin
P2 = K @ np.hstack([np.eye(3), np.array([[-0.5], [0], [0]])])       # right camera 0.5 m to the right
pts1 = np.array([[680.0, 380.0], [500.0, 300.0]]).T                 # 2 x N pixel coordinates
pts2 = np.array([[580.0, 380.0], [420.0, 300.0]]).T
X = cv2.triangulatePoints(P1, P2, pts1, pts2)                        # 4 x N homogeneous points
X = (X[:3] / X[3]).T
print(X.round(3))                                                    # metres, in left camera coordinates
""", why='The result is homogeneous, so divide by the fourth row. Points from recoverPose (chapter 3.3) come out with an unknown scale, since t had length 1.')}
''', kw=['triangulation', 'rays', 'linear triangulation', 'midpoint method', 'triangulation angle', 'baseline', 'triangulatePoints', 'Hawk-Eye', 'ball tracking', 'homogeneous point', 'surveying'])

K.lesson('sfm', 'Structure from motion: cameras and points from a pile of photos', f'''
<p>Walk around a statue taking 50 photos with your phone. Nobody measured where you stood. Can a computer still work out every camera position and a 3D model of the statue? Yes. This is <b>structure from motion</b> (SfM): the structure is the 3D points, the motion is the cameras. It combines every tool from the last four chapters.</p>
{steps('Incremental SfM, as in COLMAP', [
    '<b>Features.</b> Find keypoints and descriptors in every photo (SIFT in COLMAP).',
    '<b>Matching.</b> Match photos against each other: all pairs for small sets, nearby or similar photos for large ones.',
    '<b>Geometric verification.</b> For each pair, fit F, E or H with RANSAC and keep only pairs with enough inliers. This builds a graph of which photos overlap.',
    '<b>Start with a good pair.</b> Pick two photos with many matches and a wide angle between them. Get R and t from E, and triangulate the first points.',
    '<b>Register the next photo.</b> Its features match known 3D points, so solvePnP with RANSAC finds its pose.',
    '<b>Triangulate</b> new points that this photo now sees from a wide enough angle.',
    '<b>Bundle adjust</b> to polish all cameras and points together, then remove points with large errors. Repeat from step 5 until no photo is left.'])}
<p>The idea grew up with internet photo collections. <b>Photo Tourism</b> (Snavely, Seitz and Szeliski, 2006) rebuilt famous places from photos taken by tourists, and later projects scaled the same pipeline to whole cities. <b>COLMAP</b> (Schönberger and Frahm, 2016) is the free tool most researchers and many companies use today, and it is the usual first step for NeRF and Gaussian splatting.</p>
{setup('run COLMAP on your own photos', [
    ('Install.', 'Linux: <code>conda install -c conda-forge colmap</code> (the route the nerfstudio docs suggest), or your package manager. Windows and macOS: download a release from the COLMAP GitHub page or build it with vcpkg. Check with <code>colmap -h</code>.'),
    ('Take the photos.', '30 to 100 sharp photos of an object or room, walking around it, with lots of overlap between neighbours. Avoid plain walls, mirrors and moving people.'),
    ('Arrange folders.', 'Make a project folder with a subfolder <code>images</code> holding the photos.'),
    ('Run it.', 'Use the one line command below, or the GUI (<code>colmap gui</code>, then Reconstruction, Automatic reconstruction).'),
    ('Look at it.', 'Open the sparse model in the COLMAP GUI, or the dense <code>fused.ply</code> point cloud in a viewer such as MeshLab.')])}
{local('colmap.sh: the whole pipeline, then step by step', """
# all in one
colmap automatic_reconstructor --workspace_path project --image_path project/images

# the same steps by hand
colmap feature_extractor --database_path project/database.db --image_path project/images
colmap exhaustive_matcher --database_path project/database.db
mkdir -p project/sparse
colmap mapper --database_path project/database.db --image_path project/images --output_path project/sparse
colmap image_undistorter --image_path project/images --input_path project/sparse/0 \\
    --output_path project/dense --output_type COLMAP --max_image_size 2000
colmap patch_match_stereo --workspace_path project/dense --workspace_format COLMAP \\
    --PatchMatchStereo.geom_consistency true
colmap stereo_fusion --workspace_path project/dense --workspace_format COLMAP \\
    --input_type geometric --output_path project/dense/fused.ply
""", lang='shell', why='The mapper does the incremental loop above. patch_match_stereo and stereo_fusion are the dense part: depth maps for every photo, merged into one point cloud. The dense steps need an NVIDIA GPU with CUDA.')}
{note('SfM from photos alone has an unknown scale, as in chapter 3.3. To get metres, put a ruler or a marker of known size in the scene, or use GPS tags.', 'warn')}
''', kw=['structure from motion', 'SfM', 'COLMAP', 'incremental SfM', 'geometric verification', 'image registration', 'solvePnP', 'Photo Tourism', 'scene graph', 'automatic_reconstructor', 'sparse reconstruction', 'dense reconstruction'])

K.lesson('bundle', 'Bundle adjustment: polish everything at once', f'''
<p>Each step of SfM adds a little error, and errors pile up as more photos join. <b>Bundle adjustment</b> fixes this by adjusting all camera poses, the intrinsics if wanted, and all 3D points together, so that every point reprojects as close as possible to where it was seen in every photo. The name comes from the bundles of light rays between each camera and the points, which are adjusted until they fit.</p>
{fx('Bundle adjustment', 'min over all <i>R</i><sub>j</sub>, <i>t</i><sub>j</sub>, <b>X</b><sub>i</sub> &nbsp; Σ<sub>i, j</sub> ρ( ‖ <b>x</b><sub>ij</sub> − π(<i>K</i><sub>j</sub>, <i>R</i><sub>j</sub>, <i>t</i><sub>j</sub>, <b>X</b><sub>i</sub>) ‖<sup>2</sup> )', 'x<sub>ij</sub> is where camera j saw point i, π the projection of chapter 3.2, ρ a robust loss that softens outliers. The same reprojection error as calibration, over everything.', key=True)}
{viz('geo-bundle')}
<p>This is a big nonlinear least squares problem, solved with <b>Gauss-Newton</b> or <b>Levenberg-Marquardt</b>. Each round makes a straight line guess of how the error changes with every number (the Jacobian), solves for the best small move, takes it, and repeats. The program below does it for a single point and three cameras, so you can watch the error fall in a few rounds.</p>
{code('gaussnewton')}
<h3>Why it is fast enough</h3>
<p>A city scale model can have thousands of cameras and millions of points, so tens of millions of unknowns. The trick is that each observation involves only one camera and one point. The Jacobian is almost all zeros, and solvers exploit that sparsity, for example with the Schur complement, which first eliminates the points and solves a much smaller system for the cameras. Libraries such as Ceres Solver and g2o are built for this.</p>
{deep('gauge freedom', '<p>Move, rotate or scale the whole reconstruction and every reprojection error stays the same. So the problem has 7 directions in which the answer is not fixed: 3 for position, 3 for rotation and 1 for scale. Solvers fix them by holding the first camera still and fixing one distance, or by adding a small damping term that the Levenberg-Marquardt method provides anyway.</p>')}
''', kw=['bundle adjustment', 'reprojection error', 'nonlinear least squares', 'Gauss-Newton', 'Levenberg-Marquardt', 'Jacobian', 'sparsity', 'Schur complement', 'robust loss', 'Ceres Solver', 'g2o', 'gauge freedom'])

K.lesson('slam', 'Visual SLAM: map the room while finding yourself in it', f'''
<p>SfM works on a finished pile of photos, often for minutes or hours. A robot or a headset cannot wait. It must know where it is now, from the camera stream, while it builds the map as it goes. That is <b>SLAM</b>, simultaneous localisation and mapping. It sounds like a chicken and egg problem, since you need the map to find yourself and your position to build the map, but doing both together works.</p>
{scene('the vacuum cleaner that learned to see', '<p>On 16 September 2015 iRobot announced the Roomba 980, its first robot vacuum to navigate with a camera and visual SLAM. Earlier models bumped around and covered the floor more or less at random. The 980 picked out landmarks in its camera view as it moved, built a map of the home, tracked where it was on that map, and so could clean in neat rows, go back to its dock to recharge and then return to the spot where it had stopped. The same idea, in more powerful forms, now runs inside phones, AR headsets, drones and warehouse robots.</p>')}
{steps('How a feature based SLAM system such as ORB-SLAM runs', [
    '<b>Tracking</b>, every frame: find ORB features, match them to map points, and solve the camera pose with PnP. This has to be fast.',
    '<b>Keyframes</b>: now and then keep a frame as a keyframe, when it sees enough new things.',
    '<b>Local mapping</b>: triangulate new points from nearby keyframes and run a local bundle adjustment on them.',
    '<b>Loop closing</b>: check whether the current view looks like an old keyframe, using a bag of visual words. If it does, the robot has come back to a known place.',
    '<b>Correct the drift</b>: add the loop as a constraint and optimise the whole trajectory (a pose graph), then the map.'])}
{viz('geo-loop')}
{code('posegraph')}
<p>Drift is the enemy. Each small error in tracking adds to the next, like walking blindfolded across a field. Loop closure is what saves long runs: recognising a place you have seen before tells you exactly how much error has built up, and the optimiser spreads that correction back along the whole path. ORB-SLAM (Mur-Artal, Montiel and Tardós, 2015), ORB-SLAM2 (2017) and ORB-SLAM3 (2021, which adds inertial sensors and fisheye lenses) are widely studied open source systems built this way.</p>
<h3>Add an IMU</h3>
<p>Cameras fail when the view is blurred or blank, and a single camera cannot tell scale. An inertial measurement unit (IMU) measures acceleration and rotation hundreds of times a second and knows which way is down. Fusing the two is <b>visual inertial odometry</b> (VIO). Phone AR frameworks such as ARKit and ARCore track the phone this way, which is why an AR sofa stays put when you walk around it.</p>
{local('Try ORB-SLAM3 on a public dataset (Ubuntu, from the project README)', """
# needs Ubuntu with OpenCV, Eigen3 and Pangolin installed, see the ORB_SLAM3 README
git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git
cd ORB_SLAM3
chmod +x build.sh
./build.sh
# then download a EuRoC sequence and run the stereo example given in the README
""", lang='shell', why='ORB-SLAM3 is released under GPLv3. The README lists the exact example commands for the EuRoC and TUM-VI datasets, which come with ground truth so you can measure the drift yourself.')}
''', kw=['SLAM', 'visual SLAM', 'localisation', 'mapping', 'ORB-SLAM', 'ORB-SLAM3', 'keyframes', 'tracking', 'local mapping', 'loop closure', 'bag of words', 'pose graph', 'drift', 'visual inertial odometry', 'VIO', 'IMU', 'Roomba'])

K.lesson('clouds', 'Point clouds, meshes and dense models', f'''
<p>SfM and SLAM give a <b>sparse</b> model: a few thousand to a few million points where features were found, plus the cameras. For many uses you want the whole surface. <b>Multi view stereo</b> (MVS) takes the known cameras and computes a depth map for every photo, using the matching ideas of chapter 3.3 across many views at once. The depth maps are then fused into one <b>dense point cloud</b>.</p>
{table(['Representation', 'What it is', 'Good for', 'Weak at'], [
    ['Point cloud', 'a list of 3D points, often with colour and a normal', 'quick to make, lidar and MVS output', 'no surface, holes between points'],
    ['Depth map', 'one depth value per pixel of one view', 'phones, stereo cameras, fusion', 'only what one camera sees'],
    ['Mesh', 'triangles joining points into a surface', 'games, 3D printing, measuring', 'hard to build cleanly from noisy points'],
    ['Voxel grid', 'a 3D grid of filled or empty boxes, or distances to the surface', 'robots planning paths, fusing depth frames', 'memory grows with the cube of the resolution'],
    ['Neural field or Gaussians', 'a learned function or millions of soft blobs', 'photo real new views', 'heavier to edit and measure']], cls='')}
<p>A mesh is usually built from a dense cloud with <b>Poisson surface reconstruction</b>, which fits a smooth closed surface through the points and their normals. Robots often keep a voxel map with a signed distance in each cell, which can be updated frame by frame from a depth camera.</p>
<h3>Where you meet 3D reconstruction</h3>
<ul>
<li><b>Maps.</b> Street View cars carry rings of cameras, and street level and aerial photos are aligned into 3D city models.</li>
<li><b>Robot vacuums and warehouse robots</b> run SLAM to know where they are and where they have cleaned.</li>
<li><b>AR glasses and phones</b> track themselves with VIO and keep a rough mesh of the room so virtual objects can sit on tables and hide behind sofas.</li>
<li><b>Heritage, film and games</b> scan buildings, actors and props with photogrammetry, which is SfM plus MVS.</li>
<li><b>Measuring</b> construction sites and crops from drone flights.</li>
</ul>
''', kw=['point cloud', 'dense reconstruction', 'multi view stereo', 'MVS', 'depth map fusion', 'mesh', 'Poisson surface reconstruction', 'voxel grid', 'signed distance', 'photogrammetry', 'Street View', '3D city model', 'AR glasses'])

K.lesson('neural', 'NeRF and 3D Gaussian splatting, explained simply', f'''
<p>Point clouds and meshes struggle with shiny cars, thin leaves and glass. Since 2020 a new family of methods asks a different question: forget building a perfect surface, can we learn a scene well enough to render a brand new photo from any viewpoint? This is <b>novel view synthesis</b>.</p>
<h3>NeRF: a scene stored in a neural network</h3>
<p>A <b>neural radiance field</b> (NeRF, Mildenhall and colleagues, ECCV 2020) is a small fully connected network. Give it a 3D position and a viewing direction, and it answers with a <b>density</b> (how much stuff is there) and a <b>colour</b> (which may change with direction, so shine works). To render a pixel, walk along the camera ray, ask the network at many points, and blend the answers from front to back, letting near solid stuff hide what is behind it. That blending is classic <b>volume rendering</b>, and because it is differentiable, the network can be trained by comparing rendered pixels with real photos whose camera poses came from COLMAP.</p>
{fx('Volume rendering along a ray', '<i>C</i> = Σ<sub>i</sub> <i>T</i><sub>i</sub> α<sub>i</sub> <b>c</b><sub>i</sub>, &nbsp; α<sub>i</sub> = 1 − e<sup>−σ<sub>i</sub>δ<sub>i</sub></sup>, &nbsp; <i>T</i><sub>i</sub> = Π<sub>j &lt; i</sub> (1 − α<sub>j</sub>)', 'σ density, δ the gap between samples, α how much of the light the sample stops, T how much light is still left when the ray reaches sample i.', key=True)}
{viz('geo-volrender')}
{scene('a city you can fly through', '<p>On 8 February 2023 Google announced that immersive view in Google Maps was rolling out in its first cities. Google wrote that it fuses billions of Street View and aerial images into a digital model of the world, and that it uses neural radiance fields to turn ordinary pictures into 3D representations, including the insides of some restaurants and shops. The pipeline is the one in this chapter: photos, camera poses, a learned 3D scene, and new views rendered from places no camera ever stood.</p>')}
<h3>3D Gaussian splatting: millions of soft blobs</h3>
<p>The original NeRF is slow, because every pixel needs many network calls. <b>3D Gaussian splatting</b> (Kerbl and colleagues, SIGGRAPH 2023) keeps the same volume rendering idea but stores the scene as millions of small coloured 3D blobs. Each Gaussian has a position, a shape and size (a stretched ellipsoid), an opacity, and a colour that can change with viewing direction. To render, the blobs are projected onto the screen, sorted by depth and blended, like spraying paint splats. It starts from the sparse SfM points, then moves, splits and deletes blobs during training. The paper reports real time rendering at 1080p, at least 100 frames a second, which is why splats spread quickly into phone apps, game engines and web viewers.</p>
{local('nerfstudio: train a splat of your own scene', """
# pip install nerfstudio   (needs an NVIDIA GPU with CUDA, and COLMAP and FFmpeg installed)
ns-process-data images --data my_photos --output-dir my_scene      # runs COLMAP for the poses
ns-train splatfacto --data my_scene                                  # 3D Gaussian splatting
ns-train nerfacto --data my_scene                                    # or a fast NeRF
ns-export gaussian-splat --load-config outputs/.../config.yml --output-dir exports/splat
""", lang='shell', why='ns-train prints a link to a web viewer where you can fly around the scene while it trains. Replace outputs/.../config.yml with the path ns-train printed. The exported .ply opens in many splat viewers.')}
{ladder(
    '<p>If two cameras see the same thing, the point is where their lines of sight cross. Take many photos while walking around and the computer works out where every photo was taken and builds a 3D cloud of points. A robot does the same live, and when it comes back to a place it knows, it fixes its mistakes. New methods learn the whole scene so you can make new photos from any angle.</p>',
    '<p>Triangulate with x × PX = 0 or the midpoint method, and prefer wide triangulation angles. Incremental SfM: features, matching, RANSAC verification, initial pair from E, register with PnP, triangulate, bundle adjust. BA minimises total reprojection error with LM, exploiting sparsity. SLAM tracks frames against a map, adds keyframes, closes loops with place recognition and pose graph optimisation. NeRF renders C = Σ T<sub>i</sub>α<sub>i</sub>c<sub>i</sub> from a network, 3DGS from projected Gaussians.</p>',
    '<p>BA normal equations JᵀJ δ = −Jᵀr have an arrow shaped sparse structure. The Schur complement reduces them to a camera only system, solved by sparse Cholesky or preconditioned conjugate gradients. The BA problem has a 7 DOF gauge (similarity transform). Monocular SLAM also drifts in scale, which Sim(3) pose graphs correct at loop closure. NeRF needs positional encoding of inputs to learn fine detail, and 3DGS needs adaptive density control and a tile based rasteriser to train quickly.</p>',
    '<p>Research is merging these steps. Learned matchers and feed forward networks predict cameras and dense geometry directly from a set of images. Gaussian splatting is being extended to moving scenes, large cities and SLAM itself, and to editing and relighting. Open problems include scale and drift without loop closures, reflective and transparent surfaces, and honest uncertainty for robots that act on these maps.</p>')}
''', kw=['NeRF', 'neural radiance field', 'novel view synthesis', 'volume rendering', 'density', 'transmittance', 'alpha compositing', '3D Gaussian splatting', 'Gaussian splats', 'splatfacto', 'nerfstudio', 'immersive view', 'real time rendering'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Triangulation finds a 3D point by', ['Averaging pixel colours', 'Intersecting the rays from two or more cameras', 'Counting edges', 'Measuring brightness'], 1,
       'Two lines of sight.', 'Each camera gives a ray through the pixel. The point is where the rays meet.')
K.quiz('e', 'In structure from motion, the structure and the motion are', ['Colours and textures', 'The 3D points and the camera poses', 'The edges and corners', 'The network weights'], 1,
       'What is unknown at the start?', 'SfM recovers the 3D points (structure) and where every camera was (motion).')
K.quiz('e', 'SLAM stands for', ['Simple layered area mapping', 'Simultaneous localisation and mapping', 'Stereo light and motion', 'Scaled landmark matching'], 1,
       'Two jobs at once.', 'The system finds where it is and builds the map at the same time.')
K.quiz('e', 'What does loop closure do?', ['Ends the program', 'Recognises a place seen before and uses it to correct the built up drift', 'Closes the camera shutter', 'Joins two point clouds by colour'], 1,
       'Coming back home.', 'Knowing you are back at a known place shows how much error has piled up, and the optimiser spreads the correction.')
K.quiz('m', 'Why are points seen at a tiny triangulation angle unreliable?', ['They are too bright', 'The rays are nearly parallel, so a small pixel error moves the point far along them', 'They are always outliers', 'OpenCV cannot handle them'], 1,
       'Think of two almost parallel lines.', 'A narrow crossing angle stretches the uncertainty along the rays, so depth becomes very uncertain.')
K.quiz('m', 'In incremental SfM, how is a new photo added to the model?', ['By guessing its pose', 'Its features are matched to existing 3D points and PnP with RANSAC finds its pose', 'By stitching it as a panorama', 'By rerunning everything from scratch'], 1,
       '3D points and their pixels.', 'Known 3D to 2D matches give the camera pose through solvePnP, then new points are triangulated.')
K.quiz('m', 'Bundle adjustment minimises', ['The number of photos', 'The total reprojection error over all cameras and points', 'The file size', 'The number of features'], 1,
       'The same score as calibration.', 'It adjusts every pose and point so that all projections match their observations as closely as possible.')
K.quiz('m', 'In NeRF, what does the network output for a 3D position and viewing direction?', ['A class label', 'A density and a colour', 'A bounding box', 'A depth map'], 1,
       'Radiance field.', 'Density says how much stuff is there, colour what light it sends towards the viewer. Volume rendering turns these into pixels.')
K.quiz('h', 'Why can a city scale bundle adjustment be solved at all?', ['Computers are infinitely fast', 'Each observation touches only one camera and one point, so the system is sparse and the Schur complement shrinks it', 'It uses only 10 photos', 'It skips the points'], 1,
       'Most of the Jacobian is zero.', 'Sparse solvers eliminate the points first and solve a much smaller camera system.')
K.quiz('h', 'Why does a phone fuse its camera with an IMU for AR tracking?', ['To save battery only', 'The IMU fills in during blur and fast motion and fixes the scale and the direction of gravity', 'To read QR codes', 'Because cameras cannot see colour'], 1,
       'Visual inertial odometry.', 'Accelerometers and gyros measure motion directly, which a single camera cannot do for scale.')
K.quiz('h', 'In volume rendering, a sample with α = 1 means', ['It is invisible', 'It blocks all light, so nothing behind it contributes', 'It doubles the colour', 'It is the background'], 1,
       'T for the next sample is T × (1 − α).', 'With α = 1 the transmittance after it is 0, so every sample behind gets weight 0.')
K.quiz('x', 'Why did 3D Gaussian splatting render far faster than the original NeRF?', ['It uses a bigger network', 'It projects and blends explicit Gaussians with a rasteriser instead of querying a network at many points along every ray', 'It renders at lower resolution', 'It skips colour'], 1,
       'Network calls per pixel.', 'Splatting sorts and blends projected blobs on the GPU, so no per sample network evaluation is needed.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many independent linear equations does one camera view give for triangulating a point?', '2', 'Like the DLT.',
       ['Each pixel has two coordinates, u and v.', 'Each gives one equation in X.', eq('2 equations per view')], check=2)
K.calc('e', 'Each camera pose has 3 numbers for rotation and 3 for position. How many unknowns do 100 camera poses have?', '600', 'Multiply.',
       ['6 per camera.', '100 cameras.', eq('6 × 100 = 600')], check=600)
K.calc('e', 'A model has 10,000 3D points. How many unknown numbers are they?', '30000', '3 coordinates each.',
       ['X, Y and Z for each point.', '10,000 points.', eq('3 × 10,000 = 30,000')], check=30000)
K.calc('e', 'Volume rendering: σ = 0 at a sample. What is α?', '0', 'α = 1 − e<sup>−σδ</sup>.',
       ['σδ = 0.', 'e<sup>0</sup> = 1.', eq('α = 1 − 1 = 0'), 'Empty space stops no light.'], check=0)
K.calc('m', 'A BA problem has 100 cameras (6 each) and 10,000 points (3 each). How many unknowns in total?', '30600', 'Add both.',
       ['Cameras: 600.', 'Points: 30,000.', eq('600 + 30,000 = 30,600')], check=30600)
K.calc('m', 'Each of 10,000 points is seen by 5 cameras on average. How many 2D residual numbers does BA have?', '100000', 'Each observation has u and v.',
       ['Observations: 10,000 × 5 = 50,000.', 'Each gives 2 numbers.', eq('50,000 × 2 = 100,000')], check=100000)
K.calc('m', 'σ = 2 and δ = 0.5 at a sample. What is α? Round to 3 decimals.', '0.632', 'α = 1 − e<sup>−σδ</sup>.',
       ['σδ = 1.', 'e<sup>−1</sup> ≈ 0.368.', eq('α ≈ 1 − 0.368 = 0.632')], check=0.632, tol=0.001)
K.calc('m', 'Two samples along a ray have α<sub>1</sub> = 0.5 and α<sub>2</sub> = 0.5. What weight T<sub>2</sub>α<sub>2</sub> does the second one get?', '0.25', 'T<sub>2</sub> = 1 − α<sub>1</sub>.',
       ['T<sub>1</sub> = 1, weight 1 × 0.5 = 0.5.', 'T<sub>2</sub> = 1 − 0.5 = 0.5.', eq('weight = 0.5 × 0.5 = 0.25'), 'Only 0.25 of the light is left unexplained, the background gets it.'], check=0.25, tol=0.001)
K.calc('h', 'A 1D camera with f = 500 at x = 0 sees a point at x = 0.3, z = 5. What is u?', '30', 'u = f x ÷ z.',
       ['x ÷ z = 0.06.', eq('u = 500 × 0.06 = 30'), 'This is the projection inside the Gauss-Newton program.'], check=30)
K.calc('h', 'A robot drives 16 equal steps around a loop and ends 0.8 m from its start. Spreading the error evenly, how far is the 8th position moved, in metres?', '0.4', 'Each position moves by i ÷ n of the closure error.',
       ['n = 16 steps.', 'Position 8 moves by 8 ÷ 16 of the error.', eq('0.8 × 0.5 = 0.4 m')], check=0.4, tol=0.001)
K.calc('h', 'A 3D Gaussian stores 3 numbers for position, 3 for scale, 4 for rotation (a quaternion) and 1 for opacity. How many is that before colour?', '11', 'Add.',
       ['Position 3, scale 3.', 'Rotation 4, opacity 1.', eq('3 + 3 + 4 + 1 = 11'), 'Colour with direction dependent terms adds many more numbers per Gaussian.'], check=11)
K.calc('x', 'NeRF style rendering of an 800 × 800 image with 192 samples per ray. How many network queries, in millions? Round to 2 decimals.', '122.88', 'Pixels × samples.',
       ['800 × 800 = 640,000 rays.', '× 192 = 122,880,000.', eq('≈ 122.88 million'), 'One image needs over a hundred million network calls, which is why splatting is so much faster.'], check=122.88, tol=0.01)

# ---------------------------------------------------------------- assignments
K.assign('midpoint', 'm', 'Midpoint triangulation',
         '<p>Write <code>midpoint(c1, d1, c2, d2)</code> for two rays c + s d in 3D (lists of 3 numbers, directions need not be unit length). Return the middle of the shortest segment between the two rays, each coordinate rounded to 3 decimals, as a tuple. Use the closest point formulas from the program.</p>',
         '''
def midpoint(c1, d1, c2, d2):
    # your code here
    pass
''', [('midpoint([0, 0, 0], [0, 0, 1], [1, 0, 0], [-1, 0, 1])', (0.0, 0.0, 1.0)),
      ('midpoint([0, 0, 0], [1, 0, 0], [0, 1, 1], [0, 0, 1])', (0.0, 0.5, 0.0)),
      ('midpoint([0, 0, 0], [0.1, 0, 1], [0.5, 0, 0], [-0.1, 0, 1])', (0.25, 0.0, 2.5))],
         '''
def midpoint(c1, d1, c2, d2):
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    w = [a - b for a, b in zip(c1, c2)]
    a, b, c, d, e = dot(d1, d1), dot(d1, d2), dot(d2, d2), dot(d1, w), dot(d2, w)
    den = a * c - b * b
    s = (b * e - c * d) / den
    t = (a * e - b * d) / den
    p = [x + s * y for x, y in zip(c1, d1)]
    q = [x + t * y for x, y in zip(c2, d2)]
    return tuple(round((u + v) / 2, 3) + 0.0 for u, v in zip(p, q))
''', 'Work out the five dot products, then s and t, then the two closest points.',
         '<p>The second test has rays that never meet: one along x, one parallel to z at height y = 1. The midpoint sits halfway between them, at y = 0.5.</p>')
K.assign('composite', 'm', 'Volume rendering along one ray',
         '<p>Write <code>render(sigmas, colours, delta)</code>. <code>sigmas</code> are densities at samples from front to back, <code>colours</code> grey values (0 to 255) at the same samples, <code>delta</code> the gap between samples. Return the pixel value Σ T<sub>i</sub> α<sub>i</sub> c<sub>i</sub> rounded to 2 decimals, with α<sub>i</sub> = 1 − e<sup>−σ<sub>i</sub>δ</sup> and T<sub>i</sub> the product of (1 − α<sub>j</sub>) for all earlier samples.</p>',
         '''
def render(sigmas, colours, delta):
    # your code here
    pass
''', [('render([0, 0, 0], [255, 255, 255], 1.0)', 0.0),
      ('render([100, 0], [200, 50], 1.0)', 200.0),
      ('render([0.6931471805599453, 0.6931471805599453], [200, 100], 1.0)', 125.0)],
         '''
from math import exp

def render(sigmas, colours, delta):
    T, out = 1.0, 0.0
    for s, c in zip(sigmas, colours):
        a = 1 - exp(-s * delta)
        out += T * a * c
        T *= 1 - a
    return round(out, 2)
''', 'Keep a running T that starts at 1. Add T α c, then multiply T by (1 − α).',
         '<p>In the third test each sample has α = 0.5 (since e<sup>−ln 2</sup> = 0.5): 0.5 × 200 + 0.25 × 100 = 125. A quarter of the light passes both and would come from the background.</p>')
K.assign('loop', 'h', 'Close the loop',
         '<p>Write <code>close_loop(path)</code> for a list of (x, y) positions from odometry, where the robot really ended where it started. Spread the end error evenly: position i moves by i ÷ n of the error, with n = len(path) − 1. Return the corrected list with each value rounded to 3 decimals.</p>',
         '''
def close_loop(path):
    # your code here
    pass
''', [('close_loop([(0, 0), (1, 0), (1, 1), (0.2, 1.0), (0.4, 0.2)])', [(0.0, 0.0), (0.9, -0.05), (0.8, 0.9), (-0.1, 0.85), (0.0, 0.0)]),
      ('close_loop([(0, 0), (2, 0), (0, 0)])', [(0.0, 0.0), (2.0, 0.0), (0.0, 0.0)]),
      ('close_loop([(1, 1), (3, 1), (3, 3), (1, 3), (1.0, 1.4)])', [(1.0, 1.0), (3.0, 0.9), (3.0, 2.8), (1.0, 2.7), (1.0, 1.0)])],
         '''
def close_loop(path):
    n = len(path) - 1
    ex = path[-1][0] - path[0][0]
    ey = path[-1][1] - path[0][1]
    return [(round(x - ex * i / n, 3) + 0.0, round(y - ey * i / n, 3) + 0.0) for i, (x, y) in enumerate(path)]
''', 'The error is the last position minus the first. Subtract i ÷ n of it from position i.',
         '<p>For equal weights on every step this is exactly the least squares answer for positions. Real pose graphs also correct headings, and weight each link by how much it is trusted.</p>')
K.assign('angle', 'h', 'Triangulation angle',
         '<p>Write <code>tri_angle(c1, c2, X)</code> that returns the angle in degrees, rounded to 2 decimals, between the rays from camera centres c1 and c2 to the 3D point X. Small angles warn of an unreliable point.</p>',
         '''
def tri_angle(c1, c2, X):
    # your code here
    pass
''', [('tri_angle([0, 0, 0], [2, 0, 0], [1, 0, 1])', 90.0),
      ('tri_angle([0, 0, 0], [0.1, 0, 0], [0.05, 0, 10])', 0.57),
      ('tri_angle([0, 0, 0], [1, 0, 0], [0, 0, 1])', 45.0)],
         '''
from math import acos, degrees

def tri_angle(c1, c2, X):
    a = [x - c for x, c in zip(X, c1)]
    b = [x - c for x, c in zip(X, c2)]
    dot = sum(p * q for p, q in zip(a, b))
    na = sum(p * p for p in a) ** 0.5
    nb = sum(q * q for q in b) ** 0.5
    return round(degrees(acos(max(-1.0, min(1.0, dot / (na * nb))))), 2)
''', 'Make the two ray vectors X − c, then use the dot product: cos θ = a · b ÷ (|a| |b|).',
         '<p>COLMAP has a minimum triangulation angle setting and skips points below it, because their depth is poorly fixed. The second test shows why: 10 cm apart and 10 m away gives barely half a degree.</p>')

# ---------------------------------------------------------------- summary
K.must('Triangulation', 'A point is where rays from calibrated cameras meet. Linear method x × PX = 0 stacked and solved by SVD, or the midpoint of the closest approach. Wide triangulation angles give reliable depth. cv2.triangulatePoints returns homogeneous 4 × N points.')
K.must('Structure from motion', 'Features, matching, RANSAC geometric verification, initial pair from E, register new images with PnP, triangulate, bundle adjust, repeat. COLMAP (2016) is the standard tool. Scale is unknown without a reference.')
K.must('Bundle adjustment', 'Minimise Σ ρ(‖x<sub>ij</sub> − π(K, R<sub>j</sub>, t<sub>j</sub>, X<sub>i</sub>)‖²) over all poses and points with Gauss-Newton or LM. Sparse Jacobian, Schur complement. 7 DOF gauge freedom.')
K.must('Visual SLAM', 'Track each frame against the map, add keyframes, local BA, detect loops with place recognition, optimise the pose graph to remove drift. ORB-SLAM (2015), ORB-SLAM3 (2021). VIO adds an IMU, as in ARKit and ARCore.')
K.must('Dense 3D', 'MVS computes a depth map per image and fuses them into a dense point cloud. Meshes via Poisson reconstruction, voxels or signed distances for robots.')
K.must('NeRF and splatting', 'NeRF (2020): network maps position and direction to density and colour, rendered by C = Σ T<sub>i</sub>α<sub>i</sub>c<sub>i</sub>. 3D Gaussian splatting (2023): millions of Gaussians with position, shape, opacity and colour, rasterised in real time. Both need camera poses, usually from COLMAP.')

T = K.topic(
    slug='sfm-slam-nerf', topic='3D reconstruction', step=(3, 'Cameras and 3D geometry', 'cv-geometry', 'How a camera turns the 3D world into a flat picture, how to undo it, stitch photos together, measure depth with two eyes and rebuild whole scenes.', 'College and masters'),
    title='Rebuilding the world: SfM, SLAM, NeRF and Gaussian splatting', short='SfM, SLAM and NeRF', badge='3.4', minutes=60, added='2026-12-24',
    lead='Triangulate points from two rays, rebuild cameras and a 3D model from a pile of photos with structure from motion and bundle adjustment, see how a robot maps a room while finding itself with SLAM and loop closure, and meet NeRF and 3D Gaussian splatting, which render brand new views of a captured scene.',
    desc='Triangulation and the triangulation angle, incremental structure from motion and the COLMAP pipeline, bundle adjustment with Gauss-Newton and its sparsity, visual SLAM in the style of ORB-SLAM with keyframes, loop closure and pose graphs, visual inertial odometry, point clouds, meshes and dense multi view stereo, NeRF and volume rendering, and 3D Gaussian splatting with nerfstudio.',
    summary='Triangulation, SfM with COLMAP, bundle adjustment, visual SLAM and loop closure, point clouds, NeRF and Gaussian splatting.',
    keywords=['triangulation', 'structure from motion', 'COLMAP', 'bundle adjustment', 'SLAM', 'ORB-SLAM', 'loop closure', 'point cloud', 'multi view stereo', 'NeRF', 'volume rendering', 'Gaussian splatting', 'nerfstudio'],
    recap='<p>Rays from calibrated cameras meet at 3D points, so many photos can be turned into cameras and a point cloud by structure from motion, polished by bundle adjustment. SLAM does the same live and fixes its drift when it recognises a place. Dense stereo fills in surfaces, and NeRF and Gaussian splatting learn the whole scene so it can be rendered from any new viewpoint.</p>')
