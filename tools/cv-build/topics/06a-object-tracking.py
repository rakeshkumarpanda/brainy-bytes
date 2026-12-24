# Chapter 4.2: multi object tracking. Tracking by detection, IoU matching, the Kalman filter (1D first),
# Hungarian assignment, SORT, DeepSORT, ByteTrack, OC-SORT, ID switches and the MOTA, IDF1 and HOTA metrics.
# Sources: Bewley et al. 2016 (SORT), Wojke et al. 2017 (DeepSORT), Zhang et al. arXiv 2110.06864 (ByteTrack),
# Cao et al. 2022 (OC-SORT), Luiten et al. 2020 (HOTA), docs.ultralytics.com/modes/track (checked December 2026),
# en.wikipedia.org/wiki/Hawk-Eye.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('kalman1d', r'''
# A 1D Kalman filter for a ball that moves about 2 units per frame
R = float(input("Measurement noise R (try 4, then 0.5, then 20): "))
Q = 0.5                       # process noise: how much the motion can surprise us
v = 2.0                       # speed we expect, units per frame

x, P = 0.0, 4.0               # first guess and its variance
measurements = [2.6, 5.4, 6.1, None, 10.8, 12.9]   # None = the ball was hidden

for t, z in enumerate(measurements, start=1):
    x_pred = x + v            # predict: move forward
    P_pred = P + Q            # predict: get less sure
    if z is None:
        x, P = x_pred, P_pred # nothing to correct with
        print(f"frame {t}: hidden, x = {x:.2f}, P = {P:.2f}")
        continue
    K = P_pred / (P_pred + R) # gain: how much to trust z
    x = x_pred + K * (z - x_pred)
    P = (1 - K) * P_pred
    print(f"frame {t}: z = {z}, K = {K:.3f}, x = {x:.2f}, P = {P:.2f}")
''', stdin='4\n')

K.code('match', r'''
# Greedy matching against the best total (what the Hungarian method finds)
from itertools import permutations

cost = [[0.10, 0.20, 0.90],   # rows: tracks T1 T2 T3
        [0.15, 0.90, 0.90],   # columns: boxes A B C
        [0.90, 0.90, 0.30]]   # cost = 1 - IoU
n = len(cost)

# greedy: always take the cheapest pair that is still free
pairs = sorted((cost[i][j], i, j) for i in range(n) for j in range(n))
used_r, used_c, greedy = set(), set(), []
for c, i, j in pairs:
    if i not in used_r and j not in used_c:
        used_r.add(i)
        used_c.add(j)
        greedy.append((i, j))
g_total = sum(cost[i][j] for i, j in greedy)
print("greedy:", greedy, "total", round(g_total, 2))

# best total: try every one to one pairing (fine for 3, Hungarian is O(n^3))
best = min(permutations(range(n)), key=lambda p: sum(cost[i][p[i]] for i in range(n)))
b_total = sum(cost[i][best[i]] for i in range(n))
print("best:  ", list(enumerate(best)), "total", round(b_total, 2))
''')

K.code('mota', r'''
# Count errors frame by frame, then MOTA and IDF1
# each frame: (number of true people, misses FN, false boxes FP, ID switches)
frames = [(3, 0, 0, 0), (3, 1, 0, 0), (3, 0, 1, 1), (3, 0, 0, 0), (2, 0, 1, 0)]

gt = sum(f[0] for f in frames)
fn = sum(f[1] for f in frames)
fp = sum(f[2] for f in frames)
ids = sum(f[3] for f in frames)
mota = 1 - (fn + fp + ids) / gt
print("GT", gt, "FN", fn, "FP", fp, "IDSW", ids)
print("MOTA =", round(mota, 3))

# IDF1 needs identity level counts
idtp = int(input("Identity true positives IDTP (try 11): "))
idfp, idfn = 3, 3
idf1 = 2 * idtp / (2 * idtp + idfp + idfn)
print("IDF1 =", round(idf1, 3))
''', stdin='11\n')

L_TRACK = r'''
# Track people in a video and count who crosses a line (Ultralytics, checked December 2026)
import cv2
from ultralytics import YOLO

model = YOLO("yolo26n.pt")                 # one model object per video stream
cap = cv2.VideoCapture("street.mp4")       # or 0 for your webcam
LINE_Y = 400                               # a horizontal counting line in pixels
last_y, counted = {}, set()

while cap.isOpened():
    ok, frame = cap.read()
    if not ok:
        break
    # persist=True keeps the tracks alive from one call to the next
    r = model.track(frame, persist=True, tracker="bytetrack.yaml", classes=[0])[0]
    if r.boxes.is_track:                   # ids can be missing on an empty frame
        for tid, (x1, y1, x2, y2) in zip(r.boxes.id.int().tolist(), r.boxes.xyxy.tolist()):
            cy = (y1 + y2) / 2             # centre of the box
            if tid in last_y and last_y[tid] < LINE_Y <= cy:
                counted.add(tid)           # moved from above the line to below it
            last_y[tid] = cy
    cv2.line(frame, (0, LINE_Y), (frame.shape[1], LINE_Y), (0, 255, 255), 2)
    cv2.putText(frame, f"count {len(counted)}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
    cv2.imshow("tracking", r.plot())
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break
cap.release()
cv2.destroyAllWindows()
'''

L_HUNG = r'''
# The Hungarian method from SciPy: the same answer as the brute force program above
import numpy as np
from scipy.optimize import linear_sum_assignment

cost = np.array([[0.10, 0.20, 0.90],
                 [0.15, 0.90, 0.90],
                 [0.90, 0.90, 0.30]])
rows, cols = linear_sum_assignment(cost)   # minimises the total cost
print(list(zip(rows, cols)), cost[rows, cols].sum())   # [(0, 1), (1, 0), (2, 2)] 0.65
'''

K.lesson('trackbydet', 'What tracking adds: the same ID in every frame', f'''
<p>A detector looks at one photo and says there are three people here. A video is just many photos in a row, maybe 30 every second. If you run the detector on each frame you get boxes, but the boxes do not know each other. Frame 41 has three boxes and frame 42 has three boxes. Which box in frame 42 is the girl in the red shirt from frame 41? Answering that question, again and again, is <b>multi object tracking</b>. The answer is written as an <b>ID</b>: a number that should stay with the same person or car for as long as they are in view.</p>
<p>Think of a teacher taking the register while children run around the playground. She does not learn new faces every second. She remembers where each child was a moment ago, guesses where they ran, and ticks them off by name. A tracker does exactly the same three things: remember, guess, match.</p>
<h3>Tracking by detection</h3>
<p>Almost every tracker used in industry today follows one recipe called <b>tracking by detection</b>. Step 1, run a detector (such as YOLO) on the new frame. Step 2, for every track you already have, predict where its box should be now. Step 3, match the predicted boxes to the new boxes. Step 4, update the matched tracks, start new tracks for boxes nobody claimed, and slowly forget tracks that found no box. Then the next frame arrives and you go round again.</p>
{fx('IoU, the usual matching score', 'IoU(<i>A</i>, <i>B</i>) = ' + frac('area of overlap', 'area of union') + ', &nbsp; cost = 1 − IoU', 'A track box and a new box that overlap a lot are probably the same object. A match is only allowed above a minimum IoU, for example 0.3.', key=True)}
{viz('trkiou')}
<p>Play the animation with slow and fast movement. When people move only a little between frames, their old box and new box overlap well and the IDs stay right. When someone moves fast, the overlap drops below the threshold. The tracker then thinks the old person vanished and a new person appeared. The person gets a new number. This mistake is called an <b>ID switch</b>, and reducing ID switches is the main goal of every idea in this chapter. Tick the predict box and the problem goes away, because the track box is moved forward before the comparison. That forward guess is the job of the Kalman filter in the next lesson.</p>
{table(['Use', 'What is tracked', 'Why IDs matter'], [
    ['Cricket ball tracking for LBW reviews', 'One ball, across many cameras', 'The path must be one smooth curve to predict where it would have gone'],
    ['Traffic counting at a junction', 'Cars, bikes, buses', 'A car must be counted once, even if it stops at the red light for 90 frames'],
    ['Shop footfall', 'People entering and leaving', 'Counting a person who walks in and out twice must not count four people'],
    ['Sports analysis', 'Players and the ball', 'Distance run and heat maps belong to one player'],
    ['Self driving cars', 'Pedestrians, cyclists, cars', 'Speed and direction need the same object over time']])}
{scene('Hawk-Eye in cricket', '<p>When a bowler appeals for LBW and the batter asks for a review, the TV shows a ball path and a prediction of whether it would have hit the stumps. That is a tracker at work. Hawk-Eye uses several high speed cameras around the ground, and the position of the ball in each frame comes from comparing at least two cameras at the same instant. The positions from frame after frame are joined into one 3D path. It was first shown on TV on 21 May 2001, during the England and Pakistan Test at Lord\'s, and it has been part of cricket\'s Decision Review System since 2009. Tracking one small, fast ball is hard, so the system leans heavily on a motion model: the ball follows physics, so the next position can be predicted before it is measured. That is the same predict then correct loop you will build in the next lesson.</p>')}
{note('Tracking does not replace detection. If the detector misses a person for many frames, no tracker can invent them forever. Good tracking starts with a good detector.', 'warn')}
''', kw=['tracking', 'multi object tracking', 'MOT', 'track ID', 'tracking by detection', 'IoU matching', 'ID switch', 'Hawk-Eye', 'DRS', 'traffic counting', 'footfall'])

K.lesson('kalman', 'The Kalman filter, one line at a time', f'''
<p>The <b>Kalman filter</b> sounds scary, but the idea is something you do every day. You are waiting for a friend who said the bus comes in 10 minutes. You also get a text from the bus app saying 6 minutes. You do not pick one and ignore the other. You blend them, and you trust whichever is usually more reliable. The Kalman filter is that blend, written as maths, done again at every frame.</p>
<h3>The 1D version first</h3>
<p>Imagine a ball rolling along a straight line. We keep two numbers: our best guess of its position <i>x</i>, and how unsure we are, the variance <i>P</i>. Big <i>P</i> means very unsure. Each frame has two steps.</p>
{fxs(
    fx('Predict', '<i>x</i>⁻ = <i>x</i> + <i>v</i>, &nbsp; <i>P</i>⁻ = <i>P</i> + <i>Q</i>', 'Move the guess forward by the speed <i>v</i>. Time makes us less sure, so add the process noise <i>Q</i>.', key=True),
    fx('Kalman gain', '<i>K</i> = ' + frac('<i>P</i>⁻', '<i>P</i>⁻ + <i>R</i>'), '<i>R</i> is the measurement noise of the camera. <i>K</i> is always between 0 and 1.', key=True),
    fx('Update', '<i>x</i> = <i>x</i>⁻ + <i>K</i> (<i>z</i> − <i>x</i>⁻), &nbsp; <i>P</i> = (1 − <i>K</i>) <i>P</i>⁻', '<i>z</i> is the measurement. Move the guess part of the way toward it, and become more sure.', key=True))}
{steps('One frame by hand', [
    'Start: <i>x</i> = 10, <i>P</i> = 4. The ball moves <i>v</i> = 2 per frame and <i>Q</i> = 1.',
    'Predict: <i>x</i>⁻ = 10 + 2 = 12 and <i>P</i>⁻ = 4 + 1 = 5.',
    'The camera says <i>z</i> = 13 and its noise is <i>R</i> = 5. Gain: <i>K</i> = 5 ÷ (5 + 5) = 0.5.',
    'Update: <i>x</i> = 12 + 0.5 × (13 − 12) = 12.5 and <i>P</i> = (1 − 0.5) × 5 = 2.5.',
    'We now trust our answer more than either the guess or the camera alone. The variance fell from 5 to 2.5.'])}
{viz('kalman1d')}
<p>Look at what <i>K</i> does. If the camera is very noisy (big <i>R</i>), <i>K</i> is small and we mostly keep our prediction. If our prediction is shaky (big <i>P</i>⁻), <i>K</i> is near 1 and we mostly take the measurement. When the ball is hidden behind something, there is no <i>z</i>, so we skip the update. We keep predicting and <i>P</i> keeps growing. That growing band is the tracker saying I think it is around here, but I am less and less sure.</p>
{code('kalman1d')}
<h3>From 1D to boxes</h3>
<p>A real tracker does the same thing with more numbers at once. SORT keeps seven numbers for every box: the centre (<i>u</i>, <i>v</i>), the area <i>s</i>, the aspect ratio <i>r</i>, and the speeds of <i>u</i>, <i>v</i> and <i>s</i>. The aspect ratio is assumed to stay fixed. The single numbers <i>P</i>, <i>Q</i> and <i>R</i> become matrices, and the division in <i>K</i> becomes a matrix inverse, but every step means what it meant in 1D.</p>
{fxs(
    fx('Predict (matrix form)', '<b>x</b>⁻ = <b>F</b> <b>x</b>, &nbsp; <b>P</b>⁻ = <b>F</b> <b>P</b> <b>F</b><sup>T</sup> + <b>Q</b>', '<b>F</b> is the motion model, for example position plus speed.'),
    fx('Update (matrix form)', '<b>K</b> = <b>P</b>⁻<b>H</b><sup>T</sup>(<b>H</b><b>P</b>⁻<b>H</b><sup>T</sup> + <b>R</b>)<sup>−1</sup>', '<b>H</b> picks out the parts we can measure, here the box but not its speed.'))}
{deep('why the gain is optimal', '<p>If the guess and the measurement both have Gaussian errors with variances <i>P</i>⁻ and <i>R</i>, the best blend (lowest expected squared error) weights each one by the other\'s variance: <i>x</i> = (<i>R</i> <i>x</i>⁻ + <i>P</i>⁻ <i>z</i>) ÷ (<i>P</i>⁻ + <i>R</i>). Rearranging gives exactly <i>x</i>⁻ + <i>K</i>(<i>z</i> − <i>x</i>⁻) with <i>K</i> = <i>P</i>⁻ ÷ (<i>P</i>⁻ + <i>R</i>). The new variance is <i>P</i>⁻<i>R</i> ÷ (<i>P</i>⁻ + <i>R</i>), which is smaller than both. The Kalman filter (1960) is the best linear estimator when the motion is linear, and the extended and unscented variants handle curved motion such as a ball that swings in the air.</p>')}
''', kw=['Kalman filter', 'predict', 'update', 'Kalman gain', 'variance', 'process noise', 'measurement noise', 'state vector', 'occlusion', 'SORT state'])

K.lesson('hungarian', 'Who goes with whom: greedy and Hungarian matching', f'''
<p>After the predict step we have a table. Each row is a track, each column is a new box, and each cell is a cost, usually 1 − IoU. Now we must pair them up. Each track may take at most one box and each box may go to at most one track. This puzzle is called the <b>assignment problem</b>.</p>
<h3>The quick way: greedy</h3>
<p>The simplest method takes the cheapest pair in the whole table, crosses out its row and column, and repeats. It is fast and often good enough. But it can paint itself into a corner. In the default table of the animation, greedy grabs the 0.10 pair first. That leaves track 2 with only expensive choices, and the total ends at 1.30. A wiser plan gives up the 0.10 pair and reaches a total of 0.65.</p>
{viz('trkassign')}
<h3>The best total: the Hungarian method</h3>
<p>The <b>Hungarian method</b> (Harold Kuhn, 1955, building on the work of two Hungarian mathematicians) always finds the pairing with the lowest total cost. It works by subtracting the smallest number from each row and each column until a full set of zeros can be picked, one per row and one per column. You do not need to do it by hand. In Python it is one call, <code>scipy.optimize.linear_sum_assignment</code>. For <i>n</i> tracks it takes about <i>n</i>³ steps. Checking every possible pairing instead would take <i>n</i>! steps, which is already 3.6 million for 10 tracks.</p>
{code('match')}
{fxs(
    fx('Assignment problem', 'minimise Σ<sub><i>i</i></sub> <i>C</i>[<i>i</i>, π(<i>i</i>)]', 'π gives each track <i>i</i> one box. Pairs whose IoU is below the minimum are blocked after the solve.', key=True),
    fx('Count of pairings', '<i>n</i>! = <i>n</i> × (<i>n</i> − 1) × ... × 1', '3! = 6, 5! = 120, 10! = 3,628,800. This is why brute force is only for tiny tables.'))}
{local('The Hungarian method with SciPy', L_HUNG, 'python', 'Install with pip install scipy numpy. It returns the row and column of every chosen pair.')}
<h3>Gating and unequal tables</h3>
<p>Real tables are rarely square. Five tracks and seven new boxes is normal. The solver still works: it pairs as many as it can and leaves the rest. After the solve, every pair whose IoU is below the minimum is thrown out, even if the solver picked it. This check is called <b>gating</b>. Leftover boxes become new tracks. Leftover tracks are marked as lost. A lost track is kept for a while (for example 30 frames) in case its object comes back from behind a bus. After that it is deleted.</p>
{note('In the exam, if you are asked why SORT uses the Hungarian method and not greedy, say that the Hungarian method minimises the total cost over all tracks at once, so one track cannot steal a box that another track needs more.', 'exam')}
{deep('cost is not only IoU', '<p>IoU fails when boxes do not overlap at all, which happens with fast objects or low frame rates. Other costs are the distance between box centres, the Mahalanobis distance from the Kalman filter (distance measured in units of the predicted uncertainty), appearance distance between embeddings, or a weighted mix. Newer trackers also use GIoU or a height based IoU for crowded scenes. Whatever the cost, the assignment step stays the same.</p>')}
''', kw=['assignment problem', 'Hungarian method', 'Kuhn', 'greedy matching', 'linear_sum_assignment', 'cost matrix', 'gating', 'lost track', 'Mahalanobis distance'])

K.lesson('trackers', 'SORT, DeepSORT, ByteTrack and OC-SORT', f'''
<p>Now you know all the pieces: a detector, a Kalman filter, a cost table and the Hungarian method. Put them together and you have <b>SORT</b> (Simple Online and Realtime Tracking, Bewley and colleagues, 2016). Online means it only uses the past and the present frame, never the future, so it can run live on a camera. The famous trackers after SORT each fix one weakness. Learn them as a story.</p>
{table(['Tracker', 'Year', 'The one new idea', 'What it fixes'], [
    ['SORT', '2016', 'Kalman filter plus Hungarian matching on IoU', 'Simple and very fast'],
    ['DeepSORT', '2017', 'Adds an appearance vector of 128 numbers from a small CNN, and matches recent tracks first', 'People who cross paths swap IDs less often'],
    ['ByteTrack', '2021', 'Keeps low score boxes and matches them in a second round', 'Partly hidden people are not lost'],
    ['OC-SORT', '2022', 'Corrects the Kalman filter using the real boxes seen before and after a gap', 'Long occlusions and non linear motion'],
    ['BoT-SORT', '2022', 'Adds camera motion compensation and re-identification on top of ByteTrack', 'Moving or shaking cameras']])}
<h3>DeepSORT: remember what people look like</h3>
<p>Two children in different coloured shirts walk past each other. Their boxes overlap, and IoU alone may swap them. DeepSORT gives each box an <b>appearance embedding</b>, a short list of numbers made by a network trained so that the same person in two photos gives nearly the same list. The cost now mixes motion (how far from the predicted box) and appearance (how different the embeddings are). Red shirt stays red shirt.</p>
<h3>ByteTrack: do not throw away weak boxes</h3>
<p>Most trackers first delete detections with low confidence, say below 0.6. But a person walking behind a pillar is exactly the person whose score drops to 0.3. Deleting the box deletes them. ByteTrack (Zhang and colleagues) keeps every box above a small floor and matches in two rounds. Round 1 matches the high score boxes to the tracks. Round 2 matches the low score boxes to the tracks that are still unmatched. Low boxes that match nothing are thrown away and can never start a track, so shadows and noise stay out. The paper reports 80.3 MOTA, 77.3 IDF1 and 63.1 HOTA on the MOT17 test set at 30 frames per second on one V100 GPU.</p>
{viz('bytetrack')}
<h3>OC-SORT: trust the real boxes after a gap</h3>
<p>During a long occlusion the Kalman filter predicts alone for many frames, and its errors pile up. When the person reappears, the filter state is far off. OC-SORT (Cao and colleagues) looks back at the last real box before the gap and the first real box after it, and re-runs the filter along that line. It also uses the direction of motion in the cost. The idea is to centre the filter on observations, not on its own guesses.</p>
{note('Ultralytics ships ready tracker settings. As of December 2026 the docs list ultralytics-tracker.yaml (the default), botsort.yaml, bytetrack.yaml, ocsort.yaml, deepocsort.yaml, fasttrack.yaml and tracktrack.yaml. You pass one with tracker=.', 'tip')}
{deep('point trackers and transformer trackers', '<p>Tracking by detection follows whole boxes. Research also tracks single points (TAP, CoTracker) for animation and robotics, and some models such as MOTR treat tracks as queries inside a DETR style transformer, so detection and association are learned together. In 2026 these are strong on benchmarks, but the simple detector plus Kalman plus Hungarian recipe still runs most cameras in shops and on roads, because it is fast, needs no video training data and is easy to debug.</p>')}
''', kw=['SORT', 'DeepSORT', 'ByteTrack', 'OC-SORT', 'BoT-SORT', 'appearance embedding', 're-identification', 'low score boxes', 'two round association', 'online tracking', 'occlusion'])

K.lesson('metrics', 'ID switches and the scores: MOTA, IDF1 and HOTA', f'''
<p>How do you know if a tracker is good? You need a video where people have labelled every object in every frame with its true ID, called the <b>ground truth</b>. The MOT17 and MOT20 benchmarks of crowded streets are the most famous. Then you count mistakes. There are three kinds that matter on a single frame, and one that only appears over time.</p>
{table(['Mistake', 'Short name', 'Example'], [
    ['A real person has no box', 'FN (false negative, a miss)', 'A child hidden by a parent is not boxed'],
    ['A box with no real person', 'FP (false positive)', 'A poster of a face gets a box'],
    ['A person\'s ID changes', 'IDSW (ID switch)', 'ID 7 becomes ID 12 after walking past a pillar']])}
{fxs(
    fx('MOTA', 'MOTA = 1 − ' + frac('Σ (FN + FP + IDSW)', 'Σ GT'), 'GT is the number of true objects summed over all frames. MOTA can even go below 0 if there are more mistakes than objects.', key=True),
    fx('IDF1', 'IDF1 = ' + frac('2 IDTP', '2 IDTP + IDFP + IDFN'), 'Counts how many boxes carry the right identity over the whole video. Like the F1 score, but for IDs.', key=True),
    fx('HOTA', 'HOTA = ' + sqrt('DetA × AssA'), 'DetA scores detection, AssA scores association. HOTA balances the two, and is averaged over many IoU thresholds.', key=True))}
{steps('MOTA by hand', [
    'Five frames with 3, 3, 3, 3 and 2 true people. Σ GT = 14.',
    'The tracker misses 1 person in total (FN = 1), draws 2 false boxes (FP = 2), and makes 1 ID switch.',
    'MOTA = 1 − (1 + 2 + 1) ÷ 14 = 1 − 4 ÷ 14 ≈ 0.714.',
    'Notice that one ID switch costs as much as one missed box. MOTA is dominated by detection, because there are usually many more FN and FP than ID switches.'])}
{code('mota')}
<h3>Why three scores?</h3>
<p>MOTA mostly measures detection. A tracker can have a high MOTA and still swap IDs badly, which ruins a footfall count. IDF1 looks at identity over the whole video, so it punishes a person who spends half the time under the wrong number. HOTA (Higher Order Tracking Accuracy, Luiten and colleagues, 2020) was designed to be fair to both: it scores detection and association separately and takes their geometric mean. Papers now report all three. For a shop counting visitors, look at IDF1 and HOTA first. For a car that must avoid every pedestrian, look at misses first.</p>
{ladder(
    '<p>A tracker gives each person a number and keeps it the same in every frame. It guesses where each person will move, then matches the guesses to new boxes. A good tracker rarely mixes up the numbers.</p>',
    '<p>Tracking by detection: detect, predict each track with a Kalman filter, match with the Hungarian method on 1 − IoU, then update, create and delete tracks. Measure with MOTA = 1 − (FN + FP + IDSW) ÷ GT and IDF1.</p>',
    '<p>SORT uses a 7 number constant velocity state. DeepSORT adds Mahalanobis gating and a cosine appearance distance with a matching cascade. ByteTrack does two round association by score. OC-SORT re-updates the filter from observations after an occlusion. HOTA = √(DetA × AssA), averaged over IoU thresholds from 0.05 to 0.95.</p>',
    '<p>Open problems: long term re-identification across cameras, tracking in dance and sport where everyone looks alike (the DanceTrack and SportsMOT benchmarks), joint detection and tracking with query based transformers, and point level tracking for any pixel. Metrics research asks which errors users really care about, since MOTA and IDF1 can rank the same trackers in opposite orders.</p>')}
''', kw=['MOTA', 'IDF1', 'HOTA', 'DetA', 'AssA', 'ID switch', 'false negative', 'false positive', 'ground truth', 'MOT17', 'MOT20', 'benchmark'])

K.lesson('practice', 'Track on your own computer: counting cars and people', f'''
<p>Time to run a real tracker. You will use Ultralytics, which wraps a YOLO detector and the tracker settings from the last lesson behind one function call, <code>model.track</code>. Everything below runs on a normal laptop CPU, just more slowly than on a GPU.</p>
{setup('a tracking project', [
    ('Python', 'Install Python 3.12 or newer from python.org. Check with <code>python --version</code>.'),
    ('A clean folder', 'Make a virtual environment: <code>python -m venv cvtrack</code>, then activate it (<code>cvtrack\\Scripts\\activate</code> on Windows, <code>source cvtrack/bin/activate</code> on Mac and Linux).'),
    ('Libraries', '<code>pip install ultralytics opencv-python scipy</code>. Ultralytics installs PyTorch for you.'),
    ('A video', 'Record 20 seconds of a street or a corridor on your phone and copy it in as <code>street.mp4</code>. Ask before you film people, and do not film children.'),
    ('Colab instead', 'In Google Colab run <code>!pip install ultralytics</code>, upload the video, and use <code>cv2_imshow</code> or save frames instead of <code>cv2.imshow</code>.')])}
{local('Count people crossing a line', L_TRACK, 'python', 'The first run downloads the small yolo26n.pt detector. classes=[0] keeps only people. Change it to [2, 3, 5, 7] for cars, motorbikes, buses and trucks in the COCO classes.')}
<p>The counting rule is simple. For each track ID, remember where its box centre was last frame. If it was above the line then and is below the line now, add the ID to a set. A set can hold each ID only once, so a person who wobbles on the line is not counted twice. This is why IDs matter: with an ID switch, one person can become two IDs and be counted twice.</p>
{lab('make your tracker fail, then fix it', '<p>1. Run the script with <code>tracker="bytetrack.yaml"</code> and write down the count. 2. Copy the file bytetrack.yaml from the ultralytics/cfg/trackers folder on GitHub, set <code>track_buffer</code> to 1 and run again. People who pass behind a pole now get new IDs, and the count goes up. 3. Set it back to 30. 4. Try <code>botsort.yaml</code> and compare. 5. Film yourself walking fast past the camera at a low frame rate and see the ID switches appear.</p>')}
<h3>Real projects and their traps</h3>
<p><b>Traffic counting.</b> City cameras count vehicles per lane to time the signals. Put the counting line where vehicles are seen clearly and do not stop, never right at the stop line where queues form. <b>Shop footfall.</b> A camera above the door counts people in and out with two lines, which also gives the direction. Staff walking in and out all day should be filtered out, for example with a separate zone. <b>Sports.</b> Players look alike in the same kit, so appearance features help less and motion helps more. That is why sports benchmarks are hard.</p>
{note('Tracking people is personal data in many countries. Keep only the counts you need, do not store faces, blur or drop the video once counted, and put up a clear notice where the camera is. The trackers above never need to know who a person is, only that box 7 is the same box 7.', 'warn')}
{deep('speed budget of a tracker', '<p>The tracker part (Kalman plus Hungarian) costs very little next to the detector. At 30 frames per second you have 33 ms per frame. If detection takes 25 ms on your device, the tracker has 8 ms left, which is plenty for 50 objects. For appearance trackers such as DeepSORT, each person crop also passes through a re-ID network, so the cost grows with the number of people. On a crowded platform that can be the slowest part.</p>')}
''', kw=['Ultralytics', 'model.track', 'persist', 'bytetrack.yaml', 'botsort.yaml', 'line crossing', 'counting', 'track_buffer', 'privacy', 'footfall', 'traffic camera'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does a tracker add on top of a detector?', ['Better box shapes', 'An ID that stays with the same object across frames', 'More classes', 'Colour correction'], 1,
       'Think about frame 41 and frame 42.', 'A detector works on one frame. A tracker links boxes over time and gives each object a lasting ID.')
K.quiz('e', 'In tracking by detection, what happens first in every new frame?', ['The Hungarian method', 'The detector finds boxes in the frame', 'Tracks are deleted', 'The video is saved'], 1,
       'You cannot match boxes you do not have.', 'Detect, predict, match, update. The detector gives the boxes that the tracker then links.')
K.quiz('e', 'What is an ID switch?', ['Two cameras swap', 'The same real object gets a different track ID', 'A box changes colour', 'The detector changes class'], 1,
       'The number should stay the same.', 'An ID switch is when one object\'s ID changes, for example after it walks behind a pillar.')
K.quiz('m', 'In the 1D Kalman filter, what does a large measurement noise R do to the gain K?', ['Makes K close to 1', 'Makes K small, so the filter trusts its prediction more', 'Has no effect', 'Makes K negative'], 1,
       'K = P⁻ ÷ (P⁻ + R).', 'A big R makes the denominator big, so K is small and the measurement moves the estimate only a little.')
K.quiz('m', 'During an occlusion there is no measurement. What does the Kalman filter do?', ['Stops', 'Keeps predicting, and the variance P keeps growing', 'Sets P to 0', 'Deletes the track at once'], 1,
       'Predict happens even without a measurement.', 'Without an update, only the predict step runs: x moves on and P grows by Q each frame.')
K.quiz('m', 'Why can greedy matching be worse than the Hungarian method?', ['Greedy is slower', 'Greedy takes the cheapest pair first and may force other tracks into expensive pairs', 'Greedy cannot use IoU', 'Greedy needs a GPU'], 1,
       'Think of the 0.10 pair in the animation.', 'Greedy never goes back. The Hungarian method minimises the total cost over all pairs at once.')
K.quiz('m', 'What does ByteTrack do with low confidence boxes?', ['Deletes them', 'Matches them to still unmatched tracks in a second round, but never starts new tracks from them', 'Starts new tracks from them', 'Raises their score'], 1,
       'Two rounds of matching.', 'Round 1 uses high score boxes. Round 2 tries the low boxes on the leftover tracks, which rescues partly hidden objects.')
K.quiz('h', 'What does DeepSORT add to SORT?', ['A bigger detector', 'An appearance embedding for each box, used in the matching cost', 'A second camera', 'A transformer decoder'], 1,
       'Red shirt stays red shirt.', 'DeepSORT adds a re-identification network that turns each crop into a vector, so similar looking boxes are matched.')
K.quiz('h', 'A tracker has very few misses and false boxes but swaps IDs often. Which score shows the problem most clearly?', ['MOTA', 'IDF1', 'Frame rate', 'Box mAP'], 1,
       'Which score is about identity over the whole video?', 'MOTA is dominated by FN and FP. IDF1 measures how long each object keeps the right identity.')
K.quiz('h', 'HOTA is defined as', ['DetA + AssA', 'The geometric mean √(DetA × AssA), averaged over IoU thresholds', 'MOTA × IDF1', '1 − IDSW'], 1,
       'It balances detection and association.', 'HOTA multiplies a detection score and an association score under a square root, so both must be good.')
K.quiz('x', 'What is the main idea of OC-SORT?', ['Use two detectors', 'After an occlusion, re-run the filter along the real boxes before and after the gap, instead of trusting its own long guess', 'Drop the Kalman filter', 'Use only appearance'], 1,
       'Observation centric.', 'OC-SORT corrects the error that piles up while the Kalman filter predicts alone, using the observations at both ends of the gap.')
K.quiz('x', 'Why does SORT treat the aspect ratio of a box as constant in its state?', ['To save memory only', 'A walking person or a car keeps roughly the same shape, so modelling its change adds noise without helping', 'Because IoU ignores shape', 'Because Kalman filters cannot use ratios'], 1,
       'Which of the 7 numbers has no speed?', 'SORT models speed for centre and area, but not for the aspect ratio, which changes little for most objects.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A track was at x = 10 with speed 2 per frame. What is the predicted position x⁻?', '12', 'x⁻ = x + v.',
       ['x = 10, v = 2.', 'Predict means move forward by one frame of speed.', eq('x⁻ = 10 + 2 = 12')], check=12)
K.calc('e', 'P = 4 and Q = 1. What is the predicted variance P⁻?', '5', 'P⁻ = P + Q.',
       ['P = 4.', 'Q = 1 is added because time makes us less sure.', eq('P⁻ = 4 + 1 = 5')], check=5)
K.calc('e', 'P⁻ = 5 and R = 5. What is the Kalman gain K?', '0.5', 'K = P⁻ ÷ (P⁻ + R).',
       ['P⁻ + R = 10.', 'K = 5 ÷ 10.', eq('K = 0.5'), 'Equal trust in the guess and the camera gives a gain of one half.'], check=0.5)
K.calc('m', 'x⁻ = 12, K = 0.5 and the measurement is z = 13. What is the updated x?', '12.5', 'x = x⁻ + K(z − x⁻).',
       ['z − x⁻ = 13 − 12 = 1.', 'K × 1 = 0.5.', eq('x = 12 + 0.5 = 12.5')], check=12.5)
K.calc('m', 'P⁻ = 5 and K = 0.5. What is the updated variance P?', '2.5', 'P = (1 − K) P⁻.',
       ['1 − K = 0.5.', '0.5 × 5.', eq('P = 2.5'), 'The variance halved, so the filter is now more sure.'], check=2.5)
K.calc('m', 'P⁻ = 2 and the camera is very noisy, R = 18. What is K?', '0.1', 'Same formula.',
       ['P⁻ + R = 20.', 'K = 2 ÷ 20.', eq('K = 0.1'), 'The filter moves only 10% of the way toward the measurement.'], check=0.1)
K.calc('m', 'A track box and a new box are both 40 × 80. They overlap in a 30 × 80 region. What is the IoU? Give two decimals.', '0.60', 'IoU = overlap ÷ (A + B − overlap).',
       ['Each area: 40 × 80 = 3,200. Overlap: 30 × 80 = 2,400.', 'Union: 3,200 + 3,200 − 2,400 = 4,000.', eq('IoU = 2,400 ÷ 4,000 = 0.60')], check=0.6, tol=0.005)
K.calc('h', 'How many one to one pairings are there between 5 tracks and 5 boxes?', '120', 'n!.',
       ['The first track has 5 choices, the next 4, then 3, 2 and 1.', '5 × 4 × 3 × 2 × 1.', eq('5! = 120')], check=120)
K.calc('h', 'Five frames have 3, 3, 3, 3 and 2 true people. The tracker has FN = 1, FP = 2 and IDSW = 1 in total. What is MOTA? Give three decimals.', '0.714', 'MOTA = 1 − (FN + FP + IDSW) ÷ GT.',
       ['GT = 3 + 3 + 3 + 3 + 2 = 14.', 'Errors: 1 + 2 + 1 = 4.', eq('MOTA = 1 − 4 ÷ 14 ≈ 0.714')], check=1 - 4 / 14, tol=0.0006)
K.calc('h', 'IDTP = 11, IDFP = 3 and IDFN = 3. What is IDF1? Give three decimals.', '0.786', 'IDF1 = 2 IDTP ÷ (2 IDTP + IDFP + IDFN).',
       ['2 × 11 = 22.', 'Denominator: 22 + 3 + 3 = 28.', eq('IDF1 = 22 ÷ 28 ≈ 0.786')], check=22 / 28, tol=0.0006)
K.calc('h', 'DetA = 0.64 and AssA = 0.49. What is HOTA?', '0.56', 'HOTA = √(DetA × AssA).',
       ['0.64 × 0.49 = 0.3136.', 'Square root of 0.3136.', eq('HOTA = 0.56')], check=0.56, tol=1e-6)
K.calc('x', 'A video runs at 30 frames per second. A person is hidden for 1.5 seconds. What is the smallest track buffer (in frames) that keeps their track alive?', '45', 'Frames = seconds × frames per second.',
       ['1.5 s × 30 frames per second.', 'The track must survive every missed frame.', eq('1.5 × 30 = 45 frames'), 'A buffer of 30 frames would delete the track and cause an ID switch.'], check=45)

# ---------------------------------------------------------------- assignments
K.assign('kalman_step', 'e', 'One step of a 1D Kalman filter',
         '<p>Write <code>kalman_step(x, P, v, Q, R, z)</code> that does one predict and one update and returns <code>(x, P)</code>, both rounded to 3 decimals. If <code>z</code> is <code>None</code>, only predict.</p>',
         '''
def kalman_step(x, P, v, Q, R, z):
    # your code here
    pass
''', [('kalman_step(10, 4, 2, 1, 5, 13)', (12.5, 2.5)), ('kalman_step(0, 1, 1, 0, 1, None)', (1, 1)), ('kalman_step(0, 2, 0, 0, 18, 10)', (1.0, 1.8))],
         '''
def kalman_step(x, P, v, Q, R, z):
    xp, Pp = x + v, P + Q
    if z is None:
        return (round(xp, 3), round(Pp, 3))
    K = Pp / (Pp + R)
    return (round(xp + K * (z - xp), 3), round((1 - K) * Pp, 3))
''', 'Predict first: x + v and P + Q. Then the gain, then the update.',
         '<p>The second test is an occlusion: the estimate moves on and the variance does not shrink. The third shows a tiny gain of 0.1 when the camera is very noisy.</p>')
K.assign('greedy_match', 'm', 'Greedy IoU matching with a threshold',
         '<p>Write <code>greedy_match(tracks, boxes, thr)</code>. Both are lists of boxes <code>(x1, y1, x2, y2)</code>. Compute the IoU of every pair, then repeatedly take the pair with the highest IoU whose track and box are both still free, but only if its IoU is at least <code>thr</code>. Return a sorted list of <code>(track_index, box_index)</code>.</p>',
         '''
def greedy_match(tracks, boxes, thr):
    # your code here
    pass
''', [('greedy_match([(0, 0, 10, 10), (20, 0, 30, 10)], [(21, 0, 31, 10), (1, 0, 11, 10)], 0.3)', [(0, 1), (1, 0)]),
      ('greedy_match([(0, 0, 10, 10)], [(50, 50, 60, 60)], 0.3)', []),
      ('greedy_match([(0, 0, 10, 10)], [(0, 0, 10, 10), (1, 1, 11, 11)], 0.3)', [(0, 0)])],
         '''
def greedy_match(tracks, boxes, thr):
    def iou(a, b):
        w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        inter = w * h
        return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)
    pairs = sorted(((iou(t, b), i, j) for i, t in enumerate(tracks) for j, b in enumerate(boxes)), reverse=True)
    used_t, used_b, out = set(), set(), []
    for v, i, j in pairs:
        if v >= thr and i not in used_t and j not in used_b:
            used_t.add(i)
            used_b.add(j)
            out.append((i, j))
    return sorted(out)
''', 'Make a list of (iou, i, j), sort it from high to low, and walk through it.',
         '<p>The last test has two boxes on one track. Only the better one is taken, and the other would start a new track.</p>')
K.assign('mota', 'e', 'Compute MOTA',
         '<p>Write <code>mota(frames)</code>. Each frame is a tuple <code>(gt, fn, fp, idsw)</code>. Return 1 − (ΣFN + ΣFP + ΣIDSW) ÷ ΣGT rounded to 3 decimals.</p>',
         '''
def mota(frames):
    # your code here
    pass
''', [('mota([(3, 0, 0, 0), (3, 1, 0, 0), (3, 0, 1, 1), (3, 0, 0, 0), (2, 0, 1, 0)])', 0.714), ('mota([(2, 0, 0, 0)])', 1.0), ('mota([(1, 1, 2, 0)])', -2.0)],
         '''
def mota(frames):
    gt = sum(f[0] for f in frames)
    err = sum(f[1] + f[2] + f[3] for f in frames)
    return round(1 - err / gt, 3)
''', 'Add up each column, then use the formula once.',
         '<p>The last test shows that MOTA can go below zero when there are more errors than real objects. It is not a percentage of anything.</p>')
K.assign('best_assign', 'h', 'The lowest total cost assignment',
         '<p>Write <code>best_assign(cost)</code> for a square cost table of up to 6 rows. Return <code>(total, pairing)</code> where <code>pairing</code> is a list whose item <code>i</code> is the column given to row <code>i</code>, and total is rounded to 2 decimals. Try every permutation.</p>',
         '''
def best_assign(cost):
    # your code here
    pass
''', [('best_assign([[0.10, 0.20, 0.90], [0.15, 0.90, 0.90], [0.90, 0.90, 0.30]])', (0.65, [1, 0, 2])), ('best_assign([[1, 2], [2, 1]])', (2, [0, 1])), ('best_assign([[5]])', (5, [0]))],
         '''
from itertools import permutations

def best_assign(cost):
    n = len(cost)
    best = min(permutations(range(n)), key=lambda p: sum(cost[i][p[i]] for i in range(n)))
    return (round(sum(cost[i][best[i]] for i in range(n)), 2), list(best))
''', 'itertools.permutations(range(n)) gives every way to give each row a different column.',
         '<p>This brute force solver gives the same answer as the Hungarian method, but takes n! steps. Use SciPy\'s linear_sum_assignment for real tables.</p>')

K.must('Tracking by detection', 'Detect every frame, predict each track, match predicted boxes to new boxes with cost 1 − IoU, then update, create and delete tracks. The goal is a stable ID per object.')
K.must('Kalman filter in 1D', 'Predict x⁻ = x + v, P⁻ = P + Q. Gain K = P⁻ ÷ (P⁻ + R). Update x = x⁻ + K(z − x⁻), P = (1 − K)P⁻. With no measurement, only predict.')
K.must('Assignment', 'Greedy takes the cheapest pair first. The Hungarian method minimises the total cost (about n³ steps, scipy linear_sum_assignment). Gate out pairs below the minimum IoU.')
K.must('The tracker family', 'SORT = Kalman + Hungarian on IoU. DeepSORT adds appearance embeddings. ByteTrack matches low score boxes in a second round. OC-SORT fixes the filter after occlusions.')
K.must('Metrics', 'MOTA = 1 − (FN + FP + IDSW) ÷ GT, IDF1 = 2IDTP ÷ (2IDTP + IDFP + IDFN), HOTA = √(DetA × AssA). IDF1 and HOTA care most about identity.')

T = K.topic(
    slug='object-tracking', topic='tracking', step=(4, 'Motion and video', 'cv-motion', 'Adding time: how pixels move between frames, how motion is described, and how actions were recognised before and after deep learning.', 'College'),
    title='Object tracking: Kalman, Hungarian, SORT and ByteTrack', short='Object tracking', badge='4.2', minutes=55, added='2026-12-24',
    lead='Give every car, ball and shopper an ID that stays the same from frame to frame. Build a 1D Kalman filter by hand, match boxes with greedy and Hungarian methods, see why ByteTrack keeps weak boxes, and score a tracker with MOTA, IDF1 and HOTA.',
    desc='Tracking by detection, IoU matching, the Kalman filter in 1D and matrix form, the Hungarian method, SORT, DeepSORT, ByteTrack, OC-SORT, ID switches, MOTA, IDF1, HOTA and a line crossing counter with Ultralytics.',
    summary='Tracking by detection, Kalman predict and update, Hungarian assignment, SORT to OC-SORT, and the MOTA, IDF1 and HOTA metrics.',
    keywords=['object tracking', 'multi object tracking', 'Kalman filter', 'Hungarian method', 'SORT', 'DeepSORT', 'ByteTrack', 'OC-SORT', 'ID switch', 'MOTA', 'IDF1', 'HOTA', 'Ultralytics track'],
    recap='<p>A tracker remembers, guesses and matches. The Kalman filter guesses where each object moved and blends that guess with the new box. The Hungarian method pairs tracks and boxes at the lowest total cost. SORT, DeepSORT, ByteTrack and OC-SORT each fix one way that IDs get lost, and MOTA, IDF1 and HOTA count how often that still happens.</p>')
