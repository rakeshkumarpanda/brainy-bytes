# NLP section, chapter 4.2: attention in encoder-decoder models. Source: FoVL lecture 3 slides 86 to 91 (encoder-decoder
# with attention from Bahdanau et al. 2015 "Neural Machine Translation by Jointly Learning to Align and Translate", the
# dynamic context of each decoder state, attention in equations from SLP3, the dot-product problem with encoder states
# [2, 0], [-1, 2], [1, -1], [0, 1] and decoder state [1, -2], attention for translation and the summarisation model of
# Rush et al. 2015) and CS224n lecture 7 for the variants.
from cvkit import Kit, fx, fxs, frac, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('dotattn', r'''
# The lecture problem: dot-product attention over four encoder states
import math
H = [[2, 0], [-1, 2], [1, -1], [0, 1]]     # encoder hidden states h_1 ... h_4
s = [1, -2]                                # decoder hidden state s_t
e = [h[0] * s[0] + h[1] * s[1] for h in H]
ex = [math.exp(v) for v in e]
Z = sum(ex)
a = [v / Z for v in ex]
c = [sum(a[i] * H[i][k] for i in range(4)) for k in range(2)]
print("scores e =", e)
print("exp =", [round(v, 4) for v in ex], " sum =", round(Z, 4))
print("weights alpha =", [round(v, 4) for v in a])
print("context a_t =", [round(v, 4) for v in c])
''')

K.code('variants', r'''
# Three ways to score one encoder state h against one decoder state s
import math
h, s = [1, 0], [0, 1]
dot = h[0] * s[0] + h[1] * s[1]
W = [[1, 0], [0, 2]]
Wh = [W[0][0] * h[0] + W[0][1] * h[1], W[1][0] * h[0] + W[1][1] * h[1]]
mult = s[0] * Wh[0] + s[1] * Wh[1]
v = [1, 1]
add = sum(v[k] * math.tanh(h[k] + s[k]) for k in range(2))   # W1 = W2 = I for the example
print("dot product s.h =", dot)
print("multiplicative s.W h =", mult)
print("additive v.tanh(W1 h + W2 s) =", round(add, 4))
''')

K.lesson('idea', 'The idea of attention', f'''
<h3>The cook with the recipe on the counter</h3>
<p>There are two ways of cooking from a book. In the first you read the recipe once from beginning to end, close the book, put it on the shelf and start. After the third step you ask yourself: was it two spoons or three? In the second way the book lies open next to the stove. You are about to put in the salt, so you look at the line with the salt. A minute later it is about the oven, and your eyes jump to the line with the temperature.</p>
<p>You never read the whole page again. You look at the part that you need at this moment. That is attention.</p>
<p>The machine from the last chapter had to close the book. Everything that it had read had to fit in one row of numbers. In 2014 Dzmitry Bahdanau, Kyunghyun Cho and Yoshua Bengio left the book open. For each word that it writes, the machine may look at all the places in the source sentence and decide which of them matter just now.</p>
{viz('seq2seq', attn=True)}
<p>Press Play and look at the second half. From each English word lines run to all the French ones. Some are thick and some hardly visible. And with the next word everything is different. Then untick attention and let it run again. Now everything goes through one single point. You see the difference immediately.</p>
{steps('Translating "il a m’ entarté" with attention', [
    'The encoder produces one state for each source word: il, a, m’, entarté.',
    'To write "he", the decoder state compares itself with all four. The scores are highest for "il", so most attention goes there.',
    'The weighted mix of encoder states (the context) is joined with the decoder state to predict "he".',
    'For "hit" and "pie" the attention moves to "entarté", the word that means "hit with a pie". One source word can feed several target words.'])}
<p>The last step is worth a second look. &ldquo;Entarté&rdquo; is one word in French. In English you need &ldquo;hit&rdquo;, &ldquo;with&rdquo;, &ldquo;a&rdquo; and &ldquo;pie&rdquo; for it. So four English words look at the same French one. Attention doesn&rsquo;t mean that each word has one partner. It is a glance and not a wedding.</p>
{table(['', 'Without attention', 'With attention'], [['what the decoder sees of the source', 'one vector, the last encoder state', 'a fresh weighted mix of all encoder states at every step'], ['long sentences', 'quality drops', 'quality stays high'], ['alignment', 'hidden', 'visible in the attention weights']])}
<p>You do the same with your eyes the whole time. Look out of the window. You think that you see everything clearly, but really only a spot about as large as your thumbnail at arm&rsquo;s length is sharp. Your eyes jump there and back three times a second, each time to where something is that you need at the moment. The rest is a blur that your head fills in. You don&rsquo;t notice any of this. And you wouldn&rsquo;t call it a weakness either. Somebody who had to look at everything equally closely would never get across the road.</p>
<p>In the last line there is something that nobody had planned. If you write down where the machine looked for each word, you get a picture of which word belongs to which. Nobody had told it. It is a present.</p>
{scene('a human translator with the source open', '<p>A professional translator does not read a long paragraph once, close the book and write the translation from memory. They keep the source open and look back at the relevant phrase for every sentence they write. Attention gives the decoder the same open book.</p>')}
''', kw=['attention', 'dynamic context', 'alignment', 'Bahdanau'])

K.lesson('equations', 'Attention in equations', f'''
<h3>Three small steps</h3>
<p>Imagine that you are standing at a counter in a library, and you have a question on a slip of paper. In front of you four people are sitting, each with a sign that says what they know about. You compare your slip with each of the signs. &ldquo;Goes very well.&rdquo; &ldquo;Hardly.&rdquo; &ldquo;Not at all.&rdquo; &ldquo;A little.&rdquo; That is the first step.</p>
<p>Then you divide your hour. The one who fits very well gets forty minutes, the one who fits a little gets fifteen, the others only a few. Together it always comes to one hour. That is the second step.</p>
<p>And then you listen to each for as long as they have been given and make up one answer from everything. That is the third.</p>
{fxs(fx('1. Scores', 'e<sup>t</sup> = [s<sub>t</sub><sup>T</sup>h<sub>1</sub>, ..., s<sub>t</sub><sup>T</sup>h<sub>N</sub>] ∈ ℝ<sup>N</sup>', 'One dot product per source position.', key=True),
     fx('2. Attention distribution', 'α<sup>t</sup> = softmax(e<sup>t</sup>) ∈ ℝ<sup>N</sup>', 'Non-negative weights that add to 1.', key=True),
     fx('3. Attention output (context)', 'a<sub>t</sub> = ∑<sub>i=1</sub><sup>N</sup> α<sub>i</sub><sup>t</sup> h<sub>i</sub> ∈ ℝ<sup>d</sup>', 'A weighted average of the encoder states.', key=True),
     fx('4. Use it', 'ŷ<sub>t</sub> = softmax(W<sub>o</sub>[a<sub>t</sub>, s<sub>t</sub>])', 'Concatenate the context with the decoder state and continue as before.'))}
<p>Now the formulas are no longer a surprise. Your slip is the state of the decoder, s. The signs are the states of the encoder, h. Comparing is done with the dot product, that is multiplying place by place and adding up. You know this from chapter 2.1: large if both point in the same direction, 0 if they have nothing to do with each other, negative if they point in opposite directions. Dividing up the hour is the softmax. And the mixing is a weighted average.</p>
<p>In the fourth line it says what happens with the answer. It is put next to the slip, and from both together the next word is guessed.</p>
{viz('attention', dec='-1 2')}
<p>In this animation the slip is set to (−1, 2). Go through the steps and look at who gets the most. It is the second, because it points in exactly the same direction. Now change the slip to something else, and somebody else comes to the front. The four people haven&rsquo;t changed. Only the question has.</p>
{note('The weights depend on the decoder state, so they change at every output step. That is what makes the context dynamic. A common exam slip is to compute one set of weights for the whole sentence.', 'warn')}
<p>Notice also what isn&rsquo;t in these formulas: any knob. The whole looking consists of comparing, dividing up and mixing. Nobody has to learn how that works. What is learned are the signs and the slips. During training the encoder finds out what it has to write on its signs so that they are found, and the decoder finds out how to ask. Both adjust to each other, as with two people who have been working together for a long time and only need to say half a word.</p>
<p>That is what this box is about. The hour is divided anew for every single word. If somebody divides it once and then uses it for the whole sentence, they have closed the book again and only taken a slightly better photograph of it.</p>
{deep('attention as soft dictionary lookup', '<p>A dictionary returns the value whose key matches the query exactly. Attention compares the query s<sub>t</sub> with every key h<sub>i</sub>, turns the similarities into weights with softmax, and returns a weighted average of the values. In the general form keys and values can differ: output = ∑ softmax(q·k<sub>i</sub>) v<sub>i</sub>. Transformers use exactly this with learned projections for q, k and v.</p>')}
<p>This is worth reading even if you don&rsquo;t go into it any further. In a normal dictionary you look for &ldquo;dog&rdquo; and either find it or you don&rsquo;t. Here you look for something like &ldquo;dog&rdquo; and get a mixture: a lot of the entry for &ldquo;dog&rdquo;, a bit of &ldquo;wolf&rdquo;, a trace of &ldquo;cat&rdquo;. A dictionary that never says &ldquo;not found&rdquo;. There are three words for this that you will meet everywhere: the query is your slip, the key is the sign, and the value is what the person tells you. In our case sign and answer are the same. In the Transformer they are separate.</p>
''', kw=['scores', 'softmax weights', 'context vector', 'concatenation', 'query key value'])

K.lesson('problem', 'The lecture problem, fully worked', f'''
<h3>Let&rsquo;s do it with a pencil</h3>
<p>This exercise was in the lecture, and in one form or another it turns up in many exams. Four people, each with two numbers on their sign. One slip with two numbers. You need a calculator for the e, everything else you can do in your head.</p>
{steps('Step by step', [
    'Scores, s·h<sub>i</sub>: 1×2 + (−2)×0 = 2, then 1×(−1) + (−2)×2 = −5, then 1×1 + (−2)×(−1) = 3, then 1×0 + (−2)×1 = −2.',
    'Exponentials: e<sup>2</sup> = 7.3891, e<sup>−5</sup> = 0.0067, e<sup>3</sup> = 20.0855, e<sup>−2</sup> = 0.1353. Sum = 27.6167.',
    eq('α = (0.2676, 0.0002, 0.7273, 0.0049)'),
    'First component: 0.2676 × 2 + 0.0002 × (−1) + 0.7273 × 1 + 0.0049 × 0 = 1.2622.',
    'Second component: 0.2676 × 0 + 0.0002 × 2 + 0.7273 × (−1) + 0.0049 × 1 = −0.7219.',
    eq('a<sub>t</sub> ≈ [1.262, −0.722]')])}
<p>Slowly, one after the other. The slip is (1, −2). The first sign is (2, 0). 1 times 2 plus −2 times 0 makes 2. The second (−1, 2): −1 minus 4 makes −5. That one is pointing nearly in the opposite direction. The third (1, −1): 1 plus 2 makes 3. Watch the signs here, minus times minus is plus. The fourth (0, 1): −2.</p>
<p>So 2, −5, 3, −2. Before you go on, guess: who gets the most? The third. And the second practically nothing.</p>
<p>Now e to the power of each. 7.39, 0.007, 20.1, 0.14. The sum is 27.6. You divide each by the sum, and you have the shares: 27 percent, nothing, 73 percent, half a percent. Notice how strict e is. Between 2 and 3 there is only one point. But the third gets nearly three times as much as the first.</p>
<p>Then comes the mixing. For the first number, take the first numbers of all the signs, each times its share. For the second number likewise. Out comes (1.262, −0.722).</p>
{code('dotattn')}
<p>The program does the same in four lines. Compare your intermediate results with those in the output. If something doesn&rsquo;t match, you can see at which step it went wrong.</p>
{table(['h<sub>i</sub>', 'score', 'weight', 'reading'], [['[2, 0]', '2', '0.2676', 'second most relevant'], ['[−1, 2]', '−5', '0.0002', 'points away from s, ignored'], ['[1, −1]', '3', '0.7273', 'most aligned with s, dominates'], ['[0, 1]', '−2', '0.0049', 'almost ignored']])}
<p>A tip for the calculation with e: you can subtract the same number from all the scores first, and the shares don&rsquo;t change. Take away the largest, 3. Then you have −1, −8, 0 and −5. e to the power of 0 is 1, e to the power of −1 is 0.3679, and the other two are practically nothing. The sum is 1.375. 1 divided by 1.375 is 0.727. The same result, and you hardly needed the calculator. Real programs do precisely this, because otherwise e to the power of 800 would be too large for the computer.</p>
<p>Is the result plausible? You can check it without calculating. It must lie somewhere between the signs, and closest to the ones with the largest shares. (1.262, −0.722) is between (2, 0) and (1, −1), and closer to the second of these. That fits.</p>
{viz('attention')}
<p>Now set the temperature to 5. Everybody gets nearly the same amount of time, and the result is close to the plain average. Then to 0.2. Nearly everything goes to the third, and the result is practically its sign. Between these two, &ldquo;a bit of everybody&rdquo; and &ldquo;only the best&rdquo;, lies everything that attention can do.</p>
{note('Show the scores, the softmax and the weighted sum as three separate lines. Keep 4 decimals in the weights, and check that they add to 1 (0.2676 + 0.0002 + 0.7273 + 0.0049 = 1.0000).', 'exam')}
''', kw=['dot-product attention', 'worked problem', 'context vector', '[1.262, -0.722]'])

K.lesson('variants', 'Ways to compute the scores', f'''
<h3>Four ways of comparing</h3>
<p>How do you find out whether two people go well together? You can compare their hobbies one by one. That is the dot product. But what if one has filled in their form in centimetres and the other in inches? Then you need somebody who converts. And if it is complicated, you ask an experienced matchmaker who looks at both and forms an opinion.</p>
{fxs(fx('Basic dot product', 'e<sub>i</sub> = s<sup>T</sup>h<sub>i</sub>', 'Needs d<sub>s</sub> = d<sub>h</sub>. No parameters.', key=True),
     fx('Multiplicative (bilinear, Luong)', 'e<sub>i</sub> = s<sup>T</sup>W h<sub>i</sub>, &nbsp; W ∈ ℝ<sup>d<sub>s</sub> × d<sub>h</sub></sup>', 'Works for different sizes. d<sub>s</sub> × d<sub>h</sub> parameters.', key=True),
     fx('Reduced rank multiplicative', 'e<sub>i</sub> = (Us)<sup>T</sup>(Vh<sub>i</sub>), &nbsp; U ∈ ℝ<sup>k × d<sub>s</sub></sup>, V ∈ ℝ<sup>k × d<sub>h</sub></sup>', 'k much smaller than d. The form transformers use.'),
     fx('Additive (Bahdanau)', 'e<sub>i</sub> = v<sup>T</sup> tanh(W<sub>1</sub>h<sub>i</sub> + W<sub>2</sub>s)', 'A small neural network scores each pair. d<sub>a</sub> is its hidden size.', key=True),
     fx('Scaled dot product', 'e<sub>i</sub> = ' + frac('s<sup>T</sup>h<sub>i</sub>', '√d'), 'Keeps scores from growing with d, so the softmax does not saturate.'))}
<p>The first is the simplest. It has no knobs at all. But both rows must be equally long, and it can only compare the first number with the first and the second with the second.</p>
<p>The second puts a table in between, the converter. Now the first number of the one may also be compared with the third of the other. The table is learned. And the lengths may be different.</p>
<p>The third is the thrifty version of it. A large table is expensive, so you use two narrow ones. Both are first translated into a small common language and only then compared. Remember this one. It is the one in the Transformer.</p>
<p>The fourth is the matchmaker: a tiny network with a bend. It was the first of all, from the paper in 2014.</p>
{code('variants')}
<p>The example shows a case in which the difference is noticeable. (1, 0) and (0, 1) are at a right angle to each other. The dot product says 0, nothing in common. The table in the middle says 0 as well, because this one only stretches and doesn&rsquo;t mix. The matchmaker says 1.52. They see something in this pair that the others can&rsquo;t see.</p>
<p>And then there is the fifth line, dividing by the root. Why? With rows of a thousand numbers a thousand products are added up, and the result gets large just because there are so many. Then the softmax sees scores such as 40 and 20, and everything goes to a single one. The message about mistakes no longer gets through to the others. If you divide by the root of the length, the scores stay in a reasonable range.</p>
{steps('Scaled scores on the lecture problem', [
    'd = 2, so divide the scores 2, −5, 3, −2 by √2 = 1.414.',
    'Scaled scores: 1.414, −3.536, 2.121, −1.414.',
    eq('α = (0.3232, 0.0023, 0.6554, 0.0191), context ≈ [1.300, −0.632]'),
    'The weights spread out a little because the scores are closer together.'])}
<p>With two numbers per row it makes little difference. The shares move together a bit, 32 and 66 instead of 27 and 73. With a thousand it is the difference between working and not working.</p>
{table(['Variant', 'Parameters (d<sub>h</sub> = 128, d<sub>s</sub> = 256, d<sub>a</sub> = 64)'], [['dot product', '0, and it cannot be used because the sizes differ'], ['multiplicative', '256 × 128 = 32,768'], ['additive', '64 × 128 + 64 × 256 + 64 = 24,640']])}
<p>So which one should you take? If both rows are equally long and you want it to be quick, take the scaled dot product. If the lengths differ, take the table. If you only have a little data and a small model, try the matchmaker. In the papers that compared them, the differences were small. What made the big difference was that somebody was looking at all, not how.</p>
<p>Work out the last two lines yourself. For the table, rows times columns. For the matchmaker two tables and one row at the end. With these sizes the matchmaker is even cheaper. But it is slower, because the dot product can be done for many pairs in one go, and graphics cards love that.</p>
''', kw=['dot product', 'multiplicative', 'bilinear', 'additive', 'scaled dot product'])

K.lesson('benefits', 'Why attention is so helpful', f'''
<h3>The present that nobody had ordered</h3>
<p>When attention came along, people were hoping for better translations of long sentences. They got them. But then they noticed one thing after another that they had received on top.</p>
{table(['Benefit', 'Why'], [['better translations', 'the decoder can focus on the relevant source words'], ['solves the bottleneck', 'the decoder reads the source directly instead of through one vector'], ['helps vanishing gradients', 'there is a shortcut from every decoder step to every source word'], ['interpretability', 'the attention weights show what the decoder was looking at'], ['alignment for free', 'the model learns which source word matches which target word without being told']])}
<p>The third line has to do with the last chapter but one. The message about a mistake no longer has to go through forty pairs of hands. From each English word there is now a direct line to each French one. The corridor has got forty doors to the outside.</p>
<p>Think back to the message through twenty people in chapter 3.3. The LSTM had put the letter in an envelope so that nothing got lost on the way. Attention does something else: it picks up the phone. The first and the fiftieth word are talking to each other directly. Whether there are five words in between or five hundred makes no difference to this call.</p>
<p>And the fourth line is about looking inside. With most networks you can&rsquo;t ask why they have done something. Here you can at least see where it was looking. One should be a bit careful with this. Where somebody is looking doesn&rsquo;t always tell you what they are thinking. But it is more than nothing.</p>
{steps('Soft alignment', [
    'Plot α<sup>t</sup> for every output step t as a row of a matrix: target words down, source words across.',
    'For English to French the matrix is close to the diagonal, because word order is similar.',
    '"European Economic Area" and "zone économique européenne" show a reversed block: the model learned the adjective order.',
    eq('No one supplied alignments, the network learned them from translation pairs only')])}
<p>This picture from the paper became famous. Down the side the French words, along the top the English. The brighter, the more attention. For most of it there is a bright line running diagonally, because the order is similar. Then come the three words &ldquo;European Economic Area&rdquo;, and there the line runs the wrong way round. In French the area comes first, then the economic, then the European. Nobody had taught the machine any grammar. It had looked it up, thousands of times, until it knew where to look.</p>
{ladder(
    '<p>When the model writes each translated word, it looks back at the source sentence and decides which words to pay attention to, like a person pointing at the words they are translating.</p>',
    '<p>Score each encoder state against the decoder state, softmax the scores, and take the weighted average as the context. Variants differ only in the score: dot, multiplicative, additive or scaled.</p>',
    '<p>Attention is a differentiable soft lookup: a query is compared with keys and returns a mix of values. Its cost is O(N) per decoder step, O(NT) for a translation, and it gives direct gradient paths between any two positions.</p>',
    '<p>Self-attention applies the same lookup within one sequence. Removing recurrence entirely and stacking multi-head self-attention gives the transformer (Vaswani et al. 2017), the basis of BERT, GPT and every current large language model.</p>')}
<p>The last step of this ladder leads out of this course and into today. In 2017 eight people asked: if attention is that good, what do we still need the notebook for? They left it out. Each word of a sentence may look directly at every other word of the same sentence. No corridor, no waiting. The paper was called &ldquo;Attention is all you need&rdquo;, and it is the reason why you can talk to machines today.</p>
<h3>A second example: the tour guide of Ronda</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ronda in Andalusia, Remedios shows groups through the old town. She has a cousin, Lisandro, who does the same tour in English. He doesn&rsquo;t know as much about history as she does, so she has recorded her tour for him. It is 40 minutes long.</p>
<p>In the first week he listens to it at home in the evening, and the next day he tells people what he can remember. The beginning is good, and the end as well. In the middle, at the Arab baths, he says something about &ldquo;water, a lot of water, and a donkey&rdquo;. A woman asks what the donkey was for. He doesn&rsquo;t know any more.</p>
<p>&ldquo;Take it with you,&rdquo; says Remedios. So he writes down the tour on eight cards, one for each place, and carries them with him. At each stop he spreads them out like playing cards and looks at them briefly. At the bridge he needs the card with the bridge, of course. But he also glances at the one with the bullring, because the same architect comes up there. And at the one with the baths, because of the river. The others he ignores.</p>
<p>After a few days Remedios comes along and watches him. &ldquo;You don&rsquo;t use the cards in order,&rdquo; she says. &ldquo;You don&rsquo;t walk in order either,&rdquo; he says. That is true. Because of the heat, she does the second half first in August.</p>
<p>Then she notices something else. At the viewpoint a child asks: &ldquo;Were there robbers here?&rdquo; There is no card called &ldquo;robbers&rdquo;. Lisandro looks at all eight. On the one with the mountains there is something about a hiding place. On the one with the inn, a sentence about a robbed mail coach. He makes a story out of the two, two thirds mountains, one third inn. The child is satisfied.</p>
<p>In the evening Remedios lays the cards on the table. Some of them are dirty and have bent corners. The one with the town hall is as good as new. &ldquo;You never look at that one.&rdquo; &ldquo;Nobody ever asks anything that would go with it,&rdquo; he says. She thinks about it for a moment. Then she throws it away and writes a new one, about robbers.</p>
<h3>A wrong belief: attention shows why the machine decided the way it did</h3>
<p>The coloured pictures are so convincing that people like to say: &ldquo;Look, it wrote this because of that word.&rdquo; It isn&rsquo;t that simple. In several studies people swapped the shares around, and the answer was often still the same. The machine has other ways through which it knows things. In its state there is already a lot about the sentence, even without looking. The picture shows where something was fetched from. What was made of it, it doesn&rsquo;t show. Use it as a clue and not as a proof.</p>
<h3>What you should take with you</h3>
<p>With each word that it writes, the machine looks at all the places in the source again. Compare, divide up, mix: dot product, softmax, weighted average. The shares are different at each step and always add up to 1. There are several ways of comparing, with and without knobs of their own. The bottleneck is gone, the messages have short ways, and on top of that you can see where it was looking. And if you leave out the notebook and keep only the looking, you have the Transformer.</p>
<p>Something for today: cook something that you have never cooked, from a recipe. For each time that you look, make a mark at the place in the text. At the end you have a picture of your own attention. Were there places you looked at three times, and others not once?</p>
''', kw=['benefits', 'alignment', 'interpretability', 'summarisation', 'self-attention'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Attention lets each decoder step', ['skip the softmax', 'look at all encoder states', 'use a bigger vocabulary', 'run in parallel with the encoder'], 1, 'Direct connection.', 'A fresh weighted mix of the source.')
K.quiz('e', 'The attention weights at one step add up to', ['0', '1', 'N', 'it varies'], 1, 'Softmax.', 'They form a probability distribution.')
K.quiz('e', 'Which problem does attention mainly solve?', ['tokenisation', 'the bottleneck', 'overfitting', 'slow embeddings'], 1, 'One vector for the whole source.', 'Attention removes the single vector bottleneck.')
K.quiz('e', 'The context vector is', ['the last encoder state', 'a weighted sum of encoder states', 'the decoder state', 'the softmax output'], 1, 'a<sub>t</sub> = ∑ α<sub>i</sub>h<sub>i</sub>.', 'A weighted average.')
K.quiz('m', 'Scores 2, −5, 3, −2. The largest attention weight is about', ['0.27', '0.50', '0.73', '0.99'], 2, 'e³ ÷ sum.', '20.09 ÷ 27.62 = 0.727.')
K.quiz('m', 'The dot-product score of s = [1, −2] and h = [−1, 2] is', ['3', '−3', '5', '−5'], 3, '1×(−1) + (−2)×2.', '−5.')
K.quiz('m', 'Multiplicative attention is preferred over the plain dot product when', ['the vocabulary is small', 'encoder and decoder states have different sizes', 'there is no softmax', 'the sentence is short'], 1, 's<sup>T</sup>Wh.', 'W maps between the two sizes.')
K.quiz('m', 'Scaling scores by 1 ÷ √d', ['makes the weights sharper', 'keeps scores from growing with d so the softmax does not saturate', 'removes the softmax', 'doubles the context'], 1, 'Transformers.', 'Large scores give near one-hot weights and tiny gradients.')
K.quiz('m', 'Attention helps with vanishing gradients because', ['it uses ReLU', 'it gives a shortcut from each decoder step to every source state', 'it has fewer parameters', 'it removes the decoder'], 1, 'Short paths.', 'Gradients do not have to pass through every encoder step.')
K.quiz('h', 'In additive attention v<sup>T</sup>tanh(W<sub>1</sub>h + W<sub>2</sub>s) with d<sub>h</sub> = 128, d<sub>s</sub> = 256, d<sub>a</sub> = 64, the parameter count is', ['24,576', '24,640', '32,768', '8,256'], 1, '64×128 + 64×256 + 64.', '8,192 + 16,384 + 64 = 24,640.')
K.quiz('h', 'Raising a softmax temperature on the scores makes attention', ['harder', 'closer to uniform', 'zero', 'negative'], 1, 'Divide scores by T.', 'Scores move together, weights even out.')
K.quiz('h', 'The weights at decoder step t depend on', ['only the encoder', 'only the decoder', 'the decoder state s<sub>t</sub> and all encoder states', 'the vocabulary'], 2, 'Score uses both.', 'That is why they change every step.')
K.quiz('x', 'Self-attention differs from encoder-decoder attention in that', ['it uses no softmax', 'queries, keys and values come from the same sequence', 'it needs an RNN', 'it only works for images'], 1, 'Transformers.', 'Every position attends to every other position of the same sequence.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Score of s = [1, −2] with h = [2, 0].', '2', 's·h.',
       ['1 × 2 = 2.', '(−2) × 0 = 0.', eq('2')], check=2, tol=1e-9)
K.calc('e', 'Two scores of 1 and 1. Attention weight of the first.', '0.5', 'Equal scores.',
       ['e¹ and e¹ are equal.', 'Each is half the sum.', eq('0.5')], check=0.5, tol=1e-9)
K.calc('e', 'Lecture problem: sum of the exponentials of the scores 2, −5, 3, −2, four decimals.', '27.6167', 'Add e<sup>e<sub>i</sub></sup>.',
       ['7.3891 + 0.0067.', '+ 20.0855 + 0.1353.', eq('27.6167')], check=27.6167, tol=5e-4)
K.calc('m', 'Lecture problem: attention weight of h<sub>3</sub> = [1, −1], four decimals.', '0.7273', 'e³ ÷ sum.',
       ['e³ = 20.0855.', 'Sum 27.6167.', eq('0.7273')], check=0.7273, tol=5e-4)
K.calc('m', 'Lecture problem: weight of h<sub>1</sub> = [2, 0], four decimals.', '0.2676', 'e² ÷ sum.',
       ['e² = 7.3891.', 'Divide by 27.6167.', eq('0.2676')], check=0.2676, tol=5e-4)
K.calc('h', 'Lecture problem: first component of the context vector, four decimals.', '1.2622', '∑ α<sub>i</sub> h<sub>i,1</sub>.',
       ['0.2676 × 2 = 0.5352, 0.0002 × (−1) = −0.0002.', '0.7273 × 1 = 0.7273, 0.0049 × 0 = 0.', eq('1.2622')], check=1.2622, tol=5e-4)
K.calc('h', 'Lecture problem: second component of the context vector, four decimals.', '-0.7219', '∑ α<sub>i</sub> h<sub>i,2</sub>.',
       ['0.0002 × 2 = 0.0005.', '0.7273 × (−1) = −0.7273, 0.0049 × 1 = 0.0049.', eq('−0.7219')], check=-0.7219, tol=5e-4)
K.calc('m', 'Multiplicative score s<sup>T</sup>Wh with s = [1, −2], W = ' + mat([['1', '0'], ['0', '2']]) + ', h = [−1, 2].', '-9', 'Wh first.',
       ['Wh = [−1, 4].', 's·[−1, 4] = −1 − 8.', eq('−9')], check=-9, tol=1e-9)
K.calc('m', 'Additive score v<sup>T</sup>tanh(h + s) with h = [1, 0], s = [0, 1], v = [1, 1]. Four decimals.', '1.5232', 'Element-wise tanh.',
       ['h + s = [1, 1].', 'tanh(1) = 0.7616 each.', eq('0.7616 + 0.7616 = 1.5232')], check=2 * 0.7615941559557649, tol=5e-4)
K.calc('h', 'Scaled dot product on the lecture problem (divide by √2). Weight of h<sub>3</sub>, four decimals.', '0.6554', 'softmax of scores ÷ 1.414.',
       ['Scaled scores 1.414, −3.536, 2.121, −1.414.', 'Exponentials 4.113, 0.029, 8.340, 0.243, sum 12.725.', eq('8.340 ÷ 12.725 = 0.6554')], check=0.6554, tol=5e-4)
K.calc('h', 'Additive attention with d<sub>h</sub> = 128, d<sub>s</sub> = 256 and d<sub>a</sub> = 64. Parameters (W<sub>1</sub>, W<sub>2</sub>, v).', '24640', 'd<sub>a</sub>d<sub>h</sub> + d<sub>a</sub>d<sub>s</sub> + d<sub>a</sub>.',
       ['64 × 128 = 8,192.', '64 × 256 = 16,384, v: 64.', eq('24,640')], check=24640, tol=1e-9)
K.calc('x', 'Encoder states for 40 source words, 30 decoder steps. How many dot-product scores in total?', '1200', 'N per step.',
       ['Each step scores all 40 states.', '30 steps.', eq('1,200 scores, O(NT)')], check=1200, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('weights', 'e', 'Attention weights',
         '<p>Write <code>attn_weights(enc, s)</code> that returns the softmax of the dot products of s with each encoder state, rounded to 4 decimals.</p>',
         '''
import math

def attn_weights(enc, s):
    pass
''', [('attn_weights([[2, 0], [-1, 2], [1, -1], [0, 1]], [1, -2])', [0.2676, 0.0002, 0.7273, 0.0049]), ('attn_weights([[1, 0], [1, 0]], [3, 3])', [0.5, 0.5]), ('attn_weights([[0, 0]], [1, 1])', [1.0])],
         '''
import math

def attn_weights(enc, s):
    e = [sum(a * b for a, b in zip(h, s)) for h in enc]
    m = max(e)
    ex = [math.exp(v - m) for v in e]
    Z = sum(ex)
    return [round(v / Z, 4) for v in ex]
''', 'Score, subtract the maximum for safety, exponentiate, normalise.', '<p>Subtracting the maximum score does not change the softmax but avoids overflow.</p>')
K.assign('context', 'm', 'The context vector',
         '<p>Write <code>context(enc, s, scale)</code>. Score with dot products, divide by √d when scale is True (d is the state size), softmax, and return the weighted sum of the encoder states rounded to 4 decimals.</p>',
         '''
import math

def context(enc, s, scale):
    pass
''', [('context([[2, 0], [-1, 2], [1, -1], [0, 1]], [1, -2], False)', [1.2622, -0.7219]), ('context([[2, 0], [-1, 2], [1, -1], [0, 1]], [1, -2], True)', [1.2995, -0.6318]), ('context([[1, 2], [3, 4]], [0, 0], False)', [2.0, 3.0])],
         '''
import math

def context(enc, s, scale):
    d = len(s)
    e = [sum(a * b for a, b in zip(h, s)) for h in enc]
    if scale:
        e = [v / math.sqrt(d) for v in e]
    m = max(e)
    ex = [math.exp(v - m) for v in e]
    Z = sum(ex)
    w = [v / Z for v in ex]
    return [round(sum(w[i] * enc[i][k] for i in range(len(enc))), 4) for k in range(d)]
''', 'Keep the full precision weights for the sum, round only at the end.', '<p>With s = 0 every score is 0, so the context is the plain average of the states.</p>')
K.assign('additive', 'h', 'Additive attention scores',
         '<p>Write <code>additive_scores(enc, s, W1, W2, v)</code> that returns v<sup>T</sup>tanh(W1 h + W2 s) for every encoder state h, rounded to 4 decimals. W1 and W2 are lists of rows.</p>',
         '''
import math

def additive_scores(enc, s, W1, W2, v):
    pass
''', [('additive_scores([[1, 0]], [0, 1], [[1, 0], [0, 1]], [[1, 0], [0, 1]], [1, 1])', [1.5232]), ('additive_scores([[0, 0], [1, 1]], [0, 0], [[1, 0], [0, 1]], [[1, 0], [0, 1]], [1, -1])', [0.0, 0.0]), ('additive_scores([[2, 0]], [0, 0], [[1, 0]], [[0, 0]], [2])', [1.9281])],
         '''
import math

def additive_scores(enc, s, W1, W2, v):
    mv = lambda M, x: [sum(a * b for a, b in zip(r, x)) for r in M]
    out = []
    ws = mv(W2, s)
    for h in enc:
        z = [math.tanh(a + b) for a, b in zip(mv(W1, h), ws)]
        out.append(round(sum(a * b for a, b in zip(v, z)), 4))
    return out
''', 'Multiply, add, tanh, then dot with v.', '<p>In the third test W1 has one row, so the attention hidden size is 1 and the score is 2 tanh(2).</p>')

K.must('Attention idea', 'At each decoder step, look directly at all encoder states and focus on the relevant ones. A dynamic context per step solves the bottleneck.')
K.must('Equations', 'e<sub>i</sub> = s<sub>t</sub><sup>T</sup>h<sub>i</sub>, α = softmax(e), a<sub>t</sub> = ∑ α<sub>i</sub>h<sub>i</sub>, then predict from [a<sub>t</sub>, s<sub>t</sub>].')
K.must('Lecture problem', 'Scores 2, −5, 3, −2, weights 0.2676, 0.0002, 0.7273, 0.0049, context ≈ [1.262, −0.722].')
K.must('Variants', 'Dot (same size), multiplicative s<sup>T</sup>Wh, reduced rank (Us)<sup>T</sup>(Vh), additive v<sup>T</sup>tanh(W<sub>1</sub>h + W<sub>2</sub>s), scaled by 1 ÷ √d.')
K.must('Benefits', 'Better NMT, no bottleneck, gradient shortcuts, interpretable weights and soft alignment learned for free. Leads to self-attention and transformers.')

T = K.topic(
    slug='attention', topic='nn-attention', step=(4, 'Translation, attention and decoding', 'nn-seq2seq', 'Translate and generate text: the encoder-decoder model as a conditional language model, the bottleneck, attention with its worked problem, and greedy, beam and sampling decoders.', 'Masters'),
    title='Attention in encoder-decoder models', short='Attention', badge='4.2', minutes=45, added='2026-11-01',
    lead='Let every decoder step look back at the whole source: scores, softmax and the context vector, the lecture problem worked to four decimals, the scoring variants and why attention changed NLP.',
    desc='The attention idea and dynamic context, the three steps score, softmax and weighted sum, the dot-product problem with encoder states [2, 0], [−1, 2], [1, −1], [0, 1] and decoder state [1, −2], multiplicative, reduced rank, additive and scaled scores with their parameter counts, and the benefits from better translation to soft alignment.',
    summary='Attention steps, the lecture problem, scoring variants and the benefits of attention.',
    keywords=['attention', 'context vector', 'dot product', 'multiplicative', 'additive', 'scaled dot product', 'alignment'],
    recap='<p>Attention scores every encoder state against the current decoder state, turns the scores into weights with softmax and mixes the states into a context vector. It removes the bottleneck, eases gradient flow, shows an alignment, and is the building block of transformers.</p>')
