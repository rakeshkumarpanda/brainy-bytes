# Chapter 5.3: decoding with Viterbi and the forward algorithm. Source: lecture 9 (POS deck slides 25 to 30: the
# decoding objective, q to the power T, the Viterbi idea "use the best path until here"), the class questions on ties and
# on trigram HMMs, the notes' three tag "they can fish" model, and problems G6 to G10 and H8.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

HMM = r'''tags = ["N", "M", "V"]
pi = {"N": 0.7, "M": 0.1, "V": 0.2}
A = {"N": {"N": 0.2, "M": 0.4, "V": 0.4}, "M": {"N": 0.1, "M": 0.0, "V": 0.9}, "V": {"N": 0.6, "M": 0.1, "V": 0.3}}
B = {"N": {"they": 0.3, "can": 0.2, "fish": 0.5}, "M": {"can": 1.0}, "V": {"can": 0.3, "fish": 0.7}}
'''

K.code('brute', r'''
# Brute force: score every one of the 3 ** 3 = 27 tag sequences
from itertools import product
''' + HMM + r'''
words = ["they", "can", "fish"]
scores = []
for T in product(tags, repeat=3):
    p = pi[T[0]] * B[T[0]].get(words[0], 0)
    for i in (1, 2):
        p *= A[T[i - 1]][T[i]] * B[T[i]].get(words[i], 0)
    if p > 0:
        scores.append((round(p, 6), " ".join(T)))
print(len(scores), "of 27 sequences are non zero")
print(sorted(scores, reverse=True))
''')

K.code('viterbi', r'''
# Viterbi: one best score and one back pointer per (word, tag) cell
''' + HMM + r'''
words = ["they", "can", "fish"]
v = [{t: pi[t] * B[t].get(words[0], 0) for t in tags}]
back = [{}]
for w in words[1:]:
    col, bp = {}, {}
    for t in tags:
        best = max(tags, key=lambda s: v[-1][s] * A[s][t])
        col[t] = v[-1][best] * A[best][t] * B[t].get(w, 0)
        bp[t] = best
    v.append(col)
    back.append(bp)
last = max(tags, key=lambda t: v[-1][t])
path = [last]
for bp in reversed(back[1:]):
    path.insert(0, bp[path[0]])
print("columns:", [{t: round(x, 5) for t, x in c.items()} for c in v])
print("best path:", path, " probability:", round(v[-1][last], 5))
''')

K.code('forward', r'''
# Forward: the same table with sum in place of max gives P(words)
''' + HMM + r'''
words = ["they", "can", "fish"]
alpha = {t: pi[t] * B[t].get(words[0], 0) for t in tags}
for w in words[1:]:
    alpha = {t: sum(alpha[s] * A[s][t] for s in tags) * B[t].get(w, 0) for t in tags}
pw = sum(alpha.values())
print("last column:", {t: round(x, 6) for t, x in alpha.items()})
print("P(they can fish) =", round(pw, 6))
print("P(N M V | words) =", round(0.05292 / pw, 4))
''')

K.code('size', r'''
# Paths that brute force must score against Viterbi steps
for q, T in [(2, 4), (12, 10), (45, 25), (87, 10)]:
    print("q =", q, " T =", T, "  sequences:", "%.3e" % q ** T, "  Viterbi steps:", T * q * q)
''')

K.lesson('brute', 'Why brute force fails', f'''
<h3>All the ways to grandma&rsquo;s</h3>
<p>You want to go to your grandmother&rsquo;s. Between you and her there are 25 villages, and in each village there are 45 streets that you could take. You want the shortest way. The most thorough method would be to drive every possible way once and write down how long it took.</p>
<p>45 times 45 times 45, twenty-five times in a row. That is a two with 41 more digits. If you drove a thousand million of these ways every second, you wouldn&rsquo;t have finished before the last star had gone out. Your grandmother would have been waiting for quite a while.</p>
<p>It is the same with labels. In each of the 25 words of a newspaper sentence one of 45 labels can be right. Whoever wants the best row and tries out all of them never finishes.</p>
{fxs(fx('The decoding objective', '<i>T̂</i> = argmax<sub><i>t</i>₁ … <i>t<sub>n</sub></i></sub> ∏<sub><i>i</i></sub> P(<i>w<sub>i</sub></i> | <i>t<sub>i</sub></i>) · P(<i>t<sub>i</sub></i> | <i>t</i><sub><i>i</i>−1</sub>)', 'The first factor is the emission, the second the transition. P(t₁ | t₀) means the start probability π(t₁).', key=True))}
<p>What we are looking for is in this formula. For each word the word itself and the step from the label before. Everything multiplied, and the largest wins. You know this from the last chapter. The only question is how to find the largest without looking at all of them.</p>
{viz('searchsize')}
<p>Move the two controls. The bar for trying everything shoots up, and note that the scale is already squashed. Each line up means ten times more. The bar for the clever way hardly moves. Go to two labels and two words. There it doesn&rsquo;t matter, and that is why you could simply write down all four with the killer clown.</p>
{table(['q (tags)', 'T (words)', 'Sequences q<sup>T</sup>', 'Viterbi steps T × q²'], [
    ['2', '4', '16', '16'],
    ['12', '10', '6.19 × 10¹⁰', '1,440'],
    ['45', '25', '2.14 × 10⁴¹', '50,625'],
    ['87', '10', '2.48 × 10¹⁹', '75,690']])}
{code('size')}
<p>In the last column there is the number of steps that the clever method needs. 50,625. Your phone does that before you have taken your finger off the screen.</p>
{code('brute')}
<p>And here once the silly way, so that we have something to compare with later. &ldquo;They can fish&rdquo; with three labels makes 27 rows. 21 of them are 0. Only six are alive. The machine has worked them all out to the very end, even those that were already dead at the first word. That is as if you turned into a street that is closed and then thought about where you would go afterwards.</p>
''', kw=['brute force', 'search space', 'q to the T', 'exponential', 'decoding objective', 'argmax', 'Penn Treebank 45 tags', 'Brown 87 tags'])

K.lesson('viterbi', 'The Viterbi algorithm', f'''
<h3>The best way to the crossroads</h3>
<p>Here is the idea. Think about the journey to your grandmother&rsquo;s once more. Whichever way you take, at some point you will have to go through one of the streets in village number 12. Let&rsquo;s say through the Mill Lane. There are thousands of ways to get to the Mill Lane. One of them is the shortest.</p>
<p>And now comes the decisive thing. The rest of the journey, from the Mill Lane to your grandmother&rsquo;s, doesn&rsquo;t care how you got to the Mill Lane. It is always equally long. So you can forget all the thousands of ways except for the shortest one. They will never win any more.</p>
<p>You do this for each of the 45 streets. So you only have 45 ways in your hand, and not a million. Then you drive one village further and do the same again. The professor said: if you have come this far, there is a best way up to here. When you go further, use it. Don&rsquo;t start all over again.</p>
<p>Andrew Viterbi wrote this down in 1967, actually in order to make out radio signals that had been disturbed. It is in every mobile phone and was used for talking to space probes.</p>
{fxs(
    fx('Viterbi recursion', '<i>v</i><sub>1</sub>(<i>j</i>) = π<sub><i>j</i></sub> <i>b<sub>j</sub></i>(<i>w</i>₁) &nbsp; &nbsp; <i>v<sub>t</sub></i>(<i>j</i>) = max<sub><i>i</i></sub> <i>v</i><sub><i>t</i>−1</sub>(<i>i</i>) · <i>a<sub>ij</sub></i> · <i>b<sub>j</sub></i>(<i>w<sub>t</sub></i>)', '<i>v<sub>t</sub></i>(<i>j</i>) is the probability of the best tag path that ends in tag <i>j</i> after reading <i>t</i> words. Store the winning <i>i</i> as a back pointer.', key=True),
    fx('Cost', 'O(<i>T</i> · <i>q</i>²) time, &nbsp; O(<i>T</i> · <i>q</i>) memory', 'For each of T positions and q tags, compare q predecessors.'))}
<p>Read the formula like this: to reach label j at word t, look at all the labels that you could have come from. For each of them: how good was I there, times the step from there to here. Take the largest. Multiply by how well the word fits. And remember where you came from. This little note is called a back pointer.</p>
<h3>The model for the three words</h3>
{table(['π', 'N 0.7', 'M 0.1', 'V 0.2'], [])}
{table(['A (from ↓, to →)', 'N', 'M', 'V'], [['N', '0.2', '0.4', '0.4'], ['M', '0.1', '0', '0.9'], ['V', '0.6', '0.1', '0.3']])}
{table(['B', 'they', 'can', 'fish'], [['N', '0.3', '0.2', '0.5'], ['M', '0', '1.0', '0'], ['V', '0', '0.3', '0.7']])}
<p>Three labels: thing, helping verb, action. The first table says how things begin. The second how one label leads to the next. After M there nearly always comes a V, 0.9. The third which label says which word. &ldquo;Can&rdquo; is always there with M, sometimes a thing (the tin) and sometimes an action (to put into tins).</p>
<p>Take these three tables and write them on a piece of paper. Then put it next to you, because you will need it now.</p>
{viz('viterbi')}
<p>Press Play, and it fills in one column after the other. The words are at the top, the labels on the left. In each box you see a number and an arrow back. At the end, when all the boxes are full, the best way lights up.</p>
<p>While it is filling in, watch one single box, the V in the last column. Three arrows could lead to it. The animation compares them and keeps only the thickest. The two others are gone for good. This is the moment when the work is saved. If the sentence had ten more words, those two ways would never be thought about again, and nor would all their continuations.</p>
{steps('Viterbi for "they can fish"', [
    'they: v₁(N) = 0.7 × 0.3 = 0.21. v₁(M) = 0.1 × 0 = 0. v₁(V) = 0.2 × 0 = 0.',
    'can, N: 0.21 × 0.2 = 0.042, × b<sub>N</sub>(can) 0.2 = 0.0084. Back pointer N.',
    'can, M: 0.21 × 0.4 = 0.084, × 1.0 = 0.084. Back pointer N.',
    'can, V: 0.21 × 0.4 = 0.084, × 0.3 = 0.0252. Back pointer N.',
    'fish, N: candidates 0.0084 × 0.2 = 0.00168, 0.084 × 0.1 = 0.0084, 0.0252 × 0.6 = 0.01512. Best from V, × 0.5 = 0.00756.',
    'fish, M: b<sub>M</sub>(fish) = 0, so 0.',
    'fish, V: candidates 0.0084 × 0.4 = 0.00336, 0.084 × 0.9 = 0.0756, 0.0252 × 0.3 = 0.00756. Best from M, × 0.7 = 0.05292.',
    'The largest final cell is V with 0.05292. Follow the back pointers: V ← M ← N.',
    eq('they/N can/M fish/V, P = 0.05292')])}
<p>Do it along with it. The first column is simple: beginning times word. Only N survives, 0.21, because neither M nor V ever says &ldquo;they&rdquo;.</p>
<p>In the second column there is therefore only one box from which you can come. All the arrows go back to N. M has 0.084, because &ldquo;can&rdquo; fits it so well.</p>
<p>The third is where it gets interesting. Now there are three boxes from which you can come. For the N at the end: from N it would be 0.00168, from M 0.0084, from V 0.01512. The V wins. You put them in tins, namely fish. Then times 0.5, because fish is quite usual as a thing. 0.00756. For the V at the end the M wins with a big lead, 0.0756, and then times 0.7. 0.05292.</p>
<p>This is the largest number in the last column. Now go back along the arrows. V came from M, and M came from N. So: they are able to fish. The same answer as with the 27, and the same number.</p>
{code('viterbi')}
<h3>Is this really always right</h3>
<p>It is easy to believe, but it can also be proved. And the proof is short enough for you to tell it to somebody over dinner.</p>
{deep('Proof that keeping one path per cell is safe', '<p>Take a best complete path whose tag at time t is j. Its score splits into [score of its first t steps] × [score of the rest]. Under the Markov assumption the rest depends on the past only through j.</p><p>Suppose its first t steps were not the best path into j. Swap them for the best one. The rest factor is unchanged and the first factor grows, so the total grows. That contradicts the path being best. So the best overall path always runs through the best partial path into each of its cells, and storing one number and one back pointer per cell loses nothing. This is Bellman\'s principle of optimality.</p>')}
<p>Suppose somebody claims to have a shorter way to your grandmother&rsquo;s. It also goes through the Mill Lane. But up to there it isn&rsquo;t the shortest. Then you simply swap the front part for the shorter one. The rest stays as it is. Now it is even shorter. So theirs wasn&rsquo;t the shortest. Whoever claims it contradicts themselves.</p>
<p>There is one condition in it that you have to notice. The rest mustn&rsquo;t care how you came. If your petrol runs out sooner on one of the ways, the idea breaks down. For our model it is allowed because we have assumed it to be so. A label looks back only one step.</p>
{note('Exam recipe. 1: write π, A and B as tables and check the rows. 2: if T ≤ 3 and q ≤ 2, enumerating all paths is fine, show every product. 3: otherwise fill a q × T table column by column, writing the winning predecessor in each cell. 4: back trace from the best last cell. 5: state the tag sequence and its probability. Strike out zero emissions first.', 'exam')}
<p>Use this recipe in the exam, and in this order. Write down the arrow in every box straight away. Whoever wants to add it later has to calculate everything twice.</p>
''', kw=['Viterbi', 'dynamic programming', 'trellis', 'back pointer', 'principle of optimality', 'Bellman', 'they can fish', 'recursion', 'exam recipe'])

K.lesson('forward', 'The forward algorithm and confidence', f'''
<h3>The best or all together</h3>
<p>You want to know whether you will get to the station on time. You can ask: which is the fastest way? Or you can ask: how likely is it that I get there on time at all, whichever way it may be? These are two different questions. For the second you mustn&rsquo;t throw away the other ways. You have to add them up.</p>
<p>It is the same table with the same boxes. Only instead of taking the largest you take the sum.</p>
{fxs(
    fx('Forward recursion', 'α<sub>1</sub>(<i>j</i>) = π<sub><i>j</i></sub> <i>b<sub>j</sub></i>(<i>w</i>₁) &nbsp; &nbsp; α<sub><i>t</i></sub>(<i>j</i>) = Σ<sub><i>i</i></sub> α<sub><i>t</i>−1</sub>(<i>i</i>) · <i>a<sub>ij</sub></i> · <i>b<sub>j</sub></i>(<i>w<sub>t</sub></i>)', 'α<sub><i>t</i></sub>(<i>j</i>) is the total probability of the first t words with tag j at position t.', key=True),
    fx('Sentence probability and posterior', 'P(<i>W</i>) = Σ<sub><i>j</i></sub> α<sub><i>T</i></sub>(<i>j</i>) &nbsp; &nbsp; P(<i>T</i> | <i>W</i>) = ' + frac('P(<i>W</i>, <i>T</i>)', 'P(<i>W</i>)'), 'The posterior says how sure the model is of one tagging.'))}
<p>What comes out is the chance of the sentence itself. Not of one particular row of labels but of the words, however they came about. So the HMM has become a language model, just like the ones from chapter 4.</p>
{steps('Problem G9: P(they can fish)', [
    'α₁: N 0.21, M 0, V 0, as in Viterbi.',
    'α₂: only N is alive at t = 1, so sums equal maxima here. N 0.0084, M 0.084, V 0.0252.',
    'α₃(N) = (0.0084 × 0.2 + 0.084 × 0.1 + 0.0252 × 0.6) × 0.5 = (0.00168 + 0.0084 + 0.01512) × 0.5 = 0.0126.',
    'α₃(V) = (0.0084 × 0.4 + 0.084 × 0.9 + 0.0252 × 0.3) × 0.7 = (0.00336 + 0.0756 + 0.00756) × 0.7 = 0.060564. α₃(M) = 0.',
    eq('P(W) = 0.0126 + 0.060564 = 0.073164'),
    eq('P(N M V | W) = 0.05292 ÷ 0.073164 = 0.7233')])}
<p>The second column looks exactly as before. The reason is that you could only come from one box. If there is only one way, the largest and the sum are the same. In the third column it changes. 0.00168 and 0.0084 and 0.01512 are added up and not compared.</p>
<p>Such a number is useful in practice. A program that isn&rsquo;t sure can ask. If the best row has 99 percent, it goes on. If it has 40, it puts the sentence on a pile for a human. The best answer on its own never tells you whether it was a close thing.</p>
<p>At the end you add up the last column: 0.073164. And now you can answer a question that Viterbi leaves open. How sure are you? The best row has 0.05292 of altogether 0.073164. That is 72 percent. So in three of four cases the people can fish, and in the fourth something else is going on.</p>
{code('forward')}
{table(['Tags', 'P(W, T)', 'P(T | W)'], [
    ['N M V', '0.052920', '0.7233'], ['N V N', '0.007560', '0.1033'], ['N V V', '0.005292', '0.0723'],
    ['N M N', '0.004200', '0.0574'], ['N N V', '0.002352', '0.0321'], ['N N N', '0.000840', '0.0115']])}
<p>Here are all six living rows with their share. All together they make 100 percent. The second with 10 percent is the one with the tins. Look at the order in the two columns. It is the same. We had claimed that in chapter 5.1, and here you can see it.</p>
<p>There is also a small calculation underneath. Trying everything needs 135 multiplications here, the table 39. With three words that is only three and a half times as many. With every further word trying everything becomes three times more expensive, and the table always gets the same amount more.</p>
{deep('Posterior decoding and forward backward', '<p>A backward pass β<sub>t</sub>(i) = Σ<sub>j</sub> a<sub>ij</sub> b<sub>j</sub>(w<sub>t+1</sub>) β<sub>t+1</sub>(j) gives the probability of the rest of the sentence. Then P(t<sub>i</sub> = j | W) = α<sub>i</sub>(j) β<sub>i</sub>(j) ÷ P(W) for every word separately. Picking the best tag per word maximises the expected number of correct tags, while Viterbi maximises the chance that the whole sequence is right. The two can disagree. The same α and β give the soft counts used by Baum-Welch.</p>')}
<p>This box is about a fine difference. Viterbi looks for the row that is best as a whole. But you can also ask for each word on its own what is most likely. Usually the same comes out. Not always. It is like planning a party: the best evening for everybody together isn&rsquo;t necessarily made up of what each person likes best for each hour.</p>
''', kw=['forward algorithm', 'sum instead of max', 'sentence probability', 'posterior', 'confidence', 'forward backward', 'posterior decoding', 'G9', 'G10'])

K.lesson('beyond', 'Ties, trigrams and real taggers', f'''
<h3>When two are equally good</h3>
<p>&ldquo;And if two rows both have 0.45?&rdquo; somebody asked. The professor was pleased about the question. Then you need a rule. The program may take the one or the other. If you like, it can also print both.</p>
<p>In real life it hardly ever happens. These are products of many crooked numbers, and it would be a great coincidence if two were the same down to the last digit. But in the exam it can happen, because the numbers there are nice and round. Then write: both are best, and I choose this one because. In Python the first one wins that it comes across. So the order in which you wrote down the labels has decided it.</p>
<p>It is better to have the two or five best printed out. Then somebody who knows more about it can choose.</p>
<h3>Looking back two steps</h3>
{fxs(fx('Second order HMM', 'P(<i>t<sub>i</sub></i> | <i>t</i><sub><i>i</i>−2</sub>, <i>t</i><sub><i>i</i>−1</sub>) &nbsp; &nbsp; cost O(<i>T</i> · <i>q</i>³)', 'Viterbi now runs over pairs of tags. There are q³ transition parameters instead of q², so sparsity grows and interpolation is needed, exactly as for trigram language models.'))}
<p>Up to now a label has only seen the one before it. You could give it two. After an article and an adjective a thing comes almost certainly, after an adjective on its own not quite so certainly. The table becomes larger then. With 45 labels there are 45 times 45 times 45 fields, more than ninety thousand. Many of them remain empty, and you need the remedies from chapter 4.3 again.</p>
<p>There is a well known tagger that does this, TnT from the year 2000. It has one more good idea. If it doesn&rsquo;t know a word, it looks at the ending. &ldquo;Blorfing&rdquo; is unknown to it, but it knows what words with -ing usually are. It gets to 96.7 percent.</p>
<h3>Who left the waffles there</h3>
<p>Now the machine has to decide about the headline. Load the example into the grid in the second lesson. The tables for it are invented, because nobody has counted such a thing. With these numbers the machine votes for breakfast, twelve and a half times as strongly. It thinks that &ldquo;left&rdquo; is more often something you did than a political direction, and &ldquo;waffles&rdquo; is more often something with syrup.</p>
<p>From its point of view it has done everything right. The headline is about politics, but it doesn&rsquo;t say so in the six words. You only know because you know that it is in the newspaper, on the page with the government. This knowledge isn&rsquo;t in any table.</p>
{scene('voice assistant transcripts', '<p>A speech recogniser hears "I scream" or "ice cream". Underneath, it runs the same Viterbi search over a much larger hidden state graph: sounds as hidden states, audio frames as observations. Without dynamic programming, real time speech recognition would be impossible. The posterior from the forward pass also tells the assistant when it is unsure and should ask again.</p>')}
<p>With speech it is the same grid, only enormous. The words are hidden, the sounds are what you hear. Without the trick with the Mill Lane your phone would still be working on your first sentence.</p>
{ladder(
    '<p>Fill a table one word at a time. In each box keep only the best way to get there and an arrow back. At the end, follow the arrows.</p>',
    '<p>v<sub>t</sub>(j) = max<sub>i</sub> v<sub>t−1</sub>(i) a<sub>ij</sub> b<sub>j</sub>(w<sub>t</sub>). Replace max with sum for the forward algorithm and P(W). Cost T q² instead of q<sup>T</sup>.</p>',
    '<p>Viterbi is max product dynamic programming on a chain. Its correctness is the principle of optimality under the Markov assumption. In log space it is a shortest path problem. Forward backward computes marginals, k best Viterbi gives ranked lists, and beam search prunes the trellis for large q.</p>',
    '<p>The same semiring view (max product, sum product) covers CKY parsing, CRF inference and belief propagation on trees. Modern neural taggers still use Viterbi in their CRF output layer, and constrained decoding of language models reuses the same trellis ideas.</p>')}
<h3>A second example: the hay sledge of Karpathos</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Greek island of Karpathos there is a village up on the slope, and the hay meadow is down by the sea. In between are nine terraces with walls. On each terrace there are between two and four gaps in the wall through which a donkey can get. Kalliopi is nine and has been given the job of finding the best way for her grandfather&rsquo;s donkey.</p>
<p>On the first day she tries it out. Down, up, with a watch. In the evening she has done three ways and has sore feet. &ldquo;How many are there?&rdquo; asks her grandfather Manolis. She calculates. If there were three gaps on every terrace, nineteen thousand six hundred and eighty-three. He laughs. &ldquo;Then we&rsquo;ll have hay when you&rsquo;re married.&rdquo;</p>
<p>On the second day she sits down on the lowest wall and looks. There are three gaps to the next one. For each of them she finds out how long it takes to get there from the meadow. She puts a stone on each and writes the time on it with chalk. Then she goes up one terrace. For each gap there she only has to ask: from which of the three stones do I get here fastest? She writes down the new time and puts a small twig next to it that points to the stone from which she came.</p>
<p>By midday she is on the sixth terrace. &ldquo;Don&rsquo;t you have to go down again?&rdquo; shouts her grandfather from above. &ldquo;No!&rdquo; she shouts. &ldquo;It&rsquo;s written on it!&rdquo;</p>
<p>In the afternoon she is at the top. There are two stones there. 41 minutes and 38. She takes the one with 38 and goes back along the twigs. Left, left, right, middle. It isn&rsquo;t a way that she would have guessed. On the fourth terrace it goes through the ugly gap with the thistles.</p>
<p>&ldquo;I&rsquo;d never have gone through there,&rdquo; says Manolis. &ldquo;I&rsquo;ve always taken the wide one.&rdquo; &ldquo;The wide one is quicker,&rdquo; says Kalliopi. &ldquo;But then you&rsquo;re in the wrong place.&rdquo;</p>
<p>The next morning the donkey refuses to go past the thistles. So for the donkey it is a different calculation. She rubs out one stone and begins again from there upwards. The lower ones can stay.</p>
<h3>A wrong belief: Viterbi takes the best label for each word</h3>
<p>This is what most people say when they are asked quickly. But then you would be going greedily, always for the best thing at the moment, and could end up in the wrong place, as with the wide gap. Viterbi doesn&rsquo;t decide anything while it is filling in the table. In every box it keeps a way open, even in those that look bad at the moment. Only when the last word is there does it look at which one has come out on top, and goes back. In &ldquo;can&rdquo; the V had only 0.0252, and in spite of that it was kept. If the sentence had gone on differently, it could still have won.</p>
<h3>What you should take with you</h3>
<p>The best way to the goal always goes along the best way to every place in between. This is why you may forget all the others as soon as you are there. You fill in a table column by column, write down a number and an arrow in each box and go back at the end. If you take the sum instead of the largest, you get the chance of the sentence, and with it how sure you may be. Instead of numbers with 41 noughts it is fifty thousand steps.</p>
<p>Something for today: draw a grid with three columns and three rows and write any small numbers on the lines between them. First find the best way by looking. Then do it with stones and twigs. See whether you had found it.</p>
''', kw=['tie breaking', 'k best', 'trigram HMM', 'TnT', 'second order', 'British Left Waffles', 'H8', 'speech recognition', 'semiring'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'With 3 tags and 4 words, brute force scores how many sequences?', ['12', '64', '81', '4'], 2,
       'q to the power T.', '3⁴ = 81.')
K.quiz('e', 'Each Viterbi cell stores', ['Every path into it', 'The best score into it and a back pointer', 'The word count', 'Only the emission'], 1,
       'One number and one arrow.', 'Keeping only the best path into each cell is what makes it fast.')
K.quiz('e', 'Viterbi for an HMM costs about', ['q<sup>T</sup>', 'T × q²', 'T²', 'q'], 1,
       'For each position and tag, compare q predecessors.', 'T positions × q tags × q predecessors.')
K.quiz('m', 'The forward algorithm differs from Viterbi by', ['Using a trigram', 'Summing over predecessors instead of taking the max', 'Running right to left', 'Ignoring emissions'], 1,
       'Same table.', 'Sum gives the total probability, max gives the best path.')
K.quiz('m', 'After filling the last column, Viterbi', ['Returns the column sum', 'Takes the best final cell and follows back pointers', 'Restarts', 'Picks the best tag per word'], 1,
       'How is the path recovered?', 'The back pointers trace the best path backwards.')
K.quiz('m', 'In "they can fish", the reading "they put fish in cans" is', ['N M V', 'N V N', 'N N N', 'V V V'], 1,
       'Can is the verb.', 'they/N can/V fish/N.')
K.quiz('m', 'Why is keeping only the best path into each cell safe?', ['Ties never happen', 'The future depends on the past only through the current tag', 'Emissions are small', 'Paths are short'], 1,
       'Markov assumption.', 'Swapping in a better prefix can only increase the total, so a non best prefix is never needed.')
K.quiz('m', 'P(N M V | they can fish) = 0.7233 means', ['72% of tokens are nouns', 'The model gives 72% of the sentence\'s probability to this tagging', 'Accuracy is 72%', 'The path is wrong 72% of the time'], 1,
       'Posterior.', 'It is P(W, T) ÷ P(W), the model\'s confidence in that sequence.')
K.quiz('h', 'Two sequences tie exactly. A Python tagger using max will', ['Crash', 'Return the first one it meets in its tag order', 'Return both', 'Average them'], 1,
       'How does max treat ties?', 'max keeps the first maximum, so the tag order decides.')
K.quiz('h', 'A trigram HMM tagger runs Viterbi in', ['O(T q)', 'O(T q²)', 'O(T q³)', 'O(q<sup>T</sup>)'], 2,
       'States become tag pairs.', 'q² pair states, each with q predecessors.')
K.quiz('h', 'Picking the best tag for each word from posteriors', ['Always equals Viterbi', 'Maximises expected correct tags and can differ from Viterbi', 'Is impossible', 'Needs no forward pass'], 1,
       'Per word against whole sequence.', 'It optimises a different goal and can even produce a sequence with probability 0.')
K.quiz('x', 'In log space Viterbi becomes', ['A sorting problem', 'A shortest (or longest) path problem on a graph', 'Matrix inversion', 'Gradient descent'], 1,
       'Logs turn products into sums.', 'Maximising a sum of log weights along a path is a longest path in a DAG, or shortest with negated logs.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many tag sequences must brute force score for q = 2 tags and T = 4 words?', '16', 'q to the power T.',
       ['Each word: 2 choices.', 'Four words multiply the choices.', eq('2⁴ = 16')], check=16, tol=0.01)
K.calc('e', 'They can fish: v₁(N) = π<sub>N</sub> × b<sub>N</sub>(they) with π<sub>N</sub> = 0.7 and b<sub>N</sub>(they) = 0.3. Two decimals.', '0.21', 'Start times emission.',
       ['First column uses start probabilities.', 'π<sub>N</sub> = 0.7, b<sub>N</sub>(they) = 0.3.', eq('0.7 × 0.3 = 0.21')], check=0.21, tol=0.001)
K.calc('m', 'Viterbi steps T × q² for a 25 word sentence with 45 tags?', '50625', 'Multiply.',
       ['q² = 45 × 45 = 2,025.', 'T = 25.', eq('25 × 2,025 = 50,625')], check=50625, tol=0.5)
K.calc('m', 'They can fish: v₂(M) from v₁(N) = 0.21, a(N → M) = 0.4 and b<sub>M</sub>(can) = 1. Three decimals.', '0.084', 'Only N is alive at t = 1.',
       ['Predecessors M and V have score 0.', 'From N: 0.21 × 0.4 = 0.084.', eq('× b<sub>M</sub>(can) 1.0 = 0.084')], check=0.084, tol=0.0005)
K.calc('m', 'They can fish: v₃(V). Predecessors v₂ = N 0.0084, M 0.084, V 0.0252. a(N → V) = 0.4, a(M → V) = 0.9, a(V → V) = 0.3, b<sub>V</sub>(fish) = 0.7. Five decimals.', '0.05292', 'Take the max, then multiply by the emission.',
       ['From N: 0.0084 × 0.4 = 0.00336.', 'From M: 0.084 × 0.9 = 0.0756. From V: 0.0252 × 0.3 = 0.00756.', 'Max is 0.0756, from M.', eq('0.0756 × 0.7 = 0.05292')], check=0.05292, tol=0.000005)
K.calc('m', 'They can fish: v₃(N). Predecessors as before, a(N → N) = 0.2, a(M → N) = 0.1, a(V → N) = 0.6, b<sub>N</sub>(fish) = 0.5. Five decimals.', '0.00756', 'Same pattern.',
       ['From N: 0.0084 × 0.2 = 0.00168.', 'From M: 0.084 × 0.1 = 0.0084. From V: 0.0252 × 0.6 = 0.01512.', 'Max is 0.01512, from V.', eq('0.01512 × 0.5 = 0.00756')], check=0.00756, tol=0.000005)
K.calc('h', 'Forward: α₃(V) for they can fish, with the same numbers. Six decimals.', '0.060564', 'Sum instead of max.',
       ['0.00336 + 0.0756 + 0.00756 = 0.08652.', 'Multiply by b<sub>V</sub>(fish) = 0.7.', eq('0.08652 × 0.7 = 0.060564')], check=0.060564, tol=0.0000005)
K.calc('h', 'P(they can fish) = α₃(N) + α₃(M) + α₃(V) with 0.0126, 0 and 0.060564. Then P(N M V | W) for P(W, NMV) = 0.05292. Four decimals.', '0.7233', 'Sum, then divide.',
       ['P(W) = 0.0126 + 0 + 0.060564 = 0.073164.', 'Posterior = 0.05292 ÷ 0.073164.', eq('= 0.7233')], check=0.05292 / 0.073164, tol=0.0001)
K.calc('h', 'Problem G8: decode "fish can fish". t₁: N 0.35, V 0.14. t₂: N 0.0168, M 0.14, V 0.042. With a(M → V) = 0.9 and b<sub>V</sub>(fish) = 0.7, what is v₃(V)? Four decimals.', '0.0882', 'Compare the three predecessors.',
       ['From N: 0.0168 × 0.4 = 0.00672.', 'From M: 0.14 × 0.9 = 0.126. From V: 0.042 × 0.3 = 0.0126.', 'Max is 0.126, from M.', eq('0.126 × 0.7 = 0.0882')], check=0.0882, tol=0.00005)
K.calc('x', 'Problem G10: how many multiplications does brute force use for they can fish (each sequence needs π·b then two a·b pairs)?', '135', '27 sequences × 5 products.',
       ['3³ = 27 sequences.', 'Each: π × b is 1, then (× a × b) twice is 4 more, so 5.', eq('27 × 5 = 135, against 39 for Viterbi')], check=135, tol=0.5)
K.calc('x', 'A trigram HMM with 45 tags runs Viterbi in about T × q³ steps. How many for a 25 word sentence?', '2278125', 'q³ = 91,125.',
       ['q³ = 45 × 45 × 45 = 91,125.', 'T = 25.', eq('25 × 91,125 = 2,278,125')], check=2278125, tol=0.5)

# ---------------------------------------------------------------- assignments
SET = '''{"N": 0.7, "M": 0.1, "V": 0.2}, {"N": {"N": 0.2, "M": 0.4, "V": 0.4}, "M": {"N": 0.1, "M": 0.0, "V": 0.9}, "V": {"N": 0.6, "M": 0.1, "V": 0.3}}, {"N": {"they": 0.3, "can": 0.2, "fish": 0.5}, "M": {"can": 1.0}, "V": {"can": 0.3, "fish": 0.7}}'''
G7 = '''{"N": 0.8, "M": 0, "V": 0.2}, {"N": {"N": 0, "M": 0.5, "V": 0.5}, "M": {"N": 0, "M": 0, "V": 1}, "V": {"N": 1, "M": 0, "V": 0}}, {"N": {"they": 0.6, "fish": 0.4}, "M": {"can": 1}, "V": {"fish": 0.4, "swim": 0.4, "can": 0.2}}'''
K.assign('vit', 'h', 'Write Viterbi',
         '<p>Write <code>viterbi(pi, A, B, words)</code>. The tags are the keys of pi, in order. A[s][t] is P(t | s), B[t] maps words to P(word | t) and a missing word has probability 0. Return (list of tags, probability rounded to 6 decimals). Break ties by the first tag in pi\'s order.</p>',
         '''
def viterbi(pi, A, B, words):
    # your code here
    pass
''', [(f'viterbi({SET}, ["they", "can", "fish"])', (['N', 'M', 'V'], 0.05292)),
      (f'viterbi({SET}, ["fish", "can", "fish"])', (['N', 'M', 'V'], 0.0882)),
      (f'viterbi({G7}, ["they", "can", "fish"])', (['N', 'M', 'V'], 0.096))],
         '''
def viterbi(pi, A, B, words):
    tags = list(pi)
    v = [{t: pi[t] * B[t].get(words[0], 0) for t in tags}]
    back = []
    for w in words[1:]:
        col, bp = {}, {}
        for t in tags:
            best = max(tags, key=lambda s: v[-1][s] * A[s][t])
            col[t] = v[-1][best] * A[best][t] * B[t].get(w, 0)
            bp[t] = best
        v.append(col)
        back.append(bp)
    last = max(tags, key=lambda t: v[-1][t])
    path = [last]
    for bp in reversed(back):
        path.insert(0, bp[path[0]])
    return (path, round(v[-1][last], 6))
''', 'Keep one dictionary of scores and one of back pointers per word. max over a list keeps the first maximum, which gives the tie rule for free.', '<p>The third test is problem G7, the HMM trained in chapter 5.2.</p>')
K.assign('fwd', 'm', 'Write the forward algorithm',
         '<p>Write <code>forward(pi, A, B, words)</code> that returns P(words) summed over every tag sequence, rounded to 6 decimals. Same table format as the Viterbi assignment.</p>',
         '''
def forward(pi, A, B, words):
    # your code here
    pass
''', [(f'forward({SET}, ["they", "can", "fish"])', 0.073164),
      ('forward({"A": 0.25, "N": 0.75}, {"A": {"A": 0, "N": 1}, "N": {"A": 0.5, "N": 0.5}}, {"A": {}, "N": {"killer": 0.3, "clown": 0.4}}, ["killer", "clown"])', 0.045)],
         '''
def forward(pi, A, B, words):
    tags = list(pi)
    alpha = {t: pi[t] * B[t].get(words[0], 0) for t in tags}
    for w in words[1:]:
        alpha = {t: sum(alpha[s] * A[s][t] for s in tags) * B[t].get(w, 0) for t in tags}
    return round(sum(alpha.values()), 6)
''', 'Change max to sum and drop the back pointers.', '<p>For killer clown only one path is non zero, so the sum equals the best path, 0.045.</p>')
K.assign('size', 'e', 'Brute force against Viterbi',
         '<p>Write <code>search(q, T)</code> that returns (q ** T, T * q * q) and <code>speedup(q, T)</code> that returns the first divided by the second, rounded to 1 decimal.</p>',
         '''
def search(q, T):
    # your code here
    pass

def speedup(q, T):
    # your code here
    pass
''', [('search(2, 4)', (16, 16)), ('search(12, 10)', (61917364224, 1440)), ('speedup(3, 3)', 1.0), ('speedup(12, 10)', 42998169.6)],
         '''
def search(q, T):
    return (q ** T, T * q * q)

def speedup(q, T):
    a, b = search(q, T)
    return round(a / b, 1)
''', 'Use integer powers so large values stay exact.', '<p>For tiny inputs the two are equal, which is why the slide examples look easy. The gap explodes as soon as sentences get long.</p>')

K.must('Search size', 'Brute force scores q^T sequences. Viterbi does about T × q² steps. PTB 45 tags, 25 words: 2.1 × 10^41 against 50,625.')
K.must('Viterbi recursion', 'v1(j) = πj bj(w1). vt(j) = max over i of vt−1(i) aij bj(wt). Keep back pointers, take the best last cell and trace back.')
K.must('Forward', 'Same table with sum: P(W) = sum of the last column. Posterior P(T | W) = P(W, T) ÷ P(W). they can fish: 0.073164 and 0.7233.')
K.must('Why it works', 'Principle of optimality: under the Markov assumption the best path passes through the best partial path into each cell.')
K.must('Ties and trigrams', 'Ties: pick either, or return k best. Trigram HMM (TnT): O(T q³), needs smoothing, about 96.7% on PTB.')

T = K.topic(
    slug='viterbi', topic='viterbi', step=(5, 'Tagging and syntax', 'nlp-syntax', 'Tag every word with its part of speech using HMMs and Viterbi, mark chunks and names with IOB, and draw constituency and dependency trees.', 'College and masters'),
    title='Decoding with Viterbi', short='Viterbi', badge='5.3', minutes=50,
    lead='See why scoring every tag sequence is hopeless, fill the Viterbi trellis by hand, prove it is safe, and turn the same table into the forward algorithm.',
    desc='The decoding objective, q to the power T against T times q squared, the Viterbi recursion and back pointers on "they can fish", the proof of optimality, the forward algorithm with P(W) and the posterior, ties, trigram HMMs and the British Left Waffles headline decided by an HMM.',
    summary='Brute force against dynamic programming, the Viterbi and forward recursions, posteriors, ties and trigram HMMs.',
    keywords=['Viterbi', 'trellis', 'back pointer', 'forward algorithm', 'posterior', 'dynamic programming', 'TnT', 'search space'],
    recap='<p>Brute force grows as q<sup>T</sup>. Viterbi keeps one best score and back pointer per cell, costs T q², and is exact by the principle of optimality. The forward algorithm swaps max for sum to get P(W), and dividing by it gives the model\'s confidence in a tagging.</p>')
