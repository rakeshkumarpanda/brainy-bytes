# Chapter 6.1: exam revision. One place to revise the whole subject, organised by the kind of exam rather than by topic:
# school and first year questions, university semester and IIT course numericals, multiple choice and numerical answer
# papers in the NPTEL and GATE style, and derivation questions in the style of MIT, Stanford and Cambridge.
# Every question here is an original practice question written in the style of that tier, not a copy of a past paper.
# Every number was checked with Python before it was written down. The course's own exam remarks come from the
# lecture 7 to 9 notes (section 1.1: derivations, hand computation of HMM decoding, definitions with examples).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('drill', r'''
# Exam drill: from the probability of each predicted token to log probability and perplexity
import math
probs = [float(x) for x in input("probabilities of each predicted token (</s> included): ").split()]
lp10 = sum(math.log10(p) for p in probs)
lp2 = sum(math.log2(p) for p in probs)
n = len(probs)
print("P(sentence)        =", round(math.prod(probs), 6))
print("log10 probability  =", round(lp10, 5))
print("cross entropy H    =", round(-lp2 / n, 4), "bits per token")
print("perplexity 2 ** H  =", round(2 ** (-lp2 / n), 4))
print("same as 10 ** (-lp10 / n) =", round(10 ** (-lp10 / n), 4))
''', stdin='0.2 0.4 0.3333333 0.4\n')

K.lesson('map', 'How NLP is examined', f'''
<h3>The evening before the hike</h3>
<p>The evening before a long hike you don&rsquo;t start learning how to walk. You spread the map out on the table. Where does it go up steeply? Where is there water? Which boots? And then you put everything out by the door.</p>
<p>This chapter is that evening. There is nothing new in it. It shows you what the questions look like, works some of them out with you, and says each time in which chapter the thing itself is explained. If you notice here that you have forgotten something, don&rsquo;t go on reading but go back there. The questions are my own exercises in the style of each kind of exam and not copied from real papers.</p>
{table(['Tier', 'Typical format', 'What earns the marks', 'Where to practise'], [
    ['School and first year', 'Short answers, counting, small probabilities', 'Clear definitions with an example, careful counting', 'Lesson 2'],
    ['University semester and IIT course exams', 'Numericals by hand, short notes, compare and contrast', 'Formula first, every step shown, the final answer stated with its meaning', 'Lesson 3'],
    ['NPTEL and GATE style papers', 'Multiple choice, multiple select and numerical answer type, no partial credit', 'Speed, recognising the trap option, exact rounding', 'Lesson 4'],
    ['MIT, Stanford and Cambridge style', 'Derivations, proofs, design and critique', 'Assumptions named, a complete argument, when it breaks', 'Lesson 5']])}
<p>Read the table from top to bottom and find your row. The same subject is asked about in quite different ways. At school somebody wants to know whether you can count and explain. In a semester exam they want to see every step. In a multiple choice paper nobody looks at your steps, only whether the right cross is there. And at the research universities the number is nearly unimportant, there it is about whether your argument holds.</p>
<p>The professor of this course said openly what would come. You have to be able to derive things, because if you can derive it, you know how it works. You have to be able to calculate by hand, in particular the grid with the labels. And you have to be able to explain terms with an example: stem and lemma, why two perplexities may only be compared with the same words, and why you never learn from the exam paper.</p>
<h3>The twelve that nearly always come</h3>
<p>If you only have one evening, take these. Cover up the right-hand side and say aloud for each what it is and give an example.</p>
<ul><li>The kinds of ambiguity, with an example for each (chapter 1.2)</li><li>Tokens and types, and why the end of a sentence is hard to find (chapter 2.1)</li><li>Stem and lemma, and the steps of Porter (chapter 2.2)</li><li>Zipf&rsquo;s law, how often times which place is about always the same (chapter 3.1)</li><li>Surprise, entropy and redundancy (chapter 3.2)</li><li>Conditional entropy, mutual information, KL and cross entropy (chapter 3.3)</li><li>Counting pairs from a tiny text, with the signs for beginning and end (chapter 4.1)</li><li>Log probability and perplexity, and what the end sign and unknown words do to them (chapters 4.2 and 4.4)</li><li>Laplace, add-k, the mixer tap and the switch (chapter 4.3)</li><li>The value of a row of labels in an HMM, and whether its tables are valid (chapter 5.2)</li><li>Viterbi by hand, the forward sum and how sure you may be (chapter 5.3)</li><li>IOB letters, tests for phrases, dependency trees and who was wearing the pyjamas (chapters 5.4 and 5.5)</li></ul>
<p>Now you know where it goes up steeply.</p>
''', kw=['exam pattern', 'revision', 'school', 'university exam', 'IIT', 'NPTEL', 'GATE', 'MIT', 'Stanford', 'Cambridge', 'derivations', 'hand computation'])

K.lesson('school', 'Tier 1: school and first year', f'''
<h3>Counting the sheep properly</h3>
<p>At this level it sounds easy, and precisely for this reason points are given away. Somebody asks how many words there are in the sentence, and you write six, but they meant the different ones. So the first rule is: say what you have counted.</p>
{fxs(
    fx('Type token ratio', 'TTR = ' + frac('number of types', 'number of tokens'), 'Types are distinct words. Tokens are running words.', key=True),
    fx('Zipf\'s law', '<i>f</i> × <i>r</i> ≈ <i>C</i>', 'The word of rank r appears about C ÷ r times.', key=True),
    fx('Entropy', '<i>H</i> = −Σ <i>p</i> log₂ <i>p</i>', 'Average surprise in bits. A fair coin has 1 bit.'))}
<p>Three formulas are enough. Learn them with a sentence each. The first one: how many different ones out of how many in all. The second: the third in the list comes about a third as often as the first. The third: how surprised you are on average.</p>
{steps('Question 1. Count tokens and types in "the cat sat on the mat".', [
    'Tokens: the, cat, sat, on, the, mat, so 6.',
    'Types: the, cat, sat, on, mat, so 5, since the appears twice.',
    'TTR = 5 ÷ 6 ≈ 0.833.'])}
<p>Do it with your finger. Go along the sentence and make a stroke for each word. Then go through it again and cross out those that you have already had. &ldquo;The&rdquo; comes twice. Six tokens, five types.</p>
{steps('Question 2. The commonest word in a corpus appears 60,000 times. By Zipf\'s law, about how often does the third commonest appear?', [
    'f × r ≈ C, so C ≈ 60,000 × 1 = 60,000.',
    'For r = 3, f ≈ 60,000 ÷ 3.',
    '≈ 20,000 times. Real counts wobble around this line, especially at the top ranks.'])}
<p>With Zipf you only have to do one thing: multiply how often by which place. That gives you a number that stays about the same. And then divide by the place that is asked for. Always write &ldquo;about&rdquo; with it. Whoever writes &ldquo;exactly 20,000&rdquo; hasn&rsquo;t understood that it is a rule of thumb.</p>
{steps('Question 3. Give the stem and the lemma of "studies" and of "better".', [
    'A stemmer chops suffixes by rule: studies → studi, better → better.',
    'A lemmatiser looks words up: studies → study, better → good (as an adjective).',
    'A stem need not be a real word, a lemma always is.'])}
<p>Here the word &ldquo;better&rdquo; is the actual question. The stemmer cuts off endings and finds nothing to cut. The lemma is &ldquo;good&rdquo;, because somebody has looked it up in a dictionary. For the first word you can remember that &ldquo;studi&rdquo; isn&rsquo;t a word. A stem doesn&rsquo;t have to be one.</p>
{steps('Question 4. Four outcomes have probabilities 1/2, 1/4, 1/8 and 1/8. Find the entropy.', [
    'Surprisals: 1, 2, 3 and 3 bits.',
    'H = 1/2 × 1 + 1/4 × 2 + 1/8 × 3 + 1/8 × 3.',
    '= 0.5 + 0.5 + 0.375 + 0.375 = 1.75 bits.'])}
<p>A half, a quarter, an eighth, an eighth. If they are powers of two, you don&rsquo;t need a calculator. A half is one bit, a quarter two, an eighth three. Then multiply each by how often it comes and add up. 1.75. As a check: with four equally likely ones it would be 2, and because it is uneven here, it has to be less. If you had got 2.3, you would know straight away that something was wrong.</p>
<p>There are also short questions in which you have to write two or three sentences. Name the six levels of language (chapter 1.1). Give an ambiguity in a word and one in the structure of a sentence (1.2). What does the Turing test check, and what does it miss (1.3)? Why is &ldquo;Mr. Smith arrived.&rdquo; difficult for a program that splits sentences (2.1)? For each of these one example is worth more than three lines of definition.</p>
{note('Do not mix tokens and types. "How many words" is ambiguous in an exam. Say which you counted.', 'warn')}
''', kw=['tokens', 'types', 'type token ratio', 'Zipf', 'stem', 'lemma', 'entropy', 'bits', 'short answer', 'definitions'])

K.lesson('semester', 'Tier 2: university semester and IIT course exams', f'''
<h3>Show how you got there</h3>
<p>Here you get a tiny text or a couple of tables, a calculator and time. The result alone gives you perhaps one point out of five. The other four are for the way. So write down the formula first, then put in the numbers, then the result, and at the end a sentence about what it means.</p>
<p>The text is the one that you know from chapter 4. Five sentences about Sam.</p>
{table(['Training corpus'], [['&lt;s&gt; I am Sam &lt;/s&gt;'], ['&lt;s&gt; Sam I am &lt;/s&gt;'], ['&lt;s&gt; Sam I like &lt;/s&gt;'], ['&lt;s&gt; Sam I do like &lt;/s&gt;'], ['&lt;s&gt; do I like Sam &lt;/s&gt;']])}
{viz('ngramlm')}
<p>Use the animation for checking. But only after you have done it on paper. If you look first, everything seems logical, and in the exam the sheet is empty.</p>
{steps('Question 5. Find P(I like Sam) with a bigram MLE model, including &lt;/s&gt;.', [
    'P(I | &lt;s&gt;) = C(&lt;s&gt; I) ÷ C(&lt;s&gt;) = 1 ÷ 5 = 0.2.',
    'P(like | I) = 2 ÷ 5 = 0.4. P(Sam | like) = 1 ÷ 3. P(&lt;/s&gt; | Sam) = 2 ÷ 5 = 0.4.',
    eq('0.2 × 0.4 × 0.3333 × 0.4 = 0.010667')])}
<p>Write down the sentence with its two signs: beginning, I, like, Sam, end. Then draw the arcs, four of them. For each arc go back to the five sentences and count. How often does a sentence start with I? Once out of five. What comes after I? Five things, and like is among them twice. In this way it goes on to the end.</p>
{steps('Question 6. Find the perplexity of that sentence.', [
    'Predicted tokens: I, like, Sam and &lt;/s&gt;, so N = 4. &lt;s&gt; is only context.',
    'PP = P<sup>−1/N</sup> = 0.010667<sup>−1/4</sup>.',
    eq('PP ≈ 3.112')])}
<p>Four arcs, so N is four and not five. The beginning sign is never guessed. Then the fourth root of one divided by 0.010667. On the calculator: 0.010667 to the power of minus 0.25. A bit more than 3. So at each place the model is about as unsure as with three doors.</p>
{steps('Question 7. Redo P(I | &lt;s&gt;) with Laplace smoothing. The vocabulary has V = 6 types (I, am, Sam, like, do, &lt;/s&gt;).', [
    'P<sub>Lap</sub>(w | h) = (C(h w) + 1) ÷ (C(h) + V).',
    '(1 + 1) ÷ (5 + 6) = 2 ÷ 11.',
    eq('≈ 0.1818, a little lower than 0.2, since mass moved to unseen pairs')])}
<p>Look at how large V is here: 6. In chapter 4.3 it was 7, because the place card for the unknown was there too. The question tells you which one applies. If it doesn&rsquo;t, write down what you have assumed. Then you can&rsquo;t lose any points even if the examiner had meant the other one.</p>
{steps('Question 8. Decode "they can fish" with the three tag HMM of chapter 5.3.', [
    't = 1: v(N) = 0.7 × 0.3 = 0.21, M and V are 0.',
    't = 2: v(M) = 0.21 × 0.4 × 1.0 = 0.084, v(V) = 0.21 × 0.4 × 0.3 = 0.0252, v(N) = 0.0084.',
    't = 3: v(V) = max(0.00336, 0.0756, 0.00756) × 0.7 = 0.05292 from M.',
    eq('they/N can/M fish/V, P = 0.05292')])}
<p>The grid. Draw it large, three columns, three rows, with room for the arrows. In every field write the number and where it came from. With the zeros you save yourself most of the work. And at the end don&rsquo;t forget to go back. &ldquo;0.05292&rdquo; on its own isn&rsquo;t an answer. The answer is the row of labels.</p>
{steps('Question 9. A PCFG gives P(VP → VP PP) = 0.3 and P(NP → NP PP) = 0.2, and the two parses of "I shot an elephant in my pajamas" share every other rule. Which wins?', [
    'Shared rules cancel in the ratio.',
    'VP attachment ∝ 0.3 × P(VP → V NP) = 0.3 × 0.7 = 0.21. NP attachment ∝ 0.7 × 0.2 = 0.14.',
    'Ratio 1.5, so VP attachment: I wore the pajamas.'])}
<p>You can use this trick everywhere. If a question only asks &ldquo;which one&rdquo;, you never need the parts that are the same on both sides. Two rucksacks are to be compared, and there is a sleeping bag of the same kind in each. Take both out, and then lift them.</p>
<p>The trick here is not to calculate everything. If two trees share the same recipes, these cancel out. You only have to look at what is different. This saves you five multiplications and at least one chance of making a mistake.</p>
<p>Then there are the comparisons. Explain the difference between two things. Stemming and lemmatising (2.2). Backoff and interpolation (4.3). ppl and ppl1 (4.4). The actor and the bouncer (5.1). Mealy and Moore (5.2). Chunk and constituent (5.4). Hands and mobile (5.5). The best answer has three parts: what they have in common, what the difference is, and one example in which it shows.</p>
{note('State your convention for &lt;s&gt; and &lt;/s&gt; before computing. Counting &lt;/s&gt; as a predicted token changes both the probability and the N in perplexity.', 'warn')}
''', kw=['bigram MLE', 'toy corpus', 'perplexity by hand', 'Laplace', 'Viterbi by hand', 'PCFG', 'compare and contrast', 'short notes'])

K.lesson('mcq', 'Tier 3: multiple choice and numerical answer papers', f'''
<h3>The quiz with four doors</h3>
<p>In these papers nobody sees how clever your way was. Right is right and wrong is wrong. So two other things count: that you recognise quickly which formula is needed, and that you don&rsquo;t fall for the answer that was put there for you to fall for.</p>
<p>Whoever writes such questions thinks: what mistake will most of them make? And this is precisely the number that is written at B.</p>
{table(['Shortcut', 'Use it for'], [
    ['Uniform over k outcomes: H = log₂ k, PP = k', 'Instant entropy and perplexity of a uniform model'],
    ['PP = 2<sup>H</sup> = 10<sup>−log10 P ÷ N</sup>', 'Switching between bits and SRILM\'s base 10'],
    ['n-gram table size V<sup>n</sup>', 'Why trigrams are sparse'],
    ['IOB labels 2k + 1, BIOES 4k + 1', 'Label counts for k entity types'],
    ['Brute force q<sup>T</sup>, Viterbi T q², trigram HMM T q³', 'Complexity questions'],
    ['Dependency tree: n words, n arcs with ROOT', 'Counting arcs'],
    ['KL ≥ 0, equal to 0 only when P = Q', 'True or false on divergences'],
    ['H(X, Y) = H(X) + H(Y | X)', 'Chain rule for entropy']])}
<p>These shortcuts save minutes. Something is equally likely among eight? Three bits, perplexity eight, done. How many labels are there for five kinds of name? Eleven, or with the long version 21. A sentence with nine words has nine arcs. Learn them so that you no longer have to think about them.</p>
{steps('Question 10. P = (1/2, 1/2), Q = (3/4, 1/4). Find KL(P ‖ Q) in bits.', [
    'KL = Σ P log₂(P ÷ Q).',
    '= 0.5 log₂(0.5 ÷ 0.75) + 0.5 log₂(0.5 ÷ 0.25) = 0.5 × (−0.585) + 0.5 × 1.',
    eq('≈ 0.2075 bits. Cross entropy H(P, Q) = H(P) + KL = 1.2075 bits')])}
<p>A tip for all questions with numbers: first estimate, then calculate. Is the result supposed to be larger or smaller than 1? Is a perplexity below 1 possible? Never, because there is always at least one door. Can a chance be larger than 1? If one of the four answers is impossible, cross it out. Often two are gone before you have picked up the calculator.</p>
<p>KL, with two coins. Take the first as the truth. For each side: how likely is it really, times the logarithm of real divided by believed. One part is negative here. That is allowed, only the sum isn&rsquo;t. 0.2075. If you swap the two, 0.1887 comes out, and this number will certainly be among the answers. So read exactly what is on the left.</p>
{steps('Question 11. P(x, y) = 0.01, P(x) = 0.05 and P(y) = 0.1. Find the pointwise mutual information.', [
    'PMI = log₂ P(x, y) ÷ (P(x) P(y)).',
    'P(x) P(y) = 0.005, so the ratio is 2.',
    eq('PMI = 1 bit: they occur together twice as often as chance')])}
<p>PMI is three keys on the calculator. Multiply the two individual ones, that is how often they would meet by chance. 0.005. They really meet at 0.01. Twice as often, the logarithm of two is one. A bit.</p>
{steps('Question 12. A model gives every word of a 1,000 word vocabulary the same probability. What is its perplexity?', [
    'P(w) = 1 ÷ 1,000 for every word.',
    'H = log₂ 1,000 ≈ 9.97 bits.',
    eq('PP = 2<sup>H</sup> = 1,000')])}
<p>For this one you don&rsquo;t need any calculation at all if you remember the corridor from chapter 4.2. A thousand equally good doors, perplexity a thousand. Whoever begins with the logarithm of 1,000 gets there too, but has lost two minutes.</p>
{note('Trap options to expect: counting &lt;s&gt; as a predicted token, mixing log base 2 and 10, forgetting to add V in the Laplace denominator, treating columns of an HMM table as summing to 1, and calling a chunk a constituent.', 'exam')}
<p>Read this note right before the exam. All five traps come from real mistakes. If your result is among the answers, that doesn&rsquo;t mean that it is right. It could also mean that you have made the popular mistake.</p>
''', kw=['MCQ', 'numerical answer', 'NPTEL', 'GATE', 'shortcuts', 'KL divergence', 'PMI', 'uniform perplexity', 'complexity', 'traps'])

K.lesson('derive', 'Tier 4: derivations, design and critique', f'''
<h3>Explain it to somebody who doubts it</h3>
<p>Imagine that somebody clever is sitting opposite you who doesn&rsquo;t believe you. They aren&rsquo;t nasty. After each sentence they only ask: why? For this level you need exactly this conversation. State what you assume. Take one step at a time. And say at the end when it doesn&rsquo;t apply any more.</p>
<p>Question 13. Show that the bigram MLE is a relative frequency.</p>
{steps('Model answer', [
    'For one history h, maximise L = Σ<sub>w</sub> C(h w) log θ<sub>w</sub> subject to Σ<sub>w</sub> θ<sub>w</sub> = 1.',
    'Lagrangian: Σ C(h w) log θ<sub>w</sub> − λ (Σ θ<sub>w</sub> − 1). Setting the derivative to 0 gives C(h w) ÷ θ<sub>w</sub> = λ.',
    'So θ<sub>w</sub> = C(h w) ÷ λ. Summing over w gives λ = Σ C(h w) = C(h).',
    eq('θ<sub>w</sub> = C(h w) ÷ C(h)'),
    'It fails for unseen pairs, which get 0. That is why we smooth.'])}
<p>The core of it is: you have one whole cake to give away and want to make what was observed as likely as possible. You push crumbs to and fro until it no longer pays to do so. Then everybody has as much as their share of the counts. The Greek letter in it is only the price of a crumb. The last sentence is worth a point: what has never been seen gets nothing, and this is why you smooth.</p>
<p>Question 14. Show that perplexity is 2 to the power of the cross entropy.</p>
{steps('Model answer', [
    'Per token cross entropy of the test text: H = −(1 ÷ N) log₂ P(w₁ … w<sub>N</sub>).',
    'Then 2<sup>H</sup> = 2<sup>−(1/N) log₂ P</sup> = P<sup>−1/N</sup>.',
    'That is the definition PP = P<sup>−1/N</sup>. A perplexity of k means the model is as unsure as a fair choice among k words.',
    'It is only comparable across models with the same vocabulary and tokenisation, since N and the event space must match.'])}
<p>This only takes two lines. If you write &ldquo;average surprise&rdquo; down first, the rest is only rearranging. Don&rsquo;t forget to say what it means, and under which condition two models may be compared.</p>
<p>Question 15. Show that a generative tagger and a discriminative tagger choose the same sequence, and prove Viterbi is exact.</p>
{steps('Model answer', [
    'P(T | W) = P(W, T) ÷ P(W), and P(W) is one positive constant for the fixed sentence, so the argmax is unchanged.',
    'Viterbi: under the Markov assumption, the score after time t depends on the past only through the tag at t.',
    'If a best path used a non best prefix into its tag at t, swapping in the best prefix would raise its score, a contradiction.',
    'So one best score per (t, tag) suffices, costing T q² instead of q<sup>T</sup>. It breaks when the model is not Markov, for example with features of the whole tag sequence, which is why CRFs with global features need other inference.'])}
<p>Two questions in one. For the first you need the shop in which all prices are divided by the same number. For the second the Mill Lane from chapter 5.3. Suppose somebody has a best way, but the front part wasn&rsquo;t the best. Then you swap it, and theirs wasn&rsquo;t the best. The important thing is the condition: the rest mustn&rsquo;t care about how you got there. Say this in so many words. The follow-up question is nearly always: and if it does care?</p>
<p>Question 16. Show that KL divergence is never negative.</p>
{steps('Model answer', [
    '−KL(P ‖ Q) = Σ P log(Q ÷ P).',
    'log is concave, so by Jensen\'s inequality Σ P log(Q ÷ P) ≤ log Σ P (Q ÷ P) = log Σ Q ≤ log 1 = 0.',
    'So KL ≥ 0, with equality only when Q ÷ P is constant, that is P = Q.',
    'Consequence: cross entropy H(P, Q) = H(P) + KL ≥ H(P). No model beats the true entropy on average.'])}
<p>If you get stuck in a derivation, don&rsquo;t leave the sheet empty. Write down what you know: the definition of both sides, what has to be shown, and at which place you are stuck. Examiners give points for that. And quite often you see the missing step while you are writing down what is missing.</p>
<p>The ruler against the curve, from chapter 3.3. The curve of the logarithm bends downwards, and so the average of the logarithms is never larger than the logarithm of the average. In the exam this is called Jensen&rsquo;s inequality, and you are allowed to use the name.</p>
<h3>Questions without a single right answer</h3>
<p>&ldquo;Build a tagger for short messages in which Hindi and English are mixed.&rdquo; There is no solution to that at the back of the book. But there is an order in which you can answer it. Which data do I need, and who puts the labels on? Which labels? Which model, and why this one? What do I do with words that nobody has ever seen? How do I measure it? Where will it go wrong? Whoever works through these six questions gets the points, even if the examiner would have done it differently.</p>
<p>With the other kind somebody shows you a result. &ldquo;Our new model has perplexity 40, the old one had 65.&rdquo; And you are supposed to say what could be wrong with it. The first four things to ask about: other words? Other pieces? Were the controls turned on the exam paper? Was the exam text in the training text?</p>
{note('In derivations, name each assumption when you use it: Markov, output independence, a fixed vocabulary, independent sentences. Examiners often ask what breaks when one fails.', 'exam')}
{ladder(
    '<p>At school you count words, read small probabilities and explain ideas with examples.</p>',
    '<p>At university you are given a toy corpus or HMM tables and must compute probabilities, perplexity and the best tag sequence by hand, step by step.</p>',
    '<p>In competitive papers you must recognise the right formula quickly, avoid the traps around &lt;s&gt;, &lt;/s&gt;, log bases and smoothing, and round only at the end.</p>',
    '<p>At research universities you derive MLE, perplexity, Viterbi and KL from first principles, state the assumptions and argue when they fail.</p>')}
''', kw=['derivation', 'MLE', 'Lagrange multiplier', 'perplexity derivation', 'cross entropy', 'Bayes', 'Viterbi proof', 'KL nonnegative', 'Jensen', 'design question', 'critique', 'MIT', 'Cambridge', 'Stanford'])

K.lesson('sheet', 'Formula sheet and last minute checks', f'''
<h3>What you put in your pocket</h3>
<p>At the end there is one page. You should have written it yourself, because while writing it your hand remembers more than your eye does. But here is a template.</p>
{table(['Topic', 'Formula'], [
    ['Zipf', 'f × r ≈ C'],
    ['Surprisal, entropy', 'I(x) = −log₂ p(x), &nbsp; H = −Σ p log₂ p'],
    ['Conditional entropy, chain rule', 'H(Y | X) = H(X, Y) − H(X)'],
    ['Mutual information', 'I(X : Y) = H(X) − H(X | Y), &nbsp; PMI = log₂ P(x, y) ÷ P(x) P(y)'],
    ['KL, cross entropy', 'KL(P ‖ Q) = Σ P log₂(P ÷ Q), &nbsp; H(P, Q) = H(P) + KL'],
    ['Bigram MLE', 'P(w | h) = C(h w) ÷ C(h)'],
    ['Laplace, add-k', '(C(h w) + 1) ÷ (C(h) + V), &nbsp; (C(h w) + k) ÷ (C(h) + kV)'],
    ['Interpolation', 'λ₃ P(w | u v) + λ₂ P(w | v) + λ₁ P(w), λs sum to 1'],
    ['Perplexity', 'P<sup>−1/N</sup> = 2<sup>H</sup>, &nbsp; SRILM ppl = 10<sup>−lp ÷ (words − OOV + sents)</sup>'],
    ['HMM joint', 'π(t₁) b(w₁ | t₁) ∏ a(t<sub>i−1</sub> → t<sub>i</sub>) b(w<sub>i</sub> | t<sub>i</sub>)'],
    ['Viterbi, forward', 'v<sub>t</sub>(j) = max<sub>i</sub> v<sub>t−1</sub>(i) a<sub>ij</sub> b<sub>j</sub>(w<sub>t</sub>), &nbsp; α with Σ'],
    ['Entity F1', '2PR ÷ (P + R) on exact spans'],
    ['PCFG', 'P(tree) = ∏ P(rule)'],
    ['Catalan', 'C<sub>n</sub> = (2n)! ÷ ((n + 1)! n!)']])}
<p>Don&rsquo;t read the page from top to bottom. Take one row, cover up the right side and write the formula down. Then uncover it. What was right gets a tick. The next evening do only those without a tick. After three evenings there are usually two or three left, and it is always the same ones. You write these on your hand, in your mind.</p>
{code('drill')}
<p>This little program is for practising. Give it the chances of each word, it tells you everything that can be asked about. Make up five numbers, do it by hand, and then compare. Three times is enough.</p>
<h3>Ten mistakes that cost points</h3>
<ul><li>Counting the beginning sign as something that was guessed</li><li>Forgetting the end sign although the question mentions it</li><li>Forgetting the place card for unknown words in V, or counting it although it isn&rsquo;t there</li><li>Mixing up logarithms to base 2 and base 10</li><li>Rounding in the middle of a long multiplication</li><li>Adding up columns instead of rows when checking an HMM</li><li>Forgetting the chance for the beginning in the first column of the grid</li><li>Naming the best number at the end, but not going back along the arrows</li><li>Calling a stem a lemma</li><li>Comparing perplexities although the words weren&rsquo;t the same</li></ul>
<h3>A second example: the driving test of Pärnu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Pärnu in Estonia, Triin is sitting in the car with her driving instructor Ülo, and tomorrow is the test. She has driven for forty hours. She can park, turn and drive on snow. &ldquo;Today we won&rsquo;t drive any more,&rdquo; says Ülo. He switches off the engine and gives her a sheet of paper. &ldquo;Write down what you got wrong most often.&rdquo;</p>
<p>She thinks. The mirror before pulling out. The shoulder check when turning right. Third gear when she should have been in second. Three things. &ldquo;And what did you practise most yesterday?&rdquo; &ldquo;Reversing into a space.&rdquo; &ldquo;Can you do that?&rdquo; &ldquo;Yes.&rdquo; &ldquo;Then why?&rdquo; She has to laugh. Because it is nice when something works.</p>
<p>He tells her about the examiner. She never asks for anything difficult. She says: &ldquo;Turn right at the next one, please,&rdquo; and then looks out of the window as if she were bored. &ldquo;But she looks at whether your head moves.&rdquo; So it isn&rsquo;t enough to look over your shoulder. She has to see that you are looking. &ldquo;But I do look!&rdquo; &ldquo;Then turn your head.&rdquo;</p>
<p>After that they go through the route on paper. At each crossroads Triin says aloud what she would do and in what order. At the third she says: &ldquo;Brake, then the mirror.&rdquo; Ülo doesn&rsquo;t say anything. She thinks about it. &ldquo;The mirror, then brake.&rdquo; He nods and puts a small cross at this place.</p>
<p>The next day she is nervous. At the third crossroads she thinks of the cross. Mirror. Brake. Head. The examiner is looking out of the window and writes something down.</p>
<p>Afterwards Triin asks what it was. &ldquo;That your head moved,&rdquo; says the examiner.</p>
<h3>A wrong belief: reading it once more is revising</h3>
<p>If you read a chapter for the second time, everything sounds familiar. You nod. The feeling is pleasant, and it lies to you. To recognise something isn&rsquo;t the same as to know it. You only find out whether you can do it with an empty sheet of paper and a closed book. It is unpleasant, because you notice where it is missing. But that is exactly why you do it, and it is better this evening than tomorrow at ten.</p>
<h3>What you should take with you</h3>
<p>Find out first which kind of exam it is, because the same thing is asked for in four different ways. Write down the formula, then the numbers, then what it means. Say what you have assumed about beginning, end and vocabulary. Practise what you can&rsquo;t do and not what you can. And with every derivation ask yourself when it stops being true.</p>
<p>Something for today: take four questions from this chapter, one from each level, and an empty sheet. Set a clock for forty minutes. After that take a red pen and mark your own work. What is red is your plan for tomorrow.</p>
''', kw=['formula sheet', 'common mistakes', 'last minute revision', 'perplexity', 'Laplace', 'Viterbi', 'KL', 'mutual information'])

# ---------------------------------------------------------------- mock quiz
K.quiz('e', 'How many types are in "to be or not to be"?', ['6', '4', '3', '5'], 1,
       'Distinct words.', 'to, be, or, not.')
K.quiz('e', 'A lemmatiser maps "mice" to', ['mic', 'mouse', 'mice', 'mi'], 1,
       'A dictionary form.', 'Lemmas are real dictionary words.')
K.quiz('e', 'The entropy of a fair coin is', ['0 bits', '0.5 bits', '1 bit', '2 bits'], 2,
       'Two equal outcomes.', 'log₂ 2 = 1.')
K.quiz('m', 'In a bigram model, &lt;s&gt; is', ['Predicted', 'Only context', 'Ignored entirely', 'Counted in V'], 1,
       'It is never generated.', 'It conditions the first word but is never a predicted token.')
K.quiz('m', 'Laplace smoothing adds 1 to every bigram count and adds what to the denominator?', ['1', 'N', 'V', 'V²'], 2,
       'One per possible next word.', 'There are V possible next words, each gets 1.')
K.quiz('m', 'A uniform model over 64 words has perplexity', ['6', '8', '64', '4,096'], 2,
       'Uniform over k gives k.', 'H = 6 bits and 2⁶ = 64.')
K.quiz('m', 'Which rows of an HMM must sum to 1?', ['Columns of A', 'Rows of A and rows of B', 'Only π', 'The diagonal'], 1,
       'Outgoing from each state.', 'Each state\'s transitions and emissions are distributions.')
K.quiz('h', 'KL(P ‖ Q) = 0 means', ['P and Q are independent', 'P = Q', 'Q is uniform', 'H(P) = 0'], 1,
       'Gibbs inequality.', 'Equality holds only when the two distributions are the same.')
K.quiz('h', 'Viterbi on 20 words with 12 tags takes about how many steps?', ['240', '2,880', '12²⁰', '20¹²'], 1,
       'T × q².', '20 × 144 = 2,880.')
K.quiz('h', 'Why can perplexities of a word model and a subword model not be compared directly?', ['Different hardware', 'They predict different units, so N and the event space differ', 'Subwords have no perplexity', 'They can'], 1,
       'Per what?', 'Perplexity is per predicted unit, so the units must match.')
K.quiz('x', 'The MLE of a bigram is derived with', ['Gradient descent only', 'A Lagrange multiplier for the sum to 1 constraint', 'Bayes rule', 'Viterbi'], 1,
       'Constrained maximisation.', 'The multiplier comes out as C(h), giving C(h w) ÷ C(h).')
K.quiz('x', 'With k PPs after "V NP", the number of projective attachments is', ['2<sup>k</sup>', 'k!', 'the Catalan number C<sub>k+1</sub>', 'k²'], 2,
       '2, 5, 14, 42 …', 'Catalan growth, which is why chart parsing shares sub trees.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Type token ratio of "the cat sat on the mat"? Three decimals.', '0.833', 'Types ÷ tokens.',
       ['Tokens: 6.', 'Types: 5.', eq('5 ÷ 6 = 0.833')], check=5 / 6, tol=0.0005)
K.calc('e', 'By Zipf\'s law, if rank 1 appears 60,000 times, how often does rank 3 appear?', '20000', 'f × r ≈ C.',
       ['C ≈ 60,000.', 'f = C ÷ r.', eq('60,000 ÷ 3 = 20,000')], check=20000, tol=0.5)
K.calc('e', 'Entropy of (1/2, 1/4, 1/8, 1/8) in bits?', '1.75', 'Sum p × surprisal.',
       ['Surprisals 1, 2, 3, 3.', '0.5 + 0.5 + 0.375 + 0.375.', eq('1.75 bits')], check=1.75, tol=0.001)
K.calc('m', 'Toy corpus: P(I like Sam) with &lt;/s&gt;, bigram MLE. Six decimals.', '0.010667', 'Four bigrams.',
       ['0.2 × 0.4 = 0.08.', '× 1/3 = 0.026667.', eq('× 0.4 = 0.010667')], check=0.2 * 0.4 / 3 * 0.4, tol=0.0000005)
K.calc('m', 'Perplexity of that sentence (N = 4 predicted tokens)? Three decimals.', '3.112', 'P to the power −1/N.',
       ['P = 0.010667.', 'PP = 0.010667<sup>−1/4</sup>.', eq('≈ 3.112')], check=(0.2 * 0.4 / 3 * 0.4) ** -0.25, tol=0.0005)
K.calc('m', 'Laplace P(I | &lt;s&gt;) with C(&lt;s&gt; I) = 1, C(&lt;s&gt;) = 5, V = 6? Four decimals.', '0.1818', '(C + 1) ÷ (C(h) + V).',
       ['Numerator 1 + 1 = 2.', 'Denominator 5 + 6 = 11.', eq('2 ÷ 11 = 0.1818')], check=2 / 11, tol=0.00005)
K.calc('m', 'KL(P ‖ Q) for P = (1/2, 1/2), Q = (3/4, 1/4) in bits? Four decimals.', '0.2075', 'Σ P log₂(P ÷ Q).',
       ['0.5 log₂(2/3) = −0.2925.', '0.5 log₂ 2 = 0.5.', eq('0.5 − 0.2925 = 0.2075')], check=0.20751875, tol=0.00005)
K.calc('m', 'PMI for P(x, y) = 0.01, P(x) = 0.05, P(y) = 0.1, in bits?', '1', 'log₂ of the ratio.',
       ['P(x) P(y) = 0.005.', 'Ratio 0.01 ÷ 0.005 = 2.', eq('log₂ 2 = 1 bit')], check=1, tol=0.001)
K.calc('h', 'Viterbi v₃(V) for they can fish, from v₂(M) = 0.084, a(M → V) = 0.9, b<sub>V</sub>(fish) = 0.7 (the best predecessor)? Five decimals.', '0.05292', 'Best predecessor times emission.',
       ['0.084 × 0.9 = 0.0756.', 'It beats 0.00336 and 0.00756.', eq('0.0756 × 0.7 = 0.05292')], check=0.05292, tol=0.000005)
K.calc('h', 'Posterior of N M V given P(W) = 0.073164? Four decimals.', '0.7233', 'Joint ÷ P(W).',
       ['P(W, N M V) = 0.05292.', '0.05292 ÷ 0.073164.', eq('= 0.7233')], check=0.05292 / 0.073164, tol=0.0001)
K.calc('h', 'Perplexity of a model with cross entropy 9.97 bits per word? Nearest whole number.', '1003', '2<sup>H</sup>.',
       ['PP = 2<sup>9.97</sup>.', '2¹⁰ = 1,024 and 2<sup>−0.03</sup> ≈ 0.9794.', eq('1,024 × 0.9794 ≈ 1,003')], check=2 ** 9.97, tol=0.6)
K.calc('x', 'Cross entropy H(P, Q) for P = (1/2, 1/2), Q = (3/4, 1/4)? Four decimals.', '1.2075', 'H(P) + KL.',
       ['H(P) = 1 bit.', 'KL = 0.2075 bits.', eq('H(P, Q) = 1.2075 bits')], check=1.20751875, tol=0.00005)
K.calc('x', 'Number of possible trigrams over a 20,000 word vocabulary?', '8000000000000', 'V³.',
       ['V = 2 × 10⁴.', 'V³ = 8 × 10¹².', eq('8,000,000,000,000, far more than any corpus can fill')], check=8e12, tol=0.5)
K.calc('x', 'Parses for 5 PPs after "V NP" (Catalan C₆ = 12! ÷ (7! 6!))?', '132', 'Compute the factorials.',
       ['12! = 479,001,600.', '7! × 6! = 5,040 × 720 = 3,628,800.', eq('479,001,600 ÷ 3,628,800 = 132')], check=132, tol=0.01)

T = K.topic(
    slug='exam-revision', topic='exam-revision', kind='revision',
    step=(6, 'Exam revision', 'nlp-revision', 'Revise the whole subject by exam style, from school questions to IIT numericals, NPTEL and GATE style papers, and MIT and Cambridge style derivations.', 'All levels'),
    title='Exam revision: from school to research universities', short='Exam revision', badge='6.1', minutes=60,
    lead='Practise the question shapes of every level with worked answers: counting words, n-gram and perplexity numericals by hand, quick multiple choice tricks, and derivations with their assumptions.',
    desc='Exam patterns by tier, worked questions on tokens and types, Zipf, entropy, stems and lemmas, bigram probability, perplexity, Laplace, Viterbi, PCFG attachment, KL and PMI, derivations of the MLE, perplexity, Viterbi and Gibbs inequality, a formula sheet and common mistakes.',
    summary='Exam style questions from school level to research universities, with worked answers, a formula sheet and a mock quiz.',
    keywords=['exam', 'revision', 'formula sheet', 'mock quiz', 'numericals', 'derivations', 'IIT', 'NPTEL', 'GATE', 'MIT', 'Cambridge', 'Stanford'],
    recap='')
