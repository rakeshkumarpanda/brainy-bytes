# Chapter 2.6: geometric transforms. Translation, rotation, scaling, shear, affine and perspective maps as matrices,
# homogeneous coordinates and composition, forward versus inverse warping, nearest, bilinear and bicubic
# interpolation, and Gaussian and Laplacian pyramids.
# Sources: Szeliski, Computer Vision: Algorithms and Applications (2nd ed.), chapter 3 (geometric transformations,
# pyramids), Keys 1981 (cubic convolution), Burt and Adelson 1983 (Laplacian pyramid), OpenCV docs for
# getRotationMatrix2D, getAffineTransform, getPerspectiveTransform, warpAffine, warpPerspective, resize, pyrDown.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('homog', r'''
# Rotate a square about its own centre with 3 x 3 matrices: move to origin, rotate, move back
from math import cos, sin, radians

def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def apply(M, x, y):
    X = M[0][0] * x + M[0][1] * y + M[0][2]
    Y = M[1][0] * x + M[1][1] * y + M[1][2]
    W = M[2][0] * x + M[2][1] * y + M[2][2]
    return round(X / W, 2), round(Y / W, 2)

angle = float(input("angle in degrees: "))
cx, cy = 2, 2                                  # centre of the square
a = radians(angle)
T1 = [[1, 0, -cx], [0, 1, -cy], [0, 0, 1]]     # centre to the origin
R = [[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]]
T2 = [[1, 0, cx], [0, 1, cy], [0, 0, 1]]       # and back
M = matmul(T2, matmul(R, T1))                  # the rightmost matrix acts first

for row in M:
    print([round(v, 3) for v in row])
for corner in [(1, 1), (3, 1), (3, 3), (1, 3)]:
    print(corner, "->", apply(M, *corner))
print("centre stays at", apply(M, cx, cy))
''', stdin='90\n')

K.code('invwarp', r'''
# Enlarge a 3 x 3 image to 6 x 6 by inverse mapping, with nearest and bilinear reading
src = [[10, 50, 90],
       [50, 90, 130],
       [90, 130, 170]]
method = input("nearest or bilinear: ").strip()
s = 2.0                                        # scale factor

def read(x, y):
    x = min(max(x, 0), 2)                      # stay inside the source (replicate border)
    y = min(max(y, 0), 2)
    if method == "nearest":
        return src[round(y)][round(x)]
    i, j = min(int(x), 1), min(int(y), 1)
    u, v = x - i, y - j
    return ((1 - u) * (1 - v) * src[j][i] + u * (1 - v) * src[j][i + 1]
            + (1 - u) * v * src[j + 1][i] + u * v * src[j + 1][i + 1])

for Y in range(6):
    row = []
    for X in range(6):
        x = (X + 0.5) / s - 0.5                # pixel centres line up, as in cv2.resize
        y = (Y + 0.5) / s - 0.5
        row.append(round(read(x, y)))
    print(row)
''', stdin='bilinear\n', long=True)

K.code('pyr', r'''
# A 1D Gaussian pyramid and Laplacian pyramid, then an exact rebuild
k = [1, 4, 6, 4, 1]                            # divided by 16

def blur(sig):
    n = len(sig)
    return [sum(k[i] * sig[min(max(x + i - 2, 0), n - 1)] for i in range(5)) / 16 for x in range(n)]

def down(sig):
    return blur(sig)[::2]                      # blur, then keep every second sample

def up(sig, n):
    big = [sig[min(x // 2, len(sig) - 1)] for x in range(n)]   # repeat each sample
    return blur(big)

signal = [int(v) for v in input("8 samples: ").split()]
G = [signal]
for _ in range(2):
    G.append(down(G[-1]))
L = [[a - b for a, b in zip(G[i], up(G[i + 1], len(G[i])))] for i in range(2)] + [G[2]]

for i, g in enumerate(G):
    print("G%d" % i, [round(v, 1) for v in g])
for i, l in enumerate(L):
    print("L%d" % i, [round(v, 1) for v in l])

rebuilt = L[2]
for i in (1, 0):
    rebuilt = [a + b for a, b in zip(L[i], up(rebuilt, len(L[i])))]
print("rebuilt", [round(v, 1) for v in rebuilt])
''', stdin='10 10 200 200 200 10 10 10\n', long=True)

# ---------------------------------------------------------------- lessons
K.lesson('moves', 'Moving pictures around: translate, rotate, scale', f'''
<p>Every photo editor has buttons to move, turn, zoom and flip. Your phone straightens a tilted horizon, a video app steadies a shaky clip, and a scanner app flattens a page. All of these are <b>geometric transforms</b>: they do not change what colour a pixel is, they change <b>where</b> it goes. Each one is a small rule that takes a point (<i>x</i>, <i>y</i>) and gives a new point (<i>x</i>′, <i>y</i>′).</p>
{fxs(
    fx('Translation', '<i>x</i>′ = <i>x</i> + <i>t</i><sub><i>x</i></sub>, &nbsp; <i>y</i>′ = <i>y</i> + <i>t</i><sub><i>y</i></sub>', 'Slide everything by the same amount. 2 numbers.', key=True),
    fx('Rotation by θ', mat([['cos θ', '−sin θ'], ['sin θ', 'cos θ']]) + mat([['<i>x</i>'], ['<i>y</i>']]), 'Turn about the origin. Lengths and angles stay the same. 1 number.', key=True),
    fx('Scaling', mat([['<i>s</i><sub><i>x</i></sub>', '0'], ['0', '<i>s</i><sub><i>y</i></sub>']]), 'Stretch along x and y. Equal values keep the shape, different values squash it. A negative value mirrors.'),
    fx('Shear', mat([['1', '<i>k</i>'], ['0', '1']]), 'Each row slides sideways in proportion to its height, like pushing the top of a stack of cards.'))}
<p>Rotation, scaling and shear can all be written as a 2 × 2 matrix times the point. That is handy: to do two of them, you multiply their matrices, and the result is one matrix that does both. A rotation matrix keeps lengths because its columns are unit vectors at right angles to each other. A mirror (scaling with <i>s</i><sub><i>x</i></sub> = −1) has determinant −1, which is the matrix way of saying it flips the picture over.</p>
{steps('Rotate the point (4, 0) by 90 degrees', [
    'cos 90° = 0 and sin 90° = 1.',
    'x′ = 0 × 4 − 1 × 0 = 0.',
    'y′ = 1 × 4 + 0 × 0 = 4.',
    'The point moved from the x axis to the y axis, a quarter turn. In image coordinates, where y points down, the same matrix turns the picture clockwise on screen.'])}
{scene('the mirrored selfie', '<p>Open the front camera of your phone and raise your right hand. The preview shows the hand on the right side of the screen, like a mirror, because that is what people expect when they look at themselves. But a mirror is a transform: x′ = −x, with determinant −1. Many phones save the photo unmirrored, so text on your T shirt reads correctly in the saved picture but backwards in the preview. Some apps have a setting called mirror front camera that chooses which one is saved. One minus sign in one matrix decides it.</p>')}
{note('In images the y axis points down, not up as in school graphs. So a positive angle that turns anticlockwise in maths turns clockwise on screen, unless the library flips the sign for you. cv2.getRotationMatrix2D does: a positive angle turns the picture anticlockwise as you see it.', 'warn')}
''', kw=['geometric transform', 'translation', 'rotation', 'scaling', 'shear', 'mirror', 'flip', 'rotation matrix', 'determinant', 'image coordinates', 'y axis down'])

K.lesson('homogeneous', 'Homogeneous coordinates: one matrix for every move', f'''
<p>There is one annoying gap. Translation is an addition, not a multiplication, so it does not fit in a 2 × 2 matrix. The fix is a small trick that runs through all of computer vision: write the point with an extra 1 at the end, (<i>x</i>, <i>y</i>, 1). These are <b>homogeneous coordinates</b>. Now a 3 × 3 matrix can rotate, scale and move in one go, and the last column holds the move.</p>
{fxs(
    fx('Homogeneous point', '(<i>x</i>, <i>y</i>) → (<i>x</i>, <i>y</i>, 1), &nbsp; (<i>X</i>, <i>Y</i>, <i>W</i>) → (<i>X</i> ÷ <i>W</i>, <i>Y</i> ÷ <i>W</i>)', 'Any multiple (2<i>x</i>, 2<i>y</i>, 2) is the same point. To get back to pixels, divide by the last number.', key=True),
    fx('Translation as a matrix', mat([[1, 0, '<i>t</i><sub><i>x</i></sub>'], [0, 1, '<i>t</i><sub><i>y</i></sub>'], [0, 0, 1]]), 'Multiply by (<i>x</i>, <i>y</i>, 1) and you get (<i>x</i> + <i>t</i><sub><i>x</i></sub>, <i>y</i> + <i>t</i><sub><i>y</i></sub>, 1).', key=True),
    fx('Rotate about a centre (c<sub>x</sub>, c<sub>y</sub>)', '<i>M</i> = <i>T</i>(<i>c</i>) · <i>R</i>(θ) · <i>T</i>(−<i>c</i>)', 'Move the centre to the origin, rotate, move back. The rightmost matrix acts first.'))}
<p>Order matters. Rotating then moving is not the same as moving then rotating, just as putting on socks then shoes is not the same as shoes then socks. With matrices, the transform written on the right is applied first. The program below builds a rotation about the centre of a square from three matrices, and you can check that the centre does not move.</p>
{code('homog')}
<h3>What OpenCV builds for you</h3>
<p><code>cv2.getRotationMatrix2D(center, angle, scale)</code> returns the top two rows of exactly that product, a 2 × 3 matrix. With α = scale · cos θ and β = scale · sin θ it is:</p>
{fx('cv2.getRotationMatrix2D', mat([['α', 'β', '(1 − α) c<sub>x</sub> − β c<sub>y</sub>'], ['−β', 'α', 'β c<sub>x</sub> + (1 − α) c<sub>y</sub>']]), 'The signs of β are set so a positive angle turns the picture anticlockwise on screen, with y pointing down.', key=True)}
{local('rotate.py: rotate a photo about its centre', """
import cv2

img = cv2.imread("photo.jpg")
h, w = img.shape[:2]
M = cv2.getRotationMatrix2D((w / 2, h / 2), 30, 1.0)     # 30 degrees, no zoom
out = cv2.warpAffine(img, M, (w, h))                    # dsize is (width, height)
cv2.imwrite("rotated.jpg", out)

flipped = cv2.flip(img, 1)                              # 1 mirrors left to right, 0 top to bottom
""", why='The corners of a rotated photo fall outside the frame and are cut off. To keep them, make dsize larger and add the shift to M[0, 2] and M[1, 2].')}
''', kw=['homogeneous coordinates', 'projective', '3 x 3 matrix', 'composition', 'order of transforms', 'rotation about centre', 'getRotationMatrix2D', 'warpAffine', 'flip', 'dsize'])

K.lesson('affine', 'Affine and perspective: the family of transforms', f'''
<p>Fill all six numbers of the top two rows freely and you get an <b>affine</b> transform. It can rotate, scale, shear and move all at once. Its promise: straight lines stay straight and <b>parallel lines stay parallel</b>. A rectangle can become any parallelogram, but never a trapezium.</p>
<p>Now free the bottom row too. That gives the <b>perspective</b> transform, also called a projective transform or homography. Its third number <i>W</i> is no longer always 1, so after multiplying you divide by it, and that division makes far parts smaller. Parallel lines can now meet, like railway tracks running to the horizon. Only straight lines are guaranteed to stay straight. This is exactly what happens when you photograph a flat poster from the side.</p>
{table(['Transform', 'Numbers (degrees of freedom)', 'Keeps', 'Point pairs needed', 'OpenCV'], [
    ['Translation', '2', 'Everything except position', '1', 'warpAffine with [[1, 0, tx], [0, 1, ty]]'],
    ['Euclidean (rigid)', '3', 'Lengths and angles', '2', 'getRotationMatrix2D with scale 1'],
    ['Similarity', '4', 'Angles and ratios of lengths', '2', 'estimateAffinePartial2D'],
    ['Affine', '6', 'Parallel lines, ratios along a line', '3', 'getAffineTransform'],
    ['Perspective (homography)', '8', 'Straight lines only', '4', 'getPerspectiveTransform, findHomography']])}
{viz('geo-warp')}
<p>Why 8 and not 9 for perspective? The 3 × 3 matrix has 9 numbers, but multiplying the whole matrix by 2 gives the same picture, because you divide by <i>W</i> at the end anyway. So one number is free, and we usually fix the bottom right one to 1. Each point pair gives two equations (one for x, one for y), so 4 pairs pin down all 8 numbers. Chapter 3.1 builds this from scratch and makes it robust to bad matches.</p>
{local('affine_and_perspective.py: map points you choose', """
import cv2
import numpy as np

img = cv2.imread("poster_side.jpg")

# affine: 3 points to 3 points
src3 = np.float32([[50, 50], [200, 50], [50, 200]])
dst3 = np.float32([[10, 100], [200, 50], [100, 250]])
A = cv2.getAffineTransform(src3, dst3)                  # 2 x 3
warped = cv2.warpAffine(img, A, (img.shape[1], img.shape[0]))

# perspective: the 4 corners of the poster in the photo to a flat 600 x 400 rectangle
corners = np.float32([[112, 80], [530, 120], [560, 470], [90, 430]])
flat = np.float32([[0, 0], [600, 0], [600, 400], [0, 400]])
H = cv2.getPerspectiveTransform(corners, flat)          # 3 x 3
poster = cv2.warpPerspective(img, H, (600, 400))
cv2.imwrite("poster_flat.jpg", poster)
""", why='Both functions want float32 points. The corner order must match: top left, top right, bottom right, bottom left in both lists.')}
''', kw=['affine', 'perspective', 'projective', 'homography', 'degrees of freedom', 'similarity', 'Euclidean', 'rigid', 'parallel lines', 'getAffineTransform', 'getPerspectiveTransform', 'warpPerspective', 'estimateAffinePartial2D'])

K.lesson('warping', 'Warping a whole picture: forward or inverse', f'''
<p>A matrix tells you where a point goes. A picture is a grid of points, so the obvious way to warp it is to push every source pixel to its new place. That is <b>forward mapping</b>, and it has a nasty flaw. New positions are not whole numbers, so you round them. When the picture grows, there are more output pixels than source pixels, and some outputs are never hit. You get holes, like a cracked tile floor. When the picture shrinks, several sources land on the same output and fight over it.</p>
<p>The fix is to turn the question round. Walk over the <b>output</b> pixels instead, and for each one ask: where in the source did you come from? Use the inverse matrix <i>M</i><sup>−1</sup> to find that spot, then read the source there. This is <b>inverse mapping</b>. Every output pixel gets exactly one value, so there are no holes and no fights. Every library, OpenCV included, works this way.</p>
{fxs(
    fx('Forward mapping', '<i>x</i>′ = round(<i>M</i> <i>x</i>), &nbsp; out[<i>x</i>′] = src[<i>x</i>]', 'Simple, but leaves holes when enlarging and collisions when shrinking.'),
    fx('Inverse mapping', 'out[<i>x</i>′] = src(<i>M</i><sup>−1</sup> <i>x</i>′)', 'Every output pixel looks back. The spot it finds is usually between source pixels, so it must interpolate.', key=True))}
{viz('geo-inverse')}
{steps('Inverse mapping for a 2 times zoom', [
    'M scales by 2, so M<sup>−1</sup> scales by 0.5.',
    'Output pixel (6, 4) looks back to source (3, 2), a real pixel. Read it.',
    'Output pixel (7, 4) looks back to (3.5, 2), halfway between two source pixels.',
    'Which value should it get? That is the question of interpolation, the next lesson.'])}
<p>OpenCV lets you pass the inverse yourself: add <code>flags=cv2.WARP_INVERSE_MAP</code> to warpAffine or warpPerspective when the matrix you have already maps output to source. For any mapping that is not a matrix at all, such as undoing lens distortion in chapter 3.2, <code>cv2.remap(src, map_x, map_y, interpolation)</code> takes a table that says, for every output pixel, which source spot to read.</p>
{note('Pixels the inverse map sends outside the source need a value too. borderMode=cv2.BORDER_CONSTANT fills them with black (or borderValue), BORDER_REPLICATE repeats the edge and BORDER_REFLECT mirrors it.', 'tip')}
''', kw=['warping', 'forward mapping', 'inverse mapping', 'holes', 'inverse matrix', 'WARP_INVERSE_MAP', 'remap', 'border mode', 'BORDER_CONSTANT', 'BORDER_REPLICATE'])

K.lesson('interp', 'Interpolation: nearest, bilinear and bicubic', f'''
<p>Inverse mapping keeps landing between pixels, at places like (3.5, 2) or (2.3, 4.6). Interpolation is the rule for reading a value there. Think of reading a temperature at 2.30 pm when the weather site only gives 2 pm and 3 pm. You could copy the nearest hour, draw a straight line between them, or fit a smooth curve through several hours. Images have the same three choices.</p>
{table(['Method', 'Neighbours used', 'Looks like', 'Speed', 'OpenCV flag'], [
    ['Nearest neighbour', '1', 'Blocky, jagged edges, but never a new value', 'Fastest', '<code>INTER_NEAREST</code>'],
    ['Bilinear', '2 × 2 = 4', 'Smooth, a little soft', 'Fast, the default', '<code>INTER_LINEAR</code>'],
    ['Bicubic', '4 × 4 = 16', 'Sharper, can overshoot (halo) at strong edges', 'Slower', '<code>INTER_CUBIC</code>'],
    ['Area', 'All source pixels under the new one', 'Best for shrinking, avoids moiré', 'Fast', '<code>INTER_AREA</code>'],
    ['Lanczos', '8 × 8', 'Very sharp enlargement', 'Slowest', '<code>INTER_LANCZOS4</code>']])}
{fxs(
    fx('Linear in 1D', '<i>f</i>(<i>i</i> + <i>t</i>) = (1 − <i>t</i>) <i>f</i>(<i>i</i>) + <i>t</i> <i>f</i>(<i>i</i> + 1)', '<i>t</i> between 0 and 1. Bilinear does this along x, then along y, which gives the four corner weights you met in chapter 6.3.', key=True),
    fx('Cubic kernel (Keys)', '<i>w</i>(<i>t</i>) = (<i>a</i> + 2)|<i>t</i>|³ − (<i>a</i> + 3)|<i>t</i>|² + 1 for |<i>t</i>| ≤ 1', 'A second piece covers 1 &lt; |<i>t</i>| &lt; 2. Keys (1981) suggested <i>a</i> = −0.5. OpenCV uses <i>a</i> = −0.75.'))}
{viz('geo-interp')}
{code('invwarp')}
<p>Notice the line <code>x = (X + 0.5) / s − 0.5</code> in the program. It treats a pixel as a little square with its value at the centre, so the centres of the big and small grids line up. Without the half pixel shifts the whole enlarged picture moves by half a pixel. That sounds tiny, but in chapter 6.3 the same mistake (RoI pooling against RoIAlign) cost detectors real accuracy.</p>
{local('resize.py: the right flag for the job', """
import cv2

img = cv2.imread("photo.jpg")
small = cv2.resize(img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)    # shrink
big = cv2.resize(small, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)         # enlarge
mask_big = cv2.resize(small[:, :, 0] > 128, (img.shape[1], img.shape[0]),
                      interpolation=cv2.INTER_NEAREST)                          # label maps
""", why='Always use nearest for label maps and masks. Bilinear would invent class 1.5 between class 1 and class 2. Note that cv2.resize takes (width, height), the opposite order to img.shape.')}
''', kw=['interpolation', 'nearest neighbour', 'bilinear', 'bicubic', 'INTER_NEAREST', 'INTER_LINEAR', 'INTER_CUBIC', 'INTER_AREA', 'Lanczos', 'Keys', 'cubic convolution', 'half pixel', 'resize', 'overshoot'])

K.lesson('pyramids', 'Image pyramids: the same picture at many sizes', f'''
<p>A face can fill the whole photo or be a speck in the back of a crowd. A detector built for one size misses the other. The classic answer is to look at the picture at many sizes: full size, half, a quarter, an eighth. Stack them and you get a shape like a pyramid, the <b>Gaussian pyramid</b>.</p>
<h3>Blur before you shrink</h3>
<p>Halving a picture by just keeping every second pixel is dangerous. Fine patterns, like the stripes of a shirt or a brick wall, change faster than the small grid can show, so they come back as wrong, coarser patterns. This is <b>aliasing</b>, the same effect as the moiré that flickers on striped clothes on TV, or wheels that seem to spin backwards in films. The fix is to blur first, which removes detail too fine for the next level. The usual blur is the small kernel [1, 4, 6, 4, 1] ÷ 16 along rows and then columns.</p>
{fxs(
    fx('Gaussian pyramid', '<i>G</i><sub><i>i</i>+1</sub> = downsample<sub>2</sub>(blur(<i>G</i><sub><i>i</i></sub>))', 'Each level has half the width and height, a quarter of the pixels. All the levels together add only about a third to the cost of the original.', key=True),
    fx('Laplacian pyramid', '<i>L</i><sub><i>i</i></sub> = <i>G</i><sub><i>i</i></sub> − upsample(<i>G</i><sub><i>i</i>+1</sub>)', 'The detail each level has that the next smaller one lost. Adding all levels back rebuilds the original exactly.', key=True),
    fx('Total size', '1 + ¼ + ' + frac('1', '16') + ' + … = ' + frac('4', '3'), 'A full pyramid costs only 33% more memory than the picture alone.'))}
{viz('geo-pyramid')}
{code('pyr')}
<h3>Where pyramids are used</h3>
{table(['Use', 'How the pyramid helps'], [
    ['Detecting at many sizes', 'Run one small detector on every level. ORB and the classic face detectors did this, and the feature pyramid network in chapter 6.3 is its learned version.'],
    ['Coarse to fine search', 'Find a rough match on the small level, then refine it on bigger ones. Lucas-Kanade optical flow handles large motion this way.'],
    ['Blending photos', 'Burt and Adelson (1983) blended each Laplacian level separately, the famous apple and orange picture. Seams disappear because coarse levels blend wide and fine levels blend narrow.'],
    ['Compression and editing', 'Most Laplacian values are near 0, so they compress well. Photo apps edit the detail levels to sharpen or smooth skin.']])}
{ladder(
    '<p>Moving, turning and zooming a picture means sending each dot to a new place. A 3 × 3 table of numbers, a matrix, does all these moves at once. To fill the new picture, each new dot looks back to where it came from and mixes the old dots near that spot. To see a picture at many sizes, blur it a little and halve it, again and again.</p>',
    '<p>In homogeneous coordinates a 3 × 3 matrix holds translation, rotation, scale, shear (affine, 6 DOF) and perspective (8 DOF). Compose by multiplying, with the right matrix acting first. Warp by inverse mapping with M<sup>−1</sup> and interpolate: nearest, bilinear or bicubic, and INTER_AREA when shrinking. A Gaussian pyramid blurs and halves, and the Laplacian pyramid stores the lost detail.</p>',
    '<p>Bilinear interpolation is the tensor product of two linear kernels, and bicubic of two Keys kernels whose negative lobes approximate the ideal sinc and cause slight ringing. Sampling theory says frequencies above half the new sampling rate alias, so the blur before downsampling is an anti aliasing low pass filter. Homographies form a group, and composition and inversion stay inside it.</p>',
    '<p>Spatial transformer networks make warping a differentiable layer, so a network can learn to straighten its own input. Deep super resolution replaces bicubic upscaling with learned priors. Modern backbones build their pyramids from strided convolutions or patch merging rather than explicit Gaussian blurs, and anti aliased downsampling (blur pooling) was shown to make CNNs more shift invariant.</p>')}
''', kw=['image pyramid', 'Gaussian pyramid', 'Laplacian pyramid', 'aliasing', 'moire', 'downsample', 'pyrDown', 'pyrUp', 'blending', 'Burt and Adelson', 'coarse to fine', 'multi scale'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A geometric transform changes', ['The colour of each pixel', 'Where each pixel goes', 'The file format', 'The brightness only'], 1,
       'Move, turn, zoom.', 'Geometric transforms move pixels. Point operations like brightness change their values.')
K.quiz('e', 'Why do we write a point as (x, y, 1)?', ['To save memory', 'So that translation can be done by a matrix multiplication too', 'Because images have three channels', 'To make it a colour'], 1,
       'Translation is an addition.', 'Homogeneous coordinates turn the move into the last column of a 3 × 3 matrix.')
K.quiz('e', 'Which transform keeps parallel lines parallel but may change angles?', ['Rotation', 'Affine', 'Perspective', 'Translation'], 1,
       'A rectangle can become a parallelogram.', 'Affine maps keep parallelism. Perspective maps do not.')
K.quiz('e', 'Which interpolation should you use when resizing a label mask?', ['Bicubic', 'Bilinear', 'Nearest neighbour', 'Lanczos'], 2,
       'Class numbers must stay whole.', 'Nearest copies a real label. Smooth methods would invent in between labels such as 1.5.')
K.quiz('m', 'You enlarge a photo by pushing each source pixel to its rounded new position. What goes wrong?', ['Colours change', 'Some output pixels are never hit, leaving holes', 'It is too slow', 'Nothing'], 1,
       'More output pixels than source pixels.', 'Forward mapping leaves holes when enlarging. Inverse mapping visits every output pixel.')
K.quiz('m', 'How many point pairs fix a perspective transform?', ['2', '3', '4', '8'], 2,
       'Eight unknowns, two equations per pair.', '8 degrees of freedom ÷ 2 equations per pair = 4 pairs.')
K.quiz('m', 'M = T · R means', ['Translate first, then rotate', 'Rotate first, then translate', 'Both at the same time in any order', 'Nothing, the order does not matter'], 1,
       'The rightmost matrix acts first on the point.', 'M x = T (R x), so R acts on x first.')
K.quiz('m', 'Why blur before halving an image for a pyramid?', ['To save time', 'To remove detail too fine for the smaller grid, which would otherwise alias into false patterns', 'To make it brighter', 'To keep colours'], 1,
       'Think of moiré on striped shirts.', 'The blur is an anti aliasing low pass filter.')
K.quiz('h', 'A perspective matrix has 9 numbers but 8 degrees of freedom because', ['One number is always 0', 'Scaling the whole matrix gives the same mapping, since you divide by W', 'Images are 2D', 'OpenCV ignores one number'], 1,
       'Homogeneous points are defined up to scale.', 'kH maps (x, y, 1) to (kX, kY, kW), the same point after division.')
K.quiz('h', 'Bicubic enlargement of a sharp black to white edge shows thin dark and bright halos. Why?', ['JPEG artefacts', 'The cubic kernel has small negative weights, so it overshoots near jumps', 'Bicubic adds noise', 'The image was mirrored'], 1,
       'Look at the outer lobes of the kernel.', 'Negative lobes make the curve dip below and rise above the true values near the edge, which looks like ringing.')
K.quiz('x', 'Which mapping does cv2.warpAffine apply to the matrix you pass, unless you set WARP_INVERSE_MAP?', ['It uses M directly for every output pixel', 'It inverts M and, for every output pixel, reads the source at M<sup>−1</sup> x′', 'It pushes each source pixel forward', 'It ignores M'], 1,
       'Inverse mapping avoids holes.', 'OpenCV computes the inverse itself. With WARP_INVERSE_MAP you promise M already maps output to source.')
K.quiz('x', 'A Gaussian pyramid with all levels stores how much data compared with the original image?', ['Twice as much', 'About 4 ÷ 3 as much', 'Exactly the same', 'Half as much'], 1,
       '1 + 1/4 + 1/16 + ...', 'The geometric series sums to 4 ÷ 3, so the pyramid adds only about 33%.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Translate the point (3, 5) by tx = 4, ty = −2. What is the new x?', '7', 'x′ = x + tx.',
       ['Start at x = 3.', 'x′ = 3 + 4.', eq('x′ = 7'), 'And y′ = 5 − 2 = 3.'], check=7)
K.calc('e', 'Rotate (4, 0) by 90° about the origin with the rotation matrix. What is y′?', '4', 'y′ = sin θ · x + cos θ · y.',
       ['sin 90° = 1, cos 90° = 0.', 'y′ = 1 × 4 + 0 × 0.', eq('y′ = 4')], check=4)
K.calc('e', 'How many degrees of freedom does an affine transform have?', '6', 'Count the free numbers in the top two rows of the 3 × 3 matrix.',
       ['Top row: a, b, tx.', 'Second row: c, d, ty.', eq('6 numbers'), 'So 3 point pairs (6 equations) fix it.'], check=6)
K.calc('m', 'The homogeneous point (6, 9, 3) is which pixel? Give x.', '2', 'Divide by the last number.',
       ['The last number is W = 3.', 'x = 6 ÷ 3.', eq('x = 2'), 'and y = 9 ÷ 3 = 3, so the pixel is (2, 3).'], check=2)
K.calc('m', 'A perspective matrix has bottom row [0.001, 0, 1]. Where does (200, 100) land in x? The top rows are [[1, 0, 0], [0, 1, 0]]. Give two decimals.', '166.67', 'Find W first.',
       ['X = 200, Y = 100.', 'W = 0.001 × 200 + 0 × 100 + 1 = 1.2.', eq('x′ = 200 ÷ 1.2 ≈ 166.67'), 'Points further right have a larger W and shrink more, which is the perspective effect.'], check=200 / 1.2, tol=0.006)
K.calc('m', 'cv2.getRotationMatrix2D((100, 50), 90, 1). What is the top right entry M[0][2]?', '50', 'α = cos 90° = 0, β = sin 90° = 1, entry = (1 − α) cx − β cy.',
       ['α = 0, β = 1.', '(1 − 0) × 100 − 1 × 50.', eq('M[0][2] = 50')], check=50)
K.calc('m', 'Bilinear at x = 2.25 between f(2) = 40 and f(3) = 200. What value?', '80', 'f = (1 − t) f(2) + t f(3).',
       ['t = 0.25.', '0.75 × 40 + 0.25 × 200 = 30 + 50.', eq('f = 80')], check=80)
K.calc('m', 'Nearest neighbour at x = 2.6 between f(2) = 40 and f(3) = 200. What value?', '200', 'Round to the nearest whole position.',
       ['The nearest whole positions are 2 (0.6 away) and 3 (0.4 away).', '2.6 rounds to 3.', eq('f = f(3) = 200'), 'Bilinear would give 0.4 × 40 + 0.6 × 200 = 136 instead.'], check=200)
K.calc('h', 'An image is resized from width 4 to width 8 with aligned pixel centres. Output pixel X = 3 reads which source x? Use x = (X + 0.5) ÷ s − 0.5.', '1.25', 's = 2.',
       ['(3 + 0.5) ÷ 2 = 1.75.', '1.75 − 0.5.', eq('x = 1.25'), 'Without the half pixel shifts it would be 1.5, a quarter pixel off.'], check=1.25)
K.calc('h', 'With the Keys kernel a = −0.5, what is w(0.5)? Use (a + 2)|t|³ − (a + 3)|t|² + 1.', '0.5625', 'Put t = 0.5.',
       ['(1.5)(0.125) = 0.1875.', '(2.5)(0.25) = 0.625.', eq('w = 0.1875 − 0.625 + 1 = 0.5625')], check=0.5625)
K.calc('h', 'A 1024 × 1024 image is turned into a Gaussian pyramid down to 1 × 1. How many levels including the original?', '11', 'Halve until 1.',
       ['1024 = 2<sup>10</sup>.', 'Sizes 1024, 512, ..., 2, 1.', eq('10 halvings + 1 = 11 levels')], check=11)
K.calc('x', 'How many pixels does the full pyramid of a 1024 × 1024 image hold? Use the sum of all levels.', '1398101', 'Sum 4<sup>k</sup> for k = 0 to 10.',
       ['Levels hold 4<sup>10</sup>, 4<sup>9</sup>, ..., 4<sup>0</sup> pixels.', 'Sum = (4<sup>11</sup> − 1) ÷ 3 = 4,194,303 ÷ 3.', eq('= 1,398,101 pixels'), 'About 4 ÷ 3 of the 1,048,576 in the original.'], check=(4 ** 11 - 1) // 3)

# ---------------------------------------------------------------- assignments
K.assign('applyh', 'e', 'Apply a 3 × 3 matrix to points',
         '<p>Write <code>apply(M, pts)</code>. <code>M</code> is a 3 × 3 list of lists and <code>pts</code> a list of (x, y) pairs. Return the transformed points as (x′, y′) tuples, dividing by W, each value rounded to 2 decimals.</p>',
         '''
def apply(M, pts):
    # your code here
    pass
''', [('apply([[1, 0, 4], [0, 1, -2], [0, 0, 1]], [(3, 5)])', [(7.0, 3.0)]),
      ('apply([[2, 0, 0], [0, 2, 0], [0, 0, 1]], [(1, 1), (0, 3)])', [(2.0, 2.0), (0.0, 6.0)]),
      ('apply([[1, 0, 0], [0, 1, 0], [0.001, 0, 1]], [(200, 100)])', [(166.67, 83.33)])],
         '''
def apply(M, pts):
    out = []
    for x, y in pts:
        X = M[0][0] * x + M[0][1] * y + M[0][2]
        Y = M[1][0] * x + M[1][1] * y + M[1][2]
        W = M[2][0] * x + M[2][1] * y + M[2][2]
        out.append((round(X / W, 2), round(Y / W, 2)))
    return out
''', 'Multiply the matrix by (x, y, 1), then divide the first two results by the third.',
         '<p>The last test is a perspective map: the third row is not [0, 0, 1], so W = 1.2 and both coordinates shrink.</p>')
K.assign('rotmat', 'm', 'Build getRotationMatrix2D yourself',
         '<p>Write <code>rotation_matrix(cx, cy, angle, scale)</code> returning the 2 × 3 matrix OpenCV builds: α = scale·cos θ, β = scale·sin θ, rows [α, β, (1 − α)cx − β cy] and [−β, α, β cx + (1 − α)cy]. Round every entry to 3 decimals.</p>',
         '''
from math import cos, sin, radians


def rotation_matrix(cx, cy, angle, scale):
    # your code here
    pass
''', [('rotation_matrix(0, 0, 0, 1)', [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]),
      ('rotation_matrix(100, 50, 90, 1)', [[0.0, 1.0, 50.0], [-1.0, 0.0, 150.0]]),
      ('rotation_matrix(10, 10, 0, 2)', [[2.0, 0.0, -10.0], [0.0, 2.0, -10.0]])],
         '''
from math import cos, sin, radians


def rotation_matrix(cx, cy, angle, scale):
    a = scale * cos(radians(angle))
    b = scale * sin(radians(angle))
    r = lambda v: round(v, 3) + 0.0      # + 0.0 turns -0.0 into 0.0
    return [[r(a), r(b), r((1 - a) * cx - b * cy)],
            [r(-b), r(a), r(b * cx + (1 - a) * cy)]]
''', 'Work out α and β first. Adding 0.0 after rounding turns a negative zero into a plain 0.0.',
         '<p>The last test zooms 2 times about (10, 10): the shift of −10 keeps that point fixed, since 2 × 10 − 10 = 10.</p>')
K.assign('bilin', 'm', 'Bilinear read anywhere in an image',
         '<p>Write <code>bilinear(img, x, y)</code> for a grey image (list of rows) and real coordinates inside it. Use the four surrounding pixels with weights (1 − u)(1 − v), u(1 − v), (1 − u)v and uv. Clamp the right and bottom neighbours to the image edge. Round to 2 decimals.</p>',
         '''
def bilinear(img, x, y):
    # your code here
    pass
''', [('bilinear([[10, 20], [30, 50]], 0.3, 0.6)', 26.8), ('bilinear([[10, 20], [30, 50]], 1, 1)', 50.0), ('bilinear([[0, 100, 200]], 1.5, 0)', 150.0), ('bilinear([[7]], 0, 0)', 7.0)],
         '''
def bilinear(img, x, y):
    H, W = len(img), len(img[0])
    i, j = int(x), int(y)
    u, v = x - i, y - j
    i1, j1 = min(i + 1, W - 1), min(j + 1, H - 1)
    val = ((1 - u) * (1 - v) * img[j][i] + u * (1 - v) * img[j][i1]
           + (1 - u) * v * img[j1][i] + u * v * img[j1][i1])
    return round(float(val), 2)
''', 'Split x and y into whole parts i, j and fractions u, v. Rows are indexed by y.',
         '<p>The first test is the lecture point from chapter 6.3, (2.3, 4.6) moved to (0.3, 0.6): the answer is 26.8 again.</p>')
K.assign('pyrdown', 'h', 'One level of a 1D pyramid',
         '<p>Write <code>pyr_down(sig)</code>: blur the list with [1, 4, 6, 4, 1] ÷ 16 (repeat the edge values outside), then keep the samples at even positions. Round each to 2 decimals.</p>',
         '''
def pyr_down(sig):
    # your code here
    pass
''', [('pyr_down([16, 16, 16, 16])', [16.0, 16.0]), ('pyr_down([0, 0, 16, 0, 0, 0])', [1.0, 6.0, 1.0]), ('len(pyr_down(list(range(9))))', 5)],
         '''
def pyr_down(sig):
    k = [1, 4, 6, 4, 1]
    n = len(sig)
    blurred = [sum(k[i] * sig[min(max(x + i - 2, 0), n - 1)] for i in range(5)) / 16 for x in range(n)]
    return [round(v, 2) for v in blurred[::2]]
''', 'Blur every sample first, then slice with [::2].',
         '<p>The second test is a single spike: after blurring it spreads into 1, 4, 6, 4, 1, and keeping every second sample leaves 1, 6 and 1. The flat signal stays flat because the weights add to 1.</p>')

# ---------------------------------------------------------------- summary
K.must('Basic moves', 'Translation adds (tx, ty). Rotation [[cos, −sin], [sin, cos]] keeps lengths. Scaling diag(sx, sy), negative mirrors. Shear [[1, k], [0, 1]]. Image y points down.')
K.must('Homogeneous coordinates', '(x, y) → (x, y, 1), back by dividing by W. One 3 × 3 matrix for all moves. M = A B applies B first. Rotation about c: T(c) R T(−c). cv2.getRotationMatrix2D gives it.')
K.must('The family', 'Translation 2, Euclidean 3, similarity 4, affine 6 (parallel lines kept, 3 pairs), perspective 8 (straight lines kept, 4 pairs). getAffineTransform, getPerspectiveTransform.')
K.must('Warping', 'Forward mapping leaves holes. Inverse mapping reads src(M⁻¹ x′) for every output pixel. warpAffine and warpPerspective do this, remap takes any map. Border modes fill the outside.')
K.must('Interpolation', 'Nearest (masks), bilinear (default), bicubic (sharper, overshoots, OpenCV a = −0.75), INTER_AREA for shrinking. Align pixel centres with x = (X + 0.5) ÷ s − 0.5.')
K.must('Pyramids', 'G_{i+1} = downsample(blur(G_i)) with [1 4 6 4 1] ÷ 16, total 4 ÷ 3 of the original. L_i = G_i − up(G_{i+1}) rebuilds exactly. Uses: multi scale detection, coarse to fine, blending.')

T = K.topic(
    slug='geometric-transforms', topic='transforms', step=(2, 'Images as numbers', 'cv-image-basics', 'How pictures are stored, coloured, compressed, measured and cleaned before any recognition happens.', 'School and college'),
    title='Geometric transforms, warping and image pyramids', short='Transforms and pyramids', badge='2.6', minutes=55, added='2026-12-24',
    lead='Move, rotate, scale, shear and tilt pictures with 3 × 3 matrices in homogeneous coordinates, warp whole images the hole free way by inverse mapping, choose between nearest, bilinear and bicubic interpolation, and build Gaussian and Laplacian pyramids.',
    desc='Translation, rotation, scaling, shear and mirroring, homogeneous coordinates and composition, rotation about a centre and getRotationMatrix2D, affine and perspective transforms and their degrees of freedom, forward and inverse warping, interpolation methods and pixel centres, aliasing, Gaussian and Laplacian pyramids and their uses.',
    summary='Transform matrices, homogeneous coordinates, affine and perspective maps, inverse warping, interpolation and image pyramids.',
    keywords=['geometric transform', 'homogeneous coordinates', 'rotation', 'affine', 'perspective', 'warpAffine', 'warpPerspective', 'inverse mapping', 'interpolation', 'bilinear', 'bicubic', 'resize', 'image pyramid', 'Laplacian pyramid', 'aliasing'],
    recap='<p>Every move of a picture is a 3 × 3 matrix acting on (x, y, 1): affine maps keep parallel lines, perspective maps only keep straight lines. To warp an image, each output pixel looks back through the inverse matrix and interpolates the source. A pyramid blurs and halves again and again so that the same picture can be searched at every size without aliasing.</p>')
