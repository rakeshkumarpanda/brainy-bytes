# Chapter 3.1: Zipf's law. Source: lectures 4 to 6 (how to represent language computationally, Zipf's law, the
# 50th against 150th question, coverage by harmonic numbers, least effort, Mandelbrot and Heaps, the Zipf mystery,
# monkey typing and the bigram homework). Brown numbers are the lower cased counts quoted in the notes.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('rankfreq', r'''
# Count, sort, rank: the recipe Zipf's students followed by hand
text = """the cat sat on the mat and the dog sat on the log and the cat saw the dog
and the dog saw the cat and the bird saw them all from the top of the tree"""

counts = {}
for w in text.split():
    counts[w] = counts.get(w, 0) + 1

ranked = sorted(counts.items(), key=lambda kv: -kv[1])
for r, (w, f) in enumerate(ranked[:6], start=1):
    print(r, w, f, " f x r =", f * r)
print("types:", len(counts), " seen once:", sum(1 for f in counts.values() if f == 1))
''')

K.code('coverage', r'''
# If f = k / r exactly, what share of all tokens do the top n words cover?
import math
GAMMA = 0.5772156649                 # the Euler Mascheroni constant

def harmonic(n):                     # H_n is close to ln n + gamma for large n
    return math.log(n) + GAMMA

V = 50000
for n in [1, 10, 100, 1000]:
    exact_small = sum(1 / r for r in range(1, n + 1)) if n <= 10 else harmonic(n)
    print("top", n, "words cover", round(100 * exact_small / harmonic(V), 1), "percent")
''')

K.code('alpha', r'''
# The Zipf exponent of random typing: alpha = 1 - ln(1 - s) / ln M
import math

def alpha(M, s):
    return 1 - math.log(1 - s) / math.log(M)

for M, s in [(26, 1 / 27), (26, 0.2), (4, 0.2), (2, 1 / 3)]:
    print("M =", M, " s =", round(s, 3), " alpha =", round(alpha(M, s), 4))
''')

K.lesson('frequency', 'Do words have an average frequency?', f'''
<h3>The average that nobody has</h3>
<p>In a school class most of the children are about the same height. There is a tall one and a small one, but nobody is three times as tall as the others. If you order trousers for the class and don&rsquo;t know anything about it, take the average size, and you will be right for many.</p>
<p>Now think of the money that people have. Here the average is of no use at all. A few have an enormous amount, and very many have little. If a billionaire walks into the village pub, everybody there is a millionaire on average, and nobody notices.</p>
<p>What about words? Do most of them occur a middling number of times, like the height of children? Or is it like the money? Make a guess before you read on.</p>
<p>The first lecture on this topic began by saying that you can describe a language in two ways. A grammar says what is allowed. Counting says what is usual. After &ldquo;apples and&rdquo; both &ldquo;oranges&rdquo; and &ldquo;submarines&rdquo; are allowed. But only one of them is to be expected. From now on it is about the second way.</p>
{fxs(
    fx('Three dice', 'P(sum = 3) = ' + frac('1', '216') + ' ≈ 0.005, &nbsp; P(sum = 10) = ' + frac('27', '216') + ' = 0.125', 'Counts for sums 3 to 18: 1, 3, 6, 10, 15, 21, 25, 27, 27, 25, 21, 15, 10, 6, 3, 1.'),
    fx('Words', 'c(the) = 69,971, &nbsp; types seen once = 16,540', 'Brown corpus, lower cased. One word fills about 7% of the text while thousands of words appear once. There is no typical value.'))}
<p>The first box shows what an average with a hump in the middle looks like. If you throw three dice, there is only one way of getting 3, namely three ones. For 10 there are 27 ways. So the middle wins. Such a hump arises whenever many small coincidences are added together.</p>
<p>The second box shows the words. One single word, &ldquo;the&rdquo;, is there nearly 70,000 times. And 16,540 words are there once. There is no middle here. It is the money and not the trousers.</p>
{table(['Function words', 'Content words'], [
    ['the, of, and, to, a, in, that', 'nouns, verbs, adjectives, adverbs'],
    ['Short and extremely frequent', 'Longer and rarer'],
    ['A closed class: new ones almost never appear', 'An open class: new words appear all the time'],
    ['Glue that joins the content words', 'Carry the meaning and the topic'],
    ['Little information each, since they are predictable', 'Much information each, since they are surprising']])}
<p>On the left are the words that hold everything together. They are short, there are only a few hundred of them, and a new one hardly ever comes along. When was the last time that somebody invented a new &ldquo;of&rdquo;? On the right are the ones that a text is actually about. A new one is added every day. The left ones say little, because you nearly always see them coming. The right ones say a lot, because you couldn&rsquo;t have known.</p>
<p>Try it with a telegram. &ldquo;Arrive Tuesday nine Vienna bring umbrella.&rdquo; Everything from the left column is missing, and you still understand it. If only the left column were there, &ldquo;at on the in and with the&rdquo;, nobody would know anything.</p>
{code('rankfreq')}
<p>Two lines of a silly text about cats and dogs are enough to see the pattern. &ldquo;the&rdquo; 11 times, then it goes down quickly, and 9 out of 16 words are there only once. In the last column the count has been multiplied by the place. 11, 8, 9, 12, 15, 12. These numbers aren&rsquo;t the same, but they are strikingly close together. Remember this. It is what the next lesson is about.</p>
{note('Why no bell curve? A normal curve appears when a value is the sum of many small independent effects. Word frequency is not a sum. It comes from people choosing words, and a few grammatical words are chosen in almost every sentence.', 'tip')}
''', kw=['corpus', 'normal distribution', 'heavy tail', 'function words', 'content words', 'word frequency', 'dice'])

K.lesson('law', 'Zipf’s law', f'''
<h3>The results list of the village race</h3>
<p>After a race all the names are on a list, the fastest at the top. In first place the time is so and so, in second place a little more. If somebody claimed that the second always takes exactly twice as long as the first and the third three times as long, you would say: what nonsense, why should they?</p>
<p>With words something like this really happens. In 1912 a French stenographer, Estoup, noticed it. He took down speeches and wanted to know which words he needed most often. In 1932 George Zipf at Harvard made it famous. He had his students count entire books by hand. Then everything was sorted, the most common word at the top, place 1, place 2, place 3.</p>
{fxs(
    fx("Zipf's law", '<i>f</i> = ' + frac('<i>k</i>', '<i>r</i>') + ' &nbsp; or &nbsp; <i>f</i> × <i>r</i> ≈ <i>k</i>', 'f is the frequency of the word of rank r and k is a constant for the corpus. The frequency falls as one over the rank.', key=True),
    fx('Ratio rule', frac('<i>f</i><sub><i>a</i></sub>', '<i>f</i><sub><i>b</i></sub>') + ' = ' + frac('<i>b</i>', '<i>a</i>'), 'The top word is about twice the second, three times the third. The 50th word is three times the 150th.', key=True))}
<p>The word in second place occurs about half as often as the first. The one in third place about a third as often. The hundredth a hundredth as often. Place times count always gives roughly the same number. That is all that there is to Zipf&rsquo;s law, and nobody had expected it. It is as if somebody had ordered it.</p>
{viz('zipf')}
<p>You see dots, those are real counts, and a line, that is the law. At first the scale on both sides is such that each step means ten times as much. Then the dots nearly lie on a straight line. Now untick the box with the log scale. The same data is suddenly a cliff: straight down at the beginning, and then a plain that never ends. Both pictures show the same thing. In the first you can see the law, in the second what it means for you.</p>
<p>Then turn the exponent to 1.08. The line gets a little steeper and lies on the dots better.</p>
{table(['Rank r', 'Word', 'Frequency f', 'f × r'], [
    ['1', 'the', '69,971', '69,971'], ['2', 'of', '36,412', '72,824'], ['3', 'and', '28,853', '86,559'], ['10', 'he', '9,548', '95,480'],
    ['50', 'no', '2,139', '106,950'], ['150', 'three', '610', '91,500'], ['1,000', 'eight', '104', '104,000'], ['10,000', 'incredibly', '7', '70,000']])}
<p>Go down the last column. It isn&rsquo;t exactly the same number every time. It goes up from 70,000 to about 107,000 and down again. But look at the first column at the same time. The place has become ten thousand times as large. If something stays roughly the same while something else becomes ten thousand times as large, you may call it a law.</p>
<h3>Why a straight line</h3>
{steps('Proof: a power law is a straight line on a log log plot', [
    'Start from the general power law f = k · r<sup>−a</sup>. Zipf is the case a = 1.',
    'Take logarithms of both sides: log f = log k + log r<sup>−a</sup>.',
    'The power comes down: log f = log k − a · log r.',
    'Write Y = log f and X = log r. Then Y = log k − a X, a straight line with slope −a.',
    eq('Zipf predicts slope −1. Brown gives about −1.08 for ranks 10 to 10,000.')])}
<p>This sounds like mathematics for its own sake, but there is a very simple thought behind it. Taking the logarithm means: don&rsquo;t count the distance, count how many times you have multiplied by ten. From 1 to 10 is one step, from 10 to 100 as well, from 100 to 1,000 as well. If, for each tenfold in the place, the count is always divided by ten, then it goes one step to the right and one step down. Always. And if you always go one to the right and one down, you have drawn a straight line.</p>
<p>People have tried it out on all sorts of things. The sizes of the cities in a country. The number of visitors to websites. How many people have a certain surname. How often a book is borrowed from a library. In each case there are a few at the top that have nearly everything, and a long, long tail behind them. Whenever you see such a line, you know: here you mustn&rsquo;t talk about an average.</p>
<p>Turn this round and you have a tool. If you ever have data and want to know whether it is like money, draw it on such paper. If it becomes a straight line, the answer is yes.</p>
{note('The class question "should the 50th word occur three times as often as the 150th?" has answer yes: f₅₀ ÷ f₁₅₀ = 150 ÷ 50 = 3. On Brown the real ratio is 2,139 ÷ 610 = 3.51, a little steeper, as the slope of −1.08 suggests.', 'exam')}
''', kw=["Zipf's law", 'rank', 'frequency', 'power law', 'log log plot', 'Estoup', 'slope minus one', 'f times r'])

K.lesson('coverage', 'How much text do the top words cover?', f'''
<h3>What do you pack for the first trip</h3>
<p>You are going to a country whose language you can&rsquo;t speak. There are two hours left. Which words do you learn? The best answer is on Zipf&rsquo;s list. Start at the top. With the first ten you already recognise every fourth word in any text. With the first hundred nearly every second.</p>
<p>You can even work it out if you believe the law. You add up the shares of the words at the top and divide by the sum over all of them.</p>
{fxs(
    fx('Share of the top n words', 'share(<i>n</i>) = ' + frac('<i>H</i><sub><i>n</i></sub>', '<i>H</i><sub><i>V</i></sub>') + ', &nbsp; <i>H</i><sub><i>n</i></sub> = 1 + ' + frac('1', '2') + ' + ' + frac('1', '3') + ' + … + ' + frac('1', '<i>n</i>'), 'V is the vocabulary size. Total tokens are k H<sub>V</sub> and the top n words have k H<sub>n</sub> of them.', key=True),
    fx('Approximation', '<i>H</i><sub><i>n</i></sub> ≈ ln <i>n</i> + γ, &nbsp; γ ≈ 0.5772', 'γ is the Euler Mascheroni constant. The sum of 1/r grows like the area under 1/x.'))}
<p>The numbers with the H are called harmonic. They are only the sum of 1, a half, a third, a quarter and so on. It grows without ever stopping, but it becomes terribly slow. Up to 10 it is 2.9, up to 1,000 it is 7.5, up to 50,000 only 11.4.</p>
{steps('Coverage for a 50,000 word vocabulary', [
    eq('H<sub>50000</sub> ≈ ln 50,000 + 0.5772 = 10.820 + 0.577 = 11.397'),
    'Top 1 word: 1 ÷ 11.397 = 8.8% (Brown\'s "the" is 7.1%).',
    'Top 10: H<sub>10</sub> = 2.929, so 2.929 ÷ 11.397 = 25.7% (Brown: 24.8%).',
    'Top 100: H<sub>100</sub> = 5.187, so 45.5% (Brown: 48.5%).',
    'Top 1,000: H<sub>1000</sub> = 7.485, so 65.7% (Brown: 70.1%).',
    'About 100 words make up half of everything we write.'])}
<p>In brackets are the true values from Brown, and they are close to it. 24.8 instead of 25.7 percent. For a formula that knows nothing about English except how many words there are, this is astonishingly good. The sentence at the end is the one to remember: about a hundred words are half of everything that is written.</p>
{code('coverage')}
<p>But be careful with the conclusion. A hundred words give you half of all the words on a page. They don&rsquo;t give you half of the content. What you recognise is &ldquo;the&rdquo;, &ldquo;of&rdquo;, &ldquo;and&rdquo;. The word that says whether the bridge has collapsed or been opened isn&rsquo;t among them.</p>
<h3>Why it is like this</h3>
<p>The professor&rsquo;s answer is laziness, in a friendly sense. Whoever speaks would like to use the same few short words all the time. Whoever listens would prefer a separate, clear word for everything. The language that we have lies in between. What is needed often is kept short, because everything else would be a waste. In Brown the ten most common words have 2.4 letters on average. The ones beyond place 10,000 have more than 8.</p>
<p>You do the same. Whoever you phone every day has a short name in your phone. The plumber is saved as &ldquo;Plumber heating emergency old flat&rdquo;.</p>
{deep('Mandelbrot and Heaps', '<p>Benoit Mandelbrot (1953) proposed f = k ÷ (r + b)<sup>a</sup>. The shift b flattens the top few ranks and a near 1 controls the tail. With k = 100,000, a = 1 and b = 2.7, rank 1 gets about 27,000 instead of 100,000. Heaps\' law is the companion law for vocabulary growth: V ≈ K N<sup>β</sup> with β between about 0.4 and 0.6. The vocabulary never stops growing, which is why every language model meets unseen words and needs smoothing.</p>')}
<p>The second half of the box is important for later. If you read on and on, new words never stop coming. More and more slowly, but it never ends. This means that whatever you build, one day it will meet a word that it has never seen. That isn&rsquo;t an accident that you could prevent with more data. It is part of how language works.</p>
{scene('sizing the vocabulary of a phone keyboard', '<p>A keyboard app for Indian English must fit its word list on the phone. Zipf\'s law says a few thousand words cover most of what people type (on Brown the top 2,000 cover 77.5% and the top 3,000 cover 81.9%). The long tail of names and rare words is handled with subword pieces instead of storing every word ever seen.</p>')}
<p>There is a downside to it. Whoever builds a machine that is supposed to understand everything is quickly finished with the first four fifths. Then each further percent gets more expensive. For the last few you need more text than for everything before. So when somebody tells you that their program is &ldquo;already at 90 percent&rdquo;, don&rsquo;t ask what is still missing. Ask how rare it is.</p>
<p>The keyboard on your phone is built on exactly this knowledge. A few thousand words cover four fifths of what people type. So these are in it as a whole. For the rest there are the bricks from chapter 2.1. Without Zipf nobody would have dared to begin with so few.</p>
''', kw=['coverage', 'harmonic number', 'Euler Mascheroni', 'least effort', 'law of abbreviation', 'Mandelbrot', "Heaps' law", 'vocabulary growth'])

K.lesson('monkey', 'The Zipf mystery: monkey typing', f'''
<h3>Three hundred monkeys at the typewriter</h3>
<p>Put a monkey in front of a keyboard. It has 26 letters and a space bar and hits them as it pleases. Whatever comes to stand between two spaces is called a word. &ldquo;xq&rdquo;, &ldquo;a&rdquo;, &ldquo;ppfz&rdquo;. It means nothing at all. Now you count these words, sort them and draw the curve.</p>
<p>What do you expect? A mess, of course. There is no thought behind it, no laziness, no listener.</p>
<p>The students who tried it out got a curve that looks amazingly like Zipf. This was the moment when it went quiet in the lecture hall.</p>
{viz('monkey')}
<p>Let it type. With four letters you can see steps, because all the words of the same length are about equally common. Then take 26 letters. Then only two. The curve becomes steeper and the steps larger. Then change the seed, that is, take a different monkey. It types something quite different, and the slope is the same.</p>
<p>So it can&rsquo;t be due to the monkey. It is due to counting. Short words need only a few hits, so each single one occurs often. But there are only a few of them, 26 with one letter. Long words are hard to hit, but there are an incredible number of them. The two together give the straight line.</p>
{steps('Proof: random typing gives a power law', [
    'Each letter has probability (1 − s) ÷ M and the space has probability s. A word of length L is L letters then a space, so P(word) = ((1 − s)/M)<sup>L</sup> · s.',
    'Every word of length L has the same probability, and each extra letter divides it by M/(1 − s).',
    'There are M<sup>L</sup> words of length L. They sit at ranks of about c · M<sup>L</sup>, so L ≈ ln(r/c) ÷ ln M.',
    'Put this L into P(word): f ∝ ((1 − s)/M)<sup>ln r / ln M</sup> = r<sup>ln((1 − s)/M) / ln M</sup>.',
    eq('f ∝ r<sup>−α</sup>, &nbsp; α = 1 − ln(1 − s) ÷ ln M'),
    'For 27 equally likely keys: α = ln 27 ÷ ln 26 = 1.0116, practically Zipf\'s exponent of 1.'])}
<p>If the steps are too much for you, hold on to the second and the third. With each additional letter a word becomes 27 times rarer, and there are 26 times as many of them. 27 and 26 are nearly the same. This is why the exponent is nearly 1. The logarithms at the end only put this into a formula.</p>
{fxs(fx('Random typing exponent', 'α = 1 − ' + frac('ln(1 − <i>s</i>)', 'ln <i>M</i>'), 'M letters, space probability s. As M grows α tends to 1 for any fixed s.', key=True))}
{code('alpha')}
<p>26 letters and all the keys the same: 1.0116. Zipf says 1. You could hardly hope for more from a monkey. With only two letters it is 1.585, and that is no longer like a language.</p>
<h3>What follows from this and what doesn&rsquo;t</h3>
<p>In science this happens again and again. Somebody finds a beautiful pattern and thinks that something deep must be behind it. Then somebody else comes along with a monkey, or with a die, and shows that it would have come out in any case. This isn&rsquo;t mean. It is the most important test that there is. Before you explain a pattern, look at whether chance can make it as well.</p>
<p>At first it is a disappointment. If a monkey can do it, the law isn&rsquo;t proof that there is any meaning in a text. If somebody finds an unknown script with a Zipf curve, it doesn&rsquo;t mean that it is a language.</p>
<p>But look more closely. The curve of the monkey has steps, the one of real texts is smooth. And above all, with the monkey you can&rsquo;t guess the next letter, however long you have been watching. With people you can. After &ldquo;th&rdquo; there is usually an &ldquo;e&rdquo;. This predictability is what the monkey doesn&rsquo;t have, and in the next chapter it is given a number.</p>
<h3>And what about pairs</h3>
<p>Somebody asked whether this also holds for pairs of words. In Brown &ldquo;of the&rdquo; is at the top with 9,771, then &ldquo;in the&rdquo;, &ldquo;to the&rdquo;, &ldquo;on the&rdquo;, &ldquo;and the&rdquo;. All of them glue. The curve is nearly straight again, but flatter, with 0.76 instead of 1. There are simply so many more possible pairs over which the strokes are spread.</p>
{ladder(
    '<p>Count every word in a book and sort them. The top word appears about twice as often as the second and three times as often as the third. A few words fill most of the pages.</p>',
    '<p>Zipf\'s law f = k/r is a power law, a straight line of slope −1 on log log axes. The top n words cover H<sub>n</sub>/H<sub>V</sub> of the text. Least effort explains why frequent words are short.</p>',
    '<p>Zipf Mandelbrot f = k/(r + b)<sup>a</sup> fits the head better. Random typing gives α = 1 − ln(1 − s)/ln M, so the exponent alone cannot separate language from noise. Heaps\' law V ≈ KN<sup>β</sup> drives the need for smoothing and subword vocabularies.</p>',
    '<p>Research asks which mechanism produces Zipf in real language: least effort optimisation (Ferrer i Cancho and Solé, 2003), preferential attachment, or sampling artefacts. Piantadosi (2014) reviews the evidence across languages, where exponents vary between about 0.8 and 1.2, and argues that the law constrains but does not explain the lexicon.</p>')}
<h3>A second example: the postwoman of Twll Du</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village in the hills of Snowdonia in Wales, Nerys delivers the post. After her first year she complains to Gethin, who sorts it at the depot. &ldquo;Half of my letters are for four houses,&rdquo; she says. &ldquo;The hotel, the doctor, the school and the estate agent. And then there are ninety farms, and each one gets a card at Christmas.&rdquo;</p>
<p>Gethin finds this exaggerated. So they count for a month. The hotel gets 210 items. The doctor 108. The school 71. The estate agent 50. Then it goes down gently, 44, 35, 30. And at the bottom there is a long, long row of ones.</p>
<p>&ldquo;The hotel twice as much as the doctor,&rdquo; says Gethin. &ldquo;And three times as much as the school.&rdquo; He writes the place next to each number and multiplies. 210, 216, 213, 200, 220, 210, 210. They look at each other. &ldquo;That&rsquo;s not possible,&rdquo; says Nerys. &ldquo;Did you agree on it with them?&rdquo;</p>
<p>They think about what they can do with it. Nerys had wanted a fixed compartment in the van for each address. There are 94 addresses, and the van has room for twelve compartments. &ldquo;Take the first eleven,&rdquo; says Gethin, &ldquo;and one for everybody else.&rdquo; She tries it. With eleven compartments she has more than half of the post under control. The twelfth is called &ldquo;Hills&rdquo;.</p>
<p>In December something happens that annoys her. A letter arrives for a name that isn&rsquo;t on her list. An old chapel that somebody has turned into a flat. &ldquo;I had them all,&rdquo; she says. &ldquo;You&rsquo;ve got the ones up to now,&rdquo; says Gethin. In January there are two more.</p>
<p>So the twelfth compartment stays, even when it is empty. &ldquo;You don&rsquo;t need it for the letters that are in it,&rdquo; she explains to the new colleague in spring. &ldquo;You need it for the one that&rsquo;s going to come.&rdquo;</p>
<h3>A wrong belief: rare things can be left out</h3>
<p>It is tempting. The top 3,000 words cover 82 percent. So you leave the rest out and are nearly finished. But look at what the rest is. The name of the medicine. The town where the accident happened. &ldquo;Not guilty&rdquo; is common, but &ldquo;arson&rdquo; isn&rsquo;t. What a sentence is about is nearly always at the bottom of the list. Whoever cuts off the long tail has kept the glue and thrown away the parts. That is why so much of this course is about dealing with rare words, and not with frequent ones.</p>
<h3>What you should take with you</h3>
<p>Words are spread like money and not like height. The second place has half, the third a third, and place times count stays about the same. On paper with steps of ten this is a straight line. A hundred words are half of every text, and they say almost nothing. Behind it there is a compromise between the one who speaks and the one who listens. But a monkey manages it as well, so the curve alone proves nothing about meaning. And new words never stop coming.</p>
<p>Something for today: look at the sent messages on your phone and count how many go to each person. Write the place next to the number and multiply. Zipf is probably sitting there already.</p>
''', kw=['Zipf mystery', 'monkey typing', 'random text', 'Miller', 'Li', 'exponent', 'staircase', 'bigram Zipf'])

# ---------------------------------------------------------------- quiz
K.quiz('e', "Zipf's law says frequency is", ['Proportional to rank', 'Proportional to one over rank', 'The same for every word', 'Normally distributed'], 1,
       'Rank 2 has half the count of rank 1.', 'f = k/r, so f × r stays roughly constant.')
K.quiz('e', 'The most frequent word gets which rank?', ['0', '1', 'The largest number', 'It depends on the length'], 1,
       'Like the top student in a class.', 'Rank 1 is the top. Higher rank numbers mean lower frequency.')
K.quiz('e', 'Should the 50th most common word occur three times as often as the 150th?', ['No, the same', 'Yes, three times', 'No, one third as often', 'Nine times'], 1,
       'Use f_a / f_b = b / a.', '150 / 50 = 3. On Brown the real ratio is 3.51.')
K.quiz('e', 'Which group of words is short, frequent and a closed class?', ['Content words', 'Function words', 'Proper nouns', 'Rare words'], 1,
       'the, of, and, to.', 'Function words glue sentences together and new ones almost never appear.')
K.quiz('m', "On a log log plot, Zipf's law looks like", ['A bell curve', 'A straight line with slope −1', 'A horizontal line', 'A parabola'], 1,
       'log f = log k − log r.', 'Taking logs turns the power law into a straight line with slope −a, and a = 1.')
K.quiz('m', 'Which principle did the lecture use to explain why frequent words are short?', ['Central limit theorem', 'Principle of least effort', 'Occam\'s razor', 'Markov property'], 1,
       'Speakers want to save energy.', 'Frequent words should cost little effort, balanced against the listener\'s need to understand.')
K.quiz('m', 'Random monkey typing produces', ['No pattern at all', 'A Zipf like power law with a staircase shape', 'A perfect bell curve', 'Exactly the curve of English'], 1,
       'Words of the same length tie.', 'Counting alone gives a power law, but all words of one length share a probability, so the curve has steps.')
K.quiz('m', 'Compared with single words, the Brown bigram rank frequency line is', ['Steeper', 'Flatter (slope about −0.76)', 'Not a line', 'Identical'], 1,
       'There are many more possible pairs.', 'Counts spread over more types, so the slope is gentler.')
K.quiz('h', 'Under exact Zipf with V = 50,000, about what share of tokens do the top 100 words cover?', ['5%', '25%', '45%', '90%'], 2,
       'H₁₀₀ ÷ H₅₀₀₀₀.', '5.187 ÷ 11.397 ≈ 45.5%. Brown gives 48.5%.')
K.quiz('h', "What does the Mandelbrot shift b in f = k/(r + b)^a change?", ['The tail slope', 'The flat top of the curve at the first few ranks', 'The corpus size', 'Nothing'], 1,
       'Look at rank 1.', 'Adding b to small ranks changes them a lot and large ranks hardly at all, so the head flattens.')
K.quiz('x', 'Why can Zipf\'s law alone not prove that a text is human language?', ['It never holds for language', 'Random typing also gives a power law with exponent near 1', 'It needs a grammar', 'It only works for English'], 1,
       'Think of the monkey.', 'Combinatorics alone produces α = 1 − ln(1 − s)/ln M near 1. Predictability is what separates language from noise.')
K.quiz('x', "Heaps' law V ≈ K N^β with β ≈ 0.5 implies that", ['The vocabulary stops growing', 'Quadrupling the text roughly doubles the vocabulary, so new words never stop appearing', 'Every word is seen twice', 'The type token ratio rises'], 1,
       '4^0.5 = 2.', 'V keeps growing, so any model must handle unseen words.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Under exact Zipf the top word occurs 60,000 times. How often does the word of rank 3 occur?', '20000', 'f = k / r with k = 60,000.',
       ['Zipf: f = k ÷ r.', 'At rank 1, f₁ = k ÷ 1, so k = 60,000.', eq('f₃ = 60,000 ÷ 3 = 20,000')], check=20000)
K.calc('e', 'With k = 60,000, which rank has frequency 1,000?', '60', 'Solve k / r = 1,000.',
       ['Zipf: f = k ÷ r with k = 60,000.', 'Set 60,000 ÷ r = 1,000.', eq('r = 60,000 ÷ 1,000 = 60')], check=60)
K.calc('e', 'Three dice are rolled. How many of the 216 outcomes give a sum of 3?', '1', 'Only one triple works.',
       ['Each die shows at least 1, so the smallest sum is 3.', 'The only way to reach it is 1 + 1 + 1.', eq('1 outcome, so P = 1/216 ≈ 0.005')], check=1)
K.calc('m', 'Brown: "the" 69,971 and "of" 36,412. What is the ratio, to two decimals?', '1.92', 'Divide.',
       ['Zipf predicts f₁/f₂ = 2.', eq('69,971 ÷ 36,412 ≈ 1.92'), 'Close to the predicted 2.'], check=69971 / 36412, tol=0.005)
K.calc('m', 'Brown: rank 50 "no" has 2,139 and rank 150 "three" has 610. What is the ratio, to two decimals?', '3.51', 'Divide the counts.',
       ['Zipf predicts 150 ÷ 50 = 3.', eq('2,139 ÷ 610 ≈ 3.51'), 'A little above 3 because the real slope is about −1.08.'], check=2139 / 610, tol=0.005)
K.calc('m', 'What is the harmonic number H₁₀ to three decimals?', '2.929', 'Add 1/1 to 1/10.',
       ['1 + 0.5 + 0.333 + 0.25 + 0.2 = 2.283.', '1/6 + 1/7 + 1/8 + 1/9 + 1/10 = 0.646.', eq('H₁₀ = 2.283 + 0.646 ≈ 2.929')], check=sum(1 / r for r in range(1, 11)), tol=0.0005)
K.calc('m', 'Under exact Zipf with V = 50,000, what percentage of tokens do the top 10 words cover? One decimal.', '25.7', 'H₁₀ ÷ H₅₀₀₀₀.',
       ['H₁₀ = 2.929.', 'H₅₀₀₀₀ ≈ ln 50,000 + 0.5772 = 11.397.', eq('2.929 ÷ 11.397 ≈ 25.7%')], check=100 * 2.9289682539682538 / 11.397, tol=0.05)
K.calc('h', 'A power law has f = 100,000 at rank 1 and f = 1,000 at rank 100. What is the slope on log log axes?', '-1', 'Rise over run in log units.',
       ['Δ log f = log 1,000 − log 100,000 = 3 − 5 = −2.', 'Δ log r = log 100 − log 1 = 2 − 0 = 2.', eq('slope = −2 ÷ 2 = −1')], check=-1)
K.calc('h', 'Random typing with M = 4 letters and space probability s = 0.2. What is the Zipf exponent α? Four decimals.', '1.1610', 'α = 1 − ln(1 − s)/ln M.',
       ['ln(1 − 0.2) = ln 0.8 = −0.2231.', 'ln 4 = 1.3863.', eq('α = 1 + 0.2231 ÷ 1.3863 ≈ 1.1610')], check=1.160964047443681, tol=0.00005)
K.calc('h', 'With Mandelbrot k = 100,000, a = 1 and b = 2.7, what is the frequency of rank 1, to the nearest whole number?', '27027', 'f = k / (r + b)^a.',
       ['r + b = 1 + 2.7 = 3.7.', eq('f = 100,000 ÷ 3.7 ≈ 27,027'), 'Plain Zipf would give 100,000, so the head is flattened.'], check=100000 / 3.7, tol=0.5)
K.calc('x', "Heaps' law with K = 30 and β = 0.5. A corpus grows from 1 million to 4 million tokens. How many new types appear?", '30000', 'Compute V for both sizes.',
       ['V(10⁶) = 30 × 1,000 = 30,000.', 'V(4 × 10⁶) = 30 × 2,000 = 60,000.', eq('60,000 − 30,000 = 30,000 new types')], check=30000)

# ---------------------------------------------------------------- assignments
K.assign('zipfpred', 'e', 'Predict with Zipf',
         '<p>Write <code>predict(k, ranks)</code> that returns the list of Zipf frequencies k / r for each rank, rounded to the nearest whole number.</p>',
         '''
def predict(k, ranks):
    # your code here
    pass
''', [('predict(60000, [1, 2, 3, 10])', [60000, 30000, 20000, 6000]), ('predict(69971, [50, 150])', [1399, 466]), ('predict(10, [])', [])],
         '''
def predict(k, ranks):
    return [round(k / r) for r in ranks]
''', 'One division per rank.', '<p>Compare 1,399 and 466 with the real Brown counts 2,139 and 610: the real tail is a little heavier at these ranks.</p>')
K.assign('rankfr', 'm', 'Rank and f × r',
         '<p>Write <code>rank_table(text, n)</code>. Lower case the text, split on spaces, count words and return the top n as <code>[rank, word, count, count × rank]</code>, most frequent first, ties in order of first appearance.</p>',
         '''
def rank_table(text, n):
    # your code here
    pass
''', [("rank_table('the cat the dog the cat', 2)", [[1, 'the', 3, 3], [2, 'cat', 2, 4]]), ("rank_table('A a b', 5)", [[1, 'a', 2, 2], [2, 'b', 1, 2]]), ("rank_table('', 3)", [])],
         '''
def rank_table(text, n):
    counts = {}
    for w in text.lower().split():
        counts[w] = counts.get(w, 0) + 1
    order = sorted(counts.items(), key=lambda kv: -kv[1])[:n]
    return [[i + 1, w, c, c * (i + 1)] for i, (w, c) in enumerate(order)]
''', 'sorted is stable, so ties keep first appearance order.', '<p>This is the table Zipf\'s students built by hand, and the one in the Brown check.</p>')
K.assign('share', 'h', 'Coverage of the top words',
         '<p>Write <code>share(n, V)</code> that returns the percentage of tokens covered by the top n words under exact Zipf with vocabulary V, using exact harmonic sums, rounded to 1 decimal.</p>',
         '''
def share(n, V):
    # your code here
    pass
''', [('share(1, 50000)', 8.8), ('share(10, 50000)', 25.7), ('share(100, 50000)', 45.5), ('share(4, 4)', 100.0)],
         '''
def share(n, V):
    Hn = sum(1 / r for r in range(1, n + 1))
    HV = sum(1 / r for r in range(1, V + 1))
    return round(100 * Hn / HV, 1)
''', 'Both sums are 1 + 1/2 + ... up to n and up to V.', '<p>The exact sum H₅₀₀₀₀ = 11.397 agrees with ln 50,000 + γ to five decimals.</p>')
K.assign('monkeyalpha', 'm', 'The monkey exponent',
         '<p>Write <code>alpha(M, s)</code> that returns 1 − ln(1 − s) ÷ ln M rounded to 4 decimals.</p>',
         '''
import math

def alpha(M, s):
    # your code here
    pass
''', [('alpha(26, 1/27)', 1.0116), ('alpha(4, 0.2)', 1.161), ('alpha(2, 1/3)', 1.585)],
         '''
import math

def alpha(M, s):
    return round(1 - math.log(1 - s) / math.log(M), 4)
''', 'math.log is the natural logarithm.', '<p>As M grows, ln(1 − s)/ln M shrinks and α approaches 1 whatever s is.</p>')

K.must("Zipf's law", 'f = k/r, f × r ≈ constant, slope −1 on log log axes. f_a/f_b = b/a, so the 50th word is 3 times the 150th.')
K.must('Brown check', 'the 69,971, of 36,412 (ratio 1.92). f × r stays between about 70,000 and 107,000. Real slope about −1.08.')
K.must('Coverage', 'Top n share = H_n/H_V, H_n ≈ ln n + 0.5772. V = 50,000: top 10 = 25.7%, top 100 = 45.5%.')
K.must('Least effort', 'Frequent words are short (law of abbreviation). Language balances speaker effort and listener robustness.')
K.must('Monkey typing', 'Random keys give a power law with α = 1 − ln(1 − s)/ln M (1.0116 for 27 keys) but no predictability.')

T = K.topic(
    slug='zipfs-law', topic='zipf', step=(3, 'Information and surprise', 'nlp-info', 'Measure how predictable language is with Zipf\'s law, entropy, mutual information and the noisy channel.', 'College and masters'),
    title="Zipf's law and the shape of vocabulary", short="Zipf's law", badge='3.1', minutes=40,
    lead='See why a handful of words fill most of every page, test Zipf\'s law on real Brown counts, work out how much text the top words cover, and find out why a typing monkey obeys the same law.',
    desc="Word frequencies against the normal curve, Zipf's law and the f × r check on Brown, the log log proof, the ratio rule, coverage with harmonic numbers, least effort and the law of abbreviation, Mandelbrot and Heaps, and the monkey typing proof.",
    summary="Zipf's law f = k/r, the Brown check, coverage by harmonic numbers, least effort, Mandelbrot and Heaps, and why random typing is also Zipfian.",
    keywords=["Zipf's law", 'rank frequency', 'power law', 'harmonic number', 'least effort', 'monkey typing', "Heaps' law", 'Mandelbrot'],
    recap='<p>Word frequencies are not bell shaped. They fall like one over rank, so about a hundred words make up half of all text and most words are rare. That long tail is why models need smoothing and subword pieces.</p>')
