# NLP section, chapter 1.1: from regression to learning by gradient descent. Source: FoVL lecture 1 (the pats and
# wags data, w = 0.25 and b = 0.68, the cost function, the NN() = b teaching model with cost (b − 4)², slope and
# learning rate, the 3D cost bowl, partial derivatives) and the lecture 5 recording (the tanh derivative question and
# "does a negative gradient always lower the cost").
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, mat

HESS = mat([['42', '14'], ['14', '6']])
HGEN = mat([['∑x²', '∑x'], ['∑x', 'n']])

K = Kit()

K.code('cost', r'''
# Cost of a straight line model on the pats and wags data from the lecture
data = [(1, 2), (2, 4), (4, 5)]

def cost(w, b):
    total = 0.0
    for x, y in data:
        pred = w * x + b
        total += (pred - y) ** 2
    return total

print("w=0.25 b=0.68 ->", round(cost(0.25, 0.68), 4))
print("w=1.00 b=1.37 ->", round(cost(1.00, 1.37), 4))
print("w=13/14 b=1.5 ->", round(cost(13 / 14, 1.5), 4))
''')

K.code('gd', r'''
# Gradient descent on the teaching model NN() = b with target 4
b, lr = 0.0, 0.1
for step in range(1, 9):
    slope = 2 * (b - 4)          # d cost / d b
    b = b - lr * slope
    print(step, "b =", round(b, 4), "cost =", round((b - 4) ** 2, 4))
''')

K.code('gd2', r'''
# Gradient descent on both w and b at once (partial derivatives)
data = [(1, 2), (2, 4), (4, 5)]
w, b, lr = 1.0, 1.37, 0.02
for step in range(1, 6):
    dw = sum(2 * (w * x + b - y) * x for x, y in data)
    db = sum(2 * (w * x + b - y) for x, y in data)
    w, b = w - lr * dw, b - lr * db
    c = sum((w * x + b - y) ** 2 for x, y in data)
    print(step, round(w, 4), round(b, 4), "cost", round(c, 4))
''')

K.lesson('fit', 'A model is a guess with knobs', f'''
<h3>The shower in a strange bathroom</h3>
<p>You are staying in a hotel for the first time. You get into the shower, and there are two knobs. One is for how hot, one is for how much. The first try: ice-cold. You turn. Too hot. You turn back a little. After four or five goes it is right. Nobody gave you instructions. You turned something, felt how wrong it was, and turned it a bit further.</p>
<p>This is what learning is for a machine. This isn&rsquo;t meant as a comparison for children that will be taken back later. It is exactly that. There are knobs, there is a number that says how wrong it is, and you turn until it gets small. In the large language models of today there are hundreds of thousands of millions of knobs. But the way of turning is the one from this chapter.</p>
<p>In the lecture it begins with dogs. Somebody pats a dog and counts how often it wags its tail. One pat, two wags. Two pats, four wags. Four pats, five wags. Three dogs, three numbers. And the question: how often will a dog wag if it is patted three times?</p>
<p>The simplest answer that you can think of is a straight line.</p>
{fxs(fx('Linear model', 'wags(pats) = <i>w</i> · pats + <i>b</i>', '<i>w</i> is the weight (how steep), <i>b</i> is the bias (where the line starts at pats = 0).'))}
<p>Two knobs. The first, w, says how many wags are added for each pat. This is how steep the line is. The second, b, says how often the dog wags all by itself, without anybody patting it. There the line begins.</p>
{viz('regline')}
<p>What does it mean to &ldquo;have&rdquo; a model? In this case, two numbers. If you want to pass on to somebody what you have learned from the three dogs, you don&rsquo;t send them the dogs. You send them &ldquo;0.93 and 1.5&rdquo;. They can then say for any number of pats how often the tail will wag, even for three pats, which nobody ever tried out. With large models it is the same. What you download is a very long list of numbers. The texts they learned from aren&rsquo;t in it.</p>
<p>Now you are standing in the shower. The three dots are the dogs. At the beginning the knobs are anywhere, 0.25 and 0.68. The line is far below the dots. The red bars show how much is missing at each one. Turn the first control up. The line gets steeper, the bars get shorter. Then the second. At some point it stops getting better, whatever you turn.</p>
<p>This was easy because you can see the whole picture. The machine doesn&rsquo;t see it. It sees three pairs of numbers. How it still finds the right place is what the next three lessons are about.</p>
{scene('a taxi fare app', '<p>A taxi app predicts the fare from distance. Fare = rate × km + base fare. The rate is <i>w</i> and the base fare is <i>b</i>. The app learns both from thousands of past trips, exactly the way this lesson learns <i>w</i> and <i>b</i> from three dogs.</p>')}
<p>With the taxi you know the two knobs from the display. The basic charge is there before you have driven a single metre. That is b. And for each kilometre the same amount is added. That is w. If somebody only gave you the receipts from a hundred journeys, you could work out both of them without ever asking the driver.</p>
{ladder(
    '<p>A model is a rule with dials. You turn the dials until the rule gives answers close to the real ones. Here the dials are <i>w</i> and <i>b</i>.</p>',
    '<p>Linear regression fits ŷ = <i>w</i>x + <i>b</i> by minimising squared error. With one input it has a closed form, but we learn it by gradient descent because that method also works for neural networks with millions of weights.</p>',
    '<p>The squared error cost is a convex quadratic in (<i>w</i>, <i>b</i>), so it has one minimum. Its Hessian, 2 times the matrix of ∑x², ∑x and n, sets the curvature and with it the largest safe learning rate.</p>',
    '<p>Neural language models are the same story at scale: a parametric function, a differentiable loss (cross entropy instead of squared error) and stochastic gradient methods. Research studies why non-convex losses of huge networks are still easy to optimise in practice.</p>')}
''', kw=['linear regression', 'weight', 'bias', 'model', 'prediction', 'pats and wags'])

K.lesson('cost', 'A cost function scores a guess', f'''
<h3>How far off were the arrows</h3>
<p>A child is shooting at a target with a toy bow. Three arrows. The first is 37 centimetres too high, the second 63 too low, the third 37 too high. How good was that?</p>
<p>You could add it up: 37 minus 63 plus 37 is 11. Nearly perfect! But that is nonsense. The mistakes have cancelled each other out, although no arrow hit the middle. So you have to do something so that too low doesn&rsquo;t make too high good again. The easiest way is to multiply each mistake by itself. Minus times minus is plus. Then all of them count.</p>
{fxs(fx('Squared error cost', 'C(<i>w</i>, <i>b</i>) = ∑<sub><i>i</i></sub> (<i>w</i>x<sub><i>i</i></sub> + <i>b</i> − y<sub><i>i</i></sub>)²', 'Squaring makes every error positive and punishes big errors much more than small ones.', key=True),
     fx('Mean squared error', 'MSE = ' + frac('1', 'n') + ' ∑ (ŷ<sub><i>i</i></sub> − y<sub><i>i</i></sub>)²', 'The same cost divided by the number of examples, so it does not grow with the data size.'))}
<p>This number is called the cost. It says how expensive the current position of the knobs is. Zero would be perfect. The squaring has a second effect. A mistake of 2 costs 4, but a mistake of 10 costs 100. A big slip is worse than a lot of small ones. Whether you like that depends on what you have in mind. For a machine that gives medicine, it is a good thing.</p>
<p>In the second box the same thing is divided by the number of dogs. Otherwise a hundred dogs would always be more expensive than three, even if the line fits better.</p>
{steps('Worked example: the cost of w = 1.00, b = 1.37', [
    'Predictions: 1 × 1 + 1.37 = 2.37, then 3.37, then 5.37.',
    'Errors: 2.37 − 2 = 0.37, 3.37 − 4 = −0.63, 5.37 − 5 = 0.37.',
    'Squares: 0.1369, 0.3969, 0.1369.',
    eq('C = 0.1369 + 0.3969 + 0.1369 = 0.6707, the 0.67 on the slide')])}
<p>Do it once with a pencil for the second guess. For the dog with one pat the line says 2.37, and there were 2. So 0.37 too many. For the one with two pats it is 0.63 too few, for the one with four 0.37 too many. Square each, add up, 0.67.</p>
{code('cost')}
<p>The function goes along the dogs, asks the line, compares and adds the square. The first guess costs 20.12. The second 0.67. Between those two there are 19 points, and that is what your turning was worth.</p>
{table(['Guess', 'Predictions', 'Cost'], [['<i>w</i> = 0.25, <i>b</i> = 0.68', '0.93, 1.18, 1.68', '20.12'], ['<i>w</i> = 1.00, <i>b</i> = 1.37', '2.37, 3.37, 5.37', '0.67'], ['<i>w</i> = 13/14, <i>b</i> = 1.5 (best)', '2.43, 3.36, 5.21', '0.643']])}
<p>Look at the last row. That is the best that there can be with a straight line. And it still costs 0.643. The three dogs simply aren&rsquo;t on one line. The remainder isn&rsquo;t your fault. Dogs aren&rsquo;t rulers.</p>
{note('The cost is a function of the knobs <i>w</i> and <i>b</i>, not of the data. The data is fixed. That is why we can draw it as a curve or a surface over the knobs.', 'tip')}
<p>This note is easy to skip, but it turns your thinking round. Up to now you have been looking at a picture with pats and wags. From now on we look at a different one. There the knobs are at the bottom and the cost is at the side. Each point in this new picture is a whole line in the old one. The dogs are fixed. What moves is you, at the knobs.</p>
''', kw=['cost function', 'squared error', 'MSE', 'loss', 'error'])

K.lesson('descent', 'Rolling downhill: gradient descent', f'''
<h3>In the fog on the mountain</h3>
<p>You are standing on a mountainside, and there is thick fog. You want to go down into the valley. You can&rsquo;t see it. But you can feel with your feet where it goes down. So you take a step in this direction, feel again, take another step. When it is flat everywhere around you, you have arrived.</p>
<p>You didn&rsquo;t need a map for this. Only your feet.</p>
<p>In the lecture everything is made as small as possible in order to see this. One single knob, b. One single target, 4. The cost is the distance to it, squared. If you draw that, it is a bowl with its bottom at 4. Of course you already know where the bottom is. But act as if you didn&rsquo;t.</p>
{fxs(fx('Slope of the teaching cost', 'd C ÷ d<i>b</i> = 2(<i>b</i> − 4)', 'Positive slope: move left. Negative slope: move right. Zero: you are at the bottom.'),
     fx('Gradient descent update', '<i>b</i> ← <i>b</i> − η · ' + frac('dC', 'd<i>b</i>'), 'η is the learning rate, the fraction of the slope we step by.', key=True))}
<p>The slope is what your feet feel. At b = 0 it is −8. The minus means: it goes down to the right. So you have to go to the right, against the sign. If the slope is positive, go to the left. This is why there is a minus in the second box.</p>
<p>And how far? The steeper it is, the larger the step. That is sensible. On a steep slope you are still far away from the valley, and close to the bottom it becomes flat by itself, and the steps get smaller. The Greek letter in front of it, called eta, is the length of your legs. It is the learning rate.</p>
{viz('gd1d')}
<p>Press Play and look at how the dot hops towards the bottom. First large hops, then smaller and smaller ones.</p>
{steps('Worked example: two steps from b = 0 with η = 0.1', [
    'Slope at 0 is 2(0 − 4) = −8. New b = 0 − 0.1 × (−8) = 0.8.',
    'Slope at 0.8 is 2(0.8 − 4) = −6.4. New b = 0.8 + 0.64 = 1.44.',
    'The distance to 4 went 4, 3.2, 2.56: each step multiplies it by 1 − 2η = 0.8.',
    eq('Distance after n steps = 4 × 0.8<sup>n</sup>, so it shrinks but never jumps past the target')])}
<p>Do these two steps yourself. From 0 it goes to 0.8, from there to 1.44. How far is it still? First 4, then 3.2, then 2.56. Always four fifths of the distance before. So you never quite arrive, but after twenty steps the difference is so small that nobody cares.</p>
{code('gd')}
<p>Eight steps in the program. b creeps up: 0.8, 1.44, 1.95 and so on up to 3.33. The cost falls from 10 to 0.45.</p>
<h3>Legs that are too long</h3>
<p>What happens if you take larger steps? You would think: faster. Set the control in the animation to 0.5. One hop, and you are there. Wonderful. So go on to 0.9. Now it jumps over the valley, to the other side, and back. It zigzags down. And now 1.05. Each jump lands higher up on the opposite side than where it came from. After ten steps you are far above where you began.</p>
{table(['Learning rate η', 'Factor 1 − 2η', 'What happens'], [['0.02', '0.96', 'Very slow, many steps'], ['0.1', '0.8', 'Smooth and steady'], ['0.5', '0', 'Lands on 4 in one step'], ['0.9', '−0.8', 'Jumps across, oscillates, settles'], ['1.05', '−1.1', 'Each jump grows: diverges']])}
<p>The factor in the middle explains everything. It says what is left of the distance after each step. 0.8 means: it shrinks. Minus 0.8 means: it shrinks, but on the other side each time. Minus 1.1 means: it grows. And growing always ends badly, if you multiply often enough.</p>
<p>You know this from the shower in the hotel. If the water takes a moment to react and you turn too hard each time, you go from ice-cold to boiling and back again. You don&rsquo;t get anywhere, although you always turn in the right direction.</p>
{note('A negative slope does not by itself promise a lower cost after the step. If η is too large the step overshoots and the cost can go up. The lecture asked exactly this.', 'warn')}
{note('Expect "if ∂C/∂w is negative, does w increase or decrease after the update?" It increases, because w − η × (negative) adds a positive amount.', 'exam')}
<p>The first note is one that the lecture asked about directly, and nearly everybody wants to say yes. If the slope goes down, surely it has to get better? Only if the step is short enough. The feet only feel the ground under them, not what comes five metres further on.</p>
''', kw=['gradient descent', 'learning rate', 'slope', 'derivative', 'overshoot', 'divergence'])

K.lesson('bowl', 'Two knobs: partial derivatives and the cost bowl', f'''
<h3>Two knobs at the same time</h3>
<p>Back to the shower with two knobs. How do you find out which one to turn, and how far? You could leave one alone and turn the other a little and feel. Then the other way round. After that you know for each knob on its own whether to turn it up or down. And then you turn both at once.</p>
<p>&ldquo;Leave the other one alone and see what this one does&rdquo; has a grand name in mathematics, partial derivative. It is nothing more than that.</p>
{fxs(fx('Partial derivatives of the squared error', frac('∂C', '∂<i>w</i>') + ' = ∑ 2(<i>w</i>x + <i>b</i> − y) · x &nbsp;&nbsp; ' + frac('∂C', '∂<i>b</i>') + ' = ∑ 2(<i>w</i>x + <i>b</i> − y)', 'Hold the other knob fixed and take the ordinary derivative.', key=True),
     fx('Update both at once', '<i>w</i> ← <i>w</i> − η ∂C/∂<i>w</i>, &nbsp; <i>b</i> ← <i>b</i> − η ∂C/∂<i>b</i>', 'The vector (∂C/∂<i>w</i>, ∂C/∂<i>b</i>) is the gradient. It points uphill, so we subtract it.'))}
<p>Look at the two formulas side by side. They are almost the same. For each dog you take the error, times two. With w there is one more thing: times the number of pats. The reason is clear if you think about it. If you turn w, a lot changes for the dog with four pats and only a little for the one with one. So the first has more to say about w. With b everybody moves by the same amount, and so everybody has the same say.</p>
<p>Both numbers together are called the gradient. It always points to where it goes uphill most steeply. You want to go down, so you go in exactly the opposite direction.</p>
{viz('gdbowl')}
<p>Now you are looking at the mountains from above, like on a hiking map. Each ring is a line on which the cost is the same. In the middle is the lowest point. Press Play. The path first drops down the steep slope. Then it comes to a long narrow valley and creeps along it. It takes a long time. That isn&rsquo;t because the program is stupid. The valley is steep at the sides and nearly flat lengthwise.</p>
<p>Then set the learning rate to 0.04. The path begins to bounce from one side of the valley to the other. At 0.045 it flies out.</p>
{steps('Worked example: the gradient at w = 1, b = 1.37', [
    'Errors are 0.37, −0.63, 0.37 at x = 1, 2, 4.',
    '∂C/∂w = 2(0.37 × 1 − 0.63 × 2 + 0.37 × 4) = 2 × 0.59 = 1.18.',
    '∂C/∂b = 2(0.37 − 0.63 + 0.37) = 0.22.',
    eq('With η = 0.01: w = 1 − 0.0118 = 0.9882 and b = 1.37 − 0.0022 = 1.3678')])}
{code('gd2')}
<p>The first number is the slope for w, 1.18, and the second for b, 0.22. Both are positive, so both go down a little. In the output you see five such steps. The cost goes from 0.67 to 0.655, then hardly any further: 0.6545, 0.6539. This is the creeping through the valley. The goal is at 0.643.</p>
{deep('why this bowl has a speed limit', '<p>The cost is quadratic, so its curvature is a constant matrix, the Hessian H = 2 {HGEN} = {HESS} for this data. Its eigenvalues are 46.80 and 1.196. Gradient descent is stable only when η < 2 ÷ λ<sub>max</sub> = 0.0427. The ratio 46.80 ÷ 1.196 ≈ 39 is the condition number: the bowl is a long narrow valley, which is why plain gradient descent zig-zags and why methods with momentum or per parameter rates (Adam) were invented.</p>')}
<p>This box explains why it is so slow, for those who want to know exactly. In one direction the bowl is 39 times as steep as in the other. The length of your legs has to fit the steep direction, otherwise you fly out. But then the steps are far too small for the flat one. There are methods that give each knob legs of its own. The best known is called Adam, and nearly all large models have been trained with it or one of its relatives.</p>
{note('Derivatives matter because they are the exact slope. No guessing is needed, and the same rule works for models with billions of knobs.', 'tip')}
''', kw=['partial derivative', 'gradient', 'cost surface', 'bowl', 'Hessian', 'condition number'])

K.lesson('tanh', 'The exam question: a tanh model by the chain rule', f'''
<h3>A chain of cogwheels</h3>
<p>On an old bicycle you push the pedal. The chainwheel turns, it pulls the chain, the small cogwheel turns, and with it the back wheel. If you want to know how far the back wheel turns when you turn the pedal a little, you don&rsquo;t have to understand it all at once. How far does the chainwheel go with the pedal? How far the small cog with the chainwheel? How far the wheel with the small cog? Multiply all three. Done.</p>
<p>This is called the chain rule. And it is the only mathematics that you need to train a neural network of any size. In the revision class it was practised on an example that is likely to come up in the exam in this form.</p>
<p>The model is now slightly bent. First a straight line, then a function called tanh is applied to it, which squashes everything into the range from −1 to 1. One single example: at 1 it should be 0.35. How does the mistake change if you turn w?</p>
{fxs(fx('Chain rule for one neuron', frac('∂L', '∂<i>w</i>') + ' = ' + frac('∂L', '∂ŷ') + ' · ' + frac('∂ŷ', '∂z') + ' · ' + frac('∂z', '∂<i>w</i>') + ' = 2(ŷ − y) · (1 − ŷ²) · x', 'z = <i>w</i>x + <i>b</i>. The derivative of tanh z is 1 − tanh² z.', key=True))}
<p>Three cogwheels. How does the mistake change with the prediction? Two times the difference. How does the prediction change with what comes out of the line? One minus the prediction squared, that is written in every table. How does the line change with w? By x. Multiply.</p>
{steps('Worked example with w = 0.5, b = 0.1', [
    'z = 0.5 × 1 + 0.1 = 0.6, so ŷ = tanh 0.6 = 0.53705.',
    '∂L/∂ŷ = 2(0.53705 − 0.35) = 0.37410.',
    '∂ŷ/∂z = 1 − 0.53705² = 0.71158, and ∂z/∂w = x = 1.',
    eq('∂L/∂w = 0.37410 × 0.71158 × 1 = 0.2662. Positive, so the update lowers w')])}
<p>Do it with the calculator. First go forwards: line 0.6, squashed 0.537. That is more than 0.35, so too much. Then go backwards, one cogwheel after the other. 0.374, 0.712, 1. Together 0.266. This number is positive. So if you turned w up, the mistake would get larger. You turn it down.</p>
{note('Formulas for derivatives are given in the exam if you need them. If none is given, the question can be answered without one. This was said in class.', 'exam')}
<h3>A second example: the salt pans of Tavira</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At Tavira in southern Portugal there are salt pans, shallow basins into which seawater is let. The sun dries it, and the salt remains. Custódia is responsible for eleven basins. Her nephew Rui is spending the summer with her and has been given a basin of his own, right at the back.</p>
<p>There is one single slide on it. If it is open too wide, too much water comes in and nothing gets dry. If it is open too little, the salt becomes brown and coarse. &ldquo;How wide?&rdquo; asks Rui. &ldquo;You&rsquo;ll see,&rdquo; says Custódia. She shows him the line in the plaster. By evening the water should be at the line. Not above it, not below it.</p>
<p>On the first day he opens it one finger. In the evening the water is a hand below the line. On the second day three fingers. It is a hand above it. So the third day one finger again? He thinks about it. That would only bring him back to where he was yesterday. &ldquo;I was wrong by the same amount both times,&rdquo; he says. &ldquo;Then?&rdquo; &ldquo;Then in the middle.&rdquo;</p>
<p>Two fingers. It is a thumb too low. The next day only a tiny bit more. After a week it is right, and he is very proud.</p>
<p>Then he gets a second slide, on the other side, at the outlet. Now it becomes difficult. If he changes both and it is better, he doesn&rsquo;t know which one it was. Custódia watches him for two days. Then she says only one thing: &ldquo;One stays still.&rdquo;</p>
<p>So in the morning he touches the front one and at noon the back one. After each time he writes down how much the water has moved. The front one does a lot. The back one hardly anything. From then on he turns the back one boldly and the front one with two fingertips.</p>
<p>In August there is a wind from the south, and everything dries faster. His numbers are no longer right. He is disappointed. &ldquo;I had it.&rdquo; &ldquo;Yes,&rdquo; says Custódia. &ldquo;For July.&rdquo; He begins again, but this time it only takes him three days.</p>
<h3>A wrong belief: the machine works out the right answer</h3>
<p>For three dogs you can. There is a formula, you put the numbers in, and w = 0.929 and b = 1.5 come out. With a neural network there isn&rsquo;t such a formula. Nobody works anything out there. It is somebody in the fog who feels with their feet and takes a step. This also means that it might end up in a hollow that isn&rsquo;t the lowest one. With our bowl there is only one bottom. With large networks there are a great many places, and nobody has ever seen the whole map. Astonishingly, they nearly always end up somewhere that is good enough.</p>
<h3>What you should take with you</h3>
<p>A model is a rule with knobs. The cost is a number that says how badly the knobs are set at the moment, and mistakes are squared so that they don&rsquo;t cancel each other out. The slope says in which direction it goes up, and you go the other way. The learning rate is the length of your steps: too short takes forever, too long throws you out of the valley. With several knobs you feel each of them on its own and then turn all at once. If something passes through several stations, multiply the slopes of all of them.</p>
<p>Something for today: look for something in your home with a knob that reacts slowly. An oven, a heater, a tap. Set it to a certain value and write down each time how far you turned and how wrong it was. After five tries you can draw the curve.</p>
''', kw=['chain rule', 'tanh', 'backpropagation', 'exam question', 'derivative'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In wags(pats) = w · pats + b, the number b is called the', ['weight', 'bias', 'learning rate', 'cost'], 1,
       'It is where the line starts.', 'b shifts the whole line up or down. It is the bias.')
K.quiz('e', 'Why is the error squared in the cost?', ['To make it smaller', 'So errors cannot cancel and big errors count more', 'Because the data is squared', 'To make the cost negative'], 1,
       'Think of +2 and −2.', 'Squares are never negative and grow fast, so large mistakes dominate.')
K.quiz('e', 'The slope of the cost at the current b is positive. To lower the cost, b should', ['increase', 'decrease', 'stay the same', 'become zero'], 1,
       'Positive slope means uphill to the right.', 'Move against the slope: b − η × (positive) is smaller.')
K.quiz('e', 'The learning rate controls', ['how many examples there are', 'the size of each step', 'the number of layers', 'the target value'], 1,
       'It multiplies the slope.', 'Step = η × slope.')
K.quiz('m', 'For the cost (b − 4)², which η lands exactly on the minimum in one step from any start?', ['0.1', '0.25', '0.5', '1'], 2,
       'Next b = b − 2η(b − 4).', 'With η = 0.5, next b = b − (b − 4) = 4.')
K.quiz('m', 'For the same cost, which η makes gradient descent diverge?', ['0.3', '0.7', '0.95', '1.2'], 3,
       'The distance is multiplied by 1 − 2η.', '|1 − 2 × 1.2| = 1.4 > 1, so the distance grows.')
K.quiz('m', 'A partial derivative ∂C/∂w measures', ['the change in C when only w moves', 'the change in w when C moves', 'the sum of all slopes', 'the second derivative'], 0,
       'The other knob is frozen.', 'b is treated as a constant while w varies.')
K.quiz('m', 'The cost over (w, b) for squared error on a straight line looks like', ['a bowl with one lowest point', 'a flat plane', 'many separate valleys', 'a single straight ridge'], 0,
       'It is a quadratic.', 'A convex quadratic has one minimum, the bowl on the slide.')
K.quiz('h', 'The total gradient ∂C/∂w is negative. Does one update always lower the cost?', ['Yes, always', 'No, a step that is too large can overshoot', 'Only if b is zero', 'Only for tanh'], 1,
       'The class discussion.', 'The gradient gives a direction. The step size decides whether you land lower or jump past.')
K.quiz('h', 'For ŷ = tanh(wx + b) and L = (ŷ − y)², which factor appears in ∂L/∂w?', ['1 − ŷ²', 'ŷ(1 − ŷ)', 'e<sup>−z</sup>', 'w²'], 0,
       'Derivative of tanh.', 'd tanh z ÷ dz = 1 − tanh² z = 1 − ŷ².')
K.quiz('h', 'Why do we learn w and b by gradient descent when linear regression has a closed form?', ['The closed form is wrong', 'The same method scales to neural networks that have no closed form', 'Gradient descent is exact', 'It needs no data'], 1,
       'Think ahead to word2vec and RNNs.', 'Neural models have no formula for the best weights, but they all have gradients.')
K.quiz('x', 'For this data the Hessian of the cost has eigenvalues 46.8 and 1.2. Plain gradient descent will', ['converge for any η', 'be stable only for η < 0.0427 and zig-zag in the steep direction', 'never converge', 'converge in one step'], 1,
       'Stability needs |1 − ηλ| < 1 for every eigenvalue.', 'η < 2 ÷ 46.8. The large ratio of eigenvalues makes a narrow valley.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'With w = 0.25 and b = 0.68, what does the model predict for pats = 4?', '1.68', 'Multiply then add.',
       ['wags = w × pats + b.', '0.25 × 4 = 1.00.', eq('1.00 + 0.68 = 1.68')], check=1.68, tol=1e-9)
K.calc('e', 'What is the cost of w = 1, b = 1.37 on the data (1, 2), (2, 4), (4, 5)? Four decimals.', '0.6707', 'Errors 0.37, −0.63, 0.37.',
       ['Predictions 2.37, 3.37, 5.37.', 'Squared errors 0.1369, 0.3969, 0.1369.', eq('C = 0.6707')], check=0.6707, tol=1e-6)
K.calc('e', 'What is the slope of (b − 4)² at b = 1?', '-6', 'Slope = 2(b − 4).',
       ['d/db (b − 4)² = 2(b − 4).', 'At b = 1: 2 × (−3).', eq('slope = −6')], check=-6, tol=1e-9)
K.calc('e', 'From b = 1 with η = 0.1, what is the new b?', '1.6', 'b − η × slope.',
       ['Slope at 1 is −6.', 'η × slope = −0.6.', eq('new b = 1 − (−0.6) = 1.6')], check=1.6, tol=1e-9)
K.calc('m', 'What is the cost of w = 0.25, b = 0.68 on the lecture data? Four decimals.', '20.1197', 'Errors −1.07, −2.82, −3.32.',
       ['Predictions 0.93, 1.18, 1.68.', 'Squares 1.1449, 7.9524, 11.0224.', eq('C = 20.1197')], check=20.1197, tol=1e-6)
K.calc('m', 'Starting at b = 0 with η = 0.1 and target 4, what is b after two steps?', '1.44', 'The distance shrinks by 0.8 each step.',
       ['Distance 4, then 3.2, then 2.56.', 'b = 4 − 2.56.', eq('b = 1.44')], check=1.44, tol=1e-9)
K.calc('m', 'At w = 1, b = 1.37, what is ∂C/∂w on the lecture data? Two decimals.', '1.18', 'Sum 2 × error × x.',
       ['Errors 0.37, −0.63, 0.37 at x = 1, 2, 4.', 'Sum of error × x = 0.37 − 1.26 + 1.48 = 0.59.', eq('∂C/∂w = 2 × 0.59 = 1.18')], check=1.18, tol=1e-9)
K.calc('m', 'At the same point, what is ∂C/∂b? Two decimals.', '0.22', 'Sum 2 × error.',
       ['Sum of errors = 0.37 − 0.63 + 0.37 = 0.11.', 'Times 2.', eq('∂C/∂b = 0.22')], check=0.22, tol=1e-9)
K.calc('h', 'Least squares slope for (1, 2), (2, 4), (4, 5): w = Sxy ÷ Sxx. Give w to four decimals.', '0.9286', 'Means are 7/3 and 11/3.',
       ['Deviations of x: −4/3, −1/3, 5/3. Of y: −5/3, 1/3, 4/3.', 'Sxy = (20 − 1 + 20) ÷ 9 = 13/3. Sxx = (16 + 1 + 25) ÷ 9 = 14/3.', eq('w = 13/14 = 0.9286 and b = 11/3 − (13/14)(7/3) = 1.5')], check=13 / 14, tol=5e-5)
K.calc('h', 'Revision class: ŷ = tanh(wx + b), x = 1, y = 0.35, L = (ŷ − y)². With w = 0.5, b = 0.1, find ∂L/∂w. Four decimals.', '0.2662', 'Chain rule: 2(ŷ − y)(1 − ŷ²)x.',
       ['z = 0.6, ŷ = tanh 0.6 = 0.53705.', '2(ŷ − y) = 0.37410 and 1 − ŷ² = 0.71158.', eq('∂L/∂w = 0.37410 × 0.71158 × 1 = 0.2662')], check=0.2662006247547416, tol=5e-5)
K.calc('h', 'With η = 0.1 and target 4 from b = 0, how many steps until b is within 0.01 of 4? Whole number.', '27', 'Distance = 4 × 0.8<sup>n</sup>.',
       ['Need 4 × 0.8<sup>n</sup> < 0.01, so 0.8<sup>n</sup> < 0.0025.', 'n > ln 0.0025 ÷ ln 0.8 = 26.85.', eq('n = 27 steps')], check=27, tol=1e-9)
K.calc('x', 'The Hessian of the cost is ' + HESS + '. What is the largest stable learning rate 2 ÷ λ<sub>max</sub>? Four decimals.', '0.0427', 'λ = (trace ± √(trace² − 4 det)) ÷ 2.',
       ['Trace 48, determinant 42 × 6 − 14² = 56.', 'λ<sub>max</sub> = (48 + √(2304 − 224)) ÷ 2 = (48 + 45.607) ÷ 2 = 46.80.', eq('η<sub>max</sub> = 2 ÷ 46.80 = 0.0427')], check=0.042731839214901444, tol=5e-5)

# ---------------------------------------------------------------- assignments
K.assign('cost', 'e', 'The squared error cost',
         '<p>Write <code>cost(w, b, data)</code> that returns the sum of squared errors of the line w·x + b on a list of (x, y) pairs, rounded to 4 decimals.</p>',
         '''
def cost(w, b, data):
    # your code here
    pass
''', [('cost(1.0, 1.37, [(1, 2), (2, 4), (4, 5)])', 0.6707), ('cost(0.25, 0.68, [(1, 2), (2, 4), (4, 5)])', 20.1197), ('cost(2.0, 0.0, [(1, 2), (3, 6)])', 0.0)],
         '''
def cost(w, b, data):
    return round(sum((w * x + b - y) ** 2 for x, y in data), 4)
''', 'Loop over the pairs, square each error, add.', '<p>The first two tests are the two guesses on the lecture slides.</p>')
K.assign('gd1', 'm', 'Gradient descent on one knob',
         '<p>Write <code>descend(b, lr, target, n)</code> that runs n steps of gradient descent on (b − target)² and returns the list of b values after each step, each rounded to 4 decimals.</p>',
         '''
def descend(b, lr, target, n):
    # your code here
    pass
''', [('descend(0.0, 0.1, 4, 3)', [0.8, 1.44, 1.952]), ('descend(0.0, 0.5, 4, 2)', [4.0, 4.0]), ('descend(2.0, 0.9, 4, 2)', [5.6, 2.72])],
         '''
def descend(b, lr, target, n):
    out = []
    for _ in range(n):
        b = b - lr * 2 * (b - target)
        out.append(round(b, 4))
    return out
''', 'The slope is 2(b − target).', '<p>η = 0.5 lands in one step and η = 0.9 jumps across the target and back.</p>')
K.assign('grad2', 'h', 'Both partial derivatives',
         '<p>Write <code>grad(w, b, data)</code> returning (∂C/∂w, ∂C/∂b) of the squared error cost, each rounded to 4 decimals. Then write <code>step(w, b, data, lr)</code> returning the updated (w, b), rounded to 4 decimals.</p>',
         '''
def grad(w, b, data):
    # your code here
    pass

def step(w, b, data, lr):
    # your code here
    pass
''', [('grad(1.0, 1.37, [(1, 2), (2, 4), (4, 5)])', (1.18, 0.22)), ('step(1.0, 1.37, [(1, 2), (2, 4), (4, 5)], 0.01)', (0.9882, 1.3678)), ('grad(13/14, 1.5, [(1, 2), (2, 4), (4, 5)])', (0.0, 0.0))],
         '''
def grad(w, b, data):
    dw = sum(2 * (w * x + b - y) * x for x, y in data)
    db = sum(2 * (w * x + b - y) for x, y in data)
    return (round(dw, 4) + 0.0, round(db, 4) + 0.0)

def step(w, b, data, lr):
    dw, db = grad(w, b, data)
    return (round(w - lr * dw, 4), round(b - lr * db, 4))
''', 'Use the two formulas from the lesson. At the least squares answer both are zero.', '<p>The third test checks the bottom of the bowl, where the gradient vanishes. Adding 0.0 turns a −0.0 into 0.0.</p>')

K.must('Model and cost', 'A model has knobs (weights w and bias b). The squared error cost C = ∑(ŷ − y)² scores a guess. For the lecture data w = 1, b = 1.37 gives 0.67.')
K.must('Gradient descent', 'Move each knob against its slope: θ ← θ − η ∂C/∂θ. Too large η overshoots or diverges, too small η is slow.')
K.must('One knob example', 'NN() = b, cost (b − 4)², slope 2(b − 4). The distance to 4 is multiplied by 1 − 2η each step, η = 0.5 lands in one step.')
K.must('Partial derivatives', '∂C/∂w = ∑2(wx + b − y)x and ∂C/∂b = ∑2(wx + b − y). The cost over (w, b) is a bowl with one minimum.')
K.must('Chain rule', 'For ŷ = tanh(wx + b): ∂L/∂w = 2(ŷ − y)(1 − ŷ²)x. A negative gradient raises w, but a large step can still raise the cost.')

T = K.topic(
    slug='regression-gradient-descent', topic='nn-gradient-descent', step=(1, 'Neurons and learning', 'nn-learn', 'See how a model learns: costs, gradient descent, one neuron with a sigmoid, backpropagation by the chain rule and the activation functions that make deep networks work.', 'School and college'),
    title='From regression to learning by gradient descent', short='Gradient descent', badge='1.1', minutes=40, added='2026-11-01',
    lead='Fit a line to the pats and wags data from the lecture, score it with a cost, and let gradient descent find the best weight and bias by walking downhill.',
    desc='Linear models with a weight and a bias, the squared error cost, the NN() = b teaching model, slopes and the learning rate, partial derivatives on the cost bowl, the Hessian speed limit and the tanh chain rule question from the revision class.',
    summary='Weights, bias, squared error, gradient descent, learning rate, partial derivatives and the chain rule.',
    keywords=['linear regression', 'cost function', 'gradient descent', 'learning rate', 'partial derivative', 'chain rule'],
    recap='<p>A model has knobs. A cost scores a guess. Gradient descent moves every knob a small step against its slope until the cost stops falling. The learning rate decides whether the walk is slow, smooth, oscillating or explosive.</p>')
