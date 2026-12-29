# Deep learning 1.1: neural networks. Checked against Goodfellow, Bengio and Courville, Deep Learning (MIT Press 2016)
# chapter 6, McCulloch and Pitts (1943), Rosenblatt, The Perceptron (Psychological Review 1958), Novikoff (1962, the
# perceptron convergence theorem), Minsky and Papert, Perceptrons (1969), Rumelhart, Hinton and Williams (Nature
# 1986), Cybenko (1989) and Hornik (1991) on universal approximation, Nair and Hinton (ICML 2010, ReLU), Hendrycks and
# Gimpel (2016, GELU), and the scikit-learn 1.8 MLPClassifier documentation.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items
from mlkit import link

chapter('dl-neural-nets')
K = Kit()

K.code('perceptron', r'''
import numpy as np

# Rosenblatt's perceptron (1958): predict 1 if w . x + b > 0, else 0. When it is wrong, nudge w towards the input.
def train(X, y, epochs=20):
    w, b = np.zeros(X.shape[1]), 0.0
    for epoch in range(1, epochs + 1):
        mistakes = 0
        for xi, target in zip(X, y):
            pred = 1 if w @ xi + b > 0 else 0
            if pred != target:
                w += (target - pred) * xi                 # +x when it should have fired, -x when it should not
                b += target - pred
                mistakes += 1
        if mistakes == 0:
            return w, b, epoch
    return w, b, None

rng = np.random.default_rng(0)
X = rng.normal(size=(40, 2))
y = (X[:, 0] + 2 * X[:, 1] > 0.5).astype(int)            # a straight line separates the two classes
w, b, epoch = train(X, y)
print("separable data: no mistakes after epoch", epoch, " w =", w.round(2), " b =", b)

for name, t in [("AND", [0, 0, 0, 1]), ("OR", [0, 1, 1, 1]), ("XOR", [0, 1, 1, 0])]:
    Xg = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
    w, b, epoch = train(Xg, np.array(t), epochs=100)
    preds = [(1 if w @ x + b > 0 else 0) for x in Xg]
    print(f"{name}: targets {t}, predictions {preds}, " + (f"learned in {epoch} epochs" if epoch else "never learned in 100 epochs"))
''', long=True)

K.code('mlp_xor', r'''
import numpy as np

# A tiny multilayer perceptron for XOR: 2 inputs, 3 hidden units with tanh, 1 output with a sigmoid.
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
rng = np.random.default_rng(1)
W1, b1 = rng.normal(0, 1, (2, 3)), np.zeros(3)
W2, b2 = rng.normal(0, 1, (3, 1)), np.zeros(1)
sigmoid = lambda z: 1 / (1 + np.exp(-z))
lr = 0.5
for step in range(1, 3001):
    h = np.tanh(X @ W1 + b1)                              # forward pass: hidden layer
    p = sigmoid(h @ W2 + b2)                              # output: probability of class 1
    loss = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    d_out = (p - y) / len(X)                              # backward pass (chapter 1.2 explains every line)
    dW2, db2 = h.T @ d_out, d_out.sum(0)
    d_h = (d_out @ W2.T) * (1 - h ** 2)
    dW1, db1 = X.T @ d_h, d_h.sum(0)
    W1 -= lr * dW1; b1 -= lr * db1; W2 -= lr * dW2; b2 -= lr * db2
    if step in (1, 100, 500, 3000):
        print(f"step {step:4d}: loss {loss:.4f}, outputs {p.ravel().round(3)}")
print("hidden layer values for the 4 inputs:")
print(np.tanh(X @ W1 + b1).round(2))
print("The hidden units turn the inputs into new features where one straight line can separate XOR.")
''', long=True)

K.code('activations', r'''
import numpy as np

# Common activation functions and their slopes. The slope matters because backpropagation multiplies by it.
z = np.array([-5.0, -1.0, 0.0, 1.0, 5.0])
sig = 1 / (1 + np.exp(-z))
funcs = {
    "sigmoid": (sig, sig * (1 - sig)),
    "tanh": (np.tanh(z), 1 - np.tanh(z) ** 2),
    "ReLU": (np.maximum(0, z), (z > 0).astype(float)),
    "leaky ReLU": (np.where(z > 0, z, 0.01 * z), np.where(z > 0, 1.0, 0.01)),
}
gelu = 0.5 * z * (1 + np.tanh(np.sqrt(2 / np.pi) * (z + 0.044715 * z ** 3)))   # the tanh approximation used in GPT-2
funcs["GELU"] = (gelu, None)
print("z:".ljust(12), z)
for name, (f, df) in funcs.items():
    print(f"{name:11s} value {np.round(f, 3) + 0.0}")
    if df is not None:
        print(f"{'':11s} slope {np.round(df, 3)}")
print("sigmoid's largest slope is", round(float(sig[2] * (1 - sig[2])), 3), "so ten sigmoid layers can shrink a gradient by", 0.25 ** 10)
''')

K.code('mlp_moons', r'''
from sklearn.datasets import make_moons
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

# Two interleaving half circles: no straight line separates them.
X, y = make_moons(n_samples=600, noise=0.25, random_state=0)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=0)

logreg = LogisticRegression().fit(X_tr, y_tr)
print(f"logistic regression (a straight line): test accuracy {logreg.score(X_te, y_te):.3f}")
for hidden in [(2,), (8,), (32,), (32, 32)]:
    mlp = MLPClassifier(hidden_layer_sizes=hidden, activation="relu", max_iter=2000, random_state=0).fit(X_tr, y_tr)
    n_params = sum(w.size for w in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
    print(f"MLP hidden layers {str(hidden):9s}: {n_params:5d} weights, train {mlp.score(X_tr, y_tr):.3f}, test {mlp.score(X_te, y_te):.3f}")
''', long=True)

K.lesson('idea', 'From one neuron to the perceptron', f'''
<h3>Shall we go for a picnic?</h3>
<p>It is Sunday morning, and you are wondering whether to go for a picnic. Three things go through your head. Is the sun shining? Are the friends coming? Is it far? They are not equally important to you. The sun counts a lot, the friends too, and a long journey counts against it. Somewhere in your head all this is added up, and if it comes to more than a certain amount, you say: &ldquo;Let&rsquo;s go!&rdquo; If not, you stay at home.</p>
<p>You have just been an artificial neuron. It is nothing more than this. A few numbers come in. Each one is multiplied by how important it is, which is called its weight. A negative weight means: this speaks against it. Everything is added up. Then a number is added that says how adventurous you are in general, the bias. And at the end there is a decision.</p>
<p>Go through it once with numbers. Sun: yes, weight 3. Friends: yes, weight 2. Far away: yes, weight minus 4. Together 1. You are somebody who prefers staying at home, so the bias is minus 2. That makes minus 1, and you stay in. If the lake had been closer, it would have been 3, and you would be sitting on the blanket by now. Every neuron in every network in the world does exactly this sum, only faster.</p>
<p>The name comes from the nerve cells in the brain, which also collect signals and at some point pass one on. But do not take the comparison too seriously. A real nerve cell is a tiny chemical factory. An artificial one is a line of arithmetic.</p>
{src('McCulloch and Pitts (1943), Rosenblatt (1958), Novikoff (1962), and Goodfellow, Bengio and Courville (2016) section 6.1.')}
<h3>Learning from being wrong</h3>
<p>Where do the weights come from? In 1958 somebody had a simple idea: begin anywhere, and only change something when you were wrong. You stayed at home, and it would have been a wonderful day. Then everything that spoke for it this morning gets a bit more weight. You went and got soaked. Then everything that spoke for going gets a bit less. If you were right, change nothing.</p>
{viz('mlperceptron')}
<p>The animation shows this for two inputs. Then all the possible mornings are points on a piece of paper, and the decision is a straight line: on one side go, on the other stay. The points are visited one after the other. Every mistake turns the line a little. After a few rounds it is right. Then set a smaller learning rate. The steps are smaller, but it still gets there. And then choose XOR, the four corner points. There the line turns and turns and never comes to rest. We will see in a moment why.</p>
{wwh('An artificial <b>neuron</b> computes a weighted sum of its inputs plus a bias, z = <b>w</b> &middot; <b>x</b> + b, and passes it through an <b>activation function</b>. The <b>perceptron</b> uses a step activation: output 1 if z &gt; 0, else 0. Its learning rule adds the input to the weights when it should have fired and subtracts it when it should not.',
     'Every deep network is built from these units. The perceptron is the simplest learning machine that draws a decision boundary, and its failure on XOR explains why we need hidden layers.',
     'For each training point compute the prediction &ycirc;. If it is wrong, update <b>w</b> += &eta;(y &minus; &ycirc;)<b>x</b> and b += &eta;(y &minus; &ycirc;). Repeat over the data until an epoch has no mistakes. If a separating line exists, this always stops.')}
{run('perceptron')}
<p>40 points that can be separated: no more mistakes after 6 rounds. AND, which means &ldquo;only if both&rdquo;, is learned in 6 rounds. OR, &ldquo;at least one of the two&rdquo;, in 4.</p>
<p>And then XOR. &ldquo;Either the one or the other, but not both.&rdquo; You know this from the switch at the top and the one at the bottom of the stairs. If you press one of them, the light changes. If both are pressed, it is dark again. After 100 rounds there is still nonsense in the table, and after a million it would be no different.</p>
{note('On 40 points that a line can separate, the perceptron makes no mistakes after epoch 6. It learns AND in 6 epochs and OR in 4, but after 100 epochs on XOR it still predicts [1, 1, 0, 0] for targets [0, 1, 1, 0]. Minsky and Papert’s 1969 book made this limit famous.', 'exam')}
<p>The reason can be drawn. Take a sheet of paper and paint a square. Top left and bottom right are red, the other two corners are blue. Now try to separate the red ones from the blue ones with one straight line. You can turn the ruler as long as you like. It is not that it learns badly. The answer does not exist in its world. When this was written down in a book in 1969, many people lost interest in the whole subject, and it took almost twenty years until they came back.</p>
{fxs(fx('Neuron', 'a = &phi;(<b>w</b> &middot; <b>x</b> + b)', '&phi; is the activation function.', key=True),
     fx('Perceptron rule', '<b>w</b> &larr; <b>w</b> + &eta;(y &minus; &ycirc;)<b>x</b>, &nbsp; b &larr; b + &eta;(y &minus; &ycirc;)', 'Only wrong predictions change anything.', key=True),
     fx('Convergence bound', 'mistakes &le; (R / &gamma;)<sup>2</sup>', 'R: largest input size, &gamma;: margin of the best separating line (Novikoff 1962).', key=True))}
{link('ml-maths', 'Need the vectors and dot products behind a neuron?', 'The Maths for Machine Learning subject explains vectors, dot products and matrix multiplication, which is all a layer of neurons computes.', 'Open Maths for Machine Learning')}
''', kw=['neuron', 'perceptron', 'activation', 'perceptron learning rule', 'XOR', 'linear separability'])

K.lesson('mlp', 'Multilayer networks and why hidden layers matter', f'''
<h3>Two rulers and a question</h3>
<p>And yet there is a very simple solution. If one ruler is not enough, take two. The first one cuts off one corner, the second cuts off the opposite one. And then somebody comes along and asks both of them: &ldquo;Is the point between you?&rdquo; If yes, it is blue. If not, red.</p>
<p>This somebody is a neuron too. It never sees the original numbers. It only sees what the two rulers say. This is a network with a hidden layer: at the bottom the inputs, in the middle a few neurons that each draw their own line, at the top one that draws the conclusion.</p>
{src('Rumelhart, Hinton and Williams (Nature 1986), Cybenko (1989), Hornik (1991), and Goodfellow, Bengio and Courville (2016) sections 6.1 to 6.4.')}
<p>In a company it is similar. The boss does not read every invoice. There are three people who each check one thing and pass on a sentence. The boss decides on the basis of the three sentences. The interesting thing is that nobody tells the three what they should check. They find that out for themselves during the learning. In the end each one is looking at whatever helps the boss the most.</p>
{viz('mlhidden')}
<p>In the second animation you can watch how the coloured surface bends. Begin with 1 hidden neuron on XOR. It stays with one line, and that is wrong. Then 2, then 4. Suddenly the areas are right. Then take the circle with 8 of them. Eight straight lines together make something that is almost round, as an octagon does.</p>
{wwh('A <b>multilayer perceptron</b> (MLP) stacks layers of neurons: inputs, one or more <b>hidden layers</b>, and an output layer. Each layer computes <b>h</b> = &phi;(W<b>x</b> + <b>b</b>). The hidden layers learn new features of the input, and the output layer combines them.',
     'Without a nonlinear activation, stacked layers collapse into one linear map and can only draw straight boundaries. With it, the <b>universal approximation theorem</b> says one hidden layer with enough units can approximate any continuous function on a bounded region as closely as we like. Depth makes many functions far cheaper to represent.',
     'Choose the layer sizes and activations, initialise weights randomly, compute the forward pass, measure the loss, and adjust every weight with gradient descent using backpropagation (chapter 1.2). For classification, end with a sigmoid (two classes) or softmax (many classes) and use cross entropy.')}
{run('mlp_xor')}
<p>Do you need three? Two are enough for XOR, as the maths section will show. But with exactly two everything has to fall into place, and with an unlucky start the learning sometimes gets stuck. A third one gives it some room. This is a pattern that you will meet again and again: a network that is a bit too large learns more easily than one that is just right.</p>
<p>Three hidden neurons. At the beginning the outputs are 0.5, 0.738, 0.582, 0.765, pure chance. After 100 steps 0.113, 0.577, 0.832, 0.491. It has understood the first and is unsure about the last. After 500 it has everything: 0.007, 0.979, 0.984, 0.024.</p>
<p>The small table at the bottom is the most interesting part. These are the four corners as the boss sees them. The two corners that should give 1 are the rows two and three, and the third column alone does not separate them, nor does the first. But all three together do. The middle layer has moved the points until a single straight cut is enough. This is the entire idea of deep learning in one sentence: do not look for a cleverer cut, look for a better view.</p>
{note('A network with 3 tanh hidden units learns XOR: the loss falls from 0.7471 to 0.0018 in 3000 steps and the outputs become 0, 0.998, 0.998 and 0.003. The hidden values show what happened: each input point got new coordinates in which a single line separates the two classes.', 'exam')}
{fxs(fx('Layer', '<b>h</b> = &phi;(W<b>x</b> + <b>b</b>)', 'W has one row per neuron.', key=True),
     fx('Two layer network', '&ycirc; = &sigma;(<b>w</b><sub>2</sub> &middot; tanh(W<sub>1</sub><b>x</b> + <b>b</b><sub>1</sub>) + b<sub>2</sub>)', 'The network used for XOR.', key=True),
     fx('Why nonlinearity', 'W<sub>2</sub>(W<sub>1</sub><b>x</b>) = (W<sub>2</sub>W<sub>1</sub>)<b>x</b>', 'Without &phi;, two layers equal one.', key=True))}
''', kw=['multilayer perceptron', 'MLP', 'hidden layer', 'universal approximation', 'feature learning', 'depth'])

K.lesson('act', 'Activation functions', f'''
<h3>Why there has to be a bend</h3>
<p>One ingredient has been left out so far. After adding up, each neuron does something else: it bends the number. Without this bend all the effort would be for nothing.</p>
<p>Think of exchanging money. From rupees to euros times 0.01, from euros to dollars times 1.1. Two exchange offices one after the other. But together they do nothing other than a single one that multiplies by 0.011. You could put a hundred of them in a row, and one would still be enough. It is the same with layers that only multiply and add. A hundred of them are worth as much as one.</p>
<p>It needs somebody in between who does not play along so evenly. &ldquo;Below zero I pass on nothing.&rdquo; This is a bend. And from bends one can make curves, just as one can make an arch out of straight bricks.</p>
{src('Nair and Hinton (ICML 2010), Glorot, Bordes and Bengio, Deep sparse rectifier neural networks (AISTATS 2011), Hendrycks and Gimpel, Gaussian Error Linear Units (2016), and Goodfellow, Bengio and Courville (2016) section 6.3.')}
{wwh('The activation function decides what each neuron passes on. <b>Sigmoid</b> squashes to (0, 1), <b>tanh</b> to (&minus;1, 1), <b>ReLU</b> keeps positive values and zeroes negative ones, <b>leaky ReLU</b> lets a small slope through for negatives, and <b>GELU</b> is a smooth version of ReLU used in transformers. The output layer uses <b>softmax</b> to turn scores into class probabilities.',
     'Backpropagation multiplies the slopes of the activations layer after layer. Sigmoid’s slope is at most 0.25 and almost 0 for large inputs, so gradients vanish in deep sigmoid networks. ReLU has slope 1 for positive inputs, which is a main reason deep networks became trainable around 2010.',
     'Use ReLU or GELU in hidden layers by default. Use sigmoid for a single probability output, softmax for several classes, and no activation for regression outputs. Watch for dead ReLU units that output 0 for every input, and try leaky ReLU if many die.')}
{run('activations')}
<p>Look at the lines for ReLU. For minus 5 it says 0, for minus 1 it says 0, for 1 it says 1, for 5 it says 5. This is the simplest bend there is, and strangely enough it is the best for many purposes.</p>
<p>Why not the elegant sigmoid curve that people used before? Look at its slope. In the middle it is 0.25, and further out 0.007. The learning later sends its corrections back through all the layers, and at each one they are multiplied by this slope. If a quarter at most is left over at every layer, then after ten layers it is a millionth. The lowest layers then hear nothing any more. ReLU has a slope of exactly 1 for everything positive. The message arrives undiminished.</p>
<p>It has a weakness. If a neuron gets into a state in which it always receives something negative, its slope is 0, and it never learns anything again. This is called a dead neuron. Leaky ReLU therefore lets a tiny trickle through, a hundredth. And GELU, which is used in language models, makes the bend round. It works slightly better, and nobody can say completely why.</p>
{note('Sigmoid’s slope is 0.25 at 0 and 0.007 at &plusmn;5. Tanh’s slope is 1 at 0 but 0 at &plusmn;5 (to three decimals). ReLU’s slope is exactly 1 for every positive input. Multiplying ten sigmoid slopes of at most 0.25 can shrink a gradient by a factor of about one millionth.', 'exam')}
{table(['Activation', 'Formula', 'Range', 'Use'], [
    ['Sigmoid', '1 / (1 + e<sup>&minus;z</sup>)', '(0, 1)', 'Binary output, gates in LSTMs'],
    ['Tanh', '(e<sup>z</sup> &minus; e<sup>&minus;z</sup>) / (e<sup>z</sup> + e<sup>&minus;z</sup>)', '(&minus;1, 1)', 'Recurrent networks, small MLPs'],
    ['ReLU', 'max(0, z)', '[0, &infin;)', 'Default for hidden layers'],
    ['Leaky ReLU', 'max(0.01z, z)', '(&minus;&infin;, &infin;)', 'When many ReLUs die'],
    ['GELU', 'z &Phi;(z)', 'about (&minus;0.17, &infin;)', 'Transformers such as BERT and GPT'],
    ['Softmax', 'e<sup>z<sub>i</sub></sup> / &Sigma;<sub>j</sub> e<sup>z<sub>j</sub></sup>', 'Probabilities summing to 1', 'Multi class output']])}
<p>The last formula in the box belongs to the end of the network. If there are three possible answers, it should say three percentages that together make 100. Softmax does this. It turns arbitrary numbers into shares, and it does so in such a way that a small lead becomes a clear one.</p>
{fxs(fx('Sigmoid slope', '&sigma;&prime;(z) = &sigma;(z)(1 &minus; &sigma;(z)) &le; 0.25', 'Largest at z = 0.', key=True),
     fx('Tanh slope', 'tanh&prime;(z) = 1 &minus; tanh<sup>2</sup>(z)', 'Equals 1 at z = 0.', key=True),
     fx('Softmax', 'p<sub>i</sub> = e<sup>z<sub>i</sub></sup> / &Sigma;<sub>j</sub> e<sup>z<sub>j</sub></sup>', 'Subtract max z first for numerical safety.', key=True))}
''', kw=['activation function', 'sigmoid', 'tanh', 'ReLU', 'leaky ReLU', 'GELU', 'softmax', 'vanishing gradient'])

K.lesson('sklearn', 'MLPs in practice with scikit-learn', f'''
<h3>How many people does the office need?</h3>
<p>Now a practical case. Two half moons that reach into one another, and some disorder. A straight line gets 86.1 per cent right.</p>
{src('scikit-learn 1.8 documentation, Neural network models (supervised), MLPClassifier.')}
{wwh('scikit-learn’s <b>MLPClassifier</b> and <b>MLPRegressor</b> train fully connected networks with backpropagation and the Adam optimiser. You choose the hidden layer sizes, the activation and the regularisation strength alpha, and call fit and predict like any other model.',
     'For small tabular problems an MLP in scikit-learn is the quickest way to try a neural network and compare it with logistic regression, trees or boosting under the same cross validation. For images, text or large data, use a deep learning library such as PyTorch or JAX, which run on GPUs.',
     'Scale the inputs (MLPs are sensitive to feature scales), start with one or two hidden layers of 32 to 128 units, set max_iter high enough to converge, and tune alpha and the layer sizes with cross validation. Check training against test accuracy for overfitting.')}
{run('mlp_moons')}
<p>Two hidden neurons: 85.6, no better than the line. Eight: 86.7. Thirty-two: 88.3. Two layers of thirty-two: 90.0. So it is worth it, but look at the price. For the last 1.7 percentage points one needs 1,185 weights instead of 129.</p>
<p>And look at the column for training. It climbs from 88.1 to 95.2. The distance between the two grows from less than 3 to more than 5. The network has begun to learn the disorder by heart. With even more neurons the left number would go up further and the right one would at some point go down again.</p>
<p>How large should one build it, then? A useful habit: large enough that it could learn the training data by heart, and then hold it back, for instance with <code>alpha</code>, which penalises large weights, or by stopping in time. That is usually easier than searching for exactly the right size.</p>
{note('On two noisy half moons, logistic regression reaches 0.861 test accuracy. An MLP with 2 hidden units (9 weights) does no better, 0.856. With 32 units it reaches 0.883, and with two layers of 32 (1185 weights) 0.900, while training accuracy climbs to 0.952. More capacity fits the curve better, but the gap between train and test grows too.', 'exam')}
{table(['Setting', 'Default', 'What it does'], [
    ['hidden_layer_sizes', '(100,)', 'Units in each hidden layer'],
    ['activation', 'relu', 'relu, tanh, logistic or identity'],
    ['solver', 'adam', 'adam, sgd or lbfgs (good for small data)'],
    ['alpha', '0.0001', 'L2 penalty on the weights'],
    ['learning_rate_init', '0.001', 'Step size for adam and sgd'],
    ['early_stopping', 'False', 'Hold out 10% and stop when it stops improving']])}
<p>When you call it, <code>hidden_layer_sizes=(32, 32)</code> means: two layers of 32 neurons each. A pair of brackets with one number needs a comma, <code>(32,)</code>, otherwise Python thinks it is just a number in brackets. And if a warning appears saying that it has not converged, raise <code>max_iter</code>. It simply was not finished yet.</p>
<p>There are three things that beginners forget here. The columns have to be on a similar scale, otherwise the learning staggers. The result depends on the random start, so run it several times. And for an ordinary table with a few thousand rows a forest or boosting is often better and is finished in two seconds. Neural networks shine with pictures, sound and language, where nobody knows what one ought to look at.</p>
''', kw=['MLPClassifier', 'scikit-learn', 'hidden_layer_sizes', 'alpha', 'Adam', 'make_moons'])

K.lesson('versus', 'Perceptron, logistic regression and MLP compared', f'''
<h3>Three decision makers</h3>
{versus('Three linear and nonlinear classifiers', ['', 'Perceptron', 'Logistic regression', 'MLP'], [
    ['Output', 'Hard 0 or 1', 'Probability', 'Probability'],
    ['Boundary', 'Straight line', 'Straight line', 'Any shape, given enough units'],
    ['Learning', 'Fix mistakes only', 'Gradient descent on cross entropy', 'Backpropagation on cross entropy'],
    ['Converges', 'Only if separable', 'Yes, convex loss', 'To a local minimum, loss is not convex'],
    ['XOR', 'Cannot', 'Cannot', 'Can']],
    'use logistic regression as a strong simple baseline, and an MLP when the boundary is clearly curved and there is enough data.')}
<p>The first says yes or no and only learns when it was wrong. The second says &ldquo;70 per cent&rdquo; and learns something from every case, even from those it got right, since 70 could have been 95. The third has a whole office behind it.</p>
<p>If you are doing something for the first time, begin with the second. It is quick, you can read its weights, and you learn whether there is anything to be found in the data at all. Only if you see that a line is not enough do you build the office.</p>
''', kw=['perceptron vs logistic regression', 'MLP vs linear models'])

K.lesson('maths', 'The maths, all in one place', f'''
<h3>Everything on one card</h3>
{fxs(fx('Neuron', 'a = &phi;(&Sigma;<sub>i</sub> w<sub>i</sub>x<sub>i</sub> + b)', 'Weighted sum, then activation.', key=True),
     fx('Layer in matrix form', '<b>h</b> = &phi;(W<b>x</b> + <b>b</b>)', 'Shape: W is (units out) by (units in).', key=True),
     fx('Number of parameters', 'n<sub>out</sub>(n<sub>in</sub> + 1) per dense layer', 'Weights plus one bias per unit.', key=True),
     fx('Binary cross entropy', 'L = &minus;[y ln &ycirc; + (1 &minus; y) ln(1 &minus; &ycirc;)]', 'Loss for a sigmoid output.', key=True),
     fx('Universal approximation', '|f(<b>x</b>) &minus; &Sigma;<sub>j</sub> v<sub>j</sub>&sigma;(<b>w</b><sub>j</sub> &middot; <b>x</b> + b<sub>j</sub>)| &lt; &epsilon; on a bounded set', 'Cybenko (1989): one hidden layer suffices, given enough units.'),
     fx('ReLU', 'max(0, z), slope 1 for z &gt; 0', 'No vanishing for positive inputs.'))}
<p>Count the weights once for yourself, because this comes up in every exam. A layer from 2 inputs to 32 neurons: each neuron has 2 weights and 1 bias, so 32 times 3 is 96. Then from 32 to 1: 32 weights and 1 bias, 33. Together 129. That is the number in the table above.</p>
{steps('Worked example: XOR with two ReLU units, built by hand', [
    'Hidden units h<sub>1</sub> = ReLU(x<sub>1</sub> + x<sub>2</sub>) and h<sub>2</sub> = ReLU(x<sub>1</sub> + x<sub>2</sub> &minus; 1). Output y = h<sub>1</sub> &minus; 2h<sub>2</sub>.',
    eq('(0, 0): h = (0, 0), y = 0'),
    eq('(0, 1) and (1, 0): h = (1, 0), y = 1'),
    eq('(1, 1): h = (2, 1), y = 2 &minus; 2 = 0'),
    'Two hidden units and three layers of arithmetic compute XOR exactly, which no single perceptron can.'])}
<p>This is XOR, built by hand with the bend. The first neuron counts how many switches are pressed: 0, 1, 1, 2. The second only wakes up when it is more than one: 0, 0, 0, 1. The end takes the first and subtracts the second twice. 0, 1, 1, 0. Go through all four rows with a finger. This is a complete neural network, and it fits on a beer mat.</p>
{deep('Why depth helps', '<p>The universal approximation theorem promises that one hidden layer is enough, but not that it is efficient. Some functions need exponentially many units in a shallow network yet only a modest number in a deep one. A classic example is the parity of n bits (XOR of all of them): a deep network can compute it with a number of units that grows in proportion to n, while a network with one hidden layer of threshold units needs a number that grows exponentially. Montufar and colleagues (2014) showed that deep ReLU networks can carve the input space into exponentially more linear regions than shallow ones with the same number of units. In practice depth also matches the structure of data such as images, where edges combine into parts and parts into objects.</p>')}
<p>The box answers the question of why one builds deep and not simply wide. Fold a sheet of paper once and cut off a corner, and you have two cuts. Fold it ten times, and one cut gives a thousand. Every layer folds the space once more. With width one adds cuts, with depth one multiplies them.</p>
<h3>A second example: the beehives of Galway</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the hills outside Galway Róisín has twelve beehives. The bees sometimes decide to move out, in a swarm, and then half the colony is gone. She would like to know two days beforehand. In every hive she has a thermometer and a small microphone, so two numbers: how warm it is and how loud the humming is.</p>
<p>Her nephew Cian draws the last three years. Red points are days before a swarm, blue ones all the others. &ldquo;They swarm when it&rsquo;s warm or loud,&rdquo; he thinks. A single neuron learns this from the data and gets 71 per cent right. That is not much, because blue alone would already have been 70.</p>
<p>Róisín looks at the drawing. &ldquo;Look, here. Warm and loud, that&rsquo;s a perfectly normal summer&rsquo;s day. They&rsquo;re working. And cool and quiet is a normal day as well.&rdquo; Then she points to the two other corners. &ldquo;Loud although it&rsquo;s cool. That&rsquo;s when they&rsquo;re restless. And warm but quiet, that&rsquo;s bad. That&rsquo;s when they&rsquo;re all hanging outside at the entrance and waiting.&rdquo; Cian stares at the paper. It is XOR. Two opposite corners belong together.</p>
<p>&ldquo;Your neuron can turn its line as long as it likes,&rdquo; he says to himself. He gives it a hidden layer with three neurons. After a few seconds 89 per cent. He looks at what the three are doing. One has specialised in &ldquo;louder than one would expect at this temperature&rdquo;, another in the opposite. Nobody had told them to. It was exactly Róisín&rsquo;s sentence.</p>
<p>&ldquo;Three,&rdquo; says Róisín. &ldquo;I&rsquo;ve got three neurons as well. One for the noise, one for the smell and one for the weather.&rdquo; &ldquo;And who&rsquo;s the boss?&rdquo; &ldquo;The one with the stings.&rdquo;</p>
<p>He is so pleased that he builds a second one with two layers of 200 neurons. On the three years it reaches 100 per cent. In May it reports a swarm eleven times in one week, and nothing happens. &ldquo;It knows the old summers by heart,&rdquo; says Róisín, &ldquo;but not the bees.&rdquo; They go back to the three neurons.</p>
<p>In June it reports hive 7 on a cool, overcast Tuesday. It is loud in there. Róisín goes and looks. She finds queen cells. The next morning she divides the colony into two hives, and nobody moves out.</p>
<h3>A wrong belief: a neural network thinks like a brain</h3>
<p>It has borrowed a word from there and little else. A brain learns what a giraffe is from one picture, runs on about as much power as a weak light bulb, and goes on learning its whole life. A network multiplies, adds and bends. What is astonishing is something else: how far one gets with multiplying, adding and bending, if one does it often enough and lets the numbers be corrected by their own mistakes.</p>
''', kw=['neuron formula', 'parameter count', 'cross entropy', 'universal approximation theorem', 'depth efficiency'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the picnic to the folded paper</h3>
{ladder(
    '<p>A neural network is many small calculators in layers. Each one adds up its inputs with weights and passes the result on, and training adjusts the weights until the answers come out right.</p>',
    '<p>Implement a perceptron and a small MLP in NumPy, choose activations, and train MLPs with scikit-learn.</p>',
    '<p>Explain linear separability and XOR, the perceptron convergence bound, why nonlinearity is needed, vanishing gradients, and universal approximation.</p>',
    '<p>Study depth separation results, the number of linear regions of ReLU networks, the loss landscape of overparameterised networks, and the neural tangent kernel.</p>')}
<p>At first there is a neuron that weighs things up and draws a line. Then you meet the square with the four corners and understand why one line is not enough. After that a hidden layer moves the points until it is enough after all. And in the end you know why there has to be a bend in between, and why depth multiplies and width only adds.</p>
{grow('Explain what a neural network is and why it needs hidden layers.',
      'Build and train small networks in NumPy and scikit-learn.',
      'Analyse capacity, activations and the theory of approximation.')}
''', kw=['beginner', 'expert', 'neural tangent kernel', 'linear regions'])

lc(1486, 'XOR Operation in an Array', 'xor-operation-in-an-array', 'e', 'Build each number and fold them with XOR', 'The numbers are start, start + 2, start + 4 and so on. XOR them one by one. XOR is the function a single perceptron cannot learn, so it is worth knowing well.', r"""
def xor_operation(n, start):
    out = 0
    for i in range(n):
        out ^= start + 2 * i
    return out
""", [('xor_operation(5, 0)', 8), ('xor_operation(4, 3)', 8)])
lc(2433, 'Find The Original Array of Prefix Xor', 'find-the-original-array-of-prefix-xor', 'm', 'XOR neighbouring prefixes to undo them', 'Because a ^ a = 0, the original value at i is pref[i] ^ pref[i &minus; 1]. Undoing a running combination step by step is the same idea as peeling layers back during backpropagation.', r"""
def find_array(pref):
    return [pref[0]] + [pref[i] ^ pref[i - 1] for i in range(1, len(pref))]
""", [('find_array([5, 2, 0, 3, 1])', [5, 7, 2, 3, 2]), ('find_array([13])', [13])])
lc(1442, 'Count Triplets That Can Form Two Arrays of Equal XOR', 'count-triplets-that-can-form-two-arrays-of-equal-xor', 'm', 'Equal XOR halves mean the whole range XORs to 0', 'a == b exactly when arr[i] ^ ... ^ arr[k] is 0, which means two prefix XORs are equal. For each such pair of prefix positions, every split point in between works. Turning a condition into a simpler hidden feature is what hidden layers do.', r"""
def count_triplets(arr):
    prefix = [0]
    for x in arr:
        prefix.append(prefix[-1] ^ x)
    total = 0
    for i in range(len(prefix)):
        for k in range(i + 1, len(prefix)):
            if prefix[i] == prefix[k]:
                total += k - i - 1
    return total
""", [('count_triplets([2, 3, 1, 6, 7])', 4), ('count_triplets([1, 1, 1, 1, 1])', 10)])
lc(421, 'Maximum XOR of Two Numbers in an Array', 'maximum-xor-of-two-numbers-in-an-array', 'm', 'Decide the answer one bit at a time, from the top', 'Try to set each bit of the answer from the highest down. Keep the set of prefixes of the numbers and check whether two prefixes XOR to the answer you want. Building a result greedily, bit by bit, mirrors how a deep network builds features layer by layer.', r"""
def find_maximum_xor(nums):
    best = 0
    for bit in range(31, -1, -1):
        best <<= 1
        prefixes = {x >> bit for x in nums}
        want = best | 1
        if any((want ^ p) in prefixes for p in prefixes):
            best = want
    return best
""", [('find_maximum_xor([3, 10, 5, 25, 2, 8])', 28), ('find_maximum_xor([14, 70, 53, 83, 49, 91, 36, 80, 92, 51, 66, 70])', 127)])
lc(1707, 'Maximum XOR With an Element From Array', 'maximum-xor-with-an-element-from-array', 'h', 'Sort queries by their limit and grow a binary trie', 'Answer queries in order of their limit m, inserting every number up to m into a trie of bits. For each query walk the trie, choosing the opposite bit whenever possible. Processing inputs in a clever order so that one structure serves every query is a common trick in efficient training pipelines.', r"""
def maximize_xor(nums, queries):
    nums = sorted(nums)
    order = sorted(range(len(queries)), key=lambda i: queries[i][1])
    trie, ans, j = {}, [-1] * len(queries), 0
    for qi in order:
        x, m = queries[qi]
        while j < len(nums) and nums[j] <= m:
            node = trie
            for bit in range(29, -1, -1):
                node = node.setdefault((nums[j] >> bit) & 1, {})
            j += 1
        if not trie:
            continue
        node, val = trie, 0
        for bit in range(29, -1, -1):
            b = (x >> bit) & 1
            if 1 - b in node:
                val |= 1 << bit
                node = node[1 - b]
            else:
                node = node[b]
        ans[qi] = val
    return ans
""", [('maximize_xor([0, 1, 2, 3, 4], [[3, 1], [1, 3], [5, 6]])', [3, 3, 7]), ('maximize_xor([5, 2, 4, 6, 6, 3], [[12, 4], [8, 1], [6, 3]])', [15, -1, 5])])

K.lesson('leetcode', 'LeetCode practice', leet('<p>XOR is the classic function a single neuron cannot compute, so this set is all about it: folding a sequence with XOR, undoing prefix XORs, turning equal halves into a zero range, and finding the largest XOR with greedy bits and a trie. The page gives only a hint. Solve on LeetCode first, then compare with the downloadable solution.</p>'),
         kw=['LeetCode', 'XOR', 'bit manipulation', 'prefix XOR', 'trie'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A neuron adds up weighted inputs and then bends the result. On its own it can only draw a straight line. A hidden layer gives a better view of the same data, in which a straight line is enough. Without the bend a hundred layers are worth as much as one. ReLU passes the corrections on undiminished, sigmoid swallows them. And larger is only better as long as the test data agree.</p>
{recap([
    'A <b>neuron</b> computes &phi;(<b>w</b> &middot; <b>x</b> + b). The <b>perceptron</b> uses a step function and fixes its mistakes by adding or subtracting the input.',
    'The perceptron converges when a line separates the classes, within (R/&gamma;)<sup>2</sup> mistakes, but it can never learn <b>XOR</b>.',
    'A <b>multilayer perceptron</b> adds hidden layers with nonlinear activations. Hidden units learn new features, and one hidden layer can approximate any continuous function.',
    '<b>ReLU</b> and <b>GELU</b> are the default hidden activations. Sigmoid and tanh saturate and cause <b>vanishing gradients</b>. Softmax turns scores into probabilities.',
    'scikit-learn’s <b>MLPClassifier</b> is a quick way to try networks on tabular data. Scale the inputs and watch the train and test gap.'],
    'Deep learning 1.2 explains backpropagation: how every weight gets its gradient.')}
<p>Something for today: take a small decision that you will make this evening, for example whether to cook or order something. Write down three things that speak for or against it, and give each a number between minus 3 and plus 3. Add them up. Then see whether you really do what the sum says. If not, you have forgotten an input, or it is an &ldquo;either or&rdquo;, and one neuron is not enough for you.</p>
{files('Three tasks: a single neuron, perceptron training, and the forward pass of a small MLP.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A single artificial neuron computes', ['A sorted list', 'An activation applied to a weighted sum of inputs plus a bias', 'The mean of its inputs', 'A random number'], 1, '&phi;(w &middot; x + b).', 'The building block of every network.')
K.quiz('e', 'The perceptron changes its weights when', ['Every time it sees a point', 'Only when its prediction is wrong', 'Only at the end', 'Never'], 1, 'Mistake driven.', '(y &minus; &ycirc;) is 0 for correct predictions.')
K.quiz('e', 'Which function can a single perceptron not learn?', ['AND', 'OR', 'XOR', 'NOT'], 2, 'Not linearly separable.', 'Minsky and Papert (1969).')
K.quiz('e', 'ReLU outputs', ['1 / (1 + e<sup>&minus;z</sup>)', 'max(0, z)', 'tanh(z)', 'z<sup>2</sup>'], 1, 'Zero for negatives.', 'The default hidden activation.')
K.quiz('m', 'Why do hidden layers need a nonlinear activation?', ['To run faster', 'Without one, stacked linear layers equal a single linear layer', 'To reduce memory', 'To avoid biases'], 1, 'W<sub>2</sub>W<sub>1</sub> is one matrix.', 'Nonlinearity lets the boundary curve.')
K.quiz('m', 'Sigmoid networks suffer from vanishing gradients because', ['Sigmoid is too fast', 'Its slope is at most 0.25 and near 0 for large inputs, and backprop multiplies slopes', 'It has no bias', 'It outputs negatives'], 1, 'Products of small numbers.', 'ReLU’s slope is 1 for positive inputs.')
K.quiz('m', 'The universal approximation theorem says', ['Deep networks always generalise', 'One hidden layer with enough units can approximate any continuous function on a bounded set', 'Training always finds the global minimum', 'Networks need no data'], 1, 'Representation, not learning.', 'It says nothing about how to find the weights.')
K.quiz('m', 'How many parameters does a dense layer from 784 inputs to 128 units have?', ['784', '100,352', '100,480', '128'], 2, 'Weights plus biases.', '784 &times; 128 + 128.')
K.quiz('m', 'Which output layer suits a 10 class problem?', ['ReLU', 'Softmax with cross entropy', 'Tanh', 'No activation with squared error'], 1, 'Probabilities summing to 1.', 'One output per class.')
K.quiz('h', 'The perceptron convergence theorem bounds the number of mistakes by', ['The number of points', '(R / &gamma;)<sup>2</sup>, with R the largest input norm and &gamma; the margin', 'The number of features', 'It gives no bound'], 1, 'Novikoff (1962).', 'Independent of how many points there are.')
K.quiz('h', 'A dead ReLU unit is one that', ['Outputs very large values', 'Outputs 0 for every input, so it gets no gradient and stops learning', 'Has no weights', 'Uses sigmoid'], 1, 'Stuck in the negative region.', 'Leaky ReLU or careful initialisation helps.')
K.quiz('h', 'Compared with logistic regression on the half moons data, an MLP with two hidden layers of 32 units', ['Is worse on test data', 'Fits the curved boundary better but shows a larger train and test gap', 'Is identical', 'Cannot be trained'], 1, '0.900 against 0.861 test accuracy.', 'More capacity, more risk of overfitting.')
K.quiz('x', 'In the style of an MIT 6.036 exam: a network computes y = W<sub>2</sub>(W<sub>1</sub>x + b<sub>1</sub>) + b<sub>2</sub> with no activation. Its decision boundary for classification is', ['Any curve', 'A single hyperplane', 'Two hyperplanes', 'A circle'], 1, 'Linear maps compose to a linear map.', 'Equivalent to one layer.')
K.quiz('x', 'In the style of a Stanford CS229 exam: why can depth be more efficient than width?', ['Deep networks have fewer layers', 'Some functions, such as n bit parity, need exponentially many units in one hidden layer but far fewer in a deep network', 'Width is not allowed', 'Depth removes the need for data'], 1, 'Depth separation.', 'Deep ReLU networks also make exponentially more linear regions.')

K.calc('e', 'Neuron with w = (0.5, &minus;1), b = 0.5, input x = (2, 1) and sigmoid activation. Output?', '0.622', 'z first, then &sigma;.', ['z = 1 &minus; 1 + 0.5 = 0.5.', '&sigma;(0.5) = 1/(1 + e<sup>&minus;0.5</sup>).', eq('1/1.607 = 0.622')], check=0.6225, tol=0.002)
K.calc('e', 'Perceptron with w = (0, 0), b = 0 sees x = (1, 2) with label 1 and predicts 0. Learning rate 1. New w<sub>2</sub>?', '2', 'w += (y &minus; &ycirc;)x.', ['y &minus; &ycirc; = 1.', 'w = (0, 0) + (1, 2).', eq('w<sub>2</sub> = 2')], check=2)
K.calc('m', 'Parameters in an MLP with layers 2, 32, 32, 1?', '1185', 'n<sub>out</sub>(n<sub>in</sub> + 1) per layer.', ['32 &times; 3 = 96.', '32 &times; 33 = 1056, then 1 &times; 33 = 33.', eq('96 + 1056 + 33 = 1185')], check=1185)
K.calc('m', 'Parameters in an MLP with layers 784, 128, 10?', '101770', 'Two dense layers.', ['128 &times; 785 = 100,480.', '10 &times; 129 = 1290.', eq('100,480 + 1290 = 101,770')], check=101770)
K.calc('m', 'Largest sigmoid slope multiplied over 5 layers?', '0.000977', '0.25<sup>5</sup>.', ['0.25<sup>2</sup> = 0.0625.', '0.0625<sup>2</sup> &times; 0.25.', eq('0.25<sup>5</sup> = 0.000977')], check=0.000977, tol=0.00001)
K.calc('m', 'Slope of tanh at z = 1?', '0.42', '1 &minus; tanh<sup>2</sup>.', ['tanh 1 = 0.7616.', 'Square: 0.580.', eq('1 &minus; 0.580 = 0.42')], check=0.42, tol=0.002)
K.calc('h', 'Perceptron data with largest input norm R = 2 and margin &gamma; = 0.5. Upper bound on mistakes?', '16', '(R/&gamma;)<sup>2</sup>.', ['R/&gamma; = 4.', 'Square it.', eq('16')], check=16)
K.calc('h', 'Softmax of logits (2, 1, 0). Probability of the first class?', '0.665', 'e<sup>2</sup> / (e<sup>2</sup> + e + 1).', ['e<sup>2</sup> = 7.389, e = 2.718.', 'Sum 11.107.', eq('7.389 / 11.107 = 0.665')], check=0.6652, tol=0.002)
K.calc('h', 'h<sub>1</sub> = ReLU(x<sub>1</sub> + x<sub>2</sub>), h<sub>2</sub> = ReLU(x<sub>1</sub> + x<sub>2</sub> &minus; 1), y = h<sub>1</sub> &minus; 2h<sub>2</sub>. Output for x = (1, 1)?', '0', 'Compute both units.', ['h<sub>1</sub> = 2.', 'h<sub>2</sub> = 1.', eq('y = 2 &minus; 2 = 0')], check=0)
K.calc('x', 'In the style of an MIT 6.036 problem: binary cross entropy for label y = 1 and prediction &ycirc; = 0.8?', '0.223', '&minus;ln &ycirc;.', ['Only the y ln &ycirc; term remains.', 'ln 0.8 = &minus;0.223.', eq('L = 0.223')], check=0.2231, tol=0.002)

K.assign('neuron', 'e', 'A single neuron',
         '<p>Write <code>neuron(x, w, b, act)</code> that returns &phi;(w &middot; x + b) rounded to 4 decimals, where act is "sigmoid", "tanh" or "relu".</p>',
         """
def neuron(x, w, b, act):
    # your code here
    pass
""", [('neuron([2, 1], [0.5, -1], 0.5, "sigmoid")', 0.6225), ('neuron([1, 1], [1, 1], -3, "relu")', 0.0), ('neuron([1, 0], [1, 0], 0, "tanh")', 0.7616)],
         """
import math


def neuron(x, w, b, act):
    z = sum(xi * wi for xi, wi in zip(x, w)) + b
    if act == "sigmoid":
        return round(1 / (1 + math.exp(-z)), 4)
    if act == "tanh":
        return round(math.tanh(z), 4)
    return round(float(max(0.0, z)), 4)
""", 'Weighted sum plus bias, then the chosen activation.', '<p>Returning a float from ReLU keeps the output type the same for every activation.</p>')
K.assign('perceptron_train', 'm', 'Train a perceptron',
         '<p>Write <code>perceptron_train(X, y, epochs)</code>. Start from zero weights and bias, visit the points in order, predict 1 when w &middot; x + b &gt; 0, and on a mistake add (y &minus; &ycirc;) times x to w and (y &minus; &ycirc;) to b. Stop early after an epoch with no mistakes. Return the list w followed by b, as one list.</p>',
         """
def perceptron_train(X, y, epochs):
    # your code here
    pass
""", [('perceptron_train([[0, 0], [0, 1], [1, 0], [1, 1]], [0, 0, 0, 1], 20)', [2, 1, -2]), ('perceptron_train([[0, 0], [0, 1], [1, 0], [1, 1]], [0, 1, 1, 1], 20)', [1, 1, 0])],
         """
def perceptron_train(X, y, epochs):
    w, b = [0] * len(X[0]), 0
    for _ in range(epochs):
        mistakes = 0
        for xi, t in zip(X, y):
            pred = 1 if sum(a * c for a, c in zip(w, xi)) + b > 0 else 0
            if pred != t:
                w = [a + (t - pred) * c for a, c in zip(w, xi)]
                b += t - pred
                mistakes += 1
        if mistakes == 0:
            break
    return w + [b]
""", 'Loop over epochs and points, update only on mistakes, and stop after a clean epoch.', '<p>These are the AND and OR gates. Both are linearly separable, so training stops well before 20 epochs.</p>')
K.assign('mlp_forward', 'm', 'Forward pass of a small MLP',
         '<p>Write <code>mlp_forward(x, W1, b1, W2, b2)</code>. W1 is a list of rows, one per hidden unit, and b1 a list of biases. Hidden units use ReLU. W2 is a list of rows, one per output, and b2 a list of biases, with no activation on the output. Return the outputs rounded to 4 decimals.</p>',
         """
def mlp_forward(x, W1, b1, W2, b2):
    # your code here
    pass
""", [('mlp_forward([1, 1], [[1, 1], [1, 1]], [0, -1], [[1, -2]], [0])', [0.0]), ('mlp_forward([0, 1], [[1, 1], [1, 1]], [0, -1], [[1, -2]], [0])', [1.0]), ('mlp_forward([2, -1], [[1, 0], [0, 1]], [0, 0], [[1, 1], [2, -1]], [0.5, 0])', [2.5, 4.0])],
         """
def mlp_forward(x, W1, b1, W2, b2):
    h = [max(0.0, sum(w * xi for w, xi in zip(row, x)) + b) for row, b in zip(W1, b1)]
    return [round(float(sum(w * hi for w, hi in zip(row, h)) + b), 4) for row, b in zip(W2, b2)]
""", 'Compute the hidden layer with ReLU, then the output layer without an activation.', '<p>The first two tests are the hand built XOR network from the maths lesson.</p>')

K.must('Neuron', 'a = &phi;(w &middot; x + b). Layer: h = &phi;(Wx + b). Parameters per layer n<sub>out</sub>(n<sub>in</sub> + 1).')
K.must('Perceptron', 'Step output, update w += &eta;(y &minus; &ycirc;)x on mistakes. Converges if separable, (R/&gamma;)<sup>2</sup> mistakes. Fails on XOR.')
K.must('MLP', 'Hidden layers with nonlinear activations learn features. Without &phi; layers collapse to one linear map.')
K.must('Universal approximation', 'One hidden layer, enough units, any continuous function on a bounded set. Depth is more efficient.')
K.must('Activations', 'ReLU or GELU hidden. Sigmoid slope &le; 0.25, saturates. Softmax for classes. Dead ReLU, leaky ReLU.')
K.must('In practice', 'Scale inputs, MLPClassifier(hidden_layer_sizes, alpha), compare with logistic regression, watch train and test gap.')

T = K.topic(
    slug='dl-neural-nets', topic='dl-neural-nets', step=(1, 'Neural network basics', 'dl-s1', 'Build neural networks from single neurons: perceptrons and multilayer networks, backpropagation, and the tricks that make deep networks train well.', 'Intermediate'),
    title='Neural networks: from perceptrons to MLPs', short='Neural networks', badge='1.1', minutes=50,
    lead='Start deep learning from one neuron: the perceptron and its learning rule, why it fails on XOR, multilayer networks with hidden layers, activation functions, and MLPs in scikit-learn.',
    desc='neuron, perceptron, perceptron learning rule, convergence theorem, XOR, linear separability, multilayer perceptron, hidden layer, universal approximation, activation functions, sigmoid, tanh, ReLU, GELU, softmax, vanishing gradient, MLPClassifier.',
    summary='Neurons, the perceptron and XOR, multilayer networks, activations and scikit-learn MLPs.',
    keywords=['neural network', 'perceptron', 'MLP', 'XOR', 'activation function', 'ReLU', 'sigmoid', 'softmax', 'universal approximation', 'MLPClassifier'],
    recap='<p>A neuron is a weighted sum and an activation. The perceptron learns straight boundaries only. Hidden layers with nonlinear activations learn features that bend the boundary, and ReLU keeps gradients alive.</p>',
    added='2026-11-13', leet=leet_items())
