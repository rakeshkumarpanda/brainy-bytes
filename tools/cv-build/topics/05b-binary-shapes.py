# Chapter 2.5: binary images. Global, Otsu and adaptive thresholding, morphology with structuring elements,
# connected components, contours and shape measures, and real uses: coins, documents, cells and answer sheets.
# Sources: Otsu 1979 (IEEE Trans. Systems, Man and Cybernetics), Rosenfeld and Pfaltz 1966 (JACM),
# Suzuki and Abe 1985 (the contour follower behind cv2.findContours), OpenCV docs for threshold,
# adaptiveThreshold, morphologyEx, getStructuringElement, connectedComponentsWithStats, findContours.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs
K.code('otsu', r'''
# Otsu's threshold on a 16 bin histogram (bin = brightness level 0 to 15)
hist = [int(v) for v in input("16 counts: ").split()]
N = sum(hist)
mu_all = sum(i * h for i, h in enumerate(hist)) / N

best_t, best_vb = 0, -1.0
w0 = 0.0      # share of pixels below t
s0 = 0.0      # their brightness times share
for t in range(1, 16):
    w0 += hist[t - 1] / N
    s0 += (t - 1) * hist[t - 1] / N
    w1 = 1 - w0
    if w0 == 0 or w1 == 0:
        continue
    mu0 = s0 / w0
    mu1 = (mu_all - s0) / w1
    vb = w0 * w1 * (mu0 - mu1) ** 2      # between class variance
    print(f"t={t:2d}  w0={w0:.2f}  mu0={mu0:5.2f}  mu1={mu1:5.2f}  vb={vb:.3f}")
    if vb > best_vb:
        best_t, best_vb = t, vb
print("Otsu threshold: pixels with level >=", best_t, "are foreground")
''', stdin='2 6 14 22 18 9 4 2 3 8 17 24 16 7 3 1\n')

K.code('morph', r'''
# Erosion and dilation with a 3 x 3 square, then opening = erode then dilate
mask = ["0000000",
        "0111001",
        "0111000",
        "0111000",
        "0000000"]
img = [[int(c) for c in row] for row in mask]
op = input("erode, dilate, open or close: ").strip()

def apply(img, kind):
    H, W = len(img), len(img[0])
    out = []
    for y in range(H):
        row = []
        for x in range(W):
            vals = [img[y + dy][x + dx] if 0 <= y + dy < H and 0 <= x + dx < W else 0
                    for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
            row.append(min(vals) if kind == "erode" else max(vals))
        out.append(row)
    return out

plan = {"erode": ["erode"], "dilate": ["dilate"], "open": ["erode", "dilate"], "close": ["dilate", "erode"]}[op]
res = img
for kind in plan:
    res = apply(res, kind)
for a, b in zip(img, res):
    print("".join(".#"[v] for v in a), "  ->  ", "".join(".#"[v] for v in b))
print("white pixels:", sum(map(sum, img)), "->", sum(map(sum, res)))
''', stdin='open\n', long=True)

K.code('blobs', r'''
# Count blobs with 4 or 8 neighbours and measure each one
from math import pi

mask = ["0000000000",
        "0110001100",
        "0110001100",
        "0000000000",
        "0100011110",
        "0010011110",
        "0001000000"]
img = [[int(c) for c in row] for row in mask]
conn = int(input("4 or 8 neighbours: "))
steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
if conn == 8:
    steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]

H, W = len(img), len(img[0])
seen = set()
for y in range(H):
    for x in range(W):
        if img[y][x] and (y, x) not in seen:
            stack, px = [(y, x)], []
            seen.add((y, x))
            while stack:                                   # flood fill
                a, b = stack.pop()
                px.append((a, b))
                for dy, dx in steps:
                    n = (a + dy, b + dx)
                    if 0 <= n[0] < H and 0 <= n[1] < W and img[n[0]][n[1]] and n not in seen:
                        seen.add(n)
                        stack.append(n)
            ys = [p[0] for p in px]
            xs = [p[1] for p in px]
            # perimeter: count pixel sides that touch the background
            per = sum(1 for a, b in px for dy, dx in steps[:4]
                      if not (0 <= a + dy < H and 0 <= b + dx < W and img[a + dy][b + dx]))
            print(f"blob at ({x},{y}): area {len(px)}, box {max(xs)-min(xs)+1}x{max(ys)-min(ys)+1},"
                  f" perimeter {per}, circularity {4 * pi * len(px) / per ** 2:.2f}")
''', stdin='4\n', long=True)

# ---------------------------------------------------------------- lessons
K.lesson('threshold', 'Thresholding: from grey to black and white', f'''
<p>Many jobs only need to know one thing about each pixel: is it part of the object or not? Is this pixel ink or paper, coin or table, cell or background? Answering that turns a grey picture into a <b>binary</b> image, also called a <b>mask</b>, where every pixel is 0 (background) or 1 (foreground). OpenCV stores the 1s as 255 so you can see them. The simplest way is a <b>threshold</b>: every pixel brighter than a chosen value <i>T</i> becomes white, every other one black.</p>
{fxs(
    fx('Global threshold', '<i>b</i>(<i>x</i>, <i>y</i>) = 1 if <i>I</i>(<i>x</i>, <i>y</i>) ≥ <i>T</i>, else 0', 'One number <i>T</i> for the whole picture. THRESH_BINARY_INV swaps the two results, which suits dark objects on a light background.', key=True),
    fx('Adaptive threshold', '<i>T</i>(<i>x</i>, <i>y</i>) = mean of the <i>b</i> × <i>b</i> window around (<i>x</i>, <i>y</i>) − <i>C</i>', 'A different threshold at every pixel, from its own neighbourhood. The Gaussian version weighs near pixels more.', key=True))}
<p>A single global <i>T</i> works when the lighting is even. Photograph a page with your phone, though, and one corner is in the shadow of your hand. Black text in the bright corner might have brightness 90 while white paper in the shadow is only 80. No single <i>T</i> separates them. <b>Adaptive thresholding</b> fixes this by comparing each pixel only with its neighbours: text is darker than the paper right next to it, wherever the page sits.</p>
{local('threshold.py: global, Otsu and adaptive on a page photo', """
import cv2

grey = cv2.imread("page.jpg", cv2.IMREAD_GRAYSCALE)

_, fixed = cv2.threshold(grey, 127, 255, cv2.THRESH_BINARY)
T, otsu = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
print("Otsu chose", T)

adapt = cv2.adaptiveThreshold(grey, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                              cv2.THRESH_BINARY, blockSize=31, C=10)
for name, img in [("fixed", fixed), ("otsu", otsu), ("adaptive", adapt)]:
    cv2.imwrite(name + ".png", img)
""", why='With THRESH_OTSU the threshold you pass (0 here) is ignored and the chosen one comes back as the first result. blockSize must be odd. A larger C keeps more pixels as background.')}
{scene('reading millions of answer sheets', '<p>Large pen and paper exams such as India\'s NEET ask candidates to fill bubbles on OMR (optical mark recognition) answer sheets. Each sheet is scanned and the software must decide, for every bubble, filled or empty. The core of that decision is the material of this chapter. The scan is thresholded so pencil or pen marks become white on black. Small specks from dust are cleaned away. The printed corner marks are found as blobs so the sheet can be straightened. Then, inside each bubble, the share of foreground pixels is counted and compared with a limit. A half filled bubble, a stray mark or a faint pen is where the hard cases sit, which is why exam bodies publish strict rules on how to fill the bubbles.</p>')}
''', kw=['threshold', 'binary image', 'mask', 'foreground', 'background', 'cv2.threshold', 'THRESH_BINARY', 'THRESH_BINARY_INV', 'adaptive threshold', 'adaptiveThreshold', 'blockSize', 'uneven lighting', 'OMR'])

K.lesson('otsu', "Otsu's method: let the histogram choose T", f'''
<p>Picking <i>T</i> by hand works for one photo, not for ten thousand. In 1979 Nobuyuki Otsu gave a neat rule that chooses <i>T</i> from the histogram alone. If the picture has two kinds of pixels, dark table and bright coins, the histogram has two humps. A good threshold sits in the valley between them. Otsu turned that into a number you can maximise.</p>
<p>For every possible <i>T</i>, split the pixels into class 0 (below <i>T</i>) and class 1 (the rest). Work out what share of pixels each class has, ω<sub>0</sub> and ω<sub>1</sub>, and the average brightness of each, μ<sub>0</sub> and μ<sub>1</sub>. A good split has two groups that are far apart in brightness and both reasonably big. That is the <b>between class variance</b>.</p>
{fxs(
    fx('Class shares and means', 'ω<sub>0</sub> = Σ<sub><i>i</i> &lt; <i>T</i></sub> <i>p</i><sub><i>i</i></sub>, &nbsp; μ<sub>0</sub> = ' + frac('Σ<sub><i>i</i> &lt; <i>T</i></sub> <i>i</i> <i>p</i><sub><i>i</i></sub>', 'ω<sub>0</sub>'), '<i>p</i><sub><i>i</i></sub> is the share of pixels at level <i>i</i>. Class 1 is the same over <i>i</i> ≥ <i>T</i>, and ω<sub>0</sub> + ω<sub>1</sub> = 1.'),
    fx("Otsu's criterion", 'σ<sub><i>B</i></sub>²(<i>T</i>) = ω<sub>0</sub> ω<sub>1</sub> (μ<sub>0</sub> − μ<sub>1</sub>)²', 'Try every <i>T</i> and keep the largest. Maximising this is the same as minimising the spread inside each class.', key=True),
    fx('Why it is the same', 'σ<sup>2</sup> = σ<sub><i>W</i></sub>² + σ<sub><i>B</i></sub>²', 'The total spread of the picture is fixed. Whatever is not spread inside the classes (within, W) is spread between them (B).'))}
{viz('geo-otsu')}
{steps('Otsu by hand on a tiny histogram', [
    'Levels 0 to 3 with counts [4, 1, 1, 4], 10 pixels. Shares p = [0.4, 0.1, 0.1, 0.4].',
    'T = 1: class 0 is level 0 only. ω<sub>0</sub> = 0.4, μ<sub>0</sub> = 0. Class 1 is levels 1 to 3: ω<sub>1</sub> = 0.6, μ<sub>1</sub> = (0.1 + 0.2 + 1.2) ÷ 0.6 = 2.5. σ<sub>B</sub>² = 0.4 × 0.6 × 2.5² = 1.5.',
    'T = 2: ω<sub>0</sub> = 0.5, μ<sub>0</sub> = 0.1 ÷ 0.5 = 0.2. ω<sub>1</sub> = 0.5, μ<sub>1</sub> = 1.4 ÷ 0.5 = 2.8. σ<sub>B</sub>² = 0.25 × 2.6² = 1.69.',
    'T = 3 is the mirror of T = 1 and gives 1.5 again. The best is T = 2, right in the middle of the valley.'])}
{code('otsu')}
{note('Otsu assumes two classes. With one hump (a foggy photo) or three humps (dark, middle and bright objects) it still returns a number, but the number means little. Check the histogram first, and for uneven light use adaptive thresholding instead.', 'warn')}
''', kw=['Otsu', 'automatic threshold', 'histogram', 'bimodal', 'between class variance', 'within class variance', 'class weight', 'class mean', 'THRESH_OTSU', 'valley'])

K.lesson('morphology', 'Morphology: cleaning masks with erosion and dilation', f'''
<p>A thresholded mask is never perfect. There are white specks from dust and noise, black holes inside objects where light reflected, and objects that touch by a thin bridge. <b>Mathematical morphology</b>, developed in the 1960s at the Paris School of Mines in Fontainebleau, gives a small toolkit to fix these by sliding a little shape, the <b>structuring element</b>, over the mask.</p>
{table(['Operation', 'Rule at each pixel', 'Effect', 'OpenCV'], [
    ['Erosion', 'White only if the whole element, centred here, lies on white', 'Shapes shrink, specks smaller than the element vanish, thin bridges break', '<code>cv2.erode</code>'],
    ['Dilation', 'White if the element touches any white', 'Shapes grow, small holes and gaps fill', '<code>cv2.dilate</code>'],
    ['Opening', 'Erode, then dilate', 'Removes specks and thin bits, the big shapes keep their size', '<code>MORPH_OPEN</code>'],
    ['Closing', 'Dilate, then erode', 'Fills small holes and gaps, the big shapes keep their size', '<code>MORPH_CLOSE</code>'],
    ['Gradient', 'Dilation minus erosion', 'A thin outline of each shape', '<code>MORPH_GRADIENT</code>']])}
{viz('geo-morph')}
<p>A good way to remember opening and closing: erosion and dilation each change the size of everything. Doing one and then the other puts the size back, but whatever was too small to survive the first step is gone for good (opening), or whatever was too small a gap to survive is filled for good (closing). The element sets what too small means. A 3 × 3 square removes specks up to about 2 pixels wide, a 7 × 7 removes much bigger ones.</p>
{fxs(
    fx('Erosion', '(<i>A</i> ⊖ <i>B</i>)(<i>x</i>) = min<sub><i>b</i> ∈ <i>B</i></sub> <i>A</i>(<i>x</i> + <i>b</i>)', 'For a 0 and 1 mask, the minimum is 1 only if every pixel under the element is 1.', key=True),
    fx('Dilation', '(<i>A</i> ⊕ <i>B</i>)(<i>x</i>) = max<sub><i>b</i> ∈ <i>B</i></sub> <i>A</i>(<i>x</i> + <i>b</i>)', 'On a grey image the same formula gives a running maximum, a min and max filter.', key=True),
    fx('Opening and closing', '<i>A</i> ∘ <i>B</i> = (<i>A</i> ⊖ <i>B</i>) ⊕ <i>B</i>, &nbsp; <i>A</i> • <i>B</i> = (<i>A</i> ⊕ <i>B</i>) ⊖ <i>B</i>', 'Both are idempotent: doing an opening twice gives the same as once.'))}
{code('morph')}
{local('clean_mask.py: open, then close', """
import cv2

mask = cv2.imread("mask.png", cv2.IMREAD_GRAYSCALE)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))   # also MORPH_RECT, MORPH_CROSS
clean = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)            # remove specks
clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, k)          # fill holes
thin = cv2.erode(mask, k, iterations=2)                      # shrink twice, to split touching coins
cv2.imwrite("clean.png", clean)
""", why='Deep learning masks from segmentation networks (step 7) get the same clean up before they are measured or shown.')}
''', kw=['morphology', 'mathematical morphology', 'erosion', 'dilation', 'opening', 'closing', 'morphological gradient', 'structuring element', 'kernel', 'getStructuringElement', 'morphologyEx', 'MORPH_OPEN', 'MORPH_CLOSE', 'specks', 'holes'])

K.lesson('components', 'Connected components: counting blobs', f'''
<p>A clean mask shows white blobs, but to the computer it is still just a grid of 0s and 1s. To count coins, measure cells or find number plates, you must group the white pixels into separate objects. That job is <b>connected component labelling</b>: give every blob its own number, so all pixels of the first blob get label 1, all of the second get label 2, and so on.</p>
<h3>Which pixels count as touching?</h3>
<p>Two white pixels belong to the same blob if you can walk from one to the other over white pixels. But which steps are allowed? With <b>4 connectivity</b> you may step up, down, left or right. With <b>8 connectivity</b> diagonal steps are allowed too. The choice matters: a thin diagonal line is one blob with 8 neighbours but falls apart into single pixels with 4.</p>
{viz('geo-ccl')}
<h3>Two ways to label</h3>
<p>The <b>flood fill</b> way scans the mask until it meets an unlabelled white pixel, gives it a new number, then spreads that number to every white pixel it can reach, like paint poured into a shape. The classic <b>two pass</b> way, from Rosenfeld and Pfaltz in 1966, scans once giving each pixel the label of its upper or left neighbour, writes down which labels turned out to touch, then scans again to merge them. It reads the image in order, which suits hardware and very large pictures. OpenCV uses fast two pass variants.</p>
{code('blobs')}
{local('count_coins.py: label and measure blobs', """
import cv2

grey = cv2.imread("coins.jpg", cv2.IMREAD_GRAYSCALE)
grey = cv2.GaussianBlur(grey, (7, 7), 0)
_, mask = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))

n, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
coins = 0
for i in range(1, n):                       # label 0 is the background
    x, y, w, h, area = stats[i]
    if area < 200:                          # ignore leftover specks
        continue
    coins += 1
    print("blob", i, "area", area, "box", (x, y, w, h), "centre", centroids[i].round(1))
print("coins:", coins)
""", why='stats has one row per label with the columns CC_STAT_LEFT, TOP, WIDTH, HEIGHT and AREA. Touching coins merge into one blob, so either erode first or use the watershed method.')}
{note('n counts the background as label 0. A mask with three coins returns n = 4. Forgetting this is the classic off by one in coin counting code.', 'warn')}
''', kw=['connected components', 'labelling', 'blob', '4 connectivity', '8 connectivity', 'flood fill', 'two pass', 'union find', 'connectedComponentsWithStats', 'stats', 'centroid', 'coin counting', 'watershed'])

K.lesson('contours', 'Contours and shape measures', f'''
<p>A <b>contour</b> is the outline of a blob, stored as a list of boundary points in order. OpenCV's <code>cv2.findContours</code> follows the border of every white region (the method of Suzuki and Abe, 1985) and can also report which contours sit inside others, like a hole inside a ring. From a contour you get a whole set of shape numbers for free.</p>
{table(['Measure', 'Formula or call', 'What it tells you'], [
    ['Area <i>A</i>', '<code>cv2.contourArea(c)</code>', 'Size in pixels. Filter out specks and giant blobs.'],
    ['Perimeter <i>P</i>', '<code>cv2.arcLength(c, True)</code>', 'Length of the outline. True means the contour is closed.'],
    ['Bounding box', '<code>x, y, w, h = cv2.boundingRect(c)</code>', 'Where it is, and its aspect ratio w ÷ h'],
    ['Extent', '<i>A</i> ÷ (<i>w</i> × <i>h</i>)', 'How much of its box it fills. A square fills 1, a circle π ÷ 4'],
    ['Solidity', '<i>A</i> ÷ area of the convex hull (<code>cv2.convexHull</code>)', 'Low for shapes with dents, like a hand or a star'],
    ['Corners', '<code>cv2.approxPolyDP(c, 0.02 * P, True)</code>', 'Simplify the outline to a polygon. 4 points might be a document.']])}
{fx('Circularity', '<i>C</i> = ' + frac('4π<i>A</i>', '<i>P</i>²'), 'Equal to 1 for a perfect circle and smaller for every other shape. A square gives π ÷ 4 ≈ 0.785, an equilateral triangle about 0.605. It does not depend on size.', key=True)}
{viz('geo-shape')}
<p>Why is the circle the winner? Of all shapes with the same perimeter, the circle holds the most area. That is why soap bubbles are round. So 4π<i>A</i> ÷ <i>P</i>² measures how close a shape comes to that best case. Pixel outlines are a little jagged, so a real coin usually scores 0.85 to 0.95, not exactly 1.</p>
{steps('Circularity of a square of side 10', [
    'Area: 10 × 10 = 100.',
    'Perimeter: 4 × 10 = 40, so P² = 1,600.',
    '4πA = 4 × 3.1416 × 100 ≈ 1,256.6.',
    'C ≈ 1,256.6 ÷ 1,600 ≈ 0.785. A square of side 50 gives the same answer, because both A and P² grow by 25 times.'])}
{local('shapes.py: find contours and label each shape', """
import cv2
import math

img = cv2.imread("shapes.png")
grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
_, mask = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

contours, hierarchy = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
for c in contours:
    A = cv2.contourArea(c)
    P = cv2.arcLength(c, True)
    if A < 100:
        continue
    circ = 4 * math.pi * A / (P * P)
    corners = len(cv2.approxPolyDP(c, 0.02 * P, True))
    name = "circle" if circ > 0.85 else {3: "triangle", 4: "four sided"}.get(corners, "other")
    x, y, w, h = cv2.boundingRect(c)
    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(img, name, (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
cv2.imwrite("labelled.png", img)
""", why='In OpenCV 4, findContours returns two values (contours, hierarchy). Some old tutorials written for OpenCV 3 unpack three, which now fails.')}
''', kw=['contour', 'findContours', 'RETR_EXTERNAL', 'CHAIN_APPROX_SIMPLE', 'contourArea', 'arcLength', 'perimeter', 'boundingRect', 'extent', 'solidity', 'convexHull', 'approxPolyDP', 'circularity', 'shape descriptor'])

K.lesson('uses', 'Putting it together: coins, documents and cells', f'''
<p>Threshold, clean, label, measure. These four steps, all from this chapter, solve a surprising number of real tasks without any neural network. They run in a few milliseconds on a cheap computer, need no training data, and every step can be explained. Here are three classic pipelines.</p>
{table(['Task', 'Threshold', 'Clean', 'Label and measure', 'Decision'], [
    ['Count coins on a table', 'Otsu after a blur', 'Opening removes specks, erosion splits touching coins', 'Components, area and circularity', 'Circularity above about 0.8 and area in range means a coin. Area sorts small from large coins.'],
    ['Scan a document with a phone', 'Canny edges or adaptive threshold', 'Closing joins broken border lines', 'The largest contour, simplified with approxPolyDP', 'Four corners mean the page. Warp it flat with a perspective transform (chapter 2.6 and 3.1), then adaptive threshold for crisp text.'],
    ['Count cells under a microscope', 'Otsu or adaptive on the stained channel', 'Opening, then fill holes with closing', 'Components with area limits', 'Too large blobs are clumps: split them with distance transform and watershed, or divide the area by a typical cell area.']])}
<p>Cell counting shows the method and its limits. Biology labs counted cells by eye under a microscope for a century, usually with a counting chamber called a hemocytometer, which is slow and varies from person to person. Automatic counting by threshold and labelling is fast and repeatable when cells are well separated and evenly stained. When they clump, overlap or vary in colour, the classic pipeline struggles, and that is where deep segmentation models from step 7 take over. Many labs now use both: a network finds the cells, and the classic tools here clean and measure its masks.</p>
{lab('count the coins in your pocket', '<ol><li>Put five to ten coins on a plain dark cloth and photograph them from straight above, with even light.</li><li>Run the count_coins.py listing from the previous lesson. Check that the count is right.</li><li>Now let two coins touch. The count drops by one. Add <code>mask = cv2.erode(mask, k, iterations=3)</code> before labelling and try again.</li><li>Print each blob\'s area. Do the larger coins form a separate group? Write the area ranges into your code to report the total value.</li><li>Photograph at an angle. Coins become ellipses and their circularity drops. How low can you go before your rule breaks?</li></ol>')}
{ladder(
    '<p>A threshold turns a photo into black and white: object or not. Otsu picks the cut by looking for the valley between two humps of the histogram. Erosion shrinks shapes and dilation grows them, so doing one after the other cleans away dots or fills small holes. Then you give every white blob its own number and measure it: how big, how long its outline, how round.</p>',
    '<p>Global thresholds fail under uneven light, adaptive thresholds compare each pixel with its own window. Otsu maximises σ<sub>B</sub>² = ω<sub>0</sub>ω<sub>1</sub>(μ<sub>0</sub> − μ<sub>1</sub>)². Opening (erode then dilate) removes structures smaller than the element, closing fills gaps. Connected components with 4 or 8 connectivity give labels, areas and boxes. Contours give perimeter, extent, solidity and circularity 4πA ÷ P².</p>',
    '<p>Otsu\'s maximisation is equivalent to minimising the weighted within class variance and can be done in one pass over a 256 bin histogram with running sums. Morphological operators form a lattice: erosion and dilation are adjoint, opening is anti extensive and closing extensive, and both are idempotent. The distance transform plus watershed splits touching blobs at the necks between local maxima of distance.</p>',
    '<p>Document binarisation research uses local methods such as Niblack and Sauvola, which set T from the local mean and standard deviation, and learned binarisation networks evaluated on the DIBCO competitions. Grey level morphology underpins top hat filters for uneven background and granulometry for size distributions. In modern pipelines these operators clean and measure the masks that segmentation networks predict.</p>')}
''', kw=['coin counting', 'document scanner', 'cell counting', 'hemocytometer', 'watershed', 'distance transform', 'pipeline', 'approxPolyDP', 'perspective transform', 'classic vision'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'After thresholding, every pixel of a mask is', ['Any value from 0 to 255', 'Foreground or background (1 or 0, shown as 255 or 0)', 'A colour', 'A gradient'], 1,
       'Binary means two.', 'A binary image or mask has only two values: object and not object.')
K.quiz('e', 'Which operation removes small white specks while keeping big shapes the same size?', ['Dilation', 'Opening', 'Closing', 'Thresholding'], 1,
       'Erode first, then dilate.', 'Erosion deletes the specks, dilation then grows the surviving shapes back to their size.')
K.quiz('e', 'Which operation fills small black holes inside white objects?', ['Erosion', 'Opening', 'Closing', 'Otsu'], 2,
       'Dilate first.', 'Dilation fills the holes, erosion brings the outline back.')
K.quiz('e', 'A perfect circle has circularity 4πA ÷ P² equal to', ['0', '0.785', '1', 'π'], 2,
       'It is the best possible shape.', 'For radius r: 4π(πr²) ÷ (2πr)² = 1.')
K.quiz('m', 'Why does a single global threshold fail on a phone photo of a page with a shadow?', ['Phones are grey', 'Text in the bright part can be brighter than paper in the shadow, so no single T separates them', 'Otsu is too slow', 'Shadows are colour'], 1,
       'Compare text and paper in two corners.', 'Adaptive thresholding compares each pixel with its own neighbourhood, which fixes uneven light.')
K.quiz('m', 'Otsu chooses T by maximising', ['The number of white pixels', 'ω0 ω1 (μ0 − μ1)², the between class variance', 'The image mean', 'The histogram peak'], 1,
       'Two groups, far apart, both reasonably big.', 'Maximising between class variance is the same as minimising the spread inside each class.')
K.quiz('m', 'A thin diagonal line of white pixels is labelled with 4 connectivity. How many blobs do you get?', ['One', 'One per pixel', 'Two', 'None'], 1,
       'Diagonal steps are not allowed with 4 neighbours.', 'Each pixel only touches its neighbours diagonally, so with 4 connectivity each is its own blob. With 8 they join.')
K.quiz('m', 'cv2.connectedComponentsWithStats returns n = 6 for a mask. How many objects are there?', ['6', '5', '7', '12'], 1,
       'Label 0 is special.', 'Label 0 is the background, so the objects are labels 1 to 5.')
K.quiz('h', 'A square has circularity about', ['1.0', '0.785', '0.5', '0.25'], 1,
       'A = s², P = 4s.', '4π s² ÷ 16 s² = π ÷ 4 ≈ 0.785, whatever the size.')
K.quiz('h', 'Two coins touch and are counted as one blob. Which fix is most direct?', ['Dilate the mask', 'Erode the mask (or use distance transform and watershed) before labelling', 'Lower the threshold', 'Use 8 connectivity'], 1,
       'Break the thin bridge.', 'Erosion breaks the narrow neck between the coins. Watershed splits them more precisely without shrinking them.')
K.quiz('x', 'Why is opening idempotent, so doing it twice changes nothing more?', ['Because erosion is linear', 'After one opening every remaining shape is already a union of element sized pieces, so erosion then dilation rebuilds it exactly', 'Because the image is binary', 'It is not idempotent'], 1,
       'What survives the first opening?', 'An opening keeps exactly the parts that the element can fit inside. Those parts pass the next opening unchanged.')
K.quiz('x', 'On a histogram with three clear humps (dark, middle and bright objects), plain Otsu', ['Finds all three classes', 'Still returns one threshold, which can only separate two of the groups', 'Fails with an error', 'Returns the median'], 1,
       'It always splits into two.', 'Otsu has a multi level extension, but the plain version gives one T. Check the histogram before trusting it.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A pixel has brightness 140 and the threshold is T = 128 with THRESH_BINARY. What value does OpenCV write?', '255', 'At or above T becomes the max value.',
       ['140 ≥ 128.', 'THRESH_BINARY writes the max value given, 255.', eq('output = 255')], check=255)
K.calc('e', 'An adaptive threshold uses the window mean minus C. The mean is 150 and C = 10. A pixel of 135 becomes?', '0', 'Compare with 150 − 10.',
       ['Local threshold: 150 − 10 = 140.', '135 is below 140.', eq('output = 0 (background)'), 'The same 135 in a darker window with mean 120 would be foreground.'], check=0)
K.calc('e', 'What is the circularity of a square of side 20? Give three decimals.', '0.785', '4πA ÷ P².',
       ['A = 400, P = 80, P² = 6,400.', '4π × 400 ≈ 5,026.5.', eq('C ≈ 5,026.5 ÷ 6,400 ≈ 0.785')], check=3.141592653589793 / 4, tol=0.0006)
K.calc('m', 'Histogram levels 0 to 3 with counts [4, 1, 1, 4]. What is σB² at T = 2? Give two decimals.', '1.69', 'Find ω0, μ0, ω1, μ1 first.',
       ['ω0 = 0.5, μ0 = (0 × 0.4 + 1 × 0.1) ÷ 0.5 = 0.2.', 'ω1 = 0.5, μ1 = (2 × 0.1 + 3 × 0.4) ÷ 0.5 = 2.8.', eq('σB² = 0.5 × 0.5 × (0.2 − 2.8)² = 0.25 × 6.76 = 1.69')], check=0.25 * 2.6 ** 2, tol=0.006)
K.calc('m', 'Same histogram, T = 1. What is σB²? Give two decimals.', '1.50', 'Class 0 is level 0 only.',
       ['ω0 = 0.4, μ0 = 0.', 'ω1 = 0.6, μ1 = (0.1 + 0.2 + 1.2) ÷ 0.6 = 2.5.', eq('σB² = 0.4 × 0.6 × 2.5² = 1.50'), 'Smaller than 1.69, so T = 2 is better.'], check=1.5, tol=0.006)
K.calc('m', 'A circle of radius 10 pixels. What is its circularity? (Use exact formulas.)', '1', 'A = πr², P = 2πr.',
       ['A = 100π ≈ 314.16.', 'P = 20π ≈ 62.83, P² ≈ 3,947.8.', eq('C = 4π × 314.16 ÷ 3,947.8 = 1')], check=1)
K.calc('m', 'A 4 × 4 white square is eroded with a 3 × 3 square element (outside counts as black). How many white pixels remain?', '4', 'Only pixels whose whole 3 × 3 window is white survive.',
       ['The border pixels of the square have a black pixel in their window.', 'Only the inner 2 × 2 pixels have all 9 window pixels white.', eq('2 × 2 = 4 pixels')], check=4)
K.calc('m', 'The same 4 × 4 white square is dilated with a 3 × 3 square on a large black canvas. How many white pixels now?', '36', 'Each side grows by one pixel.',
       ['The square becomes 6 × 6.', eq('6 × 6 = 36 pixels'), 'Erosion then dilation (opening) would give back the 4 × 4 square of 16.'], check=36)
K.calc('h', 'A blob has area 1,200 pixels and perimeter 140 pixels. What is its circularity? Give two decimals.', '0.77', '4πA ÷ P².',
       ['4π × 1,200 ≈ 15,079.6.', 'P² = 19,600.', eq('C ≈ 15,079.6 ÷ 19,600 ≈ 0.77'), 'Below a coin rule of 0.8, so probably not a coin seen from above.'], check=4 * 3.141592653589793 * 1200 / 140 ** 2, tol=0.006)
K.calc('h', 'A contour has area 3,000 and its bounding box is 80 × 50. What is its extent? Give two decimals.', '0.75', 'Area divided by box area.',
       ['Box area: 80 × 50 = 4,000.', eq('extent = 3,000 ÷ 4,000 = 0.75'), 'A filled rectangle gives 1, an ellipse about 0.785.'], check=0.75)
K.calc('h', 'A coin photo gives 7 blobs after labelling: areas 5,100, 5,050, 4,980, 3,200, 3,150, 60 and 45. Small coins are 2,500 to 3,600 pixels and big ones 4,500 to 5,600. Anything else is noise. How many big coins are there?', '3', 'Sort each area into a range.',
       ['Big range 4,500 to 5,600: 5,100, 5,050, 4,980.', 'Small range: 3,200, 3,150. Noise: 60, 45.', eq('big coins = 3')], check=3)
K.calc('x', 'Otsu: a 100 pixel image has 30 pixels at level 2 and 70 at level 10. Any threshold between them splits it the same way. What is σB²? Give one decimal.', '13.4', 'ω0 = 0.3, ω1 = 0.7, μ0 = 2, μ1 = 10.',
       ['μ0 − μ1 = −8, squared 64.', 'ω0 ω1 = 0.3 × 0.7 = 0.21.', eq('σB² = 0.21 × 64 = 13.44'), 'This equals the total variance, because each class has zero spread inside.'], check=13.4, tol=0.06)

# ---------------------------------------------------------------- assignments
K.assign('otsu', 'm', "Otsu's threshold from a histogram",
         '<p>Write <code>otsu(hist)</code>. <code>hist[i]</code> is the number of pixels at level <code>i</code>. Try every threshold <code>t</code> from 1 to <code>len(hist) − 1</code> (class 0 is levels below t). Return the <code>t</code> with the largest between class variance. If two are equal, return the smaller one.</p>',
         '''
def otsu(hist):
    # your code here
    pass
''', [('otsu([4, 1, 1, 4])', 2), ('otsu([0, 30, 0, 0, 0, 0, 70, 0])', 2), ('otsu([2, 6, 14, 22, 18, 9, 4, 2, 3, 8, 17, 24, 16, 7, 3, 1])', 8), ('otsu([5, 0, 0, 5])', 1)],
         '''
def otsu(hist):
    N = sum(hist)
    mu = sum(i * h for i, h in enumerate(hist)) / N
    best, best_t = -1.0, 1
    w0 = s0 = 0.0
    for t in range(1, len(hist)):
        w0 += hist[t - 1] / N
        s0 += (t - 1) * hist[t - 1] / N
        w1 = 1 - w0
        if w0 <= 0 or w1 <= 0:
            continue
        vb = w0 * w1 * (s0 / w0 - (mu - s0) / w1) ** 2
        if vb > best + 1e-12:
            best, best_t = vb, t
    return best_t
''', 'Keep running sums of the share and of level times share for class 0. Class 1 is the rest.',
         '<p>The second test has an empty gap between levels 1 and 6. Every threshold from 2 to 6 gives the same split, so the first one, 2, is returned. The last test does the same with a gap from 1 to 3.</p>')
K.assign('morph', 'm', 'Erosion and dilation',
         '<p>Write <code>erode(img)</code> and <code>dilate(img)</code> for a mask of 0s and 1s with a 3 × 3 square element. Pixels outside the image count as 0. Then write <code>opening(img)</code> using them.</p>',
         '''
def erode(img):
    # your code here
    pass


def dilate(img):
    # your code here
    pass


def opening(img):
    # your code here
    pass
''', [('erode([[1, 1, 1], [1, 1, 1], [1, 1, 1]])', [[0, 0, 0], [0, 1, 0], [0, 0, 0]]),
      ('dilate([[0, 0, 0], [0, 1, 0], [0, 0, 0]])', [[1, 1, 1], [1, 1, 1], [1, 1, 1]]),
      ('opening([[0, 0, 0, 0, 0], [0, 1, 0, 0, 0], [0, 0, 0, 0, 0]])', [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0]]),
      ('sum(map(sum, opening([[1] * 5 for _ in range(5)])))', 25)],
         '''
def _apply(img, f):
    H, W = len(img), len(img[0])
    return [[f([img[y + a][x + b] if 0 <= y + a < H and 0 <= x + b < W else 0
               for a in (-1, 0, 1) for b in (-1, 0, 1)]) for x in range(W)] for y in range(H)]


def erode(img):
    return _apply(img, min)


def dilate(img):
    return _apply(img, max)


def opening(img):
    return dilate(erode(img))
''', 'Collect the 9 values under the element (0 outside), then take min for erosion and max for dilation.',
         '<p>The last test shows why opening keeps big shapes: erosion leaves the inner 3 × 3 core of the 5 × 5 square, and dilation grows that core back to all 25 pixels. The lonely pixel in the third test has no core, so it is gone for good.</p>')
K.assign('blobs', 'h', 'Count blobs with 4 or 8 neighbours',
         '<p>Write <code>count_blobs(img, conn)</code> for a mask of 0s and 1s. <code>conn</code> is 4 or 8. Return the number of connected components of 1s.</p>',
         '''
def count_blobs(img, conn):
    # your code here
    pass
''', [('count_blobs([[1, 0], [0, 1]], 4)', 2), ('count_blobs([[1, 0], [0, 1]], 8)', 1), ('count_blobs([[1, 1, 0, 1], [0, 0, 0, 1], [1, 0, 1, 1]], 4)', 3), ('count_blobs([[0, 0], [0, 0]], 8)', 0)],
         '''
def count_blobs(img, conn):
    H, W = len(img), len(img[0])
    nb = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if conn == 8:
        nb += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    seen = set()
    count = 0
    for y in range(H):
        for x in range(W):
            if img[y][x] and (y, x) not in seen:
                count += 1
                stack = [(y, x)]
                seen.add((y, x))
                while stack:
                    a, b = stack.pop()
                    for dy, dx in nb:
                        n = (a + dy, b + dx)
                        if 0 <= n[0] < H and 0 <= n[1] < W and img[n[0]][n[1]] and n not in seen:
                            seen.add(n)
                            stack.append(n)
    return count
''', 'Each time you meet an unvisited 1, add one to the count and flood fill from it.',
         '<p>The first two tests are the whole story of connectivity in two pixels: two diagonal neighbours are two blobs or one, depending on your rule.</p>')
K.assign('classify', 'e', 'Coin or not',
         '<p>Write <code>circularity(area, perimeter)</code> returning 4π·area ÷ perimeter² rounded to 3 decimals, and <code>is_coin(area, perimeter)</code> returning True when the circularity is at least 0.8 and the area is between 500 and 20,000 (both included).</p>',
         '''
from math import pi


def circularity(area, perimeter):
    # your code here
    pass


def is_coin(area, perimeter):
    # your code here
    pass
''', [('circularity(100, 40)', 0.785), ('is_coin(3000, 200)', True), ('is_coin(1200, 140)', False), ('is_coin(100, 36)', False)],
         '''
from math import pi


def circularity(area, perimeter):
    return round(4 * pi * area / perimeter ** 2, 3)


def is_coin(area, perimeter):
    return circularity(area, perimeter) >= 0.8 and 500 <= area <= 20000
''', 'Work out the circularity first, then check both conditions.',
         '<p>The last test is round enough (0.97) but far too small, a speck of dust. Real counters always combine a shape rule with a size rule.</p>')

# ---------------------------------------------------------------- summary
K.must('Thresholding', 'Global T, THRESH_BINARY or _INV. Adaptive: T = local mean (or Gaussian mean) − C over an odd blockSize, for uneven light.')
K.must('Otsu', 'Maximise σB² = ω0 ω1 (μ0 − μ1)² over all T, equal to minimising the within class spread. cv2.threshold(..., THRESH_BINARY + THRESH_OTSU) returns the chosen T. Two classes only.')
K.must('Morphology', 'Erosion = min under the element, dilation = max. Opening (erode, dilate) removes specks, closing (dilate, erode) fills holes, gradient = dilate − erode.')
K.must('Components', '4 or 8 connectivity. Flood fill or two pass labelling. connectedComponentsWithStats returns n including the background label 0, stats [x, y, w, h, area] and centroids.')
K.must('Shape measures', 'contourArea, arcLength, boundingRect, extent A ÷ wh, solidity A ÷ hull area, approxPolyDP corners. Circularity 4πA ÷ P²: circle 1, square 0.785.')
K.must('Pipelines', 'Threshold, clean, label, measure. Coins, document scanning, cell counting, OMR sheets. Touching objects need erosion or watershed.')

T = K.topic(
    slug='binary-images-shapes', topic='binary-shapes', step=(2, 'Images as numbers', 'cv-image-basics', 'How pictures are stored, coloured, compressed, measured and cleaned before any recognition happens.', 'School and college'),
    title='Binary images: thresholds, morphology, blobs and shapes', short='Thresholds, morphology and shapes', badge='2.5', minutes=55, added='2026-12-24',
    lead='Turn grey pictures into clean black and white masks with global, Otsu and adaptive thresholds, repair them with erosion, dilation, opening and closing, count the blobs with connected components, and describe each one by area, perimeter, box and circularity.',
    desc="Global and adaptive thresholding, Otsu's method with the between class variance, structuring elements, erosion, dilation, opening, closing and gradient, 4 and 8 connectivity, flood fill and two pass labelling, contours, area, perimeter, extent, solidity and circularity, and pipelines for coins, documents, cells and OMR sheets.",
    summary='Thresholding and Otsu, morphology, connected components, contours and shape measures, with real counting pipelines.',
    keywords=['threshold', 'Otsu', 'adaptive threshold', 'binary image', 'mask', 'morphology', 'erosion', 'dilation', 'opening', 'closing', 'connected components', 'contours', 'circularity', 'coin counting', 'document scanner'],
    recap='<p>A threshold splits pixels into object and background, and Otsu chooses it by maximising the between class variance. Morphology cleans the mask: opening removes specks, closing fills holes. Connected components turn the mask into numbered blobs, and contours give each blob an area, perimeter, box and circularity, enough to count coins or cells with no training data at all.</p>')
