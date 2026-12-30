# NLP section, chapter 5.1: exam revision for the neural NLP part. Organised by the kind of exam rather than by topic:
# school and first year questions, university semester and IIT course numericals, MCQ, MSQ and numerical answer papers
# in the NPTEL and GATE style (with negative marking), and derivations in the style of MIT, Stanford and Cambridge.
# Every question is an original practice question in the style of that tier, not a copy of a past paper, and every
# number was checked with Python. The course's own quiz remarks come from the lecture transcript: 10 questions in about
# 20 minutes, MCQ and MSQ plus numericals, a calculator allowed, formulas given, negative marking, and questions from the
# steps of neural networks, word embeddings, the co-occurrence matrix and GloVe.
from cvkit import Kit, fx, fxs, frac, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('drill', r'''
# Exam drill: softmax, cross-entropy, perplexity and the gradient y_hat - y in one go
import math
scores = [float(x) for x in input("scores (logits), space separated: ").split()]
gold = int(input("position of the gold word, starting at 1: ")) - 1
m = max(scores)
e = [math.exp(s - m) for s in scores]
p = [v / sum(e) for v in e]
print("softmax      =", [round(v, 4) for v in p])
print("cross-entropy =", round(-math.log(p[gold]), 4), " perplexity of this one step =", round(1 / p[gold], 4))
print("gradient dJ/dz = y_hat - y =", [round(v - (1 if i == gold else 0), 4) for i, v in enumerate(p)])
''', stdin='2 1 0.1\n1\n')

K.code('counts', r'''
# Every parameter count of the course in one table (no biases)
rows = [
    ("RNN LM, one-hot 5, hidden 6", 5 * 6 + 6 * 6 + 6 * 5),
    ("RNN POS tagger, E 300, H 50, 50 tags", 300 * 50 + 50 * 50 + 50 * 50),
    ("RNN NER tagger, 5 types in BIO (11 labels)", 300 * 50 + 50 * 50 + 50 * 11),
    ("BiLSTM, E 60, H 32 each way, 4 tags", 2 * 4 * 32 * (60 + 32) + 64 * 4),
    ("skip-gram, V 10,000, d 300", 2 * 10000 * 300),
    ("GloVe notebook, V 21, d 20, two biases", 2 * 21 * 20 + 2 * 21),
    ("seq2seq Spanish to French (stated assumptions)", 35000 * 256 + 45000 * 256 + 256 * 128 + 128 * 128 + 128 * 256 + 2 * 256 * 256 + 256 * 128 + 384 * 45000),
]
for name, n in rows:
    print(name.ljust(48), format(n, ","))
''')

K.lesson('map', 'How the neural NLP part is examined', f'''
<h3>Laying the table before the guests come</h3>
<p>An hour before the guests come, nobody starts learning to cook. You go through the kitchen and check. Are the plates warm? Is there salt on the table? Where is the corkscrew? What is missing now can still be fetched.</p>
<p>This chapter is that hour. There is nothing new in it. It shows you what questions about neural networks and language look like, from school to the research universities, works through some of them with you, and each time says in which chapter the thing itself is explained. The questions are practice questions that were written for this page in the style of each kind of exam. They aren&rsquo;t copied from real papers.</p>
<p>First how it works in this course, as it was announced in class: about ten questions in twenty minutes. Some with one right cross, some with several, some where you have to work something out. A calculator is allowed, the formulas are given, and wrong answers cost points. Two minutes per question. That sounds tight, and it is. But the formulas are there, so nobody wants to know whether you can recite them. They want to know whether you know what to put in where.</p>
{table(['Tier', 'Typical format', 'What earns the marks', 'Where to practise'], [
    ['School and first year', 'Short answers, small sums, one formula', 'Clear definitions with an example', 'Lesson 2'],
    ['University semester and IIT course exams', 'Numericals by hand, parameter counts, compare and contrast', 'Formula first, every step shown, the answer with its meaning', 'Lesson 3'],
    ['NPTEL and GATE style papers', 'MCQ, MSQ and numerical answer type, negative marking', 'Speed, spotting the trap option, exact rounding', 'Lesson 4'],
    ['MIT, Stanford and Cambridge style', 'Derivations, design and critique', 'Assumptions named, a complete argument, when it fails', 'Lesson 5']])}
<p>Find your row. The same knowledge is tested in very different ways. At school you explain with an example. In a semester exam every step counts. In a multiple choice paper nobody sees your steps, only the cross. And at the research universities the number hardly matters, there it is about the reasons.</p>
<h3>The twelve that nearly always come</h3>
<p>If you only have one evening, take these. Cover up the page, say each one aloud and give an example. Where you hesitate, go back to the chapter.</p>
<ul><li>One step downhill, and how large it may be at most (chapter 1.1)</li><li>One neuron with a sigmoid, the chain rule, and once back through it (chapters 1.2 and 1.3)</li><li>Hooks and addresses, the cosine, and the company that a word keeps (chapter 2.1)</li><li>The pairs for skip-gram, the chance with softmax, and how many knobs (chapter 2.2)</li><li>The guessing game with invented pairs, the three quarters, and the 44 sigmoids (chapter 2.3)</li><li>The table of neighbours by hand, the ratio, the cost and the weight in GloVe (chapter 2.4)</li><li>The spoon and the banquet, the snippets of fastText, and taking out one direction (chapter 2.5)</li><li>The chance of a sentence, the RNN, the cost and the perplexity (chapter 3.1)</li><li>BIO with 2n + 1 labels, and the answers 20,000 and 18,050 (chapter 3.2)</li><li>The taps of the LSTM and the GRU, and the answer 23,808 (chapter 3.3)</li><li>The conditional language model and the bottleneck (chapter 4.1)</li><li>Attention by hand, and greedy against the scouts (chapters 4.2 and 4.3)</li></ul>
''', kw=['exam pattern', 'revision', 'MCQ', 'MSQ', 'negative marking', 'IIT', 'NPTEL', 'GATE', 'MIT', 'Stanford', 'Cambridge'])

K.lesson('school', 'Tier 1: school and first year', f'''
<h3>Explaining it to your grandmother</h3>
<p>At this level somebody wants to see that you have understood an idea. The best test for that is whether you could explain it to somebody who has never heard of it. A formula and an example, that is usually the full mark. A formula alone is half.</p>
{fxs(fx('Sigmoid', 'σ(z) = ' + frac('1', '1 + e<sup>−z</sup>'), 'Squashes any number into 0 to 1.', key=True),
     fx('Cosine similarity', 'cos(a, b) = ' + frac('a · b', '‖a‖ ‖b‖'), '1 same direction, 0 unrelated, −1 opposite.', key=True),
     fx('Gradient descent', 'w ← w − η ' + frac('∂J', '∂w'), 'Step downhill by the learning rate times the slope.', key=True))}
<p>Say one sentence for each of the three. The first squashes any number so that it lies between 0 and 1. The second asks whether two arrows point in the same direction, no matter how long they are. The third takes a small step downhill.</p>
{steps('Question 1. Why can one-hot vectors not show that "hotel" and "motel" are similar?', [
    'Each word has a 1 in its own position and 0 elsewhere.',
    'The dot product of two different one-hot vectors is always 0.',
    'So every pair of different words is equally unrelated. Dense word vectors fix this.'])}
<p>The first question is one to explain. Take the hooks in the cloakroom. Hook 17 and hook 18 are next to each other, but that says nothing about the coats. If you write down the calculation as well, &ldquo;the product is always 0&rdquo;, then you have both the idea and the evidence.</p>
{steps('Question 2. Cosine similarity of (1, 2) and (2, 4).', [
    'Dot product 1 × 2 + 2 × 4 = 10.',
    'Lengths √5 and √20, product √100 = 10.',
    eq('cos = 10 ÷ 10 = 1, the same direction')])}
<p>Did you notice beforehand that (2, 4) is simply twice (1, 2)? Then you could have known the answer without calculating. The same direction, so 1. It pays to look for five seconds before you start calculating. And it is a good check afterwards.</p>
{steps('Question 3. J(w) = (w − 3)², w = 0, η = 0.1. Find w after one step.', [
    'Slope dJ/dw = 2(w − 3) = −6.',
    'w ← 0 − 0.1 × (−6).',
    eq('w = 0.6, a step towards the minimum at 3')])}
<p>The most frequent mistake here is the sign. The slope is −6. Minus 0.1 times minus 6 makes plus 0.6. So w gets larger, and it should, because the lowest point is at 3. If you get −0.6, you have gone uphill. You can always check this way: am I closer than before?</p>
{steps('Question 4. Turn "Sachin Tendulkar played for India" into BIO tags with PER and GPE.', [
    'Sachin begins a person: B-PER. Tendulkar continues it: I-PER.',
    'played and for are outside: O, O.',
    eq('India: B-GPE')])}
<p>Go through it word by word and ask at each one: does something begin here, does it belong to the one in front, or is it nothing? And why GPE for India and not LOC? Because a country has a government.</p>
<p>These four are also popular for short answers: what a language model does (chapter 3.1), why &ldquo;the cat&rdquo; beats &ldquo;a cat&rdquo; (chapter 4.3), what the tap for forgetting is good for (chapter 3.3), and the sentence about the company that a word keeps (chapter 2.1). Prepare two sentences and an example for each of them, today.</p>
{note('Do not confuse similarity with relatedness. "cup" and "coffee" are related (they appear together) but not similar (one is a container, one is a drink).', 'warn')}
''', kw=['sigmoid', 'cosine similarity', 'gradient descent', 'one-hot', 'BIO', 'short answer'])

K.lesson('semester', 'Tier 2: university semester and IIT course exams', f'''
<h3>Showing your working</h3>
<p>In a semester exam you get sizes or vectors and have to work it out by hand. Here is a rule that is worth more points than any formula: write in such a way that somebody could find your mistake. If in the third line you typed something wrong but the way was right, you often lose only one point. If there is only a wrong number, you lose all of them.</p>
<p>So: first the formula in letters. Then the numbers put in. Then the result. Then one sentence about what it means.</p>
{code('counts')}
<p>Here are all the knobs of the course in one table. Don&rsquo;t learn them by heart. Cover up the right-hand column and work them out, one after another. If you can do all seven, no question about counting can frighten you any more.</p>
{viz('paramcount')}
<p>And if you want more of them, make up sizes yourself. First on paper and then here. Do it until you get three right in a row.</p>
{steps('Question 5. Skip-gram with V = 6,000, d = 200, window 2. (a) one-hot size (b) hidden size (c) training pairs from an 8 word sentence.', [
    '(a) The one-hot input has V = 6,000 entries.',
    '(b) The hidden layer is the embedding, 200 numbers.',
    '(c) Middle words have 4 neighbours, edge words fewer: 2 + 3 + 4 × 4 + 3 + 2.',
    eq('= 26 training pairs')])}
<p>For the pairs it is best to draw eight little circles in a row. The first can only look to the right, two neighbours. The second has one on the left and two on the right, three. The four in the middle have four each. Then again three and two. Anybody who simply writes 8 times 4 has forgotten that the row has an end.</p>
{steps('Question 6. Co-occurrence with window 1 on "I like NLP . I like deep learning .". Find X(I, like) and X(like, NLP).', [
    'Treat each sentence separately. "I like" appears in both sentences.',
    'X(I, like) = 2 with a symmetric window.',
    'X(like, NLP) = 1 from the first sentence.',
    eq('X(I, like) = 2, X(like, NLP) = 1')])}
<p>Make strokes, as with the canteen. And before you begin, write down two things: each sentence on its own, and I look to both sides. In the next exam it may say &ldquo;only to the right&rdquo;. Then other numbers come out.</p>
{steps('Question 7. GloVe with x<sub>max</sub> = 100, α = 0.75. Compute f(10) and f(150).', [
    'f(10) = (10 ÷ 100)<sup>0.75</sup> = 0.1<sup>0.75</sup>.',
    eq('f(10) = 0.1778'),
    eq('f(150) = 1 because 150 ≥ x<sub>max</sub>')])}
<p>For 0.1 to the power of 0.75 you need the calculator. The second part needs none. Anything above the limit gets a 1. Many people calculate it anyway and get 1.36. That would mean that a frequent pair counts more than fully, and that is just what the bar is there to prevent.</p>
{steps('Question 8. Dot-product attention: encoder states [1, 0] and [0, 1], decoder state [2, 0]. Context vector.', [
    'Scores 2 and 0.',
    'Weights e² ÷ (e² + 1) = 0.8808 and 0.1192.',
    eq('context = 0.8808 [1, 0] + 0.1192 [0, 1] = [0.8808, 0.1192]')])}
<p>This is the small version of the problem from the lecture. Two scores, 2 and 0. e to the power of 0 is 1 and not 0, that is where people slip. The first gets 88 percent. And because the signs are so simple here, you can see the shares directly in the result.</p>
{note('Units and assumptions earn marks. Write "excluding biases", "natural log", "window counted on both sides" next to the answer.', 'exam')}
''', kw=['numericals', 'parameter counts', 'skip-gram pairs', 'co-occurrence', 'GloVe weighting', 'attention'])

K.lesson('mcq', 'Tier 3: MCQ, MSQ and numerical answer papers', f'''
<h3>The quiz where wrong answers cost something</h3>
<p>With these papers it isn&rsquo;t about showing anything. It is about being right quickly. And you have to know when it is better to say nothing.</p>
{fxs(fx('Expected mark of a guess', 'E = p · (+1) + (1 − p) · (−m)', 'p chance of being right, m the penalty per wrong answer.', key=True))}
<p>This line works out whether guessing is worthwhile. How often am I right times what I get, minus how often I am wrong times what it costs.</p>
{steps('Question 9. Four options, +1 for right, −1/3 for wrong. Is a blind guess worth it? And after ruling out one option?', [
    'Blind: p = 1/4, E = 1/4 − 3/4 × 1/3 = 0. No gain on average.',
    'One option ruled out: p = 1/3, E = 1/3 − 2/3 × 1/3 = 1/9.',
    eq('Guess only when you can eliminate at least one option')])}
<p>With four options and a third of a point off, blind guessing is exactly zero. You gain nothing and lose nothing, apart from time. But as soon as you can rule out one with certainty, it is worth it. One ninth of a point per question isn&rsquo;t a lot. Over thirty questions it is three points. So the first look goes to the answers and not to the question: which of these certainly can&rsquo;t be right?</p>
{steps('Question 10 (MSQ). Which are true of negative sampling? (A) it replaces the softmax with sigmoids (B) noise words come from U(w)<sup>3/4</sup> (C) the true context can be a negative (D) only 1 + K output vectors change per pair.', [
    '(A) True, binary logistic regressions.',
    '(B) True, the 3/4 power.',
    '(C) False, the notebook skips the true context word.',
    eq('Answer: A, B and D')])}
<p>If several may be right, treat each like a question of its own. Right or wrong? Don&rsquo;t let yourself be influenced by how many you have already ticked. In this example (C) sounds plausible because the invented words are drawn at random. But in the notebook a real neighbour is skipped. If one is wrong, usually everything is lost. So rather leave out one that you aren&rsquo;t sure about than spoil three that are certain, but look at the rules first, they differ.</p>
{steps('Question 11 (numerical). Window 2, K = 5, full window. Sigmoid computations per centre word?', [
    '4 context words.',
    'Each: 1 positive + 5 negatives = 6.',
    eq('4 × 6 = 24')])}
<p>24. In the lecture it was ten invented words and 44. If you only learned the 44 by heart, you will tick it here. That is exactly why the examiner chose other numbers. Learn the way: neighbours times one plus the invented ones.</p>
{table(['Trap', 'How to avoid it'], [['log base', 'perplexity = exp(J) with natural logs, 2<sup>H</sup> with bits'], ['counting T in RNN parameters', 'weights are shared, length does not matter'], ['BIO count', '2n + 1, not 2n'], ['top-p', 'keep words until the sum reaches p, include the one that crosses it'], ['beam size 1', 'is greedy decoding'], ['rounding', 'keep 4 or more decimals until the final line']])}
<p>These six traps are worth more than ten formulas. Read them once more immediately before the exam. In every one of them somebody has built in an answer that looks right if you don&rsquo;t watch out. With BIO, for example, 2n is certain to be one of the options.</p>
<h3>How to divide up twenty minutes</h3>
<p>First go through all the questions once and only do those that you can do straight away. That takes about six minutes and gives you half the points and some calm. Then those that you have to calculate. Leave at least two minutes at the end to compare the crosses. If you have been sitting at one for more than three minutes, leave it. The next one brings just as many points.</p>
''', kw=['MCQ', 'MSQ', 'negative marking', 'expected value', 'numerical answer', 'traps'])

K.lesson('derive', 'Tier 4: derivations, design and critique', f'''
<h3>When somebody asks why</h3>
<p>A child asks &ldquo;why&rdquo; until you have nothing left to say. In this kind of exam the examiner is the child. It isn&rsquo;t enough that something works. You should be able to say why, and when it doesn&rsquo;t.</p>
{steps('Derivation 1. Softmax with cross-entropy gives the gradient ŷ − y.', [
    'J = −log ŷ<sub>c</sub> with ŷ<sub>k</sub> = e<sup>z<sub>k</sub></sup> ÷ ∑<sub>j</sub> e<sup>z<sub>j</sub></sup>, so J = −z<sub>c</sub> + log ∑<sub>j</sub> e<sup>z<sub>j</sub></sup>.',
    '∂J/∂z<sub>k</sub> = −[k = c] + e<sup>z<sub>k</sub></sup> ÷ ∑<sub>j</sub> e<sup>z<sub>j</sub></sup> = ŷ<sub>k</sub> − y<sub>k</sub>.',
    'Example: ŷ = [0.1, 0.6, 0.2, 0.1], gold 2. Gradient = [0.1, −0.4, 0.2, 0.1].',
    eq('∂J/∂z = ŷ − y: push the gold score up, the others down in proportion')])}
<p>The first derivation is the most important one in this whole course. Practise it until you can write it without looking. The trick is in the first line: the logarithm of a fraction is the upper part minus the lower. The logarithm and the e cancel each other out at the top. What is left is a sum, and its slope is again the softmax. At the end there is &ldquo;what I expected minus what came&rdquo;, and with this one line you have explained the output layer of nearly every network.</p>
{steps('Derivation 2. Why does a plain RNN forget, and why does the LSTM cell help?', [
    '∂h<sup>(t)</sup>/∂h<sup>(j)</sup> = ∏ diag(tanh′) W<sub>h</sub>, so its size is at most (‖W<sub>h</sub>‖)<sup>t−j</sup> for tanh.',
    'If ‖W<sub>h</sub>‖ < 1 this shrinks exponentially: the gradient vanishes.',
    'For the LSTM, c<sup>(t)</sup> = f ⊙ c<sup>(t−1)</sup> + i ⊙ c̃ gives ∂c<sup>(t)</sup>/∂c<sup>(t−1)</sup> ≈ diag(f).',
    eq('The factor is a learned gate, near 1 when memory should be kept')])}
<p>Here you compare two rows of factors. In the ordinary network there is always the same table in it, and whatever is multiplied by itself often enough either disappears or explodes. In the LSTM there is a tap that the network itself turns. Say both, and also say the limit: it is better, but it isn&rsquo;t perfect.</p>
{steps('Derivation 3. From probability ratios to the GloVe model.', [
    'Want F((w<sub>i</sub> − w<sub>j</sub>)·w̃<sub>k</sub>) = P(k | i) ÷ P(k | j).',
    'Choose F = exp, then w<sub>i</sub>·w̃<sub>k</sub> = log P(k | i) = log X<sub>ik</sub> − log X<sub>i</sub>.',
    'Absorb log X<sub>i</sub> into b<sub>i</sub> and add b̃<sub>k</sub> for symmetry.',
    eq('w<sub>i</sub>·w̃<sub>k</sub> + b<sub>i</sub> + b̃<sub>k</sub> = log X<sub>ik</sub>, fitted by weighted least squares')])}
<p>With the third you begin with a wish and see what follows from it. The ratio should come out of a difference. Which function turns a difference into a ratio? The e to the power of, because e to the power of a minus b is one divided by the other. After that there is no longer any choice. Whoever tells this as a story, &ldquo;I want this, so I have to do that&rdquo;, convinces more than somebody who writes down five lines.</p>
{steps('Design question. You must translate between two low-resource languages with 20,000 parallel sentences. Propose a system and critique it.', [
    'Start from a multilingual pre-trained model (transfer learning) rather than training from scratch.',
    'Add back translated data from monolingual text in the target language.',
    'Decode with beam search (k about 5) and length normalisation.',
    'Risks: synthetic data copies the errors of the back translation model, and BLEU on a tiny test set is noisy. Report confidence intervals.'])}
<p>For a design question there are points for three things: for a decision, for the reason and for the weakness. &ldquo;I take a ready-made model, because 20,000 sentences are far too few to begin from nothing. It could be that it knows neither of the two languages. I would check that first by ...&rdquo; Many people only write down what is good about their idea. The weak points bring just as much, and nobody holds it against you if your own idea has some.</p>
{ladder(
    '<p>At school level, explain ideas with examples and do one-step sums: a sigmoid, a cosine, a single gradient step.</p>',
    '<p>At university level, compute by hand: parameter counts, co-occurrence entries, GloVe weights, attention weights, perplexity. Show every step.</p>',
    '<p>In competitive papers, recognise the formula fast, avoid traps around log bases, BIO counts and shared weights, and guess only when an option is ruled out.</p>',
    '<p>At research level, derive gradients, explain why gating and attention fix gradient flow, and critique designs with their failure modes and evaluation risks.</p>')}
''', kw=['derivation', 'softmax gradient', 'vanishing gradient proof', 'GloVe derivation', 'design', 'critique'])

K.lesson('sheet', 'Formula sheet and last minute checks', f'''
<h3>The slip on the fridge</h3>
<p>Many families have a slip on the fridge with everything that has to be thought of before a journey. Windows, stove, passports. You know all of it. It is there so that nothing slips through in the hurry.</p>
<p>This is your slip. Everything on one page.</p>
{fxs(fx('Softmax', 'ŷ<sub>k</sub> = e<sup>z<sub>k</sub></sup> ÷ ∑<sub>j</sub> e<sup>z<sub>j</sub></sup>', 'Subtract the maximum score first for stability.'),
     fx('Skip-gram', 'P(o | c) = exp(u<sub>o</sub>·v<sub>c</sub>) ÷ ∑<sub>w</sub> exp(u<sub>w</sub>·v<sub>c</sub>)', 'Parameters 2Vd.'),
     fx('Negative sampling', 'J = −log σ(u<sub>o</sub>·v<sub>c</sub>) − ∑<sub>k</sub> log σ(−u<sub>k</sub>·v<sub>c</sub>)', 'Noise from U(w)<sup>3/4</sup>.'),
     fx('GloVe', 'J = ∑ f(X<sub>ij</sub>)(w<sub>i</sub>·w̃<sub>j</sub> + b<sub>i</sub> + b̃<sub>j</sub> − log X<sub>ij</sub>)²', 'f(x) = (x ÷ x<sub>max</sub>)<sup>α</sup> below x<sub>max</sub>, else 1.'),
     fx('RNN', 'h<sup>(t)</sup> = tanh(W<sub>h</sub>h<sup>(t−1)</sup> + W<sub>e</sub>e<sup>(t)</sup> + b)', 'Parameters E·H + H·H + H·K.'),
     fx('Perplexity', 'PP = exp(J)', 'J is the average cross-entropy in natural logs.'),
     fx('LSTM', 'c = f ⊙ c<sub>old</sub> + i ⊙ c̃, h = o ⊙ tanh(c)', 'Parameters 4H(E + H).'),
     fx('GRU', 'h = (1 − z) ⊙ h<sub>old</sub> + z ⊙ h̃', 'Parameters 3H(E + H).'),
     fx('Attention', 'α = softmax(s<sup>T</sup>h<sub>i</sub>), a = ∑ α<sub>i</sub>h<sub>i</sub>', 'Scaled version divides by √d.'),
     fx('Beam score', '(1 ÷ t) ∑ log P(y<sub>i</sub> | y<sub>&lt;i</sub>, x)', 'Length normalised.'))}
<p>Take a sheet of paper and write down the ten formulas from memory. Then compare. Mark the ones that you had wrong in red and repeat only these an hour later. That is much more effective than reading through them five times. When you read them, everything seems familiar. Only when you write do you notice what is missing.</p>
{code('drill')}
<p>This program is for practising. Think of three scores and choose one that is the right one. Work out the shares, the cost and the slope on paper and then let it check. In the example with 2, 1 and 0.1 the slope at the right one is negative and at the others positive, and together it comes to 0. If yours doesn&rsquo;t come to 0, there is a slip in it somewhere.</p>
{table(['Number to remember', 'Where it comes from'], [['96', 'RNN LM, one-hot 5, hidden 6'], ['44', 'sigmoids per centre word, window 2, K = 10'], ['20,000 and 18,050', 'RNN POS and NER taggers'], ['23,808', 'BiLSTM language identification'], ['0.4', '4-gram example 400 ÷ 1000'], ['0.51 and 2.99', 'cross-entropy for 0.6 and 0.05'], ['[1.262, −0.722]', 'the attention problem'], ['0.36 against 0.20', 'beam against greedy on the slide tree']])}
<p>These numbers are like landmarks. If you calculate the example again and don&rsquo;t get 23,808, then you know at once that you have forgotten something. But don&rsquo;t write them down just because you recognise the question. Look first at whether the sizes are the same.</p>
{note('Last minute checks: weights in an RNN are shared over time, the softmax denominator covers the whole vocabulary, BIO needs 2n + 1 tags, attention weights change every decoder step, and beam search is not guaranteed optimal.', 'tip')}
<h3>A second example: the two apprentices of Kandy</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kandy in the hills of Sri Lanka, Dilini and Ruwan are learning to be tea tasters with a dealer. At the end of the year there is an exam. Twenty cups are on a long table, and for each they have to say where it comes from, when it was picked and what is wrong with it. Whoever says something wrong loses points. Whoever says nothing loses nothing.</p>
<p>Ruwan has learned his notebook by heart. For each of the hundred teas from their course there is a line in it. He can recite them in his sleep. Dilini has a notebook too, but in hers there are mostly mistakes. &ldquo;Took cup 12 for a high one because it was light. It was only weak.&rdquo; For every mistake there is a sentence about what misled her.</p>
<p>A week before the exam they test each other. With the teas from the course Ruwan is quicker. Then Dilini pours in a little cold water, only a spoonful. Ruwan says something completely different from before. &ldquo;But it&rsquo;s the same tea,&rdquo; she says. He tastes it again. &ldquo;In my notebook it&rsquo;s darker.&rdquo;</p>
<p>In the exam none of the hundred is on the table. They are all new. Ruwan looks for the line that goes best with it and writes down what it says there. Dilini goes through three questions with each cup. What do I see? What does it remind me of? What else could it be? With cup 7 she can only rule out one of the four regions. She thinks for a moment, does a sum in her head and risks it. With cup 15 she hasn&rsquo;t any idea. She leaves the line empty.</p>
<p>In the end she has three more points than he has. &ldquo;You left out two,&rdquo; he says. &ldquo;And you got five wrong.&rdquo; He looks at her notebook. &ldquo;Can I borrow that?&rdquo; &ldquo;It won&rsquo;t help you,&rdquo; she says. &ldquo;Those are my mistakes. You need your own.&rdquo;</p>
<h3>A wrong belief: whoever has read everything twice is prepared</h3>
<p>Reading feels like learning, because everything seems familiar the second time. But familiar isn&rsquo;t the same as knowing. You can test it in one minute: close the page and write down the formula for attention with all its three steps. If it works, good. If not, reading it a third time won&rsquo;t help, but trying to write it will. Researchers have compared this many times. Whoever tests themselves remembers clearly more after a week than somebody who read the same thing again in the same amount of time.</p>
<h3>What you should take with you</h3>
<p>Find out which kind of exam it is, because each wants something different. For numbers: formula, put in, result, sentence. For crosses: rule out first, and only guess if you can rule something out. For reasons: say what you assume, and also say when it goes wrong. Learn the way and not the result. And your best book for revision is a list of your own mistakes.</p>
<p>Something for today: take three questions from this page, change the numbers and work them out without looking. Then write one sentence for each mistake about what misled you. That is the first page of your notebook.</p>
''', kw=['formula sheet', 'numbers to remember', 'last minute checks'])

# ---------------------------------------------------------------- quiz (a mock paper)
K.quiz('e', 'Cosine similarity of (1, 0) and (0, 1) is', ['−1', '0', '0.5', '1'], 1, 'Dot product 0.', 'At right angles, unrelated.')
K.quiz('e', 'Which is a language model task?', ['predict the next word', 'count vowels', 'sort a list', 'compress an image'], 0, 'Chapter 3.1.', 'Next word prediction.')
K.quiz('e', 'GRU gates are', ['forget and output', 'update and reset', 'input and output', 'only one gate'], 1, 'Chapter 3.3.', 'z and r.')
K.quiz('m', 'BIO tags for 3 entity types', ['3', '6', '7', '9'], 2, '2n + 1.', '7.')
K.quiz('m', 'A blind guess with 4 options, +1 right and −1/3 wrong, has expected mark', ['−1/3', '0', '1/4', '1/9'], 1, '1/4 − 3/4 × 1/3.', 'Exactly zero.')
K.quiz('m', 'Skip-gram parameters with V = 10,000 and d = 300 (no biases)', ['3,000,000', '6,000,000', '600,000', '10,300'], 1, 'Two V × d matrices.', '6 million.')
K.quiz('m', 'In GloVe, f(0) is', ['1', '0', 'undefined', 'x_max'], 1, 'Never-seen pairs.', 'They are dropped.')
K.quiz('m', 'Gradient of softmax cross-entropy with respect to the scores', ['y − ŷ', 'ŷ − y', 'ŷ(1 − ŷ)', 'log ŷ'], 1, 'Derivation 1.', 'Prediction minus one-hot target.')
K.quiz('h', 'Window 2, K = 5, full window. Sigmoids per centre word?', ['6', '20', '24', '30'], 2, '(1 + K) × 4.', '24.')
K.quiz('h', 'Which statements are true? Pick the option listing exactly the true ones. (P) beam size 1 is greedy (Q) beam search is optimal (R) top-p adapts its size', ['P only', 'P and R', 'Q and R', 'P, Q and R'], 1, 'MSQ style.', 'Beam search is not guaranteed optimal.')
K.quiz('h', 'Encoder states [1, 0] and [0, 1], decoder [2, 0]. Weight on the first state', ['0.50', '0.73', '0.88', '1.00'], 2, 'e² ÷ (e² + 1).', '0.8808.')
K.quiz('x', 'Why does the LSTM ease vanishing gradients?', ['more layers', 'an additive cell path with gradient ≈ f', 'ReLU inside', 'smaller vocabulary'], 1, 'Derivation 2.', 'A learned gate near 1 keeps the signal.')
K.quiz('x', 'The GloVe biases come from', ['regularisation', 'the log X<sub>i</sub> term that does not depend on k', 'the learning rate', 'negative sampling'], 1, 'Derivation 3.', 'It is absorbed into b<sub>i</sub>.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'σ(0)?', '0.5', '1 ÷ (1 + 1).',
       ['e<sup>0</sup> = 1.', '1 ÷ 2.', eq('0.5')], check=0.5, tol=1e-9)
K.calc('e', 'J(w) = (w − 3)², w = 0, η = 0.1. w after one gradient step.', '0.6', 'w − η · 2(w − 3).',
       ['Slope −6.', '0 + 0.6.', eq('0.6')], check=0.6, tol=1e-9)
K.calc('e', 'Cosine of (1, 2) and (2, 4).', '1', 'Same direction.',
       ['Dot 10.', 'Lengths multiply to 10.', eq('1')], check=1, tol=1e-9)
K.calc('m', 'Skip-gram pairs, window 2, sentence of 8 words.', '26', 'Edge words have fewer neighbours.',
       ['Words 1 and 8: 2 each. Words 2 and 7: 3 each.', 'Words 3 to 6: 4 each, 16.', eq('2 + 3 + 16 + 3 + 2 = 26')], check=26, tol=1e-9)
K.calc('m', 'GloVe f(10) with x<sub>max</sub> = 100 and α = 0.75, four decimals.', '0.1778', '0.1<sup>0.75</sup>.',
       ['10 ÷ 100 = 0.1.', 'ln 0.1 × 0.75 = −1.727.', eq('e<sup>−1.727</sup> = 0.1778')], check=0.1 ** 0.75, tol=5e-5)
K.calc('m', 'Attention weight on [1, 0] for decoder [2, 0] against states [1, 0] and [0, 1], four decimals.', '0.8808', 'softmax(2, 0).',
       ['e² = 7.389.', 'Sum 8.389.', eq('0.8808')], check=0.8807970779778823, tol=5e-5)
K.calc('m', 'Expected mark of a guess after ruling out one of four options (+1, −1/3). Three decimals.', '0.111', 'p = 1/3.',
       ['1/3 × 1 = 0.333.', '2/3 × 1/3 = 0.222.', eq('0.111')], check=1 / 9, tol=5e-4)
K.calc('m', 'Sigmoids per centre word with window 2 (4 context words) and K = 5.', '24', '(1 + K) × 4.',
       ['Per context word 6.', '4 context words.', eq('24')], check=24, tol=1e-9)
K.calc('h', 'Gradient of softmax cross-entropy for ŷ = [0.1, 0.6, 0.2, 0.1] with gold position 2. Give the second component.', '-0.4', 'ŷ − y.',
       ['y = [0, 1, 0, 0].', '0.6 − 1.', eq('−0.4')], check=-0.4, tol=1e-9)
K.calc('h', 'LSTM layer with E = 50, H = 100, no biases. Parameters.', '60000', '4H(E + H).',
       ['E + H = 150.', '4 × 100 = 400.', eq('60,000')], check=60000, tol=1e-9)
K.calc('h', 'Perplexity of a model whose average cross-entropy is 1.5 (natural log), three decimals.', '4.482', 'exp(J).',
       ['e<sup>1.5</sup>.', '= 4.4817.', eq('4.482')], check=4.4816890703380645, tol=5e-4)
K.calc('x', 'Softmax of scores (2, 1, 0.1): probability of the first, four decimals.', '0.659', 'e² ÷ (e² + e + e<sup>0.1</sup>).',
       ['e² = 7.389, e¹ = 2.718, e<sup>0.1</sup> = 1.105.', 'Sum 11.212.', eq('0.659')], check=0.6590011388859679, tol=5e-4)

T = K.topic(
    slug='nn-exam-revision', topic='nn-exam-revision', kind='revision',
    step=(5, 'Exam revision', 'nn-revision', 'Revise the neural NLP section by exam style, from school questions to IIT numericals, MCQ and MSQ papers with negative marking, and MIT and Cambridge style derivations.', 'All levels'),
    title='Exam revision for neural NLP', short='Exam revision', badge='5.1', minutes=60, added='2026-11-01',
    lead='Practise the question shapes of every level with worked answers: one-step sums, parameter counts and attention by hand, MCQ and MSQ tactics under negative marking, and derivations with their assumptions.',
    desc='The course quiz pattern, exam tiers from school to research universities, worked questions on sigmoid, cosine, gradient descent, BIO, skip-gram pairs, co-occurrence, GloVe weights and attention, MCQ and MSQ strategy with negative marking, derivations of the softmax gradient, vanishing gradients and GloVe, a formula sheet and a mock paper.',
    summary='Exam style questions for neural NLP from school level to research universities, with worked answers, a formula sheet and a mock paper.',
    keywords=['exam', 'revision', 'formula sheet', 'mock paper', 'MCQ', 'MSQ', 'negative marking', 'IIT', 'GATE', 'MIT', 'Cambridge'],
    recap='')
