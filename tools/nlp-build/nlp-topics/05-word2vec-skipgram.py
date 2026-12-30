# NLP section, chapter 2.2: word2vec with the full softmax. Source: FoVL lecture 2 slides 7 to 20 (Mikolov et al.
# 2013, centre and outside words, the window of size 2 around "banking", the likelihood and its three transformations,
# the prediction function as dot product, exponentiation and softmax, the network view with a one-hot input, the
# WORD2VEC-SKIPGRAM pseudo-code, stochastic gradient descent, two vectors per word, skip-gram against CBOW against
# GloVe), the class notebook word2vec 1.ipynb (five sentences, window 1, d = 3, η = 0.05, 500 epochs) and the
# practice questions on slides 123 and 124 of lecture 3.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from nlpkit import listing

K = Kit()

K.code('pairs', r'''
# Training pairs exactly as the notebook builds them (window = 1)
corpus = ["cats like milk", "cats drink milk", "dogs like milk", "dogs chase balls", "cats chase balls"]
sentences = [s.split() for s in corpus]
vocab = sorted(set(w for s in sentences for w in s))
word_to_id = {w: i for i, w in enumerate(vocab)}
print("Vocabulary:", vocab)

window = 1
pairs = []
for sentence in sentences:
    ids = [word_to_id[w] for w in sentence]
    for i, center in enumerate(ids):
        for j in range(max(0, i - window), min(len(ids), i + window + 1)):
            if i != j:
                pairs.append((center, ids[j]))
print(len(pairs), "pairs, first six:", pairs[:6])
''')

K.code('softmax', r'''
# Forward pass and loss for one (centre, context) pair, as in the sgstep animation
import math
h = [0.2, 0.1]                                   # E[cats]
U = {"cats": [0.1, 0.3], "like": [0.5, -0.2], "milk": [0.2, 0.4], "dogs": [-0.3, 0.1]}

scores = {w: sum(a * b for a, b in zip(h, u)) for w, u in U.items()}
Z = sum(math.exp(s) for s in scores.values())
probs = {w: math.exp(s) / Z for w, s in scores.items()}
for w in U:
    print(w.ljust(5), "score", round(scores[w], 3), "p", round(probs[w], 4))
print("loss for context 'like':", round(-math.log(probs["like"]), 4))
''')

NB = '''
np.random.seed(42)
E = np.random.randn(V, d) * 0.1          # input (centre) vectors, one row per word
W = np.random.randn(d, V) * 0.1          # output weights, one column per word

def softmax(x):
    x = x - np.max(x)
    exp_x = np.exp(x)
    return exp_x / np.sum(exp_x)

for epoch in range(epochs):              # epochs = 500, learning_rate = 0.05, d = 3
    np.random.shuffle(pairs)
    for center, context in pairs:
        h = E[center].copy()             # forward pass
        scores = h @ W
        probabilities = softmax(scores)
        loss = -np.log(probabilities[context] + 1e-12)
        error = probabilities.copy()     # backpropagation
        error[context] -= 1
        gradient_W = np.outer(h, error)
        gradient_h = W @ error
        W -= learning_rate * gradient_W
        E[center] -= learning_rate * gradient_h
'''
NB_OUT = '''Learned word embeddings:
balls [-1.266 -1.971 -1.919]
cats [ 0.009 -1.334  0.439]
chase [ 1.113  0.284 -1.355]
dogs [-1.852 -1.044  0.163]
drink [0.983 1.665 1.2  ]
like [-0.486  1.588 -0.12 ]
milk [-0.314 -0.637  2.018]
Words similar to cats: [('milk', 0.577), ('dogs', 0.483), ('balls', 0.417)]
Words similar to dogs: [('balls', 0.634), ('cats', 0.483), ('milk', 0.345)]'''

K.lesson('idea', 'The word2vec idea: predict the neighbours', f'''
<h3>The game in the back seat</h3>
<p>On long car journeys there is a game. Somebody says a word, and the others have to say what was next to it in the book that is being read aloud. &ldquo;Pirate.&rdquo; &ldquo;Ship!&rdquo; &ldquo;Treasure!&rdquo; &ldquo;One-legged!&rdquo; At the beginning everybody guesses anything. After three chapters they are astonishingly good. Nobody has practised vocabulary. They have only been guessing neighbours all the time.</p>
<p>This is word2vec. In 2013 Tomas Mikolov and his colleagues at Google let a computer play this game with thousands of millions of words. The rules fit on a beer mat. Go along a long text. At each place there is a word in the middle. Guess its neighbours. If you were wrong, change the addresses of the words a little so that you guess better next time.</p>
<p>And now the strange thing. The guessing itself doesn&rsquo;t interest anybody. When the game is over, it is thrown away. What you keep are the addresses. In order to be able to guess well, the machine had to put words with similar neighbours close together. Nobody asked it to do that. It happened along the way.</p>
{viz('sgwindow')}
<p>You know this picture from the last chapter. The window slides, and pairs are written down. Now you know what for. Each pair is one round of the game: this word was in the middle, that one next to it.</p>
{fxs(fx('Likelihood of the whole text', 'L(θ) = ∏<sub>t=1</sub><sup>T</sup> ∏<sub>−m ≤ j ≤ m, j ≠ 0</sub> P(w<sub>t+j</sub> | w<sub>t</sub>, θ)', 'θ is every word vector. The product runs over every position and every neighbour in the window.'),
     fx('Objective to minimise', 'J(θ) = −' + frac('1', 'T') + ' ∑<sub>t</sub> ∑<sub>j</sub> log P(w<sub>t+j</sub> | w<sub>t</sub>, θ)', 'The average negative log likelihood.', key=True))}
<p>The first line looks terrible, but it says something simple. Go through the whole text, at each place through all the neighbours, and multiply how likely your model considered each one. The better the addresses, the larger the product. The Greek letter theta is all the addresses together, all the knobs.</p>
{steps('Three transformations of the likelihood, from the slide', [
    'Take the log: products become sums and tiny numbers no longer underflow.',
    'Put a minus sign in front: optimisers minimise, so we minimise the negative log likelihood.',
    'Divide by T: the average does not grow with the length of the corpus.',
    eq('Minimising J is the same as maximising the likelihood L')])}
<p>These three transformations are the same as with the language model in the first section. You take the logarithm so that you can add instead of multiplying. You put a minus in front so that small is good. You divide by the length so that a long text isn&rsquo;t more expensive than a short one. And what comes out is a cost, a bowl, and you walk down it.</p>
{code('pairs')}
<p>Here are the five sentences with which class practised. Cats like milk. Cats drink milk. Dogs like milk. Dogs chase balls. Cats chase balls. Seven words, 20 pairs. The numbers are the hooks: 1 is cats, 5 is like. So the first pair is &ldquo;cats, like&rdquo;, and the second is the same the other way round.</p>
<p>It is worth thinking for a moment about how much text is needed. With five sentences you can only show how it works. The vectors that made word2vec famous were trained on a hundred thousand million words from news. A person who reads for eight hours every day would need well over a thousand years for that. The machine was finished in a day. It didn&rsquo;t understand anything while doing so, but it saw every word in more kinds of company than any human ever will.</p>
<p>Before you read on, look at the sentences. Who has similar company? Cats is next to like, drink and chase. Dogs is next to like and chase. So these two should end up close together. We will see.</p>
{scene('guessing a missing word', '<p>On a phone keyboard, after "I will call you" the words "later" and "tomorrow" are offered. A model that has seen millions of sentences learns that both often sit in the same places, so their vectors end up close. Word2vec is that guessing game played on a whole corpus, keeping the vectors and throwing away the guesses.</p>')}
''', kw=['word2vec', 'skip-gram', 'centre word', 'context word', 'likelihood', 'objective function'])

K.lesson('predict', 'The prediction function: dot, exponentiate, normalise', f'''
<h3>How do you turn addresses into a guess</h3>
<p>At a village fair there is a tombola. Each ticket has a prize, and you want to know how likely it is that you will win the ham. You count the hams and divide by all the tickets. That is a chance: my share divided by the whole.</p>
<p>The machine has to do something like this as well. It has the address of the word in the middle and the addresses of all the others. It is supposed to say: &ldquo;crises&rdquo; 12 percent, &ldquo;as&rdquo; 3 percent, &ldquo;skillet&rdquo; as good as nothing. Together they have to make 100. It gets there in three steps.</p>
{fxs(fx('Skip-gram prediction function', 'P(o | c) = ' + frac('exp(u<sub>o</sub> · v<sub>c</sub>)', '∑<sub>w ∈ V</sub> exp(u<sub>w</sub> · v<sub>c</sub>)'), 'Step 1 dot product (similarity), step 2 exp (always positive), step 3 divide by the sum (a distribution).', key=True),
     fx('Softmax', 'softmax(x)<sub>i</sub> = ' + frac('exp(x<sub>i</sub>)', '∑<sub>j</sub> exp(x<sub>j</sub>)'), '"Max" because large scores dominate, "soft" because small ones still get some probability.'))}
<p>First: how well do the two addresses go together? That is the dot product from the last chapter. A number comes out that can be anything, even negative. Second: make something positive out of it. For this you take e to the power of it. Minus three becomes a small number, plus three a large one. Third: divide by the sum over all the words. This is your share of the tombola.</p>
<p>The whole thing has a name that you will meet everywhere from now on, softmax. &ldquo;Max&rdquo; because the largest wins most of the time. &ldquo;Soft&rdquo; because the others still get something. A hard max would say: only the best counts. This one says: mostly the best.</p>
{table(['Step', 'What it does', 'Why'], [['1. Dot product u<sub>o</sub>·v<sub>c</sub>', 'Scores how compatible the two words are', 'banking and crises score high, banking and skillet low'], ['2. Exponentiate', 'Makes every score positive', 'Probabilities cannot be negative, and big scores grow much bigger'], ['3. Normalise', 'Divides by the sum over the vocabulary', 'The probabilities add to 1']])}
<p>Take a small example with your head. Three words have the scores 2, 1 and 0. e to the power of them is about 7.4, 2.7 and 1. Together 11.1. So the first gets 67 percent, the second 24, the third 9. The first was only twice as large as the second, but it gets nearly three times as much. And if you add 10 to all three scores, exactly the same comes out. Only the distances between the scores count, not how high they are. This is a property that often helps with exam questions.</p>
<p>Go through the three rows and ask yourself each time what would happen without this step. Without the first there is no comparison. Without the second there would be chances below zero. Without the third they wouldn&rsquo;t add up to anything sensible.</p>
<h3>Why each word has two addresses</h3>
<p>This is a point at which many people stumble. Each word has one address for when it is in the middle, and another for when it is a neighbour. That doesn&rsquo;t mean that it has two meanings. It has two roles. You are a different person at your own birthday party from the one you are at somebody else&rsquo;s.</p>
<p>There is a practical reason for it too. A word is hardly ever next to itself. &ldquo;Milk milk&rdquo; doesn&rsquo;t occur. If there were only one address, then the word would fit itself best of all, because nothing points so exactly in its own direction as itself. The model would always be guessing &ldquo;milk&rdquo; next to milk. With two addresses this problem doesn&rsquo;t exist.</p>
{viz('sgstep')}
<p>Here you can watch one single round. On the left the hook of the middle word is handed in, and its row comes out. That is h. Then it is compared with every neighbour address, four scores. Softmax turns them into four chances. At the bottom you see the error and what is changed because of it. Leave the middle word at cats and the true neighbour at like. Set the learning rate to 0, and nothing moves. Then set it to 1. The chance for &ldquo;like&rdquo; goes up. That is the whole sense of the exercise.</p>
<p>Then make the third neighbour address ten times as large. All of a sudden &ldquo;milk&rdquo; takes nearly everything. Softmax reacts very strongly to large numbers. This is worth remembering, because many mysterious failures in training come from it.</p>
{code('softmax')}
<p>The program does the same round. Look at the output. At the beginning all four are close together, around a quarter. The model knows as good as nothing. For &ldquo;like&rdquo; it says 0.26, and because the logarithm of it is taken with a minus, the cost is 1.35. If it had guessed blindly, one quarter for each, it would have been 1.39. So it is only a hair better than blind.</p>
{note('Sigmoid or softmax? The lecture answer: sigmoid for a yes or no (binary) decision, softmax for picking one of many classes. Full word2vec picks one word out of V, so it uses softmax. Negative sampling turns it into many yes or no decisions, so it uses sigmoids.', 'exam')}
<p>This question comes up in nearly every exam. If it is a yes or a no, take the sigmoid. If it is one of many, take softmax. And sigmoid is nothing but a softmax with two possibilities. You can work that out if you like.</p>
''', kw=['softmax', 'prediction function', 'two vectors per word', 'one-hot input', 'embedding matrix', 'dot product'])

K.lesson('train', 'Training: the gradient and the notebook loop', f'''
<h3>What you expected and what came</h3>
<p>You are expecting visitors and have laid the table for four, because on average four people come. Then six are standing at the door. What do you learn? The difference. Next time you will set out a little more. If exactly four had come, you would have changed nothing.</p>
<p>The rule by which word2vec learns is just this. Take what really came. Take away what you had expected. Move in this direction.</p>
{fxs(fx('Gradient for the centre vector', frac('∂J', '∂v<sub>c</sub>') + ' = −u<sub>o</sub> + ∑<sub>w ∈ V</sub> P(w | c) u<sub>w</sub>', 'Observed context vector against the expected context vector under the model.', key=True),
     fx('In the notebook’s matrix form', 'error = p − y, &nbsp; ∂J/∂h = W · error, &nbsp; ∂J/∂W = h ⊗ error', 'y is the one-hot vector of the true context word. ⊗ is the outer product.'),
     fx('Stochastic gradient descent', 'θ ← θ − η ∇<sub>θ</sub> J<sub>window</sub>(θ)', 'Update after each sampled window, not after the whole corpus.'))}
<p>You will come across this pattern, &ldquo;what came minus what I expected&rdquo;, in so many places that you should give it a permanent place in your head. It is in the neuron from chapter 1.2. It is here. It is in GloVe, in the RNN and in the largest models of today. Whenever a softmax or a sigmoid is measured with the logarithm, this simple difference is left at the end. It is one of the few places in mathematics where something becomes simpler when you calculate it to the end.</p>
<p>Read the first line from right to left. The sum is the average neighbour, weighted by how likely the model considered each one. That is the expectation. In front of it is the real neighbour. The address of the middle word is pulled towards the real one and pushed away from what was expected. If the two are the same, nothing happens any more. Then it has understood.</p>
{steps('Derive the centre gradient in three lines', [
    'log P(o | c) = u<sub>o</sub>·v<sub>c</sub> − log ∑<sub>w</sub> exp(u<sub>w</sub>·v<sub>c</sub>).',
    'Differentiate the first term: u<sub>o</sub>. Differentiate the log sum: ∑<sub>w</sub> exp(u<sub>w</sub>·v<sub>c</sub>) u<sub>w</sub> ÷ ∑<sub>x</sub> exp(u<sub>x</sub>·v<sub>c</sub>) = ∑<sub>w</sub> P(w | c) u<sub>w</sub>.',
    eq('∂(−log P(o | c)) ÷ ∂v<sub>c</sub> = −u<sub>o</sub> + ∑<sub>w</sub> P(w | c) u<sub>w</sub>')])}
<p>This derivation is short and likely to come up in the exam. The logarithm of a fraction is a difference. The first part is a product, and if you take the derivative of it, the other factor is left. For the second you need the chain rule once: the sum itself goes under the line, and what was in the exponent comes in front. If you look closely, you see that the softmax has turned up again. That isn&rsquo;t a coincidence, it is why people chose it.</p>
{listing(NB, NB_OUT, title='word2vec 1.ipynb, the training cell (full softmax)', cap='Output recorded in the class notebook')}
<p>This is the notebook from class. Look for the parts that you know. Two tables with random numbers, E and W. A loop over 500 rounds. In it a loop over all the pairs, shuffled each time. For each pair the three steps. Then the error, that is the row of chances with 1 taken away at the right place. And then two lines in which something is changed. It isn&rsquo;t more than that.</p>
{viz('w2vtrain')}
<p>Now let it run and look at the map. At the beginning, with 0 rounds, all the dots are in a small heap in the middle. That is noise. Then they drift apart. Groups form. Look at who ends up near &ldquo;cats&rdquo;. Change the random seed, and all the numbers are different, but the groups remain more or less. This is as it should be. An address on its own means nothing. What means something is who lives next to whom.</p>
<p>Then add the sentence &ldquo;dogs drink milk&rdquo;. Now cats and dogs have even more company in common, and they move closer together.</p>
{note('J depends on every window in the corpus, possibly billions. Computing the full gradient before one update would take forever, so all neural NLP models use stochastic or mini batch gradient descent.', 'tip')}
{note('With full softmax the error vector p − y has V entries, so every single update touches all V output vectors. That is the cost negative sampling removes.', 'warn')}
<p>These two notes prepare the next chapter. The first: you don&rsquo;t wait until you have been through the whole text before you change something. Otherwise you would learn once a week. The second is the catch in the whole thing. For each single round the sum goes over all the words. With seven words nobody notices. With a hundred thousand it takes forever.</p>
''', kw=['gradient', 'SGD', 'mini batch', 'training loop', 'notebook', 'outer product', 'pseudo-code'])

K.lesson('variants', 'Skip-gram, CBOW and why two vectors', f'''
<h3>One guesses the neighbours, the other the gap</h3>
<p>There are two versions of the game. In the first somebody says the word in the middle, and you guess the neighbours. In the second somebody reads out the sentence with a hole in it, &ldquo;cats ... milk&rdquo;, and you guess what belongs in the hole. The first is called skip-gram, the second CBOW, which stands for continuous bag of words. Bag, because the neighbours are thrown into a bag and shaken. In which order they stood is lost.</p>
{table(['Model', 'Predicts', 'Learns'], [['Skip-gram', 'the context words from the centre word', 'vectors that capture co-occurrence patterns, good for rare words'], ['CBOW', 'the centre word from the bag of context words', 'similar vectors, faster to train'], ['GloVe (chapter 2.4)', 'log co-occurrence counts', 'vectors that encode global count statistics']])}
<p>Which is better? With skip-gram each word in the middle plays a round of its own with each neighbour. A rare word that occurs only three times still gets twelve rounds if the window is two. With CBOW it gets only three. This is why skip-gram is better for rare words. CBOW on the other hand is quicker, because all the neighbours are dealt with in one go.</p>
{fxs(fx('CBOW input', 'h = ' + frac('1', '2m') + ' ∑<sub>−m ≤ j ≤ m, j ≠ 0</sub> v<sub>w<sub>t+j</sub></sub>', 'Average the context vectors, then predict the centre word with the same softmax.'),
     fx('Parameters of skip-gram with full softmax', '|E| + |W| = V·d + d·V = 2Vd', 'V = 10,000 and d = 300 give 6,000,000 numbers.', key=True))}
<p>The first formula is the bag: add up the addresses of the neighbours and divide by how many there are. After that it goes on exactly as before. The second counts knobs. For each word two addresses, each with d numbers. With 10,000 words and 300 numbers that is six million. That sounds like a lot. The large models of today have a hundred thousand times as many.</p>
<p>At the end you have two addresses for each word and only need one. You could throw the second one away. Usually you take the average of the two, which is a little better.</p>
{table(['Loss', 'Cost per pair', 'Note'], [['Naive softmax', 'V dot products', 'Simple but expensive with many output classes'], ['Hierarchical softmax', 'about log₂ V', 'A binary tree over the vocabulary'], ['Negative sampling', '1 + K sigmoids', 'The standard choice, chapter 2.3']])}
<p>In the last table there are the ways of getting round the expensive sum. You could arrange all the words in a tree and only make about 17 yes or no decisions for a hundred thousand of them, always left or right. Or you only ask about a few of them. This second one is so simple and so good that it has a chapter of its own.</p>
{ladder(
    '<p>Skip-gram looks at one word and guesses its neighbours. CBOW looks at the neighbours and guesses the missing word, like a fill in the blank exercise.</p>',
    '<p>Both are shallow networks: an embedding lookup, a dot product layer and a softmax. Skip-gram makes 2m training examples per position, CBOW one, so skip-gram sees rare words more often.</p>',
    '<p>The softmax normaliser costs O(V) per example. Hierarchical softmax replaces it with a path of log₂ V binary decisions in a Huffman tree, and negative sampling with a noise contrastive objective of K + 1 terms.</p>',
    '<p>Static embeddings give one vector per word type. Their ideas survive inside modern models: the input embedding table of a transformer is E, the output projection is W, and many models tie the two, which is exactly the "average the two vectors" observation made trainable.</p>')}
<h3>A second example: the button box of Skagen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the northern tip of Denmark, in Skagen, Bodil runs a tailor&rsquo;s shop with a wall full of small drawers. In each there is one kind of button. For forty years they have been where her mother put them, in alphabetical order. Bone, brass, glass, horn. When her apprentice Malthe is looking for something, he runs back and forth.</p>
<p>&ldquo;Why don&rsquo;t you put together what belongs together?&rdquo; he asks. &ldquo;And what belongs together?&rdquo; says Bodil. He thinks about it. By colour? By size? In every case somebody would have a different opinion.</p>
<p>So he makes a game out of it. Each time a customer collects something, he looks at which drawers were open on that day. Then before the next job he guesses. &ldquo;Brass.&rdquo; &ldquo;What else?&rdquo; &ldquo;Navy blue thread?&rdquo; Bodil shakes her head. It was gold-coloured thread. He goes to the wall and pushes the two drawers a little closer together. Not next to each other straight away, only by one place. And the navy blue one a place further away.</p>
<p>He does this for the whole of winter. After each job one or two drawers move by one place. In January it looks worse than before. Nothing is where it was, and nothing is where it should be. Bodil doesn&rsquo;t say anything, but she closes the drawers louder than usual.</p>
<p>In March she suddenly notices that she no longer runs. For a fisherman&rsquo;s jacket she stands in front of one corner. For a christening dress in front of another. &ldquo;How did you know that the mother-of-pearl belongs next to the lace?&rdquo; &ldquo;I didn&rsquo;t know,&rdquo; says Malthe. &ldquo;I don&rsquo;t even know what it&rsquo;s for. It was just always open at the same time.&rdquo;</p>
<p>And then she discovers something that makes her laugh. The horn buttons and the wooden ones are next to each other. They have never been used in the same jacket. &ldquo;Those two have never been open together,&rdquo; says Malthe, &ldquo;but always with the same tweed.&rdquo; His guesses he had written in a notebook. In spring he throws it away. The wall stays.</p>
<h3>A wrong belief: word2vec is a deep network that understands texts</h3>
<p>It is about the smallest network that you can imagine. A table, a comparison, a softmax. It has no hidden layer with a bend, and it doesn&rsquo;t read any sentences. It sees pairs of words, one after the other, and has forgotten each one as soon as the next one comes. &ldquo;Dog bites man&rdquo; and &ldquo;man bites dog&rdquo; give it the same pairs if the window is large enough. That something so simple can bring out so much says less about the network than about language. There is that much in the company that words keep.</p>
<h3>What you should take with you</h3>
<p>Word2vec plays a guessing game and keeps only the addresses. For each pair it compares the two addresses, turns the scores into chances with softmax and then moves towards what came and away from what it expected. Each word has two addresses, one as the middle and one as a neighbour. Skip-gram guesses the neighbours and is good with rare words, CBOW guesses the gap and is fast. The sum over all the words is what makes it slow.</p>
<p>Something for today: count the pairs yourself. Take a sentence with eight words and a window of two, and write down for each word how many neighbours it has. If 26 comes out, you have understood it. If 32 comes out, look at the edges.</p>
''', kw=['CBOW', 'skip-gram', 'hierarchical softmax', 'parameters', 'two vectors'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In skip-gram the model predicts', ['the centre word from its context', 'the context words from the centre word', 'the next sentence', 'the part of speech'], 1, 'Skip over the centre.', 'Given the centre word, predict the outside words.')
K.quiz('e', 'Word2vec was introduced by', ['Pennington et al. 2014', 'Mikolov et al. 2013', 'Bengio et al. 2003', 'Firth 1957'], 1, 'Two papers in 2013.', 'Mikolov and colleagues at Google.')
K.quiz('e', 'Exponentiating the dot product makes the score', ['negative', 'always positive', 'zero', 'an integer'], 1, 'exp is never negative.', 'Probabilities need positive numbers.')
K.quiz('e', 'Why take the log of the likelihood?', ['It makes the numbers larger', 'Products become sums and underflow is avoided', 'It removes the window', 'The slide forgot it'], 1, 'Transformation 1.', 'Sums are easier to differentiate and numerically safe.')
K.quiz('m', 'With window 1, "cats like milk" gives how many skip-gram pairs?', ['2', '3', '4', '6'], 2, 'cats has 1 neighbour, like 2, milk 1.', '1 + 2 + 1 = 4.')
K.quiz('m', 'The one-hot input vector times the embedding matrix gives', ['the sum of all embeddings', 'the row of the centre word', 'a probability', 'the softmax denominator'], 1, 'Lookup.', 'Only one 1, so it selects one row.')
K.quiz('m', 'CBOW predicts', ['the context from the centre', 'the centre word from the averaged context', 'the document topic', 'co-occurrence counts'], 1, 'Continuous bag of words.', 'It averages the context vectors.')
K.quiz('m', 'The two vectors per word, v and u, are', ['two meanings of the word', 'two roles: centre and outside', 'the word and its stem', 'forward and backward'], 1, 'The slide quote.', 'Not two meanings, two roles.')
K.quiz('h', 'The gradient ∂J/∂v<sub>c</sub> = −u<sub>o</sub> + ∑ P(w | c) u<sub>w</sub> is zero when', ['all vectors are zero', 'the model’s expected context vector equals the observed one', 'the learning rate is zero', 'V = 1'], 1, 'Expected minus observed.', 'At the optimum the model’s average prediction matches what is seen.')
K.quiz('h', 'Why is the naive softmax expensive?', ['It needs the sigmoid', 'The denominator sums over the whole vocabulary', 'It uses one-hot vectors', 'It needs labelled data'], 1, '100,000 terms per update.', 'Every update computes V exponentials.')
K.quiz('h', 'Why use SGD instead of full gradient descent for word2vec?', ['SGD is exact', 'The full gradient needs every window in a corpus of billions of words before one update', 'Full gradient descent diverges', 'SGD needs no learning rate'], 1, 'Slide on SGD.', 'Updating after each sample makes progress immediately.')
K.quiz('x', 'Hierarchical softmax reduces the cost per prediction to about', ['O(1)', 'O(log V)', 'O(V)', 'O(V²)'], 1, 'A binary tree.', 'One binary decision per tree level, about log₂ V levels.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Softmax of the scores (2, 1, 0): probability of the first. Four decimals.', '0.6652', 'e² ÷ (e² + e + 1).',
       ['e² = 7.389, e¹ = 2.718, e⁰ = 1.', 'Sum = 11.107.', eq('7.389 ÷ 11.107 = 0.6652')], check=0.6652409557748219, tol=5e-5)
K.calc('e', 'Five notebook sentences of three words each, window 1. How many training pairs?', '20', 'Each sentence gives 4.',
       ['Per sentence: 1 + 2 + 1 = 4 pairs.', 'Five sentences.', eq('5 × 4 = 20, as the notebook prints')], check=20, tol=1e-9)
K.calc('e', 'Practice question: V = 6,000. What is the length of the one-hot input vector?', '6000', 'One position per word.',
       ['A one-hot vector has V entries.', 'V = 6,000.', eq('6,000')], check=6000, tol=1e-9)
K.calc('m', 'Practice question: V = 10,000, d = 300, full softmax. Total parameters without biases?', '6000000', 'E is V × d and W is d × V.',
       ['E: 10,000 × 300 = 3,000,000.', 'W: 300 × 10,000 = 3,000,000.', eq('6,000,000')], check=6000000, tol=1e-9)
K.calc('m', 'In the sgstep example h = (0.2, 0.1) and u<sub>like</sub> = (0.5, −0.2). What is the score u·h?', '0.08', 'Dot product.',
       ['0.2 × 0.5 = 0.10.', '0.1 × (−0.2) = −0.02.', eq('0.08')], check=0.08, tol=1e-9)
K.calc('m', 'The four scores are 0.05, 0.08, 0.08, −0.05. What is P(like | cats)? Four decimals.', '0.2598', 'exp(0.08) ÷ sum of the four exps.',
       ['exp values: 1.05127, 1.08329, 1.08329, 0.95123.', 'Sum = 4.16908.', eq('1.08329 ÷ 4.16908 = 0.2598')], check=0.25983873089368464, tol=5e-5)
K.calc('m', 'The loss −ln P(like | cats) for that pair. Four decimals.', '1.3477', '−ln 0.2598.',
       ['P = 0.25984.', 'ln 0.25984 = −1.34769.', eq('loss = 1.3477')], check=1.347694106204539, tol=5e-5)
K.calc('h', 'An untrained model gives every one of V = 7 words the same probability. What is the loss per pair? Four decimals.', '1.9459', '−ln(1/7).',
       ['Uniform: P = 1/7.', '−ln(1/7) = ln 7.', eq('1.9459, the starting point of the notebook loss curve')], check=1.9459101490553132, tol=5e-5)
K.calc('h', 'Practice question: V = 6,000, d = 200, window 2, a sentence of 8 words. How many skip-gram pairs?', '26', 'Edge words have fewer neighbours.',
       ['Positions 1 and 8: 2 each. Positions 2 and 7: 3 each.', 'Positions 3 to 6: 4 each, 16 in total.', eq('2 + 3 + 16 + 3 + 2 = 26')], check=26, tol=1e-9)
K.calc('h', 'The notebook runs 500 epochs over 20 pairs. How many single pair updates is that?', '10000', 'Epochs × pairs.',
       ['One update per pair per epoch.', '500 × 20.', eq('10,000 updates')], check=10000, tol=1e-9)
K.calc('x', 'V = 100,000 and d = 300. How many multiplications does the naive softmax score layer need for one pair?', '30000000', 'One d long dot product per vocabulary word.',
       ['Each score u<sub>w</sub>·v<sub>c</sub> is 300 multiplications.', 'There are 100,000 words.', eq('3 × 10⁷ multiplications per pair, before any exponentials')], check=30000000, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('pairs', 'e', 'Generate skip-gram pairs',
         '<p>Write <code>make_pairs(sentences, window)</code> returning the list of (centre, context) word pairs in the order the notebook makes them. sentences is a list of token lists.</p>',
         '''
def make_pairs(sentences, window):
    pass
''', [('make_pairs([["cats", "like", "milk"]], 1)', [('cats', 'like'), ('like', 'cats'), ('like', 'milk'), ('milk', 'like')]), ('len(make_pairs([["a", "b", "c", "d", "e", "f", "g", "h"]], 2))', 26)],
         '''
def make_pairs(sentences, window):
    out = []
    for s in sentences:
        for i, c in enumerate(s):
            for j in range(max(0, i - window), min(len(s), i + window + 1)):
                if i != j:
                    out.append((c, s[j]))
    return out
''', 'Two nested loops and skip j = i.', '<p>The second test is the practice question with 8 words and window 2.</p>')
K.assign('softmax', 'm', 'Softmax and the skip-gram loss',
         '<p>Write <code>softmax(xs)</code> returning probabilities rounded to 4 decimals (subtract the maximum first for stability), and <code>sg_loss(h, U, o)</code> returning −ln P(o | c) rounded to 4 decimals, where h is the centre vector, U a list of output vectors and o the index of the true context word.</p>',
         '''
import math

def softmax(xs):
    pass

def sg_loss(h, U, o):
    pass
''', [('softmax([2, 1, 0])', [0.6652, 0.2447, 0.09]), ('sg_loss([0.2, 0.1], [[0.1, 0.3], [0.5, -0.2], [0.2, 0.4], [-0.3, 0.1]], 1)', 1.3477), ('softmax([1000, 1000])', [0.5, 0.5])],
         '''
import math

def softmax(xs):
    m = max(xs)
    e = [math.exp(x - m) for x in xs]
    s = sum(e)
    return [round(v / s, 4) for v in e]

def sg_loss(h, U, o):
    sc = [sum(a * b for a, b in zip(h, u)) for u in U]
    m = max(sc)
    lse = m + math.log(sum(math.exp(s - m) for s in sc))
    return round(lse - sc[o], 4)
''', 'Without subtracting the maximum, exp(1000) overflows. The third test checks that.', '<p>−log P(o | c) = log ∑ exp(s) − s<sub>o</sub>, the log sum exp form.</p>')
K.assign('sgdstep', 'h', 'One full softmax update',
         '<p>Write <code>sg_step(h, U, o, lr)</code> that does one notebook update: error = p − y, grad_h = ∑<sub>k</sub> error<sub>k</sub> U<sub>k</sub>, U<sub>k</sub> ← U<sub>k</sub> − lr · error<sub>k</sub> · h, h ← h − lr · grad_h. Use the old h when updating U. Return (new_h, new_U) with every number rounded to 4 decimals.</p>',
         '''
import math

def sg_step(h, U, o, lr):
    pass
''', [('sg_step([0.2, 0.1], [[0.1, 0.3], [0.5, -0.2], [0.2, 0.4], [-0.3, 0.1]], 1, 1.0)[0]', [0.5613, -0.2504]),
      ('sg_step([0.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], 0, 0.5)', ([0.25, -0.25], [[1.0, 0.0], [0.0, 1.0]]))],
         '''
import math

def sg_step(h, U, o, lr):
    sc = [sum(a * b for a, b in zip(h, u)) for u in U]
    m = max(sc)
    e = [math.exp(s - m) for s in sc]
    p = [v / sum(e) for v in e]
    err = [p[k] - (1 if k == o else 0) for k in range(len(U))]
    gh = [sum(err[k] * U[k][a] for k in range(len(U))) for a in range(len(h))]
    newU = [[round(U[k][a] - lr * err[k] * h[a], 4) for a in range(len(h))] for k in range(len(U))]
    newh = [round(h[a] - lr * gh[a], 4) for a in range(len(h))]
    return (newh, newU)
''', 'Compute every gradient from the old values before changing anything.', '<p>The second test starts from h = 0, where every output vector gets a zero update but h moves toward the true context vector.</p>')

K.must('Word2vec idea', 'Slide a window over the text. Use the centre word to predict each outside word, and adjust the vectors to make true neighbours probable (Mikolov et al. 2013).')
K.must('Objective', 'J(θ) = −(1/T) ∑<sub>t</sub> ∑<sub>j</sub> log P(w<sub>t+j</sub> | w<sub>t</sub>): log, minus sign, average.')
K.must('Prediction', 'P(o | c) = exp(u<sub>o</sub>·v<sub>c</sub>) ÷ ∑<sub>w</sub> exp(u<sub>w</sub>·v<sub>c</sub>): dot product, exp, normalise. Two vectors per word, two roles.')
K.must('Gradient', '∂J/∂v<sub>c</sub> = −u<sub>o</sub> + ∑ P(w | c)u<sub>w</sub>, observed minus expected. Trained with SGD, one window at a time.')
K.must('Variants and size', 'Skip-gram predicts context from centre, CBOW centre from averaged context. Full softmax has 2Vd parameters: 6,000,000 for V = 10,000, d = 300.')

T = K.topic(
    slug='word2vec-skipgram', topic='nn-word2vec', step=(2, 'Word vectors', 'nn-vectors', 'Turn words into vectors that capture meaning: one-hot vectors and their limits, word2vec with softmax and negative sampling, co-occurrence counts, GloVe, and how to test and improve embeddings.', 'College'),
    title='Word2vec: skip-gram with the full softmax', short='Word2vec skip-gram', badge='2.2', minutes=45, added='2026-11-01',
    lead='Learn word vectors by predicting neighbours: the skip-gram objective, the softmax prediction, the gradient, and the class notebook trained live in your browser.',
    desc='The word2vec idea, centre and outside words, the likelihood and the three transformations to J(θ), the softmax prediction function, one-hot input as a lookup, the gradient as observed minus expected, SGD, the notebook training loop, CBOW, hierarchical softmax and parameter counts.',
    summary='Skip-gram objective, softmax prediction, gradients, SGD, the notebook, CBOW and parameter counts.',
    keywords=['word2vec', 'skip-gram', 'CBOW', 'softmax', 'objective function', 'SGD', 'notebook'],
    recap='<p>Skip-gram turns raw text into a prediction task: from each centre word, predict its neighbours with a softmax over dot products. Gradient descent on the negative log likelihood pulls words with shared contexts together, and their centre vectors become the word embeddings.</p>')
