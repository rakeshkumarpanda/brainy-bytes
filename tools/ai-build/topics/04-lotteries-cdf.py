# Chapter 2.1: lotteries and distributions. Source: lecture 2 (from deterministic to uncertain decisions, nature as a
# player, the action dependent distribution P(. | a), simple lotteries, continuous outcomes such as crop yield, the CDF
# and its four properties, CDF against PDF, interval probabilities, practice problems 5, 7, 8 and 10) and the matching
# review in lecture 3 (sections 16 to 20).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('lottery', r'''
# A simple lottery is a list of (outcome, probability). Check it and build its CDF
lottery = [(10, 0.3), (20, 0.5), (50, 0.2)]

assert all(0 <= p <= 1 for _, p in lottery)
assert abs(sum(p for _, p in lottery) - 1) < 1e-9          # one outcome must happen

def F(x):                       # P(X <= x)
    return sum(p for v, p in lottery if v <= x)

for x in [0, 10, 15, 20, 49.9, 50, 100]:
    print(f"F({x}) = {F(x):.2f}")
print("P(15 < X <= 50) =", round(F(50) - F(15), 2))
''')

K.code('uniform', r'''
# Crop yield uniform between 20 and 60: the CDF is a ramp and every single point has probability 0
lo, hi = 20, 60

def F(x):
    if x <= lo:
        return 0.0
    if x >= hi:
        return 1.0
    return (x - lo) / (hi - lo)

def f(x):                      # density, the slope of F
    return 1 / (hi - lo) if lo <= x <= hi else 0.0

print("F(30) =", F(30), " F(50) =", F(50))
print("P(30 < X <= 50) =", F(50) - F(30))
print("density f(40) =", f(40), " but P(X = 40) = F(40) - F(40) =", F(40) - F(40))
''')

K.lesson('nature', 'When an action has more than one outcome', f'''
<h3>Somebody else has a say</h3>
<p>You hang the washing out in the garden. In the evening it is dry. Or it is wetter than before. You did the same thing both times. The difference was made by somebody else.</p>
<p>Up to now each action had exactly one outcome. That was good for practising. From now on something is added that does not care about you: the weather, the traffic, the stock market, luck. In this field it is called nature. It is treated like a second player who also makes a move, after you. Only that it does not want anything. It throws dice.</p>
{fxs(
    fx('Lottery of an action', '<i>P</i>( <i>x</i><sub><i>i</i></sub> | <i>a</i> ) = <i>p</i><sub><i>i</i></sub>, &nbsp; 0 ≤ <i>p</i><sub><i>i</i></sub> ≤ 1, &nbsp; ∑ <i>p</i><sub><i>i</i></sub> = 1', 'A simple lottery lists every final outcome with its probability. The probabilities add to 1 because exactly one outcome happens.', key=True),
    fx('Deterministic as a special case', '<i>P</i>( <i>c</i>(<i>a</i>) | <i>a</i> ) = 1', 'A certain action is a lottery that puts all its probability on one outcome.'))}
<p>If you do something, you no longer get an outcome but a list: this can happen, with this probability. That with that one. Such a list is called a lottery. This does not mean a lottery ticket. Hanging out the washing is a lottery. A medical operation, a job application, sowing a field.</p>
<p>The probabilities in the list have to add up to 1. That is not a rule that somebody has thought up. It only says that something happens and that nothing has been forgotten. If somebody tells you: &ldquo;It works with 70 per cent, and with 20 per cent it goes wrong&rdquo;, ask about the other 10.</p>
<p>And what was certain before still fits in: a lottery in which one line has all the probability.</p>
{table(['', 'Deterministic choice', 'Risky choice'], [
    ['Action leads to', 'One known outcome', 'A distribution of outcomes'],
    ['Compare', 'u(c(a))', 'E[u(X) | a]'],
    ['Tree contains', 'Decision nodes only', 'Decision nodes and chance nodes'],
    ['Ranking enough?', 'Yes, ordinal utility works', 'No, cardinal utility is needed (chapter 2.2)']])}
<p>In the last line of the table there is something that will keep us busy in the next chapter. For certain things it was enough to know the order. With lotteries that is no longer enough. If you may choose between &ldquo;certainly the second best&rdquo; and &ldquo;a coin decides between the best and the worst&rdquo;, then it depends on how much better the best is.</p>
{steps('Lecture example of a simple lottery', [
    'Action a gives x₁ with 0.6, x₂ with 0.3, x₃ with 0.1.',
    'Each probability lies between 0 and 1.',
    eq('0.6 + 0.3 + 0.1 = 1, so this is a valid lottery')])}
''', kw=['lottery', 'nature', 'uncertainty', 'chance node', 'simple lottery', 'conditional distribution'])

K.lesson('cdf', 'The cumulative distribution function', f'''
<h3>At most this much</h3>
<p>How many minutes late will the train be? One could put a probability next to every number of minutes. But what about 7.3 minutes, 7.31, 7.312? There is no end to it. And nobody wants to know that. What you want to know is: &ldquo;Will I manage my connection?&rdquo; So: how probable is it that it will be at most ten minutes?</p>
<p>This question can always be answered, whether there are three possible outcomes or infinitely many. And if one asks it for every number, one gets a curve, the cumulative distribution function, CDF for short.</p>
{fxs(
    fx('CDF of an action', '<i>F</i><sub><i>a</i></sub>(<i>x</i>) = <i>P</i>( <i>X</i> ≤ <i>x</i> | <i>a</i> )', 'The probability that the outcome is at most x when you take action a.', key=True),
    fx('Interval probability', '<i>P</i>( <i>r</i> &lt; <i>X</i> ≤ <i>s</i> | <i>a</i> ) = <i>F</i><sub><i>a</i></sub>(<i>s</i>) − <i>F</i><sub><i>a</i></sub>(<i>r</i>)', 'Everything up to s minus everything up to r.', key=True))}
<p>F(10) = 0.8 is read as: &ldquo;With 80 per cent it is at most 10.&rdquo; If you want to know how probable it is to be between 5 and 10, take what lies up to 10 and take away what lies up to 5. It is as with the pages of a book. Whoever has read up to page 80 today and was at page 30 yesterday has read 50 pages.</p>
{table(['Property', 'Formula', 'Plain meaning'], [
    ['Non decreasing', 'x &lt; y ⟹ F(x) ≤ F(y)', 'More room below means at least as much probability'],
    ['Lower limit', 'F(x) → 0 as x → −∞', 'Nothing lies below everything'],
    ['Upper limit', 'F(x) → 1 as x → +∞', 'Everything lies below infinity'],
    ['Right continuous', 'F(x) = lim F(x + h) as h ↓ 0', 'At a jump the filled dot sits on the upper step']])}
<p>These four properties sound as if one had to learn them by heart. You do not have to. Imagine that you are walking along a road from left to right and putting everything you pass into a basket. The basket can never get emptier. At the very beginning there is nothing in it. At the very end there is everything in it. And if a stone is lying exactly where you are standing, it is already in the basket, that is the fourth.</p>
{viz('cdf')}
<p>At the top you see what can happen and how probable it is, at the bottom the curve. With the first tip it is a staircase. At each outcome it goes up by a step, and the height of the step is the probability of this outcome. In between it is flat, because nothing lies there. In the fourth tip r is bigger than s. Then the answer is 0 and not something negative.</p>
{note('F(50) = 0.7 means a 70% chance the outcome is at most 50. It does not mean a 70% chance the outcome is exactly 50. This misreading is the most common exam error on CDFs.', 'warn')}
<p>The note is about the most frequent mistake of all. F(50) = 0.7 does not say that 50 happens with 70 per cent. It says at most 50. With a train &ldquo;at most 50 minutes late&rdquo; is not at all the same as &ldquo;50 minutes late&rdquo;.</p>
{code('lottery')}
<p>The function in the program is a single line: add up everything that is not bigger than x. Look at F(10) and F(15), both 0.3. Between 10 and 20 nothing is lying in the road. And F(49.9) is 0.8, F(50) is 1. There is a stone of 0.2 lying at 50.</p>
{steps('Practice problem 8: F(50) = 0.8 and F(20) = 0.3. Find P(20 &lt; X ≤ 50)', [
    'Use the interval rule P(r &lt; X ≤ s) = F(s) − F(r).',
    'Here r = 20 and s = 50.',
    eq('P = 0.8 − 0.3 = 0.5')])}
''', kw=['CDF', 'cumulative distribution function', 'right continuous', 'non decreasing', 'interval probability', 'crop yield'])

K.lesson('pdf', 'Densities and continuous outcomes', f'''
<h3>The slope of the curve</h3>
<p>A farmer harvests between 20 and 60 tonnes, and every quantity in between is equally probable. How probable is exactly 40? The answer is 0. That sounds wrong, for 40 can happen after all. But exactly 40, not 40.0000001, not 39.9999? There are infinitely many such numbers, and if each had even a tiny bit, together there would be far more than 1.</p>
<p>So single points have nothing. Only stretches have something. &ldquo;Between 39 and 41&rdquo;, that is something.</p>
{fxs(
    fx('From density to CDF', '<i>F</i><sub><i>a</i></sub>(<i>x</i>) = ∫<sub>−∞</sub><sup><i>x</i></sup> <i>f</i><sub><i>a</i></sub>(<i>t</i>) d<i>t</i>', 'Add up the density from the far left up to x.', key=True),
    fx('From CDF to density', '<i>f</i><sub><i>a</i></sub>(<i>x</i>) = ' + frac('d', 'd<i>x</i>') + ' <i>F</i><sub><i>a</i></sub>(<i>x</i>)', 'Wherever the derivative exists.'),
    fx('Single points', '<i>P</i>( <i>X</i> = <i>x</i> ) = 0 &nbsp; for a continuous <i>X</i>', 'Only intervals carry probability.'))}
<p>In order to be able to say where a lot is going on, one takes the slope of the curve. Where it climbs steeply, many outcomes are close together. Where it is flat, hardly any. This slope is called density. It is like the density of people on a beach. &ldquo;0.5 people per square metre&rdquo; is not a number of people. Only together with an area does it become one.</p>
{code('uniform')}
<p>The curve is a straight ramp here. At 30 it has climbed a quarter, at 50 three quarters. In between lies half. The density is 0.025 everywhere, and for the single point 40 there is 0.</p>
{table(['Lottery', 'CDF F(x)', 'Shape'], [
    ['Discrete, outcomes xᵢ with pᵢ', 'Sum of pᵢ with xᵢ ≤ x', 'A staircase with jumps of size pᵢ'],
    ['Uniform on [L, U]', '(x − L) ÷ (U − L) inside', 'A straight ramp from 0 to 1'],
    ['Exponential with rate λ', '1 − e<sup>−λx</sup> for x ≥ 0', 'Rises fast then flattens'],
    ['Normal with mean μ and spread σ', 'Φ((x − μ) ÷ σ)', 'An S curve centred on μ']])}
<p>Four shapes one sees again and again. The staircase, if there are only individual outcomes. The ramp, if everything within a range is equally probable. The one that rises quickly and then flattens out, typical for waiting times: most of the time it is soon, rarely very long. And the S, if most outcomes gather round a middle, as with people&rsquo;s heights.</p>
{viz('cdf', kind='unif', a=20, b=60, r=30, s=50)}
<p>Switch between the four kinds and always look at the same place in both pictures. Where the top one is high, the bottom one is steep. If you have seen this ten times, you will never mix up density and probability again.</p>
{scene('a fertilizer decision', '<p>A farmer choosing how much fertilizer to buy faces a different yield distribution for each choice. Light fertilizer might give a yield uniform on 20 to 40 tonnes, heavy fertilizer uniform on 15 to 60. Heavy has more upside and more downside. The CDF of each action is what the farmer compares, and chapter 2.2 shows how expected utility turns that comparison into one number per action.</p>')}
<p>Two kinds of fertiliser, two curves. Which one is better cannot be answered yet. But one can say for each quantity how probable it is to stay below it. For a farmer who has to pay back 20 tonnes&rsquo; worth of debts, precisely this number counts, and not the average.</p>
{deep('First order stochastic dominance', '<p>Action a dominates action b in the first order sense when F<sub>a</sub>(x) ≤ F<sub>b</sub>(x) for every x, with strict inequality somewhere. In words, a is less likely than b to fall below any threshold. Every agent who prefers more to less then prefers a, whatever its risk attitude. When the two CDFs cross, the choice depends on the utility function, which is why expected utility is needed.</p>')}
<p>In the box there is a case in which one does not need to know anything about the farmer. If one curve lies below the other everywhere, then with this one it is less probable at every threshold to stay below it. Then everybody takes it, the cautious ones and the daring ones. This is called first order stochastic dominance. If the curves cross, it depends on the person.</p>
<h3>Reading a curve like a timetable</h3>
<p>Let us take one of the curves and really use it. Somebody has measured for a year how long the way to work takes. The curve says: F(25) = 0.1, F(30) = 0.5, F(35) = 0.8, F(45) = 0.95, F(70) = 1. One can read off a whole life from it.</p>
<p>&ldquo;How long does it take usually?&rdquo; Look for the place where the curve reaches one half. 30 minutes. This is called the median, on every second day it is quicker. &ldquo;When do I have to leave if I want to be on time on 95 days out of a hundred?&rdquo; Look for 0.95, 45 minutes. &ldquo;How probable is it that it takes between 30 and 45 minutes?&rdquo; 0.95 minus 0.5, that is 0.45. &ldquo;And longer than 45?&rdquo; One minus 0.95, one day in twenty. &ldquo;What is the worst that has happened?&rdquo; The curve reaches 1 at 70.</p>
<p>All this from a single line. Note that one can read the curve in two directions. From a number of minutes up to a probability, that is the function itself. And from a probability across to a number of minutes, that is the way back. The second direction is the one needed most in everyday life, for one usually knows how certain one wants to be and is looking for the time. For an ordinary working day 80 per cent is enough. For a flight you want 99, and then you suddenly have to leave much earlier, because the curve only climbs so slowly at the end.</p>
{ladder(
    '<p>When you cannot be sure what will happen, list what could happen and how likely each thing is. That list is a lottery.</p>',
    '<p>An action under risk gives a distribution P(· | a). The CDF F(x) = P(X ≤ x) is non decreasing, goes from 0 to 1 and is right continuous. Intervals use F(s) − F(r). A density is the slope of F.</p>',
    '<p>The CDF determines the distribution completely, and expectations are written as Lebesgue Stieltjes integrals ∫ u dF, which handle discrete, continuous and mixed cases with one formula. First and second order stochastic dominance compare CDFs directly.</p>',
    '<p>Distributional reinforcement learning (Bellemare, Dabney and Munos 2017) learns the whole return distribution, often through its quantile function, the inverse of the CDF, rather than only its mean. Risk sensitive policies then optimize a quantile or a tail measure such as CVaR.</p>')}
''', kw=['PDF', 'density', 'uniform', 'exponential', 'normal', 'stochastic dominance', 'continuous outcome'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('a cricket forecast', '<p>Before a match a forecaster says: win 0.6, draw 0.1, lose 0.3. That is a lottery over three outcomes. The probabilities add to 1, and a team choosing whether to declare early is really choosing between two such lotteries.</p>')}
{steps('Work it out: the CDF of a fair die', ['X takes 1 to 6, each with probability 1/6.', 'F(x) = P(X ≤ x). F(3) = 3/6 = 0.5.', 'F(3.5) is still 0.5, because no outcome lies between 3 and 3.5.', eq('P(2 < X ≤ 5) = F(5) − F(2) = 5/6 − 2/6 = 0.5')])}
<p>The die is a good first staircase. Six equal steps. F(3.5) is the same as F(3), because nothing lies in between. Draw it once with a pencil, with a filled dot at the upper end of every step.</p>
<h3>A second example: the three bays near Kavala</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Eleftheria goes out for mussels near Kavala. There are three bays, and in the morning she has to decide on one, for the boat only manages one a day. She has kept a notebook for years. In it, for every bay, there is what she came home with.</p>
<p>The harbour bay: on two days out of ten 10 kilos, on six 30, on two 50. The rocky bay: on three days nothing at all, on four 40, on three 80. &ldquo;On average the rocks are better,&rdquo; says her cousin Stavros. &ldquo;40 instead of 30.&rdquo; That is right, she has worked it out.</p>
<p>Today a restaurant has ordered 20 kilos, and if she does not deliver, they will buy from somebody else next time. Eleftheria does not ask about the average. She asks: &ldquo;How often do I come back with less than 20?&rdquo; From the harbour bay on two days out of ten. From the rocks on three. &ldquo;Then the harbour,&rdquo; she says. &ldquo;But the rocks are better!&rdquo; says Stavros. &ldquo;Not today.&rdquo;</p>
<p>On Friday there is a village festival. They need 60 kilos, less is of no use, for then somebody will have to drive to the city anyway. How often does she have less than 60 from the harbour bay? Always. From the rocks on seven days out of ten. &ldquo;Then the rocks,&rdquo; says Eleftheria. Stavros scratches his head. &ldquo;On Tuesday the harbour is better, on Friday the rocks. The bays haven&rsquo;t changed.&rdquo; &ldquo;No,&rdquo; says Eleftheria. &ldquo;My line has moved.&rdquo;</p>
<p>In the evening he draws it on the back of a bill. At the bottom the kilos, upwards how often one stays at that or below it. Two staircases. At the beginning the one for the rocks is higher, that means worse. Around 40 they cross. After that the harbour is higher. &ldquo;Before the crossing one, after the crossing the other,&rdquo; he says. &ldquo;So I&rsquo;ll never be able to say which bay is better.&rdquo; &ldquo;No,&rdquo; says Eleftheria. &ldquo;Only for what.&rdquo;</p>
<p>Then he remembers the third, the one behind the lighthouse. It is a bit further away, and in the notebook it says: 20 on two days, 40 on six, 60 on two. He draws the third staircase. Compared with the harbour it is lower everywhere. Whatever line one takes, one stays below it less often. &ldquo;I can say it for these two,&rdquo; says Stavros. &ldquo;Lighthouse is better than harbour. Always. For everyone.&rdquo; Eleftheria looks at the drawing. For nine years she has been going to the harbour bay because it is closer. &ldquo;Always?&rdquo; &ldquo;Apart from the diesel,&rdquo; says Stavros.</p>
<h3>What one can do with whole curves</h3>
{deep('the analysis', '<p>Every CDF is non-decreasing, right continuous, tends to 0 on the left and to 1 on the right, and P(a < X ≤ b) = F(b) − F(a). For a discrete lottery F is a staircase whose jumps are the probabilities. For a continuous one F is smooth and its slope is the density f = F′.</p>')}
{deep('the research view', '<p>First order stochastic dominance compares whole distributions: if F<sub>A</sub>(x) ≤ F<sub>B</sub>(x) for every x, then every person who prefers more to less prefers A. Machine learning papers now use this test to compare the score distributions of models over many random seeds instead of comparing single averages (Dror et al. 2019, "Deep Dominance").</p>')}
<p>The second box carries this into the present. When somebody claims that one learning program is better than another, they often compare two averages. But each of them was only lucky or unlucky with a starting number. If one compares the curves from many attempts, one sees whether one is better everywhere or only on average, because of two lucky runs.</p>
{note('A density can be larger than 1. The uniform density on [0, 0.5] equals 2. Only the area under it must be 1.', 'warn')}
<h3>Making a curve from your own notes</h3>
<p>One does not need a formula to get such a curve. Eleftheria&rsquo;s notebook is enough. Write the ten catches in order of size, from small to large. Beginning at the left, go up by one tenth at each one. If the same number occurs three times, go up by three tenths at once. Finished. That is all that lies behind the grand name &ldquo;empirical distribution function&rdquo;.</p>
<p>With ten days the staircase is coarse. The step at 40 might also lie at 38, one has just never caught 38. With a hundred days it becomes finer, with a thousand nearly smooth, and it no longer moves much if another day is added. One should know this before one says &ldquo;never&rdquo;. Ten days without an empty net do not mean that an empty net is impossible. They only mean that it is probably rarer than one day in five or so. Whoever plans something important with a short notebook should add a bit on for what they have not seen yet.</p>
<h3>A wrong belief: the average tells one what to expect</h3>
<p>On average 40 kilos come out of the rocky bay, and one does come home with 40 on some days. But from a coin with 0 and 100 on it the average is 50, and that never comes up. An average throws away everything that Eleftheria wanted to know: how often there is nothing. Two lotteries with the same average can be as different as a pension and a night in a casino. The curve contains all of it.</p>
<h3>What you should take with you</h3>
<p>If chance has a say, an action does not have an outcome but a list of outcomes with probabilities that add up to 1. The CDF says for each number how probable it is to land at it or below it. It never falls, begins at 0 and ends at 1. What lies between two numbers is the difference of two values. With outcomes that can take any value, a single point has probability 0, and the density is only the slope. If one curve lies below the other everywhere, everybody prefers it. If they cross, it depends on where your line is.</p>
<p>Something for today: for a week write down how many minutes something in your life takes that is never quite the same, the journey to work or the queue at the baker&rsquo;s. Then draw the staircase, and read from it how much time you have to allow in order to be punctual on four days out of five.</p>
''', kw=['lottery', 'CDF', 'step function', 'stochastic dominance', 'model comparison'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In a decision tree, what does nature stand for?', ['A second rational player', 'Randomness outside your control', 'The best action', 'The utility function'], 1,
       'Weather, markets, luck.', 'Nature picks an outcome at random with known probabilities.')
K.quiz('e', 'The probabilities of a simple lottery must', ['Add to 1', 'Add to 100', 'All be equal', 'Be larger than 0.5'], 0,
       'One outcome must happen.', 'Each pᵢ lies in [0, 1] and they add to 1.')
K.quiz('e', 'F(x) is', ['P(X = x)', 'P(X ≤ x)', 'P(X > x)', 'The density at x'], 1,
       'Cumulative.', 'The CDF accumulates all probability at or below x.')
K.quiz('e', 'F(20) = 0.4 means', ['X equals 20 with probability 0.4', 'X is at most 20 with probability 0.4', 'X is above 20 with probability 0.4', 'The density at 20 is 0.4'], 1,
       'At most.', 'Practice problem 7: a 40% chance the outcome is at most 20.')
K.quiz('m', 'Which is NOT a property of every CDF?', ['Non decreasing', 'Tends to 1 at +∞', 'Right continuous', 'Differentiable everywhere'], 3,
       'Think of a staircase.', 'A discrete lottery has jumps, so its CDF is not differentiable there.')
K.quiz('m', 'F(50) = 0.8 and F(20) = 0.3. P(20 < X ≤ 50) =', ['0.3', '0.5', '0.8', '1.1'], 1,
       'Subtract.', '0.8 − 0.3 = 0.5.')
K.quiz('m', 'For a continuous X, P(X = 40) is', ['f(40)', 'F(40)', '0', '1'], 2,
       'A single point has no width.', 'Only intervals have positive probability for a continuous variable.')
K.quiz('m', 'A density f can be', ['Only between 0 and 1', 'Larger than 1 on a short interval', 'Negative', 'Decreasing only'], 1,
       'It is not a probability.', 'Uniform on [0, 0.5] has density 2. Only the area under f must be 1.')
K.quiz('h', 'The CDF of a discrete lottery jumps at each outcome by', ['1', 'That outcome\'s probability', 'The outcome value', '0.5'], 1,
       'Staircase.', 'The jump at xᵢ is P(X = xᵢ) = pᵢ.')
K.quiz('h', 'At a jump of a discrete CDF, the value F(x) equals', ['The lower step', 'The upper step', 'The average of both', 'Undefined'], 1,
       'Right continuity.', 'F(x) includes P(X = x), so the filled dot is on the upper step.')
K.quiz('x', 'Action a first order stochastically dominates b when', ['E[a] > E[b]', 'Fa(x) ≤ Fb(x) for all x', 'Fa(x) ≥ Fb(x) for all x', 'Var(a) < Var(b)'], 1,
       'a is less likely to fall below any level.', 'Lower CDF everywhere means more probability on high outcomes.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'An action gives 100 with probability 0.3 and 40 otherwise. What is P(40)?', '0.7', 'Probabilities add to 1.',
       ['There are two outcomes.', 'P(100) + P(40) = 1.', eq('P(40) = 1 − 0.3 = 0.7')], check=0.7)
K.calc('e', 'Lottery: 10 with 0.3, 20 with 0.5, 50 with 0.2. What is F(20)?', '0.8', 'Add the outcomes at or below 20.',
       ['Outcomes ≤ 20 are 10 and 20.', 'Their probabilities are 0.3 and 0.5.', eq('F(20) = 0.3 + 0.5 = 0.8')], check=0.8)
K.calc('e', 'For the same lottery, what is F(15)?', '0.3', 'Only 10 is at or below 15.',
       ['10 ≤ 15, 20 &gt; 15.', 'Only P(10) counts.', eq('F(15) = 0.3')], check=0.3)
K.calc('m', 'For the same lottery, what is P(15 &lt; X ≤ 50)?', '0.7', 'F(50) − F(15).',
       ['F(50) = 1, since every outcome is at most 50.', 'F(15) = 0.3.', eq('P = 1 − 0.3 = 0.7')], check=0.7)
K.calc('m', 'Yield is uniform on [20, 60]. What is F(50)?', '0.75', 'A straight ramp.',
       ['F(x) = (x − 20) ÷ (60 − 20) inside the interval.', '(50 − 20) ÷ 40 = 30 ÷ 40.', eq('F(50) = 0.75')], check=0.75)
K.calc('m', 'Yield is uniform on [20, 60]. What is the density f(x) inside the interval?', '0.025', 'Area 1 over width 40.',
       ['The density is constant on [20, 60].', 'Total area must be 1, and the width is 40.', eq('f = 1 ÷ 40 = 0.025')], check=0.025)
K.calc('m', 'Practice problem 10: S with 0.6 then 10 with 0.8, or F with 0.4 then 10 with 0.3. What is P(10)?', '0.6', 'Multiply along paths, add paths.',
       ['Path S then 10: 0.6 × 0.8 = 0.48.', 'Path F then 10: 0.4 × 0.3 = 0.12.', eq('P(10) = 0.48 + 0.12 = 0.60')], check=0.6)
K.calc('h', 'Waiting time is exponential with F(x) = 1 − e^(−0.5x). What is P(2 &lt; X ≤ 4)? Four decimals.', '0.2325', 'F(4) − F(2).',
       ['F(4) = 1 − e<sup>−2</sup> = 0.8647.', 'F(2) = 1 − e<sup>−1</sup> = 0.6321.', eq('P = 0.8647 − 0.6321 = 0.2325')], check=0.23254415793482963, tol=0.00005)
K.calc('h', 'F(x) = x² on [0, 1]. What is the density at x = 0.75?', '1.5', 'Differentiate.',
       ['f(x) = d/dx x² = 2x.', 'At x = 0.75: 2 × 0.75.', eq('f(0.75) = 1.5'), 'A density above 1 is fine. Only its total area must be 1.'], check=1.5)
K.calc('h', 'A lottery has F(30) = 0.45 and P(X = 30) = 0.15. What is P(X &lt; 30)?', '0.3', 'F includes the point itself.',
       ['F(30) = P(X &lt; 30) + P(X = 30).', '0.45 = P(X &lt; 30) + 0.15.', eq('P(X &lt; 30) = 0.30')], check=0.3)
K.calc('x', 'Action a has yield uniform on [20, 40], action b uniform on [15, 60]. At which x do their CDFs cross?', '24', 'Set the two ramps equal.',
       ['F<sub>a</sub>(x) = (x − 20) ÷ 20 and F<sub>b</sub>(x) = (x − 15) ÷ 45.', '45(x − 20) = 20(x − 15), so 45x − 900 = 20x − 300.', eq('25x = 600, x = 24'), 'Below 24 action a is safer. The CDFs cross, so neither action dominates in the first order sense.'], check=24)

# ---------------------------------------------------------------- assignments
K.assign('valid', 'e', 'Is it a lottery?',
         '<p>Write <code>is_lottery(lot)</code> for a list of (outcome, probability) pairs. Return True when every probability is in [0, 1] and they add to 1 within 1e-9.</p>',
         '''
def is_lottery(lot):
    # your code here
    pass
''', [("is_lottery([(1, 0.6), (2, 0.3), (3, 0.1)])", True), ("is_lottery([(1, 0.6), (2, 0.6)])", False), ("is_lottery([(1, 1.2), (2, -0.2)])", False)],
         '''
def is_lottery(lot):
    ps = [p for _, p in lot]
    return all(0 <= p <= 1 for p in ps) and abs(sum(ps) - 1) < 1e-9
''', 'Check both conditions. The third test adds to 1 but has an invalid probability.', '<p>Both conditions matter. Probabilities outside [0, 1] can still add to 1.</p>')
K.assign('cdf', 'm', 'CDF and interval of a discrete lottery',
         '<p>Write <code>interval(lot, r, s)</code> that returns P(r &lt; X ≤ s) for a discrete lottery given as (outcome, probability) pairs, rounded to 4 decimals. Return 0 when r ≥ s.</p>',
         '''
def interval(lot, r, s):
    # your code here
    pass
''', [("interval([(10, 0.3), (20, 0.5), (50, 0.2)], 15, 50)", 0.7), ("interval([(10, 0.3), (20, 0.5), (50, 0.2)], 10, 20)", 0.5),
      ("interval([(10, 0.3), (20, 0.5), (50, 0.2)], 60, 20)", 0)],
         '''
def interval(lot, r, s):
    if r >= s:
        return 0
    F = lambda x: sum(p for v, p in lot if v <= x)
    return round(F(s) - F(r), 4)
''', 'Write F(x) first, then subtract. Note that the left end is open: 10 is not in (10, 20].', '<p>The second test checks the open left end: X = 10 is excluded, X = 20 is included.</p>')

K.must('Lottery', 'Action a gives P(xᵢ | a) = pᵢ with pᵢ in [0, 1] and Σ pᵢ = 1. Nature picks the outcome.')
K.must('CDF', 'F(x) = P(X ≤ x | a). Non decreasing, 0 at −∞, 1 at +∞, right continuous. F(50) = 0.7 is "at most 50".')
K.must('Intervals', 'P(r < X ≤ s) = F(s) − F(r). Notes example 0.8 − 0.3 = 0.5.')
K.must('Density', 'F = ∫ f, f = F′. P(X = x) = 0 for continuous X. Densities can exceed 1.')
K.must('Compound paths', 'Multiply along each path, add the paths that reach the same outcome: 0.6 × 0.8 + 0.4 × 0.3 = 0.6.')

T = K.topic(
    slug='lotteries-cdf', topic='lotteries-cdf', step=(2, 'Choice under risk', 'aai-risk', 'Choose when outcomes are uncertain: lotteries, CDFs, expected utility, compound lotteries and attitudes to risk.', 'College'),
    title='Lotteries and distributions', short='Lotteries', badge='2.1', minutes=40,
    lead='Let nature pick the outcome, describe each action by a lottery, and read probabilities from a CDF without the usual traps.',
    desc='Nature and action dependent distributions, simple lotteries, continuous outcomes, the CDF and its four properties, interval probabilities, densities, uniform, exponential and normal examples, stochastic dominance, and practice problems 7, 8 and 10.',
    summary='Lotteries, the CDF and its properties, intervals, densities and continuous outcomes.',
    keywords=['lottery', 'CDF', 'PDF', 'nature', 'interval probability', 'uniform distribution', 'stochastic dominance'],
    recap='<p>Under risk an action is a lottery. The CDF F(x) = P(X ≤ x) describes it completely, and intervals come from F(s) − F(r).</p>')
