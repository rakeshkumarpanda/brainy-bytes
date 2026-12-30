# Chapter 4.2: perplexity and evaluation. Source: lectures 7 and 8 (pointwise, total and average entropy of a word
# sequence, log bases, the board derivation of perplexity, the branching factor, the "He put the coffee on" example,
# PP against PP1, file level perplexity, extrinsic and intrinsic evaluation, underflow, the WSJ table, comparable
# vocabularies, never training on the test set) and problems F1 to F10 of the problem bank.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('pp', r'''
# Perplexity from per word probabilities, two equivalent routes
import math
probs = [0.2, 0.1, 0.25, 0.05, 0.4]          # He put the coffee on

bits = [-math.log2(p) for p in probs]
H = sum(bits) / len(probs)
print("surprisals:", [round(b, 3) for b in bits])
print("total =", round(sum(bits), 3), " average H =", round(H, 3), " PP = 2^H =", round(2 ** H, 3))

P = math.prod(probs)
print("root form: P^(-1/N) =", round(P ** (-1 / len(probs)), 3))
''')

K.code('file', r'''
# File perplexity is computed from the total log probability, not by averaging sentence perplexities
lp = [-2.01773, -1.14267]          # bigram log10 P of S1 and S2
words = [5, 3]

for l, w in zip(lp, words):
    print("sentence: ppl =", round(10 ** (-l / (w + 1)), 5), " ppl1 =", round(10 ** (-l / w), 5))
tot = sum(lp)
print("file: logprob =", round(tot, 5), " ppl =", round(10 ** (-tot / (sum(words) + 2)), 5),
      " ppl1 =", round(10 ** (-tot / sum(words)), 5))
''')

K.code('underflow', r'''
# Multiplying many small probabilities underflows to 0. Adding logs does not.
import math
p = 0.001 ** 1000                       # 1,000 tokens, each with probability 0.001
logp = 1000 * math.log10(0.001)          # the same thing as a sum of 1,000 logs
print("product:", p)
print("smallest double near:", 5e-324, " and 5e-325 is stored as", 5e-325)
print("sum of logs:", round(logp, 3), " PP =", round(10 ** (-logp / 1000), 3))
''')

K.code('lazy', r'''
# A model with a tiny vocabulary looks better, but only because the task changed
from collections import Counter
corpus = ["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"]
keep = {"Sam", "</s>"}

c = Counter()
for line in corpus:
    for w in line.split() + ["</s>"]:
        c[w if w in keep else "<UNK>"] += 1
N = sum(c.values())
test = [w if w in keep else "<UNK>" for w in "Sam I do I like".split() + ["</s>"]]
P = 1.0
for w in test:
    P *= c[w] / N
print(dict(c), " P =", round(P, 5), " PP =", round(P ** (-1 / len(test)), 4))
''')

K.lesson('surprise', 'From surprise to perplexity', f'''
<h3>How many doors are there in the corridor</h3>
<p>Imagine that you are walking through a house at night without a light. You come into a room, and it has a single door. You simply go on. In the next room there are two. In the one after that there are forty, all alike. In each room you have to decide which is the right one, and the number of doors tells you how hard that is.</p>
<p>Reading a sentence is like walking through such a house. After &ldquo;Once upon a&rdquo; there is one door, behind it is &ldquo;time&rdquo;. After &ldquo;He bought a&rdquo; there are very many. A language model stands in every room and says how much it trusts each door. And at the end you would like to have one number: with how many doors on average was it struggling?</p>
<p>This number is called perplexity. The word means being at a loss. A model with perplexity 6 is about as much at a loss in each room as somebody in front of six equally good doors. One with 900 stands in a hotel corridor.</p>
<h3>From one surprise to the average</h3>
<p>In chapter 3 you calculated how surprising a single thing is. A sentence is a chain of such things. So add up the surprises, divide by the number of words, and you have the average surprise per word. This is a number in bits. And because hardly anybody can picture 2.658 bits, you turn it back into doors at the end: two to the power of it.</p>
{fxs(
    fx('Pointwise conditional entropy', '−log₂ m(<i>w<sub>i</sub></i> | <i>h<sub>i</sub></i>)', 'The surprise of one word given its history.'),
    fx('Total surprise', '<i>H</i><sub>total</sub> = −∑<sub><i>i</i></sub> log₂ m(<i>w<sub>i</sub></i> | <i>h<sub>i</sub></i>) = −log₂ m(<i>w</i>₁ … <i>w<sub>N</sub></i>)', 'Logs turn the chain rule product into a sum.'),
    fx('Perplexity', 'PP = 2<sup><i>Ĥ</i></sup>, &nbsp; <i>Ĥ</i> = ' + frac('<i>H</i><sub>total</sub>', '<i>N</i>') + ', &nbsp; so &nbsp; PP = m(<i>w</i>₁ … <i>w<sub>N</sub></i>)<sup>−1/<i>N</i></sup>', 'Lower perplexity means the model found the text less surprising.', key=True))}
<p>Three steps, and none of them is new. First the surprise of one word when you know what came before. Then the sum. Then the average as the exponent of a two. The box on the right end gives you a second way of writing the same thing: multiply all the chances, turn the result upside down and take the root. If the sentence has five words, the fifth root.</p>
{steps('The board derivation: why 2 to the average entropy is the N-th root', [
    'Start from PP = 2<sup>Ĥ</sup> with Ĥ = H<sub>total</sub> ÷ N.',
    'Substitute H<sub>total</sub> = −log₂ m(w₁ … w<sub>N</sub>): Ĥ = −(1/N) log₂ m.',
    'Move the factor inside the log: a log x = log x<sup>a</sup>, so Ĥ = log₂ (m<sup>−1/N</sup>).',
    eq('PP = 2<sup>log₂ (m<sup>−1/N</sup>)</sup> = m<sup>−1/N</sup> = ᴺ√(1 ÷ m)')])}
<p>This is the calculation from the blackboard that shows why the two are the same. It only uses that a factor in front of the logarithm may be moved into it as an exponent. If this isn&rsquo;t quite clear to you, it doesn&rsquo;t matter. In a moment you will calculate it both ways and see that the same comes out.</p>
{viz('perplexity')}
<p>Each bar in the picture is the surprise of one word, and the average is worked out below. &ldquo;Coffee&rdquo; sticks up furthest, 4.322 bits. The model gave it only 0.05. Change this number to 0.0001 and look at the perplexity. It goes from 6.31 up to 25. A single word that the model really hadn&rsquo;t expected ruins the mark for the entire sentence.</p>
{steps('Worked example: He put the coffee on', [
    'Model probabilities: P(He) = 0.2, P(put | He) = 0.1, P(the | put) = 0.25, P(coffee | the) = 0.05, P(on | coffee) = 0.4.',
    'Product: 0.2 × 0.1 × 0.25 × 0.05 × 0.4 = 1.0 × 10⁻⁴.',
    'Surprises in bits: 2.322, 3.322, 2.000, 4.322, 1.322. Total 13.288 bits.',
    'Average Ĥ = 13.288 ÷ 5 = 2.658 bits per word.',
    eq('PP = 2<sup>2.658</sup> = 6.31, and the root form (10⁻⁴)<sup>−1/5</sup> = 10<sup>0.8</sup> = 6.31 agrees')])}
<p>Do it once by hand. Multiply the five chances, and you get one ten thousandth. The fifth root of ten thousand is 6.31. Or add up the bits, 13.288, divide by five, 2.658, and two to the power of that is 6.31 again.</p>
{code('pp')}
<h3>Why it really is a number of doors</h3>
<p>Suppose a model knows nothing at all and gives each of k words the same chance. Then every factor is one divided by k. The average of many equal numbers is this same number. Upside down it is k. So the perplexity of a complete guesser is exactly the size of its vocabulary. If a model with 50,000 words has perplexity 109, it has learned enough to throw 49,891 doors out of the game.</p>
<p>But take this with a pinch of salt. It doesn&rsquo;t mean that there really are 109 words to choose from. In one room there is one, in the next there are two thousand. 109 is the number that would be just as hard if it were the same everywhere.</p>
{note('Base 2 gives bits, base e gives nats, base 10 gives hartleys. Perplexity does not depend on the base as long as you raise the same base you took the log with: 2<sup>Ĥ in bits</sup> = 10<sup>Ĥ in hartleys</sup>. That is why SRILM can print log₁₀ values and still match the textbook.', 'tip')}
{deep('Are perplexity and entropy the same thing?', '<p>They move together but answer different questions. Entropy is in bits and adds: one extra bit means twice the choices. Perplexity counts the choices and multiplies. Going from 7 bits to 6 bits halves perplexity from 128 to 64. The professor called perplexity "almost proportional" to entropy. Strictly it is exponential in entropy. Ranking models by either gives the same order.</p>')}
<p>This box answers a question that comes up every year. Entropy and perplexity say the same thing in two languages. If one goes down by 1, the other is halved. The one is good for calculating, the other for telling people about it.</p>
''', kw=['perplexity', 'surprisal', 'average entropy', 'branching factor', 'derivation', 'log base', 'bits', 'hartleys'])

K.lesson('ppl1', 'PP, PP1 and whole files', f'''
<h3>The bill with and without the tip</h3>
<p>Four people have been to a restaurant. The bill is 88 euros. Somebody asks: how much was it per person? 22. &ldquo;And the child?&rdquo; There were five of them, a child was there too. Then it is 17.60. Both answers are right. They only answer different questions, and there will be an argument if nobody says which.</p>
<p>It is the same with perplexity. The bill is fixed, that is the sum of all the logarithms. But by how many do you divide? Only by the words? Or do you count the end sign as well, which the model also had to guess?</p>
{fxs(
    fx('ppl', 'ppl = 10<sup>−logprob ÷ (words − OOVs − zeroprobs + sentences)</sup>', 'Counts one &lt;/s&gt; per sentence: how hard is it to predict every token, including where the sentence ends?', key=True),
    fx('ppl1', 'ppl1 = 10<sup>−logprob ÷ (words − OOVs − zeroprobs)</sup>', 'Words only. The cost of predicting the end is charged to the words, so ppl1 ≥ ppl always.', key=True))}
<p>The SRILM program prints both, so that nobody has to argue. ppl counts the ends as well. ppl1 only counts the words. The bill is the same, but in ppl1 it is divided among fewer. So ppl1 is always the larger one of the two.</p>
{viz('ngramlm', test='Sam I do I like\nSam I am', view='srilm')}
<p>The animation shows the lines exactly as the program would print them. In the first sentence you see six lines with chances, although it only has five words. The sixth is the end. At the bottom there is the summary for both sentences together.</p>
{steps('The file line of the SRILM output', [
    'Sentence totals from the activity: log₁₀ P(S1) = −2.01773 with 5 words, log₁₀ P(S2) = −1.14267 with 3 words.',
    'File logprob = −2.01773 + (−1.14267) = −3.16040.',
    'Tokens: 8 words + 2 end tags = 10 for ppl, 8 for ppl1.',
    eq('ppl = 10<sup>3.16040/10</sup> = 2.07033, &nbsp; ppl1 = 10<sup>3.16040/8</sup> = 2.48342'),
    'This is not the average of 2.169 and 1.930. Perplexity is a geometric mean over tokens, so it is computed from the totals.'])}
<p>There is a trap in the last line. The first sentence has 2.169, the second 1.930. Whoever takes the average of the two gets 2.05. The program says 2.070. It is right. You mustn&rsquo;t average two averages if they belong to different numbers of words. As with a marathon: if you run ten kilometres slowly and two quickly, your average speed isn&rsquo;t in the middle. So first put all the bills together, then divide by all the people.</p>
{code('file')}
{note('For long documents PP and PP1 converge, since there is one end tag per twenty or more words. For three word toy sentences they differ a lot (1.93 against 2.40). In an exam, say which N you used and never compare PP from one model with PP1 from another.', 'exam')}
<h3>The guest who was sent out</h3>
<p>Now for something that you have to know, otherwise you will be taken in. In the demonstration somebody typed a sentence with a word that the model didn&rsquo;t know: linguistics. By rights the whole sentence would have been impossible and the perplexity infinite. The program printed a perfectly normal number.</p>
<p>The professor said it had kicked the culprit out. It reports: one word unknown. And then it works out the average for all the others as if the word had never been there.</p>
<p>So the number is good because the worst has been left out. Imagine somebody says: &ldquo;All my pupils passed.&rdquo; And in small print: &ldquo;Three weren&rsquo;t allowed to sit the exam.&rdquo; So before you look at the perplexity, always look at two other numbers in the same line: how many words were unknown (OOVs), and how many were known but had a zero (zeroprobs). Only if these are the same for two models may you compare them.</p>
''', kw=['ppl', 'ppl1', 'file perplexity', 'geometric mean', 'SRILM output', 'OOV', 'zeroprobs', 'end of sentence'])

K.lesson('evaluate', 'Evaluating language models', f'''
<h3>Which kitchen knife is better</h3>
<p>You are standing in the shop with two knives. How do you find out which is better? You could measure the sharpness with an instrument. That takes a minute. Or you could take both home and cook with each of them for a week. That is what it is really about, but it takes two weeks.</p>
<p>It is the same with language models. You can build it into the real thing, a translator or a keyboard, and look at whether people make fewer mistakes. Or you measure it on its own with a number.</p>
{table(['', 'Extrinsic', 'Intrinsic'], [
    ['What', 'Put the model inside an application and measure the application', 'Measure the model alone on held out text'],
    ['Examples', 'The London word order task, translation, speech recognition, spelling correction', 'Likelihood, log likelihood, perplexity on a test set'],
    ['Strength', 'Measures what we really care about', 'Cheap, fast and repeatable'],
    ['Weakness', 'Slow and expensive', 'A lower perplexity usually, but not always, gives a better application']])}
<p>The first way is the honest one, and the second is the one that you use every day. If you want to try out twenty versions, you can&rsquo;t have people type for two weeks for each one. So you measure perplexity, and only the best goes into the kitchen at the end. Usually the sharpest knife is also the best for cooking. Not always.</p>
{fxs(
    fx('The three intrinsic measures', 'likelihood m(test), &nbsp; log likelihood log m(test), &nbsp; PP = m(test)<sup>−1/N</sup>', 'Higher likelihood, higher log likelihood and lower perplexity all mean the same thing, on the same test set and vocabulary.', key=True))}
<h3>When numbers become too small for the computer</h3>
<p>There is a practical reason why nobody really multiplies here.</p>
{code('underflow')}
<p>A thousand words, each with a chance of one in a thousand. As a number this is a nought, a point and then almost three thousand noughts. The computer can&rsquo;t store that. It writes down 0. And from then on every sentence is equally impossible. If you add up the logarithms instead, there is just −3000. A perfectly harmless number.</p>
<h3>A famous table</h3>
{table(['Model', 'Perplexity', 'Bits per word'], [['Unigram', '962', '9.91'], ['Bigram', '170', '7.41'], ['Trigram', '109', '6.77']])}
<p>These numbers are in practically every textbook. Three models learned from 38 million words from a business newspaper. The first remembers nothing and is at a loss in front of 962 doors. The second remembers one word, 170. The third two words, 109. The first word of memory helps enormously, the second still helps, but much less. And if you go on, at some point it turns round. With five words of memory almost everything that comes along has never been there before.</p>
<h3>Three rules from class</h3>
<p>First: never test on what was learned from. You give the pupils the exam questions together with the answers a week beforehand, and lo and behold, all of them get full marks. You have learned nothing about them. This also applies when you turn a control until the test looks good. For turning there is a third heap of its own, called dev. The test is opened exactly once, at the very end.</p>
<p>Second: compare only if both know the same words. The professor hinted that this could come up in the exam, and the reason is a nice trick.</p>
{code('lazy')}
{steps('The vocabulary trick in numbers', [
    'A lazy model keeps only Sam and &lt;/s&gt;. I, am, do and like all become &lt;UNK&gt; with count 5 + 2 + 2 + 3 = 12.',
    'S1 becomes Sam &lt;UNK&gt; &lt;UNK&gt; &lt;UNK&gt; &lt;UNK&gt; &lt;/s&gt;, so P = (5/22)(12/22)⁴(5/22) = 0.00457.',
    eq('PP = 0.00457<sup>−1/6</sup> = 2.45, lower than the honest unigram\'s 5.58'),
    'Yet the lazy model cannot tell I from like. The lower number comes from the easier task, not a better model.'])}
<p>This model is lazy. It only knows &ldquo;Sam&rdquo; and the end. For everything else it says &ldquo;some word or other&rdquo;. And it gets a perplexity of 2.45, while the honest one had 5.58. It has cheated, but not by calculating wrongly. It has made the task easier. If I ask you what the weather will be like tomorrow, and you say &ldquo;some sort of weather&rdquo;, you will be right.</p>
<p>Third: write everything down. How many words, how many sentences, how many unknown ones, both perplexities. Then somebody else can check it.</p>
{scene('a spelling app update', '<p>An app team reports that the new keyboard model has perplexity 40 against the old one\'s 65. Before celebrating, the reviewer asks two questions. Were both scored on the same held out messages? Do both use the same vocabulary and tokeniser? If the new model splits words into smaller pieces, its perplexity is per piece, and the two numbers measure different things.</p>')}
<p>In this scene the reviewer asks exactly the right two questions. If one model counts whole words and the other small pieces, it is like comparing litres with gallons. The small number doesn&rsquo;t win.</p>
''', kw=['extrinsic evaluation', 'intrinsic evaluation', 'likelihood', 'underflow', 'log probability', 'WSJ', 'test set', 'dev set', 'vocabulary', 'comparability'])

K.lesson('crossent', 'Perplexity as cross entropy', f'''
<h3>The best possible weather forecaster</h3>
<p>There is a forecaster who is as good as anybody could be. They know everything that can be known. If they say 70 percent rain, it rains on 70 of 100 such days. Are they still surprised sometimes? Yes. On the other 30. Nobody can take this remainder away from them, because the weather isn&rsquo;t decided yet.</p>
<p>It is the same with language. Even somebody who knew everything about English couldn&rsquo;t always say what comes next. You can always say something different from what was expected. This is the remainder that no model can get below.</p>
<p>What you measure on a test is therefore made up of two parts. The one is this unavoidable part. The other is what your model does wrong on top of it.</p>
{fxs(
    fx('Test set cross entropy', '<i>Ĥ</i> = −' + frac('1', '<i>N</i>') + ' log₂ m(<i>w</i>₁ … <i>w<sub>N</sub></i>) ≈ <i>H</i>(<i>p</i>, m) = <i>H</i>(<i>p</i>) + <i>D</i>(<i>p</i> ‖ m)', 'For long text this tends to the cross entropy of the truth p with the model m.', key=True))}
<p>The second part is familiar to you. It is the waste from chapter 3.3, the packing list for the wrong country. It is never negative. So the measured number is always too high, and never too low.</p>
{steps('Problem F8: perplexity can never beat the truth', [
    'True next word distribution p = (0.5, 0.25, 0.25). The model q is uniform, 1/3 each.',
    'H(p) = 0.5 × 1 + 2 × 0.25 × 2 = 1.5 bits, so the best possible perplexity is 2<sup>1.5</sup> = 2.828.',
    'H(p, q) = −Σ p log₂ (1/3) = log₂ 3 = 1.585 bits, so the model\'s perplexity is 3.',
    eq('KL = 1.585 − 1.5 = 0.085 bits ≥ 0, by Gibbs\' inequality'),
    'Test perplexity estimates 2<sup>H(p,q)</sup> ≥ 2<sup>H(p)</sup>. The gap is the KL divergence from chapter 3.3.'])}
<p>In the example the truth has one half, one quarter, one quarter. Whoever knows this has 2.828 doors in front of them. The model believes that all three are equally likely, so it has 3. The difference looks small, 0.085 bits. But the model can&rsquo;t make it good by luck, not with a long text. If somebody comes along with a perplexity below the possible one, then they haven&rsquo;t found a miracle but a mistake. Usually the test text has slipped into the training text.</p>
<h3>Who is predicting whom here</h3>
<p>In class the question was asked how people actually manage to finish each other&rsquo;s sentences. &ldquo;Because they know each other.&rdquo; &ldquo;Because they&rsquo;re interested in the same thing.&rdquo; &ldquo;Because they&rsquo;ve talked before.&rdquo; All of this is right. But underneath there is something else: they speak the same language, and a language is made up of parts that can be foreseen.</p>
<p>Researchers have looked at people&rsquo;s eyes while they were reading. At words that nobody would expect the eyes stay longer. And the time goes up fairly evenly with the number of bits. This was measured by several groups between 2001 and 2013. So something seems to be running in your head while you read that has to be very like a language model. You guess ahead, and where you have guessed wrongly you stumble.</p>
{note('Adding another source of information, such as tone of voice or a facial expression, can only lower conditional entropy on average: H(Y | X, Z) ≤ H(Y | X). Sarcasm is the classic case where the text misleads and the voice resolves it.', 'tip')}
<p>The tone of voice is a second clue. &ldquo;That went really well.&rdquo; On paper this is praise. With a sigh in front of it, it isn&rsquo;t. More clues make it easier to guess on average, and this is why jokes in emails so often go wrong. There a clue is missing.</p>
{ladder(
    '<p>Perplexity says how many words the model is effectively choosing between at each step. Smaller is better.</p>',
    '<p>PP = 2<sup>Ĥ</sup> = P<sup>−1/N</sup>. ppl counts &lt;/s&gt;, ppl1 does not. Compare only on the same test set and vocabulary, after tuning on a dev set.</p>',
    '<p>Test perplexity is the exponential of cross entropy, which equals entropy plus KL, so it bounds the true entropy from above. Minimising it is maximum likelihood. Per token perplexities of models with different tokenisers must be converted to bits per character before comparing.</p>',
    '<p>Perplexity correlates imperfectly with downstream quality, especially for large models. Research studies calibration, bits per byte across tokenisers, test set contamination in web scale training data, and surprisal as a predictor of human reading times.</p>')}
<h3>A second example: the ferryman on the Douro</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Peso da Régua on the Douro, Lurdes sells tickets for the boat to Pinhão. Next to her sits her cousin Amílcar, who has been retired for a year and is bored. He has thought up a game. For everybody who comes to the counter, he guesses beforehand what they are going to say.</p>
<p>But he doesn&rsquo;t simply say one thing. That would be too easy, thinks Lurdes, because then he would only have to say &ldquo;two returns&rdquo; every time. He has to share out ten beans. If somebody comes with a rucksack, he puts six on &ldquo;one single&rdquo;, three on &ldquo;one return&rdquo; and one on &ldquo;where are the toilets&rdquo;. Then the person speaks, and Lurdes writes down how many beans were on it.</p>
<p>After a week they have two long lists. On some days there are nearly always six or seven beans on it. On market day it is more like two. &ldquo;Today they&rsquo;re all mad,&rdquo; says Amílcar. &ldquo;Or you don&rsquo;t know them,&rdquo; says Lurdes. On market day people from the villages come, and he has never sat here on a market day before.</p>
<p>Then his grandson Tiago joins in. After two days he has much better numbers. Amílcar is annoyed. He looks at it closely. The boy only ever makes two heaps. &ldquo;Buys something&rdquo; and &ldquo;doesn&rsquo;t buy anything&rdquo;. On the first there are always nine beans, and nearly always he is right. &ldquo;That doesn&rsquo;t count,&rdquo; says Amílcar. &ldquo;Why not? I&rsquo;ve got more beans on it.&rdquo; &ldquo;Because you haven&rsquo;t said anything.&rdquo;</p>
<p>They argue until Lurdes makes a rule. Everybody has to use the same twelve answers, which are on a piece of cardboard, and only the ones who come after lunch count. In the morning you may practise. From that day on Amílcar is ahead again.</p>
<p>But he never gets to ten beans. In September he asks Lurdes how many she would manage. She has been sitting here for nineteen years. She tries it for one afternoon. Seven and a bit. &ldquo;That&rsquo;s not much more than me.&rdquo; &ldquo;No,&rdquo; she says. &ldquo;The rest they don&rsquo;t know themselves until they&rsquo;re standing here.&rdquo;</p>
<h3>A wrong belief: with half the perplexity the model is twice as good</h3>
<p>It would be nice to have such a rule, but it doesn&rsquo;t exist. From 200 to 100 one bit has been saved per word. Whether this makes a translation better can&rsquo;t be read off from it. There are models with a lower perplexity that people like less when talking to them, for example because they have learned to predict spelling mistakes well. And a number without the text it was measured on says nothing at all. &ldquo;Our model has perplexity 20&rdquo; is like &ldquo;our car needs 5&rdquo;. The first question must always be: of what, and on which road?</p>
<h3>What you should take with you</h3>
<p>Perplexity is the average number of doors in front of which a model is standing. You add up the surprises, divide by the number of words and raise two to the power of the result. SRILM gives you two of them, once with the ends of the sentences and once without. Small is good, but only if both models have the same test text and the same words. And below the entropy of the language nobody gets, not even with the best model in the world.</p>
<p>Something for today: play the bean game. Take any book, cover the next word and share out ten beans on what might come. Do this for twenty words. The number of beans on the right word, divided by ten, is your chance. Then work out your own perplexity.</p>
''', kw=['cross entropy', 'KL divergence', 'upper bound', 'true entropy', 'human prediction', 'surprisal theory', 'reading time'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A model gives probability 1/7 to every token. Its perplexity is', ['1', '7', '1/7', '49'], 1,
       'A uniform choice among k words gives PP = k.', '((1/7)<sup>N</sup>)<sup>−1/N</sup> = 7.')
K.quiz('e', 'Lower perplexity means', ['A worse model', 'The model found the test text less surprising', 'More OOV words', 'A bigger vocabulary'], 1,
       'PP = P<sup>−1/N</sup>.', 'Higher probability on the test text gives lower perplexity.')
K.quiz('e', 'Why do toolkits add log probabilities instead of multiplying probabilities?', ['It is more accurate for large numbers', 'Products of many small numbers underflow to 0', 'Logs are required by law', 'It changes the ranking'], 1,
       'Doubles stop near 10⁻³⁰⁸.', 'Adding logs keeps the same information without underflow.')
K.quiz('e', 'Which is an extrinsic evaluation?', ['Test set perplexity', 'Log likelihood', 'Word error rate of a speech recogniser using the model', 'Counting OOVs'], 2,
       'It measures an application.', 'Extrinsic means plugging the model into a task and measuring the task.')
K.quiz('m', 'ppl1 is always at least ppl because', ['It uses a different model', 'It divides the same log probability by fewer tokens', 'It counts OOVs', 'It uses base 2'], 1,
       'Same numerator.', 'ppl1 leaves the end tags out of the count, so the exponent is larger.')
K.quiz('m', 'S1 has PP 2.169 and S2 has PP 1.930. The file perplexity of both together is', ['Their average, 2.050', '2.070, from the total log probability over 10 tokens', '4.099', '1.930'], 1,
       'Perplexity is a geometric mean over tokens.', '10<sup>3.1604/10</sup> = 2.070, not the mean of the two values.')
K.quiz('m', 'A lazy model maps most words to &lt;UNK&gt; and gets a lower perplexity. This shows', ['It is a better model', 'Perplexities are only comparable with the same vocabulary', 'UNK is always good', 'Perplexity is broken'], 1,
       'The task changed.', 'Predicting &lt;UNK&gt; is easy. Compare models only with identical vocabularies.')
K.quiz('m', 'Changing from log₂ to log₁₀ throughout the calculation changes the perplexity by', ['A factor of 3.32', 'Nothing', 'A factor of 10', 'Squaring it'], 1,
       'Raise the base you logged with.', '2<sup>Ĥ in bits</sup> = 10<sup>Ĥ in hartleys</sup>.')
K.quiz('h', 'Why is λ tuned on a dev set, not on the test set?', ['The dev set is bigger', 'Choosing on the test set makes the test perplexity optimistically biased', 'The test set has no &lt;/s&gt;', 'λ does not affect perplexity'], 1,
       'Any choice made with the test data leaks information.', 'The reported number must come from data that played no part in any decision.')
K.quiz('h', 'In SRILM output a sentence shows "1 OOVs". Its ppl', ['Includes −∞', 'Is computed without that word, so it is not comparable with a run without OOVs', 'Is always higher', 'Is undefined'], 1,
       'The toolkit kicked the culprit out.', 'OOV words are skipped and counted separately.')
K.quiz('h', 'Going from 7 bits to 6 bits of cross entropy per word changes perplexity from', ['7 to 6', '128 to 64', '49 to 36', '10⁷ to 10⁶'], 1,
       'PP = 2<sup>Ĥ</sup>.', '2⁷ = 128, 2⁶ = 64. One bit halves the choices.')
K.quiz('x', 'Test set perplexity of any model is at least 2<sup>H(p)</sup> for the true distribution p because', ['Of the chain rule', 'Cross entropy = entropy + KL and KL ≥ 0', 'Of Zipf\'s law', 'Of underflow'], 1,
       'Problem F8.', 'H(p, m) = H(p) + D(p ‖ m) ≥ H(p).')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A 3 word sentence has log₁₀ P = −1.14267. What is its ppl (4 tokens with &lt;/s&gt;)? Four decimals.', '1.9305', '10 to the power of 1.14267 ÷ 4.',
       ['N = 3 words + 1 &lt;/s&gt; = 4.', '1.14267 ÷ 4 = 0.28567.', eq('ppl = 10<sup>0.28567</sup> = 1.9305')], check=10 ** (1.14267 / 4), tol=0.0002)
K.calc('e', 'Same sentence: what is ppl1? Four decimals.', '2.4037', 'Divide by 3 words.',
       ['ppl1 leaves out the end tag, so N = 3.', '1.14267 ÷ 3 = 0.38089.', eq('ppl1 = 10<sup>0.38089</sup> = 2.4037')], check=10 ** (1.14267 / 3), tol=0.0002)
K.calc('e', 'Convert the SRILM value −0.221849 back to a probability. One decimal.', '0.6', 'p = 10 to the log value.',
       ['SRILM stores log₁₀ p.', 'p = 10<sup>−0.221849</sup>.', eq('p = 0.6, which is 3/5 = P(Sam | &lt;s&gt;)')], check=0.6, tol=0.0005)
K.calc('m', 'Probabilities 0.2, 0.1, 0.25, 0.05, 0.4 for five words. What is the perplexity? Two decimals.', '6.31', 'Product, then the minus one fifth power.',
       ['Product = 1.0 × 10⁻⁴.', 'PP = (10⁻⁴)<sup>−1/5</sup> = 10<sup>4/5</sup>.', eq('10<sup>0.8</sup> = 6.31')], check=10 ** 0.8, tol=0.005)
K.calc('m', 'Unigram file: log₁₀ P(S1) = −4.48050 (5 words), log₁₀ P(S2) = −2.97175 (3 words). What is the file ppl? Four decimals.', '5.5619', 'Total log probability over 8 words + 2 end tags.',
       ['Total = −7.45225.', 'Tokens = 8 + 2 = 10.', eq('ppl = 10<sup>0.745225</sup> = 5.5619')], check=10 ** (7.45225 / 10), tol=0.0005)
K.calc('m', 'S2 = Sam I am has bigram P = 0.072 over 4 tokens. What is the cross entropy Ĥ in bits per token? Four decimals.', '0.9490', '−log₂ 0.072 ÷ 4.',
       ['log₂ 0.072 = ln 0.072 ÷ ln 2 = −2.63109 ÷ 0.69315 = −3.7959.', 'Divide by 4 tokens: 0.9490.', eq('Ĥ = 0.9490 bits, and 2<sup>0.9490</sup> = 1.9305 = PP')], check=0.9489783543, tol=0.0002)
K.calc('m', 'A test set of 1,000 tokens has every token at probability 0.001. What is the perplexity?', '1000', 'Uniform over 1,000 choices.',
       ['log₁₀ P = 1,000 × (−3) = −3,000. P itself would underflow.', 'PP = 10<sup>3000/1000</sup>.', eq('PP = 10³ = 1000')], check=1000, tol=0.01)
K.calc('h', 'Lazy model: P = (5/22)(12/22)⁴(5/22) over 6 tokens. What is its perplexity? Two decimals.', '2.45', 'P<sup>−1/6</sup>.',
       ['(5/22)² = 0.05165.', '(12/22)⁴ = 0.08852, so P = 0.004572.', eq('PP = 0.004572<sup>−1/6</sup> = 2.45')], check=((5 / 22) ** 2 * (12 / 22) ** 4) ** (-1 / 6), tol=0.005)
K.calc('h', 'WSJ: convert the bigram perplexity 170 to bits per word. Two decimals.', '7.41', 'log₂ PP.',
       ['Bits per word = log₂ PP.', 'log₂ 170 = ln 170 ÷ ln 2 = 5.1358 ÷ 0.6931.', eq('log₂ 170 = 7.41 bits')], check=7.409390936, tol=0.005)
K.calc('h', 'Model M1 gives five tokens 0.4, 0.3, 0.1, 0.5, 0.2. What is its PP? Three decimals.', '3.839', 'Sum the log₁₀ values first.',
       ['log₁₀: −0.39794, −0.52288, −1, −0.30103, −0.69897.', 'Total −2.92082.', eq('PP = 10<sup>2.92082/5</sup> = 3.839')], check=10 ** (2.920818754 / 5), tol=0.0005)
K.calc('x', 'For a 1,000 word text, how many orders of magnitude more probable is it under a trigram with PP 109 than under a unigram with PP 962? Whole number.', '946', 'P = PP<sup>−N</sup>, so the ratio is (962/109)<sup>1000</sup>.',
       ['Ratio = (962 ÷ 109)<sup>1000</sup> = 8.826<sup>1000</sup>.', 'log₁₀ 8.826 = 0.9458.', 'Times 1,000: 945.8.', eq('About 10<sup>946</sup>: small perplexity gaps are enormous likelihood gaps')], check=1000 * __import__('math').log10(962 / 109), tol=0.6)

# ---------------------------------------------------------------- assignments
K.assign('ppl', 'e', 'ppl and ppl1 from per token probabilities',
         '<p>Write <code>ppl(probs)</code> where probs are the probabilities of the words of one sentence followed by the probability of &lt;/s&gt;. Return a pair (ppl, ppl1), each rounded to 4 decimals.</p>',
         '''
import math

def ppl(probs):
    # your code here
    pass
''', [('ppl([0.6, 0.6, 0.2, 0.5, 0.4, 2/3])', (2.1691, 2.5325)), ('ppl([0.6, 0.6, 0.4, 0.5])', (1.9305, 2.4037)), ('ppl([0.5, 0.5])', (2.0, 4.0))],
         '''
import math

def ppl(probs):
    lp = sum(math.log10(p) for p in probs)
    n = len(probs)
    return (round(10 ** (-lp / n), 4), round(10 ** (-lp / (n - 1)), 4))
''', 'The end tag is in the list, so ppl1 divides by one fewer token.', '<p>The first two tests are S1 and S2 of the activity, and match SRILM.</p>')
K.assign('fileppl', 'm', 'File perplexity the way SRILM does it',
         '<p>Write <code>file_ppl(sents)</code>. Each item is (logprob, words, oovs, zeroprobs) for one sentence. Return (ppl, ppl1) for the whole file, rounded to 5 decimals. ppl divides by words − oovs − zeroprobs + sentences, ppl1 by words − oovs − zeroprobs.</p>',
         '''
def file_ppl(sents):
    # your code here
    pass
''', [('file_ppl([(-2.01773, 5, 0, 0), (-1.14267, 3, 0, 0)])', (2.07033, 2.48342)), ('file_ppl([(-2.08715, 5, 1, 0)])', (2.61475, 3.32497))],
         '''
def file_ppl(sents):
    lp = sum(s[0] for s in sents)
    n1 = sum(s[1] - s[2] - s[3] for s in sents)
    return (round(10 ** (-lp / (n1 + len(sents))), 5), round(10 ** (-lp / n1), 5))
''', 'Add up the log probabilities and the token counts first, then exponentiate once.', '<p>The second test is the bigram S3 without &lt;unk&gt;: SRILM skips "linguistics" and divides by 4 words + 1.</p>')
K.assign('compare', 'h', 'Which model is better, honestly?',
         '<p>Write <code>better(m1, m2)</code>. Each model is a list of per token probabilities on the same test tokens, where None marks a token the model skipped as an OOV. If either model skipped a token, return "not comparable". Otherwise return "M1" or "M2" for the one with lower perplexity.</p>',
         '''
import math

def better(m1, m2):
    # your code here
    pass
''', [('better([0.4, 0.3, 0.1, 0.5, 0.2], [0.6, 0.2, 0.05, 0.6, 0.25])', 'M1'), ('better([0.4, 0.3, 0.1, 0.5, 0.2], [0.6, 0.2, None, 0.6, 0.25])', 'not comparable'), ('better([0.1, 0.1], [0.5, 0.5])', 'M2')],
         '''
import math

def better(m1, m2):
    if None in m1 or None in m2:
        return "not comparable"
    pp = lambda m: 10 ** (-sum(math.log10(p) for p in m) / len(m))
    return "M1" if pp(m1) < pp(m2) else "M2"
''', 'Check for skipped tokens before computing anything.', '<p>Problem F10: M2 is more confident on three tokens but its 0.05 costs too much. If it skipped that token its perplexity would drop to 2.73 and it would wrongly look best.</p>')

K.must('Perplexity', 'PP = 2<sup>Ĥ</sup> = P<sup>−1/N</sup>. Uniform over k words gives PP = k. "He put the coffee on": 13.288 bits, Ĥ 2.658, PP 6.31.')
K.must('ppl and ppl1', 'Same logprob. ppl divides by words − OOV − zeroprobs + sentences, ppl1 by words − OOV − zeroprobs. File ppl from totals, not an average.')
K.must('Evaluation', 'Extrinsic (task) against intrinsic (likelihood, log likelihood, perplexity). Use logs to avoid underflow below about 10⁻³⁰⁸.')
K.must('Rules', 'Never train or tune on the test set. Compare perplexities only with the same test text and vocabulary. Report OOVs.')
K.must('WSJ', 'Unigram 962, bigram 170, trigram 109 (9.91, 7.41, 6.77 bits). Test perplexity is 2 to the cross entropy, which is at least the true entropy.')

T = K.topic(
    slug='perplexity', topic='perplexity', step=(4, 'Language models', 'nlp-lm', 'Predict the next word with n-gram models, measure them with perplexity, smooth away the zeros and run the SRILM assignment.', 'College and masters'),
    title='Perplexity and evaluating language models', short='Perplexity', badge='4.2', minutes=45,
    lead='Turn the surprise of a test text into one number, read SRILM\'s ppl and ppl1, and learn the rules that make two perplexities comparable.',
    desc='Pointwise, total and average entropy, the board derivation of perplexity, the branching factor, ppl against ppl1 and file level perplexity, extrinsic and intrinsic evaluation, underflow, the WSJ table, comparable vocabularies, never training on the test set, and perplexity as cross entropy.',
    summary='Perplexity from entropy, ppl and ppl1, file perplexity, underflow, the WSJ table and fair comparison.',
    keywords=['perplexity', 'ppl', 'ppl1', 'cross entropy', 'evaluation', 'underflow', 'test set', 'vocabulary'],
    recap='<p>Perplexity is 2 to the average surprise per token, the number of words the model is effectively choosing between. ppl counts the end tag and ppl1 does not. A fair comparison needs the same test text, the same vocabulary and no tuning on the test set.</p>')
