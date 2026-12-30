# NLP section, chapter 2.1: from symbols to word vectors. Source: FoVL lecture 2 slides 2 to 6 (one-hot vectors of
# size 500,000+, "Seattle motel" against "Seattle hotel", orthogonality, why WordNet synonym lists fail, distributional
# semantics and Firth 1957, the banking contexts, the 8 number banking and monetary vectors, embeddings as a
# distributed representation) and the lecture 2 recording.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('onehot', r'''
# One-hot vectors: every pair of different words has dot product 0
vocab = ["hotel", "motel", "banking", "monetary", "banana"]

def one_hot(word):
    return [1 if w == word else 0 for w in vocab]

def dot(a, b):
    return sum(x * y for x, y in zip(a, b))

print("hotel =", one_hot("hotel"))
print("motel =", one_hot("motel"))
print("hotel . motel =", dot(one_hot("hotel"), one_hot("motel")))
print("hotel . hotel =", dot(one_hot("hotel"), one_hot("hotel")))
''')

K.code('cosine', r'''
# The two dense vectors from the slide
import math
banking  = [0.286, 0.792, -0.177, -0.107, 0.109, -0.542, 0.349, 0.271]
monetary = [0.413, 0.582, -0.007, 0.247, 0.216, -0.718, 0.147, 0.051]

dot = sum(a * b for a, b in zip(banking, monetary))
nb = math.sqrt(sum(a * a for a in banking))
nm = math.sqrt(sum(b * b for b in monetary))
print("dot    =", round(dot, 4))
print("norms  =", round(nb, 4), round(nm, 4))
print("cosine =", round(dot / (nb * nm), 4))
''')

K.code('contexts', r'''
# Collect the context words of "banking" within a window of 2, from the three slide sentences
sents = ["government debt problems turning into banking crises as happened in 2009",
         "saying that Europe needs unified banking regulation to replace the hodgepodge",
         "India has just given its banking system a shot in the arm"]
m = 2
ctx = []
for s in sents:
    w = s.split()
    i = w.index("banking")
    ctx += w[max(0, i - m):i] + w[i + 1:i + 1 + m]
print(ctx)
''')

K.lesson('symbols', 'Words as symbols: the one-hot problem', f'''
<h3>The coat hooks in the kindergarten</h3>
<p>In a kindergarten every child has a hook for their coat. Above each there is a picture: a boat, a snail, an apple, a drum. Marie has the snail, her best friend Lotte has the drum. Does the drum say anything about Lotte? Does it say that the two like each other? Nothing at all. The pictures only have to be different. That is what they are there for.</p>
<p>For a long time words were given to computers in exactly this way. Each word has a hook. Hotel is hook number 8, motel is hook number 11, banana is number 5. If you want to say &ldquo;hotel&rdquo;, you write down a long row of zeros and put a single 1 in the eighth place. This is called a one-hot vector. One is hot, all the others are cold.</p>
{fxs(fx('One-hot vector', 'motel = [0 0 0 0 0 0 0 0 0 0 1 0 0 0 0] &nbsp; hotel = [0 0 0 0 0 0 0 1 0 0 0 0 0 0 0]', 'A localist representation: one position means one word.'),
     fx('Every pair is orthogonal', 'hotel · motel = 0 &nbsp; and &nbsp; ‖hotel − motel‖ = √2', 'All different words are equally far apart, so the vectors carry no similarity at all.', key=True))}
<p>The first box shows what it looks like. The second says what is wrong with it. If you want to know how similar two such rows are, you lay one on top of the other and multiply place by place. The 1 of the hotel falls on a 0 of the motel. The 1 of the motel falls on a 0 of the hotel. At the end a 0 comes out. Always, for any two different words. For the computer hotel and motel are just as different as hotel and banana.</p>
{code('onehot')}
<p>You can also see it as distances. Between hotel and motel it is 1.41, the root of two. Between hotel and banana it is 1.41 as well. Everybody is equally far from everybody else. In our ordinary space you couldn&rsquo;t even build that. Four points can be equally far from each other, as with a pyramid, but a fifth no longer finds a place. With half a million words you need half a million directions so that everybody can keep the same distance from everybody. That is a lot of effort for saying nothing.</p>
<p>The program does this with five words. Twice it lays rows on top of each other. Hotel on motel is 0. Hotel on hotel is 1. There is nothing in between. For this computer there is only &ldquo;the same&rdquo; and &ldquo;something else&rdquo;.</p>
<p>And the rows are long. In the example there are five places because there are five words. For real English you would need half a million. Half a million numbers for the word &ldquo;hotel&rdquo;, and 499,999 of them are zero.</p>
{scene('web search', '<p>Someone searches for "Seattle motel". A page about a "Seattle hotel" would be just as useful, but with one-hot vectors the words hotel and motel share nothing, so the search engine sees no match. The slide uses this exact example.</p>')}
<p>You can see from the search why this hurts. Somebody is standing in Seattle in the rain in the evening and types &ldquo;Seattle motel&rdquo;. There is a page with a wonderful, cheap hotel around the corner. The machine compares hooks. Not the same hook, so no hit. The person sleeps in the car.</p>
<h3>Couldn&rsquo;t you just write a list</h3>
<p>You could sit down and write: hotel and motel are similar. Banking and money are similar. People have done this for decades. There is a famous dictionary for it called WordNet. But there are three problems.</p>
<p>It is never finished. Next week there is a new word, and it isn&rsquo;t in it. It only knows yes or no, but similarity is something that comes in degrees: a motel is very like a hotel, a tent a little, a castle hardly at all. And it depends on what it is about. &ldquo;Good&rdquo; and &ldquo;proficient&rdquo; mean the same when you are talking about a tennis player. With an apple they don&rsquo;t.</p>
<p>So we need something that nobody has to write by hand, that knows shades, and that learns new words by itself.</p>
{note('One-hot vectors are not useless. They are how a word enters a network: multiplying a one-hot vector by an embedding matrix simply picks out one row. That lookup is the first step of word2vec.', 'tip')}
<p>Before we get there, a good word for the hooks. They aren&rsquo;t rubbish. They are the cloakroom ticket with which the word enters the machine. You hand in the ticket, and somebody fetches the right coat. The coat is what comes now.</p>
''', kw=['one-hot', 'localist representation', 'orthogonal', 'WordNet', 'sparse vector'])

K.lesson('context', 'You shall know a word by the company it keeps', f'''
<h3>The stranger at the party</h3>
<p>You are at a party and see somebody whom you don&rsquo;t know. You ask nobody, you only watch who they are standing with. First with the three from the choir. Then with the woman who teaches the piano. Then with somebody who is carrying a violin case. After half an hour you know quite a lot about this person, although you haven&rsquo;t spoken a word with them.</p>
<p>With words it works just as well. Let&rsquo;s take one that you don&rsquo;t know: tezgüino. &ldquo;A bottle of tezgüino is on the table.&rdquo; &ldquo;Everybody likes tezgüino.&rdquo; &ldquo;Don&rsquo;t have tezgüino before you drive.&rdquo; &ldquo;We make tezgüino out of maize.&rdquo; What is it? Nobody has explained it to you. And you know: an alcoholic drink, made from maize. You have looked at who it is standing with.</p>
<p>The English linguist John Rupert Firth put this into a sentence in 1957 that everybody in this subject knows by heart: you shall know a word by the company it keeps. This isn&rsquo;t a pretty saying, it is a building instruction. The whole of the rest of this section only does this one thing.</p>
{fxs(fx('Context of a word', 'context(<i>w</i>) = the words within a window of ±<i>m</i> positions around each occurrence of <i>w</i>', 'Many occurrences give many contexts. Together they describe the word.'))}
<p>Children learn most of their words in this way. Nobody has ever sat down with you and defined &ldquo;gradually&rdquo;, &ldquo;although&rdquo; or &ldquo;strange&rdquo;. You heard them, in this sentence and in that, and at some point you knew where they fit. A six-year-old knows several thousand words and has had perhaps fifty of them explained. So the idea isn&rsquo;t a trick that somebody thought up for computers. It is the oldest way of learning a language that there is.</p>
<p>&ldquo;Company&rdquo; has to be made a bit more exact so that a computer can work with it. Take each place at which the word occurs. Go two words to the left and two to the right. What is there belongs to the company. How far you go is called the window.</p>
{table(['Left context', 'Word', 'Right context'], [['problems turning into', '<b>banking</b>', 'crises as happened'], ['Europe needs unified', '<b>banking</b>', 'regulation to replace'], ['given its', '<b>banking</b>', 'system a shot']])}
<p>Three sentences from newspapers in which &ldquo;banking&rdquo; occurs. On the left and on the right there is what is standing around it. Cover up the middle column and show it to somebody. &ldquo;Turning into ... crises.&rdquo; &ldquo;Unified ... regulation.&rdquo; &ldquo;Its ... system.&rdquo; They will guess it, or something very like it: financial, monetary, economic. And that is the point. If two words fit into the same gap, they mean something similar.</p>
{code('contexts')}
<p>The program collects the neighbours. In the list there is also &ldquo;as&rdquo;, &ldquo;to&rdquo; and &ldquo;a&rdquo;. They say nothing about banks. With three sentences this is a nuisance. With three million sentences it doesn&rsquo;t matter any more, because &ldquo;a&rdquo; is next to everything, but &ldquo;crises&rdquo; and &ldquo;regulation&rdquo; are only next to a few.</p>
{viz('sgwindow')}
<p>Press Play. The window slides along the sentence. The word in the middle is the centre, everything in the window is its company. For each pair a line is written down. At the edge of the sentence there are fewer, because on one side there is nothing. This is a popular exam question, and we will come back to it in the next chapter: with eight words and a window of two there are 26 pairs and not 32.</p>
<p>Then make the window wider. Now words that are far away belong to it as well. This changes what is found. With a small window you find words that could stand in the same place in the sentence, like &ldquo;Monday&rdquo; and &ldquo;Tuesday&rdquo;. With a large one you find words that are about the same topic, like &ldquo;bank&rdquo; and &ldquo;loan&rdquo;.</p>
{ladder(
    '<p>If you hear an unknown word used with "spoon", "plate" and "hungry", you guess it is about food. Computers do the same by looking at neighbour words.</p>',
    '<p>The distributional hypothesis says words in similar contexts have similar meanings. Count based methods (co-occurrence matrices) and prediction based methods (word2vec) both turn context statistics into vectors.</p>',
    '<p>Formally, skip-gram with negative sampling implicitly factorises a shifted pointwise mutual information matrix, PMI(w, c) − log k (Levy and Goldberg, 2014), so prediction and counting are two views of one quantity.</p>',
    '<p>Static vectors give one point per word type, so the two senses of bank share a vector. Contextual models (ELMo, BERT) compute a new vector for every occurrence, and probing studies ask what linguistic structure those vectors encode.</p>')}
''', kw=['distributional semantics', 'Firth', 'context window', 'context words', 'co-occurrence'])

K.lesson('vectors', 'Dense word vectors and cosine similarity', f'''
<h3>An address in the city of words</h3>
<p>A small aside about the word &ldquo;vector&rdquo;, because it frightens a lot of people. It is a list of numbers in a fixed order. No more than that. The coordinates on a map are a vector with two numbers. Height, weight and shoe size of a person are one with three. If somebody has lists like this for many things, they can say who is similar to whom. A list with 300 numbers is no different, only you can&rsquo;t draw it any more.</p>
<p>How do you describe where somebody lives? You could give every house a number, from 1 to 80,000. Then you would know nothing about whether two houses are close together. Or you give two numbers: so far to the east, so far to the north. Now you can see at a glance who is neighbours with whom.</p>
<p>This is the step from the hook to the word vector. Each word gets a short row of numbers, for example 300. You can imagine them as an address in a city with 300 directions. The addresses are chosen so that words that keep similar company live close together. Hotel and motel are in the same street. The banana is at the other end of the city.</p>
<p>What do the individual numbers mean? Usually nothing that you could put a name to. It isn&rsquo;t &ldquo;place 7 is how much it has to do with money&rdquo;. The meaning is spread over all of them, like the taste of a soup, which isn&rsquo;t in any one ingredient. This is why people speak of a distributed representation.</p>
<h3>How near is near</h3>
{fxs(fx('Dot product', '<b>a</b> · <b>b</b> = ∑<sub>i</sub> a<sub>i</sub>b<sub>i</sub>', 'Large when the vectors point the same way. Word2vec uses it directly as a similarity score.', key=True),
     fx('Cosine similarity', 'cos(<b>a</b>, <b>b</b>) = ' + frac('<b>a</b> · <b>b</b>', '‖<b>a</b>‖ ‖<b>b</b>‖'), '1 for the same direction, 0 for unrelated, −1 for opposite. It ignores vector length.', key=True))}
<p>There are two ways of measuring. For the first you multiply place by place and add everything up. If two numbers have the same sign, that gives something positive, if not, something negative. If the two point in the same direction, a lot comes together.</p>
<p>The second does the same but divides by the lengths. Imagine two arrows. The first question is a mixture of &ldquo;do they point the same way?&rdquo; and &ldquo;how long are they?&rdquo;. The second only asks about the direction. 1 means exactly the same direction, 0 means at right angles, −1 exactly opposite. It is called cosine similarity, and you will meet it everywhere from now on.</p>
{viz('onehot')}
<p>You choose two words by their place in the list. Begin with 1 and 2, hotel and motel. At the hooks 0, with the dense ones 0.99. Then 1 and 5, hotel and banana. At the hooks still 0. With the dense ones it is even below zero now. That is the difference in one picture: the hooks give the same answer to both questions.</p>
<p>Then write a sixth line, &ldquo;inn 0.7 0.7 0.0&rdquo;, and compare. Notice what happens to the hooks. For each new word all the rows become one place longer. The dense ones stay as they are.</p>
{steps('Worked example: banking against monetary from the slide', [
    'banking = (0.286, 0.792, −0.177, −0.107, 0.109, −0.542, 0.349, 0.271).',
    'monetary = (0.413, 0.582, −0.007, 0.247, 0.216, −0.718, 0.147, 0.051).',
    'Dot product = 1.0317. Lengths ‖banking‖ = 1.1193 and ‖monetary‖ = 1.0755.',
    eq('cos = 1.0317 ÷ (1.1193 × 1.0755) = 0.857, close in meaning')])}
<p>These two rows are from the lecture. Eight numbers for &ldquo;banking&rdquo;, eight for &ldquo;monetary&rdquo;. Run your eye over them. The second place is large in both. The sixth is strongly negative in both. That alone shows that they belong together. If you calculate it, 0.857 comes out.</p>
{code('cosine')}
<p>The program does it in four lines. Multiply and add up, 1.0317. The lengths, 1.1193 and 1.0755. Then divide. Try it by hand with the first two places so that you have done it once.</p>
{deep('why the dot product and not the distance', '<p>For unit length vectors the two agree: ‖a − b‖² = 2 − 2 cos(a, b). Word2vec scores with the raw dot product, which also grows with vector length, and frequent words tend to get longer vectors. That is why similarity is reported with cosine, which removes length. In high dimensions random vectors are almost orthogonal, so a cosine of 0.86 between two 300 dimensional vectors is a very strong signal.</p>')}
<p>What can you do with such addresses? More than you would think. You can search in a shop and find &ldquo;sofa&rdquo; if somebody types &ldquo;couch&rdquo;. You can see which of ten thousand customer letters are about the same thing. You can notice that a sentence is about sport before you know the rules. All of this used to be work by hand with long lists. Now it is a comparison of rows of numbers, and a computer does that a thousand million times a second.</p>
<p>In this box there is something that contradicts our feeling. In a room with three directions two random arrows are often fairly similar. In a room with 300 directions they are almost always at right angles to each other. There is simply so much space. So if a cosine of 0.86 comes out there, that is no accident. It is as if two people out of eight thousand million had independently chosen the same holiday flat.</p>
{note('Cosine similarity is not a probability and can be negative. Do not compare a cosine with a probability.', 'warn')}
<h3>A second example: the seating plan of Kinsale</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Irish harbour town of Kinsale, Dervla has a guest house with a long breakfast table. On the first evening she always lets the guests sit where they like, and she watches. Her niece Aoife, who is helping her for the summer, thinks that this is because she is lazy.</p>
<p>&ldquo;Who is the man in the green jumper?&rdquo; asks Aoife on Tuesday. &ldquo;I don&rsquo;t know,&rdquo; says Dervla. &ldquo;But he was sitting next to the two with the binoculars. And then he stood at the window with the lady who was asking about the tides.&rdquo; &ldquo;And?&rdquo; &ldquo;Birds,&rdquo; says Dervla. The next morning he asks where he can see puffins.</p>
<p>Aoife wants to do it properly. She makes a list with a row for each guest. Room 4, room 7, room 9. &ldquo;That doesn&rsquo;t tell you anything,&rdquo; says her aunt. &ldquo;Four is next to five. But the people in four have nothing to do with the people in five.&rdquo; So she makes a different one. For each guest she notes down how often they have sat with whom. After three days there are rows of numbers on it, and she lays two of them next to each other. The man in green and a quiet woman from room 2 have never spoken to each other. But their rows look almost the same. Both with the binoculars, both with the lady with the tides, neither of them with the golfers.</p>
<p>On Friday Dervla puts these two next to each other. After ten minutes they are talking so loudly about terns that a golfer turns round.</p>
<p>&ldquo;How did you know?&rdquo; asks Aoife. &ldquo;They don&rsquo;t know each other.&rdquo; &ldquo;They don&rsquo;t have to,&rdquo; says Dervla. &ldquo;They know the same people.&rdquo;</p>
<p>With one guest it doesn&rsquo;t work. A teacher called Fintan sits with everybody. With the golfers, with the bird people, with the children. His row is full of numbers, and it is similar to all of them and to none. &ldquo;And what is he?&rdquo; asks Aoife. Dervla thinks about it for a long time. &ldquo;Polite,&rdquo; she says.</p>
<h3>A wrong belief: words that are near each other mean the same</h3>
<p>It would be different if you asked people instead of texts. For &ldquo;coffee&rdquo; and &ldquo;cup&rdquo; many would say: they belong together. For &ldquo;coffee&rdquo; and &ldquo;tea&rdquo; they would say: they are similar. These are two different things, belonging together and being similar, and the addresses mix the two. Which of them comes through more strongly depends on the size of the window. With a small one you tend to get tea, with a large one the cup.</p>
<p>They keep the same company, that is all. &ldquo;Good&rdquo; and &ldquo;bad&rdquo; fit into almost the same gaps. &ldquo;The film was ...&rdquo;. &ldquo;A really ... idea.&rdquo; So they live in the same street, although they are opposites. For a machine that is supposed to find out whether a customer is satisfied, this is a disaster. &ldquo;Monday&rdquo; and &ldquo;Friday&rdquo; are close together and nobody would want to swap them. So don&rsquo;t read &ldquo;near&rdquo; as &ldquo;the same&rdquo;. Read it as &ldquo;can stand in the same places&rdquo;.</p>
<p>And there is a second thing that this kind of address can&rsquo;t do. Each word gets only one. The bank by the river and the bank with the money live in the same flat, somewhere halfway between the two. Later models give each word a new address in each sentence. You will find this in the last chapters.</p>
<h3>What you should take with you</h3>
<p>A one-hot vector is a hook, and hooks say nothing about similarity. The meaning of a word shows in the company it keeps. If you give each word a short row of numbers so that words with similar company are close together, you can measure similarity, and you use the cosine for it, which only looks at the direction. How these numbers come about nobody has told you yet. That is the next chapter.</p>
<p>Something for today: take a rare word that you know but your friends don&rsquo;t. Write four sentences in which it occurs, without explaining it. Let them guess what it means. Then look at which sentence gave it away.</p>
''', kw=['word vector', 'embedding', 'dense vector', 'cosine similarity', 'dot product', 'distributed representation'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A one-hot vector for a vocabulary of 50,000 words has how many 1s?', ['0', '1', '2', '50,000'], 1, 'One hot.', 'Exactly one position is 1.')
K.quiz('e', 'The dot product of the one-hot vectors of hotel and motel is', ['1', '0', '0.5', '−1'], 1, 'No shared position.', 'They are orthogonal.')
K.quiz('e', '"You shall know a word by the company it keeps" was said by', ['Turing', 'Firth', 'Chomsky', 'Shannon'], 1, '1957.', 'J. R. Firth.')
K.quiz('e', 'Another name for a word vector is', ['a token', 'a word embedding', 'a parse tree', 'a lemma'], 1, 'Slide note.', 'Word vectors are also called embeddings or neural word representations.')
K.quiz('m', 'Why does WordNet not solve word similarity?', ['It is too small to download', 'Synonym lists are incomplete, similarity is graded and context changes meaning', 'It is only in French', 'It uses one-hot vectors'], 1, 'Three reasons on the slide.', 'Hand made lists cannot keep up and are all or nothing.')
K.quiz('m', 'Cosine similarity of (1, 2) and (2, 4) is', ['0', '0.5', '1', '2'], 2, 'Same direction.', 'One is twice the other, so the angle is 0.')
K.quiz('m', 'A distributed representation means', ['each dimension is one word', 'meaning is spread across many dimensions', 'the vector is stored on many computers', 'the vector is random'], 1, 'Opposite of localist.', 'No single number means "money". The pattern does.')
K.quiz('m', 'Which pair should have the highest cosine in good embeddings?', ['banking and skillet', 'banking and monetary', 'banking and banana', 'banking and the'], 1, 'Similar contexts.', 'Both appear near finance words.')
K.quiz('h', 'The Euclidean distance between any two different one-hot vectors is', ['0', '1', '√2', 'the vocabulary size'], 2, 'Two positions differ by 1.', '√(1² + 1²) = √2, the same for every pair.')
K.quiz('h', 'For unit vectors a and b, ‖a − b‖² equals', ['cos(a, b)', '2 − 2 cos(a, b)', '1 − cos(a, b)', 'a · b'], 1, 'Expand the square.', '‖a‖² + ‖b‖² − 2a·b = 2 − 2 cos.')
K.quiz('h', 'Multiplying a one-hot vector by an embedding matrix', ['adds all rows', 'selects one row, the word’s vector', 'gives a probability', 'normalises the matrix'], 1, 'Only one 1.', 'It is a table lookup.')
K.quiz('x', 'Levy and Goldberg showed that skip-gram with negative sampling implicitly factorises', ['the identity matrix', 'a shifted PMI matrix, PMI − log k', 'the adjacency matrix of WordNet', 'the one-hot matrix'], 1, 'Counting meets predicting.', 'The optimum satisfies u·v = PMI(w, c) − log k.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Vocabulary of 500,000 words. How many numbers are in one one-hot vector?', '500000', 'Length = vocabulary size.', ['One position per word.', 'All but one are 0.', eq('500,000')], check=500000, tol=1e-9)
K.calc('e', 'Dot product of (1, 2, 0) and (0, 1, 3)?', '2', 'Multiply position by position and add.', ['1 × 0 = 0.', '2 × 1 = 2, 0 × 3 = 0.', eq('2')], check=2, tol=1e-9)
K.calc('e', 'Cosine of (1, 0) and (0, 1)?', '0', 'Dot product first.', ['Dot = 0.', 'Both lengths are 1.', eq('cos = 0, unrelated')], check=0, tol=1e-9)
K.calc('m', 'Cosine of (3, 4) and (4, 3). Two decimals.', '0.96', 'Lengths are 5.', ['Dot = 12 + 12 = 24.', 'Lengths 5 and 5.', eq('cos = 24 ÷ 25 = 0.96')], check=0.96, tol=1e-9)
K.calc('m', 'Dot product of the slide vectors banking and monetary. Four decimals.', '1.0317', 'Eight products.', ['0.286 × 0.413 + 0.792 × 0.582 = 0.1181 + 0.4609.', 'Add the other six products: 0.0012 − 0.0264 + 0.0235 + 0.3892 + 0.0513 + 0.0138.', eq('dot = 1.0317')], check=1.031696, tol=5e-5)
K.calc('m', 'Cosine of banking and monetary. Three decimals.', '0.857', 'Divide by both lengths.', ['‖banking‖ = 1.1193.', '‖monetary‖ = 1.0755.', eq('1.0317 ÷ 1.2038 = 0.857')], check=0.8570493105815337, tol=5e-4)
K.calc('m', 'Distance between two different one-hot vectors. Four decimals.', '1.4142', '√2.', ['They differ in two places.', 'Each difference is 1.', eq('√2 = 1.4142')], check=2 ** 0.5, tol=5e-5)
K.calc('h', 'A sentence of 8 words, window 2 on each side. How many (centre, context) pairs?', '26', 'Edge words have fewer neighbours.', ['Words 1 and 8 have 2 neighbours each, words 2 and 7 have 3.', 'Words 3 to 6 have 4 each: 16.', eq('2 + 3 + 16 + 3 + 2 = 26')], check=26, tol=1e-9)
K.calc('h', 'In "problems turning into banking crises as", how many context words does banking have with window 2?', '4', 'Two left, two right.', ['Left: turning, into.', 'Right: crises, as.', eq('4')], check=4, tol=1e-9)
K.calc('h', 'V = 10,000 and d = 300. How many numbers does a table of dense vectors need, against a table of one-hot vectors?', '3000000', 'V × d for dense.', ['Dense: 10,000 × 300 = 3,000,000.', 'One-hot: 10,000 × 10,000 = 100,000,000.', eq('3,000,000, about 33 times less')], check=3000000, tol=1e-9)
K.calc('x', 'Unit vectors a and b have cosine 0.857. What is ‖a − b‖? Three decimals.', '0.535', '‖a − b‖² = 2 − 2cos.', ['2 − 2 × 0.857 = 0.286.', 'Square root.', eq('‖a − b‖ = 0.535')], check=(2 - 2 * 0.857) ** 0.5, tol=5e-4)

# ---------------------------------------------------------------- assignments
K.assign('onehot', 'e', 'Build one-hot vectors',
         '<p>Write <code>one_hot(word, vocab)</code> returning a list with 1 at the position of word in vocab and 0 elsewhere. Write <code>dot(a, b)</code> as well.</p>',
         '''
def one_hot(word, vocab):
    pass

def dot(a, b):
    pass
''', [('one_hot("motel", ["hotel", "motel", "inn"])', [0, 1, 0]), ('dot(one_hot("hotel", ["hotel", "motel"]), one_hot("motel", ["hotel", "motel"]))', 0), ('dot([1, 2, 3], [4, 5, 6])', 32)],
         '''
def one_hot(word, vocab):
    return [1 if w == word else 0 for w in vocab]

def dot(a, b):
    return sum(x * y for x, y in zip(a, b))
''', 'A list comprehension does it in one line.', '<p>Different words always give dot product 0.</p>')
K.assign('cos', 'm', 'Cosine similarity and the nearest word',
         '<p>Write <code>cosine(a, b)</code> rounded to 4 decimals and <code>nearest(word, vecs)</code> where vecs is a dict from word to vector. Return the other word with the highest cosine.</p>',
         '''
import math

def cosine(a, b):
    pass

def nearest(word, vecs):
    pass
''', [('cosine([3, 4], [4, 3])', 0.96), ('nearest("hotel", {"hotel": [0.8, 0.6], "motel": [0.75, 0.65], "banana": [-0.6, 0.5]})', 'motel'), ('cosine([1, 0], [-1, 0])', -1.0)],
         '''
import math

def cosine(a, b):
    d = sum(x * y for x, y in zip(a, b))
    return round(d / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))), 4)

def nearest(word, vecs):
    return max((w for w in vecs if w != word), key=lambda w: cosine(vecs[word], vecs[w]))
''', 'Leave the word itself out, or it would always be its own nearest neighbour.', '<p>This is the similar_words function of the class notebook.</p>')
K.assign('ctx', 'h', 'Context counts',
         '<p>Write <code>contexts(sentences, word, m)</code> that returns a dict from each context word to how many times it appears within m positions of word, over all sentences (lists of tokens).</p>',
         '''
def contexts(sentences, word, m):
    pass
''', [('contexts([["cats", "like", "milk"], ["dogs", "like", "milk"]], "like", 1)', {'cats': 1, 'milk': 2, 'dogs': 1}),
      ('contexts([["a", "b", "a", "c"]], "a", 1)', {'b': 2, 'c': 1}), ('contexts([["x"]], "y", 2)', {})],
         '''
def contexts(sentences, word, m):
    out = {}
    for s in sentences:
        for i, w in enumerate(s):
            if w != word:
                continue
            for j in range(max(0, i - m), min(len(s), i + m + 1)):
                if j != i:
                    out[s[j]] = out.get(s[j], 0) + 1
    return out
''', 'Two loops: over the occurrences, then over the window.', '<p>These counts are one row of the co-occurrence matrix of chapter 2.4.</p>')

K.must('One-hot', 'Length = vocabulary size (500,000+), one 1. Every pair is orthogonal (dot 0, distance √2), so one-hot vectors carry no similarity.')
K.must('Distributional semantics', 'A word’s meaning comes from the words near it (Firth 1957). Context = words within ±m positions.')
K.must('Word vectors', 'Dense, short, learned so that words in similar contexts get similar vectors. Also called embeddings. A distributed representation.')
K.must('Similarity', 'Dot product and cosine = a·b ÷ (‖a‖‖b‖). banking against monetary: cosine 0.857.')
K.must('WordNet fails', 'Incomplete synonym lists, similarity is graded not binary, and context changes meaning.')

T = K.topic(
    slug='word-meaning', topic='nn-word-meaning', step=(2, 'Word vectors', 'nn-vectors', 'Turn words into vectors that capture meaning: one-hot vectors and their limits, word2vec with softmax and negative sampling, co-occurrence counts, GloVe, and how to test and improve embeddings.', 'College'),
    title='From symbols to word vectors', short='Word meaning', badge='2.1', minutes=30, added='2026-11-01',
    lead='Find out why one-hot vectors cannot say that hotel and motel are alike, and how the company a word keeps gives it a dense vector whose direction carries meaning.',
    desc='One-hot vectors and orthogonality, the Seattle motel problem, why WordNet fails, distributional semantics and Firth, context windows, dense word vectors, dot product and cosine similarity with the banking and monetary vectors from the slide.',
    summary='One-hot vectors, distributional semantics, context windows, dense embeddings and cosine similarity.',
    keywords=['one-hot', 'distributional semantics', 'word vector', 'embedding', 'cosine similarity', 'Firth'],
    recap='<p>One-hot vectors make every word equally far from every other. Distributional semantics replaces them with dense vectors learned from neighbouring words, and cosine similarity measures how close two meanings are.</p>')
