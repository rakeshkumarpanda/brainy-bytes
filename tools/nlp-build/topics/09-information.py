# Chapter 3.3: two variables. Source: lectures 5 and 6 (joint and conditional entropy, the weather and umbrella example,
# the chain rule and the John went to Patna sentence, mutual information and its symmetry, studying and passing,
# New Delhi and collocations, KL divergence and cross entropy, the appendix on the noisy channel and acress).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('umbrella', r'''
# All the entropies of the weather and umbrella example
import math

def H(probs):
    return -sum(p * math.log2(p) for p in probs if p > 0)

p_sunny, p_umb_sunny, p_umb_rainy = 0.6, 0.2, 0.9
joint = {("sunny", "umb"): p_sunny * p_umb_sunny, ("sunny", "none"): p_sunny * (1 - p_umb_sunny),
         ("rainy", "umb"): (1 - p_sunny) * p_umb_rainy, ("rainy", "none"): (1 - p_sunny) * (1 - p_umb_rainy)}
HX = H([p_sunny, 1 - p_sunny])
HY = H([joint[("sunny", "umb")] + joint[("rainy", "umb")], joint[("sunny", "none")] + joint[("rainy", "none")]])
HXY = H(joint.values())
print("H(X) =", round(HX, 3), " H(Y) =", round(HY, 3), " H(X,Y) =", round(HXY, 3))
print("H(Y|X) =", round(HXY - HX, 3), " I(X : Y) =", round(HX + HY - HXY, 3))
''')

K.code('pmi', r'''
# Pointwise mutual information from corpus counts
import math
N = 1_000_000
pairs = [("New", "Delhi", 2000, 500, 400), ("new", "car", 2000, 1000, 20),
         ("ice", "cream", 3000, 2500, 900), ("of", "the", 40000, 70000, 10000)]

for x, y, cx, cy, cxy in pairs:
    pmi = math.log2(cxy * N / (cx * cy))
    print(f"{x} {y}: P(y|x) = {cxy / cx:.3f}, P(y) = {cy / N:.4f}, PMI = {pmi:.2f} bits")
''')

K.code('kl', r'''
# KL divergence and cross entropy, and why KL is not symmetric
import math

def kl(p, q):
    return sum(a * math.log2(a / b) for a, b in zip(p, q) if a > 0)

def cross(p, q):
    return -sum(a * math.log2(b) for a, b in zip(p, q) if a > 0)

p = [0.7, 0.2, 0.1]          # true weather in city A
q = [0.3, 0.3, 0.4]          # a model fitted in city B
Hp = -sum(a * math.log2(a) for a in p)
print("H(p) =", round(Hp, 4), " H(p,q) =", round(cross(p, q), 4), " D(p||q) =", round(kl(p, q), 4))
print("D(q||p) =", round(kl(q, p), 4), " (a different number)")
''')

K.code('channel', r'''
# Noisy channel spelling correction: argmax over words of P(word) * P(typo | word)
candidates = {"actress": (1.4e-5, 1.2e-4), "across": (2.9e-4, 2.1e-6),
              "acres": (3.2e-5, 3.1e-5), "access": (1.8e-4, 1.0e-6)}

scores = {w: prior * channel for w, (prior, channel) in candidates.items()}
total = sum(scores.values())
for w, s in sorted(scores.items(), key=lambda kv: -kv[1]):
    print(w, f"{s:.2e}", "share", round(s / total, 3))
''')

K.lesson('joint', 'Joint and conditional entropy', f'''
<h3>Wet shoes in the hall</h3>
<p>You come home. It is dark, the curtains are drawn. In the hall there are wet shoes. You haven&rsquo;t been to the window, and still you now know something about the weather. The shoes and the rain belong together. One of them tells you about the other.</p>
<p>In the last chapter we measured how uncertain one single thing is. But hardly anything in language stands alone. &ldquo;New&rdquo; tells you something about what comes next. The subject tells you something about the verb. So in this chapter we always look at two things at once and ask what one gives away about the other.</p>
<p>For this there are three measures. How uncertain am I about both together? How uncertain am I about the second when I know the first? And how do these two fit together?</p>
{fxs(
    fx('Joint entropy', '<i>H</i>(<i>X</i>, <i>Y</i>) = −∑<sub><i>x</i>,<i>y</i></sub> <i>p</i>(<i>x</i>, <i>y</i>) log₂ <i>p</i>(<i>x</i>, <i>y</i>)', 'The information needed on average to specify both values, like "New" and "Delhi" together.'),
    fx('Conditional entropy', '<i>H</i>(<i>Y</i> | <i>X</i>) = ∑<sub><i>x</i></sub> <i>p</i>(<i>x</i>) <i>H</i>(<i>Y</i> | <i>X</i> = <i>x</i>) = −∑<sub><i>x</i>,<i>y</i></sub> <i>p</i>(<i>x</i>, <i>y</i>) log₂ <i>p</i>(<i>y</i> | <i>x</i>)', 'The extra information still needed for Y once X is known. The joint probability goes outside the log, the conditional inside.', key=True),
    fx('Chain rule', '<i>H</i>(<i>X</i>, <i>Y</i>) = <i>H</i>(<i>X</i>) + <i>H</i>(<i>Y</i> | <i>X</i>)', 'Specify X, then specify Y given X. For n variables: H(X₁ … Xₙ) = Σ H(Xᵢ | X₁ … Xᵢ₋₁).', key=True))}
<p>The third box, the chain rule, says something that you do every day. If you want to tell somebody about two things, first tell them the one and then what is still missing about the other. The rain first. Then for the shoes there isn&rsquo;t much left to say.</p>
<p>In the second box there is a trap that nearly everybody falls into. In front of the logarithm there is the chance of both together. Behind the logarithm there is the chance of the one when you know the other. Why both? Because you average over all the days as they really come, and on each of these days you are surprised only by what is new.</p>
{note('A student guessed −Σ p(x,y) log p(x|y). That is not H(Y|X), but it is a correct formula for H(X|Y): the conditioning just runs the other way. In the umbrella example it gives 0.593 bits against 0.621 for H(Y|X).', 'warn')}
<h3>Umbrella or not</h3>
<p>Let&rsquo;s take a day. It is sunny with 60 percent and rainy with 40. When it is sunny, you take an umbrella with 20 percent, just in case. When it rains, with 90.</p>
{viz('jointent')}
<p>You see two bars that partly lie on top of each other. The overlapping part is what the two have in common. Set the two chances for the umbrella to the same number. The overlap disappears. Now the umbrella no longer says anything about the weather, because you carry it equally often in any case. Then set one to 0 and the other to 1. Now the umbrella is as good as a look out of the window.</p>
{steps('All the entropies, step by step', [
    'Joint probabilities, multiplying along the branches: P(S, U) = 0.12, P(S, N) = 0.48, P(R, U) = 0.36, P(R, N) = 0.04.',
    'Marginals: P(U) = 0.12 + 0.36 = 0.48. So H(Y) = H(0.48) = 0.999 bits, almost a fair coin. H(X) = H(0.6) = 0.971 bits.',
    'Given sunny: H(0.2) = 0.722. Given rainy: H(0.9) = 0.469.',
    eq('H(Y|X) = 0.6 × 0.722 + 0.4 × 0.469 = 0.433 + 0.188 = 0.621 bits'),
    'Joint: H(X, Y) = −(0.12 log 0.12 + 0.48 log 0.48 + 0.36 log 0.36 + 0.04 log 0.04) = 1.592 bits.',
    eq('Chain rule check: 0.971 + 0.621 = 1.592, which matches'),
    'Knowing the weather cut the umbrella uncertainty from 0.999 to 0.621 bits, a saving of 0.378 bits.'])}
<p>Go through the steps with a pencil. First the four kinds of day. Sunny with umbrella: 0.6 times 0.2 is 0.12. In the same way 0.48, 0.36 and 0.04. All four together have to make 1. Then see how often there is an umbrella at all, 0.12 and 0.36, nearly every other day.</p>
<p>If somebody asks you in the morning without looking outside whether you will take an umbrella, that is almost a coin toss, 0.999 bits. If they know the weather, only 0.621 are left. The look out of the window was worth 0.378 bits. Keep this number in mind. In the next lesson it gets a name.</p>
{code('umbrella')}
<p>The program doesn&rsquo;t calculate the conditional entropy at all. It takes both together and subtracts the one. That is the chain rule, used backwards. In practice it is nearly always done like this, because it is less work.</p>
<h3>Does it always help to know more</h3>
<p>On average, yes. But not every single time. Imagine a lamp that nearly always burns. You are quite sure. Then somebody says: &ldquo;There was a thunderstorm last night.&rdquo; Now you don&rsquo;t know anything any more. You know more, and are less certain.</p>
<p>In language this happens all the time. After &ldquo;of&rdquo; the next word has 8.62 bits. After &ldquo;of the&rdquo; there are 11.02. The second word has opened a door behind which there is nearly every noun in English. Only if you average over all cases does knowing more never do any harm.</p>
{steps('The chain rule for a sentence', [
    'P(John went to Patna) = P(John) · P(went | John) · P(to | John went) · P(Patna | John went to).',
    'Take −log₂: the total surprise is the sum of the four surprises.',
    'With model probabilities 0.001, 0.05, 0.4 and 0.01 the surprises are 9.97 + 4.32 + 1.32 + 6.64.',
    eq('Total = 22.25 bits, and 0.001 × 0.05 × 0.4 × 0.01 = 2 × 10⁻⁷ = 2<sup>−22.25</sup>, which matches')])}
<p>The last box puts this together for a whole sentence. Each word is surprising to a certain degree, given what came before. Add it up, and you have the surprise of the sentence. &ldquo;John&rdquo; at the beginning is worth 10 bits, because it could have been anybody. &ldquo;To&rdquo; after &ldquo;went&rdquo; is hardly more than one. Every language model in the world works on this principle.</p>
''', kw=['joint entropy', 'conditional entropy', 'chain rule', 'umbrella example', 'conditioning reduces entropy', 'sentence probability'])

K.lesson('mutual', 'Mutual information', f'''
<h3>What do the two have in common</h3>
<p>Two friends meet after the holidays. If both have been to the same place, one can already tell half of the other&rsquo;s story. If one was at the seaside and the other stayed at home, each has to tell everything themselves. The common part is what can be left out.</p>
<p>Somebody in class called it &ldquo;common information&rdquo;, and it can hardly be said better. The official name is mutual information.</p>
{fxs(
    fx('Mutual information', '<i>I</i>(<i>X</i> : <i>Y</i>) = <i>H</i>(<i>Y</i>) − <i>H</i>(<i>Y</i> | <i>X</i>) = <i>H</i>(<i>X</i>) + <i>H</i>(<i>Y</i>) − <i>H</i>(<i>X</i>, <i>Y</i>)', 'The overlap of the two entropy circles, in bits. Many textbooks put a semicolon between X and Y in this notation.', key=True),
    fx('Probability form', '<i>I</i>(<i>X</i> : <i>Y</i>) = ∑<sub><i>x</i>,<i>y</i></sub> <i>p</i>(<i>x</i>, <i>y</i>) log₂ ' + frac('<i>p</i>(<i>x</i>, <i>y</i>)', '<i>p</i>(<i>x</i>) <i>p</i>(<i>y</i>)'), 'Zero exactly when p(x, y) = p(x) p(y) for every pair, which is independence.'))}
<p>The first formula is the calculation from the last lesson. Before I know it, minus after I know it. That was 0.999 minus 0.621. The second asks a different question, and the same comes out: how much more often do the two occur together than chance would bring them together?</p>
<p>Three things about it are worth knowing.</p>
<ul><li>If the two have nothing to do with each other, it is 0. Then they meet exactly as often as chance would have it, and the logarithm of 1 is 0.</li><li>It works in both directions. The umbrella says as much about the weather as the weather about the umbrella. That sounds odd, because the rain causes the umbrella and not the other way round. But this isn&rsquo;t about causes. It is only about what gives away what.</li><li>It is never negative. On average no clue makes you more stupid. You will see the proof in the next lesson.</li></ul>
{steps('Studying and passing', [
    '60% of students study. Of those, 90% pass. Of the rest, 20% pass.',
    'Joint: P(study, pass) = 0.54, P(study, fail) = 0.06, P(no study, pass) = 0.08, P(no study, fail) = 0.32.',
    'Marginals: P(pass) = 0.62. H(X) = H(0.6) = 0.971, H(Y) = H(0.62) = 0.958, H(X, Y) = 1.541.',
    eq('I(X : Y) = 0.971 + 0.958 − 1.541 = 0.388 bits'),
    'Cell by cell the four terms are +0.290, −0.116, −0.131 and +0.344. Single cells can be negative but the total cannot.'])}
<p>Here is the same thing with an exam. Out of 100 people 60 learn. Of those, 54 pass. Of the other 40, 8 pass. If I only know that somebody has learned, I am much more certain about their result. 0.388 bits more certain. Look at the last line. Two of the four parts are negative. Learned and failed is rarer than chance would have it. That is all right, only the sum must not be negative.</p>
<h3>Words that like each other</h3>
<p>For language you often want to know this not on average but for one particular pair. Does &ldquo;New&rdquo; go with &ldquo;Delhi&rdquo;? For this there is the pointwise version. It is easy to remember: how often do I see the pair, divided by how often I would see it if both were scattered about at random?</p>
{fxs(fx('Pointwise mutual information', 'PMI(<i>x</i>, <i>y</i>) = log₂ ' + frac('<i>p</i>(<i>x</i>, <i>y</i>)', '<i>p</i>(<i>x</i>) <i>p</i>(<i>y</i>)') + ' = log₂ ' + frac('c(<i>x y</i>) · <i>N</i>', 'c(<i>x</i>) · c(<i>y</i>)'), 'Above 0 the words attract, 0 means independent, below 0 they avoid each other. MI is the average of PMI over all pairs.', key=True))}
{viz('pmi')}
<p>Look at &ldquo;of the&rdquo; and &ldquo;New Delhi&rdquo;. &ldquo;Of the&rdquo; is 25 times more frequent. But both words are so common that they would constantly meet anyway, even without liking each other. So 1.84. &ldquo;Delhi&rdquo; is a rare word, and when it does turn up, &ldquo;New&rdquo; is in front of it very often. So 8.64. With &ldquo;powerful tea&rdquo; there is a 0. That is what somebody says who has only just learned English. People who grew up with it say &ldquo;strong tea&rdquo;, and nobody can explain why.</p>
{code('pmi')}
<p>Calculate the first row yourself. Expected by chance: 2,000 times 500, divided by a million, is 1. The pair would be there once. It is there 400 times. The logarithm of 400 is 8.64. That is all that the formula does.</p>
<p>In real text it is just as clear. In Brown there are 302 times &ldquo;york&rdquo;, and in front of it 296 times &ldquo;new&rdquo;.</p>
{table(['', 'Collocation', 'Association'], [
    ['Examples', 'New Delhi, fast food, strong tea, make a decision', 'new car, doctor and nurse'],
    ['Can a word be swapped?', 'No: quick food and powerful tea sound wrong', 'Yes: new bike, new dress'],
    ['Meaning', 'Often not built from the parts', 'Built from the parts'],
    ['PMI', 'Highest', 'Positive but lower']])}
<p>With the left column a word can&rsquo;t be exchanged. &ldquo;Quick food&rdquo; isn&rsquo;t &ldquo;fast food&rdquo;. With the right one it can: a new car, a new bicycle. This difference is worth gold when you want to find out whether two words form one thing. For a program that translates, &ldquo;fast food&rdquo; has to be treated as a single word, otherwise it becomes hurried food.</p>
{note('PMI over rewards rare pairs. Two words seen once, together, score log₂ N, more than New Delhi. Always use a minimum count, or a t-score or log likelihood ratio, alongside it.', 'warn')}
<p>Take this warning seriously. Two words that occur only once each and happen to stand next to each other get the highest value of all. The measure thinks they are inseparable. But they have only met once. As with people: whoever has only been seen once in their life, and then with somebody else, isn&rsquo;t necessarily married to them. This is why you ignore everything below a certain number.</p>
''', kw=['mutual information', 'PMI', 'pointwise mutual information', 'collocation', 'association', 'symmetry', 'independence', 'New Delhi'])

K.lesson('kl', 'KL divergence and cross entropy', f'''
<h3>The packing list for the wrong country</h3>
<p>Somebody has been to Norway every summer for twenty years. They have a perfect packing list. Rain jacket on top, warm socks, a little sun cream right at the bottom. This year they go to Sicily with the same list. Nothing on it is wrong. But they will have to dig right to the bottom of the bag for the sun cream every morning.</p>
<p>They have a picture of the weather in their head, and reality is a different one. How much does the wrong picture cost them?</p>
<p>In class somebody said it like this: if you build a model with data from New York and use it in India, it expects the wrong things all the time. In the language of the last chapter: it has given short names to what hardly ever comes there and long ones to what comes every day.</p>
{fxs(
    fx('Kullback Leibler divergence', '<i>D</i>(<i>p</i> ‖ <i>q</i>) = ∑<sub><i>x</i></sub> <i>p</i>(<i>x</i>) log₂ ' + frac('<i>p</i>(<i>x</i>)', '<i>q</i>(<i>x</i>)'), 'The average number of bits wasted by coding data from p with a code built for q.', key=True),
    fx('Cross entropy', '<i>H</i>(<i>p</i>, <i>q</i>) = −∑<sub><i>x</i></sub> <i>p</i>(<i>x</i>) log₂ <i>q</i>(<i>x</i>) = <i>H</i>(<i>p</i>) + <i>D</i>(<i>p</i> ‖ <i>q</i>)', 'Training a language model with cross entropy loss lowers the KL from the truth to the model, since H(p) is fixed by the data.', key=True))}
<p>The first number tells you how many bits you waste on average because you believe in q while p is true. If your picture is right, it is 0. The second number is what you pay in total: what is unavoidable, plus the waste.</p>
<p>You will meet the second one again in the second section of the course. When a neural network is trained, this very number is pushed down, step by step. Since the unavoidable part doesn&rsquo;t change, it is always the waste that shrinks. Training means: making your own picture more like the world.</p>
{viz('kl')}
<p>You see pairs of bars, the truth and the picture. Make both the same, and the waste is 0. Then set the rain to 0 in the picture. Now the number becomes infinite. Somebody has claimed that something can&rsquo;t happen, and it does happen. There is no price for this that would be high enough.</p>
{code('kl')}
<p>Look at the last line of the output. The other way round it is 0.6088 instead of 0.5387. Going to Sicily with the Norwegian list isn&rsquo;t just as bad as going to Norway with the Sicilian one. In the one case you have to dig, in the other you freeze. This is why it isn&rsquo;t called a distance, although it looks like one. A distance would be the same in both directions.</p>
<h3>It is never below zero</h3>
{steps("Gibbs' inequality: D(p ‖ q) ≥ 0", [
    'Use ln z ≤ z − 1 for z &gt; 0, with equality only at z = 1. The line z − 1 touches ln z at z = 1 and lies above it.',
    'Put z = q(x)/p(x) and sum over x with p(x) &gt; 0: Σ p ln(q/p) ≤ Σ p (q/p − 1) = Σ q − Σ p ≤ 1 − 1 = 0.',
    'The left side is −D(p ‖ q) × ln 2, so D(p ‖ q) ≥ 0.',
    'Equality needs q/p = 1 everywhere, that is p = q.',
    'Consequences: I(X : Y) ≥ 0, H(Y | X) ≤ H(Y), and no model has lower cross entropy than the truth.'])}
<p>The proof hangs on a single picture. Draw the curve of the logarithm and lay a ruler against it so that it touches at 1. The curve is below the ruler everywhere. From this one observation it all follows. No picture can be better than the truth. And because mutual information is nothing but such a waste, it can&rsquo;t become negative either. The promise from the last lesson has been kept.</p>
{table(['Example', 'D(p ‖ q)', 'D(q ‖ p)'], [
    ['p = (0.5, 0.25, 0.25), q uniform', '0.0850 bits', '0.0817 bits'],
    ['City A weather (0.7, 0.2, 0.1) against city B (0.3, 0.3, 0.4)', '0.539 bits', '0.609 bits'],
    ['p = (0.5, 0.5, 0), q = (0.4, 0.4, 0.2)', '0.322 bits', '∞']])}
<p>In the third row there is the infinite once more. If p has nothing in a place where q has something, it only costs a little. The other way round it costs everything.</p>
{note('If a model gives probability 0 to something that happens, KL and perplexity become infinite. That single fact is why every n-gram model in chapter 4 is smoothed, and why neural models use a softmax, which never outputs exactly 0.', 'exam')}
<p>This note is the bridge to the whole of the next step. A language model that has never seen a pair of words and therefore says &ldquo;impossible&rdquo; breaks down at the first new sentence. So even the unlikeliest thing has to be given a little bit. How this little bit is distributed fairly is a science in itself, and it is called smoothing.</p>
''', kw=['KL divergence', 'relative entropy', 'cross entropy', "Gibbs' inequality", 'asymmetric', 'domain shift', 'zero probability', 'smoothing'])

K.lesson('channel', 'The noisy channel', f'''
<h3>A bad connection</h3>
<p>You are on the phone with your father, and the line is terrible. You hear: &ldquo;I&rsquo;m in the ...arden, ...ulling up the ...arrots.&rdquo; You don&rsquo;t ask. You know your father, you know that he has a garden, and &ldquo;carrots&rdquo; fits with &ldquo;pulling up&rdquo;. In one second you have done two things at once. You have thought about what he is likely to say. And you have thought about which word would sound like this when it is chopped up.</p>
<p>This is Shannon&rsquo;s picture. Somebody sends something, on the way a noise gets into it, and somebody at the other end tries to work out what it was. Engineers can make the sending safer by adding something extra. With language we can&rsquo;t. People speak and type as they do. All we can do is guess cleverly.</p>
{fxs(
    fx('Noisy channel decoding', '<i>î</i> = argmax<sub><i>i</i></sub> <i>p</i>(<i>i</i> | <i>o</i>) = argmax<sub><i>i</i></sub> <i>p</i>(<i>i</i>) · <i>p</i>(<i>o</i> | <i>i</i>)', 'p(i) is the language model (how likely is this input). p(o | i) is the channel model (how likely is this output from it). Used for spelling correction, speech recognition, OCR and translation.', key=True),
    fx('Channel capacity', '<i>C</i> = max<sub><i>p</i>(<i>X</i>)</sub> <i>I</i>(<i>X</i> : <i>Y</i>)', 'A binary channel that flips 10% of bits has C = 1 − H(0.1) = 0.531 bits per use.'))}
<p>Read the formula as a multiplication of two opinions. The first one asks: is this something that people say? The second one asks: if they had said it, would what I have heard come out of it? Both have to say yes. A word that nobody uses loses. A word that sounds quite different loses as well.</p>
<p>There is one more term that has disappeared. By the rule of Bayes you would have to divide by how likely the thing you heard is. But it is the same for all candidates. If you want to know who is the tallest, it doesn&rsquo;t matter whether everybody is standing on the same box.</p>
{viz('noisychannel')}
<p>Somebody has typed &ldquo;acress&rdquo;. What did they mean? In the animation the four candidates compete. First give all of them the same chance for the typing error. Then &ldquo;across&rdquo; wins, simply because it is a common word. With the real chances &ldquo;actress&rdquo; wins. You leave out a t more easily than you turn an o into an e. Then imagine that the sentence says &ldquo;a versatile ...&rdquo;. Turn the control up, and &ldquo;actress&rdquo; pulls away. Turn it down to 0.2, and &ldquo;acres&rdquo; passes it.</p>
{steps('Correcting "acress"', [
    'Candidates with P(word) and P(acress | word), in the style of Kernighan, Church and Gale (1990): actress 1.4e-5 and 1.2e-4, across 2.9e-4 and 2.1e-6, acres 3.2e-5 and 3.1e-5, access 1.8e-4 and 1.0e-6.',
    'Products: actress 1.68e-9, across 6.09e-10, acres 9.92e-10, access 1.80e-10.',
    eq('Winner: actress, with share 1.68 ÷ 3.46 ≈ 0.485'),
    'across is a far more common word, but turning across into acress needs an unlikely change, so its channel probability is small.'])}
{code('channel')}
<p>The winner only has just under half. That is an honest answer. A good program wouldn&rsquo;t correct this without asking but would suggest it. The size of the share tells it how sure it may be. If your phone sometimes changes a word that you really did mean, somebody has set this limit too low.</p>
{scene('voice typing an address', '<p>A delivery app hears "I will be back soonish" and "I will be bassoon dish", which sound almost the same. The acoustic model (the channel) scores both about equally. The language model knows the first is a normal sentence and the second is not, so the product picks the right one. This is the same argmax as the spelling example.</p>')}
<p>It is remarkable how many things this one line has been used for. Correcting spelling. Understanding speech. Reading old handwriting. For a long time even translation was done like this: you pretend that a German sentence is really an English one that got badly damaged on the way, and you look for the original.</p>
{ladder(
    '<p>Knowing one thing can tell you about another: the weather tells you about umbrellas, "New" tells you about "Delhi". Mutual information measures how much.</p>',
    '<p>H(X,Y) = H(X) + H(Y|X), I(X : Y) = H(Y) − H(Y|X), PMI scores single word pairs, D(p‖q) ≥ 0 measures wasted bits, and the noisy channel picks argmax p(i) p(o|i).</p>',
    '<p>MI equals D(p(x,y) ‖ p(x)p(y)), which proves non negativity and subadditivity H(X,Y) ≤ H(X) + H(Y). Cross entropy loss equals entropy plus KL, so minimising it is maximum likelihood. Channel capacity is the largest MI over input distributions.</p>',
    '<p>Contrastive losses such as InfoNCE bound mutual information, I ≥ log N − L (Oord et al., 2018), which links CLIP style training to this chapter. Research studies estimating MI in high dimensions, the asymmetry of forward and reverse KL in model distillation, and noisy channel reranking in neural translation.</p>')}
<h3>A second example: the lighthouse of Fanad</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the headland of Fanad in the north of Ireland, Bríd rents out a small house to guests. Bookings come by phone, and the reception is dreadful. Her nephew Cathal helps her in summer. On the slate next to the phone he writes down what he understands.</p>
<p>&ldquo;A Mr ...ell, two nights, from the ...teenth.&rdquo; He looks at it and doesn&rsquo;t know what to do. &ldquo;Which one?&rdquo; Bríd puts down the iron. &ldquo;What did it sound like?&rdquo; &ldquo;Like thirteenth or fourteenth. Or fifteenth.&rdquo; She takes the calendar. &ldquo;The thirteenth is a Friday. The fourteenth is a Saturday. People come on Friday.&rdquo; So the thirteenth is more likely, even before he has heard anything. &ldquo;And how did he say it? Long or short?&rdquo; Cathal thinks. &ldquo;It was a long one at the front.&rdquo; Then the fourteenth can&rsquo;t be ruled out either.</p>
<p>&ldquo;What about the name?&rdquo; he asks. &ldquo;Bell or Farrell or O&rsquo;Donnell.&rdquo; &ldquo;Here in the north there&rsquo;s an O&rsquo;Donnell in every second house,&rdquo; says Bríd. &ldquo;But it was very short.&rdquo; &ldquo;How short?&rdquo; &ldquo;One bit.&rdquo; &ldquo;Then Bell,&rdquo; she says. &ldquo;Even if there are fewer of them.&rdquo;</p>
<p>She rings back anyway. It is a Mr Bell, and he is coming on the thirteenth. &ldquo;How did you know?&rdquo; &ldquo;I didn&rsquo;t know,&rdquo; she says. &ldquo;I only knew what I&rsquo;d bet on.&rdquo;</p>
<p>In August something else happens. A woman says clearly and distinctly, without any noise, that she will be arriving with a horse. Cathal writes &ldquo;house?&rdquo; on the slate. &ldquo;Why have you put that?&rdquo; asks Bríd. &ldquo;Because nobody comes with a horse.&rdquo; &ldquo;Did it sound like house?&rdquo; &ldquo;No. Quite clearly like horse.&rdquo; Bríd takes the sponge and wipes away the question mark. &ldquo;If you&rsquo;ve heard it that clearly,&rdquo; she says, &ldquo;it doesn&rsquo;t matter how rare it is.&rdquo;</p>
<p>On Saturday there is a brown mare standing on the lawn in front of the lighthouse.</p>
<h3>A wrong belief: what occurs together is connected</h3>
<p>&ldquo;The two words have a high value, so one has something to do with the other.&rdquo; Usually that is right. But the measure only sees that they meet. It doesn&rsquo;t know why. Ice cream and sunburn also have a lot in common, and still nobody gets burned by ice cream. It can also be the other way round. Two words that never occur together may be close relatives. &ldquo;Lift&rdquo; and &ldquo;elevator&rdquo; are hardly ever in the same text, because each text decides on one of them. In the next section of the course you will learn about a measure that notices even this. Here it is enough to know what this one can do and what it can&rsquo;t.</p>
<h3>What you should take with you</h3>
<p>If you know one thing, you usually know a little about another, and this little can be counted in bits. Together is the one plus what is still missing about the other. What both have in common is called mutual information, for single pairs of words PMI, and with rare pairs you have to be careful. A wrong picture of the world costs extra bits, and whoever says &ldquo;impossible&rdquo; pays an infinite price when it happens. And if something arrives damaged, multiply two opinions: how usual it is and how well it fits what you heard.</p>
<p>Something for today: listen to the next announcement at a station that is hard to understand. Pay attention to what you have really heard and what you have added. You are a noisy channel decoder, and a very good one.</p>
''', kw=['noisy channel', 'Bayes rule', 'language model', 'channel model', 'spelling correction', 'acress', 'channel capacity', 'binary symmetric channel'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'If X and Y are independent, I(X : Y) equals', ['1', '0', 'H(X)', 'H(X, Y)'], 1,
       'Neither tells you about the other.', 'p(x,y) = p(x)p(y), every log term is log 1 = 0.')
K.quiz('e', 'Which formula is the chain rule for entropy?', ['H(X,Y) = H(X) × H(Y)', 'H(X,Y) = H(X) + H(Y|X)', 'H(X,Y) = H(X) − H(Y)', 'H(X,Y) = I(X : Y)'], 1,
       'Specify X, then Y given X.', 'The joint uncertainty splits into X and the rest of Y.')
K.quiz('e', 'In the noisy channel model, p(i) is called', ['The channel model', 'The language model', 'The capacity', 'The noise'], 1,
       'How likely is the input itself.', 'p(i) scores the input as a sentence or word, which is a language model.')
K.quiz('m', 'Knowing the weather lowered the umbrella uncertainty from 0.999 to 0.621 bits. What is 0.378?', ['H(X)', 'I(X : Y)', 'H(X, Y)', 'D(p ‖ q)'], 1,
       'The saving from knowing X.', 'H(Y) − H(Y|X) is the mutual information.')
K.quiz('m', 'Is mutual information symmetric?', ['No, I(X : Y) > I(Y : X) always', 'Yes, I(X : Y) = I(Y : X)', 'Only for binary variables', 'Only when independent'], 1,
       'p(x,y) = p(y,x).', 'Every term of the sum is unchanged when the names are swapped.')
K.quiz('m', 'Is KL divergence symmetric?', ['Yes', 'No, D(p‖q) and D(q‖p) usually differ', 'Only for uniform q', 'It is always 0'], 1,
       'Check the weather example.', '0.539 against 0.609 bits. KL is not a distance.')
K.quiz('m', 'Why is "of the" not a strong collocation despite being very frequent?', ['It is rare', 'of and the are so common they meet often by chance, so PMI is only about 1.84 bits', 'It is ungrammatical', 'PMI ignores frequency'], 1,
       'PMI divides by the chance level.', 'c(x)c(y)/N is large for two very common words, so the ratio stays small.')
K.quiz('h', 'Can H(Y | X = x) for one specific x be larger than H(Y)?', ['Never', 'Yes, but the average H(Y|X) cannot exceed H(Y)', 'Only if X = Y', 'Only for continuous variables'], 1,
       'Brown: after "of the" the next word has more entropy than after "of".', 'Pointwise conditioning can raise uncertainty, expected conditioning cannot.')
K.quiz('h', 'A model gives probability 0 to an event that occurs. Its D(p ‖ q) is', ['0', '1', 'Infinite', 'Negative'], 2,
       'log of p/0.', 'The term p log(p/0) is infinite, which is why models are smoothed.')
K.quiz('h', 'Why can P(o) be dropped when choosing argmax_i P(i | o)?', ['P(o) is always 1', 'P(o) is the same for every candidate i', 'P(o) is 0', 'It cannot be dropped'], 1,
       'o is fixed during the search.', 'Dividing all scores by the same positive constant keeps the same winner.')
K.quiz('x', 'Minimising cross entropy H(p, q) over a model q is the same as minimising', ['H(p)', 'D(p ‖ q)', 'D(q ‖ p)', 'I(X : Y)'], 1,
       'H(p, q) = H(p) + D(p ‖ q).', 'H(p) does not depend on q, so only the KL term can be lowered.')
K.quiz('x', 'Which is the capacity of a binary channel that flips each bit with probability 0.5?', ['1 bit', '0.5 bits', '0 bits', '0.531 bits'], 2,
       'The output tells you nothing.', 'C = 1 − H(0.5) = 1 − 1 = 0.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'P(sunny) = 0.6 and P(umbrella | sunny) = 0.2. What is P(sunny, umbrella)?', '0.12', 'Multiply along the branch.',
       ['p(x, y) = p(x) p(y | x).', 'p(sunny) = 0.6, p(umbrella | sunny) = 0.2.', eq('0.6 × 0.2 = 0.12')], check=0.12, tol=1e-9)
K.calc('e', 'In a 1,000,000 word corpus, c(new) = 2,000, c(car) = 1,000 and c(new car) = 20. What is PMI(new, car) in bits? Two decimals.', '3.32', 'log₂ of c(xy) N / (c(x) c(y)).',
       ['c(xy) × N = 20 × 10⁶ = 2 × 10⁷.', 'c(x) c(y) = 2,000 × 1,000 = 2 × 10⁶.', eq('PMI = log₂ 10 = 3.32 bits')], check=3.321928094887362, tol=0.005)
K.calc('e', 'H(X) = 0.971 and H(Y | X) = 0.621 bits. What is H(X, Y)?', '1.592', 'Chain rule.',
       ['Chain rule: H(X, Y) = H(X) + H(Y | X).', 'Add the two numbers.', eq('0.971 + 0.621 = 1.592 bits')], check=1.592, tol=0.0005)
K.calc('m', 'Using c(new) = 2,000, c(Delhi) = 500, c(New Delhi) = 400 and N = 10⁶, what is PMI(New, Delhi)? Two decimals.', '8.64', 'Compute the ratio first.',
       ['400 × 10⁶ = 4 × 10⁸.', '2,000 × 500 = 10⁶.', eq('PMI = log₂ 400 ≈ 8.64 bits')], check=8.643856189774725, tol=0.005)
K.calc('m', 'For the joint table P(a,0) = 0.25, P(a,1) = 0.25, P(b,0) = 0.40, P(b,1) = 0.10, what is H(X, Y)? Three decimals.', '1.861', 'Sum −p log₂ p over the four cells.',
       ['Two cells of 0.25 give 0.5 + 0.5 = 1.0.', '0.40 gives 0.529 and 0.10 gives 0.332.', eq('H(X, Y) = 1.0 + 0.529 + 0.332 = 1.861 bits')], check=1.860964047443681, tol=0.0005)
K.calc('m', 'For the same table, H(X) = 1 and H(Y) = 0.934. What is I(X : Y)? Three decimals.', '0.073', 'H(X) + H(Y) − H(X, Y).',
       ['H(X) + H(Y) = 1.934.', 'H(X, Y) = 1.861.', eq('I = 1.934 − 1.861 = 0.073 bits'), 'A weak dependence.'], check=0.07310400793180993, tol=0.0005)
K.calc('m', 'p = (0.5, 0.25, 0.25) and q = (1/3, 1/3, 1/3). What is D(p ‖ q) in bits? Four decimals.', '0.0850', 'Cross entropy minus entropy is easiest.',
       ['H(p) = 0.5 + 0.5 + 0.5 = 1.5 bits.', 'H(p, q) = −Σ p log₂ ⅓ = log₂ 3 = 1.5850.', eq('D = 1.5850 − 1.5 = 0.0850 bits')], check=0.08496250072115619, tol=0.00005)
K.calc('h', 'p = (0.7, 0.2, 0.1), q = (0.3, 0.3, 0.4). What is D(p ‖ q)? Three decimals.', '0.539', 'Three terms p log₂(p/q).',
       ['0.7 log₂(0.7/0.3) = 0.7 × 1.222 = 0.856.', '0.2 log₂(0.2/0.3) = −0.117.', '0.1 log₂(0.1/0.4) = −0.200.', eq('D = 0.856 − 0.117 − 0.200 = 0.539 bits')], check=0.5386821947912824, tol=0.0005)
K.calc('h', 'In the acress example, what share of P(word | acress) does actress get? Three decimals.', '0.485', 'Normalise the products.',
       ['Products: 1.68e-9, 6.09e-10, 9.92e-10, 1.80e-10.', 'Sum = 3.461e-9.', eq('1.68e-9 ÷ 3.461e-9 ≈ 0.485')], check=0.48540884137532503, tol=0.0005)
K.calc('h', 'What is the capacity of a binary symmetric channel that flips 10% of bits? Three decimals.', '0.531', 'C = 1 − H(0.1).',
       ['H(0.1) = −0.1 log₂ 0.1 − 0.9 log₂ 0.9 = 0.332 + 0.137 = 0.469.', 'H(Y) can reach 1 bit with equally likely inputs.', eq('C = 1 − 0.469 = 0.531 bits per use')], check=0.5310044064107188, tol=0.0005)
K.calc('x', 'Brown: c(new) = 1,635, c(york) = 302, c(new york) = 296, N = 991,429. What is PMI(new, york)? Two decimals.', '9.22', 'log₂(296 × 991,429 ÷ (1,635 × 302)).',
       ['Numerator: 296 × 991,429 = 293,462,984.', 'Denominator: 1,635 × 302 = 493,770.', 'Ratio ≈ 594.3.', eq('PMI = log₂ 594.3 ≈ 9.22 bits')], check=9.215123639631788, tol=0.005)

# ---------------------------------------------------------------- assignments
K.assign('mi', 'm', 'Mutual information from a joint table',
         '<p>Write <code>mutual_info(joint)</code>. joint is a list of rows, joint[i][j] = P(X = i, Y = j). Return I(X : Y) in bits rounded to 3 decimals.</p>',
         '''
import math

def mutual_info(joint):
    # your code here
    pass
''', [('mutual_info([[0.12, 0.48], [0.36, 0.04]])', 0.378), ('mutual_info([[0.25, 0.25], [0.40, 0.10]])', 0.073), ('mutual_info([[0.25, 0.25], [0.25, 0.25]])', 0.0)],
         '''
import math

def mutual_info(joint):
    px = [sum(r) for r in joint]
    py = [sum(c) for c in zip(*joint)]
    total = 0.0
    for i, row in enumerate(joint):
        for j, p in enumerate(row):
            if p > 0:
                total += p * math.log2(p / (px[i] * py[j]))
    return round(total, 3)
''', 'Row sums give p(x), column sums give p(y). Then use the probability form.', '<p>The first test is the umbrella example, the second is practice problem P5, the third is two independent fair coins.</p>')
K.assign('pmi', 'e', 'Rank pairs by PMI',
         '<p>Write <code>rank_pmi(pairs, N)</code>. pairs is a list of <code>[name, cx, cy, cxy]</code> with cxy &gt; 0. Return the names sorted from highest to lowest PMI.</p>',
         '''
import math

def rank_pmi(pairs, N):
    # your code here
    pass
''', [("rank_pmi([['of the', 40000, 70000, 10000], ['ice cream', 3000, 2500, 900], ['white house', 6000, 4000, 700]], 10**6)", ['ice cream', 'white house', 'of the']),
      ("rank_pmi([['a', 10, 10, 1]], 100)", ['a'])],
         '''
import math

def rank_pmi(pairs, N):
    score = lambda p: math.log2(p[3] * N / (p[1] * p[2]))
    return [p[0] for p in sorted(pairs, key=score, reverse=True)]
''', 'Compute PMI for each pair, then sort.', '<p>ice cream 6.91, white house 4.87, of the 1.84 bits. The most frequent pair is the weakest collocation.</p>')
K.assign('kl', 'h', 'KL divergence with zeros',
         '<p>Write <code>kl(p, q)</code> that returns D(p ‖ q) in bits rounded to 3 decimals. Terms with p = 0 add nothing. If some q is 0 where p &gt; 0, return the string <code>"inf"</code>.</p>',
         '''
import math

def kl(p, q):
    # your code here
    pass
''', [('kl([0.5, 0.5, 0], [0.4, 0.4, 0.2])', 0.322), ('kl([0.4, 0.4, 0.2], [0.5, 0.5, 0])', 'inf'), ('kl([0.7, 0.2, 0.1], [0.7, 0.2, 0.1])', 0.0)],
         '''
import math

def kl(p, q):
    total = 0.0
    for a, b in zip(p, q):
        if a == 0:
            continue
        if b == 0:
            return "inf"
        total += a * math.log2(a / b)
    return round(total, 3)
''', 'Check p first, then q, before taking the log.', '<p>The second test is practice problem P8: a model that rules out an event that happens pays infinitely many bits.</p>')

K.must('Joint and conditional', 'H(Y|X) = Σ p(x) H(Y|X=x) = −Σ p(x,y) log p(y|x). Chain rule H(X,Y) = H(X) + H(Y|X). Umbrella: 0.971 + 0.621 = 1.592.')
K.must('Mutual information', 'I = H(Y) − H(Y|X) = H(X) + H(Y) − H(X,Y) = Σ p(x,y) log p(x,y)/(p(x)p(y)). Symmetric, ≥ 0, 0 iff independent. Umbrella 0.378.')
K.must('PMI', 'log₂ c(xy)N/(c(x)c(y)). New Delhi 8.64, new car 3.32. Collocations score highest. Rare pairs are over rewarded.')
K.must('KL and cross entropy', 'D(p‖q) = Σ p log p/q ≥ 0, not symmetric, infinite if q = 0 where p > 0. H(p,q) = H(p) + D(p‖q).')
K.must('Noisy channel', 'argmax p(i) p(o|i): language model times channel model. acress → actress (0.485). BSC 10%: C = 0.531.')

T = K.topic(
    slug='information', topic='information', step=(3, 'Information and surprise', 'nlp-info', 'Measure how predictable language is with Zipf\'s law, entropy, mutual information and the noisy channel.', 'College and masters'),
    title='Mutual information, KL and the noisy channel', short='Information between variables', badge='3.3', minutes=45,
    lead='Measure how much one thing tells you about another, find word pairs that belong together, count the bits a wrong model wastes, and correct typos with the noisy channel.',
    desc='Joint and conditional entropy with the umbrella example, the chain rule, mutual information and its proofs, PMI and collocations such as New Delhi, KL divergence and cross entropy with Gibbs\' inequality, and noisy channel spelling correction with channel capacity.',
    summary='Joint and conditional entropy, the chain rule, mutual information and PMI, KL divergence and cross entropy, and noisy channel decoding.',
    keywords=['mutual information', 'conditional entropy', 'chain rule', 'PMI', 'collocation', 'KL divergence', 'cross entropy', 'noisy channel'],
    recap='<p>Context helps because variables share information. Conditional entropy is what remains, mutual information is what is shared, KL is the price of a wrong model, and the noisy channel combines a language model with an error model to decode.</p>')
