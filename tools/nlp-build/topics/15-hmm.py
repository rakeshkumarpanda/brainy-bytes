# Chapter 5.2: finite state automata and the hidden Markov model. Source: lecture 9 (POS deck slides 10 to 29:
# the FSA five tuple, cat and car, sheep talk, the HMM five tuple, Mealy and Moore machines, the validity check of the
# killer clown HMM, training by counting, scoring every tag sequence) and problems G1 to G5 and H1 to H3.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('fsa', r'''
# A finite state automaton as a dictionary: (state, symbol) -> next state
delta = {("q0", "c"): "q1", ("q1", "a"): "q2", ("q2", "t"): "q3", ("q2", "r"): "q3"}
final = {"q3"}

def accepts(s):
    state = "q0"
    for ch in s:
        if (state, ch) not in delta:
            return False, state + " has no arrow for " + ch
        state = delta[(state, ch)]
    return state in final, "ended in " + state

for word in ["cat", "car", "ca", "cut", "cart"]:
    print(word, accepts(word))
''')

K.code('valid', r'''
# Check the two validity rules of an HMM: every row of A and every row of B sums to 1
from fractions import Fraction as F
pi = {"A": F(1, 2), "N": F(1, 2)}
A = {"A": {"A": F(1, 3), "N": F(2, 3)}, "N": {"A": F(1, 10), "N": F(9, 10)}}
B = {"A": {"crazy": F(1)}, "N": {"killer": F(1, 3), "clown": F(1, 3), "problem": F(1, 3)}}

print("start sums to", sum(pi.values()))
for t in A:
    print("from", t, ": transitions sum to", sum(A[t].values()), " emissions sum to", sum(B[t].values()))
''')

K.code('joint', r'''
# The joint probability of words and tags: start, then emission, transition, emission, ...
pi = {"A": 0.25, "N": 0.75}
A = {"A": {"A": 0.0, "N": 1.0}, "N": {"A": 0.5, "N": 0.5}}
B = {"A": {"killer": 0.0, "clown": 0.0}, "N": {"killer": 0.3, "clown": 0.4}}

def joint(words, tags):
    p = pi[tags[0]] * B[tags[0]][words[0]]
    for i in range(1, len(words)):
        p *= A[tags[i - 1]][tags[i]] * B[tags[i]][words[i]]
    return p

words = ["killer", "clown"]
for tags in [["A", "A"], ["A", "N"], ["N", "A"], ["N", "N"]]:
    print(" ".join(tags), round(joint(words, tags), 4))
''')

K.code('train', r'''
# Supervised HMM training is counting: start tags, tag bigrams and (tag, word) pairs
from collections import Counter
corpus = [[("they", "N"), ("can", "M"), ("fish", "V")], [("they", "N"), ("fish", "V")],
          [("fish", "N"), ("can", "M"), ("swim", "V")], [("they", "N"), ("can", "V"), ("fish", "N")],
          [("swim", "V")]]
start, trans, emit, out, tagc = Counter(), Counter(), Counter(), Counter(), Counter()
for s in corpus:
    start[s[0][1]] += 1
    for (w, t) in s:
        emit[(t, w)] += 1
        tagc[t] += 1
    for (_, a), (_, b) in zip(s, s[1:]):
        trans[(a, b)] += 1
        out[a] += 1

print("pi:", {t: c / len(corpus) for t, c in start.items()})
print("A:", {a + "->" + b: c / out[a] for (a, b), c in sorted(trans.items())})
print("B:", {t + ":" + w: round(c / tagc[t], 2) for (t, w), c in sorted(emit.items())})
''')

K.lesson('fsa', 'Finite state automata', f'''
<h3>The ticket barrier in the underground</h3>
<p>You are standing in front of a barrier. It is closed. You put in your ticket. It opens. You go through. It closes. If you push without a ticket, nothing happens. If you put in a second ticket although it is open, it swallows it, and it is still open.</p>
<p>This machine knows only two situations, open and closed. For each situation it is fixed what happens when somebody does something. It doesn&rsquo;t know who you are. It doesn&rsquo;t know how many people have been through today. It only knows what situation it is in. And that is enough.</p>
<p>Such a thing is called a finite automaton. Lifts, drinks machines, washing machines and traffic lights are built like this. And for language it is the frame on which we will hang the chances in the next lesson.</p>
{fxs(fx('The FSA five tuple', '(<i>Q</i>, Σ, <i>q</i>₀, δ, <i>F</i>)', '<i>Q</i> is the set of states, Σ the alphabet of symbols, <i>q</i>₀ the start state, δ the transition function (state, symbol) → state, and <i>F</i> the final states, drawn as double circles.', key=True))}
<p>Five things are needed. The situations, called states. The signs that it can read. The situation at the beginning. The rules for which sign leads from where to where. And the situations in which it is satisfied at the end.</p>
<p>The machine from the lecture has four states and reads letters. With c it goes on, then with a, then with t or r.</p>
{viz('fsa')}
<p>Play &ldquo;cat&rdquo;. It walks along three arrows and arrives at the double circle. Double means satisfied. Then take &ldquo;ca&rdquo;. It comes to a stop in the middle. No letter was wrong, but it isn&rsquo;t finished. This counts as no. Then &ldquo;cut&rdquo;. After the c it is waiting for an a, and a u comes. There is no arrow for that. It is stuck.</p>
{table(['Input', 'Path', 'Result', 'Reason'], [
    ['cat', 'q0 → q1 → q2 → q3', 'accept', 'ends in q3, a final state'],
    ['car', 'q0 → q1 → q2 → q3', 'accept', 'the arrow q2 r q3 exists'],
    ['ca', 'q0 → q1 → q2', 'reject', 'q2 is not final'],
    ['cut', 'q0 → q1, stuck', 'reject', 'q1 has no arrow for u'],
    ['cart', 'q0 → … → q3, stuck', 'reject', 'q3 has no arrow for t']])}
<p>There are two ways of failing. Either there is no arrow, or the text is over too soon. The last row is a third case that people like to forget. &ldquo;Cart&rdquo; gets to the double circle, but there is still a letter left over. So no. It must have read everything and be satisfied at the very moment when nothing more comes.</p>
<h3>What sheep say</h3>
<p>The second machine from the lecture understands sheep. A b, then at least two a, then an exclamation mark. Baa! Baaaa! But not ba!. One a is too few for a sheep. The trick is an arrow that leads from a state back to itself. However many a come, it goes round in a circle.</p>
{deep('Why is the loop on q3 and not on q2?', '<p>A student asked this. Many machines accept the same language. A loop on any state reached after the first two a\'s gives /baa+!/. A loop on q1 would be wrong, since it would let "ba!" through with only one a. For every regular language there is one smallest deterministic machine, the minimal DFA.</p>')}
<p>Somebody asked why the loop is at this particular place. Think of what the machine has to remember. It has no counter. Everything it knows is in which state it is. In the third it knows: I have had two. From there on it no longer matters how many more come. If the loop were earlier, it would no longer know whether it had already had two.</p>
<p>Where do you find such machines around language? In every search box that allows a star. In the program that checks whether something is a valid email address. In the splitting of words from chapter 2.1. They are very fast because they never go back and never have to think about anything. For each letter they take one step, and at the end they know. If a task can be solved with such a machine, you shouldn&rsquo;t take anything bigger for it.</p>
{code('fsa')}
<p>In the program there is no more to it than a list of arrows. From where, which letter, where to. If there is no entry, it is out. In the last output it even says why.</p>
{note('How does this help with language? Finite state machines run tokenisers, regular expression taggers, spelling checkers and morphology (leaves maps to leaf + N + PL). Put probabilities on the arrows and you get a Markov chain, the n-gram model of step 4. Let each state also emit a word and you get the HMM.', 'tip')}
''', kw=['finite state automaton', 'FSA', 'five tuple', 'states', 'transition function', 'final state', 'accept', 'reject', 'sheep talk', 'regular expression', 'Kleene'])

K.lesson('hmm', 'The hidden Markov model', f'''
<h3>The mood behind the door</h3>
<p>Your sister is in the next room with the door closed. You can&rsquo;t see her, but you can hear her. First she hums. Then she slams a drawer. Then she hums again. You would say: happy, annoyed, happy. You never saw the mood itself. You worked it out from the sounds.</p>
<p>In doing so you used two things that you know about her. The first: which sounds belong to which mood. When she is happy, she hums a lot and seldom slams drawers. The second: how her moods follow each other. She doesn&rsquo;t switch every few seconds. If she was happy just now, she probably still is.</p>
<p>This is a hidden Markov model. The moods are hidden, and they follow one another according to fixed chances. Each mood brings out something that you can hear.</p>
<p>With labels it is just the same. The labels are hidden. After an article there often comes a thing, hardly ever a verb. And each label brings out words. A noun likes to say &ldquo;student&rdquo; or &ldquo;dog&rdquo;, never &ldquo;the&rdquo;.</p>
{fxs(
    fx('The HMM five tuple', '(<i>Q</i>, <i>A</i>, <i>O</i>, <i>B</i>, π)', '<i>Q</i> the tag states, <i>A</i> the transition table P(tag | previous tag), <i>O</i> the vocabulary of words, <i>B</i> the emission table P(word | tag), π the start probabilities.', key=True),
    fx('Joint probability of words and tags', 'P(<i>W</i>, <i>T</i>) = π(<i>t</i>₁) <i>b</i><sub><i>t</i>₁</sub>(<i>w</i>₁) ∏<sub><i>i</i>=2</sub><sup><i>n</i></sup> <i>a</i><sub><i>t</i><sub><i>i</i>−1</sub><i>t<sub>i</sub></i></sub> <i>b</i><sub><i>t<sub>i</sub></i></sub>(<i>w<sub>i</sub></i>)', 'One start, n emissions and n − 1 transitions: 2n factors in all. "We multiply the transition probability with the emission probability" at every position.', key=True))}
<p>Again five things. The labels. The table that says how one label leads to the next, A. The words. The table that says which label says which word, B. And the chances for the beginning, π.</p>
<p>The second line is the formula for the whole chapter. Walk along the sentence from left to right. At each word you multiply twice: how likely is this step from the last label, and how likely is it that this label says this word. That is all.</p>
{steps('The two assumptions that make the formula short', [
    'Markov assumption: a tag depends only on the tag before it. P(t<sub>i</sub> | t<sub>1</sub> … t<sub>i−1</sub>) ≈ P(t<sub>i</sub> | t<sub>i−1</sub>).',
    'Output independence: a word depends only on its own tag. P(w<sub>i</sub> | all tags and other words) ≈ P(w<sub>i</sub> | t<sub>i</sub>).',
    'Start from the exact chain rule P(W, T) = P(T) P(W | T).',
    'The first assumption turns P(T) into π(t₁) × a product of tag bigrams.',
    'The second turns P(W | T) into a product of emissions b<sub>t<sub>i</sub></sub>(w<sub>i</sub>). Multiply the two and regroup position by position.'])}
<p>Why do people simplify at all? Without it you would have to know for every word how likely it is after everything that has gone before, all the labels and all the words. For this you would need a book that is thicker than all the books in the world. With the simplification two tables are enough. With 45 labels the first has 45 times 45 fields, about two thousand. A person can look at that.</p>
<p>Two things have been simplified, and both are obviously not quite true. First: a label depends only on the one before it. As if your sister&rsquo;s mood depended only on the last minute and not on the fact that it is her birthday. Second: a word depends only on its own label. As if a noun said &ldquo;Francisco&rdquo; equally often whether the word before it was &ldquo;San&rdquo; or &ldquo;drink&rdquo;. It is astonishing how far you get with it in spite of that.</p>
<h3>Written out once in full</h3>
<p>The headline with the waffles has six words. So there are twelve factors, six for the steps and six for the words.</p>
{eq('P(N) P(British | N) · P(N | N) P(Left | N) · P(V | N) P(Waffles | V) · P(P | V) P(on | P) · P(N | P) P(Falkland | N) · P(N | N) P(Islands | N)')}
<p>Read it in pairs. Is N a good beginning, and does an N say &ldquo;British&rdquo;? Does an N come after an N, and does it say &ldquo;Left&rdquo;? And so on. If you only had the first of each pair, you would know what usual rows of labels look like, but you wouldn&rsquo;t have looked at the sentence. If you only had the second, you would know what each word usually is, but not that the neighbours have to go together. That was the address book from the last chapter.</p>
{table(['Machine', 'Output is attached to', 'In the HMM'], [
    ['Mealy', 'each arrow (transition)', 'not used'],
    ['Moore', 'each state', 'yes: a tag state emits a word']])}
<p>With the ticket barrier nothing came out. When automata do say something, there are two ways of building them. Either it says something while it is changing from one state to another, or it says something while it is in a state. Ours is the second kind. The mood makes the sound, not the change of mood.</p>
{note('Do not confuse an HMM with a bigram word model. In the bigram model the thing you condition on, the previous word, is visible. In the HMM it is a hidden tag, so to find tags you must search (Viterbi) or sum (forward) over them.', 'warn')}
''', kw=['hidden Markov model', 'HMM', 'five tuple', 'transition', 'emission', 'start probability', 'Markov assumption', 'output independence', 'joint probability', 'Mealy', 'Moore'])

K.lesson('valid', 'Is this HMM valid?', f'''
<h3>Does the cake add up</h3>
<p>Somebody cuts a cake and tells you: half for Anna, a third for Ben, a quarter for Carla. You add it up and get more than a whole cake. Somebody has made a mistake, and you know that before anybody has got a plate.</p>
<p>It is the same with the tables. From each state there has to be a way on, and all the chances together must make one whole cake. And whenever a label opens its mouth, some word has to come out. Those chances too must add up to 1. If this is right in every row, the model is valid.</p>
{table(['', 'to A', 'to N', 'Sum'], [
    ['π (start)', '1/2', '1/2', '1'],
    ['from A', '1/3', '2/3', '1'],
    ['from N', '1/10', '9/10', '1']])}
{table(['Emits', 'crazy', 'killer', 'clown', 'problem', 'Sum'], [
    ['A', '1', '0', '0', '0', '1'],
    ['N', '0', '1/3', '1/3', '1/3', '1']])}
<p>In class everybody had to check this with a small model. Two labels, adjective and noun. Four words that nobody will forget: crazy, killer, clown, problem.</p>
{steps('The class exercise, one line at a time', [
    'From A: 1/3 + 2/3 = 1.',
    'From N: 1/10 + 9/10 = 1.',
    'A emits only crazy, with probability 1. So b<sub>A</sub>(killer) = 0, "not because killer is a noun, but because A already spends all its probability on crazy".',
    'N emits killer, clown and problem at 1/3 each, which is 1. So b<sub>N</sub>(crazy) = 0.',
    'Start: 1/2 + 1/2 = 1. Every row sums to 1, so the HMM is valid.'])}
<p>The fourth line needs a second look. Why can&rsquo;t the A say &ldquo;killer&rdquo;? You might answer: because killer is a noun. But the model doesn&rsquo;t know that. It is only a table. The A has given the entire cake to &ldquo;crazy&rdquo;. There is nothing left for the others. That is a different reason, and in the exam it is the right one.</p>
{code('valid')}
<p>The program does the adding up with fractions instead of decimals. Otherwise 1/10 and 9/10 would sometimes give 0.9999999, and you would look for a mistake that isn&rsquo;t there.</p>
{note('Exam questions often hide one cell. Fill it with 1 minus the rest of its row (problem G2). The rows are what sum to 1, never the columns: P(N | A) + P(N | N) = 2/3 + 9/10 is not 1 and does not need to be.', 'exam')}
<p>This note says something that gives you points. If one field in the table is hidden, you can work it out: one minus the rest of the row. And always go across, never down. Each row is its own cake. If you add up two pieces from two different cakes, it doesn&rsquo;t mean anything.</p>
''', kw=['valid HMM', 'rows sum to one', 'killer clown', 'crazy', 'missing cell', 'stochastic matrix'])

K.lesson('train', 'Training an HMM is counting', f'''
<h3>The birdwatcher with three lists</h3>
<p>Somebody has been watching the bird table every morning for a year. They keep three lists. Which bird comes first in the morning? Which comes after which? And what does each one eat? After a year they can tell you: robins usually come first. After the robin there is often a tit. Tits take sunflower seeds nine times out of ten.</p>
<p>They didn&rsquo;t have to calculate anything complicated. Making strokes and dividing at the end was enough.</p>
<p>An HMM is trained in the same way. Somebody gives you sentences on which the labels are already stuck, and you keep three lists.</p>
{fxs(
    fx('Start', 'π(<i>t</i>) = ' + frac('C(sentences starting with <i>t</i>)', 'number of sentences'), ''),
    fx('Transition', '<i>a</i>(<i>t</i> → <i>u</i>) = ' + frac('C(<i>t u</i>)', 'C(<i>t</i> followed by any tag)'), 'The tag bigram MLE.', key=True),
    fx('Emission', '<i>b</i>(<i>w</i> | <i>t</i>) = ' + frac('C(<i>w</i> tagged <i>t</i>)', 'C(<i>t</i>)'), 'A unigram model of words for each tag.', key=True))}
<p>With which label do sentences begin? Which label comes after which? And which word does each label say? This is the innkeeper&rsquo;s tip book from chapter 4.1. Only there it was words after words, and here it is labels after labels.</p>
{viz('hmmtrain')}
<p>In the animation there are five small sentences. Look at the counts first, then switch to the probabilities. Each row is divided by its own sum. Then add &ldquo;fish/N fish/N&rdquo; at the bottom. Up to now an N had never followed an N, and in this field there was a 0. Now something is there, and the others in the row have had to give up a little.</p>
{steps('Problem G5 by hand', [
    'Corpus: they/N can/M fish/V · they/N fish/V · fish/N can/M swim/V · they/N can/V fish/N · swim/V.',
    'Start tags: N four times, V once. π = (N 4/5, V 1/5).',
    'Tag bigrams: N M 2, N V 2, M V 2, V N 1. Out of N there are 4, so a(N → M) = a(N → V) = 1/2. a(M → V) = 1 and a(V → N) = 1.',
    'Emissions: N is they 3 and fish 2 (5 in all), M is can 2, V is fish 2, swim 2 and can 1 (5 in all).',
    'b<sub>N</sub>: they 3/5, fish 2/5. b<sub>M</sub>(can) = 1. b<sub>V</sub>: fish 2/5, swim 2/5, can 1/5.',
    'Read the zeros: N never followed N, so "fish fish" as N N gets probability 0. Real taggers smooth A and B, exactly as in chapter 4.3.'])}
<p>Do it once by hand, with three small tables on paper. A tip: with the transitions count only the labels after which something still comes. An N at the end of a sentence has nothing after it and doesn&rsquo;t count there. But it does count for the words, because it said something. This is why there is a 4 at the bottom one time and a 5 the other. Many points are lost here.</p>
{code('train')}
<p>Compare the output with your paper. &ldquo;N:fish 0.4, N:they 0.6&rdquo;. Two fifths and three fifths.</p>
<p>And look for the zeros. No N ever came after an N. So the sentence &ldquo;fish fish&rdquo; is impossible for this model, with two nouns. But every child knows &ldquo;fish soup&rdquo;. You know the illness, and you know the medicine too, it is in chapter 4.3.</p>
{deep('Training without tags', '<p>If you have only raw text, the Baum-Welch algorithm (an instance of expectation maximisation) guesses tag counts from the forward and backward probabilities, re-estimates A and B from those soft counts, and repeats. Each round cannot lower the likelihood of the text, but it can stop at a poor local optimum, and the hidden states it finds need not match linguists\' tags.</p>')}
<p>This box answers the question of whether it works without labels. It does, a little. You start with guessed tables, see how well they fit, make them a bit better and go on in this way. But nobody tells the machine that it is supposed to find nouns. Perhaps it also discovers &ldquo;words that often stand at the beginning&rdquo;. This isn&rsquo;t wrong. It just isn&rsquo;t what you wanted.</p>
''', kw=['training', 'MLE', 'counting', 'start probability', 'transition count', 'emission count', 'zeros', 'smoothing', 'Baum-Welch', 'EM'])

K.lesson('score', 'Scoring every tag sequence', f'''
<h3>All four ways once through</h3>
<p>You could compare it with a detective who has four suspects. For each of them they tell the whole story from the beginning: could it have been like that, and how likely is it? With three of them they come across something impossible in the middle. One of them was in prison at the time. The story is over, however well the rest fits. So one is left.</p>
<p>Now you have a finished model and a sentence with two words: killer clown. Is the first an adjective or a noun? And the second? There are two labels for two words, so four rows. That is so few that you simply try them all.</p>
{table(['Tags', 'π · b(killer) · a · b(clown)', 'P(W, T)'], [
    ['A A', '0.25 × 0 × 0 × 0', '0'],
    ['A N', '0.25 × 0 × 1.0 × 0.4', '0'],
    ['N A', '0.75 × 0.3 × 0.5 × 0', '0'],
    ['N N', '0.75 × 0.3 × 0.5 × 0.4', '<b>0.045</b>']])}
<p>Three of the four have a 0 in them. The A says neither of the two words, so every row with an A in it is dead. This is a good habit for the exam: look for the zeros first and cross them out. After that there is often only one left, and you save yourself half of the calculation.</p>
<p>What is left is noun, noun. A clown who is a killer. 0.75 times 0.3 times 0.5 times 0.4 makes 0.045.</p>
{code('joint')}
<p>The function goes along the row. First the beginning and the first word. Then for each further word one step and one word. With two words that is four factors, with six it would be twelve.</p>
{note('Two different killer clown HMMs appear in the deck. Slides 23 and 24 give P(killer clown, N N) = 1/2 × 1/3 × 9/10 × 1/3 = 0.05. Slide 27 gives 0.045. Same winner, different number. Always use the tables the question gives you (problem G4).', 'warn')}
<p>It is annoying that there are two different models with the same clown in the slides. The answer is the same, but not the number. Whoever learned 0.05 by heart and writes it down for the other table gets no points. Don&rsquo;t learn the numbers, learn the way.</p>
{scene('reading a shipping label', '<p>A warehouse scanner reads "ORANGE BOX 12". Is ORANGE a colour (adjective) or a fruit (noun)? A small HMM trained on past labels scores both tag paths. Adjective then noun then number is common on labels, noun noun number is rarer, so the scanner files it under colour. With two or three words, scoring every path is instant. With a 25 word sentence and 45 tags it would never finish, which is the subject of the next chapter.</p>')}
<p>At the end of this scene there is the actual problem. With two words you can try everything. With 25 words and 45 labels it would take longer than the universe has existed. In the next chapter you will see a trick that does the same work in a fraction of a second.</p>
{ladder(
    '<p>Hidden tags walk from one to the next, and each tag says a word. Multiply the chance of each step and each word, and pick the walk with the biggest result.</p>',
    '<p>An HMM is (Q, A, O, B, π). P(W, T) is a product of 2n factors. Train by counting. Check that each row sums to 1. For tiny inputs, enumerate all q<sup>n</sup> sequences.</p>',
    '<p>The HMM is a generative model of P(W, T) with a first order Markov chain over hidden states and conditionally independent emissions. Supervised MLE is closed form. Unsupervised training uses Baum-Welch. Inference is dynamic programming over the trellis.</p>',
    '<p>HMMs are the simplest dynamic Bayesian networks. Extensions include higher order HMMs (TnT), factorial and hierarchical HMMs, and neural HMMs where emissions come from a network. Linear chain CRFs are their discriminative counterpart.</p>')}
<h3>A second example: the bell ringer of Banská Štiavnica</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Slovak mining town of Banská Štiavnica, Vendelín has a room below the old lookout tower. From there he can&rsquo;t see the weather. The window looks out on a wall. But through the pipe he hears what his colleague Hedviga is doing at the top. Clattering means that she is folding up the deckchair. Silence means that she is reading. A creak: she has opened the big shutter to have a look.</p>
<p>He has to write the weather in the book every hour. In the first weeks he climbed up each time, 144 steps. Then he had had enough of it.</p>
<p>He began to write things down. When the sun is shining, she reads eight times out of ten. When it is raining, she never sits in the deckchair, of course. When there is a thunderstorm coming, the shutter creaks nearly every time. And on another page: after sun there usually comes sun again. After a thunderstorm rain. After rain anything.</p>
<p>One Tuesday he hears: silence, silence, creak, clatter. The silence is easy. The creak on its own could be anything, sometimes she only opens the shutter because it is stuffy. But then the clatter. He looks at his second page. Sun, sun, thunderstorm, rain. That would fit together. Sun, sun, sun, rain would be possible too. He multiplies it out on the edge of the newspaper. The first is about four times as large.</p>
<p>He writes &ldquo;15:00 thunderstorm&rdquo; in the book. In the evening Hedviga comes down soaked. &ldquo;Did you see it?&rdquo; she asks. &ldquo;Heard,&rdquo; says Vendelín.</p>
<p>In winter it no longer works. There is no deckchair in winter. He makes new strokes from the beginning, a new first page. The second page he keeps. &ldquo;The weather is still doing what it always did,&rdquo; he says. &ldquo;It&rsquo;s only you who&rsquo;s doing something different.&rdquo;</p>
<h3>A wrong belief: the hidden states are really in the sentence</h3>
<p>You easily start to believe that the N is somewhere in the word, like a stone in a cherry. But it is an assumption that people have made because it is useful. In the model there is no idea of what a noun is. N is a row in a table. If you called it &ldquo;Tuesday&rdquo;, all the results would be the same. And for the model your sister&rsquo;s mood is likewise nothing but a name for &ldquo;the time during which humming happens more often&rdquo;. This isn&rsquo;t a fault. You only shouldn&rsquo;t read more into it than there is.</p>
<h3>What you should take with you</h3>
<p>A finite automaton knows only what situation it is in, and it says yes if it has read everything and ends up in a satisfied state. If you put chances on the arrows and let each state say words, you have a hidden Markov model. You train it by making strokes in three lists. Each row must add up to 1, always across. And the value of a row of labels is a product of steps and words, two factors for each word.</p>
<p>Something for today: listen to somebody in the next room for five minutes. Write down the sounds, and next to them what you think they are doing. Then ask yourself for each of them: did I know it from the sound, or from what they were doing before.</p>
''', kw=['enumeration', 'score tag sequence', 'killer clown', 'slide 27', 'zero emission', 'two HMMs'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In an FSA, a double circle marks', ['The start state', 'A final (accepting) state', 'A dead state', 'A loop'], 1,
       'Where may the machine stop?', 'Strings are accepted only if they end in one of these.')
K.quiz('e', 'The cat and car FSA reads "ca". The result is', ['Accept', 'Reject, q2 is not final', 'Reject, no arrow for a', 'It loops forever'], 1,
       'Where does it stop?', 'It reaches q2, which is not a final state.')
K.quiz('e', 'Which regular expression matches sheep talk?', ['/ba+!/', '/baa+!/', '/b+a!/', '/(ba)+!/'], 1,
       'At least two a\'s.', 'b, a, then one or more extra a\'s, then !.')
K.quiz('e', 'In an HMM, which part is hidden?', ['The words', 'The tags', 'The vocabulary', 'The number of states'], 1,
       'What must we infer?', 'We observe words and infer the tags that generated them.')
K.quiz('m', 'P(British | N) is', ['A transition probability', 'An emission probability', 'A start probability', 'A perplexity'], 1,
       'Word given tag.', 'It is the probability that tag N emits the word British.')
K.quiz('m', 'How many factors does P(W, T) have for a 7 word sentence?', ['7', '13', '14', '49'], 2,
       '1 start, n emissions, n − 1 transitions.', '1 + 7 + 6 = 14 = 2n.')
K.quiz('m', 'An HMM is closest to which kind of machine?', ['A Mealy machine', 'A probabilistic Moore machine', 'A Turing machine', 'A stack machine'], 1,
       'Is output on states or on arrows?', 'Each tag state emits a word.')
K.quiz('m', 'In the slide 24 HMM, why is b<sub>A</sub>(killer) = 0?', ['Killer is a noun', 'A spends all its emission probability on crazy', 'Killer is rare', 'A is never a start state'], 1,
       'Rows sum to 1.', 'A emits crazy with probability 1, so nothing is left for other words.')
K.quiz('m', 'Which sums to 1 in a valid HMM?', ['Each column of A', 'Each row of A and each row of B', 'The diagonal of A', 'All of B together'], 1,
       'Outgoing from each state.', 'Transitions out of a state and emissions from a state are each a distribution.')
K.quiz('h', 'From G5, a(N → N) = 0. What happens to "fish fish" tagged N N?', ['It gets a small probability', 'It gets probability 0 until A is smoothed', 'It is rejected by the FSA', 'It becomes N V'], 1,
       'Any zero factor.', 'One zero factor makes the whole product 0. Smoothing fixes this.')
K.quiz('h', 'Which assumption lets us write P(W | T) as a product of b<sub>t<sub>i</sub></sub>(w<sub>i</sub>)?', ['Markov assumption', 'Output independence', 'Zipf\'s law', 'Bayes rule'], 1,
       'Words depend on what?', 'Each word depends only on its own tag.')
K.quiz('x', 'A loop on q1 reading a in the sheep machine would', ['Accept the same language', 'Also accept "ba!"', 'Reject everything', 'Accept "b!"'], 1,
       'How many a\'s are then required?', 'It lets a string with only one a reach the ! arrow, so "ba!" would be accepted, which is wrong.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many factors does the HMM joint probability have for a 5 word sentence?', '10', '1 start, n emissions, n − 1 transitions.',
       ['Start: 1 factor.', 'Emissions: 5. Transitions: 4.', eq('1 + 5 + 4 = 10 = 2 × 5')], check=10, tol=0.01)
K.calc('e', 'P(A | N) = 1/10. What is P(N | N) in a two tag HMM? Give a decimal.', '0.9', 'Outgoing arcs sum to 1.',
       ['Out of N the only tags are A and N.', 'P(A | N) + P(N | N) = 1.', eq('P(N | N) = 1 − 0.1 = 0.9')], check=0.9, tol=0.001)
K.calc('e', 'Problem H3: an FSA accepts (he or she) then (is or was) then (happy or sad). How many sentences does it accept?', '8', 'Each step chooses one of two words.',
       ['Step 1: 2 choices.', 'Step 2: 2 choices. Step 3: 2 choices.', eq('2 × 2 × 2 = 8')], check=8, tol=0.01)
K.calc('m', 'Slide 27 HMM: π<sub>N</sub> = 0.75, b<sub>N</sub>(killer) = 0.3, a<sub>NN</sub> = 0.5, b<sub>N</sub>(clown) = 0.4. What is P(killer clown, N N)? Three decimals.', '0.045', 'Start, emit, move, emit.',
       ['π<sub>N</sub> × b<sub>N</sub>(killer) = 0.75 × 0.3 = 0.225.', '× a<sub>NN</sub> = 0.225 × 0.5 = 0.1125.', eq('× b<sub>N</sub>(clown) = 0.1125 × 0.4 = 0.045')], check=0.045, tol=0.0005)
K.calc('m', 'Slide 24 HMM: π<sub>N</sub> = 1/2, b<sub>N</sub>(killer) = 1/3, a<sub>NN</sub> = 9/10, b<sub>N</sub>(clown) = 1/3. What is P(killer clown, N N)? Two decimals.', '0.05', 'Multiply the four fractions.',
       ['1/2 × 1/3 = 1/6.', '1/6 × 9/10 = 9/60 = 3/20.', eq('3/20 × 1/3 = 1/20 = 0.05')], check=0.05, tol=0.0005)
K.calc('m', 'Problem G3, slide 24 HMM: score "crazy clown" as A N. π<sub>A</sub> = 1/2, b<sub>A</sub>(crazy) = 1, a<sub>AN</sub> = 2/3, b<sub>N</sub>(clown) = 1/3. Four decimals.', '0.1111', 'Only A N survives.',
       ['1/2 × 1 = 1/2.', '1/2 × 2/3 = 1/3.', eq('1/3 × 1/3 = 1/9 = 0.1111')], check=1 / 9, tol=0.0001)
K.calc('m', 'Problem G5: in the corpus, tag V is used 5 times and emits fish twice. What is b<sub>V</sub>(fish)?', '0.4', 'Count of (V, fish) over count of V.',
       ['C(fish tagged V) = 2.', 'C(V) = 5.', eq('2 ÷ 5 = 0.4')], check=0.4, tol=0.001)
K.calc('h', 'With the G5 tables, score they/N can/M fish/V. π<sub>N</sub> = 4/5, b<sub>N</sub>(they) = 3/5, a(N → M) = 1/2, b<sub>M</sub>(can) = 1, a(M → V) = 1, b<sub>V</sub>(fish) = 2/5. Three decimals.', '0.096', 'Six factors.',
       ['4/5 × 3/5 = 12/25.', '× 1/2 × 1 = 6/25.', '× 1 × 2/5 = 12/125.', eq('12/125 = 0.096')], check=0.096, tol=0.0005)
K.calc('h', 'Problem H8 shares every factor except these. Reading N N V P: 0.3 × 0.01 × 0.4 × 0.001 × 0.4. Reading N V N P: 0.4 × 0.02 × 0.5 × 0.005 × 0.3. How many times more likely is N V N P N N? One decimal.', '12.5', 'Compute both middle products and divide.',
       ['N N V P: 0.3 × 0.01 × 0.4 × 0.001 × 0.4 = 4.8 × 10⁻⁷.', 'N V N P: 0.4 × 0.02 × 0.5 × 0.005 × 0.3 = 6.0 × 10⁻⁶.', 'The shared start and tail cancel in the ratio.', eq('6.0 × 10⁻⁶ ÷ 4.8 × 10⁻⁷ = 12.5')], check=12.5, tol=0.01)
K.calc('h', 'How many strings of length 6 or less does the sheep machine /baa+!/ accept?', '3', 'The shortest is baa!.',
       ['Accepted strings are b, then k ≥ 2 a\'s, then !, so length k + 2.', 'Length ≤ 6 means k ≤ 4, so k = 2, 3 or 4.', eq('baa!, baaa!, baaaa!: 3 strings')], check=3, tol=0.01)
K.calc('x', 'An HMM has 45 tags and a vocabulary of 10,000 words. How many free parameters do π, A and B have together (each distribution sums to 1)?', '451979', 'Each distribution of size k has k − 1 free values.',
       ['π: 45 − 1 = 44.', 'A: 45 rows × 44 = 1,980.', 'B: 45 rows × 9,999 = 449,955.', eq('44 + 1,980 + 449,955 = 451,979')], check=451979, tol=0.5)

# ---------------------------------------------------------------- assignments
K.assign('runfsa', 'e', 'Run a finite state automaton',
         '<p>Write <code>accepts(delta, final, s)</code>. delta is a dict from (state, symbol) to the next state, final is a set of final states, the start state is "q0" and s is a string read one character at a time. Return True only if every character has an arrow and the last state is final.</p>',
         '''
def accepts(delta, final, s):
    # your code here
    pass
''', [('accepts({("q0", "c"): "q1", ("q1", "a"): "q2", ("q2", "t"): "q3", ("q2", "r"): "q3"}, {"q3"}, "car")', True),
      ('accepts({("q0", "c"): "q1", ("q1", "a"): "q2", ("q2", "t"): "q3"}, {"q3"}, "ca")', False),
      ('accepts({("q0", "b"): "q1", ("q1", "a"): "q2", ("q2", "a"): "q3", ("q3", "a"): "q3", ("q3", "!"): "q4"}, {"q4"}, "baaaa!")', True),
      ('accepts({("q0", "b"): "q1", ("q1", "a"): "q2", ("q2", "a"): "q3", ("q3", "a"): "q3", ("q3", "!"): "q4"}, {"q4"}, "ba!")', False)],
         '''
def accepts(delta, final, s):
    state = "q0"
    for ch in s:
        if (state, ch) not in delta:
            return False
        state = delta[(state, ch)]
    return state in final
''', 'Stop with False as soon as an arrow is missing.', '<p>Both failure modes appear in the tests: "ca" ends in a non final state and "ba!" gets stuck.</p>')
K.assign('jointp', 'm', 'The HMM joint probability',
         '<p>Write <code>joint(pi, A, B, words, tags)</code> that returns P(words, tags) rounded to 6 decimals. pi maps tag to probability, A[t][u] is P(u | t) and B[t] maps words to P(word | t). A word missing from B[t] has probability 0.</p>',
         '''
def joint(pi, A, B, words, tags):
    # your code here
    pass
''', [('joint({"A": 0.25, "N": 0.75}, {"A": {"A": 0, "N": 1}, "N": {"A": 0.5, "N": 0.5}}, {"A": {}, "N": {"killer": 0.3, "clown": 0.4}}, ["killer", "clown"], ["N", "N"])', 0.045),
      ('joint({"A": 0.25, "N": 0.75}, {"A": {"A": 0, "N": 1}, "N": {"A": 0.5, "N": 0.5}}, {"A": {}, "N": {"killer": 0.3, "clown": 0.4}}, ["killer", "clown"], ["N", "A"])', 0.0),
      ('joint({"N": 0.8, "M": 0, "V": 0.2}, {"N": {"N": 0, "M": 0.5, "V": 0.5}, "M": {"N": 0, "M": 0, "V": 1}, "V": {"N": 1, "M": 0, "V": 0}}, {"N": {"they": 0.6, "fish": 0.4}, "M": {"can": 1}, "V": {"fish": 0.4, "swim": 0.4, "can": 0.2}}, ["they", "can", "fish"], ["N", "M", "V"])', 0.096)],
         '''
def joint(pi, A, B, words, tags):
    p = pi[tags[0]] * B[tags[0]].get(words[0], 0)
    for i in range(1, len(words)):
        p *= A[tags[i - 1]][tags[i]] * B[tags[i]].get(words[i], 0)
    return round(p, 6)
''', 'Start with pi times the first emission, then multiply a transition and an emission for each later word.', '<p>The third test is problem G7\'s winning path, 12/125.</p>')
K.assign('trainhmm', 'm', 'Train the start and transition tables',
         '<p>Write <code>train(sents)</code>. sents is a list of sentences of (word, tag) pairs. Return (pi, A) where pi maps each start tag to its share of sentences and A maps the string "t u" to C(t u) ÷ C(t followed by any tag). Round every value to 4 decimals.</p>',
         '''
def train(sents):
    # your code here
    pass
''', [('train([[("they", "N"), ("can", "M"), ("fish", "V")], [("they", "N"), ("fish", "V")], [("fish", "N"), ("can", "M"), ("swim", "V")], [("they", "N"), ("can", "V"), ("fish", "N")], [("swim", "V")]])',
       ({'N': 0.8, 'V': 0.2}, {'N M': 0.5, 'M V': 1.0, 'N V': 0.5, 'V N': 1.0})),
      ('train([[("a", "D"), ("dog", "N")], [("dogs", "N")]])', ({'D': 0.5, 'N': 0.5}, {'D N': 1.0}))],
         '''
from collections import Counter

def train(sents):
    start, pair, out = Counter(), Counter(), Counter()
    for s in sents:
        start[s[0][1]] += 1
        for (_, a), (_, b) in zip(s, s[1:]):
            pair[(a, b)] += 1
            out[a] += 1
    pi = {t: round(c / len(sents), 4) for t, c in start.items()}
    A = {a + " " + b: round(c / out[a], 4) for (a, b), c in pair.items()}
    return (pi, A)
''', 'Count transitions out of each tag, not the total uses of the tag. The last tag of a sentence has no transition.', '<p>This is problem G5. The single word sentence "swim/V" adds a start but no transition.</p>')

K.must('FSA', 'Five tuple (Q, Σ, q0, δ, F). Accept only if every symbol has an arrow and the machine ends in a final state. Sheep talk is /baa+!/.')
K.must('HMM', 'Five tuple (Q, A, O, B, π). Tags are hidden, words are observed. A probabilistic Moore machine: states emit words.')
K.must('Joint probability', 'P(W, T) = π(t1) b(w1 | t1) × product over i ≥ 2 of a(t(i−1) → ti) b(wi | ti). 2n factors. Markov and output independence assumptions.')
K.must('Validity', 'Each row of A, each row of B and π sums to 1. A missing cell is 1 minus the rest of its row.')
K.must('Training', 'Count starts, tag bigrams and (tag, word) pairs, then divide by row totals. Zeros need smoothing.')

T = K.topic(
    slug='hmm', topic='hmm', step=(5, 'Tagging and syntax', 'nlp-syntax', 'Tag every word with its part of speech using HMMs and Viterbi, mark chunks and names with IOB, and draw constituency and dependency trees.', 'College and masters'),
    title='Finite state machines and the HMM', short='FSA and HMM', badge='5.2', minutes=45,
    lead='Run strings through a finite state automaton, add probabilities to get a hidden Markov model, check that it is valid, train it by counting and score every tag sequence.',
    desc='The FSA five tuple with the cat and car machine and sheep talk, the HMM five tuple with its two assumptions, Mealy and Moore machines, the joint probability of British Left Waffles, the killer clown validity check, training by counting with problem G5, and scoring all tag sequences.',
    summary='FSAs, the HMM five tuple, the joint probability, validity checks, training by counting and enumeration.',
    keywords=['FSA', 'finite state automaton', 'HMM', 'transition', 'emission', 'Moore machine', 'killer clown', 'training'],
    recap='<p>An FSA accepts or rejects strings by following arrows. An HMM adds probabilities: hidden tags move with transition probabilities and emit words with emission probabilities. Every row sums to 1, training is counting, and a tag sequence scores the product of 2n factors.</p>')
