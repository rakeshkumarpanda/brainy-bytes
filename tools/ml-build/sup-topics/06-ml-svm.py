# Supervised 2.4: support vector machines. Checked against Cortes and Vapnik, Support-Vector Networks (Machine
# Learning, 1995), Hastie, Tibshirani and Friedman, The Elements of Statistical Learning chapter 12, Bishop, Pattern
# Recognition and Machine Learning chapter 7, Stanford CS229 lecture notes on SVMs (Andrew Ng), Shalev-Shwartz and
# others, Pegasos (ICML 2007), Platt, Sequential Minimal Optimization (1998), and the scikit-learn 1.8 user guide section 1.4.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items
from mlkit import link

chapter('ml-svm')
K = Kit()

K.code('margin_by_hand', r'''
import numpy as np
from sklearn.svm import SVC

X = np.array([[1, 1], [2, 1], [1, 2], [4, 4], [5, 4], [4, 5]])
y = np.array([0, 0, 0, 1, 1, 1])
model = SVC(kernel="linear", C=1000).fit(X, y)
w = model.coef_[0]
b = model.intercept_[0]
print("w =", np.round(w, 3).tolist(), " b =", round(float(b), 3))
print("support vectors:", model.support_vectors_.tolist())
print("margin width 2 / |w| =", round(float(2 / np.linalg.norm(w)), 3))
for point in X:
    print(point.tolist(), " w.x + b =", round(float(w @ point + b), 3))
''')

K.code('hinge_loss', r'''
w = [1.0, 1.0]
b = -5.0
points = [([1, 1], -1), ([2, 2], -1), ([2, 3], -1), ([3, 3], 1), ([4, 4], 1), ([2, 2], 1)]
total = 0.0
for x, label in points:
    score = w[0] * x[0] + w[1] * x[1] + b
    loss = max(0.0, 1 - label * score)
    total = total + loss
    print("x", x, " label", str(label).rjust(2), " score", str(score).rjust(4), " hinge loss", loss)
print("total hinge loss:", total)
''')

K.code('c_tradeoff', r'''
import numpy as np
from sklearn.datasets import make_blobs
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC

X, y = make_blobs(n_samples=300, centers=2, cluster_std=2.2, random_state=4)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.4, random_state=0)
for C in [0.001, 0.01, 0.1, 1, 100]:
    model = SVC(kernel="linear", C=C).fit(X_train, y_train)
    width = 2 / np.linalg.norm(model.coef_[0])
    print("C", str(C).rjust(5), " margin", str(round(float(width), 2)).rjust(5), " support vectors", str(len(model.support_)).rjust(3),
          " train", round(model.score(X_train, y_train), 3), " test", round(model.score(X_test, y_test), 3))
''')

K.code('kernel_trick', r'''
import numpy as np
from sklearn.datasets import make_circles
from sklearn.model_selection import cross_val_score
from sklearn.svm import SVC

X, y = make_circles(n_samples=300, noise=0.1, factor=0.4, random_state=0)
for kernel in ["linear", "poly", "rbf"]:
    model = SVC(kernel=kernel, degree=2)
    print(kernel.ljust(6), "accuracy", round(cross_val_score(model, X, y, cv=5).mean(), 3))

# the same idea by hand: add the feature x1^2 + x2^2, then a straight line works
X_lifted = np.column_stack([X, X[:, 0] ** 2 + X[:, 1] ** 2])
print("linear on lifted data", round(cross_val_score(SVC(kernel="linear"), X_lifted, y, cv=5).mean(), 3))
''')

K.code('gamma_effect', r'''
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC

X, y = make_moons(n_samples=300, noise=0.3, random_state=1)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.4, random_state=0)
for gamma in [0.01, 0.1, 1, 10, 100]:
    model = SVC(kernel="rbf", C=1, gamma=gamma).fit(X_train, y_train)
    print("gamma", str(gamma).rjust(5), " train", round(model.score(X_train, y_train), 3),
          " test", round(model.score(X_test, y_test), 3), " support vectors", len(model.support_))
''')

K.code('scaling_matters', r'''
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
print("feature maximums go from", round(float(X.max(axis=0).min()), 3), "to", round(float(X.max(axis=0).max()), 1))
raw = cross_val_score(SVC(kernel="rbf"), X, y, cv=5).mean()
scaled = cross_val_score(make_pipeline(StandardScaler(), SVC(kernel="rbf")), X, y, cv=5).mean()
print("without scaling:", round(raw, 3))
print("with StandardScaler:", round(scaled, 3))
''')

K.code('grid_search', r'''
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
pipe = make_pipeline(StandardScaler(), SVC(kernel="rbf"))
grid = {"svc__C": [0.1, 1, 10, 100], "svc__gamma": [0.001, 0.01, 0.1, 1]}
search = GridSearchCV(pipe, grid, cv=5).fit(X_train, y_train)
print("best settings:", search.best_params_)
print("cross validated accuracy:", round(search.best_score_, 3))
print("test accuracy:", round(search.score(X_test, y_test), 3))
''')

K.code('pegasos', r'''
import numpy as np

rng = np.random.default_rng(0)
X = np.vstack([rng.normal([1, 1], 0.6, (40, 2)), rng.normal([3, 3], 0.6, (40, 2))])
y = np.array([-1] * 40 + [1] * 40)

w = np.zeros(2)
b = 0.0
lam = 0.01
for epoch in range(1, 31):
    lr = 0.1 / epoch
    for i in rng.permutation(len(X)):
        if y[i] * (X[i] @ w + b) < 1:          # inside the margin or wrong: push
            w = w - lr * (lam * w - y[i] * X[i])
            b = b + lr * y[i]
        else:                                  # safely outside: only shrink w
            w = w - lr * lam * w
    if epoch in (1, 10, 30):
        hinge = np.maximum(0, 1 - y * (X @ w + b)).mean()
        acc = np.mean(np.sign(X @ w + b) == y)
        print("epoch", str(epoch).rjust(2), " mean hinge loss", round(float(hinge), 3), " accuracy", round(float(acc), 3))
print("w =", np.round(w, 3).tolist(), " b =", round(float(b), 3))
''', long=True)

K.code('svr_tube', r'''
import numpy as np
from sklearn.svm import SVR

rng = np.random.default_rng(0)
x = np.sort(rng.uniform(0, 6, 60)).reshape(-1, 1)
y = np.sin(x).ravel() + rng.normal(0, 0.1, 60)
for eps in [0.01, 0.1, 0.3]:
    model = SVR(kernel="rbf", C=10, epsilon=eps).fit(x, y)
    err = np.abs(model.predict(x) - y).mean()
    print("epsilon", str(eps).ljust(4), " support vectors", str(len(model.support_)).rjust(2), " mean error", round(float(err), 3))
''')

K.lesson('idea', 'The widest street', f'''
<h3>The path between two flower beds</h3>
<p>A gardener has tulips on the left and roses on the right and wants to lay a path in between. There is enough room, and a hundred paths would be possible. One runs just past the tulips. In summer you will step on them. One runs just past the roses. You will catch your sleeve on them. The best one runs right down the middle, as wide as possible, so that there is air on both sides.</p>
<p>If he now moves a rose bush right at the back of the bed, this does not affect the path at all. Only the few plants right at the edge decide where it runs. They hold it, as tent pegs hold a tent.</p>
<p>This is the support vector machine, SVM for short. It looks for the line between two groups that has the widest empty strip around it. The strip is called the margin. And the few points at its edge are the support vectors.</p>
<p>Why as wide as possible? Because the next tulip is not going to grow exactly where the others are. If there is air, a few centimetres to the left do not do any harm. A line that only just passes is right today and wrong tomorrow.</p>
{viz('mlsvm')}
<p>First the animation shows that many lines would do. Then it looks for the widest strip. Afterwards replace the points with a set in which one more A is far away on the outside, <code>0 0 A</code>. The strip does not move a millimetre. Then move one B closer, <code>3 3 B</code>. Now everything changes. And finally put a B in the middle of the As, <code>1.5 1.5 B</code>. No straight line can do it any more, and we need a new idea.</p>
{wwh('A <b>support vector machine</b> (SVM) is a classifier that draws the boundary with the <b>widest margin</b>: the widest empty street between the two classes. The training points on the edges of the street are the <b>support vectors</b>.',
     'When many lines separate the training data, logistic regression and the perceptron just pick one of them. The SVM picks the one that stays furthest from both classes, which tends to classify new points better. Only a few points decide the boundary, so the model is compact, and with kernels it can draw curved boundaries too.',
     'Write the boundary as w&middot;x + b = 0 and scale w so the street edges are w&middot;x + b = +1 and &minus;1. The width of the street is then 2 / |w|. Training finds the smallest |w| for which every point is on the correct side of its edge.')}
{run('margin_by_hand')}
<p>Six points, and three of them are support vectors. Their numbers are exactly minus 1, minus 1 and plus 1. They are standing right on the edge of the path. The other three are at 1.4, a bit further back. You could take them away, and nothing would change.</p>
<p>The path is 3.536 wide. Check it: from the edge between (2, 1) and (1, 2) to the point (4, 4) you go diagonally from (1.5, 1.5) to (4, 4). That is 2.5 to the right and 2.5 up, together 3.536. Correct.</p>
{note('Three of the six points have w&middot;x + b equal to exactly +1 or &minus;1: those are the support vectors. The other three are further away (&plusmn;1.4) and could move freely without changing the line.', 'tip')}
{fxs(fx('Decision rule', 'ŷ = sign(w&middot;x + b)', 'Which side of the line the point is on.', key=True),
     fx('Margin width', 'width = 2 / |w|', 'A smaller |w| means a wider street.', key=True))}
{scene('a road between two villages', '<p>Engineers must build a straight road between two villages and want it as wide as possible without knocking down any house. The houses closest to the road on each side fix where its edges go. Houses further back do not matter at all. Those closest houses are the support vectors.</p>')}
{src('Cortes and Vapnik (1995), Hastie, Tibshirani and Friedman, The Elements of Statistical Learning chapter 12, Bishop, Pattern Recognition and Machine Learning chapter 7, the Stanford CS229 SVM notes, Pegasos (2007), Platt (1998), and the scikit-learn 1.8 user guide section 1.4.')}
''', kw=['support vector machine', 'SVM', 'maximum margin', 'margin width', 'support vectors', 'hyperplane', 'linear classifier'])

K.lesson('soft', 'Soft margin, hinge loss and C', f'''
<h3>The bush that is growing in the wrong place</h3>
<p>In a real garden things are never that tidy. One rose is growing in the middle of the tulips, the wind brought the seed. If the gardener insists on a path that no plant touches, then there is none. Or he builds one that winds around this single bush in a ridiculous way.</p>
<p>And one more thing speaks against the winding path. Nobody knows whether this rose will still be there next year. Perhaps somebody simply wrote the wrong label on it. A path that was bent for one bush stays bent, even if the bush turns out to have been a tulip all the time.</p>
<p>A sensible gardener says: &ldquo;This one bush may stand on the path. It annoys me, but it&rsquo;s not worth it to ruin the whole path for it.&rdquo;</p>
<p>That is what is called a soft margin. Points may stand inside the strip or even on the wrong side. But each one costs something, and the further in, the more. This cost is called hinge loss.</p>
{wwh('Real data overlaps, so no street is perfectly empty. The <b>soft margin</b> SVM lets some points sit inside the street or on the wrong side, and charges each one a <b>hinge loss</b>. The setting <b>C</b> says how much each violation costs.',
     'Without the soft margin, one mislabelled point could make the problem impossible or force a tiny street. C lets you trade a wide, simple street (small C) against getting more training points right (large C), the same bias and variance trade off as in regularisation.',
     'The hinge loss of a point is max(0, 1 &minus; y(w&middot;x + b)): zero when the point is on its side beyond the edge, growing linearly once it enters the street. Training minimises &frac12;|w|<sup>2</sup> + C &times; (sum of hinge losses).')}
{run('hinge_loss')}
<p>Go through the six lines. A point that is clearly on the right side costs 0. The point (2, 3) lies exactly on the middle line, score 0. It costs 1. The last one is a B in the middle of the As. Its score is minus 1, and it costs 2.</p>
<p>Compare this with the forecaster who has to pay. In the log loss everybody always pays something, even those who are far out on the right side. Here not. Whoever is far enough away does not count at all any more. That is why only a few points remain at the end that decide everything.</p>
{run('c_tradeoff')}
<p>It is worth comparing the third and the fourth line. (2, 3) lies on the wrong side of comfort and pays 1. (3, 3) lies only one step further, on the edge of its own side, and pays nothing at all. So the loss does not only ask &ldquo;right or wrong&rdquo;. It asks &ldquo;right, and with enough room&rdquo;. A pupil who gets the answer right but has obviously guessed would get half the points here.</p>
<p>And how strict is one? The number <code>C</code> decides that. With a small <code>C</code> a point on the path costs little. The path becomes wide, 8.73, and 162 points are standing on it or at its edge. With a large <code>C</code> everything is expensive, the path becomes narrow, 3.43, and there are still 83. Here it hardly makes any difference to the test, from 74.2 to 76.7. The groups overlap so much that no straight line can do better.</p>
{note('As C grows the street shrinks from 8.73 to 3.43 and the number of support vectors drops from 162 to 83, because fewer points are allowed inside the street. Test accuracy improves a little and then stops changing. Small C means strong regularisation. Note that C works the opposite way to the ridge penalty &lambda;: C is roughly 1 / &lambda;.', 'exam')}
{fx('Soft margin objective', 'min<sub>w,b</sub> &frac12;|w|<sup>2</sup> + C &Sigma;<sub>i</sub> max(0, 1 &minus; y<sub>i</sub>(w&middot;x<sub>i</sub> + b))', 'Wide street plus a hinge penalty for every violation.', key=True)}
''', kw=['soft margin', 'hinge loss', 'C parameter', 'slack variables', 'regularisation', 'margin violation'])

K.lesson('kernel', 'Kernels: curved boundaries', f'''
<h3>Lift it up and look at it from the side</h3>
<p>On a table there are red and white beans. The red ones are in the middle, the white ones around them in a ring. You are to separate them with one straight cut. Not possible.</p>
<p>Now you hit the table top from below. The beans in the middle fly up high, the ones outside only a little. For a moment the red ones are at the top and the white ones at the bottom. At exactly this moment you slide a sheet of paper in between, quite flat and quite straight. Separated.</p>
<p>That is the kernel trick. One does not bend the knife. One lifts the points into an additional direction in which a straight cut is enough. Looked at from above again, the cut is then a circle.</p>
{viz('mlkernel')}
<p>In the animation the A points are lying in the middle of a line and the B points on both sides. There is no point at which one could cut. Then every point is lifted, as high as its square. The middle ones stay at the bottom, the outer ones fly up. A horizontal line, and it is done. Then type in only positive numbers for B, and you see that sometimes the whole effort is not necessary.</p>
{wwh('A <b>kernel</b> is a function K(x, z) that measures how similar two points are. Swapping the plain dot product for a kernel lets the SVM draw curved boundaries, as if it had added many new features, without ever building them.',
     'Many datasets, like a ring of one class around another, cannot be split by any straight line. Adding features such as x<sup>2</sup> makes them separable, but building thousands of such features by hand is slow. The kernel trick gets the same result at the cost of computing K for pairs of points.',
     'The SVM solution only uses the data through dot products x<sub>i</sub>&middot;x<sub>j</sub>. Replace each one with K(x<sub>i</sub>, x<sub>j</sub>). In scikit-learn, choose SVC(kernel="rbf"), "poly" or "linear".')}
{run('kernel_trick')}
<p>Two rings. Straight line: 55.7 per cent, as good as guessing. With the squares: 100 per cent. The last line does it by hand: one additional column, the distance from the centre squared, and even the straight method gets 100 per cent.</p>
<p>So where is the trick, if one can also do it by hand? The trick is that the kernel does not actually build these new columns. For some kernels there would be infinitely many of them. It only calculates for two points how similar they would be up there. And the path needs nothing more than that. It is as if you wanted to know how far apart two mountain huts are without climbing up to them.</p>
{note('The linear SVM is no better than guessing on the two rings (0.557). The degree 2 polynomial kernel scores 1.0 because (x&middot;z)<sup>2</sup> contains the features x<sub>1</sub><sup>2</sup> and x<sub>2</sub><sup>2</sup>, which is exactly what describes a circle. Adding x<sub>1</sub><sup>2</sup> + x<sub>2</sub><sup>2</sup> by hand and using a linear SVM also scores 1.0.', 'tip')}
{table(['Kernel', 'K(x, z)', 'Boundary', 'Settings'], [
    ['Linear', 'x&middot;z', 'Straight line or flat plane', 'C'],
    ['Polynomial', '(&gamma; x&middot;z + r)<sup>d</sup>', 'Curves of degree d', 'C, degree d, &gamma;, r (coef0)'],
    ['RBF (Gaussian)', 'exp(&minus;&gamma;|x &minus; z|<sup>2</sup>)', 'Any smooth shape', 'C, &gamma;'],
    ['Sigmoid', 'tanh(&gamma; x&middot;z + r)', 'Like a small neural network, not always valid', 'C, &gamma;, r']])}
''', kw=['kernel trick', 'RBF kernel', 'polynomial kernel', 'feature map', 'nonlinear SVM', 'Gram matrix'])

K.lesson('tune', 'Tuning C and gamma, and scaling', f'''
<h3>A street lamp on every point</h3>
<p>With the kernel that is used most, the one called RBF, you can imagine that there is a lamp on every support vector. Red lamps for one class, blue ones for the other. At every point of the plane you ask: is there more red light here or more blue?</p>
<p><code>gamma</code> says how far a lamp shines. With a small gamma every lamp lights up the whole square, and everything flows into each other. With a large one each only lights up its own feet. Then around every red point there is a small red spot, and in between there is darkness.</p>
{wwh('An RBF SVM has two knobs. <b>C</b> controls how hard it tries to get every training point right. <b>&gamma;</b> (gamma) controls how far the influence of one training point reaches: large &gamma; means a short reach and a wiggly boundary.',
     'With bad settings the same model ranges from badly underfitting to badly overfitting. SVMs also measure distances, so a feature in thousands drowns a feature in fractions unless you scale them first.',
     'Always put a StandardScaler in a pipeline before the SVM. Then search C and &gamma; on a log scale (0.001, 0.01, 0.1, 1, 10, 100) with cross validation, using GridSearchCV.')}
{run('gamma_effect')}
<p>Read the last column too. 132 support vectors, then 91, then 67, and then it goes up again to 170. The best model is also the one with the fewest support vectors. That is not always so, but it is a good sign when it happens. A border that can be described with few points is usually a border that really exists.</p>
<p>With gamma 1 the test is at its best, 91.7 per cent. With 100 the training is at 98.3 and the test at 77.5. Every point has its own small spot of light, and the model has learned the places by heart. It is the same story as in the chapter on overfitting, only with lamps.</p>
{note('Small &gamma; (0.01) gives a nearly straight boundary. &gamma; = 1 is best here (test 0.917). At &gamma; = 100 every point gets its own little bubble: training accuracy 0.983 but test only 0.775, classic overfitting, and the number of support vectors jumps to 170.', 'tip')}
{run('scaling_matters')}
<p>Since everything depends on distances here, the old rule applies. Scale first. 91.2 without and 97.4 with it. One line.</p>
{run('grid_search')}
<p>There are now two screws, <code>C</code> and <code>gamma</code>, and they pull at each other. So one tries out a grid, four times four combinations. Here <code>C = 100</code> with <code>gamma = 0.001</code> wins with 98.8 per cent in the cross validation. On the test data it is then 95.8. This is not a contradiction. The 98.8 is the best of sixteen, and the best of sixteen always has a little luck in it. That is why the test data stays in the cupboard until the end.</p>
{note('Scaling alone lifts accuracy from 0.912 to 0.974. The grid search picks C = 100 with &gamma; = 0.001: a wide reach with a high penalty. Both knobs interact, so search them together, never one at a time.', 'exam')}
''', kw=['gamma', 'C', 'RBF SVM tuning', 'GridSearchCV', 'feature scaling', 'StandardScaler', 'overfitting'])

K.lesson('train', 'How an SVM is trained', f'''
<h3>Pushing the fence with your foot</h3>
<p>How does one find the widest path? One could solve a complicated system of equations, and the great libraries do so. But there is also a way that a child can understand.</p>
<p>Put a fence up anywhere. Then go from point to point. If the point is on the correct side with enough room, do nothing. If it is too close or on the wrong side, give the fence a little push in the right direction. After a few rounds hardly anything moves any more.</p>
{wwh('The SVM objective is <b>convex</b>, so it has one best answer and no bad local minima. Libraries solve it either in the <b>dual</b> form (libsvm, used by SVC) or directly in the <b>primal</b> form with gradient style methods (liblinear, SGD, Pegasos).',
     'Knowing how training works explains the practical rules: SVC gets slow beyond tens of thousands of rows because the dual works with every pair of points, while LinearSVC and SGDClassifier scale to millions of rows but only draw straight boundaries.',
     'Pegasos, below, is stochastic subgradient descent on the soft margin objective: for each point inside the street, step w towards y x, and always shrink w a little. That is all a linear SVM needs.')}
{run('pegasos')}
<p>Twenty lines. After one round 97.5 per cent are already right. After thirty the hinge loss is at 0.086. The accuracy has not changed any more in this time. But the path has become better, the same mistakes with more air on both sides.</p>
<p>Look at the two weights, 0.86 and 0.874. Practically the same. The two groups lie diagonally to each other, and so both directions count about the same.</p>
{note('Twenty lines of NumPy reach 97.5% accuracy, and the mean hinge loss falls from 0.257 to 0.086 over 30 passes. The learned w = (0.86, 0.87) points from class &minus;1 towards class +1, as expected.', 'tip')}
{deep('The dual problem and SMO', '<p>With Lagrange multipliers &alpha;<sub>i</sub> &ge; 0 the soft margin problem becomes: maximise &Sigma;&alpha;<sub>i</sub> &minus; &frac12;&Sigma;<sub>i,j</sub> &alpha;<sub>i</sub>&alpha;<sub>j</sub>y<sub>i</sub>y<sub>j</sub> x<sub>i</sub>&middot;x<sub>j</sub> subject to 0 &le; &alpha;<sub>i</sub> &le; C and &Sigma;&alpha;<sub>i</sub>y<sub>i</sub> = 0. Then w = &Sigma;&alpha;<sub>i</sub>y<sub>i</sub>x<sub>i</sub>. Only support vectors have &alpha;<sub>i</sub> &gt; 0, and the data appears only through dot products, which is why the kernel trick works. Platt’s SMO algorithm (1998) solves the dual by updating two &alpha; values at a time, each update in closed form. libsvm, behind scikit-learn’s SVC, uses an improved SMO, and its time grows between n<sup>2</sup> and n<sup>3</sup> in the number of rows.</p>')}
''', kw=['convex optimisation', 'dual problem', 'Lagrange multipliers', 'SMO', 'Pegasos', 'subgradient descent', 'LinearSVC', 'libsvm'])

K.lesson('svr', 'Support vector regression', f'''
<h3>A tube instead of a line</h3>
<p>The delivery service says: &ldquo;We&rsquo;ll come at 2 o&rsquo;clock, give or take a quarter of an hour.&rdquo; If the van arrives at 2:10, nobody complains. If it comes at 2:40, somebody rings up. The small deviations are free. Only what goes beyond them costs something.</p>
<p>If one applies this idea to the prediction of numbers, one gets support vector regression. Around the curve there is a tube with a certain width, epsilon. Whatever is inside is good enough and costs nothing.</p>
{wwh('<b>Support vector regression</b> (SVR) predicts numbers. It fits a tube of half width &epsilon; (epsilon) around the curve and ignores every error smaller than &epsilon;. Only points on or outside the tube become support vectors.',
     'Ignoring small errors makes SVR robust to noise and gives a compact model. With an RBF kernel it fits smooth curves.',
     'The loss is max(0, |y &minus; f(x)| &minus; &epsilon;), the epsilon insensitive loss. A bigger &epsilon; means a wider tube, fewer support vectors and a rougher fit.')}
{run('svr_tube')}
<p>With a very narrow tube, 0.01, nearly everything is outside. 57 of the 60 points become support vectors, the model has practically remembered all of them. With 0.3 it is only 5. Five points describe the entire wave, and the mean error only rises from 0.077 to 0.12. That is a remarkable summary.</p>
{note('With &epsilon; = 0.01 nearly every point (57 of 60) is a support vector. With &epsilon; = 0.3 only 5 are, and the mean error rises from 0.077 to 0.12. Pick &epsilon; close to the noise level you are willing to ignore.', 'tip')}
{fx('Epsilon insensitive loss', 'L = max(0, |y &minus; f(x)| &minus; &epsilon;)', 'Errors inside the tube cost nothing.', key=True)}
''', kw=['SVR', 'support vector regression', 'epsilon tube', 'epsilon insensitive loss', 'regression with kernels'])

K.lesson('versus', 'SVMs compared', f'''
<h3>A champion in retirement</h3>
{versus('Three linear and nonlinear classifiers side by side', ['', 'SVM', 'Logistic regression', 'KNN'], [
    ['Loss', 'Hinge (zero beyond the margin)', 'Log loss (never exactly zero)', 'None'],
    ['Which points matter', 'Only support vectors', 'All points, a little each', 'The k nearest at prediction time'],
    ['Probabilities', 'Not built in (Platt scaling adds them)', 'Built in and well calibrated', 'Share of votes'],
    ['Curved boundaries', 'Kernels', 'Only with added features', 'Naturally'],
    ['Large data (millions of rows)', 'Only the linear version', 'Yes', 'Slow at prediction'],
    ['Needs scaling', 'Yes', 'Yes with a penalty', 'Yes']],
    'an RBF SVM is a strong choice for small and medium tabular data. For very large data use a linear model or gradient boosting.')}
<p>For about fifteen years, until roughly 2010, the SVM was the best that there was for many tasks. Handwritten postcodes, faces, texts, proteins. Then came the deep networks, and with tables the boosted trees. Today one meets it less often.</p>
<p>Why did the others overtake it? With pictures, somebody had to think beforehand about what goes into the table, edges, corners, histograms of colours. The SVM only drew the border. The deep networks learned both at the same time, the description and the border. And with a million examples the SVM would still have been calculating on Christmas Eve, while the network was long since finished.</p>
<p>But it has not gone. With a few hundred or a few thousand examples and many columns it is still very strong, for example in medicine, where every example is a human being. And its ideas live on everywhere. The margin, the kernel, the thought that a few examples are enough.</p>
<p>Where one should not use it: with a million rows. For the version with the kernel the effort grows roughly with the square of the number of rows. Ten times as much data, a hundred times as long.</p>
{note('SVC(probability=True) fits an extra logistic curve to the SVM scores with internal cross validation (Platt scaling). It is slower and its probabilities can disagree with predict. Use decision_function for ranking.', 'exam')}
''', kw=['SVM vs logistic regression', 'SVM vs KNN', 'hinge vs log loss', 'Platt scaling', 'decision_function'])

K.lesson('maths', 'The maths, all in one place', f'''
<h3>Everything on one card</h3>
{fxs(fx('Hard margin primal', 'min &frac12;|w|<sup>2</sup> subject to y<sub>i</sub>(w&middot;x<sub>i</sub> + b) &ge; 1', 'Widest street with every point outside it.', key=True),
     fx('Soft margin primal', 'min &frac12;|w|<sup>2</sup> + C&Sigma;&xi;<sub>i</sub>, y<sub>i</sub>(w&middot;x<sub>i</sub> + b) &ge; 1 &minus; &xi;<sub>i</sub>, &xi;<sub>i</sub> &ge; 0', 'Slack &xi; is the hinge loss.', key=True),
     fx('Dual', 'max &Sigma;&alpha;<sub>i</sub> &minus; &frac12;&Sigma;&alpha;<sub>i</sub>&alpha;<sub>j</sub>y<sub>i</sub>y<sub>j</sub>K(x<sub>i</sub>, x<sub>j</sub>), 0 &le; &alpha;<sub>i</sub> &le; C, &Sigma;&alpha;<sub>i</sub>y<sub>i</sub> = 0', 'Only dot products appear.'),
     fx('Kernel prediction', 'f(x) = &Sigma;<sub>i&isin;SV</sub> &alpha;<sub>i</sub>y<sub>i</sub>K(x<sub>i</sub>, x) + b', 'A weighted vote of the support vectors.', key=True),
     fx('RBF kernel', 'K(x, z) = exp(&minus;&gamma;|x &minus; z|<sup>2</sup>)', '1 for identical points, near 0 for far ones.', key=True))}
{steps('Worked example: why the width is 2 / |w|', [
    'Take a point x<sub>+</sub> on the edge w&middot;x + b = +1 and walk straight across the street to x<sub>&minus;</sub> on the edge w&middot;x + b = &minus;1.',
    'Walking straight across means moving along the unit normal w / |w|: x<sub>+</sub> = x<sub>&minus;</sub> + m &times; w / |w|, where m is the width.',
    'Put it into the edge equation: w&middot;x<sub>&minus;</sub> + m |w| + b = 1, and w&middot;x<sub>&minus;</sub> + b = &minus;1.',
    eq('&minus;1 + m|w| = 1, so m = 2 / |w|'),
    'For the program’s data, w = (0.4, 0.4), |w| = 0.566, width = 3.536, as printed.'])}
<p>Try it with the numbers from the first program. The weights are 0.4 and 0.4. The length of this arrow is the root of 0.32, that is 0.566. And 2 divided by 0.566 is 3.536. That fits. So whoever wants a wide path has to keep the weights small. This is exactly what the rubber band in the chapter on regularisation did. Here one sees why that is such a good idea. Small weights are wide paths.</p>
{deep('Why the hinge loss is a good stand in', '<p>The loss we really care about is the 0 or 1 error, which is flat almost everywhere and impossible to optimise directly. The hinge loss max(0, 1 &minus; yf) is the tightest convex upper bound on it that also asks for a margin. Logistic regression uses log(1 + e<sup>&minus;yf</sup>), another convex bound that never reaches zero, which is why every point influences it. Both are consistent: with enough data and a rich enough model, minimising either gives the Bayes optimal classifier (Bartlett, Jordan and McAuliffe, 2006).</p>')}
<h3>A second example: the egg sorting of Lugo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On a farm in the region of Lugo Antía sorts eggs. Every day about 3,000 roll over a small conveyor belt. A lamp shines through them, and two sensors measure: how much light comes through, and how long the shell rings after a small tap. She wants to recognise the ones with hairline cracks. They must not be sold as fresh eggs.</p>
<p>Her cousin Brais collects 400 eggs, checks each with a magnifying glass, and draws a line in the picture. It works on the first day. All 400 are correct. On the second day it goes wrong. 30 good eggs are sorted out, and 4 cracked ones get through. He looks at his line. It runs right along the edge of the good ones, with not a hair&rsquo;s breadth in between. A slightly warmer morning, a slightly different lamp, and they are over the line.</p>
<p>He uses an SVM. The line jumps to the middle of the gap. On the next day 3 good ones are sorted out, and no cracked one gets through.</p>
<p>Then he prints out the list of support vectors. 11 of 400 eggs. He takes the 11 out of the box in which he has kept them all, and shows them to Antía. &ldquo;The whole machine depends on these here.&rdquo; She takes the magnifying glass. Two of the eleven have been labelled wrongly. They have cracks, and he had overlooked them. With an egg somewhere in the middle of the heap this would not have mattered. With these two it moved the line.</p>
<p>This becomes a habit. Every month, when they collect new examples, they do not check all of them a second time. They check only the support vectors. That is ten minutes&rsquo; work and always the right ten minutes.</p>
<p>In winter, when the hens lay smaller eggs, the good ones suddenly form a ring around the small ones, and the straight line fails. Brais switches to the RBF kernel. Antía asks what has changed. &ldquo;Before, it was a cut,&rdquo; he says. &ldquo;Now it&rsquo;s a cookie cutter.&rdquo;</p>
<h3>A wrong belief: the more points a model uses, the better it is</h3>
<p>One would think that a model that only listens to 11 of 400 examples is wasting the rest. It is the other way round. If the border can be described with 11 points, then it is a simple border, and simple borders last. The number of support vectors is even a warning sign. If nearly all the points are support vectors, the model has not understood anything and has only taken notes.</p>
''', kw=['primal', 'dual', 'slack variables', 'kernel prediction', 'RBF formula', 'margin derivation', 'hinge loss surrogate'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the path to the space</h3>
{ladder(
    '<p>An SVM draws the line that leaves the widest gap between two classes. The points closest to the line, the support vectors, decide where it goes.</p>',
    '<p>Use SVC in a pipeline with StandardScaler, tune C and gamma with GridSearchCV, choose between linear and RBF kernels, and use SVR for numbers.</p>',
    '<p>Derive the margin, write the primal and dual problems, explain the kernel trick and the hinge loss, and know when to use LinearSVC or SGDClassifier for big data.</p>',
    '<p>Study Mercer’s theorem and reproducing kernel Hilbert spaces, the representer theorem, VC dimension and margin based generalisation bounds, multiple kernel learning, and random Fourier features (Rahimi and Recht, 2007) that approximate the RBF kernel for large data.</p>')}
<p>At first you see a wide path between two groups. Then you allow a few points to stand on it and learn what that is supposed to cost. After that you lift the points up and cut straight where everything seemed crooked. And in the end you understand that one can work in a space with infinitely many directions without ever setting foot in it. This is one of the most elegant ideas in the entire field.</p>
{grow('Find the widest street and its support vectors.',
      'Train, scale and tune kernel SVMs for real data.',
      'Analyse the dual, kernels and generalisation bounds.')}
''', kw=['beginner', 'expert', 'Mercer theorem', 'RKHS', 'representer theorem', 'random Fourier features'])

lc(164, 'Maximum Gap', 'maximum-gap', 'm', 'Sort, then find the widest gap', 'The widest gap between neighbouring values appears only after sorting. Sort, then compare each pair of neighbours. An SVM in one dimension puts its boundary in the middle of exactly such a gap.', r'''
def maximum_gap(nums):
    if len(nums) < 2:
        return 0
    s = sorted(nums)
    best = 0
    for i in range(1, len(s)):
        best = max(best, s[i] - s[i - 1])
    return best
''', [('maximum_gap([3, 6, 9, 1])', 3), ('maximum_gap([10])', 0)])
lc(2078, 'Two Furthest Houses With Different Colors', 'two-furthest-houses-with-different-colors', 'e', 'The answer uses an end', 'The furthest pair with different colours always includes the first or the last house. Scan from each end for the furthest house with a different colour.', r'''
def max_distance(colors):
    n = len(colors)
    best = 0
    for j in range(n):
        if colors[j] != colors[0]:
            best = max(best, j)
        if colors[j] != colors[n - 1]:
            best = max(best, n - 1 - j)
    return best
''', [('max_distance([1, 1, 1, 6, 1, 1, 1])', 3), ('max_distance([1, 8, 3, 8, 3])', 4)])
lc(836, 'Rectangle Overlap', 'rectangle-overlap', 'e', 'Separated on one axis means no overlap', 'Two boxes do not overlap exactly when one is completely to the left, right, above or below the other. That is the separating axis idea: if a straight line splits them, they are separable.', r'''
def is_rectangle_overlap(rec1, rec2):
    left = rec1[2] <= rec2[0]
    right = rec2[2] <= rec1[0]
    below = rec1[3] <= rec2[1]
    above = rec2[3] <= rec1[1]
    return not (left or right or below or above)
''', [('is_rectangle_overlap([0, 0, 2, 2], [1, 1, 3, 3])', True), ('is_rectangle_overlap([0, 0, 1, 1], [1, 0, 2, 1])', False)])
lc(593, 'Valid Square', 'valid-square', 'm', 'Count squared distances', 'Compute the 6 squared distances between the 4 points. A square has exactly two different values, 4 equal sides and 2 equal diagonals, and none of them is zero. Squared distances are what the RBF kernel uses.', r'''
def valid_square(p1, p2, p3, p4):
    pts = [p1, p2, p3, p4]
    d = []
    for i in range(4):
        for j in range(i + 1, 4):
            d.append((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2)
    d.sort()
    return d[0] > 0 and d[0] == d[3] and d[4] == d[5] and d[4] == 2 * d[0]
''', [('valid_square([0, 0], [1, 1], [1, 0], [0, 1])', True), ('valid_square([0, 0], [1, 1], [1, 0], [0, 12])', False)])
lc(2249, 'Count Lattice Points Inside a Circle', 'count-lattice-points-inside-a-circle', 'm', 'Check each grid point against each circle', 'Look at every integer point in the box that holds all circles. A point counts when its squared distance to some centre is at most r squared. A circle boundary is what the x squared feature lets a linear SVM draw.', r'''
def count_lattice_points(circles):
    hits = set()
    for x0, y0, r in circles:
        for x in range(x0 - r, x0 + r + 1):
            for y in range(y0 - r, y0 + r + 1):
                if (x - x0) ** 2 + (y - y0) ** 2 <= r * r:
                    hits.add((x, y))
    return len(hits)
''', [('count_lattice_points([[2, 2, 1]])', 5), ('count_lattice_points([[2, 2, 2], [3, 4, 1]])', 16)])
lc(812, 'Largest Triangle Area', 'largest-triangle-area', 'e', 'Try every triple with the cross product', 'Try every choice of three points and compute the area with the cross product formula, half the absolute value of (x2 &minus; x1)(y3 &minus; y1) &minus; (x3 &minus; x1)(y2 &minus; y1). The sign of the same cross product tells which side of a line a point lies on, the core test of any linear classifier.', r'''
def largest_triangle_area(points):
    best = 0.0
    n = len(points)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                (x1, y1), (x2, y2), (x3, y3) = points[i], points[j], points[k]
                area = abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)) / 2
                best = max(best, area)
    return best
''', [('largest_triangle_area([[0, 0], [0, 1], [1, 0], [0, 2], [2, 0]])', 2.0), ('largest_triangle_area([[1, 0], [0, 0], [0, 1]])', 0.5)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>SVMs are about gaps, distances and which side of a line a point is on. These problems practise exactly that: the widest gap between sorted values, the furthest pair of different classes, separating boxes, squared distances, points inside circles, and the cross product side test. The page gives only a hint. Solve on LeetCode first, then compare with the downloadable solution.</p>'),
         kw=['LeetCode', 'geometry', 'maximum gap', 'cross product', 'squared distance'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Look for the widest path and not just for any one. Only the points at the edge hold it. <code>C</code> says how much a violation costs, <code>gamma</code> how far a point shines. Scale beforehand, and tune both screws together. And if you want to check your data, start with the support vectors.</p>
{recap([
    'An <b>SVM</b> picks the boundary with the <b>widest margin</b>. Width = 2 / |w|, so it minimises |w|.',
    'Only the <b>support vectors</b>, the points on or inside the margin, decide the boundary.',
    'The <b>soft margin</b> allows violations with the <b>hinge loss</b> max(0, 1 &minus; y f(x)). Small C means a wider street and more regularisation.',
    'The <b>kernel trick</b> replaces dot products with K(x, z) to draw curved boundaries. RBF is the default kernel.',
    'Tune C and &gamma; together on a log grid, and always scale the features first.',
    'SVC (libsvm) suits up to tens of thousands of rows. Use LinearSVC or SGDClassifier for more.',
    'SVR fits an &epsilon; tube and ignores small errors.'],
    'Supervised 3.1 starts the trees family: decision trees that ask yes or no questions about the features.')}
<p>Something for today: think about two groups of things that you separate, for example &ldquo;emails I answer at once&rdquo; and &ldquo;emails that can wait&rdquo;. Which three or four are right on the border? Look at these closely. They tell you more about your rule than all the clear cases put together.</p>
{files('Three tasks: a hinge loss, a margin width, and an RBF kernel value.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'An SVM chooses the boundary that', ['Passes through the most points', 'Leaves the widest margin between the classes', 'Has the most parameters', 'Minimises squared error'], 1, 'The street.', 'It maximises the margin.')
K.quiz('e', 'Support vectors are', ['All training points', 'The points on or inside the margin', 'The misclassified test points', 'The cluster centres'], 1, 'They touch the street.', 'Only they get &alpha; &gt; 0 and decide the boundary.')
K.quiz('e', 'Which kernel gives a straight boundary?', ['RBF', 'Polynomial of degree 3', 'Linear', 'Sigmoid'], 2, 'Plain dot product.', 'The linear kernel is x&middot;z.')
K.quiz('e', 'Before an RBF SVM you should', ['Shuffle the columns', 'Scale the features', 'Remove the labels', 'Square the target'], 1, 'Distances.', 'Unscaled large features dominate the distance.')
K.quiz('m', 'A smaller C in a soft margin SVM gives', ['A narrower margin and fewer violations', 'A wider margin and more violations allowed', 'No change', 'A nonlinear boundary'], 1, 'C is the price of a violation.', 'Cheap violations let the street widen. Small C means strong regularisation.')
K.quiz('m', 'The hinge loss of a correctly classified point beyond the margin is', ['1', '0', 'Negative', 'Its distance'], 1, 'max(0, 1 &minus; yf) with yf &ge; 1.', 'It contributes nothing.')
K.quiz('m', 'A very large &gamma; in an RBF SVM tends to', ['Underfit', 'Overfit with bubbles around points', 'Make the boundary straight', 'Speed up training a lot'], 1, 'Short reach.', 'Each point only influences a tiny area.')
K.quiz('m', 'The kernel trick works because the SVM solution uses the data only through', ['Labels', 'Dot products between points', 'Means', 'Gradients of the labels'], 1, 'Look at the dual.', 'Replace x<sub>i</sub>&middot;x<sub>j</sub> with K(x<sub>i</sub>, x<sub>j</sub>).')
K.quiz('m', 'Removing a training point that is not a support vector and retraining', ['Changes the boundary a lot', 'Leaves the boundary unchanged', 'Makes training impossible', 'Doubles the margin'], 1, 'Only support vectors matter.', 'Its &alpha; was 0, so it had no effect.')
K.quiz('h', 'For one million rows and many features, the practical SVM choice is', ['SVC with an RBF kernel', 'LinearSVC or SGDClassifier with hinge loss', 'SVC with a degree 10 polynomial', 'KNN'], 1, 'libsvm grows between n<sup>2</sup> and n<sup>3</sup>.', 'Linear solvers scale roughly linearly in n.')
K.quiz('h', 'In the dual, a point with 0 &lt; &alpha;<sub>i</sub> &lt; C lies', ['Far outside the margin', 'Exactly on the margin edge', 'On the wrong side always', 'At the centre'], 1, 'KKT conditions.', '&alpha; = 0 outside, 0 &lt; &alpha; &lt; C on the edge, &alpha; = C inside or wrong.')
K.quiz('h', 'Compared with logistic regression, the SVM', ['Gives calibrated probabilities directly', 'Ignores points beyond the margin', 'Cannot be regularised', 'Only works in 2D'], 1, 'Hinge is zero there.', 'Log loss is never exactly zero, so every point counts a little.')
K.quiz('x', 'In the style of a Stanford CS229 exam: the hard margin SVM is infeasible when', ['There are more features than rows', 'The training data is not linearly separable in the feature space', 'C is too big', 'The kernel is RBF'], 1, 'Constraints y(w&middot;x + b) &ge; 1 for all points.', 'No w satisfies them all, so the soft margin is needed.')
K.quiz('x', 'In the style of an MIT 6.867 exam: the RBF kernel corresponds to a feature space of dimension', ['2', 'Equal to the number of features', 'Infinite', 'Equal to the number of classes'], 2, 'Expand exp as a series.', 'The Taylor series of exp gives monomials of every degree.')

K.calc('e', 'w = (3, 4). Margin width 2 / |w|?', '0.4', '|w| = 5.', ['|w| = &radic;(9 + 16).', '= 5.', eq('2 / 5 = 0.4')], check=0.4)
K.calc('e', 'w = (1, 1), b = &minus;3, point (2, 2). Score w&middot;x + b?', '1', 'Dot product plus b.', ['1&times;2 + 1&times;2 = 4.', 'Add b = &minus;3.', eq('4 &minus; 3 = 1')], check=1)
K.calc('e', 'Label y = +1, score 0.3. Hinge loss?', '0.7', 'max(0, 1 &minus; yf).', ['yf = 0.3.', '1 &minus; 0.3 = 0.7.', eq('max(0, 0.7) = 0.7')], check=0.7)
K.calc('m', 'Label y = &minus;1, score 0.5. Hinge loss?', '1.5', 'Wrong side.', ['yf = &minus;0.5.', '1 &minus; (&minus;0.5) = 1.5.', eq('max(0, 1.5) = 1.5')], check=1.5)
K.calc('m', 'Label y = +1, score 2. Hinge loss?', '0', 'Beyond the margin.', ['yf = 2.', '1 &minus; 2 = &minus;1.', eq('max(0, &minus;1) = 0')], check=0)
K.calc('m', 'RBF kernel, &gamma; = 0.5, x = (0, 0), z = (1, 1). K, 3 decimals?', '0.368', 'exp(&minus;&gamma;|x &minus; z|<sup>2</sup>).', ['|x &minus; z|<sup>2</sup> = 1 + 1 = 2.', '&minus;0.5 &times; 2 = &minus;1.', eq('e<sup>&minus;1</sup> = 0.368')], check=0.368)
K.calc('m', 'Polynomial kernel (x&middot;z + 1)<sup>2</sup> with x = (1, 2), z = (3, 1)?', '36', 'Dot product first.', ['x&middot;z = 3 + 2 = 5.', 'Add 1 to get 6.', eq('6<sup>2</sup> = 36')], check=36)
K.calc('h', 'Soft margin objective with w = (1, 1), C = 1, hinge losses adding to 0.5?', '1.5', '&frac12;|w|<sup>2</sup> + C&Sigma;.', ['|w|<sup>2</sup> = 2, half is 1.', 'C &times; 0.5 = 0.5.', eq('1 + 0.5 = 1.5')], check=1.5)
K.calc('h', 'How many distinct degree 2 products x<sub>i</sub>x<sub>j</sub> (i &le; j) do 10 features make?', '55', 'Pairs with repetition.', ['Squares: 10.', 'Cross products: 10 &times; 9 / 2 = 45.', eq('10 + 45 = 55')], check=55)
K.calc('x', 'In the style of a CMU 10-701 problem: two support vectors with &alpha; = 0.5, labels +1 and &minus;1, kernel values with x of 0.8 and 0.2, b = 0.1. f(x)?', '0.4', '&Sigma;&alpha;yK + b.', ['0.5 &times; 1 &times; 0.8 = 0.4.', '0.5 &times; (&minus;1) &times; 0.2 = &minus;0.1.', eq('0.4 &minus; 0.1 + 0.1 = 0.4')], check=0.4)

K.assign('hinge', 'e', 'Hinge loss',
         '<p>Write <code>hinge(y, score)</code> where y is +1 or &minus;1. Return max(0, 1 &minus; y &times; score), rounded to 4 decimals.</p>',
         '''
def hinge(y, score):
    # your code here
    pass
''', [('hinge(1, 0.3)', 0.7), ('hinge(-1, 0.5)', 1.5), ('hinge(1, 2)', 0.0)],
         '''
def hinge(y, score):
    return round(max(0.0, 1 - y * score), 4)
''', 'One line with max.', '<p>Zero for points safely on their side, growing linearly as they enter the street or cross it.</p>')
K.assign('margin', 'm', 'Margin width from w',
         '<p>Write <code>margin_width(w)</code> where w is a list of numbers. Return 2 / |w|, rounded to 4 decimals, where |w| is the square root of the sum of squares.</p>',
         '''
import math


def margin_width(w):
    # your code here
    pass
''', [('margin_width([3, 4])', 0.4), ('margin_width([0.4, 0.4])', 3.5355), ('margin_width([1, 0, 0])', 2.0)],
         '''
import math


def margin_width(w):
    norm = math.sqrt(sum(v * v for v in w))
    return round(2 / norm, 4)
''', 'Compute the length of w, then divide 2 by it.', '<p>The second test is the program’s answer, 3.536 rounded to 4 decimals.</p>')
K.assign('rbf', 'm', 'RBF kernel value',
         '<p>Write <code>rbf(x, z, gamma)</code> that returns exp(&minus;gamma &times; |x &minus; z|<sup>2</sup>) for two lists of the same length, rounded to 4 decimals.</p>',
         '''
import math


def rbf(x, z, gamma):
    # your code here
    pass
''', [('rbf([0, 0], [1, 1], 0.5)', 0.3679), ('rbf([1, 2], [1, 2], 3)', 1.0), ('rbf([0], [3], 0.1)', 0.4066)],
         '''
import math


def rbf(x, z, gamma):
    sq = 0.0
    for a, b in zip(x, z):
        sq = sq + (a - b) ** 2
    return round(math.exp(-gamma * sq), 4)
''', 'Add up the squared differences, multiply by &minus;gamma and take exp.', '<p>Identical points give 1. The value falls towards 0 as the points move apart, faster for a larger gamma.</p>')

K.must('Margin', 'Boundary w&middot;x + b = 0, edges &plusmn;1, width 2/|w|. Hard margin: min &frac12;|w|<sup>2</sup> with y(w&middot;x + b) &ge; 1.')
K.must('Soft margin', 'min &frac12;|w|<sup>2</sup> + C&Sigma;max(0, 1 &minus; y f(x)). Small C: wide street, strong regularisation.')
K.must('Support vectors', 'Points on or inside the margin (&alpha; &gt; 0). Others can move without changing the model.')
K.must('Kernels', 'Linear x&middot;z, poly (&gamma;x&middot;z + r)<sup>d</sup>, RBF exp(&minus;&gamma;|x &minus; z|<sup>2</sup>). Kernel trick: dot products only.')
K.must('Practice', 'Scale first. Grid search C and &gamma; on a log scale. Big &gamma; overfits. SVC up to about 10<sup>4</sup> to 10<sup>5</sup> rows, else LinearSVC or SGD.')
K.must('Extras', 'SVR uses an &epsilon; tube. No built in probabilities (Platt scaling). Dual solved by SMO in libsvm.')

T = K.topic(
    slug='ml-svm', topic='ml-svm', step=(2, 'Classification', 'ml-s2', 'Predict categories: yes or no, spam or not, or which of many classes, with four very different families of models.', 'Intermediate'),
    title='Support vector machines: the widest street', short='SVM', badge='2.4', minutes=55,
    lead='Learn the maximum margin classifier: support vectors, the soft margin and hinge loss, the kernel trick for curved boundaries, tuning C and gamma, how SVMs are trained, and support vector regression.',
    desc='support vector machine, SVM, maximum margin, support vectors, hinge loss, soft margin, C, kernel trick, RBF kernel, polynomial kernel, gamma, feature scaling, GridSearchCV, dual problem, SMO, Pegasos, LinearSVC, SVR, epsilon tube, Platt scaling.',
    summary='The widest margin classifier, soft margins and hinge loss, kernels, tuning C and gamma, training, and SVR.',
    keywords=['SVM', 'support vector machine', 'maximum margin', 'hinge loss', 'kernel trick', 'RBF kernel', 'C and gamma', 'SVR', 'support vectors', 'SVC'],
    recap='<p>An SVM leaves the widest street between the classes. Kernels bend the street, C and gamma control how closely it follows the data.</p>',
    added='2026-11-13', leet=leet_items())
