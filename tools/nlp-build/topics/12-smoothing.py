# Chapter 4.3: smoothing. Source: lecture 8 (question 3 and the problem of zeros, the Berkeley Restaurant table,
# <UNK>, the bag of fruit, Laplace and add-k with the proof that they sum to 1, the corrected answer sheet, absolute
# discounting, Good-Turing, Witten-Bell, Kneser-Ney, Katz backoff and its problems, interpolation with its proof, tuning
# lambda on held out data) and problems D1 to E10 of the problem bank.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('laplace', r'''
# Laplace (add-one) bigram for "Sam I do like linguistics", V = 7 with <unk>
from collections import Counter
from math import log10
corpus = ["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"]
hist, bi = Counter(), Counter()
for line in corpus:
    t = ["<s>"] + line.split() + ["</s>"]
    for h, w in zip(t, t[1:]):
        hist[h] += 1
        bi[(h, w)] += 1
vocab = {"I", "am", "Sam", "do", "like", "</s>", "<unk>"}
V, k = len(vocab), 1

t = ["<s>"] + [w if w in vocab else "<unk>" for w in "Sam I do like linguistics".split()] + ["</s>"]
lp = 0
for h, w in zip(t, t[1:]):
    p = (bi[(h, w)] + k) / (hist[h] + k * V)
    lp += log10(p)
    print(f"P({w} | {h}) = ({bi[(h, w)]} + 1) / ({hist[h]} + 7) = {p:.4f}")
print("log10 P =", round(lp, 5), " PP =", round(10 ** (-lp / 6), 4))
''')

K.code('kn', r'''
# Kneser-Ney: how many different words come before each word?
from collections import Counter
corpus = ["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"]
pairs = set()
for line in corpus:
    t = ["<s>"] + line.split() + ["</s>"]
    pairs.update(zip(t, t[1:]))

before = Counter(w for h, w in pairs)
types = len(pairs)
for w in ["I", "Sam", "</s>", "do", "like", "am"]:
    print(w, " comes after", before[w], "different words  P_cont =", round(before[w] / types, 4))
''')

K.code('interp', r'''
# Interpolation: 0.7 x MLE bigram + 0.3 x Laplace unigram, for every factor of S3
from collections import Counter
from math import log10
corpus = ["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"]
hist, bi, uni = Counter(), Counter(), Counter()
for line in corpus:
    t = ["<s>"] + line.split() + ["</s>"]
    uni.update(t[1:])
    for h, w in zip(t, t[1:]):
        hist[h] += 1
        bi[(h, w)] += 1
N, V, lam = 22, 7, 0.7

t = ["<s>", "Sam", "I", "do", "like", "<unk>", "</s>"]
lp = 0
for h, w in zip(t, t[1:]):
    p_bi = bi[(h, w)] / hist[h] if hist[h] else 0.0
    p_uni = (uni[w] + 1) / (N + V)
    p = lam * p_bi + (1 - lam) * p_uni
    lp += log10(p)
print("log10 P =", round(lp, 5), " PP =", round(10 ** (-lp / 6), 4))
''')

K.code('gt', r'''
# Good-Turing on the 14 seen bigram types of the activity corpus
from collections import Counter
counts = [3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1]
N = sum(counts)
Nc = Counter(counts)
print("N =", N, " N1, N2, N3 =", Nc[1], Nc[2], Nc[3])
print("mass for all unseen bigrams = N1 / N =", round(Nc[1] / N, 4))
for c in [1, 2]:
    print("c =", c, " c* = (c + 1) N(c+1) / Nc =", (c + 1) * Nc[c + 1] / Nc[c])
''')

K.lesson('zeros', 'Two kinds of zero', f'''
<h3>The restaurant that has never sold any soup</h3>
<p>A new restaurant has written down what the guests ordered in the first month. 40 times pasta, 30 times pizza, 12 times salad. Nobody ordered soup. The owner draws the conclusion: the chance that somebody orders soup is 0. So it is impossible. He throws away the soup plates.</p>
<p>On the first of the next month somebody orders soup.</p>
<p>The owner counted correctly. But he confused &ldquo;never happened so far&rdquo; with &ldquo;can never happen&rdquo;. This is precisely the mistake that our models from the last two chapters make. They only believe what they have seen. And because the chances in a sentence are multiplied, one single zero is enough and the whole sentence is impossible. &ldquo;Sam I do like linguistics&rdquo; is a perfectly good sentence. In five training sentences nobody ever mentioned linguistics, and so it gets a 0, a perplexity of infinity and no chance of ever being compared with anything.</p>
<h3>Two different kinds of empty</h3>
{table(['', 'Out of vocabulary word', 'Unseen n-gram of known words'], [
    ['Example', '"linguistics" was never seen at all', '"am do": both words were seen, never together'],
    ['Even the unigram is', '0', 'fine'],
    ['Fix', 'Map it to an &lt;UNK&gt; token', 'Smoothing, backoff or interpolation']])}
<p>There are two reasons why something has never been seen. Either you don&rsquo;t even know the word. Or you know both words but have never seen them next to each other. This is the difference between a guest whom nobody knows and two old acquaintances who have never met at your place. For the first kind you need a place card saying &ldquo;somebody&rdquo;. For the second you need a little trust.</p>
<h3>It isn&rsquo;t the exception</h3>
<p>You might think that it is only because our training text is so tiny. Five sentences. But it is the same everywhere. Somebody in Berkeley recorded what people asked about restaurants, 9,222 sentences. In the table of pairs there is nearly nothing but noughts. &ldquo;I Chinese&rdquo; never occurs there. But &ldquo;I want to eat Chinese food&rdquo; does.</p>
{viz('bigramtable')}
<p>Look at the red fields. 22 out of 36. Switch on the extra row and column for the unknown word, and more are added. Then switch to add-k, and suddenly there is no red left. How this works comes in the next lesson.</p>
{steps('Why more context means more zeros', [
    'With V = 10,000 words a unigram model has about 10⁴ parameters, a bigram 10⁸ and a trigram 10¹².',
    'A corpus of 10⁶ tokens contains at most 10⁶ different trigrams.',
    'So at least 99.9999% of possible trigrams are never seen.',
    'The toy trigram gives P(I | I do) = 0 for "Sam I do I like", although both bigrams "I do" and "do I" were seen. The bigram model gave 0.0096.'])}
<p>This calculation is worth going through slowly. 10,000 words, which isn&rsquo;t many. There are a hundred million pairs and a million million triples. If your text has a million words, it can contain a million different triples at the most. So of every million possible triples you have seen one. That is a photograph of a city that shows a single paving stone.</p>
{viz('ngramlm', test='Sam I do I like', n='3')}
<p>Set the memory to two words and score the sentence &ldquo;Sam I do I like&rdquo;. After &ldquo;I do&rdquo; there has only ever been &ldquo;like&rdquo; and never &ldquo;I&rdquo;, so there is a 0. And that although the model with one word of memory gave this sentence a number without any trouble. The better the memory, the blinder it is to what is new.</p>
{deep('Should a zero always be smoothed away?', '<p>A student asked why we back off when we really want the trigram. The professor\'s answer used "John eats blue". That trigram is missing because the sentence is nonsense, and its absence is informative. Backing off to the frequent bigram "John eats" would give the nonsense a sizeable probability. The same goes for "I eats". Some zeros are accidental (the corpus is too small), some are structural (the grammar rules them out), and counts alone cannot tell them apart. Better discounting, class based models and neural models reduce the damage.</p>')}
<p>The question in this box is a really good one. Is it right to fill every gap? &ldquo;John eats blue&rdquo; is missing because it is nonsense. A model that gives it something just to be polite is making a mistake. But from the counting alone you can&rsquo;t see why a field is empty. Whether it is only by chance or because it can&rsquo;t be. So you give all of them a little, and accept that some of it goes to nonsense.</p>
''', kw=['zero probability', 'OOV', 'unseen bigram', 'sparsity', 'Berkeley Restaurant Project', 'parameters', 'John eats blue', 'structural zeros'])

K.lesson('laplace', '<UNK>, Laplace and add-k', f'''
<h3>The orange in the bag</h3>
<p>The professor told the story of a bag. In it there are two bananas and two apples. A child comes and would like an orange. There isn&rsquo;t one. Of course you could say: &ldquo;Impossible.&rdquo; But you know that there are oranges in the world. So you would like to have one in the bag.</p>
<p>But if you simply put one in, you change the balance. The bananas and apples might feel cheated. So do it fairly: put in one more of each kind. One orange, one banana, one apple. Now there are seven things in the bag. Three bananas, three apples, one orange. The orange has a seventh.</p>
<p>This is all that Laplace smoothing is. Pretend that you have seen every word once more than you really have. Pierre Simon Laplace came upon it more than two hundred years ago. He wondered how sure you may be that the sun will rise tomorrow if it has always risen up to now.</p>
{fxs(
    fx('Laplace (add-one)', 'P<sub>Lap</sub>(<i>w</i>) = ' + frac('C(<i>w</i>) + 1', '<i>N</i> + <i>V</i>') + ', &nbsp; P<sub>Lap</sub>(<i>w</i> | <i>h</i>) = ' + frac('C(<i>h w</i>) + 1', 'C(<i>h</i>) + <i>V</i>'), 'V counts the types the model can predict: here 7, with &lt;/s&gt; and &lt;UNK&gt; but not &lt;s&gt;.', key=True),
    fx('Add-k', 'P(<i>w</i> | <i>h</i>) = ' + frac('C(<i>h w</i>) + <i>k</i>', 'C(<i>h</i>) + <i>kV</i>'), 'A smaller k, such as 0.5 or 0.01, steals less from the seen words. Choose k on a dev set.'))}
<p>One more on the top for each word, and at the bottom one more for each word that there is. V is this number of words. Here is where most points are lost in the exam. The end sign belongs to V, because the model can predict it. The place card for unknown words belongs to it as well. The beginning sign doesn&rsquo;t. For our tiny language that makes 7: I, am, Sam, do, like, the end, and the place card.</p>
{viz('addk')}
<p>You see two bars for each word, the dark one before and the light one after. The place card had nothing and now has 0.0345. &ldquo;I&rdquo; had 0.227 and gives a bit away, 0.207. Then push up the extra unseen words to 200, as it would be in real life. Suddenly almost everything belongs to words that nobody has ever said. The bag now has 200 oranges, mangoes and papayas in it, one of each, and your two bananas are lost among them.</p>
{steps('Proof that Laplace still sums to 1', [
    'Unigram: Σ<sub>w</sub> (C(w) + 1) = Σ C(w) + Σ 1 = N + V.',
    'Divide by N + V: the total is (N + V) ÷ (N + V) = 1.',
    'Bigram, fixed history h: Σ<sub>w</sub> (C(h w) + 1) = C(h) + V, using Σ<sub>w</sub> C(h w) = C(h).',
    eq('Σ<sub>w</sub> P<sub>Lap</sub>(w | h) = (C(h) + V) ÷ (C(h) + V) = 1'),
    'The same argument with k gives C(h) + kV. Adding 1 only to &lt;UNK&gt; would leave the others unnormalised.'])}
<p>You ought to be able to do this proof, it isn&rsquo;t long. Add up all the tops: everything counted plus one per word. That is N plus V. And exactly this is at the bottom. So 1 comes out.</p>
<p>It is also the answer to a question that is always asked: why not just add one to the place card? Because then the sum would no longer be right. Either everybody or nobody.</p>
{viz('ngramlm', test='Sam I do like linguistics', k=1, unk=True)}
{steps('Laplace bigram for S3', [
    'Factors: (3+1)/(5+7) = 1/3, (3+1)/(5+7) = 1/3, (1+1)/(5+7) = 1/6, (1+1)/(2+7) = 2/9.',
    'P(&lt;UNK&gt; | like) = (0+1)/(3+7) = 1/10, and P(&lt;/s&gt; | &lt;UNK&gt;) = (0+1)/(0+7) = 1/7.',
    eq('P = 1/3 × 1/3 × 1/6 × 2/9 × 1/10 × 1/7 = 1/17010 = 5.8789 × 10⁻⁵'),
    'log₁₀ P = −4.23070, PP = 5.0713, PP1 = 7.0168.',
    'The Laplace unigram gives 4.3576 × 10⁻⁶ and PP 7.8245, so the bigram still wins once both are smoothed.'])}
<p>Go through the six factors with your finger on the table from chapter 4.1. &ldquo;Like&rdquo; occurs three times, &ldquo;linguistics&rdquo; after it never. So 0 plus 1 divided by 3 plus 7, one tenth. Then the last one. After the place card nothing has ever come, because it never was there. 0 plus 1, divided by 0 plus 7. A seventh. The model has no idea at all here, and so it says: every one of the seven is as good as any other. This is an honest answer.</p>
{code('laplace')}
{note('The answer sheet got this one wrong twice. It wrote P(linguistics | like) = 0.01 instead of 1/10. Then it multiplied in the unigram values 0.034 and 0.207 in brackets, which is neither a Laplace bigram nor a proper backoff, and does not sum to 1. SRILM\'s vocabulary also contains &lt;s&gt; (its file lists 8 unigrams), so its add-one numbers can differ slightly. In the exam, state your V.', 'warn')}
<p>This note is important because the mistake is in an answer sheet that is passed around. Whoever learns it by heart learns it wrongly. If you are unsure, do the test from the last chapter: for each history the shares must add up to 1.</p>
<h3>What is wrong with it</h3>
<p>It is fair, but it is clumsy. Somebody who has been to your place twice is treated like somebody who has been there three times. That is a rise of half. Somebody who was there five hundred times gets nothing out of it. And with a real vocabulary everything goes to the strangers. As a remedy you can add less than one, a hundredth say. That is called add-k and helps quite a bit. But the actual mistake remains: every stranger gets the same, no matter whether it is a common word or a very rare one.</p>
''', kw=['UNK', 'Laplace smoothing', 'add-one', 'add-k', 'bag of fruit', 'normalisation proof', 'answer sheet', 'reconstituted counts'])

K.lesson('discount', 'Better smoothing: discounting', f'''
<h3>A small tax</h3>
<p>Think of a village in which every family pays a little into a common fund. Not a percentage, but the same amount from each, three quarters of a coin. Those who have 500 coins don&rsquo;t notice. Those who have only one notice it a lot. The fund goes to the people who have nothing.</p>
<p>But not to everybody equally. The one who is well known in the neighbouring villages gets more. The one nobody has ever heard of gets less.</p>
<p>These are the two ideas that all good methods have in common. Take a little from each one that has been seen. And share it out according to what a simpler model believes.</p>
{fxs(
    fx('Absolute discounting', 'P(<i>w</i> | <i>h</i>) = ' + frac('max(C(<i>h w</i>) − <i>d</i>, 0)', 'C(<i>h</i>)') + ' + λ(<i>h</i>) P(<i>w</i>), &nbsp; λ(<i>h</i>) = ' + frac('<i>d</i> · N₁₊(<i>h</i> •)', 'C(<i>h</i>)'), 'Subtract a fixed d of about 0.75 from every seen count. N₁₊(h •) is the number of different words seen after h.', key=True),
    fx('Good-Turing', '<i>c</i>* = (<i>c</i> + 1) ' + frac('<i>N</i><sub><i>c</i>+1</sub>', '<i>N<sub>c</sub></i>') + ', &nbsp; P(unseen) = ' + frac('<i>N</i>₁', '<i>N</i>'), 'N<sub>c</sub> = number of types seen exactly c times. Things seen once tell you how much is still unseen.'),
    fx('Witten-Bell', 'λ(<i>h</i>) = ' + frac('N₁₊(<i>h</i> •)', 'N₁₊(<i>h</i> •) + C(<i>h</i>)'), 'A history followed by many different words is likely to be followed by a new one.'),
    fx('Kneser-Ney', 'P<sub>cont</sub>(<i>w</i>) = ' + frac('|{<i>v</i> : C(<i>v w</i>) &gt; 0}|', 'number of bigram types'), 'Absolute discounting, but the lower order model counts how many different words come before w, not how often w occurs.', key=True))}
<p>Four recipes, and they only differ in how much is taken and who gets it. The first always takes the same. Why about 0.75? Somebody took two equally large heaps of newspaper and looked up how often a pair that occurred four times in the first turns up in the second. On average 3.23 times. For those with three it was 2.24 times. With two 1.25. The difference is nearly always three quarters. So in reality everything is a little rarer than it looks in your heap. You have only seen it because you were lucky.</p>
{viz('smoothrow')}
<p>Choose &ldquo;like&rdquo; as the history and go through all the methods one after the other. In the first, plain counting, four of the six have nothing. In the last ones everybody has something. Dark is what was really seen. Watch &ldquo;am&rdquo; above all. With Kneser-Ney it gets the least.</p>
{steps('Problem D10: Kneser-Ney after "like" with d = 0.75', [
    'Different words before each token: I 3, Sam 3, &lt;/s&gt; 3, do 2, like 2, am 1. There are 14 bigram types.',
    'P<sub>cont</sub>: I = Sam = &lt;/s&gt; = 3/14, do = like = 2/14, am = 1/14. Compare the MLE unigram, where am and do tie at 2/22.',
    'like occurs 3 times, followed by &lt;/s&gt; twice and Sam once, so λ = 0.75 × 2 ÷ 3 = 0.5.',
    eq('P<sub>KN</sub>(&lt;/s&gt; | like) = (2 − 0.75)/3 + 0.5 × 3/14 = 0.4167 + 0.1071 = 0.5238'),
    'P<sub>KN</sub>(Sam | like) = 0.0833 + 0.1071 = 0.1905. Unseen: I 0.1071, do and like 0.0714, am 0.0357. Total 1.'])}
<p>The end comes twice after &ldquo;like&rdquo;, &ldquo;Sam&rdquo; comes once. From both 0.75 is taken away. That is 1.5 out of 3, so half goes into the fund. And how it is shared out is decided by a new question.</p>
<h3>The well known word that hardly anybody knows</h3>
<p>The word &ldquo;Francisco&rdquo; is frequent. In a newspaper from California it is on every page. If you share out the fund by how often a word occurs, it gets a lot. But that is silly. In front of Francisco there is always San. If the word before it is &ldquo;drink&rdquo;, then Francisco is about the last thing that will come.</p>
<p>Reinhard Kneser and Hermann Ney therefore asked differently in 1995. Not: how often do you occur? But: how many different neighbours have you had? Somebody who has been to a thousand parties, but always with the same person, will probably not come along on their own.</p>
{code('kn')}
<p>&ldquo;Do&rdquo; and &ldquo;am&rdquo; both occur twice. In a simple count they are equal. But &ldquo;do&rdquo; has had two different neighbours in front of it. In &ldquo;Sam I do like&rdquo; it was the I, and in &ldquo;do I like Sam&rdquo; it was the beginning of the sentence. In front of &ldquo;am&rdquo; there was only ever an I. So &ldquo;do&rdquo; gets twice as much. This little change in the question makes the method the best of all the simple ones until today.</p>
<h3>The angler and the seventh fish</h3>
<p>The second recipe comes from the same time as the lecture example of Turing&rsquo;s submarine. Turing thought of it with his assistant Jack Good while they were working on the German codes.</p>
<p>You are fishing at an unknown lake. Up to now you have ten carp, three perch, two whitefish, one trout, one salmon and one eel. How likely is it that the next one will be a kind that you don&rsquo;t have yet?</p>
<p>It sounds as if it couldn&rsquo;t be calculated. But look at the last three. You have only seen each of these once. Just before that they were new. Three of your eighteen fish were new and have stayed the only ones. So the chance of something new is about 3 in 18. What you have only seen once tells you how much you haven&rsquo;t seen yet.</p>
{viz('goodturing')}
{code('gt')}
<p>Load the lake in the animation. Then the pairs from our five sentences. Eight of the 14 kinds occur only once. So 8 out of 22 is kept for the unseen, more than a third. If everything occurs at least twice, the recipe says 0. It needs the rarities, otherwise it is blind.</p>
{note('Chen and Goodman (1998) compared all of these. Modified Kneser-Ney with interpolation was the most accurate classic n-gram smoother, and it is still the default in toolkits such as KenLM. In assignment 2 it also won on the Brown corpus.', 'exam')}
''', kw=['absolute discounting', 'Good-Turing', 'Witten-Bell', 'Kneser-Ney', 'continuation probability', 'San Francisco', 'Chen and Goodman', 'frequency of frequencies'])

K.lesson('backoff', 'Backoff, interpolation and choosing λ', f'''
<h3>Asking the neighbour</h3>
<p>You want to know whether the baker is open on Whit Monday. You could look at what he did last year on Whit Monday. If you know that, good. If not, you remember what he does on public holidays in general. If you don&rsquo;t know that either, you take what bakers usually do.</p>
<p>You start with the most exact thing you have. If you have no experience of it, you take one step back and ask something more general. This is called backoff.</p>
<p>There is a second way. You always ask all three and form an opinion out of them. A lot from the first, a little from the second, a drop from the third. This is called interpolation.</p>
{fxs(
    fx('Backoff (Katz 1987)', 'P<sub>BO</sub>(<i>w</i> | <i>h</i>) = P*(<i>w</i> | <i>h</i>) if C(<i>h w</i>) &gt; 0, else α(<i>h</i>) P<sub>BO</sub>(<i>w</i> | shorter <i>h</i>)', 'Non linear: use the highest order with evidence. P* is discounted and α hands exactly the freed mass to the lower order, so the result sums to 1.'),
    fx('Linear interpolation', 'P̂(<i>w</i> | <i>h</i>) = λ₃ P(<i>w</i> | <i>u v</i>) + λ₂ P(<i>w</i> | <i>v</i>) + λ₁ P(<i>w</i>), &nbsp; Σ λ = 1, λ ≥ 0', 'Always mix all levels. Proof of normalisation: Σ<sub>w</sub> P̂ = λ₃ · 1 + λ₂ · 1 + λ₁ · 1 = 1.', key=True))}
<p>The first is like the switch on a lamp, either the one or the other. The second is like a mixer tap. In practice the mixer tap nearly always works a little better, because even with rare things you don&rsquo;t rely on a single observation.</p>
{steps('Problem E9: Katz backoff after "do" with d = 0.5', [
    'do is followed once by I and once by like, so P*(I | do) = P*(like | do) = (1 − 0.5)/2 = 0.25. Left over β = 0.5.',
    'Unseen followers: Sam, am, do and &lt;/s&gt;, with unigram mass (5 + 2 + 2 + 5)/22 = 14/22.',
    eq('α(do) = 0.5 ÷ (14/22) = 11/14 = 0.7857'),
    'P(Sam | do) = P(&lt;/s&gt; | do) = α × 5/22 = 0.1786, P(am | do) = P(do | do) = 0.0714. Total 1.',
    'Without α the sum would be 0.5 + 14/22 = 1.136, not a distribution.'])}
<p>With the switch you have to watch out. If you simply jump to the simpler model where something is missing, you are giving away more than you have. Together it would be 1.136. So you first take something from those who have been seen, here half a count each. That leaves 0.5. And exactly this 0.5 is shared out among the unseen ones. The Greek letter alpha is the factor that makes it come out right.</p>
{steps('Problem E4: interpolating S3, λ = 0.7', [
    'Each factor = 0.7 × MLE bigram + 0.3 × Laplace unigram.',
    'Sam | &lt;s&gt;: 0.7 × 0.6 + 0.3 × 0.2069 = 0.4821. The same for I | Sam. do | I: 0.1710. like | do: 0.3914.',
    '&lt;UNK&gt; | like: 0.7 × 0 + 0.3 × 1/29 = 0.0103. &lt;/s&gt; | &lt;UNK&gt;: 0.7 × 0 + 0.3 × 6/29 = 0.0621.',
    eq('P ≈ 9.99 × 10⁻⁶, log₁₀ P = −5.0005, PP = 6.814'),
    'Nothing is zero any more, and the seen part keeps most of its bigram strength.'])}
<p>The mixer tap is easier. For each word take seven tenths from the one with a memory and three tenths from the one without. Look at the line with the place card. The model with a memory says 0. The other says 1/29. Three tenths of that is 0.0103. Not much, but no longer nothing. The sentence is saved, with a perplexity of 6.814.</p>
{viz('ngramlm', test='Sam I do like linguistics', unk=True, mix=True)}
{code('interp')}
<h3>Where should the tap be</h3>
<p>When somebody asked in class what the lambda should be, the professor said: like everywhere. You divide your text into three heaps. From the first you count. On the second you try out positions of the tap. On the third you measure once how good it has become.</p>
{viz('lambdagrid')}
{table(['λ', '0.1', '0.3', '0.5', '0.7', '0.9'], [['dev PP', '7.248', '6.605', '6.438', '6.814', '8.924']])}
<p>The curve looks like a valley. On the far left the model ignores its memory. On the far right it trusts it blindly and gives the unknown word nearly nothing, and there it shoots up. The bottom is at about 0.48. If you only try out five values, you find 0.5, and this is good enough. Change the amount in the simple model as well, and the valley moves. This is why in the assignment you search for both at the same time.</p>
{deep('Stupid backoff', '<p>Brants and colleagues (2007) built translation systems on web scale data with a shortcut: use the relative frequency if the n-gram was seen, otherwise 0.4 times the score of the shorter history, with no discounting. For "do I am Sam" with a trigram it gives 0.2 × 1 × (0.4 × 0.4) × 0.5 × 1 = 0.016. It is not a probability, since a row can sum to more than 1, so no true perplexity can be computed. With enough data it ranks candidates well.</p>')}
<p>&ldquo;Stupid backoff&rdquo; is really called that. The people at Google who thought of it had so much text that care hardly paid off any more. It is not a real chance, as the sum isn&rsquo;t right. But when you only want to know which of two is better, the sum doesn&rsquo;t matter.</p>
{ladder(
    '<p>Never let a model say "impossible" about a sentence that could happen. Borrow a little probability from what was seen and share it with what was not.</p>',
    '<p>&lt;UNK&gt; handles unknown words. Add-k is simple but crude. Discounting methods (absolute, Good-Turing, Witten-Bell, Kneser-Ney) take a little from seen counts. Backoff uses the highest order with evidence. Interpolation mixes all orders with λ tuned on dev data.</p>',
    '<p>Every smoother must keep each conditional distribution normalised: Laplace by adding kV to the denominator, backoff through α, interpolation through Σλ = 1. Kneser-Ney\'s continuation count is the marginal constraint that makes lower order models predict well in new contexts.</p>',
    '<p>Kneser-Ney is a limiting case of a hierarchical Pitman-Yor process (Teh 2006). Neural models avoid zeros with a softmax, and research still uses n-gram statistics for retrieval, data deduplication and checking test set contamination.</p>')}
<h3>A second example: the midwives&rsquo; bag in Røros</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the mountain town of Røros in Norway, Solveig has been a midwife for thirty years. In winter she drives out to remote farms, and nobody can bring her something that she has forgotten. This year she is training Ingrid, and today Ingrid is packing the bag.</p>
<p>She has done it thoroughly. She has gone through the notes from the last two years and written down what was needed. Gloves, 212 times. Towels, 180. Scissors, 97. And so on. What was never needed she has left out. The bag is light. &ldquo;Where&rsquo;s the head torch?&rdquo; asks Solveig. &ldquo;It wasn&rsquo;t needed once in two years.&rdquo; &ldquo;And if the power goes off?&rdquo; &ldquo;It hasn&rsquo;t gone off.&rdquo; &ldquo;In two years,&rdquo; says Solveig.</p>
<p>So Ingrid begins again. This time she puts in one more of everything that is in the cupboard. Then the bag can&rsquo;t be closed any more. There are eleven kinds of plaster in it, and there is only room for one pair of scissors. &ldquo;Now you can deal with anything,&rdquo; says Solveig. &ldquo;Only not with a birth.&rdquo;</p>
<p>They sit down at the table and think about it. From the things of which there are many, one each comes out. Nobody will miss the twelfth pair of gloves. That makes room. But for what? &ldquo;Not for everything,&rdquo; says Solveig. &ldquo;Think about what somebody else would need. In a different house, a different winter.&rdquo; The head torch is needed by everyone, vet, plumber, mountain rescue. The blue clip that Ingrid has found in the cupboard belongs to one single device that broke in 2011.</p>
<p>&ldquo;And if there really is something that we&rsquo;ve never thought of?&rdquo; asks Ingrid. Solveig takes an empty bag, writes &ldquo;whatever&rdquo; on it and puts it in. In it there are string, tape and a pocket knife.</p>
<p>In February the power fails, not on a farm but in the middle of the town. Ingrid puts the torch on her forehead. The string she needs as well, but for the dog.</p>
<h3>A wrong belief: smoothing makes a model know more</h3>
<p>It doesn&rsquo;t add any knowledge. In the training text there is as much as before. What it does is make the model admit what it doesn&rsquo;t know. This also means that it becomes less certain about what it does know. If you test a smoothed model on its own training text, it looks worse than before, and beginners then think that they have done something wrong. It has become worse at reciting and better at dealing with something new. And it is only for the new that you need it.</p>
<h3>What you should take with you</h3>
<p>A zero means &ldquo;not seen so far&rdquo;, and it must never mean &ldquo;impossible&rdquo;. For unknown words there is a place card. For unknown pairs you take a little from what has been seen. Laplace gives everybody one more and is far too generous with a large vocabulary. The better ones take a fixed small amount and share it out by what a simpler model says, and Kneser-Ney asks how many different neighbours a word has had. Backoff is a switch, interpolation a mixer tap, and where the tap should stand is decided on the dev heap.</p>
<p>Something for today: take a shopping list from the last month. What isn&rsquo;t on it, although you will surely need it some time? Give each of these a small number. And look at what you had to take it away from.</p>
''', kw=['backoff', 'Katz', 'alpha', 'interpolation', 'lambda', 'dev set', 'grid search', 'EM', 'stupid backoff', 'Jelinek-Mercer'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does &lt;UNK&gt; fix?', ['Unseen bigrams of known words', 'Words never seen in training', 'Underflow', 'Long sentences'], 1,
       'It is one token for every unknown word.', 'Unknown test words are mapped to &lt;UNK&gt;, which then needs smoothing too.')
K.quiz('e', 'Laplace smoothing adds', ['1 to every count and V to the denominator', '1 only to unseen words', 'V to every count', 'k to the denominator only'], 0,
       'Keep the bag in proportion.', 'Adding 1 to each of V counts adds V to the total.')
K.quiz('e', 'In linear interpolation the λ values must', ['Be equal', 'Be non negative and sum to 1', 'Sum to 0', 'Be larger than 1'], 1,
       'Problem E2: 0.6 + 0.6 gives a sum of 1.2.', 'Only then is the mixture a probability distribution.')
K.quiz('e', 'Which method won in Chen and Goodman\'s comparison?', ['Add-one', 'Good-Turing', 'Modified Kneser-Ney with interpolation', 'Stupid backoff'], 2,
       'It also won assignment 2.', 'Interpolated modified Kneser-Ney is the most accurate classic smoother.')
K.quiz('m', 'Why does add-one smoothing work badly with a large vocabulary?', ['It is slow', 'It gives too much probability to the many unseen words', 'It does not sum to 1', 'It ignores &lt;/s&gt;'], 1,
       'kV in the denominator grows with V.', 'With 50,000 types most of the mass moves to words never seen.')
K.quiz('m', 'Good-Turing estimates the total probability of all unseen events as', ['N₀ / N', 'N₁ / N', '1 / V', 'k / N'], 1,
       'Use the things seen once.', 'The singletons predict how much is still unseen.')
K.quiz('m', 'Kneser-Ney gives "Francisco" a low lower order probability because', ['It is rare', 'It follows very few different words', 'It is long', 'It is a name'], 1,
       'Continuation, not frequency.', 'Francisco is frequent but nearly always follows San.')
K.quiz('m', 'Backoff differs from interpolation in that it', ['Always mixes all orders', 'Uses the lower order only when the higher order has no evidence', 'Needs no discount', 'Uses no unigram'], 1,
       'Non linear.', 'Backoff switches levels, interpolation always blends them.')
K.quiz('h', 'What is the problem with backing off for "John eats blue"?', ['The bigram is unseen', 'The trigram is missing because the phrase is nonsense, but backoff still gives it a sizeable probability', 'Backoff makes it 0', 'There is no unigram'], 1,
       'Unseen does not always mean sparse.', 'Some zeros are informative. Backoff treats every zero as missing data.')
K.quiz('h', 'In Katz backoff, what is α(h) for?', ['To make seen probabilities larger', 'To hand exactly the discounted mass to the lower order so the row sums to 1', 'To choose the order', 'To count types'], 1,
       'Problem E9.', 'Without α the row after "do" would sum to 1.136.')
K.quiz('h', 'Why is stupid backoff not a probability?', ['It uses logs', 'Seen n-grams are not discounted, so a row can sum to more than 1', 'It ignores unigrams', 'It needs λ'], 1,
       'Nothing is taken from the seen counts.', 'Adding 0.4 times lower order scores on top of full relative frequencies overshoots 1.')
K.quiz('x', 'With many λ values (one per history bucket), they are best set by', ['Grid search on test', 'EM on held out data', 'Setting all to 1', 'Laplace'], 1,
       'Maximise held out likelihood.', 'EM never decreases the held out likelihood from one iteration to the next.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Laplace unigram with N = 22 and V = 7: what is P(&lt;UNK&gt;)? Four decimals.', '0.0345', '(0 + 1) ÷ (22 + 7).',
       ['C(&lt;UNK&gt;) = 0.', 'Denominator N + V = 29.', eq('P = 1/29 = 0.0345')], check=1 / 29, tol=0.0001)
K.calc('e', 'Laplace bigram: P(like | do) with C(do like) = 1, C(do) = 2, V = 7? Four decimals.', '0.2222', '(1 + 1) ÷ (2 + 7).',
       ['Numerator 1 + 1 = 2.', 'Denominator 2 + 7 = 9.', eq('2/9 = 0.2222')], check=2 / 9, tol=0.0001)
K.calc('e', 'λ = 0.7: P(am | I) = 0.4 and P(am) = 2/22. What is the interpolated value? Four decimals.', '0.3073', '0.7 × bigram + 0.3 × unigram.',
       ['0.7 × 0.4 = 0.28.', '0.3 × 0.0909 = 0.0273.', eq('0.28 + 0.0273 = 0.3073')], check=0.7 * 0.4 + 0.3 * 2 / 22, tol=0.0001)
K.calc('m', 'Add-one bigram of &lt;s&gt; Sam I am &lt;/s&gt; with V = 7? Give it in units of 10⁻³, two decimals.', '6.17', 'Four smoothed factors.',
       ['(3+1)/(5+7) = 1/3 twice.', '(2+1)/(5+7) = 1/4 and (1+1)/(2+7) = 2/9.', eq('1/3 × 1/3 × 1/4 × 2/9 = 1/162 = 6.17 × 10⁻³'), 'The MLE gave 0.072: smoothing lowers seen sentences.'], check=1000 / 162, tol=0.005)
K.calc('m', 'Good-Turing: N₁ = 8, N₂ = 4, N₃ = 2 over N = 22 tokens. What is the re-estimated count c*(2)?', '1.5', '(c + 1) N₃ ÷ N₂.',
       ['c = 2, so use N₃ and N₂.', '(2 + 1) × 2 = 6.', eq('c*(2) = 6 ÷ 4 = 1.5')], check=1.5, tol=1e-9)
K.calc('m', 'Same counts: what total probability does Good-Turing give to unseen bigrams? Three decimals.', '0.364', 'N₁ ÷ N.',
       ['N₁ = 8 types seen once.', 'N = 1×8 + 2×4 + 3×2 = 22.', eq('8 ÷ 22 = 0.364')], check=8 / 22, tol=0.0005)
K.calc('m', 'Absolute discounting, d = 0.5, history like (C = 3, followers &lt;/s&gt; 2 and Sam 1), MLE unigram. What is P(&lt;/s&gt; | like)? Four decimals.', '0.5758', 'Discounted count plus λ × P(&lt;/s&gt;).',
       ['λ = 0.5 × 2 ÷ 3 = 1/3.', 'Discounted part: (2 − 0.5)/3 = 0.5.', 'Lower order: 1/3 × 5/22 = 0.0758.', eq('0.5 + 0.0758 = 0.5758')], check=0.5 + 5 / 66, tol=0.0001)
K.calc('h', 'Add-k with k = 0.5 on S3 (V = 7): what is log₁₀ P? Five decimals.', '−4.04734', 'Six factors (C + 0.5) ÷ (C(h) + 3.5).',
       ['Sam | &lt;s&gt; = 3.5/8.5, I | Sam = 3.5/8.5, do | I = 1.5/8.5.', 'like | do = 1.5/5.5, &lt;UNK&gt; | like = 0.5/6.5, &lt;/s&gt; | &lt;UNK&gt; = 0.5/3.5.', 'Product = 63/702559 = 8.96722 × 10⁻⁵.', eq('log₁₀ P = −4.04734, PP = 4.7267')], check=-4.04734, tol=0.00002)
K.calc('h', 'Kneser-Ney, d = 0.75: P<sub>KN</sub>(Sam | like) with P<sub>cont</sub>(Sam) = 3/14 and λ(like) = 0.5? Four decimals.', '0.1905', '(1 − 0.75)/3 + 0.5 × 3/14.',
       ['C(like Sam) = 1, C(like) = 3.', '(1 − 0.75)/3 = 0.0833.', '0.5 × 3/14 = 0.1071.', eq('0.0833 + 0.1071 = 0.1905')], check=0.25 / 3 + 0.5 * 3 / 14, tol=0.0001)
K.calc('h', 'Three way interpolation λ₃ = 0.5, λ₂ = 0.3, λ₁ = 0.2: P(am | Sam I) = 1/3, P(am | I) = 0.4, P(am) = 2/22. Result? Four decimals.', '0.3048', 'Weighted sum.',
       ['0.5 × 1/3 = 0.1667.', '0.3 × 0.4 = 0.12.', '0.2 × 0.0909 = 0.0182.', eq('0.1667 + 0.12 + 0.0182 = 0.3048')], check=0.5 / 3 + 0.12 + 0.2 * 2 / 22, tol=0.0001)
K.calc('x', 'Katz backoff after do (d = 0.5, followers I 1 and like 1). Unseen followers have unigram mass 14/22. What is α(do)? Four decimals.', '0.7857', 'β ÷ unseen unigram mass.',
       ['Discounted seen: (1 − 0.5)/2 = 0.25 each, total 0.5.', 'β = 1 − 0.5 = 0.5.', eq('α = 0.5 ÷ (14/22) = 11/14 = 0.7857')], check=11 / 14, tol=0.0001)

# ---------------------------------------------------------------- assignments
K.assign('addk', 'm', 'An add-k bigram with &lt;unk&gt;',
         '<p>Write <code>addk_logprob(corpus, s, k)</code>. Map test words not seen in training to &lt;unk&gt;. The vocabulary is the training words, &lt;/s&gt; and &lt;unk&gt;. Return log₁₀ P(s) under the add-k bigram (with &lt;s&gt; and &lt;/s&gt;) rounded to 5 decimals.</p>',
         '''
from math import log10

def addk_logprob(corpus, s, k):
    # your code here
    pass
''', [('addk_logprob(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"], "Sam I do like linguistics", 1)', -4.2307),
      ('addk_logprob(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"], "Sam I do like linguistics", 0.5)', -4.04734)],
         '''
from collections import Counter
from math import log10

def addk_logprob(corpus, s, k):
    hist, bi, words = Counter(), Counter(), set()
    for line in corpus:
        words.update(line.split())
        t = ["<s>"] + line.split() + ["</s>"]
        for a, b in zip(t, t[1:]):
            hist[a] += 1
            bi[(a, b)] += 1
    V = len(words) + 2
    t = ["<s>"] + [w if w in words else "<unk>" for w in s.split()] + ["</s>"]
    return round(sum(log10((bi[(a, b)] + k) / (hist[a] + k * V)) for a, b in zip(t, t[1:])), 5)
''', 'V is the number of training word types plus 2.', '<p>k = 1 reproduces the Laplace answer 1/17010. k = 0.5 is problem D5.</p>')
K.assign('pcont', 'h', 'Kneser-Ney continuation probabilities',
         '<p>Write <code>p_cont(corpus)</code> that returns a dict from each predicted token (words and &lt;/s&gt;) to the number of different tokens that precede it, divided by the number of different bigram types. Round to 4 decimals.</p>',
         '''
def p_cont(corpus):
    # your code here
    pass
''', [('p_cont(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"])["am"]', 0.0714),
      ('p_cont(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"])["</s>"]', 0.2143),
      ('p_cont(["San Francisco", "San Francisco", "a new city"])["Francisco"]', 0.1429)],
         '''
def p_cont(corpus):
    pairs = set()
    for line in corpus:
        t = ["<s>"] + line.split() + ["</s>"]
        pairs.update(zip(t, t[1:]))
    out = {}
    for a, b in pairs:
        out[b] = out.get(b, 0) + 1
    return {w: round(n / len(pairs), 4) for w, n in out.items()}
''', 'Use a set of bigram types so repeats count once.', '<p>Francisco appears twice but only ever after San, so it gets one continuation out of seven bigram types.</p>')
K.assign('interp', 'm', 'Interpolated sentence perplexity',
         '<p>Write <code>interp_ppl(corpus, s, lam)</code>: each factor is lam × MLE bigram + (1 − lam) × Laplace unigram, with unknown words mapped to &lt;unk&gt; and V = training types + 2. An unseen history gives an MLE bigram of 0. Return the perplexity over words + &lt;/s&gt;, rounded to 4 decimals.</p>',
         '''
from math import log10

def interp_ppl(corpus, s, lam):
    # your code here
    pass
''', [('interp_ppl(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"], "Sam I do like linguistics", 0.7)', 6.8142),
      ('interp_ppl(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"], "Sam I do like linguistics", 0.5)', 6.4376)],
         '''
from collections import Counter
from math import log10

def interp_ppl(corpus, s, lam):
    hist, bi, uni = Counter(), Counter(), Counter()
    for line in corpus:
        t = ["<s>"] + line.split() + ["</s>"]
        uni.update(t[1:])
        for a, b in zip(t, t[1:]):
            hist[a] += 1
            bi[(a, b)] += 1
    N, V = sum(uni.values()), len(uni) + 1
    t = ["<s>"] + [w if w in uni else "<unk>" for w in s.split()] + ["</s>"]
    lp = 0.0
    for a, b in zip(t, t[1:]):
        pb = bi[(a, b)] / hist[a] if hist[a] else 0.0
        lp += log10(lam * pb + (1 - lam) * (uni[b] + 1) / (N + V))
    return round(10 ** (-lp / (len(t) - 1)), 4)
''', 'uni already contains &lt;/s&gt;, so V = len(uni) + 1 for &lt;unk&gt;.', '<p>λ = 0.7 is problem E4, λ = 0.5 is the best value on the coarse grid of problem E8.</p>')

K.must('Two zeros', 'OOV word: map to &lt;UNK&gt;. Unseen n-gram of known words: smooth, back off or interpolate. One zero factor gives P = 0 and PP = ∞.')
K.must('Laplace and add-k', '(C + k) ÷ (C(h) + kV). V = 7 for the activity. S3 Laplace bigram = 1/17010, PP 5.07. Sums to 1 by adding kV.')
K.must('Discounting', 'Absolute: max(C − d, 0)/C(h) + λP(w), λ = d N₁₊/C(h). Good-Turing: c* = (c+1)N<sub>c+1</sub>/N<sub>c</sub>, unseen N₁/N. KN uses continuation counts.')
K.must('Backoff', 'Use the highest order with evidence, discounted, with α so the row sums to 1. Problem: "John eats blue", unseen is not always sparse.')
K.must('Interpolation', 'Σλ P = 1 when Σλ = 1. Tune λ on dev (S3: best near 0.48, PP 6.43), report test once. EM for many λ.')

T = K.topic(
    slug='smoothing', topic='smoothing', step=(4, 'Language models', 'nlp-lm', 'Predict the next word with n-gram models, measure them with perplexity, smooth away the zeros and run the SRILM assignment.', 'College and masters'),
    title='Unseen words and smoothing', short='Smoothing', badge='4.3', minutes=55,
    lead='Stop one unseen word from making a whole sentence impossible: &lt;UNK&gt;, add-k, Good-Turing, Kneser-Ney, backoff and interpolation, with λ tuned on held out data.',
    desc='The two kinds of zero and why sparsity grows with n, <UNK>, Laplace and add-k with the bag of fruit and the normalisation proof, the corrected answer sheet, absolute discounting, Good-Turing, Witten-Bell and Kneser-Ney, Katz backoff and its problem, linear interpolation and choosing λ on a dev set.',
    summary='<UNK>, Laplace and add-k, discounting methods and Kneser-Ney, backoff, interpolation and λ tuning.',
    keywords=['smoothing', 'UNK', 'Laplace', 'add-k', 'Good-Turing', 'Kneser-Ney', 'backoff', 'interpolation', 'lambda'],
    recap='<p>Unseen words go to &lt;UNK&gt;, unseen n-grams get a share of probability taken from the seen ones. Add-k is the simplest and the weakest. Discounting with a good lower order model, best of all Kneser-Ney, does far better. Backoff switches to a shorter history, interpolation blends them all, and λ is chosen on dev data, never on test.</p>')
