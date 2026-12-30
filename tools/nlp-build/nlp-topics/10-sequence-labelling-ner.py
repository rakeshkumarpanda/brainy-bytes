# NLP section, chapter 3.2: RNNs for sequence labelling, named entity recognition with BIO tags, sentence
# classification and bidirectional RNNs. Source: FoVL lecture 3 slides 47 to 69 (RNN uses, POS tagging, the four
# common entity types PER, LOC, ORG and GPE, why NER is useful and hard, the Jane Villanueva sentence in BIO, 2n + 1
# tags, the two parameter questions with 300-dimensional embeddings, hidden size 50, 50 POS tags or 5 entity types,
# sentence classification and the bidirectional RNN for sentiment) and Jurafsky and Martin, SLP3 chapter 8.
from cvkit import Kit, fx, fxs, frac, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('bio', r'''
# Turn entity spans into one BIO tag per token
tokens = "Jane Villanueva of United , a unit of United Airlines Holding , said".split()
spans = [(0, 2, "PER"), (3, 4, "ORG"), (8, 11, "ORG")]     # (start, end exclusive, type)
tags = ["O"] * len(tokens)
for s, e, t in spans:
    tags[s] = "B-" + t
    for i in range(s + 1, e):
        tags[i] = "I-" + t
for w, t in zip(tokens, tags):
    print(w.ljust(11), t)
n = 4
print("tags needed for", n, "types:", 2 * n + 1)
''')

K.code('spanf1', r'''
# Span level precision, recall and F1 for NER
gold = {(0, 2, "PER"), (3, 4, "ORG"), (8, 11, "ORG"), (17, 18, "LOC")}
pred = {(0, 2, "PER"), (3, 4, "ORG"), (8, 10, "ORG"), (17, 18, "LOC"), (12, 13, "PER")}
tp = len(gold & pred)
P, R = tp / len(pred), tp / len(gold)
print("correct spans:", tp, " P =", P, " R =", R, " F1 =", round(2 * P * R / (P + R), 4))
''')

K.code('birnn', r'''
# A bidirectional RNN with one number per state: read left to right and right to left, then join
import math
xs = [1.0, 0.0, -1.0, 2.0]
def run(seq, w=0.5, u=1.0):
    h, out = 0.0, []
    for x in seq:
        h = math.tanh(w * h + u * x)
        out.append(round(h, 3))
    return out
fwd = run(xs)
bwd = run(xs[::-1])[::-1]          # run on the reversed input, then flip back
for t in range(len(xs)):
    print("t =", t + 1, " forward", fwd[t], " backward", bwd[t], " joined", [fwd[t], bwd[t]])
''')

K.lesson('labelling', 'Sequence labelling with an RNN', f'''
<h3>The conductor who stamps every ticket</h3>
<p>There are two kinds of ticket inspection. In the first, somebody stands at the exit and looks at the whole group at the end: &ldquo;All right, off you go.&rdquo; In the second, a conductor walks through the carriage and stamps each ticket on its own. When they get to seat 14 they know who was sitting in seats 1 to 13, and that sometimes helps. &ldquo;Aha, a family. Then the child will have a family ticket.&rdquo;</p>
<p>The network from the last chapter can do both, and it can also do a third thing. It can go on writing by itself, that was language modelling. It can say something about each word, that is the subject of this chapter. And it can say one thing at the end about the whole sentence.</p>
{table(['Use of an RNN', 'Output', 'Example'], [['Generation', 'next word at every step', 'language model'], ['Sequence labelling', 'one label per word', 'POS tagging, NER'], ['Classification', 'one label per sentence', 'sentiment, spam']])}
<p>Labelling each word is called sequence labelling. You already know the oldest example. In chapter 5.1 of the first section we wrote next to each word what kind of word it is: noun, verb, adjective. Then came the tables with counts and the clever way through them. This time the network does it.</p>
{fxs(fx('Tag distribution at step t', 'ŷ<sup>(t)</sup> = softmax(V h<sup>(t)</sup>) ∈ ℝ<sup>K</sup>', 'K is the number of tags. h<sup>(t)</sup> is the RNN state after reading word t.', key=True),
     fx('Training loss', 'J = −' + frac('1', 'T') + ' ∑<sub>t</sub> log ŷ<sup>(t)</sup><sub>y<sub>t</sub></sub>', 'Cross-entropy with the gold tag at every position.'),
     fx('Prediction', 'tag<sub>t</sub> = argmax<sub>k</sub> ŷ<sub>k</sub><sup>(t)</sup>', 'One independent choice per word.'))}
<p>The first line is nearly the same as in the language model. The notebook is turned into a chance for each label. Only that there are no longer 50,000 words to choose from but perhaps 17 kinds of word. The cost is again the surprise, averaged over all the words. And in the third line it says how the decision is made: at each word, simply take the one with the highest chance.</p>
{steps('Tagging "Janet will back the bill"', [
    'Each word goes in as an embedding. The RNN state h<sup>(t)</sup> carries what came before.',
    '"back" can be a noun, a verb or an adverb. After "Janet will" the state favours a verb.',
    'The softmax over 17 universal POS tags gives VERB the highest probability.',
    eq('Output: NOUN AUX VERB DET NOUN, one tag per word, no segmentation needed')])}
<p>&ldquo;Janet will back the bill.&rdquo; The word &ldquo;back&rdquo; is a wicked one. It can be the part of your body, it can be a direction, and it can mean to support something. When the network arrives there, &ldquo;Janet will&rdquo; is already in its notebook. After &ldquo;will&rdquo; there usually comes something that somebody does. So: verb. And &ldquo;bill&rdquo; at the end isn&rsquo;t the beak of a duck.</p>
{note('A left to right RNN tagger only sees the past when it tags word t. "back" in "the back of the bill" needs the words after it, which is what bidirectional RNNs add.', 'tip')}
<p>But look at what the conductor can&rsquo;t do. In seat 14 they don&rsquo;t know who is in seat 15. With &ldquo;back&rdquo; this was enough. In &ldquo;the back of the bill&rdquo; it would have been nice to see the &ldquo;of&rdquo; that comes next. We will repair this in the last lesson.</p>
''', kw=['sequence labelling', 'POS tagging', 'RNN tagger', 'softmax per token'])

K.lesson('ner', 'Named entity recognition', f'''
<h3>The highlighter in the newspaper</h3>
<p>Give somebody a newspaper and a yellow highlighter. &ldquo;Please mark everything that is a name.&rdquo; A person can do that after half a minute of practice. They mark &ldquo;Marie Curie&rdquo;, &ldquo;New York City&rdquo;, &ldquo;Stanford University&rdquo;. And next to each they write whether it is a person, a place or an organisation.</p>
<p>This is called named entity recognition, NER for short. An entity here is something that has a name of its own.</p>
{table(['Tag', 'Type', 'Example'], [['PER', 'person', 'Marie Curie'], ['LOC', 'location', 'New York City'], ['ORG', 'organisation', 'Stanford University'], ['GPE', 'geo-political entity', 'Boulder, Colorado']])}
<p>These are the usual four drawers. GPE stands for places that have a government, so cities and countries. A mountain has none, it goes under LOC. Often dates, times and amounts of money are marked as well. They aren&rsquo;t names, but people want to have them.</p>
<p>What do you need it for? If a company wants to know what people are saying about it, it first has to find the places where it is mentioned. If you ask &ldquo;Where was Marie Curie born?&rdquo;, the answer is a place, so you only have to look at the places. And if you want to turn ten thousand articles into a table, with &ldquo;who, where, when&rdquo;, this is the first step.</p>
<h3>Why this is harder than with kinds of words</h3>
{table(['Why NER is hard', 'Example'], [['Segmentation: POS gives one tag per word, NER must find where each entity starts and ends', '"United Airlines Holding" is one entity of three words'], ['Type ambiguity: the same string can be different types', 'Washington: a person, a city (GPE), a state, or the government (ORG)']])}
<p>With kinds of words each word gets one label. With names you first have to know where one begins and where it ends. &ldquo;United Airlines Holding&rdquo; is one name made up of three words. &ldquo;Smith, Jones and Partners&rdquo; is one. &ldquo;Smith, Jones and Miller&rdquo; might be three.</p>
<p>And then the same word can be in different drawers. Washington was a man. It is a city. It is a state on the other side of the country. And in the sentence &ldquo;Washington denies the reports&rdquo; it isn&rsquo;t any of the three but a government. You only see it from what is around it.</p>
<p>There is also a third difficulty that isn&rsquo;t in the table: new names come along all the time. A kind of word like &ldquo;verb&rdquo; doesn&rsquo;t get new members every day. But tomorrow a company will be founded that nobody has ever heard of.</p>
{scene('screening news for a trading desk', '<p>A bank reads thousands of news stories an hour. NER finds every company (ORG) and country (GPE) mentioned, so a story about "Apple" is routed to the analyst for Apple Inc. and not to the fruit market desk. Getting the span right matters: "Bank of America" must not be split into "Bank" and "America".</p>')}
<p>Think about what happens at the bank if the highlighter is a centimetre too short. &ldquo;Bank of America&rdquo; becomes &ldquo;America&rdquo;, and suddenly it is an article about a country. Half of a name isn&rsquo;t half right. It is wrong. Keep this in mind for the scoring in the next lesson.</p>
''', kw=['NER', 'named entities', 'PER LOC ORG GPE', 'segmentation', 'type ambiguity'])

K.lesson('bio', 'BIO tagging: spans become one tag per word', f'''
<h3>How do you turn a coloured line into single letters</h3>
<p>The network can say one thing for each word. But a marking with the highlighter goes over several words. How can you turn the one into the other?</p>
<p>Think of a queue at the ice cream stall. You would like to know which people belong together. You could ask each one: &ldquo;Are you the first of your group, do you belong to the person in front of you, or are you here alone just to watch?&rdquo; From these single answers you can put together all the groups exactly, without anybody drawing a line.</p>
<p>These are the three letters. B for beginning: here a new name starts. I for inside: I belong to the one in front of me. O for outside: I am not a name at all. And for B and I you also say which kind.</p>
{table(['Word', 'Jane', 'Villanueva', 'of', 'United', ',', 'United', 'Airlines', 'Holding', 'Chicago'], [['BIO', 'B-PER', 'I-PER', 'O', 'B-ORG', 'O', 'B-ORG', 'I-ORG', 'I-ORG', 'B-LOC']])}
<p>Go through the row with your finger. &ldquo;Jane&rdquo; starts a person. &ldquo;Villanueva&rdquo; belongs to it. &ldquo;Of&rdquo; is nothing. &ldquo;United&rdquo; starts an organisation, and because the next one is a comma, it is already over again. Then &ldquo;United&rdquo;, &ldquo;Airlines&rdquo; and &ldquo;Holding&rdquo;: beginning, inside, inside.</p>
{fxs(fx('Number of BIO tags', '2n + 1', 'n B tags, n I tags and 1 O tag, where n is the number of entity types.', key=True),
     fx('Other schemes', 'IO: n + 1, &nbsp; BIOES: 4n + 1', 'BIOES adds E for the last word and S for a single word span.'))}
<p>How many labels are there now? For each kind two, one for the beginning and one for inside, plus a single O for everything else. With four kinds that is nine. With five kinds eleven. This number likes to turn up in the exam, and the commonest mistake is to forget the one O or to count it for each kind.</p>
{viz('bio')}
<p>You can write your own sentence in the animation with square brackets. Then switch to IO, where the B is missing. In the example with &ldquo;Google&rdquo; and &ldquo;Microsoft&rdquo;, which are right next to each other, everything becomes one single organisation. This is what B is there for: two groups that are standing directly one behind the other.</p>
{code('bio')}
<p>The program does it for you. At first everybody gets an O. Then for each name the first word is overwritten with B and the rest with I. You can see the result below, word by word.</p>
<h3>How do you give marks for this</h3>
<p>Now the scoring. You could count how many words got the right label. But most of the words in a newspaper are O. Somebody who writes O everywhere and doesn&rsquo;t find a single name would get 85 percent or more. That is as if you wrote &ldquo;no&rdquo; for every question at a quiz about whether something is poisonous.</p>
<p>So names are counted and not words. And they count only if everything is right: beginning, end and kind.</p>
{fxs(fx('Span precision and recall', 'P = ' + frac('correct spans', 'predicted spans') + ', &nbsp; R = ' + frac('correct spans', 'gold spans'), 'F1 = 2PR ÷ (P + R).', key=True))}
<p>Two questions. Of what you marked, how much was right? That is precision. Of what you should have marked, how much did you find? That is recall. If somebody only marks one name of which they are dead certain, they have perfect precision and terrible recall. If somebody marks half the newspaper, it is the other way round. The F1 is an average that only gets high if both are high.</p>
{code('spanf1')}
{steps('Span F1 by hand', [
    'Gold has 4 spans. The model predicts 5 spans.',
    '"United Airlines" is predicted instead of "United Airlines Holding": a boundary error, so it is wrong. 3 predicted spans match exactly.',
    'P = 3 ÷ 5 = 0.6, R = 3 ÷ 4 = 0.75.',
    eq('F1 = 2 × 0.6 × 0.75 ÷ 1.35 = 0.667')])}
<p>In the example the model marked five names and three were right. There are really four. So 3 out of 5 and 3 out of 4. The one with the wrong ending, &ldquo;United Airlines&rdquo; without &ldquo;Holding&rdquo;, costs twice. It is a wrong one among those that were marked, and at the same time one that wasn&rsquo;t found. This feels unfair. But think of the bank.</p>
{note('Why B is needed: with IO tags "[ORG Google] [ORG Microsoft]" becomes I-ORG I-ORG and looks like one entity. B marks the start of the second one.', 'warn')}
''', kw=['BIO', '2n + 1', 'BIOES', 'span F1', 'entity boundaries'])

K.lesson('params', 'The two parameter questions', f'''
<h3>The electrician&rsquo;s list</h3>
<p>Before an electrician buys cable, they write down how many metres are needed between which rooms. It isn&rsquo;t magic. Length from here to there, for each connection, and then you add it up.</p>
<p>You count the knobs of a network in exactly the same way. Everything that is connected is a table, and a table has as many knobs as rows times columns. You only have to know what is connected with what.</p>
{fxs(fx('RNN tagger parameters (no biases)', 'E·H + H·H + H·K', 'E embedding size, H hidden size, K number of output labels. The embedding table itself is not counted here.', key=True),
     fx('BiRNN tagger', '2(E·H + H·H) + 2H·K', 'Two directions, and the output layer reads the joined 2H vector.'))}
<p>For the network that labels words there are three connections. From the word to the notebook. From the notebook to itself, for the next step. And from the notebook to the labels. More there isn&rsquo;t.</p>
{steps('POS tagging with 50 tags', [
    'Embedding to hidden: 300 × 50 = 15,000.',
    'Hidden to hidden: 50 × 50 = 2,500.',
    'Hidden to output: 50 × 50 = 2,500.',
    eq('Total = 20,000')])}
<p>The word has 300 numbers, the notebook 50, there are 50 labels. So 300 times 50, 50 times 50 and 50 times 50. Take note of the second and the third: they are equally large here, but only by coincidence, because there happen to be as many labels as places in the notebook. If you mix them up, you don&rsquo;t notice it in this example. In the next one you do.</p>
{steps('NER with 5 entity types and BIO', [
    'BIO creates a B tag and an I tag for each type plus O: 2 × 5 + 1 = 11 labels.',
    'Embedding to hidden 15,000 and hidden to hidden 2,500 are unchanged.',
    'Hidden to output: 50 × 11 = 550.',
    eq('Total = 15,000 + 2,500 + 550 = 18,050')])}
<p>Now five kinds of names with BIO. How many labels? Eleven. The first two tables stay as they were, because the word and the notebook haven&rsquo;t changed. Only the last one gets smaller, 50 times 11. In total 18,050.</p>
{viz('paramcount', model='tagger', E=300, H=50, K=11)}
<p>Do it like this: first calculate on paper, then set the numbers and look. Change the number of labels to 9 and guess first how the total is going to change. It has to fall by 100.</p>
{note('State what you count. If the question says "excluding bias terms" and does not mention the embedding table, count only the RNN and output weights, as the lecture answer does.', 'exam')}
<p>This is good advice for every exam. Write down what you are counting. &ldquo;Without bias, without the table of addresses.&rdquo; If the examiner counted differently, they can see that you were right with your own reading.</p>
''', kw=['parameter count', '20,000', '18,050', 'POS tagger', 'NER tagger'])

K.lesson('birnn', 'Sentence classification and bidirectional RNNs', f'''
<h3>Reading a letter from both ends</h3>
<p>&ldquo;I had a terribly&rdquo; ... stop there. What do you think? Something bad happened. &ldquo;I had a terribly good time.&rdquo; Aha.</p>
<p>Somebody who only reads from left to right has to make up their mind at &ldquo;terribly&rdquo;, and they do so wrongly. Somebody who is allowed to read the end first knows better. You do this all the time without noticing. When you stumble in a sentence, your eyes jump forward and back again.</p>
<p>So why not give the network two people? One reads from left to right, as before. The other reads the same sentence from right to left. Each has a notebook of their own and rules of their own. And when it is about the word in the middle, they put their notebooks next to each other. The first says what came before. The second says what is still to come.</p>
{fxs(fx('Forward RNN', 'h→<sup>(t)</sup> = RNN<sub>FW</sub>(h→<sup>(t−1)</sup>, x<sup>(t)</sup>)', 'Reads from the start.'),
     fx('Backward RNN', 'h←<sup>(t)</sup> = RNN<sub>BW</sub>(h←<sup>(t+1)</sup>, x<sup>(t)</sup>)', 'Reads from the end, with its own weights.'),
     fx('Joined state', 'h<sup>(t)</sup> = [h→<sup>(t)</sup>, h←<sup>(t)</sup>] ∈ ℝ<sup>2H</sup>', 'Each word now sees the whole sentence.', key=True),
     fx('Sentence vector', 's = ' + frac('1', 'T') + ' ∑<sub>t</sub> h<sup>(t)</sup> &nbsp; or &nbsp; s = h<sup>(T)</sup>', 'Then ŷ = softmax(W s).'))}
<p>This is called bidirectional. The first two lines are the two readers. In the third they are put next to each other, so now there are twice as many numbers. That is important for counting the knobs. The fourth line is for when you want a single answer for the whole sentence.</p>
{code('birnn')}
<p>Look at the second line of the output. There the input was a 0. The reader from the left still says 0.363, because a 1 came before. The reader from the right says −0.234, because a −1 is coming after. The two have different opinions about the same place, and both are right. Only both together tell the whole story.</p>
{table(['', 'Unidirectional', 'Bidirectional'], [['Sees at word t', 'words 1 to t', 'the whole sentence'], ['Good for', 'language modelling and generation', 'tagging, NER, classification, encoders'], ['Not usable for', '', 'language modelling, because the future is not known yet']])}
<p>When mustn&rsquo;t you do it? When the end doesn&rsquo;t exist yet. If the machine is meant to write the next word, nobody can read from the back. That would be like asking somebody to guess the end of a crime novel while they are holding it open in front of them. For labelling, on the other hand, the whole sentence is there. So do it.</p>
{steps('BiRNN tagger parameters', [
    'E = 300, H = 50 in each direction, 11 BIO labels, no biases.',
    'Each direction: 300 × 50 + 50 × 50 = 17,500, so two directions: 35,000.',
    'Output layer reads 2H = 100 numbers: 100 × 11 = 1,100.',
    eq('Total = 36,100')])}
<p>The electrician&rsquo;s list again. Two readers, so the first two tables twice: 35,000. And the last table now reads 100 numbers instead of 50, so 100 times 11. It is precisely this last step that many forget.</p>
<h3>One single answer for the whole sentence</h3>
<p>Is a review friendly or angry? For this you need one row of numbers for the whole sentence. You can take the last state, that is as if you only asked the reader at the end how they liked it. But then the beginning has often faded. It is usually better to ask after each word and to take the average of all of them, or for each number the largest one that turned up. Then even something that came early still counts.</p>
{ladder(
    '<p>An RNN can give a label to every word, for example "this word is the name of a person". Reading the sentence from both ends helps, because the meaning of a word often depends on what comes after it.</p>',
    '<p>NER becomes per word classification with BIO tags (2n + 1 labels). A BiRNN joins forward and backward states for each word, and a sentence vector from the final or pooled states feeds a classifier.</p>',
    '<p>Choosing each tag independently can produce invalid sequences such as O I-PER. A CRF layer on top scores whole tag sequences with transition weights and decodes the best one with the Viterbi algorithm, as in the BiLSTM-CRF of Lample et al. (2016).</p>',
    '<p>Modern NER fine-tunes a pre-trained transformer such as BERT, with subword tokens aligned to word level BIO tags. Nested entities ("[ORG Bank of [GPE America]]") do not fit flat BIO and need span based or hypergraph models.</p>')}
<p>On the third step there is something that you should notice. The network decides at each word on its own. It can happen that it writes an &ldquo;inside&rdquo; where nothing ever began. &ldquo;I belong to the person in front of me&rdquo;, but in front there is nobody. To prevent this, you put on top the clever way from chapter 5.3 of the first section, the one by Viterbi. It looks for the best row of labels and not for the best label at each place. So the old and the new work together.</p>
<h3>A second example: the parish registers of Dinant</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Dinant in Belgium, on the river Meuse, Godelieve looks after old handwritten registers for a history society. She wants to have a list of all the people, places and houses that are mentioned. Her neighbour Firmin, who has retired from the post office, helps her on Thursdays.</p>
<p>They agree on coloured pencils. Red for people, blue for places. In the first week they each do the same ten pages to compare. Firmin has marked 60 names. Godelieve looks through them. 45 are right. But she herself has found 90. &ldquo;So you&rsquo;ve got half,&rdquo; she says. &ldquo;But of what I&rsquo;ve got, three quarters are right,&rdquo; says Firmin. &ldquo;Both are true,&rdquo; says Godelieve.</p>
<p>In one place Firmin had marked &ldquo;Jean&rdquo; and she &ldquo;Jean de la Rivière&rdquo;. &ldquo;I&rsquo;ve got half of it at least,&rdquo; he says. She shows him the list of the people. There are fourteen called Jean. &ldquo;Which one should I write it under?&rdquo; After that he doesn&rsquo;t say anything about halves any more.</p>
<p>Then they come to a page on which there are only names, without a comma. &ldquo;Marie Anne Louise Colette Joseph&rdquo;. Everything red. Is that one person with five names or five people? Firmin has an idea. For the first word of each person he makes a small stroke in front of it. If he isn&rsquo;t sure, he asks. Since then they can tell from the red line where somebody ends.</p>
<p>The most difficult one is on page 212. &ldquo;Rochefort has promised to pay.&rdquo; Firmin has already picked up the blue pencil, since Rochefort is a town not far away. Then he hesitates and reads on. &ldquo;And his widow will confirm it.&rdquo; He puts the blue one down and takes the red one. &ldquo;You have to read to the end,&rdquo; he says. &ldquo;You always have to read to the end,&rdquo; says Godelieve. &ldquo;I start from the back anyway.&rdquo;</p>
<p>Firmin laughs. But then he sees that she really does it. With every page she reads the last sentence first.</p>
<h3>A wrong belief: 95 percent of the labels are right, so the system is good</h3>
<p>With names almost everything is O. If a text has a hundred words and three names with two words each, then somebody who marks nothing at all has already got 94 right. So 95 percent can mean that the system found almost nothing. Always ask what was counted. For names there is only one honest number, and that is the F1 over whole names. This also applies outside language. With everything that is rare, the share of right answers tells you nearly nothing.</p>
<h3>What you should take with you</h3>
<p>A network with a notebook can say something about each word. With names the difficulty is that they consist of several words, and BIO solves it by letting each word say whether it begins something, belongs to something or is outside. With n kinds that is 2n + 1 labels. Marks are given for whole names, with precision, recall and F1. If the whole sentence is already there, let a second one read from the back. And you count knobs by going through the connections one by one.</p>
<p>Something for today: take a short article and mark all the names with two colours. Then write a B, an I or an O under each word. Give the same article to somebody else, compare and work out the F1 between the two of you. Where you disagree, a machine will have a hard time too.</p>
''', kw=['sentence classification', 'bidirectional RNN', 'BiRNN', 'pooling', 'sentiment'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'With n entity types, BIO tagging needs', ['n', 'n + 1', '2n', '2n + 1'], 3, 'B and I per type, plus O.', '2n + 1.')
K.quiz('e', 'In BIO, the first word of an entity gets', ['O', 'B', 'I', 'E'], 1, 'Begin.', 'B marks the start of a span.')
K.quiz('e', 'GPE stands for', ['general purpose entity', 'geo-political entity', 'global person entity', 'grouped phrase entity'], 1, 'Boulder, Colorado.', 'Countries, states and cities with governments.')
K.quiz('e', 'POS tagging gives', ['one label per sentence', 'one label per word', 'a translation', 'a parse tree'], 1, 'Sequence labelling.', 'Every word gets a part of speech.')
K.quiz('m', 'What makes NER harder than POS tagging?', ['more words', 'segmentation: finding where entities start and end', 'no training data', 'it needs a GPU'], 1, 'Slide 58.', 'And type ambiguity.')
K.quiz('m', '5 entity types with BIO. Output labels?', ['5', '10', '11', '16'], 2, '2 × 5 + 1.', '11.')
K.quiz('m', 'E = 300, H = 50, 50 POS tags, no biases. RNN tagger parameters?', ['17,500', '18,050', '20,000', '22,500'], 2, '15,000 + 2,500 + 2,500.', '20,000.')
K.quiz('m', 'A bidirectional RNN cannot be used directly for', ['NER', 'sentiment', 'language modelling', 'POS tagging'], 2, 'The future is unknown.', 'A language model may only look at the words so far.')
K.quiz('m', 'The joined BiRNN state at word t has size', ['H', '2H', 'H²', 'T × H'], 1, '[h→, h←].', 'Two vectors of size H.')
K.quiz('h', 'Gold 4 spans, predicted 5 spans, 3 exactly right. F1?', ['0.600', '0.667', '0.750', '0.857'], 1, 'P = 0.6, R = 0.75.', '2PR ÷ (P + R) = 0.667.')
K.quiz('h', 'Same NER question with 5 types and BIO. Parameters?', ['18,050', '20,000', '17,500', '15,550'], 0, 'Only the output layer changes.', '15,000 + 2,500 + 550.')
K.quiz('h', 'Why is B needed in BIO?', ['to mark verbs', 'to separate two adjacent entities of the same type', 'to speed up training', 'to mark the sentence start'], 1, '[ORG Google] [ORG Microsoft].', 'IO would merge them.')
K.quiz('x', 'A CRF layer on top of a BiLSTM tagger', ['replaces the embeddings', 'scores whole tag sequences with transitions, ruling out O I-PER', 'adds attention', 'doubles the hidden size'], 1, 'Lample et al. 2016.', 'Decoded with Viterbi.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Number of BIO tags for 4 entity types (PER, LOC, ORG, GPE).', '9', '2n + 1.',
       ['B tags: 4.', 'I tags: 4, plus O.', eq('9')], check=9, tol=1e-9)
K.calc('e', 'Number of BIOES tags for 4 entity types.', '17', '4n + 1.',
       ['B, I, E and S per type: 16.', 'Plus O.', eq('17')], check=17, tol=1e-9)
K.calc('e', 'E = 300, H = 50, 50 POS tags, no biases. RNN tagger parameters.', '20000', 'E·H + H·H + H·K.',
       ['300 × 50 = 15,000.', '50 × 50 = 2,500 twice.', eq('20,000')], check=20000, tol=1e-9)
K.calc('m', 'Same tagger for NER with 5 types in BIO. Parameters.', '18050', '11 labels.',
       ['K = 2 × 5 + 1 = 11.', '15,000 + 2,500 + 50 × 11.', eq('18,050')], check=18050, tol=1e-9)
K.calc('m', 'Gold 4 spans, predicted 5, correct 3. Precision.', '0.6', 'correct ÷ predicted.',
       ['correct 3.', 'predicted 5.', eq('0.6')], check=0.6, tol=1e-9)
K.calc('m', 'Same counts. F1 to three decimals.', '0.667', '2PR ÷ (P + R).',
       ['P = 0.6, R = 0.75.', '2 × 0.45 = 0.9, P + R = 1.35.', eq('0.9 ÷ 1.35 = 0.667')], check=2 / 3, tol=5e-4)
K.calc('m', 'BiRNN tagger: E = 300, H = 50 per direction, 11 labels, no biases. Parameters.', '36100', 'Two directions and a 2H output.',
       ['One direction: 15,000 + 2,500 = 17,500.', 'Two: 35,000. Output: 100 × 11 = 1,100.', eq('36,100')], check=36100, tol=1e-9)
K.calc('m', 'Sentence classifier: E = 100, H = 64, 3 classes, no biases. RNN plus output parameters.', '10688', 'E·H + H·H + H·C.',
       ['100 × 64 = 6,400.', '64 × 64 = 4,096, 64 × 3 = 192.', eq('10,688')], check=10688, tol=1e-9)
K.calc('h', 'Hidden states 1, 0, −1, 2 (one number each). Mean pooled sentence value.', '0.5', 'Average.',
       ['Sum 1 + 0 − 1 + 2 = 2.', '4 states.', eq('2 ÷ 4 = 0.5')], check=0.5, tol=1e-9)
K.calc('h', 'Same states. Max pooled value.', '2', 'Largest.',
       ['Compare 1, 0, −1, 2.', 'Largest is the last.', eq('2, the same as the final state here')], check=2, tol=1e-9)
K.calc('h', 'A tagger predicts 0.7 for the gold tag at word 1 and 0.4 at word 2. Average cross-entropy, four decimals.', '0.6365', 'Mean of −ln p.',
       ['−ln 0.7 = 0.3567.', '−ln 0.4 = 0.9163.', eq('(0.3567 + 0.9163) ÷ 2 = 0.6365')], check=(0.35667494393873245 + 0.916290731874155) / 2, tol=5e-4)
K.calc('x', 'With 20 entity types, how many more labels does BIOES need than BIO?', '40', '(4n + 1) − (2n + 1).',
       ['BIOES: 81.', 'BIO: 41.', eq('2n = 40 more labels')], check=40, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('tobio', 'e', 'Spans to BIO tags',
         '<p>Write <code>to_bio(n_tokens, spans)</code>. spans is a list of (start, end, type) with end exclusive. Return the list of tags: B-type, I-type or O.</p>',
         '''
def to_bio(n_tokens, spans):
    pass
''', [('to_bio(5, [(0, 2, "PER")])', ['B-PER', 'I-PER', 'O', 'O', 'O']), ('to_bio(3, [(0, 1, "ORG"), (1, 2, "ORG")])', ['B-ORG', 'B-ORG', 'O']), ('to_bio(2, [])', ['O', 'O'])],
         '''
def to_bio(n_tokens, spans):
    tags = ["O"] * n_tokens
    for s, e, t in spans:
        tags[s] = "B-" + t
        for i in range(s + 1, e):
            tags[i] = "I-" + t
    return tags
''', 'Fill with O, then write B at each start and I after it.', '<p>The second test shows two adjacent entities of the same type, each starting with B.</p>')
K.assign('spanf1', 'm', 'Span level F1',
         '<p>Write <code>span_f1(gold, pred)</code> for two lists of (start, end, type) spans. Return F1 rounded to 4 decimals, and 0.0 if nothing matches.</p>',
         '''
def span_f1(gold, pred):
    pass
''', [('span_f1([(0, 2, "PER"), (3, 4, "ORG"), (8, 11, "ORG"), (17, 18, "LOC")], [(0, 2, "PER"), (3, 4, "ORG"), (8, 10, "ORG"), (17, 18, "LOC"), (12, 13, "PER")])', 0.6667),
      ('span_f1([(0, 1, "PER")], [(0, 1, "ORG")])', 0.0), ('span_f1([(0, 1, "PER")], [(0, 1, "PER")])', 1.0)],
         '''
def span_f1(gold, pred):
    tp = len(set(gold) & set(pred))
    if tp == 0:
        return 0.0
    P, R = tp / len(pred), tp / len(gold)
    return round(2 * P * R / (P + R), 4)
''', 'Exact match on start, end and type.', '<p>A wrong type is as wrong as a wrong boundary.</p>')
K.assign('tagparams', 'h', 'Count tagger parameters',
         '<p>Write <code>tagger_params(E, H, K, bi)</code> for an RNN tagger without biases. If bi is True, use two directions and an output layer on the joined 2H vector.</p>',
         '''
def tagger_params(E, H, K, bi):
    pass
''', [('tagger_params(300, 50, 50, False)', 20000), ('tagger_params(300, 50, 11, False)', 18050), ('tagger_params(300, 50, 11, True)', 36100)],
         '''
def tagger_params(E, H, K, bi):
    d = 2 if bi else 1
    return d * (E * H + H * H) + d * H * K
''', 'Count the RNN matrices once per direction.', '<p>The first two tests are the lecture answers.</p>')

K.must('Sequence labelling', 'One softmax over K tags per word, trained with cross-entropy. POS tagging is the classic case. RNN uses: generate, label, classify.')
K.must('NER', 'Find spans that are proper names and their type: PER, LOC, ORG, GPE (also dates, prices). Hard because of segmentation and type ambiguity.')
K.must('BIO', 'B starts a span, I continues it, O is outside. 2n + 1 tags (IO n + 1, BIOES 4n + 1). Score NER with exact span F1.')
K.must('Parameter answers', 'E·H + H·H + H·K: 300, 50, 50 tags gives 20,000. NER with 5 types: 11 labels, 18,050. BiRNN doubles the RNN part and reads 2H.')
K.must('BiRNN', 'h<sup>(t)</sup> = [h→<sup>(t)</sup>, h←<sup>(t)</sup>]: each word sees the whole sentence. Not for language modelling. Sentence vector: final, mean or max state.')

T = K.topic(
    slug='sequence-labelling-ner', topic='nn-sequence-labelling', step=(3, 'Language models and RNNs', 'nn-rnn', 'Predict the next word: n-gram models and their limits, fixed window and recurrent neural language models, sequence labelling with BIO tags, and why LSTM and GRU fix vanishing gradients.', 'College and masters'),
    title='Sequence labelling, NER and bidirectional RNNs', short='NER and BiRNN', badge='3.2', minutes=45, added='2026-11-01',
    lead='Give every word a label: POS tagging, named entities with BIO tags, the 20,000 and 18,050 parameter questions, span F1, sentence classification and bidirectional RNNs.',
    desc='RNN uses for generation, labelling and classification, the RNN tagger and its loss, named entity types and why NER is hard, BIO tagging with 2n + 1 tags and the Jane Villanueva sentence, span level precision, recall and F1, the two lecture parameter counts, sentence vectors and bidirectional RNNs.',
    summary='RNN taggers, NER, BIO tags, span F1, the parameter questions and bidirectional RNNs.',
    keywords=['sequence labelling', 'POS tagging', 'NER', 'BIO', 'span F1', 'bidirectional RNN', 'sentence classification'],
    recap='<p>An RNN tagger outputs one label per word. BIO tags turn entity spans into such labels with 2n + 1 tags, and NER is scored on exact spans. Bidirectional RNNs let every word see the whole sentence, which helps tagging and classification but not language modelling.</p>')
