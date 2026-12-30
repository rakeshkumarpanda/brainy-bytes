# NLP section, chapter 1.3: non-linearities. Source: FoVL lecture 1 slides "Non-linearities, old and new"
# (threshold units, logistic, tanh, hard tanh, tanh(z) = 2 logistic(2z) − 1, ReLU and the gradient at x < 0, leaky and
# parametric ReLU, swish arXiv 1710.05941, GELU arXiv 1606.08415 with x·logistic(1.702x), and "why they are needed":
# W1 W2 x = Wx, linear layers stretch and rotate space while non-linearities bend it).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, mat

K = Kit()

K.code('acts', r'''
# The activation functions from the slide, evaluated at a few inputs
import math
sig = lambda z: 1 / (1 + math.exp(-z))
acts = {
    "sigmoid": sig,
    "tanh": math.tanh,
    "hardtanh": lambda z: max(-1.0, min(1.0, z)),
    "relu": lambda z: max(0.0, z),
    "leaky": lambda z: z if z > 0 else 0.01 * z,
    "swish": lambda z: z * sig(z),
    "gelu": lambda z: z * sig(1.702 * z),
}
for name, f in acts.items():
    print(name.ljust(9), [round(f(z), 3) for z in (-2, -0.5, 0, 0.5, 2)])
''')

K.code('collapse', r'''
# Two linear layers without an activation are one linear layer in disguise
W1 = [[1, 2], [0, 1]]
W2 = [[2, 0], [1, 1]]
x = [3, 1]

def mv(M, v):
    return [sum(M[i][k] * v[k] for k in range(len(v))) for i in range(len(M))]

def mm(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]

print("two layers:", mv(W2, mv(W1, x)))
W = mm(W2, W1)
print("one layer W = W2 W1 =", W, "->", mv(W, x))
relu = lambda v: [max(0, t) for t in v]
print("with ReLU between:", mv(W2, relu(mv(W1, [-3, 1]))), "against", mv(W, [-3, 1]))
''')

K.lesson('why', 'Why a network needs a bend', f'''
<h3>Folding a paper boat</h3>
<p>You have a sheet of paper in front of you. You may turn it, push it to and fro, pull it longer if it were made of rubber. But you mustn&rsquo;t fold it. How are you going to make a boat out of it? You can&rsquo;t. However often you turn and push it, it stays a flat sheet. As soon as you are allowed to make one single fold, something becomes possible. With ten folds it is a boat, with forty a crane.</p>
<p>A neural network is made of layers. Each layer multiplies and adds. That is turning, stretching and pushing. If there is nothing else in it, you can put a hundred layers one behind the other and you still have a flat sheet. The activation function is the fold.</p>
{fxs(fx('Linear layers collapse', '<i>W</i>₂(<i>W</i>₁<b>x</b>) = (<i>W</i>₂<i>W</i>₁)<b>x</b> = <i>W</i><b>x</b>', 'Ten linear layers are still one linear layer, with ten times the compute.', key=True),
     fx('A layer with an activation', '<b>h</b> = f(<i>W</i><b>x</b> + <b>b</b>)', 'f is applied to each number separately. That one bend is what gives depth its power.'))}
<p>The first box says this with matrices. Two layers after each other can be multiplied together beforehand, and then they are only one. Ten layers can also be turned into one. You have paid for ten times the work and got nothing for it. The second box shows the remedy: after each layer every number is sent through a small bend. This is so little that you would overlook it in a program. And everything depends on it.</p>
{steps('Worked example: the collapse in numbers', [
    'W₁ = ' + mat([['1', '2'], ['0', '1']]) + ', W₂ = ' + mat([['2', '0'], ['1', '1']]) + ', x = (3, 1).',
    'W₁x = (5, 1), then W₂(5, 1) = (10, 6).',
    'W₂W₁ = ' + mat([['2', '4'], ['1', '3']]) + ' and (W₂W₁)x = (10, 6), the same answer.',
    eq('With ReLU between them, x = (−3, 1) gives (0, 1) after the first layer, so the output is (0, 1), not the linear (−2, 0)')])}
<p>You can also see it without any numbers. &ldquo;Double it and then add three&rdquo; and after that &ldquo;halve it and take away one&rdquo;. Whatever somebody gives you, at the end the number itself is left plus a half. Two steps have become one. As long as you only double, halve, add and take away, this always happens. But if you put in between &ldquo;and if it is below zero, make it zero&rdquo;, you can no longer put the steps together. You have to look at the number itself before you know what happens.</p>
<p>Check it with a pencil. The input is 3 and 1. The first layer makes 5 and 1 out of it, the second 10 and 6. Now multiply the two tables with each other beforehand and send 3 and 1 through once. 10 and 6 again. So the second layer was no use at all.</p>
<p>And then with the bend. The input is −3 and 1. After the first layer it is −1 and 1. The bend is called ReLU and makes a 0 out of everything negative. So 0 and 1, and at the end 0 and 1. Without the bend it would have been −2 and 0. Now the two layers do something that no single one could do.</p>
{code('collapse')}
<p>In the program there are both ways one under the other. The first two lines are the same. The last one isn&rsquo;t.</p>
{scene('folding paper', '<p>A linear layer can stretch, rotate or slide a sheet of paper but never fold it. Two red and blue patterns that are mixed up on the sheet stay mixed up. An activation folds the sheet along a line. After a few folds, points that were tangled can be separated with one straight cut. This is the slide line: linear layers stretch and rotate space, non-linearities bend it.</p>')}
<p>If you like thinking in pictures, stay with this one. Red and blue dots are mixed up on a sheet, the blue ones in the middle and the red ones around them. With a straight cut you can&rsquo;t separate them. Fold the sheet a few times in the right way, and the blue ones are suddenly all at one edge. Then one cut is enough. Everything that deep networks can do is made up of such folds.</p>
{ladder(
    '<p>Adding up and multiplying can only draw straight lines. To draw curves, each neuron needs a little bend. The bend is the activation function.</p>',
    '<p>Without activations an L layer network is the linear map W = W<sub>L</sub> … W₁. With them, a network with one hidden layer of enough units can approximate any continuous function on a bounded region (the universal approximation theorem).</p>',
    '<p>The theorem says nothing about how many units are needed or whether gradient descent finds them. Depth helps because composing bends multiplies the number of linear pieces: a ReLU network of depth L can produce a number of regions that grows exponentially with L.</p>',
    '<p>Activation choice interacts with initialisation (He for ReLU, Glorot for tanh), with normalisation and with the loss landscape. Smooth gates such as GELU and SwiGLU are standard in transformers, and research still compares them by trainability more than by expressive power.</p>')}
{note('More non-linear layers give more expressive power but also harder optimisation and a higher risk of overfitting. The slide closes with exactly this warning.', 'warn')}
<p>How many folds are needed? There is a famous theorem that says: with a single layer of folds you can copy any curve as exactly as you like. That sounds as if nobody would need more than one layer. But the theorem doesn&rsquo;t say how many folds this layer needs. It can be a million. If you fold in several layers, each new fold goes through all the sheets that are already lying on top of each other. Fold a sheet of paper in half three times, and one single cut goes through eight sheets at once. This is why several thin layers get further than one that is very wide.</p>
<p>You could now think: then as many folds as possible. But a crane that has been folded four hundred times can no longer be pulled apart by anybody. Each additional layer makes training more difficult, and a network that is too large just learns the examples by heart. We will come back to this in the later chapters.</p>
''', kw=['non-linearity', 'activation', 'linear collapse', 'universal approximation', 'depth'])

K.lesson('classic', 'Threshold, sigmoid, tanh and hard tanh', f'''
<h3>Four kinds of light switch</h3>
<p>In an old house there is a switch in the cellar that only knows on and off. In the living room there is a dimmer. You turn it, and it gets brighter evenly, but at the end it hardly changes any more. In the bedroom there is one that can also do &ldquo;darker than dark&rdquo;, let&rsquo;s say it has a middle position from which it goes both ways. And in the workshop somebody has built one that goes up in a straight line and then stops with a clunk.</p>
<p>These are the four oldest activation functions: threshold, sigmoid, tanh and hard tanh.</p>
<p>The first artificial neurons had the switch from the cellar. Above a certain sum they said 1, otherwise 0. It works, but it can&rsquo;t be trained. Remember the feet in the fog. On a switch it is flat everywhere, apart from one single step. Your feet feel nothing. They don&rsquo;t know which way to go.</p>
<p>So people took the dimmer. It has a slope everywhere, even if it is a small one.</p>
{fxs(fx('tanh from the sigmoid', 'tanh(z) = 2σ(2z) − 1', 'Four times as steep at 0 (slope 1 against 0.25) and centred on zero.', key=True),
     fx('Slopes', 'σ′ = σ(1 − σ) &nbsp;&nbsp; tanh′ = 1 − tanh²', 'Both shrink toward 0 for large |z|: the saturation problem.'),
     fx('Hard tanh', 'hardtanh(z) = −1 for z < −1, z in between, 1 for z > 1', 'Straight pieces instead of curves, so no exponentials are needed.'))}
<p>The first box shows that tanh and the sigmoid are relatives. Take the S, press it together to half the width, stretch it to twice the height and push it down by one. Then it goes from −1 to 1 and passes through 0 in the middle. Half the width and twice the height together make it four times as steep in the middle. The slope there is 1 instead of a quarter.</p>
<p>The second box gives the slopes. Both have a problem that already turned up in the last chapter. Far out they become flat. A neuron that ends up out there gets practically no signal. This is called saturation, as with a sponge that can&rsquo;t take up any more.</p>
{viz('activations')}
<p>It is worth remembering what the slope is used for. On the way forwards you only need the curve. On the way back, when the blame is shared out, you need the dashed line. It says how much of the blame a neuron passes on. If it is high, the message gets through. If it is at zero, everything stops here, and all the layers before it don&rsquo;t find out anything. So when you compare activation functions, look at the dashed line first and not at the solid one.</p>
<p>You see the curve itself, and dashed its slope. Set the sigmoid and push the input to 5. The output is 0.993, but the slope only 0.0066. That is one fortieth of what it has in the middle. Then compare sigmoid and tanh at 0. After that choose the threshold. The dashed line is at 0 everywhere. This is what &ldquo;can&rsquo;t learn&rdquo; looks like as a picture.</p>
{table(['Unit', 'Range', 'Good', 'Problem'], [['Threshold', '0 or 1', 'Simple', 'Slope 0, no learning'], ['Sigmoid', '(0, 1)', 'Probability reading', 'Saturates, outputs always positive'], ['tanh', '(−1, 1)', 'Zero centred, faster convergence', 'Saturates, needs exponentials'], ['Hard tanh', '[−1, 1]', 'Cheap to compute', 'Flat outside [−1, 1]']])}
<p>There is something in the table that sounds harmless: &ldquo;outputs always positive&rdquo;. Why should that be bad? Imagine that you want to steer a car, but you can either only turn both wheels to the right or both to the left. To get straight ahead to the right you have to drive in zigzags. This happens to the weights if everything that comes in has the same sign. With tanh some are positive and some negative, and each weight can go its own way. This is why it was preferred inside the network for a long time.</p>
{steps('Check the identity at z = 0.5', [
    'σ(2 × 0.5) = σ(1) = 0.73106.',
    '2 × 0.73106 − 1 = 0.46212.',
    eq('tanh 0.5 = 0.46212, the same number')])}
{note('Sigmoid outputs are always positive, so the gradients of all weights into the next neuron share one sign. Updates zig-zag. tanh avoids this, which is why it was preferred in hidden layers.', 'tip')}
<p>Do the calculation once. It is good to have seen with your own eyes that the two are really the same function, only in different clothes.</p>
''', kw=['threshold unit', 'sigmoid', 'tanh', 'hard tanh', 'saturation', 'zero centred'])

K.lesson('modern', 'ReLU and its smooth successors', f'''
<h3>The tap that is simply off or on</h3>
<p>For years people had been thinking up finer and finer dimmers. Then somebody took the simplest thing you could imagine. If the number is negative, make 0 out of it. If it is positive, let it through as it is. That is all. It is called ReLU, and it made deep networks possible.</p>
<p>Why is something so plain better? Think of a message that is passed on through twenty people. If each of them only says a quarter of what they heard, nothing arrives at the end. One quarter twenty times in a row is about one millionth of a millionth. That is what happens with the slope of the sigmoid on the way back through twenty layers. ReLU passes on everything. Its slope is exactly 1 as long as the number is positive. The twentieth person hears the same as the first.</p>
<p>There is something else that is nice about it. For each input about half of the neurons say 0. They have nothing to say to this example and keep quiet. The others speak. For the next input it is a different half. In this way the network has a small team for each kind of input, without anybody having divided it up. With the sigmoid everybody always talks a bit.</p>
<p>Besides, it is cheap. A comparison, done. No powers of e.</p>
{fxs(fx('ReLU and leaky ReLU', 'ReLU(z) = max(z, 0) &nbsp;&nbsp; leaky(z) = z for z &gt; 0, a·z otherwise', 'Leaky ReLU keeps a small slope a (for example 0.01). Parametric ReLU learns a.', key=True),
     fx('Swish', 'swish(z) = z · σ(z)', 'A soft gate between 0 and 1 multiplies the input. Ramachandran and others, arXiv 1710.05941.'),
     fx('GELU', 'GELU(z) = z · P(X ≤ z), X ~ N(0, 1) &nbsp; ≈ z · σ(1.702 z)', 'Scales z by how likely a standard normal is to be below it. Used in BERT and RoBERTa. arXiv 1606.08415.', key=True))}
<p>But it has a weak point. On the negative side it is flat. If a neuron has ended up there for all the examples, it always gives out 0, and its slope is always 0. It gets no signal any more that could bring it back. It is dead. If the learning rate is much too large, this can happen to a large part of a network.</p>
<p>A leak helps. Instead of 0 a hundredth of it is let through. Not much, but enough for a sign of life to get through. This is the leaky ReLU.</p>
<p>You could ask why a corner should be a problem at all. ReLU has a sharp bend at 0. To the left of it the slope is 0 and to the right it is 1, and exactly at 0 nobody can say what it is. In practice this hardly matters, because a number is hardly ever exactly 0, and the program simply takes one of the two. But if you go down a mountain with a sharp edge, you jump to and fro across it. On a rounded one you glide over. With very large networks that are trained for months this makes a small difference.</p>
<p>The two others are softer. Swish multiplies the number by its own sigmoid. You can read it as a doorkeeper who decides how far to open the door for each number. For large ones all the way, for very negative ones hardly at all, and in between a bit. GELU does nearly the same with a different curve.</p>
{code('acts')}
<p>Go through the output line by line. ReLU turns −2 into 0, leaky into −0.02. With swish −2 becomes −0.238, and with GELU −0.064. And at −0.5? Swish gives −0.189, GELU −0.15. So these two don&rsquo;t go straight to 0 on the left but dip a little below it and come up again. On the right all of them are nearly the same as ReLU.</p>
<p>Try it out in the animation in the lesson before. Choose GELU and compare it with ReLU, and put the input at −0.5. The curve dips below zero there. This looks like a mistake, but it is intended. A small negative number isn&rsquo;t simply thrown away but passed on a little. And since the curve goes down and up again there, it even has a slope that points in the other direction. A neuron that is slightly on the wrong side therefore always feels something.</p>
{table(['z', '−2', '−0.5', '0', '0.5', '2'], [['ReLU', '0', '0', '0', '0.5', '2'], ['leaky (a = 0.01)', '−0.02', '−0.005', '0', '0.5', '2'], ['swish', '−0.238', '−0.189', '0', '0.311', '1.762'], ['GELU (approx.)', '−0.064', '−0.150', '0', '0.350', '1.936']])}
{deep('why transformers moved to smooth gates', '<p>ReLU variants solved gradient flow, but their kink at 0 makes the loss surface less smooth. Swish and GELU behave like ReLU for large |z| and bend smoothly near 0, even passing small negative values. Gated linear units such as SwiGLU multiply one projection by a swish of another and are now standard in large language models. The gain is a small but consistent improvement in training stability and final loss.</p>')}
<p>If you look into the large language models of today, you hardly ever find a pure ReLU any more. BERT has GELU. Many newer ones have SwiGLU, that is a swish that works as a doorkeeper for a second set of numbers. Nobody can prove that this must be better. It was tried out, and it was a tiny bit better every time. When something costs many millions to train, a tiny bit is a lot.</p>
{note('Expect "what is the gradient of ReLU for x &lt; 0?" Answer 0. Expect also "why tanh over sigmoid in hidden layers?" Answer: zero centred and stronger slope.', 'exam')}
<h3>Which one should you take</h3>
<p>And one more piece of practical advice. If a deep network with ReLU gets stuck, count how many neurons always give out 0. It takes three lines of code. If it is a lot of them, the learning rate was probably too high at some point, and one single huge step pushed them all over the edge. Begin again with a smaller one. Changing the function to one with a leak is the second remedy, not the first.</p>
<p>If you are building something yourself: inside the network ReLU, or GELU if it is a transformer. At the end it depends on the question. If it is yes or no, a sigmoid, because you want a number between 0 and 1. If it is one of many, a softmax, which comes in chapter 2.2. If it is any number, such as a price, nothing at all. The memory cells in chapter 3.3 still use tanh and sigmoid, and for a good reason. There the sigmoid is really used as a valve.</p>
<h3>A second example: the locks on the canal at Giethoorn</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Giethoorn in the Netherlands has canals instead of streets. At the edge of the village there is a row of six small weirs, one behind the other, with which the water is led from the high meadow to the vegetable garden. Aaltje has inherited it from her aunt. It has a fault: when somebody down in the garden pulls on the cord that is supposed to mean &ldquo;more water&rdquo;, nothing happens at the top.</p>
<p>Her neighbour Wubbo has a look at it. On each weir there is a wooden arm with a string to the next one. If you pull on the bottom one, the arm moves. But each arm only passes on a part of it. He measures. Ten centimetres at the bottom, two and a half at the next, then half a centimetre. &ldquo;At the fourth it&rsquo;s a trembling,&rdquo; he says. &ldquo;And at the sixth?&rdquo; &ldquo;It doesn&rsquo;t know anything about it.&rdquo;</p>
<p>&ldquo;And if I pull harder?&rdquo; &ldquo;Then the bottom one hits the stop, and that&rsquo;s that.&rdquo; He shows her. The arms are rounded at the ends, so that nothing breaks. In the middle they move well, at the end hardly at all. Somebody had meant it kindly.</p>
<p>They build new ones. Quite simple, a straight lever that passes on exactly as much as it receives. And because the water should never flow backwards, they put a flap on it that closes when it is pushed the wrong way. Now Aaltje pulls at the bottom, and at the top the weir opens by ten centimetres. She does it five times because it is so nice.</p>
<p>After a week the third weir no longer does anything. The flap has closed and stays closed, because no water comes against it any more that could push it open. &ldquo;It&rsquo;s dead,&rdquo; says Aaltje. Wubbo takes his knife and cuts a small notch in the flap, as wide as a finger. A trickle runs through. The next morning it is moving again.</p>
<p>&ldquo;Is it leaking now?&rdquo; asks her aunt on the phone. &ldquo;A bit,&rdquo; says Aaltje. &ldquo;On purpose.&rdquo;</p>
<h3>A wrong belief: the more complicated the curve, the cleverer the network</h3>
<p>The history shows the opposite. The step from sigmoid to ReLU was a step to something simpler, and it brought more than all the refinements before it. A single bend isn&rsquo;t clever. The clever thing comes about because there are millions of them one behind the other. So if your network isn&rsquo;t learning, don&rsquo;t look for the fault in the activation function first. Usually it is the learning rate, the data or a mistake in the program.</p>
<h3>What you should take with you</h3>
<p>Without a bend a hundred layers are only one. The threshold can&rsquo;t be trained because it has no slope. Sigmoid and tanh can be, but become flat at the edges, and tanh is four times as steep in the middle and centred on 0. ReLU passes on everything that is positive and so keeps the signal alive through many layers, but its neurons can die. A leak helps against that. Swish and GELU are the gentle versions, and they are in most of today&rsquo;s language models.</p>
<p>Something for today: take a strip of paper and draw a zigzag line on it that should come out. Then try to make it with nothing but straight strips of card that you are allowed to stop at one end. Count how many you need. That many ReLUs would be needed in a network for this line.</p>
''', kw=['ReLU', 'dead neuron', 'leaky ReLU', 'swish', 'GELU', 'transformers'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'ReLU(−3) equals', ['−3', '0', '3', '1'], 1, 'max(z, 0).', 'Negative inputs become 0.')
K.quiz('e', 'Which function outputs values between −1 and 1?', ['sigmoid', 'ReLU', 'tanh', 'threshold'], 2, 'Zero centred.', 'tanh ranges over (−1, 1).')
K.quiz('e', 'Without activation functions, a deep network is', ['more powerful', 'equivalent to a single linear layer', 'unable to run', 'a decision tree'], 1, 'W₂W₁ = W.', 'A product of matrices is one matrix.')
K.quiz('e', 'Why did threshold units fail for learning?', ['They are too slow', 'Their slope is 0, so there is no gradient', 'They output negative numbers', 'They need a GPU'], 1, 'Flat steps.', 'Gradient descent needs a non-zero slope.')
K.quiz('m', 'The gradient of ReLU for x &lt; 0 is', ['1', '0', 'x', 'undefined everywhere'], 1, 'The slide question.', 'The function is flat there.')
K.quiz('m', 'tanh(z) can be written as', ['σ(z) − 1', '2σ(2z) − 1', 'σ(z)²', '1 − σ(z)'], 1, 'Rescale and shift the sigmoid.', 'tanh is a stretched sigmoid with range (−1, 1).')
K.quiz('m', 'A "dead" ReLU neuron is one that', ['outputs 1 always', 'has a negative input for every example, so it never updates', 'has a large bias', 'uses tanh'], 1, 'Slope 0 for all data.', 'With zero slope on every example no gradient reaches its weights.')
K.quiz('m', 'GELU is most associated with', ['LeNet', 'BERT and RoBERTa', 'word2vec', 'HMM taggers'], 1, 'Transformers.', 'BERT style models use GELU in their feed forward layers.')
K.quiz('h', 'Leaky ReLU differs from ReLU because it', ['is bounded', 'keeps a small slope for negative inputs', 'is smooth at 0', 'outputs probabilities'], 1, 'a·z for z &lt; 0.', 'The small slope lets a stuck neuron recover.')
K.quiz('h', 'The universal approximation theorem guarantees that', ['training always succeeds', 'a wide enough one hidden layer network can approximate a continuous function on a bounded region', 'deep is always better than wide', 'ReLU is optimal'], 1, 'Existence, not learnability.', 'It says such weights exist, not that gradient descent finds them.')
K.quiz('h', 'Why were sigmoid outputs a problem in hidden layers?', ['They are negative', 'They are always positive, which biases updates and makes them zig-zag', 'They are not differentiable', 'They are too fast'], 1, 'Slide: outputs always positive.', 'All inputs to the next layer have the same sign.')
K.quiz('x', 'A ReLU network maps the input space into pieces on which it is', ['constant', 'linear', 'quadratic', 'random'], 1, 'Each unit is on or off.', 'With the on and off pattern fixed, the network is a linear map, so it is piecewise linear.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'What is ReLU(2.5)?', '2.5', 'max(z, 0).', ['2.5 is positive.', 'ReLU keeps positive values.', eq('ReLU(2.5) = 2.5')], check=2.5, tol=1e-9)
K.calc('e', 'Leaky ReLU with a = 0.01 at z = −2. Two decimals.', '-0.02', 'a × z.', ['z is negative.', '0.01 × (−2).', eq('−0.02')], check=-0.02, tol=1e-9)
K.calc('e', 'Compute tanh(0.5) through 2σ(1) − 1. Four decimals.', '0.4621', 'σ(1) = 0.73106.', ['σ(1) = 1 ÷ (1 + e<sup>−1</sup>) = 0.73106.', '2 × 0.73106 = 1.46212.', eq('1.46212 − 1 = 0.4621')], check=0.46211715726000974, tol=5e-5)
K.calc('m', 'What is the slope of tanh at 0?', '1', '1 − tanh² 0.', ['tanh 0 = 0.', '1 − 0² = 1.', eq('tanh′(0) = 1, four times the sigmoid’s 0.25')], check=1, tol=1e-9)
K.calc('m', 'Swish at z = 1 (z · σ(z)). Four decimals.', '0.7311', 'σ(1) = 0.73106.', ['σ(1) = 0.73106.', 'Multiply by z = 1.', eq('swish(1) = 0.7311')], check=0.7310585786300049, tol=5e-5)
K.calc('m', 'GELU approximation at z = 1, z · σ(1.702z). Four decimals.', '0.8458', 'σ(1.702).', ['1.702 × 1 = 1.702.', 'σ(1.702) = 1 ÷ (1 + e<sup>−1.702</sup>) = 0.84580.', eq('GELU(1) ≈ 0.8458')], check=0.8457957659328212, tol=5e-5)
K.calc('m', 'W₁ = ((1, 2), (0, 1)), W₂ = ((2, 0), (1, 1)). What is the top left entry of W₂W₁?', '2', 'Row 1 of W₂ times column 1 of W₁.', ['Row (2, 0), column (1, 0).', '2 × 1 + 0 × 0.', eq('2')], check=2, tol=1e-9)
K.calc('h', 'Same matrices: the bottom right entry of W₂W₁?', '3', 'Row 2 of W₂ times column 2 of W₁.', ['Row (1, 1), column (2, 1).', '1 × 2 + 1 × 1.', eq('3, so W₂W₁ = ((2, 4), (1, 3))')], check=3, tol=1e-9)
K.calc('h', 'A layer maps 300 inputs to 100 units with a bias. How many parameters?', '30100', 'Weights plus biases.', ['Weights 300 × 100 = 30,000.', 'Biases 100.', eq('30,100')], check=30100, tol=1e-9)
K.calc('h', 'How many times steeper is tanh than the sigmoid at z = 0?', '4', 'Compare 1 with 0.25.', ['tanh′(0) = 1.', 'σ′(0) = 0.25.', eq('ratio 4')], check=4, tol=1e-9)
K.calc('x', 'A signal passes back through 6 sigmoid layers, each at its best slope 0.25, with weights of size 1. By what factor is the gradient multiplied? Scientific notation.', '2.44e-4', '0.25⁶.', ['Each layer multiplies by σ′ × w = 0.25.', '0.25⁶ = 1 ÷ 4096.', eq('2.44 × 10⁻⁴. With ReLU on active units the factor would be 1')], check=0.25 ** 6, tol=5e-7)

# ---------------------------------------------------------------- assignments
K.assign('acts', 'e', 'Write the activations',
         '<p>Write <code>relu(z)</code>, <code>leaky(z, a)</code>, <code>hardtanh(z)</code> and <code>swish(z)</code>. Return floats. Round swish to 4 decimals.</p>',
         '''
import math

def relu(z):
    pass

def leaky(z, a):
    pass

def hardtanh(z):
    pass

def swish(z):
    pass
''', [('relu(-3.0)', 0.0), ('relu(2.5)', 2.5), ('leaky(-2.0, 0.01)', -0.02), ('hardtanh(3.0)', 1.0), ('hardtanh(-0.4)', -0.4), ('swish(1.0)', 0.7311)],
         '''
import math

def relu(z):
    return max(0.0, z)

def leaky(z, a):
    return z if z > 0 else a * z

def hardtanh(z):
    return max(-1.0, min(1.0, z))

def swish(z):
    return round(z / (1 + math.exp(-z)), 4)
''', 'Each is one line.', '<p>swish(z) = z · σ(z) = z ÷ (1 + e<sup>−z</sup>).</p>')
K.assign('slope', 'm', 'Slopes by finite differences',
         '<p>Write <code>slope(f, z)</code> that estimates f′(z) with the central difference (f(z + h) − f(z − h)) ÷ 2h, h = 1e-5, rounded to 4 decimals. Use it to confirm σ′(0) = 0.25 and tanh′(0) = 1.</p>',
         '''
import math

def slope(f, z):
    pass
''', [('slope(math.tanh, 0.0)', 1.0), ('slope(lambda x: 1 / (1 + math.exp(-x)), 0.0)', 0.25), ('slope(lambda x: max(0.0, x), 2.0)', 1.0)],
         '''
import math

def slope(f, z):
    h = 1e-5
    return round((f(z + h) - f(z - h)) / (2 * h), 4)
''', 'Central differences are accurate to about h².', '<p>Gradient checking compares backpropagation with this estimate to catch bugs.</p>')
K.assign('collapse', 'h', 'Collapse a stack of linear layers',
         '<p>Write <code>collapse(layers)</code>. layers is a list of matrices [W₁, W₂, …] applied in that order to a column vector. Return the single matrix W that does the same job.</p>',
         '''
def collapse(layers):
    pass
''', [('collapse([[[1, 2], [0, 1]], [[2, 0], [1, 1]]])', [[2, 4], [1, 3]]), ('collapse([[[1, 0], [0, 1]]])', [[1, 0], [0, 1]]), ('collapse([[[1, 2, 3]], [[2], [1]]])', [[2, 4, 6], [1, 2, 3]])],
         '''
def collapse(layers):
    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]
    W = layers[0]
    for L in layers[1:]:
        W = mm(L, W)
    return W
''', 'Later layers multiply from the left: W = W<sub>L</sub> … W₂W₁.', '<p>The third test maps 3 numbers to 1 and back to 2, still one matrix of shape 2 × 3.</p>')

K.must('Why', 'Without activations W₂W₁x = Wx: depth adds nothing. Non-linearities bend space and make networks universal function approximators.')
K.must('Classic units', 'Threshold (no gradient), sigmoid (0, 1), tanh = 2σ(2z) − 1 in (−1, 1), hard tanh. Sigmoid and tanh saturate.')
K.must('ReLU', 'max(z, 0). Slope 1 for z &gt; 0 and 0 for z &lt; 0 (dead neurons). Leaky and parametric ReLU keep a small negative slope.')
K.must('Smooth gates', 'swish = z·σ(z), GELU = z·Φ(z) ≈ z·σ(1.702z), used in BERT and RoBERTa.')
K.must('Trade off', 'More non-linear layers mean more expressive power but harder optimisation and overfitting risk.')

T = K.topic(
    slug='activation-functions', topic='nn-activations', step=(1, 'Neurons and learning', 'nn-learn', 'See how a model learns: costs, gradient descent, one neuron with a sigmoid, backpropagation by the chain rule and the activation functions that make deep networks work.', 'School and college'),
    title='Activation functions: why networks need a bend', short='Activations', badge='1.3', minutes=30, added='2026-11-01',
    lead='See why stacked linear layers collapse into one, and compare threshold, sigmoid, tanh, hard tanh, ReLU, leaky ReLU, swish and GELU by their shape and their slope.',
    desc='Why non-linearities are needed, the collapse W₂W₁x = Wx, threshold units, sigmoid, tanh and the identity tanh(z) = 2σ(2z) − 1, hard tanh, ReLU and dead neurons, leaky and parametric ReLU, swish and GELU.',
    summary='Why networks need non-linear activations, and how the classic and modern ones compare.',
    keywords=['activation function', 'sigmoid', 'tanh', 'ReLU', 'leaky ReLU', 'GELU', 'swish', 'non-linearity'],
    recap='<p>Activations put a bend into each neuron. Without them a deep network is one matrix. Old units saturate and starve learning of gradient. ReLU keeps gradients alive for positive inputs, and smooth gates like GELU power transformers.</p>')
