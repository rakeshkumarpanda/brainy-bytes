# Chapter 5.1: part of speech tagging. Source: lecture 9 (activity 3 and the tagsets, the POS deck slides 3 to 9:
# the task, book and can, British Left Waffles on Falkland Islands, types of tagger, look up taggers, generative
# against discriminative models with the Bayes argument, the perceptron and MaxEnt taggers) and problem G10.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('baseline', r'''
# The most frequent tag baseline: remember each word's commonest tag
from collections import Counter, defaultdict
train = [[("I", "PRP"), ("read", "VBP"), ("a", "DT"), ("book", "NN")],
         [("Please", "UH"), ("book", "VB"), ("a", "DT"), ("ticket", "NN")],
         [("We", "PRP"), ("book", "VBP"), ("rooms", "NNS")],
         [("A", "DT"), ("book", "NN"), ("fell", "VBD")]]

seen = defaultdict(Counter)
for sent in train:
    for w, t in sent:
        seen[w][t] += 1
best = {w: c.most_common(1)[0][0] for w, c in seen.items()}
print("book was tagged", dict(seen["book"]), "so the baseline always says", best["book"])
test = ["Please", "book", "a", "room"]
print([(w, best.get(w, "NN")) for w in test])
''')

K.code('backoff', r'''
# A bigram tagger that backs off to a unigram tagger, then to a default tag
from collections import Counter, defaultdict
train = [[("They", "PRP"), ("can", "MD"), ("fish", "VB")],
         [("A", "DT"), ("can", "NN"), ("of", "IN"), ("soda", "NN")],
         [("She", "PRP"), ("can", "MD"), ("dance", "VB")]]
uni, bi = defaultdict(Counter), defaultdict(Counter)
for sent in train:
    prev = "<s>"
    for w, t in sent:
        uni[w][t] += 1
        bi[(prev, w)][t] += 1
        prev = t

def tag(words):
    prev, out = "<s>", []
    for w in words:
        if (prev, w) in bi:
            t, by = bi[(prev, w)].most_common(1)[0][0], "bigram"
        elif w in uni:
            t, by = uni[w].most_common(1)[0][0], "unigram"
        else:
            t, by = "NN", "default"
        out.append((w, t, by))
        prev = t
    return out

print(tag(["A", "can", "of", "fish"]))
''')

K.code('accuracy', r'''
# Tagging accuracy is the share of tokens whose tag matches the gold standard
gold = ["DT", "NN", "VBZ", "NNS", "."]
pred = ["DT", "NN", "NNS", "NNS", "."]
right = sum(g == p for g, p in zip(gold, pred))
print("correct:", right, "of", len(gold), " accuracy:", right / len(gold))
print("errors:", [(i, g, p) for i, (g, p) in enumerate(zip(gold, pred)) if g != p])
''')

K.lesson('task', 'What part of speech tagging is', f'''
<h3>Who is doing what on the building site</h3>
<p>You come to a building site and see eleven people. One is standing on the scaffolding with a trowel in their hand. That will be the bricklayer. One is looking at a plan. The site manager, probably. A third is carrying two cups of coffee. What are they? You look at what they are doing and who they are standing next to. If they put the cups down and climb into the crane, they are the crane driver after all.</p>
<p>With words it is the same. In every sentence each word has a job. One names a thing, another says what is happening, a third only links two others together. This job is called the part of speech. And finding it out for each word is called tagging, because you stick a little label on it.</p>
<p>The/DT student/NN reads/VBZ books/NNS. DT is an article, NN a thing, VBZ something that he or she is doing now, NNS several things. As soon as every word has its label, a lot of other things become simple. If you are looking for names, you only have to look at the nouns. If you want to know what is happening, at the verbs.</p>
<h3>The word that has two jobs</h3>
<p>But how do you find out? In class two clues were mentioned. The first is the word itself. &ldquo;Book&rdquo; is a thing. Somebody hears it on its own and thinks of something with pages. The second is what is around it. &ldquo;Please book a ticket.&rdquo; Suddenly it is something that you do.</p>
{table(['Sentence', 'Word', 'Tag', 'Why'], [
    ['I read a book', 'book', 'noun', 'a thing you read'],
    ['Please book a ticket', 'book', 'verb', 'an action'],
    ['She can dance', 'can', 'modal verb', 'ability'],
    ['A can of soda', 'can', 'noun', 'a container'],
    ['They can fish', 'can', 'verb (or modal)', 'they put fish in cans, or they are able to fish']])}
<p>Look at the last row. &ldquo;They can fish.&rdquo; Either they are able to. Or they put fish into tins. Both are complete English sentences, and the labels are different. We will use this one sentence for the next two chapters because it is so short and still has it all.</p>
<p>And then there is a famous headline. &ldquo;British left waffles on Falkland Islands.&rdquo;</p>
{table(['Input', 'British', 'left', 'waffles', 'on', 'Falkland', 'Islands'], [
    ['Reading 1: the political Left is indecisive', 'N', 'N', 'V', 'P', 'N', 'N'],
    ['Reading 2: British people left some waffles', 'N', 'V', 'N', 'P', 'N', 'N']])}
<p>At first reading somebody has forgotten their breakfast on an island. On the second look the left-wing politicians can&rsquo;t make up their minds. Headlines leave out the small words. &ldquo;The British left is waffling&rdquo; would be clear. A tiny &ldquo;the&rdquo; or &ldquo;is&rdquo; would have been enough, and that very thing has been saved. The professor said: such a simple task, and I pity the poor machines.</p>
{fxs(fx('The problem statement', 'given words <i>W</i> = <i>w</i>₁ … <i>w<sub>n</sub></i>, &nbsp; find tags <i>T̂</i> = argmax<sub><i>T</i></sub> P(<i>T</i> | <i>W</i>)', 'Supervised: train on sentences whose correct tags were added by linguists (a gold standard), then tag new sentences whose tags are hidden. It is classification into one of q tags, done for a whole sequence so the choices interact.', key=True))}
<p>Written as a formula it looks like this. Given are the words. We are looking for the row of labels that fits them best. The important word is row. You can&rsquo;t decide for each word on its own, because the label of one changes what is likely for the next. As on the building site: if one person is definitely the crane driver, then the other one isn&rsquo;t.</p>
<p>There are people who have gone through a million words by hand and stuck the right label on each. This is called the gold standard. A program learns from that and is then let loose on sentences on which no label has been stuck.</p>
{note('Not every ambiguity is a tagging problem. In "The fisherman sat near the bank", bank is a noun in both readings, river bank and money bank. That is word sense ambiguity, a different task.', 'tip')}
''', kw=['POS tagging', 'part of speech', 'book noun verb', 'can modal', 'British Left Waffles', 'headline', 'sequence tagging', 'gold standard'])

K.lesson('tagsets', 'How many tags are there?', f'''
<h3>How many drawers does the workshop have</h3>
<p>In a small workshop there are three drawers. Screws, nails, other things. It is quickly tidied up. But if you are looking for a wood screw, four by forty, you have to rummage. In a hardware shop there are four hundred drawers. There you will find it straight away, but whoever puts things away has to look very carefully each time.</p>
<p>&ldquo;How many parts of speech are there?&rdquo; the professor asked. Eight, said some. Nine, said others. The answer is: as many as you make drawers.</p>
{table(['Tagset', 'Tags', 'Examples'], [
    ['Traditional grammar', 'about 8', 'noun, pronoun, verb, adjective, adverb, preposition, conjunction, interjection'],
    ['Universal (Petrov and colleagues, 2012)', '12', 'NOUN, VERB, ADJ, ADV, PRON, DET, ADP, NUM, CONJ, PRT, ".", X'],
    ['Universal Dependencies UPOS', '17', 'adds PROPN, AUX, SCONJ, SYM, INTJ and others'],
    ['Penn Treebank', '45 (46 in NLTK\'s list)', 'NN, NNS, NNP, NNPS, VB, VBD, VBG, VBN, VBP, VBZ, JJ, JJR, JJS, …'],
    ['Brown corpus', 'about 87', 'even finer, with separate tags for forms of be and have']])}
<p>At school you learned about eight. The people from Penn have 45. They separate &ldquo;book&rdquo; from &ldquo;books&rdquo;, &ldquo;go&rdquo; from &ldquo;goes&rdquo; and &ldquo;went&rdquo; and &ldquo;gone&rdquo;. The Brown corpus has nearly twice as many and even gives &ldquo;be&rdquo; its own drawers. More drawers are more useful for what comes later. If you know that it says &ldquo;goes&rdquo; and not &ldquo;go&rdquo;, you know that the subject is a single person. But the more there are, the more often somebody puts something into the wrong one.</p>
<p>Imagine that somebody asks you for all the sentences in which something happened in the past. With the coarse labels you can&rsquo;t do it. There &ldquo;go&rdquo; and &ldquo;went&rdquo; are both just &ldquo;verb&rdquo;. With the fine ones it takes a second, you simply look for VBD. On the other hand, if you want to compare English with Finnish and Hindi, the fine ones are of no use to you, because every language has different ones. This is why somebody thought up twelve labels in 2012 that fit nearly every language, and later 17.</p>
<p>You can always make few out of many by pushing drawers together. The other way round doesn&rsquo;t work. This is why people nearly always start with the fine ones.</p>
<h3>The good news and the bad news</h3>
{steps('Why tagging is hard but not hopeless', [
    'In the Brown corpus only about 11% of word types are ambiguous (DeRose 1988).',
    'But those types are the frequent ones, such as that, back, down, put and set, so about 40% of word tokens are ambiguous.',
    'Tagging each word with its most frequent tag is already right about 92% of the time.',
    'Models that use context reach 97% and above on the Penn Treebank. The last few percent are the hard cases.'])}
<p>The first line sounds wonderful. Of all the different words only one in nine has several jobs. &ldquo;Cupboard&rdquo; is always a thing. &ldquo;Beautiful&rdquo; is always a quality. So surely it is nearly solved.</p>
<p>Then the second line. The few that have several jobs are the ones that you say all the time. That, back, down, put, set. &ldquo;Back&rdquo; can be a thing, a direction, a quality and something that you do: my back, come back, the back door, to back somebody. So in a real text it isn&rsquo;t one in nine but nearly every second or third word.</p>
<p>And then good news again. If you simply always say what a word usually is, you are right 92 times out of 100. Without looking at the sentence at all.</p>
{code('baseline')}
<p>The small program does this. It has seen &ldquo;book&rdquo; four times. Twice as a thing, twice as an action in two different forms. So from now on it always says thing. In &ldquo;Please book a room&rdquo; that is wrong. &ldquo;Room&rdquo; it has never seen, and there it says NN because this is right most often. So it has got one word out of four wrong, and it will make the same mistake every time.</p>
<p>This simple procedure is called a baseline, and it has an important job. It is the bar that everything else has to jump over. If somebody shows you a tagger with 93 percent and is proud of it, you can say: a list that never looks at the sentence manages 92. The bar tells you how much of the success comes from the method and how much from the fact that the task is easy. Before you build something clever, always build the stupid thing first and measure it.</p>
{code('accuracy')}
<p>This is how it is marked. Lay the right labels and the guessed ones on top of each other and count how many are the same. Four out of five is 0.8.</p>
<p>Does 92 percent sound good? A sentence in the newspaper has about 25 words. Then there are two mistakes in each sentence. With 97 percent there is still nearly one in each. So the last few percent are worth the trouble.</p>
''', kw=['tagset', 'universal tagset', 'Penn Treebank', 'Brown tagset', 'UPOS', 'ambiguous types', 'most frequent tag baseline', 'accuracy'])

K.lesson('taggers', 'Kinds of tagger', f'''
<h3>Four ways of getting to know somebody</h3>
<p>How do you find out what somebody at a party does for a living? You could go by rules: white coat, so a doctor. You could remember what they did last time. You could compare lots of small signs, hands, shoes, what they are talking about. Or you have been to so many parties that you just have a feeling for it. Programs have taken all four ways, one after the other.</p>
{table(['Family', 'Examples', 'Idea'], [
    ['Rule based and look up', 'Regular expression tagger, default tagger, unigram and bigram taggers in NLTK', 'Hand rules such as "-ing → VBG", or a table of the commonest tag, backing off when unseen'],
    ['Statistical, generative', 'HMM tagger', 'Model P(W, T) = P(T) P(W | T): tags generate words. Decode with Viterbi.'],
    ['Statistical, discriminative', 'Maximum entropy, perceptron, CRF', 'Model P(T | W) directly from rich features: prefix, suffix, capital letters, neighbouring words and tags'],
    ['Neural', 'BiLSTM CRF, BERT, spaCy, Stanza', 'Learn dense embeddings and read context in both directions']])}
<p>The first row goes by rules and lists. What ends in -ing is something that somebody is doing just now. That is nearly always right, until &ldquo;ring&rdquo;, &ldquo;king&rdquo; or &ldquo;morning&rdquo; comes along. The second and the third learn from counted examples and are different in what they ask. More about this in the next lesson. The fourth are the neural networks from the second half of the course.</p>
<h3>The address book</h3>
<p>Somebody in class asked what &ldquo;looking up&rdquo; means here. It is an address book. When reading the training text, you write down for each word what it was most often. Later you look in there. That is all.</p>
<p>A better address book has two columns. It doesn&rsquo;t only say &ldquo;book&rdquo;, but &ldquo;book, when there was a pronoun before it&rdquo;. After &ldquo;I&rdquo; it is something that you do. After &ldquo;a&rdquo; it is a thing. This is far more exact, only you often don&rsquo;t find the entry. Then you take the simple book. And if it isn&rsquo;t in there either, you say NN.</p>
<p>You know this pattern. From exact to rough, one step back each time. It is the backoff from chapter 4.3, only for labels now.</p>
{viz('lookup')}
<p>Under each word a colour shows you which book has decided. Begin with only the default label. Everything becomes NN. That is the floor, and every real tagger has to be above it. Then the simple book: &ldquo;I book a ticket&rdquo;, and book is wrong. Then the better one, and it is right, because after a pronoun it has seen exactly this. At the end load the sentence with &ldquo;can of fish&rdquo;. After &ldquo;of&rdquo; it has never seen &ldquo;fish&rdquo;. So it goes one step back, and there it says verb, because that is what fish was the last time. Whoever only looks things up knows nothing but what is in the book.</p>
{code('backoff')}
<p>The program shows the same thing. &ldquo;A can of&rdquo; is right all the way through. After the article it isn&rsquo;t a &ldquo;being able to&rdquo; but a tin. Then comes &ldquo;fish&rdquo;, and the simple book gets it wrong. Read the last word in each bracket. There it says who decided it.</p>
<h3>More clues than just one</h3>
<p>A human looks at more than the one word before. The ending. Whether it is written with a capital. What comes after it. There are taggers that do this too. One kind, the perceptron, learns from its mistakes: it guesses, looks at the solution, and if it was wrong, it turns down a little all the clues that had led it there and turns up the others. If you type pos_tag in NLTK, it is one of this kind that answers.</p>
<p>Another kind gives each clue a weight and turns them all together into a chance. &ldquo;Ends in -ing and is preceded by is&rdquo; speaks strongly for a verb. In 1996 somebody got to 96.6 percent with that.</p>
{note('Whatever tagger you use, do error analysis. Find where it fails, group the errors, then improve. The professor asked students to do activity 3 with their own hands, not with a chatbot: "You will only learn when you do it yourself."', 'tip')}
<p>The advice in this note is worth more than any method. Look at where it goes wrong. Write out the first fifty mistakes by hand. Usually thirty of them are of the same kind.</p>
''', kw=['rule based tagger', 'look up tagger', 'unigram tagger', 'bigram tagger', 'backoff', 'HMM tagger', 'perceptron', 'maximum entropy', 'CRF', 'neural tagger'])

K.lesson('genvsdisc', 'Generative or discriminative', f'''
<h3>The actor and the bouncer</h3>
<p>There are two ways of being able to tell people apart. An actor can play a doctor, a judge, a sailor. They know how such people talk, what they would say, how they would walk. If you see somebody and want to know what they are, you can ask the actor: who of those you can play would be most likely to say that?</p>
<p>The bouncer can&rsquo;t play anybody. But they have been standing at the door for twenty years. They see somebody and know: comes in, doesn&rsquo;t come in. They only know the difference.</p>
<p>Generative models are actors. They know how labels follow each other and which words belong to each label. They could make up a sentence themselves. Discriminative models are bouncers. They get the words and say the labels. How sentences come about doesn&rsquo;t interest them.</p>
{fxs(
    fx('Generative', '<i>T̂</i> = argmax<sub><i>T</i></sub> P(<i>W</i>, <i>T</i>) = argmax<sub><i>T</i></sub> P(<i>T</i>) · P(<i>W</i> | <i>T</i>)', 'Learns how tag sequences go and which words each tag produces: a noun tends to produce student, dog, book. "A joint win for both parties."', key=True),
    fx('Discriminative', '<i>T̂</i> = argmax<sub><i>T</i></sub> P(<i>T</i> | <i>W</i>)', 'Learns directly which tags fit these words in this context: reads in "The student reads books" is likely a verb.', key=True))}
<p>In the first formula there is the chance of words and labels together. In the second there is only the chance of the labels when the words are already there. And now the astonishing thing.</p>
{steps('Why both give the same answer', [
    'Bayes: P(T | W) = P(W, T) ÷ P(W).',
    'While we search over tag sequences, the sentence W is fixed, so P(W) is one positive number for every candidate T.',
    'Dividing every score by the same positive number cannot change which is largest.',
    eq('argmax<sub>T</sub> P(T | W) = argmax<sub>T</sub> P(W, T)'),
    'For "they can fish" (chapter 5.3) the best sequence N M V has P(W, T) = 0.05292 and P(T | W) = 0.7233. The ranking of all six non zero sequences is the same under both.'])}
<p>If both have learned the same world, they give the same answer. The reason is an old acquaintance. To get from the one to the other you divide by the chance of the sentence. But the sentence is the same for all the rows of labels that you are comparing. If you divide all the prices in a shop by the same number, the cheapest is still the cheapest. We had this in chapter 3.3 with the bad telephone connection.</p>
<p>For our sentence with the fish you will calculate it in chapter 5.3. The best row there has 0.05292 for the actor. For the bouncer it is 0.7233. These are quite different numbers, because the one asks &ldquo;how likely is all of it together&rdquo; and the other &ldquo;how sure am I now that I have heard the words&rdquo;. But if you put all six possible rows in order, the order is the same.</p>
<p>In practice they are different all the same, because neither of them learns the whole world. The actor needs little text, but makes very crude assumptions. The bouncer can use any clue, but needs more examples.</p>
{deep('Is this the same as supervised against unsupervised?', '<p>A student asked exactly this. No: it is a different axis. Both kinds of model can be trained from tagged data, as here. The difference is what is modelled: the joint P(W, T), which can also generate sentences, or only the conditional P(T | W). One practical bonus of the generative HMM is that it can also be trained from untagged text with the Baum-Welch (EM) algorithm, because it models P(W).</p>')}
<p>This mix-up happens to nearly everybody. Supervised means: somebody gave me the solutions while I was learning. This has nothing to do with whether you become an actor or a bouncer. Both can learn with solutions. Only the actor can also manage a little without.</p>
{ladder(
    '<p>Give every word a label such as noun or verb. The same word can need different labels in different sentences.</p>',
    '<p>Tagsets range from 12 to about 87 tags. Look up taggers with backoff are a strong baseline (about 92%). Generative HMMs model P(W, T), discriminative taggers model P(T | W), and both pick the same best sequence.</p>',
    '<p>The decision is a structured prediction over q<sup>n</sup> sequences. Generative models need few features but strong independence assumptions. Discriminative models such as CRFs normalise over the whole sequence, avoiding the label bias of left to right classifiers.</p>',
    '<p>Neural taggers reach about 97.5 to 98% on the Penn Treebank, close to the agreement between human annotators. Research looks at low resource languages, cross lingual transfer with Universal Dependencies, and what tagging information large language models learn without being taught.</p>')}
<h3>A second example: the props of the theatre in Urbino</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small theatre in Urbino, Ornella looks after the props. Before each performance she gets a list from the director. One word, one line. &ldquo;Glass. Bow. Light. Fan. Match.&rdquo; Her new assistant Nico is supposed to fetch everything.</p>
<p>He comes back with a drinking glass, a violin bow, a lamp, a paper fan and a box of matches. &ldquo;And?&rdquo; &ldquo;The glass and the matches are right,&rdquo; says Ornella. &ldquo;The bow is one that you tie. And the fan has to be electric. It&rsquo;s set in an office.&rdquo; Nico is offended. &ldquo;It only says bow.&rdquo; &ldquo;Yes,&rdquo; says Ornella. &ldquo;And after it?&rdquo;</p>
<p>She shows him how she does it. She never reads the list one line at a time. She reads it as a chain. After &ldquo;ribbon&rdquo; a bow is something else than after &ldquo;arrow&rdquo;. She has written down for herself in a notebook what has followed what in the last nine years. After &ldquo;arrow&rdquo; always the one for shooting, eleven times. After &ldquo;ribbon&rdquo; the other one, six times.</p>
<p>The next list says &ldquo;ladder, light&rdquo;. Nico looks in the notebook. &ldquo;Ladder, light&rdquo; isn&rsquo;t in it. &ldquo;Then look at what light usually is.&rdquo; In the back there is a second page. Light on its own: 40 times lamp, twice &ldquo;not heavy&rdquo;. So he brings a lamp. That was wrong. The actress is supposed to carry the ladder across the stage by herself, and it must be a light one.</p>
<p>&ldquo;How should I have known that?&rdquo; &ldquo;Not at all,&rdquo; says Ornella. &ldquo;Not from the list.&rdquo; She rings the director. This happens to her about three times in a hundred. &ldquo;And it was like this nine years ago too?&rdquo; &ldquo;Nine years ago it was about eight.&rdquo;</p>
<p>On the evening of the premiere the actress carries the ladder on one finger. The paper fan is on a shelf in the background. Nobody knows why it is there.</p>
<h3>A wrong belief: with 97 percent it is as good as solved</h3>
<p>The 97 percent were measured on newspapers, by a program that had learned from newspapers. As soon as it gets a chat, a doctor&rsquo;s letter or a cooking recipe, it is often below 90. Besides, most of the points are easy. Full stops are always full stops, &ldquo;the&rdquo; is always an article. The mistakes are all in the places where it matters. And when somebody lets two linguists tag the same text, they don&rsquo;t agree everywhere either. So the last bit isn&rsquo;t only a problem of the machine. Sometimes there really are two right answers.</p>
<h3>What you should take with you</h3>
<p>Every word has a job in the sentence, and tagging means finding it. The same word can have different jobs, and the ones that are used most are affected most often. How many labels there are is a decision and not a law of nature. If you always take the most common label, you already get 92 percent, and with a look at the neighbours 97. An actor knows how sentences are made, a bouncer only knows how to tell the labels apart, and both choose the same row.</p>
<p>Something for today: take a headline from the newspaper and write a label under each word, thing, action, quality, or small word. Look for a second reading. If you find one, look at which single word would have made it clear.</p>
''', kw=['generative model', 'discriminative model', 'joint probability', 'conditional probability', 'Bayes', 'argmax', 'Baum-Welch', 'supervised'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In "Please book a ticket", book is a', ['Noun', 'Verb', 'Adjective', 'Preposition'], 1,
       'Is something being done?', 'Booking is happening, so it is a verb.')
K.quiz('e', 'How many tags does the universal tagset have?', ['8', '12', '45', '87'], 1,
       'Petrov and colleagues, 2012.', 'NOUN, VERB, ADJ, ADV, PRON, DET, ADP, NUM, CONJ, PRT, "." and X.')
K.quiz('e', 'Which tagset is the largest?', ['Universal', 'Penn Treebank', 'Brown', 'Traditional'], 2,
       'Finer distinctions, more tags.', 'Brown uses about 87 tags against 45 for the Penn Treebank.')
K.quiz('e', 'A look up unigram tagger stores', ['Every sentence', 'Each word\'s most frequent tag', 'Tag bigrams only', 'Word embeddings'], 1,
       'A dictionary from word to tag.', 'It tags a word with the tag it had most often in training.')
K.quiz('m', 'Why does "She can dance" against "a can of soda" matter for tagging?', ['Spelling', 'The same word needs different tags in different contexts', 'Punctuation', 'Capital letters'], 1,
       'Identity is not enough.', 'Context decides: modal in one, noun in the other.')
K.quiz('m', 'About what share of Brown tokens are ambiguous, although only about 11% of types are?', ['1%', '11%', '40%', '90%'], 2,
       'The ambiguous types are the frequent ones.', 'Frequent words such as that and back are ambiguous, so about 40% of running tokens are.')
K.quiz('m', 'A bigram look up tagger keys its table on', ['The word only', 'The previous tag and the word', 'The next word', 'The sentence length'], 1,
       'Bigram over tags.', 'NLTK\'s BigramTagger uses (previous tag, word).')
K.quiz('m', 'Which model is discriminative?', ['HMM', 'Perceptron tagger', 'Unigram language model', 'Markov chain'], 1,
       'Which models P(T | W) directly?', 'The perceptron scores tags from features of the words.')
K.quiz('h', 'Why can a generative tagger ignore P(W) when choosing tags?', ['P(W) = 1', 'P(W) is the same for every candidate tag sequence', 'P(W) is 0', 'It cannot'], 1,
       'The sentence is fixed.', 'Dividing all candidates by the same positive constant keeps the winner.')
K.quiz('h', '"The fisherman sat near the bank". Will POS tagging resolve the ambiguity?', ['Yes', 'No, bank is a noun in both readings, it is word sense ambiguity', 'Only with a trigram', 'Only in Brown'], 1,
       'Check the tag in both readings.', 'Both readings use a noun, so the tag cannot tell them apart.')
K.quiz('h', 'Generative against discriminative is the same distinction as supervised against unsupervised.', ['True', 'False'], 1,
       'Both kinds can be trained from tagged data.', 'They differ in what is modelled, P(W, T) or P(T | W), not in how they are trained.')
K.quiz('x', 'Which practical advantage does the generative HMM have over a discriminative tagger?', ['Higher accuracy always', 'It can be trained on untagged text with Baum-Welch, since it models P(W)', 'No parameters', 'It needs no tagset'], 1,
       'It models the words too.', 'EM can fit an HMM from raw text because the model assigns probability to the words.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A tagger gets 47 of 50 tokens right. What is its accuracy in percent?', '94', 'Correct ÷ total.',
       ['Correct tokens: 47.', 'Total tokens: 50.', eq('47 ÷ 50 = 0.94 = 94%')], check=94, tol=0.01)
K.calc('e', 'In training, book was tagged NN 5 times, VB 2 times and VBP 1 time. What share of its uses does the unigram tagger get right on this data? Three decimals.', '0.625', 'It always says the most frequent tag.',
       ['Most frequent tag: NN, 5 times.', 'Total uses: 5 + 2 + 1 = 8.', eq('5 ÷ 8 = 0.625')], check=0.625, tol=0.0005)
K.calc('e', 'With 12 tags and 3 words, how many tag sequences are possible?', '1728', 'q to the power T.',
       ['Each word can take any of 12 tags.', 'The choices multiply.', eq('12³ = 1,728')], check=1728, tol=0.5)
K.calc('m', 'In 1,000 tokens, 40% are ambiguous. The baseline gets every unambiguous token right and 80% of the ambiguous ones. What is its accuracy in percent?', '92', 'Add the two groups.',
       ['Unambiguous: 600 tokens, all right.', 'Ambiguous: 400 tokens, 80% right = 320.', eq('(600 + 320) ÷ 1,000 = 92%')], check=92, tol=0.01)
K.calc('m', 'A tagger moves from 92% to 97% accuracy. By what percentage does the error rate fall? Two decimals.', '62.5', 'Errors go from 8% to 3%.',
       ['Old error rate: 8%.', 'New error rate: 3%.', eq('(8 − 3) ÷ 8 = 0.625, a 62.5% cut in errors')], check=62.5, tol=0.01)
K.calc('m', 'P(W, T) for the best tagging of "they can fish" is 0.05292 and P(W) = 0.073164. What is P(T | W)? Four decimals.', '0.7233', 'Bayes.',
       ['P(T | W) = P(W, T) ÷ P(W).', '0.05292 ÷ 0.073164.', eq('= 0.7233')], check=0.05292 / 0.073164, tol=0.0001)
K.calc('m', 'A sentence of 20 tokens is tagged with 2 errors. What is the sentence level tagging accuracy in percent, and is the whole sentence right? Give the percentage.', '90', 'Token accuracy.',
       ['Correct tokens: 18.', '18 ÷ 20 = 0.9.', eq('90%, but the sentence as a whole is not fully correct')], check=90, tol=0.01)
K.calc('h', 'Per token accuracy is 97%. If errors were independent, what is the chance that a 25 token sentence is tagged with no error at all? Three decimals.', '0.467', '0.97 to the power 25.',
       ['Each token is right with probability 0.97.', 'All 25 right: 0.97²⁵.', 'ln 0.97 = −0.030459, times 25 = −0.76148.', eq('e<sup>−0.76148</sup> = 0.467')], check=0.97 ** 25, tol=0.0005)
K.calc('h', 'Second best tagging: P(W, T) = 0.00756 against the best 0.05292. How many times more likely is the best? Two decimals.', '7', 'Ratio of joint probabilities.',
       ['The P(W) factor cancels in the ratio.', '0.05292 ÷ 0.00756.', eq('= 7.00')], check=7, tol=0.01)
K.calc('h', 'Universal tags for 1,390 tokens: NOUN 400, VERB 300, the rest spread out. A tagger that always says NOUN gets what accuracy? Three decimals.', '0.288', 'Share of NOUN tokens.',
       ['Always NOUN is right only on NOUN tokens.', 'NOUN tokens: 400 of 1,390.', eq('400 ÷ 1,390 = 0.288')], check=400 / 1390, tol=0.0005)
K.calc('x', 'With a 45 tag set, how many free parameters does a bigram tag transition table have (rows must sum to 1)?', '1980', 'Each of q rows has q − 1 free values.',
       ['q = 45 rows (previous tag).', 'Each row has 45 entries that sum to 1, so 44 are free.', eq('45 × 44 = 1,980')], check=1980, tol=0.5)

# ---------------------------------------------------------------- assignments
K.assign('mft', 'e', 'The most frequent tag table',
         '<p>Write <code>most_frequent_tags(sents)</code>. sents is a list of sentences, each a list of (word, tag) pairs. Return a dict from each word to the tag it had most often. Break ties by the alphabetically first tag.</p>',
         '''
def most_frequent_tags(sents):
    # your code here
    pass
''', [('most_frequent_tags([[("book", "NN"), ("a", "DT")], [("book", "VB")], [("book", "NN")]])', {'book': 'NN', 'a': 'DT'}),
      ('most_frequent_tags([[("can", "MD")], [("can", "NN")]])', {'can': 'MD'})],
         '''
from collections import Counter, defaultdict

def most_frequent_tags(sents):
    c = defaultdict(Counter)
    for s in sents:
        for w, t in s:
            c[w][t] += 1
    return {w: sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] for w, cnt in c.items()}
''', 'Count per word, then sort by count descending and tag ascending.', '<p>The tie break matters in tests. A real tagger would break ties by the overall tag frequency.</p>')
K.assign('backoff', 'm', 'A backoff tagger',
         '<p>Write <code>backoff_tag(sents, words, default)</code>. Build a bigram table keyed on (previous tag, word), with "&lt;s&gt;" as the previous tag at the start, and a unigram table keyed on the word. Tag each word with the bigram answer if seen, else the unigram answer, else default. Use the most frequent tag in each table, ties broken alphabetically. Return the list of tags.</p>',
         '''
def backoff_tag(sents, words, default):
    # your code here
    pass
''', [('backoff_tag([[("I", "PRP"), ("book", "VBP")], [("a", "DT"), ("book", "NN")], [("book", "NN")]], ["I", "book", "it"], "NN")', ['PRP', 'VBP', 'NN']),
      ('backoff_tag([[("a", "DT"), ("book", "NN")]], ["the", "book"], "DT")', ['DT', 'NN'])],
         '''
from collections import Counter, defaultdict

def backoff_tag(sents, words, default):
    uni, bi = defaultdict(Counter), defaultdict(Counter)
    for s in sents:
        prev = "<s>"
        for w, t in s:
            uni[w][t] += 1
            bi[(prev, w)][t] += 1
            prev = t
    pick = lambda c: sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    out, prev = [], "<s>"
    for w in words:
        if (prev, w) in bi:
            t = pick(bi[(prev, w)])
        elif w in uni:
            t = pick(uni[w])
        else:
            t = default
        out.append(t)
        prev = t
    return out
''', 'Remember to update the previous tag with the tag you just chose.', '<p>In the first test the unigram alone would say NN for book, but after PRP the bigram table knows VBP.</p>')
K.assign('acc', 'e', 'Accuracy and the confused pairs',
         '<p>Write <code>evaluate(gold, pred)</code> that returns (accuracy rounded to 3 decimals, sorted list of (gold, pred) pairs that were wrong).</p>',
         '''
def evaluate(gold, pred):
    # your code here
    pass
''', [('evaluate(["DT", "NN", "VBZ", "NNS"], ["DT", "NN", "NNS", "NNS"])', (0.75, [('VBZ', 'NNS')])), ('evaluate(["N", "V"], ["N", "V"])', (1.0, []))],
         '''
def evaluate(gold, pred):
    wrong = sorted((g, p) for g, p in zip(gold, pred) if g != p)
    return (round(1 - len(wrong) / len(gold), 3), wrong)
''', 'Zip the two lists and collect the mismatches.', '<p>Listing the confused pairs is the first step of error analysis: VBZ and NNS are both words ending in s.</p>')

K.must('The task', 'Give each word its part of speech. Two cues: the word itself and its context. book: noun or verb. can: modal, noun or verb.')
K.must('Tagsets', 'Traditional about 8, universal 12, UPOS 17, Penn Treebank 45, Brown about 87. More tags, harder but more informative.')
K.must('Ambiguity numbers', 'About 11% of Brown types but 40% of tokens are ambiguous. Most frequent tag baseline about 92%, good taggers 97% and above.')
K.must('Kinds of tagger', 'Look up with backoff, generative HMM (P(W, T)), discriminative MaxEnt, perceptron, CRF (P(T | W)), neural BiLSTM and BERT.')
K.must('Generative and discriminative', 'argmax P(T | W) = argmax P(W, T) because P(W) is fixed. Not the same axis as supervised and unsupervised.')

T = K.topic(
    slug='pos-tagging', topic='postag', step=(5, 'Tagging and syntax', 'nlp-syntax', 'Tag every word with its part of speech using HMMs and Viterbi, mark chunks and names with IOB, and draw constituency and dependency trees.', 'College and masters'),
    title='Part of speech tagging', short='POS tagging', badge='5.1', minutes=40,
    lead='Label every word with its grammatical category, see why the same word needs different labels, and compare look up, generative and discriminative taggers.',
    desc='The tagging task with book, can and the British Left Waffles headline, tagsets from 8 to 87 tags, how much of English is ambiguous, look up taggers chained with backoff, the perceptron and maximum entropy taggers, and why generative and discriminative models choose the same tags.',
    summary='The tagging task, tagsets, ambiguity, look up and backoff taggers, and generative against discriminative models.',
    keywords=['POS tagging', 'tagset', 'Penn Treebank', 'universal tags', 'backoff tagger', 'perceptron', 'generative', 'discriminative'],
    recap='<p>A tagger labels each word with a part of speech using the word and its context. Look up taggers with backoff give a strong baseline. HMMs model how tags and words are generated together, discriminative taggers predict tags from features, and Bayes shows they pick the same best sequence.</p>')
