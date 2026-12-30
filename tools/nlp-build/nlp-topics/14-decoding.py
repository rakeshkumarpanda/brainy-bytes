# NLP section, chapter 4.3: decoding. Source: FoVL lecture 3 slides 111 to 122 (autoregressive generation at inference,
# which words to generate at each step, the issue with greedy decoding on the SLP3 example tree, what is globally optimal,
# beam search with beam size 2, its stopping criterion and finishing up, Holtzman et al. 2020 on degenerate text,
# deterministic against sampling decoders and the quality against diversity trade off).
from cvkit import Kit, fx, fxs, frac, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('beam', r'''
# Greedy against beam search on the SLP3 style tree (log probabilities)
import math
P = {"START": {"a": 0.5, "the": 0.4, "one": 0.1},
     "a": {"cat": 0.4, "dog": 0.3, "mat": 0.3}, "the": {"cat": 0.9, "dog": 0.1}, "one": {"cat": 0.5, "dog": 0.5}}

def beam_search(k):
    beams = [(0.0, ["START"])]
    for step in range(2):
        cand = []
        for score, seq in beams:
            for w, p in P[seq[-1]].items():
                cand.append((score + math.log(p), seq + [w]))
        beams = sorted(cand, key=lambda c: -c[0])[:k]
    return beams

for k in [1, 2, 3]:
    best = beam_search(k)[0]
    print("k =", k, " best:", " ".join(best[1][1:]), " P =", round(math.exp(best[0]), 4))
''')

K.code('sample', r'''
# Temperature, top-k and top-p on next word scores
import math
logits = {"books": 3.0, "laptops": 2.5, "exams": 2.0, "minds": 1.0, "zoo": -1.0, "bananas": -2.0}

def dist(T=1.0, top_k=0, top_p=1.0):
    e = {w: math.exp(s / T) for w, s in logits.items()}
    Z = sum(e.values())
    p = sorted(((w, v / Z) for w, v in e.items()), key=lambda x: -x[1])
    if top_k:
        p = p[:top_k]
    if top_p < 1.0:
        keep, c = [], 0.0
        for w, v in p:
            keep.append((w, v))
            c += v
            if c >= top_p:
                break
        p = keep
    s = sum(v for _, v in p)
    return [(w, round(v / s, 4)) for w, v in p]

print("T = 1  ", dist())
print("T = 0.5", dist(T=0.5))
print("top-k 3", dist(top_k=3))
print("top-p .9", dist(top_p=0.9))
''')

K.lesson('greedy', 'Greedy decoding and its problem', f'''
<h3>The driver who always takes the wider road</h3>
<p>Somebody drives to a village in the mountains without a map. At each fork they take the road that looks better. The first is wide and freshly tarred. After ten kilometres it becomes narrow, then there is gravel, and then it ends at a quarry. The other road looked rather shabby at the beginning. After the first bend it was a proper country road all the way to the village.</p>
<p>The driver didn&rsquo;t make a silly mistake at any fork. Each time they took the one that was better at that moment. And still they have arrived in the wrong place.</p>
<p>The machine has the same problem when it is writing. At each step it knows for every word how likely it is to come next. Now somebody has to decide. The simplest rule is: always the most likely one. It is called greedy, because it grabs the best bite without looking at what is left on the plate.</p>
{fxs(fx('Greedy step', 'ŷ<sub>t</sub> = argmax<sub>w ∈ V</sub> P(w | ŷ<sub>&lt;t</sub>, x)', 'One choice per step, never revisited.', key=True),
     fx('What we really want', 'ŷ = argmax<sub>y</sub> P(y | x) = argmax<sub>y</sub> ∏<sub>t</sub> P(y<sub>t</sub> | y<sub>&lt;t</sub>, x)', 'The best whole sequence, not the best word at each step.', key=True))}
<p>These two lines look similar and yet are quite different. The first asks: which word is the best now? The second asks: which whole sentence is the best? What you want is the second. What you can work out easily is the first.</p>
{viz('beam', k=1)}
<p>Here is a tiny tree. With a beam size of 1 it is the greedy driver. Press Play and follow which branches stay bright. It takes &ldquo;a&rdquo;, because 0.5 is more than 0.4. After that the best thing it gets is 0.4. Together 0.20.</p>
{steps('The slide question: what will greedy decoding choose?', [
    'First step: a 0.5, the 0.4, one 0.1. Greedy takes "a".',
    'After "a": cat 0.4, dog 0.3, mat 0.3. Greedy takes "cat". Total 0.5 × 0.4 = 0.20.',
    'What is globally optimal? "the cat" scores 0.4 × 0.9 = 0.36, and "one cat" 0.1 × 0.5 = 0.05.',
    eq('Greedy returns "a cat" (0.20), the best sequence is "the cat" (0.36)')])}
<p>And next to it there was &ldquo;the&rdquo; with 0.4 and then &ldquo;cat&rdquo; with 0.9. That is 0.36, nearly twice as good. But when that would have become visible, the decision had already been made. The machine can&rsquo;t go back to the fork.</p>
{note('Greedy is fast and often fine, but it is not optimal. Exams ask for an example where greedy fails: show a first choice with a high probability followed by low probabilities, against a lower first choice followed by a high one.', 'exam')}
<p>Isn&rsquo;t greedy always bad, then? No. If the machine is very sure at each step, for instance with a date or with a name that it only has to copy, the best word is nearly always part of the best sentence. Greedy is quick, and it gives the same answer every time, which is useful when you are looking for a mistake. It only becomes a problem where the road forks and both ways look good.</p>
<p>Note down an example of this kind for yourself that you could write out in your sleep. First step large, then small. First step a bit smaller, then large. Anybody who asks you about greedy decoding wants to see precisely this.</p>
<p>In longer texts it looks like this: the machine has written &ldquo;he hit a&rdquo; and now notices that it should have been &ldquo;he hit me&rdquo;. There is no rubber. It has to make something sensible out of &ldquo;he hit a&rdquo;, and that is why sentences by such machines sometimes take a strange turn in the middle.</p>
''', kw=['greedy decoding', 'argmax', 'no undo', 'globally optimal'])

K.lesson('beam', 'Beam search', f'''
<h3>Five scouts instead of one</h3>
<p>If you don&rsquo;t know which road leads to the village, you could try all of them. With ten forks and ten thousand roads at each that would be more roads than there are grains of sand on earth, by far. Nobody will ever finish.</p>
<p>But you could send out a few scouts. Let&rsquo;s say five. At each fork each of them reports: &ldquo;From here on it could go like this, or like this, or like this.&rdquo; You compare all the reports and carry on with the five best. If two of the best come from the same scout, then that one splits up, and somebody else goes home.</p>
<p>That is beam search. The number of scouts is called the beam size, k. With k = 1 you are back to the greedy driver.</p>
{fxs(fx('Hypothesis score', 'score(y<sub>1</sub>, ..., y<sub>t</sub>) = log P(y<sub>1:t</sub> | x) = ∑<sub>i=1</sub><sup>t</sup> log P(y<sub>i</sub> | y<sub>&lt;i</sub>, x)', 'All scores are negative. Higher is better. Logs turn products into sums.', key=True),
     fx('One beam step', 'expand each of the k hypotheses by every word, keep the top k of the k·|V| candidates', 'k = 1 is greedy decoding.', key=True))}
<p>Why is there a logarithm? Because you would otherwise be multiplying many numbers that are less than 1, and after thirty words there is a row of zeros behind the decimal point that no computer can store any more. With logarithms you add. All the numbers become negative, and the best one is the one closest to zero.</p>
{viz('beam')}
<p>Now set k to 2. In the first step &ldquo;a&rdquo; and &ldquo;the&rdquo; both stay alive. In the second they are compared, and &ldquo;the cat&rdquo; wins. The one who was second at first is in front in the end. Then change &ldquo;the cat&rdquo; from 0.9 to 0.4, there is a tip for it under the animation. Now the scouts bring nothing. They only help if somewhere there is a shabby beginning with a beautiful continuation.</p>
{code('beam')}
{steps('Beam size 2 on the slide tree (slide 116)', [
    'Step 1: keep the top 2 of {a 0.5, the 0.4, one 0.1}: "a" (log 0.5 = −0.693) and "the" (log 0.4 = −0.916).',
    'Step 2: expand both. a cat −1.609, a dog −1.897, a mat −1.897, the cat −1.022, the dog −3.219.',
    'Keep the top 2: "the cat" (−1.022) and "a cat" (−1.609).',
    eq('Beam search returns "the cat" with P = 0.36, the same as the optimal solution here')])}
<p>By hand it goes like this. First step: two of three stay. Second step: extend both by everything that is possible, five candidates. Then keep the best two. −1.022 and −1.609. The best is &ldquo;the cat&rdquo;.</p>
<p>There is one more thing to notice in the second step. &ldquo;A dog&rdquo; and &ldquo;a mat&rdquo; both had 0.15, and &ldquo;the cat&rdquo; had 0.36. All three were compared with each other, although they come from different scouts. It isn&rsquo;t that each scout keeps their best. It is a common list. If one scout is on a really good road, all five places can belong to their continuations after a few steps. Then all the results are nearly the same sentence with a different last word. Anybody who wants five really different suggestions has to do something about it, for example make it a bit more expensive to choose the same as a neighbour.</p>
<p>You will be asked in the exam how many candidates there are at each step. It is k times the size of the vocabulary. With five scouts and 10,000 words, 50,000. That sounds like a lot, but it is only one line for a graphics card.</p>
{note('Beam search is not guaranteed to find the optimal solution. It is much more efficient than exhaustive search, and a larger k gets closer to the optimum at a higher cost.', 'warn')}
<p>But the scouts can be wrong too. If the really good road is in seventh place at the first fork and you only have five scouts, nobody ever goes there. More scouts, less risk, more work. In practice five to ten are enough.</p>
''', kw=['beam search', 'beam size', 'hypotheses', 'log probability', 'exhaustive search'])

K.lesson('finish', 'Stopping, length and cost', f'''
<h3>When is somebody at the finish</h3>
<p>With a single driver it is clear when it is over: when they say &ldquo;I&rsquo;m here&rdquo;. With five scouts the first one may arrive after six kilometres and the third after eleven. What do you do with the first one? You let them sit down at the table, write down their result, and wait for the others.</p>
{table(['Stopping criterion (slide 117)', 'Meaning'], [['reach a time step T', 'a preset maximum length'], ['have n completed hypotheses', 'a preset number of finished candidates']])}
<p>Waiting for ever isn&rsquo;t possible, so there is a limit. Either a maximum length, or a number of finished ones. After that you look at who is sitting at the table and choose the best.</p>
<p>And here comes something unfair.</p>
{fxs(fx('Length normalised score', frac('1', 't') + ' ∑<sub>i=1</sub><sup>t</sup> log P(y<sub>i</sub> | y<sub>&lt;i</sub>, x)', 'Average log probability per word, used to pick the final answer.', key=True),
     fx('Cost per step', 'exhaustive: |V|<sup>T</sup> sequences in total, &nbsp; beam: k · |V| candidates per step', 'Beam search is linear in T.'))}
<p>Every word costs something. Even a perfect one with 0.9 makes the sum a bit worse. So the short sentences are always ahead. That is as if at a golf course somebody had the best score because they had gone home after three holes.</p>
<p>The remedy: divide by the number of words. No longer the sum, but the average per word.</p>
{steps('Why length normalisation matters', [
    'Hypothesis A: 2 words with log probabilities −0.5 and −0.6, total −1.1.',
    'Hypothesis B: 4 words, each −0.4, total −1.6.',
    'Raw totals prefer A (−1.1 > −1.6). Per word: A −0.55, B −0.40.',
    eq('Normalised scores prefer B, the longer and more fluent hypothesis')])}
<p>A has two words and costs 1.1. B has four and costs 1.6. According to the sum A is better. But B only costs 0.40 per word and A 0.55. B is better at every single hole. It has only played more of them.</p>
<p>You can also be too fair. If you divide by the whole length, very long sentences sometimes get an advantage, because a few easy words at the end push the average up. So many people divide by the length to the power of 0.6 or 0.7, something between not at all and fully. You don&rsquo;t need to know the number. But you should know that somebody has turned this control when two programs give different lengths with the same model.</p>
<p>If you forget this, your machine will translate long sentences by half a sentence. That is one of the commonest mistakes when somebody builds it for the first time. It isn&rsquo;t broken, it is only thrifty.</p>
{steps('How many sequences would exhaustive search score?', [
    '|V| = 10,000 and T = 10.',
    eq('10,000<sup>10</sup> = 10<sup>40</sup> sequences'),
    'Beam search with k = 5 scores 5 × 10,000 = 50,000 candidates per step, 500,000 in total.',
    'That is 2 × 10<sup>34</sup> times fewer than exhaustive search.'])}
<p>And this calculation shows why nobody tries everything. Ten words from a vocabulary of ten thousand: a 1 with forty zeros. Even if you could check a thousand million million a second, the universe wouldn&rsquo;t be old enough. Beam search looks at half a million. It is almost nothing, and it still nearly always finds something good.</p>
''', kw=['stopping criterion', 'END token', 'length normalisation', 'search cost'])

K.lesson('sampling', 'Sampling: temperature, top-k and top-p', f'''
<h3>The storyteller who always tells the same story</h3>
<p>&ldquo;Once upon a time there was a king. The king had a daughter. The daughter was beautiful. The daughter was beautiful. The daughter was beautiful.&rdquo; If you always choose the most likely, this is how it ends. After a sentence, the most likely thing is often the same one again. And the more often it has been said, the more likely it becomes.</p>
<p>With a translation you want exactly the one best sentence. With a story, a poem or a conversation that isn&rsquo;t what you want. In 2020 a group measured what people really write. The result was funny: people very often don&rsquo;t take the most likely word. If they did, they would have nothing to tell each other.</p>
<p>So bring in chance. Not blindly, but with a tombola in which the good words have more tickets.</p>
{fxs(fx('Pure sampling', 'y<sub>t</sub> ~ P(· | y<sub>&lt;t</sub>, x)', 'Draw the next word at random from the full distribution.'),
     fx('Temperature', 'P<sub>T</sub>(w) = ' + frac('exp(s<sub>w</sub> ÷ T)', '∑<sub>w′</sub> exp(s<sub>w′</sub> ÷ T)'), 'T < 1 sharpens (more greedy), T > 1 flattens (more diverse). T → 0 is greedy.', key=True),
     fx('Top-k', 'sample only from the k most probable words, renormalised', 'A fixed number of candidates.', key=True),
     fx('Top-p (nucleus)', 'sample from the smallest set V<sub>p</sub> with ∑<sub>w ∈ V<sub>p</sub></sub> P(w) ≥ p', 'The number of candidates adapts to how sure the model is.', key=True))}
<p>The first line is the pure tombola. Each word has as many tickets as its chance says. The problem: there are 50,000 words, and even if each single silly one has hardly any tickets, together they have quite a few. Now and then you draw &ldquo;bananas&rdquo;.</p>
<p>The second line is a control. Imagine a scoop of ice cream. Cold, it has a sharp shape, and the top is clearly the top. If it gets warm, it runs and becomes flat. That is why it is called temperature. At a low one the best gets nearly everything. At a high one everybody gets nearly the same.</p>
<p>The third throws out everybody apart from the best k. The fourth is cleverer: it throws out everybody as soon as those at the front have 90 percent of the tickets together.</p>
{viz('sampling')}
<p>Six words after &ldquo;the students opened their&rdquo;. Start with a temperature of 0.3. Out of twenty draws nearly all are &ldquo;books&rdquo;. Then 2. Now &ldquo;bananas&rdquo; turns up. Then set it back to 1 and top-k to 3. Only books, laptops and exams are left. And at last top-p to 0.9.</p>
{code('sample')}
<p>In this example top-k with 3 and top-p with 0.9 give the same. So why do you need both? Imagine another beginning: &ldquo;Paris is the capital of&rdquo;. There only one word is sensible. Top-k with 3 would nevertheless let in two wrong ones. Top-p sees that the first already has 98 percent and stops there. And with &ldquo;My favourite food is&rdquo; there are perhaps fifty sensible words, and top-k with 3 would throw out 47 of them. Top-p adapts to how sure the machine is.</p>
{steps('Top-p with p = 0.9 on "the students opened their ___"', [
    'Probabilities at T = 1: books 0.4684, laptops 0.2841, exams 0.1723, minds 0.0634, zoo 0.0086, bananas 0.0032.',
    'Running sums: 0.4684, 0.7525, 0.9248. The third word passes 0.9.',
    eq('Nucleus = {books, laptops, exams}'),
    'Renormalised: books 0.5065, laptops 0.3072, exams 0.1863. "zoo" and "bananas" can no longer be drawn.'])}
<p>By hand: put them in order, add up until you are over 0.9, draw a line. 0.47, 0.75, 0.92. After the third you are past it. The third still belongs to it. Then divide each by the sum so that it comes to 1 again.</p>
{table(['Decoder', 'Deterministic', 'Quality', 'Diversity', 'Typical use'], [['greedy', 'yes', 'good for short outputs', 'none', 'quick baselines'], ['beam search', 'yes', 'high for translation and summaries', 'low, can repeat', 'machine translation'], ['pure sampling', 'no', 'can drift into nonsense', 'high', 'rarely used alone'], ['temperature, top-k, top-p', 'no', 'good balance', 'tunable', 'chatbots, story writing']])}
{note('This is the quality against diversity trade off. Lower T, smaller k or smaller p give safer and more repetitive text. Higher values give more varied and riskier text.', 'tip')}
<p>A small calculation shows how much the leftovers matter. Let&rsquo;s say 49,990 silly words together have 5 percent of the tickets. That sounds like little. In a text of a hundred words you then draw one of them about five times on average. And one is enough for it to go wrong, because the next word is guessed from the one before. After &ldquo;bananas&rdquo; the machine goes on seriously about bananas. So cutting them off isn&rsquo;t being fussy. It prevents the story from tipping over in the third line.</p>
<p>There is no best setting. There is only a control between &ldquo;sensible and boring&rdquo; and &ldquo;exciting and sometimes mad&rdquo;. Where you put it depends on what you want.</p>
''', kw=['sampling', 'temperature', 'top-k', 'top-p', 'nucleus sampling', 'quality vs diversity'])

K.lesson('choose', 'Choosing a decoder', f'''
<h3>The same cook, different guests</h3>
<p>A cook can cook the same dish strictly by the recipe or freely. It is the same cook with the same knowledge. The only thing that changes is how much they allow themselves.</p>
<p>It is the same here. The training is finished, the weights are fixed. How you draw words from it, you decide afterwards, anew for every use. That is good to know, because it costs nothing to try it out.</p>
{scene('one model, three products', '<p>A company trains one model that writes product descriptions. For the legal summary on the checkout page they use beam search with k = 4: the most probable, stable wording every time. For marketing emails they use top-p = 0.9 at T = 0.8, so every customer gets a slightly different but sensible text. For a brainstorming tool they raise T to 1.2 and accept some odd ideas in exchange for more surprising ones.</p>')}
<p>If you talk to a chat program and it seems dull, the temperature may be too low. If it is telling nonsense, it may be too high. And if somebody asks you why the same question gets two different answers: because a tombola is being held.</p>
{steps('Temperature by hand', [
    'Two words with scores 2 and 1.',
    'T = 1: e² ÷ (e² + e¹) = 7.389 ÷ 10.107 = 0.731.',
    'T = 0.5: scores become 4 and 2, so e⁴ ÷ (e⁴ + e²) = 0.881.',
    eq('T = 2: scores 1 and 0.5, weight 0.622. Lower T sharpens, higher T flattens')])}
<p>There is a simple rule of thumb. Ask yourself whether there could be a mark for the answer. If there is a right and a wrong, as with a calculation, a translation or a summary of a contract, stay cold. If people would be glad to get three different answers, warm it up. And if you aren&rsquo;t sure, leave top-p at 0.9 and only turn the temperature. If you turn three controls at once, you don&rsquo;t know in the end which of them it was.</p>
<p>Two words, scores 2 and 1. This calculation is a good one for practising. At a temperature of 1 the first gets 73 percent. At a half, 88. At two, 62. You divide the scores first and only then apply e. If you do it the other way round, something completely different comes out.</p>
{ladder(
    '<p>To write a sentence, the model picks one word at a time. It can always pick the top word, keep a few good options open (beam search), or pick at random from the likely words to be more creative.</p>',
    '<p>Greedy takes argmax each step. Beam search keeps the top k hypotheses by summed log probability and normalises by length at the end. Sampling uses temperature, top-k or top-p to trade quality for diversity.</p>',
    '<p>Beam search approximates the MAP sequence. Its search error can be small while the MAP itself is poor: Stahlberg and Byrne (2019) found the exact MAP translation is often the empty sentence, which is why length normalisation and moderate beams work best.</p>',
    '<p>Modern LLMs combine temperature with top-p or min-p sampling, use repetition penalties, and add speculative decoding (a small draft model proposes tokens that the large model verifies) to speed up generation without changing the output distribution.</p>')}
<p>On the third step there is a curious discovery. In 2019 two researchers actually found the very best sentence according to the machine, with an enormous effort. In more than half of all cases it was the empty one. Saying nothing was the most likely. So the scouts are good because they don&rsquo;t find everything. Somebody who searches perfectly for something wrong finds something perfectly wrong.</p>
<h3>A second example: the evening storytellers of Essaouira</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Essaouira on the coast of Morocco, two friends, Zoubida and Hicham, tell stories in the evening at a small guesthouse. The guests throw in a first sentence, and then the two have to make up the rest. Each does it in their own way.</p>
<p>Hicham always says what suggests itself. &ldquo;A fisherman sat in his boat.&rdquo; Then he catches something. Then it is large. Then he takes it home. The guests nod politely. On the third evening somebody who has stayed on says quietly to his wife: &ldquo;And now he takes it home.&rdquo; And he takes it home.</p>
<p>Zoubida begins more cautiously. She doesn&rsquo;t say anything straight away but thinks of three ways in which it could go on. &ldquo;He sleeps. He catches something. He hears somebody calling.&rdquo; For each of them she looks one step ahead in her head. With sleeping nothing occurs to her. With catching there is only the large fish. With the calling a lot occurs to her. She takes that, although it was only in third place at first. The story turns out well, but it takes her half a minute, and the tea gets cold.</p>
<p>Then Hicham tries something new. He writes words on slips and pulls them from a hat. &ldquo;A fisherman sat in his boat and&rdquo; ... &ldquo;eleven.&rdquo; Silence. &ldquo;And trousers.&rdquo; On this evening people laugh a lot, but nobody could say afterwards what it had been about.</p>
<p>The next day Zoubida sorts his slips. &ldquo;Only put in what would be possible,&rdquo; she says. &ldquo;Where there is only one possibility, there&rsquo;s no need to draw at all. Where there are many, leave many in.&rdquo; After &ldquo;in his&rdquo; she leaves only one slip in, &ldquo;boat&rdquo;. After &ldquo;and then he saw&rdquo; she leaves twelve.</p>
<p>That is how they do it from then on. On most evenings it is a good story, and never the same one twice. Only when a child is there who wants to hear &ldquo;the one with the whale&rdquo; again does Hicham leave the hat in the kitchen. Then every word has to be right.</p>
<p>At the end of the season a guest asks which of the two is the better storyteller. &ldquo;It&rsquo;s always the same story in the head,&rdquo; says Zoubida. &ldquo;Only how you get it out is different.&rdquo;</p>
<h3>A wrong belief: the more scouts, the better the translation</h3>
<p>It sounds logical. If you look at more possibilities, you find something better. Up to about ten that is right. After that something strange happens: the translations get worse again, and shorter. With a hundred scouts there is always one who finds a tiny sentence with a very good score. The machine isn&rsquo;t right about what a good sentence is. With few scouts you don&rsquo;t notice, because nobody gets that far. So more searching doesn&rsquo;t help against a wrong idea of the goal.</p>
<h3>What you should take with you</h3>
<p>The trained machine only gives chances. Somebody has to choose. Greedy always takes the best and can&rsquo;t go back. Beam search keeps k possibilities open, adds up logarithms and divides by the length in the end. For things with one right answer that is good. For stories and conversations a tombola is better, with a temperature, with a limit on the number or with a limit on the sum. All this can be changed afterwards, without training anything again.</p>
<p>Something for today: play a round of &ldquo;one word each&rdquo; with two others. In the first round everybody must say the word that comes to mind first. In the second everybody thinks of three and takes the second. Write both down and read them out.</p>
''', kw=['choosing a decoder', 'temperature', 'MAP decoding', 'speculative decoding'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Greedy decoding picks', ['a random word', 'the most probable word at each step', 'the longest word', 'k words'], 1, 'argmax.', 'One best word per step.')
K.quiz('e', 'Beam search with k = 1 is the same as', ['sampling', 'greedy decoding', 'exhaustive search', 'top-p'], 1, 'One hypothesis.', 'Keeping only the best is greedy.')
K.quiz('e', 'A temperature below 1 makes the distribution', ['flatter', 'sharper', 'uniform', 'negative'], 1, 'Divide by a small T.', 'Differences grow, the top word dominates.')
K.quiz('e', 'Greedy and beam search are', ['random', 'deterministic', 'unsupervised', 'trained'], 1, 'Slide 121.', 'Same input, same output.')
K.quiz('m', 'On the slide tree greedy returns "a cat" (0.20). The best sequence is', ['a dog', 'the cat', 'one cat', 'a mat'], 1, '0.4 × 0.9.', '"the cat" with 0.36.')
K.quiz('m', 'Beam search scores hypotheses with', ['the product of probabilities without logs', 'the sum of log probabilities', 'the number of words', 'the attention weights'], 1, 'Slide 115.', 'Logs avoid tiny numbers.')
K.quiz('m', 'Why normalise beam scores by length?', ['to speed up search', 'longer hypotheses get lower raw scores', 'to make scores positive', 'to remove END'], 1, 'More negative terms.', 'Divide by t to compare fairly.')
K.quiz('m', 'Top-p = 0.9 keeps', ['the 9 best words', 'the smallest set of words whose probabilities add to at least 0.9', 'words with probability above 0.9', 'all words'], 1, 'Nucleus.', 'Its size adapts to the distribution.')
K.quiz('m', 'When a hypothesis produces &lt;END&gt; in beam search', ['search stops at once', 'it is set aside as complete and search continues', 'it is deleted', 'k grows'], 1, 'Slide 118.', 'Others may still finish with better scores.')
K.quiz('h', 'Beam search is guaranteed to find the most probable sequence', ['yes, always', 'no, but it is much more efficient than exhaustive search', 'only for k = 1', 'only with sampling'], 1, 'Slide 115.', 'It is a heuristic search.')
K.quiz('h', 'Exhaustive search over |V| = 10,000 and T = 10 scores', ['100,000 sequences', '10<sup>40</sup> sequences', '10,000 sequences', '10<sup>10</sup> sequences'], 1, '|V|<sup>T</sup>.', '10<sup>4×10</sup>.')
K.quiz('h', 'Holtzman et al. (2020) found that for open ended text beam search tends to', ['produce random words', 'produce repetitive, degenerate text', 'be too slow', 'fail on short prompts'], 1, 'The curious case of neural text degeneration.', 'This motivated nucleus sampling.')
K.quiz('x', 'Top-k with k = 3 versus top-p with p = 0.9 when the model is very sure (top word 0.95):', ['both keep 3 words', 'top-k keeps 3, top-p keeps only 1', 'top-p keeps 3', 'both keep 1'], 1, 'Adaptive size.', '0.95 ≥ 0.9 already.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Slide tree: probability of the greedy output "a cat".', '0.2', '0.5 × 0.4.',
       ['First step: a 0.5.', 'Second: cat 0.4.', eq('0.20')], check=0.2, tol=1e-9)
K.calc('e', 'Slide tree: probability of "the cat".', '0.36', '0.4 × 0.9.',
       ['First: the 0.4.', 'Second: cat 0.9.', eq('0.36')], check=0.36, tol=1e-9)
K.calc('e', 'Log score of "the cat", four decimals.', '-1.0217', 'ln 0.4 + ln 0.9.',
       ['ln 0.4 = −0.9163.', 'ln 0.9 = −0.1054.', eq('−1.0217')], check=-1.0216512475319812, tol=5e-4)
K.calc('m', 'Length normalised score of "the cat", four decimals.', '-0.5108', 'Divide by 2.',
       ['Total −1.0217.', '2 words.', eq('−0.5108')], check=-0.5108256237659906, tol=5e-4)
K.calc('m', 'Two words with scores 2 and 1 at temperature 1. Probability of the first, three decimals.', '0.731', 'Softmax.',
       ['e² = 7.389, e¹ = 2.718.', 'Sum 10.107.', eq('0.731')], check=0.7310585786300049, tol=5e-4)
K.calc('m', 'Same scores at T = 0.5. Probability of the first, three decimals.', '0.881', 'Scores become 4 and 2.',
       ['e⁴ = 54.598, e² = 7.389.', 'Sum 61.987.', eq('0.881')], check=0.8807970779778823, tol=5e-4)
K.calc('m', 'Next word probabilities 0.4684, 0.2841, 0.1723, 0.0634, ... How many words does top-p = 0.9 keep?', '3', 'Running sum until ≥ 0.9.',
       ['0.4684, then 0.7525.', 'Then 0.9248 ≥ 0.9.', eq('3 words')], check=3, tol=1e-9)
K.calc('m', 'Top-k = 3 on the same distribution. Renormalised probability of the top word, four decimals.', '0.5065', '0.4684 ÷ (0.4684 + 0.2841 + 0.1723).',
       ['Sum of top 3 = 0.9248.', '0.4684 ÷ 0.9248.', eq('0.5065')], check=0.4684 / 0.9248, tol=5e-4)
K.calc('h', 'Beam k = 5, |V| = 10,000, T = 10. Total candidates scored.', '500000', 'k |V| T.',
       ['Per step: 5 × 10,000 = 50,000.', '10 steps.', eq('500,000')], check=500000, tol=1e-9)
K.calc('h', 'Hypothesis A has log probabilities −0.5, −0.6. B has four of −0.4. Normalised score of B minus that of A.', '0.15', '−0.40 − (−0.55).',
       ['A: −1.1 ÷ 2 = −0.55.', 'B: −1.6 ÷ 4 = −0.40.', eq('0.15 in favour of B')], check=0.15, tol=1e-9)
K.calc('h', 'With scores 3.0, 2.5, 2.0, 1.0, −1.0, −2.0 at T = 1, probability of "books" (score 3.0), four decimals.', '0.4684', 'Softmax.',
       ['Exponentials 20.09, 12.18, 7.389, 2.718, 0.368, 0.135.', 'Sum 42.88.', eq('20.09 ÷ 42.88 = 0.4684')], check=0.4684, tol=5e-4)
K.calc('x', 'Number of possible sequences of length 10 over a 10,000 word vocabulary, as a power of 10. Give the exponent.', '40', '(10<sup>4</sup>)<sup>10</sup>.',
       ['|V| = 10<sup>4</sup>.', 'Raise to T = 10.', eq('10<sup>40</sup>, exponent 40')], check=40, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('temp', 'e', 'Softmax with temperature',
         '<p>Write <code>softmax_t(scores, T)</code> that returns softmax(scores ÷ T) as a list rounded to 4 decimals.</p>',
         '''
import math

def softmax_t(scores, T):
    pass
''', [('softmax_t([2, 1], 1)', [0.7311, 0.2689]), ('softmax_t([2, 1], 0.5)', [0.8808, 0.1192]), ('softmax_t([0, 0, 0, 0], 3)', [0.25, 0.25, 0.25, 0.25])],
         '''
import math

def softmax_t(scores, T):
    z = [s / T for s in scores]
    m = max(z)
    e = [math.exp(v - m) for v in z]
    S = sum(e)
    return [round(v / S, 4) for v in e]
''', 'Divide by T before the softmax.', '<p>Equal scores stay uniform at every temperature.</p>')
K.assign('nucleus', 'm', 'Top-p filtering',
         '<p>Write <code>top_p(probs, p)</code> where probs is a dict word to probability. Sort by probability, keep the smallest prefix whose sum is at least p, renormalise and return a dict rounded to 4 decimals.</p>',
         '''
def top_p(probs, p):
    pass
''', [('top_p({"books": 0.4684, "laptops": 0.2841, "exams": 0.1723, "minds": 0.0634, "zoo": 0.0086, "bananas": 0.0032}, 0.9)', {'books': 0.5065, 'laptops': 0.3072, 'exams': 0.1863}),
      ('top_p({"a": 0.95, "b": 0.05}, 0.9)', {'a': 1.0}), ('top_p({"a": 0.5, "b": 0.5}, 1.0)', {'a': 0.5, 'b': 0.5})],
         '''
def top_p(probs, p):
    items = sorted(probs.items(), key=lambda kv: -kv[1])
    keep, c = [], 0.0
    for w, v in items:
        keep.append((w, v))
        c += v
        if c >= p - 1e-12:
            break
    s = sum(v for _, v in keep)
    return {w: round(v / s, 4) for w, v in keep}
''', 'Add probabilities from the top until the sum reaches p.', '<p>When the top word alone passes p, the nucleus has one word and sampling becomes greedy.</p>')
K.assign('beamk', 'h', 'Beam search on a tree',
         '<p>Write <code>beam(tree, start, steps, k)</code>. tree maps a word to a dict of next words and probabilities (look up only the last word). Run beam search for the given number of steps with summed natural log probabilities, keeping the top k. Return (best words without start, probability rounded to 4 decimals).</p>',
         '''
import math

def beam(tree, start, steps, k):
    pass
''', [('beam({"S": {"a": 0.5, "the": 0.4, "one": 0.1}, "a": {"cat": 0.4, "dog": 0.3, "mat": 0.3}, "the": {"cat": 0.9, "dog": 0.1}, "one": {"cat": 0.5, "dog": 0.5}}, "S", 2, 1)', (['a', 'cat'], 0.2)),
      ('beam({"S": {"a": 0.5, "the": 0.4, "one": 0.1}, "a": {"cat": 0.4, "dog": 0.3, "mat": 0.3}, "the": {"cat": 0.9, "dog": 0.1}, "one": {"cat": 0.5, "dog": 0.5}}, "S", 2, 2)', (['the', 'cat'], 0.36)),
      ('beam({"S": {"x": 1.0}, "x": {"y": 1.0}}, "S", 2, 3)', (['x', 'y'], 1.0))],
         '''
import math

def beam(tree, start, steps, k):
    beams = [(0.0, [start])]
    for _ in range(steps):
        cand = []
        for sc, seq in beams:
            for w, p in tree.get(seq[-1], {}).items():
                cand.append((sc + math.log(p), seq + [w]))
        beams = sorted(cand, key=lambda c: -c[0])[:k]
    sc, seq = beams[0]
    return (seq[1:], round(math.exp(sc), 4))
''', 'Expand every hypothesis, then keep the k best by log score.', '<p>k = 1 reproduces the greedy answer "a cat", k = 2 finds "the cat".</p>')

K.must('Greedy', 'Pick argmax at each step. Fast, cannot undo decisions. Slide tree: greedy "a cat" 0.20, optimal "the cat" 0.36.')
K.must('Beam search', 'Keep the k best hypotheses by ∑ log P, expand each, keep the top k again. k = 1 is greedy. Not guaranteed optimal, far cheaper than |V|<sup>T</sup>.')
K.must('Stopping and length', 'A hypothesis that emits &lt;END&gt; is set aside. Stop at time T or after n complete hypotheses. Pick the best by (1 ÷ t) ∑ log P.')
K.must('Sampling', 'Temperature softmax(s ÷ T): low T sharp, high T flat. Top-k keeps k words, top-p the smallest set with mass ≥ p. Adds diversity.')
K.must('Trade off', 'Greedy and beam are deterministic and can repeat in open ended text. Sampling trades some quality for diversity.')

T = K.topic(
    slug='decoding', topic='nn-decoding', step=(4, 'Translation, attention and decoding', 'nn-seq2seq', 'Translate and generate text: the encoder-decoder model as a conditional language model, the bottleneck, attention with its worked problem, and greedy, beam and sampling decoders.', 'Masters'),
    title='Decoding: greedy, beam search and sampling', short='Decoding', badge='4.3', minutes=40, added='2026-11-01',
    lead='Choose the words a trained model actually writes: greedy decoding and why it fails, beam search with its stopping rules and length normalisation, and temperature, top-k and top-p sampling.',
    desc='Autoregressive generation at inference, greedy decoding on the slide tree and why it cannot undo decisions, beam search with log probability scores and beam size 2, stopping criteria and length normalisation, the cost of exhaustive search, deterministic against sampling decoders, temperature, top-k and nucleus sampling and the quality against diversity trade off.',
    summary='Greedy and beam search, stopping and length normalisation, and temperature, top-k and top-p sampling.',
    keywords=['decoding', 'greedy', 'beam search', 'length normalisation', 'temperature', 'top-k', 'top-p'],
    recap='<p>A trained model gives next word probabilities, and the decoder decides what to write. Greedy decoding is fast but cannot undo choices, beam search keeps k hypotheses and usually finds better sequences, and sampling with temperature, top-k or top-p trades some quality for diversity.</p>')
