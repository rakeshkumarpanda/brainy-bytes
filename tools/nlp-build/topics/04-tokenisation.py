# Chapter 2.1: tokenisation. Source: lecture 9 warm-up (the preprocessing pipeline of activity 3), the NLTK notebook
# (sent_tokenize and word_tokenize on the Dr. jack paragraph, reading files), the classmate's aside in lecture 2 on
# vocabulary and word indices, plus subword tokenisation as the bridge to modern models.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq
from nlpkit import listing

K = Kit()

PARA = "All work and no play make Dr. jack a dull boy. It's a beautiful day out there in Jodhpur. Don't you think, it will rain today?"

K.code('split', r'''
# A small sentence splitter: a full stop ends a sentence unless the word is a known abbreviation
ABBREV = {"dr.", "mr.", "mrs.", "prof.", "etc."}
text = "All work and no play make Dr. jack a dull boy. It's a beautiful day out there in Jodhpur. Don't you think, it will rain today?"

sentences, current = [], []
for word in text.split():
    current.append(word)
    if word[-1] in ".!?" and word.lower() not in ABBREV:
        sentences.append(" ".join(current))
        current = []
if current:
    sentences.append(" ".join(current))

for i, s in enumerate(sentences, 1):
    print(i, s)
''')

K.code('tokenize', r'''
# Treebank style tokens without NLTK: split punctuation and contractions
import re

def tokenize(sentence):
    s = re.sub(r"([,;:?!])", r" \1 ", sentence)          # punctuation becomes its own token
    s = re.sub(r"(\w)\.\s*$", r"\1 .", s)                 # only the final full stop is split off
    s = re.sub(r"(\w)(n't)\b", r"\1 \2", s)               # Don't -> Do n't
    s = re.sub(r"(\w)('s|'re|'ll|'m|'ve|'d)\b", r"\1 \2", s)  # It's -> It 's
    return s.split()

for sent in ["All work and no play make Dr. jack a dull boy.", "It's a beautiful day out there in Jodhpur.", "Don't you think, it will rain today?"]:
    print(tokenize(sent))
''')

K.code('vocab', r'''
# Words become numbers: build a vocabulary and replace every token by its index
tokens = "the cat sat on the mat and the dog sat on the log".split()

vocab = {}
for t in tokens:
    if t not in vocab:
        vocab[t] = len(vocab)          # the next free index

ids = [vocab[t] for t in tokens]
print("vocabulary:", vocab)
print("ids:", ids)
print("tokens:", len(tokens), " types:", len(vocab), " type token ratio:", round(len(vocab) / len(tokens), 3))
''')

K.code('bpe', r'''
# Byte pair encoding. Merge the most frequent pair of adjacent symbols, again and again
from collections import Counter

words = {("l", "o", "w", "_"): 5, ("l", "o", "w", "e", "r", "_"): 2,
         ("n", "e", "w", "e", "s", "t", "_"): 6, ("w", "i", "d", "e", "s", "t", "_"): 3}

def merge(word, pair):
    out, i = [], 0
    while i < len(word):
        if i + 1 < len(word) and (word[i], word[i + 1]) == pair:
            out.append(word[i] + word[i + 1])
            i += 2
        else:
            out.append(word[i])
            i += 1
    return tuple(out)

for step in range(1, 4):
    pairs = Counter()
    for w, c in words.items():
        for a, b in zip(w, w[1:]):
            pairs[(a, b)] += c
    best = max(pairs, key=pairs.get)
    words = {merge(w, best): c for w, c in words.items()}
    print(step, "merge", best, "seen", pairs[best], "times")
print([" ".join(w) for w in words])
''')

K.lesson('pipeline', 'The preprocessing pipeline', f'''
<h3>First wash, then peel, then chop</h3>
<p>Somebody who wants to cook a soup doesn&rsquo;t throw the leek into the pot with the soil still on it. First it is washed. Then the outer leaves come off. Then it is cut into rings that fit on a spoon. None of this is cooking yet. But if you are careless here, there is sand between your teeth later, and no spice in the world will help.</p>
<p>With text it is the same. What comes from the internet or from a book is, for a computer, one long row of characters. There are no words in it, only letters, spaces and dots. Before it can count anything, the row has to be cut into pieces. And how you cut decides about everything that comes afterwards.</p>
<p>In lecture 9 there was a notebook that goes through the whole kitchen work with NLTK, a well-known toolbox for Python.</p>
{table(['Step', 'What it does', 'Example'], [
    ['Sentence segmentation', 'Split a paragraph into sentences', '"I came. I saw." → ["I came.", "I saw."]'],
    ['Tokenisation', 'Split each sentence into tokens (words and punctuation)', '"John went to Patna." → John, went, to, Patna, .'],
    ['Stemming', 'Chop endings with rules. The stem need not be a word', 'gaming → game, leaves → leav'],
    ['Lemmatisation', 'Map to the dictionary form using the part of speech', 'children → child, leaves → leaf'],
    ['POS tagging', 'Give each token a grammatical category', 'John/NNP went/VBD to/TO Patna/NNP'],
    ['Frequency distribution', 'Count tokens or tags', 'FreqDist(brown.words()).most_common(10)']])}
<p>Read the table as a conveyor belt. A paragraph goes in at the top. It is divided into sentences, the sentences into words, the words are brought to a common form, they are given a label, and at the end somebody counts. Each station relies on the one before. If the first one thinks that &ldquo;Dr.&rdquo; is the end of a sentence, the fifth one will wonder about a sentence that only consists of a title.</p>
<p>The professor named two things from the table that will come up in the exam: what the difference between a stem and a lemma is, and what a tagset is. The first is in chapter 2.2, the second in 2.3.</p>
<h3>How many cups are in the cupboard</h3>
<p>&ldquo;How many cups have we got?&rdquo; You can answer this in two ways. There are 24 cups in the cupboard. Or: three sorts, the blue ones, the white ones and the ones with the chip. Both answers are right. They only answer different questions.</p>
<p>With words these two are called tokens and types. A token is each cup, a type is each sort. In &ldquo;the cat sat on the mat&rdquo; there are six tokens. But &ldquo;the&rdquo; is there twice, so there are only five types. All the types together are the vocabulary.</p>
{fxs(
    fx('Tokens and types', '<i>N</i> = number of tokens, &nbsp; <i>V</i> = |vocabulary| = number of types', 'FreqDist calls these N() (outcomes) and B() (samples).', key=True),
    fx('Type token ratio', 'TTR = ' + frac('<i>V</i>', '<i>N</i>'), 'Higher means more varied vocabulary. It falls as a text gets longer, so only compare texts of similar length.'))}
<p>But be careful when you compare two books. The longer a text is, the more often words come round again, and the smaller the number becomes, even if the author writes just as colourfully. In a single sentence nearly every word is new. In a whole novel hardly any is. So compare only pieces of the same length, for example the first thousand words of each.</p>
<p>If you divide sorts by cups, you find out how varied a text is. A children&rsquo;s book has a small number, a dictionary a large one. But be careful when comparing. The longer a text becomes, the more often the same words come back, and so the number goes down by itself. A long novel doesn&rsquo;t have a poorer vocabulary than a poem just because its number is smaller. So only compare texts that are about the same length.</p>
<h3>A cloakroom ticket for each word</h3>
<p>A computer can only calculate with numbers. So each sort of word is given a number, like a coat at the cloakroom. The first word that turns up is given 0, the next new one 1. If a word comes back, it is given the ticket that it already has.</p>
{code('vocab')}
<p>Follow the row at the bottom. The 0 is there four times, that is &ldquo;the&rdquo;. 13 tokens, 8 types. The number itself means nothing. &ldquo;cat&rdquo; with its 1 isn&rsquo;t smaller than &ldquo;dog&rdquo; with 6. It is only a ticket. But from here on everything that follows works with these tickets, from counting in chapter 2.3 to the largest language model.</p>
''', kw=['preprocessing pipeline', 'NLTK', 'token', 'type', 'vocabulary', 'type token ratio', 'word index', 'tokens and types'])

K.lesson('sentences', 'Sentence segmentation', f'''
<h3>The dot that doesn&rsquo;t mean stop</h3>
<p>A child learning to read aloud has been told: when there is a dot, you take a breath. It reads: &ldquo;Yesterday Dr.&rdquo; Breath. &ldquo;Miller came at 3.&rdquo; Breath. &ldquo;30 p.&rdquo; Breath. &ldquo;m.&rdquo; It has kept to the rule and nobody has understood a word.</p>
<p>In English a dot can do four things at least. End a sentence. Shorten a word. Separate the cents from the dollars. Stand in the middle of an email address. When we read, we don&rsquo;t notice, because we know what &ldquo;Dr.&rdquo; is.</p>
{listing("""import nltk
nltk.download('punkt_tab')
from nltk.tokenize import sent_tokenize

data = "All work and no play make Dr. jack a dull boy. It's a beautiful day out there in Jodhpur. Don't you think, it will rain today?"
sentences = sent_tokenize(data)
print(sentences)""", """['All work and no play make Dr. jack a dull boy.', "It's a beautiful day out there in Jodhpur.", "Don't you think, it will rain today?"]""")}
<p>The notebook uses a tool called Punkt for this. The remarkable thing about it is how it learned. Nobody wrote a list of abbreviations for it. It was given a large heap of ordinary text, and it noticed something for itself: after &ldquo;Dr&rdquo; there is nearly always a dot, no matter what follows. After &ldquo;boy&rdquo; there is hardly ever one. So the dot belongs to the first and not to the second. It learned in the same way which words like to begin a sentence.</p>
<p>Look at the output. Three sentences, and &ldquo;Dr. jack&rdquo; has stayed together, although &ldquo;jack&rdquo; is written with a small letter by mistake.</p>
{viz('sentsplit')}
<p>Now play at being the child. Untick the list of abbreviations. There are now four pieces instead of three, and the first one ends after &ldquo;Dr.&rdquo;. Then leave the list off and tick the box that a capital letter has to follow. Suddenly it is right again, because &ldquo;jack&rdquo; is small. But that was luck. With &ldquo;Dr. Jack&rdquo; this rule would have failed.</p>
<p>Then type the sentence with 3.50 and 5 p.m. from the examples below the animation. You will notice that each new sentence wants a new rule. In the end you have twenty of them, and they get in each other&rsquo;s way.</p>
{code('split')}
<p>This small program has just one rule and one list. It collects words until one of them ends with a dot, a question mark or an exclamation mark. Then it asks: is it on the list? If not, the sentence is finished. In fifteen lines it manages what the notebook did. For three sentences. For a million you should take Punkt.</p>
{note('Full stops are ambiguous in English: end of sentence, abbreviation, decimal point, or part of an email address. Segmentation is a classification problem for every full stop.', 'tip')}
<p>Whoever builds something like this in earnest no longer thinks in rules. For each dot they ask the question: yes or no? And they let the program learn from examples what speaks for yes. The letters before it, the letter after it, the length of the word. This way of asking, a decision for each place, will come back in the whole of the fifth step.</p>
''', kw=['sentence segmentation', 'sentence tokenization', 'sent_tokenize', 'Punkt', 'abbreviation', 'full stop ambiguity'])

K.lesson('words', 'Word tokenisation', f'''
<h3>Where one bead ends</h3>
<p>A child has a string of beads and wants to thread them again. It cuts the string. If it cuts between the beads, everything is fine. If it cuts through one, there are two halves lying there that are no longer any use to anybody.</p>
<p>Where are the beads in a sentence? &ldquo;At the spaces&rdquo;, you say, and that is nearly right. But then &ldquo;boy.&rdquo; with a dot is a different bead from &ldquo;boy&rdquo;. Whoever counts how often the boy occurs misses half of them.</p>
{listing("""from nltk.tokenize import word_tokenize
words = word_tokenize(data)
print(words)""", """['All', 'work', 'and', 'no', 'play', 'make', 'Dr.', 'jack', 'a', 'dull', 'boy', '.', 'It', "'s", 'a', 'beautiful', 'day', 'out', 'there', 'in', 'Jodhpur', '.', 'Do', "n't", 'you', 'think', ',', 'it', 'will', 'rain', 'today', '?']""")}
<p>This is what the notebook does. Look at two places. The dot after &ldquo;boy&rdquo; is a piece of its own. And &ldquo;Don&rsquo;t&rdquo; has turned into &ldquo;Do&rdquo; and &ldquo;n&rsquo;t&rdquo;. At first that looks as if somebody had cut through a bead. But &ldquo;Don&rsquo;t&rdquo; really is two words that have been pushed together. And &ldquo;n&rsquo;t&rdquo; is one of the most important little words of all, because it turns the meaning of the whole sentence round.</p>
{table(['Convention', 'Example', 'Why'], [
    ['Punctuation is its own token', 'boy. → boy, .', 'So "boy" and "boy." are one type'],
    ['Contractions split off', "Don't → Do, n't &nbsp; It's → It, 's", "n't is the word not, 's can be is or a possessive"],
    ['Abbreviations stay whole', 'Dr. stays Dr.', 'The full stop is part of the word'],
    ['Only the sentence final stop is split', 'Jodhpur. → Jodhpur, .', 'Inner stops belong to abbreviations or numbers']])}
<p>These four habits come from the Penn Treebank, a large collection of sentences that people have worked through by hand. Nearly everybody kept to them later, so that the results can be compared. You don&rsquo;t have to like them. But you have to know which ones your tool uses. If a model has learned that &ldquo;Don&rsquo;t&rdquo; is two pieces and you give it one, it has never seen this word.</p>
{viz('tokenizer')}
<p>Compare the three tools on the same text. If you only cut at the spaces, &ldquo;think,&rdquo; is a word with a comma attached. If you only keep letters and digits, &ldquo;Don&rsquo;t&rdquo; becomes &ldquo;Don&rdquo; and &ldquo;t&rdquo;, and the &ldquo;t&rdquo; means nothing at all. Only the third gives you pieces that are of some use. Then load the third example and switch on lower case. &ldquo;This&rdquo; and &ldquo;this&rdquo; fall together, and out of 11 types come 10.</p>
{code('tokenize')}
<p>You can go wrong at both ends. If you cut too little, &ldquo;house&rdquo;, &ldquo;house,&rdquo; and &ldquo;house.&rdquo; are three different words for the machine, and it has to learn each of them separately. If you cut too much, it no longer sees that &ldquo;don&rsquo;t&rdquo; says the opposite of &ldquo;do&rdquo;. A good cut leaves everything together that means something together, and there is no rule for that which always works. This is why a team should decide once and then write it down.</p>
<p>The program does it with four small replacements. It puts a space round every comma and question mark. It separates the last dot, but only the last. It pushes a space in front of &ldquo;n&rsquo;t&rdquo;, and one in front of &ldquo;&rsquo;s&rdquo;. After that it can simply be cut at the spaces. The order is important. If the last dot were separated first and then the question mark, it would make no difference here. But with an exclamation mark after an abbreviation it might.</p>
<h3>Why nobody has finished with this yet</h3>
<p>You would think that it is a solved problem. In English it nearly is. But go through this list and decide for yourself.</p>
<ul><li>Is New Delhi one word or two? And &ldquo;state-of-the-art&rdquo;?</li><li>3.50, a date or a web address mustn&rsquo;t be cut at the dots.</li><li>In Chinese and Japanese there are no spaces at all. There you first have to find out where a word ends, and even people don&rsquo;t always agree.</li><li>In Hindi and Marathi a word takes many endings with it. And in messages on the phone people in India mix Hindi and English in one sentence, with whichever spelling is quickest.</li></ul>
{scene('a search engine for a railway helpdesk', '<p>Users type "can\'t book tatkal", "cannot book Tatkal" and "cant book tatkal". If the tokenizer keeps "can\'t" whole and lower casing is off, these become three different queries. Splitting the contraction (ca, n\'t), lower casing and mapping n\'t and not to one form makes all three match the same help article.</p>')}
<p>The example with the railway shows what this means for somebody who just wants a ticket. Three people ask the same question, and the machine sees three different ones. It isn&rsquo;t stupid. Somebody was careless when washing the leek.</p>
''', kw=['word tokenization', 'word_tokenize', 'Penn Treebank tokenizer', 'contractions', "n't", 'punctuation tokens', 'hyphens', 'code mixing'])

K.lesson('subwords', 'Beyond words: subword tokens', f'''
<h3>A box of bricks instead of finished toys</h3>
<p>Some toys are finished. A fire engine is a fire engine. If the child would like a crane, a new one has to be bought. With a box of bricks it is different. There may not be a crane in it, but one can be built.</p>
<p>A vocabulary made of whole words is a shelf full of finished toys. If a word turns up that isn&rsquo;t on it, there is nothing to be done. The program writes &ldquo;unknown&rdquo;, and that is the end of it. And unknown words turn up all the time: names, typing errors, new inventions. This is called out of vocabulary, and in chapter 4 you will see how much damage it does.</p>
<p>So people went over to bricks. Common words are allowed to stay in one piece. Rare ones are put together from smaller parts. And which parts there should be isn&rsquo;t decided by anybody. It is learned from the text.</p>
{steps('Byte pair encoding (Sennrich et al., 2016) on a tiny corpus', [
    'Start with characters plus an end of word mark: low ×5, lower ×2, newest ×6, widest ×3.',
    'Count adjacent pairs, weighted by word count. e s appears 6 + 3 = 9 times, the most frequent pair.',
    'Merge it into one symbol es, then count again. es t (9) and est _ (9) come next.',
    'Then l o (5 + 2 = 7). After a few thousand merges, common words are single tokens and rare words split into known pieces.'])}
<p>The procedure is so simple that you can do it with a pencil. Write down all the words letter by letter. Look for the two neighbours that occur together most often. Glue them together. Then look again. That&rsquo;s all.</p>
<p>Check the first count yourself. &ldquo;e&rdquo; and &ldquo;s&rdquo; stand next to each other in &ldquo;newest&rdquo;, which occurs six times, and in &ldquo;widest&rdquo;, which occurs three times. Nine. No other pair manages that. &ldquo;l&rdquo; and &ldquo;o&rdquo; get to seven.</p>
{code('bpe')}
<p>After three rounds &ldquo;est&rdquo; with the end mark is one brick. Nobody told the program that &ldquo;-est&rdquo; makes the highest form of an adjective in English. It only saw that these letters like to stick together. If &ldquo;coolest&rdquo; turns up tomorrow, it doesn&rsquo;t know &ldquo;cool&rdquo;, but it knows the end. The bar at the end, by the way, is there so that the &ldquo;est&rdquo; in &ldquo;newest&rdquo; isn&rsquo;t mixed up with the one in &ldquo;estate&rdquo;.</p>
<p>It is fascinating how often sensible parts come out of this counting. And sometimes nonsense. The bricks don&rsquo;t have to be morphemes. They only have to be frequent.</p>
{ladder(
    '<p>A computer reads text by cutting it into pieces called tokens, usually words and punctuation marks. It then gives every different piece a number.</p>',
    '<p>Sentence segmentation and word tokenisation are rule or model based. Types are distinct tokens, and the vocabulary is the set of types. Unknown words in new text are a problem for word level models.</p>',
    '<p>Subword tokenisers such as BPE, WordPiece (BERT) and unigram language model tokenisation (SentencePiece) learn a vocabulary of pieces from data, so any word can be written with known pieces and OOV disappears. The vocabulary size, often 30,000 to 100,000, trades sequence length against embedding table size.</p>',
    '<p>Tokenisation affects fairness and cost: languages written in non Latin scripts are often split into many more tokens per sentence, so they cost more and fit less text in a context window. Research looks at tokenizer free byte models, better multilingual vocabularies and how token boundaries affect arithmetic and spelling in large models.</p>')}
<p>There is a side to this that is easily forgotten. The bricks are learned from the text that you have most of. That is usually English. A sentence in Hindi or Tamil then has to be put together from many tiny bricks, while the same sentence in English only needs a few. Anybody who pays per brick pays more for the same thought. This isn&rsquo;t a law of nature. It is a result of what was put in the pot.</p>
''', kw=['subword', 'byte pair encoding', 'BPE', 'WordPiece', 'SentencePiece', 'out of vocabulary', 'OOV', 'vocabulary size'])

K.lesson('files', 'Reading text files in Python', f'''
<h3>Reading a letter that is a kilometre long</h3>
<p>If somebody gives you a roll of paper that is a kilometre long, you won&rsquo;t unroll it in the living room. You sit down, pull out a piece, read it, let it drop and pull out the next.</p>
<p>Real collections of text are such rolls. They are in files, and some are larger than the memory of your computer. The notebook has a small exercise on this that you can remember for life.</p>
{listing("""with open('document.txt') as f:      # with closes the file for you
    lines = f.readlines()             # a list, one item per line
print(lines[-1])                      # the last line

last = ""
with open('document.txt') as f:
    for line in f:                    # read one line at a time
        last = line                   # only the newest line is kept
print(last)""", """Good Luck!
Good Luck!""", title='Python, from the notebook file exercise')}
<p>Both ways end with the same line, &ldquo;Good Luck!&rdquo;. The first one unrolls everything and looks at the end. The second goes through it line by line and only ever keeps the newest. With a small file you don&rsquo;t notice a difference. With a very large one the first way takes so much room that the computer comes to a standstill, while the second doesn&rsquo;t even notice how long the roll is.</p>
<ul><li>The <code>with</code> at the beginning sees to it that the file is closed again, even if something goes wrong in between. It is like a door that falls shut by itself.</li><li><code>read()</code> gives you everything in one piece, <code>readlines()</code> a list of lines. If you want to go through it, use the file itself in the <code>for</code>.</li><li>The letter says what you may do. <code>r</code> reads, <code>a</code> writes at the end, and <code>w</code> starts again from the beginning. Be careful with <code>w</code>. It empties the file the moment you open it, even if you then don&rsquo;t write anything.</li></ul>
{note('Every SRILM file in chapter 4.4 has one sentence per line with tokens separated by spaces. That format is the result of exactly the segmentation and tokenisation in this chapter.', 'exam')}
<h3>A second example: the recipe book in Modica</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Modica in the south-east of Sicily, where chocolate is still ground on stone, Assunta finds a school exercise book from her great-grandmother. It is full of recipes, in tiny handwriting, without paragraphs. Her nephew Saverio offers to type it out and to count what the family used to bake with. &ldquo;Then we&rsquo;ll know what to buy,&rdquo; he says.</p>
<p>He photographs the pages, and a program turns them into text. The first list surprises everybody. At the very top is &ldquo;g&rdquo;. 214 times. &ldquo;What&rsquo;s g?&rdquo; asks Assunta. &ldquo;Grams,&rdquo; says Saverio. He had cut at the spaces and at every dot. &ldquo;200 g.&rdquo; had turned into a number, a &ldquo;g&rdquo; and a lonely dot.</p>
<p>On the second attempt he keeps the dots of the abbreviations. Now &ldquo;almonds&rdquo; is at the top with 31. And in twelfth place &ldquo;almonds,&rdquo; with a comma, another 19. &ldquo;Is that a different sort?&rdquo; asks Assunta. She is only half joking. He separates the comma, and out of 31 and 19 come 50.</p>
<p>Then there is a word that nobody knows: &ldquo;cinnamonsugar&rdquo;. It is there once. The great-grandmother had left out the gap. &ldquo;Can the machine not see that these are two things?&rdquo; &ldquo;It has never seen it before,&rdquo; says Saverio. &ldquo;But it knows cinnamon and it knows sugar.&rdquo; Assunta looks at the page for a while. &ldquo;So do I,&rdquo; she says. &ldquo;I&rsquo;ve never seen it either. And I still know what goes in.&rdquo;</p>
<p>In the end there is a list with 143 kinds of things. They pin it up in the kitchen. At the bottom Saverio has written how it was counted: large and small letters the same, commas removed, &ldquo;g.&rdquo; stays together. &ldquo;Why do you write that down?&rdquo; asks Assunta. &ldquo;Because otherwise the next person will count again and get something different, and then we&rsquo;ll both think that the other one can&rsquo;t count.&rdquo;</p>
<h3>A wrong belief: this is only the boring part before the real thing</h3>
<p>It has a dull reputation. Everybody would like to get on to the model. But more than one project has spent weeks on improving a model, when in truth &ldquo;don&rsquo;t&rdquo; had been cut up in one place and not in the other. You can&rsquo;t see such mistakes in the result. You only see that it is worse than expected. For this reason the first thing you do with any new tool is to give it three difficult sentences and look at the pieces with your own eyes. It takes two minutes. It is the cheapest test in the whole course.</p>
<h3>What you should take with you</h3>
<p>First sentences, then words, then everything else. A dot is a question that has to be answered each time. Tokens are the cups in the cupboard, types are the sorts. Each word is given a number that means nothing by itself. Rare words can be put together from smaller bricks that were learned by gluing the most frequent neighbours. And write down how you have cut, because whoever comes after you has to cut in the same way.</p>
<p>Something for today: take a message from your phone, the more careless the better, and cut it into tokens with a pencil. Wherever you hesitate, a program will have to decide as well.</p>
''', kw=['reading files', 'open', 'with statement', 'readlines', 'context manager', 'one sentence per line'])

# ---------------------------------------------------------------- quiz
K.quiz('e', '"the cat sat on the mat" has how many tokens and types?', ['6 tokens, 6 types', '6 tokens, 5 types', '5 tokens, 6 types', '5 tokens, 5 types'], 1,
       '"the" appears twice.', 'Six occurrences, but only five distinct words.')
K.quiz('e', 'How many sentences did sent_tokenize find in the notebook paragraph?', ['2', '3', '4', '5'], 1,
       'Dr. is an abbreviation.', 'Three. Punkt did not split after "Dr." because it learned that Dr. is an abbreviation.')
K.quiz('e', 'word_tokenize turns "Don\'t" into', ["Don't", "Don, 't", "Do, n't", 'Do, not'], 2,
       'Penn Treebank convention.', "The negation n't is split off as its own token.")
K.quiz('m', 'Why does the tokenizer separate "boy." into "boy" and "."?', ['To save memory', 'So that "boy" at the end of a sentence counts as the same type as "boy" elsewhere', 'Because full stops are words', 'To find abbreviations'], 1,
       'Think about counting types.', 'Otherwise the vocabulary would contain both boy and boy., splitting the counts of one word.')
K.quiz('m', 'Punkt is described as unsupervised because', ['It needs no text', 'It learns abbreviations and sentence starters from plain unlabelled text', 'It was written by hand', 'It uses a neural network'], 1,
       'No one labelled sentence boundaries.', 'It was trained on plain text and discovered statistically which words behave like abbreviations.')
K.quiz('m', 'Splitting on spaces gives 26 pieces for the notebook paragraph, word_tokenize gives 32. Where do the 6 extra tokens come from?', [
    'Duplicated words', "Punctuation split off (. . , ? ) and the contractions 's and n't", 'Lower casing', 'Stemming'], 1,
    'Count the punctuation marks and contractions.', "Four punctuation marks (. . , ?) plus 's and n't make 6 extra tokens.")
K.quiz('m', 'Which language needs a segmenter just to find where words begin and end?', ['English', 'Hindi', 'Chinese', 'Spanish'], 2,
       'Which writing system uses no spaces?', 'Chinese is written without spaces between words.')
K.quiz('h', 'What problem does subword tokenisation such as BPE mainly solve?', ['Slow reading', 'Out of vocabulary words', 'Sentence segmentation', 'Stemming errors'], 1,
       'What happens to an unseen word?', 'Any word can be built from learned pieces, so nothing is out of vocabulary.')
K.quiz('h', 'In BPE, which pair is merged first?', ['A random pair', 'The most frequent adjacent pair of symbols, weighted by word counts', 'The longest word', 'The rarest pair'], 1,
       'Frequency drives every merge.', 'Each step counts adjacent pairs across the corpus and merges the most frequent one.')
K.quiz('h', 'The type token ratio of a long novel compared with a short story by the same author is usually', ['Higher', 'Lower', 'The same', 'Exactly 1'], 1,
       'New words keep appearing but more slowly.', 'Common words repeat more as text grows, so V grows slower than N and the ratio falls (Heaps\' law).')
K.quiz('x', 'Why can tokenisation make language models more expensive for Hindi than for English?', [
    'Hindi has no grammar', 'Tokenizers trained mostly on English split Hindi text into many more tokens per sentence', 'Hindi words are shorter', 'Hindi cannot be stored as numbers'], 1,
    'Cost is counted per token.', 'More tokens per sentence means more compute, more cost and less text in the context window.')
K.quiz('x', 'Which reading of a file keeps memory use smallest for a 10 GB corpus?', ['f.read()', 'f.readlines()', 'for line in f: ...', 'list(f)'], 2,
       'Which one holds the whole file?', 'Iterating over the file object reads one line at a time. The others load everything.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many tokens does word_tokenize give for the notebook paragraph?', '32', 'Count the list in the notebook output.',
       ['Sentence 1: 11 words + "." = 12.', 'Sentence 2: It, \'s, a, beautiful, day, out, there, in, Jodhpur, . = 10.', 'Sentence 3: Do, n\'t, you, think, ",", it, will, rain, today, ? = 10.', eq('12 + 10 + 10 = 32')], check=32)
K.calc('e', 'How many types are among those 32 tokens (case sensitive)?', '30', 'Find tokens that repeat.',
       ['"a" appears twice.', '"." appears twice.', 'Every other token appears once.', eq('32 − 2 = 30 types')], check=30)
K.calc('e', 'What is the type token ratio of "the cat sat on the mat"? Give three decimals.', '0.833', 'V ÷ N.',
       ['N = 6 tokens.', 'V = 5 types.', eq('TTR = 5 ÷ 6 ≈ 0.833')], check=5 / 6, tol=0.0005)
K.calc('m', 'How many pieces does text.split() give for the notebook paragraph?', '26', 'Count words separated by spaces.',
       ['Sentence 1 has 11 space separated pieces.', 'Sentence 2 has 8 (It\'s counts as one).', 'Sentence 3 has 7 (Don\'t and think, count as one each).', eq('11 + 8 + 7 = 26')], check=len(PARA.split()))
K.calc('m', 'In "the cat sat on the mat and the dog sat on the log", how many tokens and types are there? Give tokens.', '13', 'Count every word.',
       ['the(4) cat sat(2) on(2) mat and dog log.', 'Tokens: 13.', eq('N = 13'), 'Types: the, cat, sat, on, mat, and, dog, log = 8.'], check=13)
K.calc('m', 'For that sentence (13 tokens, 8 types) what is the type token ratio? Give three decimals.', '0.615', 'V ÷ N.',
       ['V = 8.', 'N = 13.', eq('8 ÷ 13 ≈ 0.615')], check=8 / 13, tol=0.0005)
K.calc('m', 'In the BPE example (low ×5, lower ×2, newest ×6, widest ×3), how many times does the pair e s occur?', '9', 'Only words with "es" count.',
       ['newest contains e s once and appears 6 times.', 'widest contains e s once and appears 3 times.', eq('6 + 3 = 9')], check=9)
K.calc('h', 'In the same corpus, how often does the pair l o occur?', '7', 'Which words start with l o?',
       ['low: 5 times.', 'lower: 2 times.', eq('5 + 2 = 7'), 'So l o is merged after the three es, est and est_ merges, which each have 9.'], check=7)
K.calc('h', 'A vocabulary has 50,000 entries and each entry has a 768 number embedding. How many numbers does the embedding table hold?', '38400000', 'Rows times columns.',
       ['Rows = 50,000 types.', 'Columns = 768.', eq('50,000 × 768 = 38,400,000'), 'This is why vocabulary size is a real cost in model design.'], check=50000 * 768)
K.calc('h', 'A tokenizer uses 1.3 tokens per English word and 4.2 per Hindi word. For the same 1,000 word text, how many more tokens does Hindi need?', '2900', 'Compute both totals and subtract.',
       ['English: 1,000 × 1.3 = 1,300 tokens.', 'Hindi: 1,000 × 4.2 = 4,200 tokens.', eq('4,200 − 1,300 = 2,900 more tokens')], check=2900)
K.calc('x', 'Heaps\' law says V ≈ k N<sup>β</sup>. With k = 30 and β = 0.5, how many types are expected in 1,000,000 tokens?', '30000', 'Take the square root of N.',
       ['N<sup>0.5</sup> = √1,000,000 = 1,000.', eq('V ≈ 30 × 1,000 = 30,000'), 'Doubling the text does not double the vocabulary. It grows by about √2 ≈ 1.41.'], check=30000)

# ---------------------------------------------------------------- assignments
K.assign('tok', 'e', 'Tokens, types and the ratio',
         '<p>Write <code>stats(text)</code> that splits on spaces, lower cases every token and returns <code>[tokens, types, ratio]</code> where ratio is types ÷ tokens rounded to 3 decimals.</p>',
         '''
def stats(text):
    # your code here
    pass
''', [("stats('the cat sat on the mat')", [6, 5, 0.833]), ("stats('This is an example sentence to tell you how this example works')", [12, 10, 0.833]), ("stats('a a a a')", [4, 1, 0.25])],
         '''
def stats(text):
    toks = [t.lower() for t in text.split()]
    v = len(set(toks))
    return [len(toks), v, round(v / len(toks), 3)]
''', 'A set keeps one copy of each type.', '<p>The second test is the notebook FreqDist sentence: 12 outcomes and 10 samples after lower casing.</p>')
K.assign('treebank', 'm', 'A Treebank style tokenizer',
         '<p>Write <code>tokenize(sentence)</code> that splits on spaces after these rules: put spaces around , ? ! and : so they become tokens, split a final full stop off the last word, split <code>n\'t</code> off its word (Don\'t → Do n\'t) and split <code>\'s</code> off its word.</p>',
         '''
def tokenize(sentence):
    # your code here
    pass
''', [("tokenize(\"Don't you think, it will rain today?\")", ['Do', "n't", 'you', 'think', ',', 'it', 'will', 'rain', 'today', '?']),
      ("tokenize(\"It's a beautiful day out there in Jodhpur.\")", ['It', "'s", 'a', 'beautiful', 'day', 'out', 'there', 'in', 'Jodhpur', '.']),
      ("tokenize('All work and no play make Dr. jack a dull boy.')", ['All', 'work', 'and', 'no', 'play', 'make', 'Dr.', 'jack', 'a', 'dull', 'boy', '.'])],
         '''
import re

def tokenize(sentence):
    s = re.sub(r"([,?!:])", r" \\1 ", sentence)
    s = re.sub(r"\\.\\s*$", " .", s)
    s = re.sub(r"(\\w)(n't)", r"\\1 \\2", s)
    s = re.sub(r"(\\w)('s)", r"\\1 \\2", s)
    return s.split()
''', 'Use re.sub for each rule, then split. Only the stop at the very end of the string is split, which keeps "Dr." whole.',
         '<p>Your output now matches the three sentences of the notebook word_tokenize output exactly.</p>')
K.assign('vocab', 'm', 'Map words to numbers',
         '<p>Write <code>encode(tokens)</code> that returns <code>[vocab, ids]</code>. <code>vocab</code> maps each new token to the next free index starting at 0, in order of first appearance. <code>ids</code> is the list of indices for the tokens.</p>',
         '''
def encode(tokens):
    # your code here
    pass
''', [("encode(['the', 'cat', 'the'])", [{'the': 0, 'cat': 1}, [0, 1, 0]]), ("encode([])", [{}, []]), ("encode(['a', 'b', 'c', 'b'])[1]", [0, 1, 2, 1])],
         '''
def encode(tokens):
    vocab = {}
    for t in tokens:
        if t not in vocab:
            vocab[t] = len(vocab)
    return [vocab, [vocab[t] for t in tokens]]
''', 'len(vocab) is always the next free index.', '<p>Every model in this course, from an n-gram counter to BERT, starts from exactly this mapping.</p>')

K.must('Pipeline', 'Sentence segmentation, tokenisation, stemming or lemmatisation, POS tagging, counting.')
K.must('Tokens and types', 'Token = an occurrence, type = a distinct word. N() and B() in FreqDist. TTR = V ÷ N falls as text grows.')
K.must('Punkt', 'Unsupervised sentence splitter that learned abbreviations. Kept "Dr. jack" together: 3 sentences in the notebook.')
K.must('Treebank tokens', "Punctuation split off, Don't → Do n't, It's → It 's. 32 tokens for the notebook paragraph against 26 from split().")
K.must('Subwords', 'BPE merges the most frequent adjacent pair again and again, so no word is out of vocabulary.')

T = K.topic(
    slug='tokenisation', topic='tokenisation', step=(2, 'Text as data', 'nlp-text', 'Turn raw text into sentences, tokens, stems, lemmas and counts, exactly as the NLTK notebook does.', 'School and college'),
    title='Sentences, tokens and vocabularies', short='Tokenisation', badge='2.1', minutes=35,
    lead='Cut raw text into sentences and tokens the way NLTK does, see why "Dr." and "Don\'t" need special rules, turn words into numbers, and meet the subword tokens that modern models use.',
    desc='The NLP preprocessing pipeline, tokens and types, sentence segmentation with Punkt, Treebank word tokenisation with the notebook output, vocabularies and word indices, BPE subword tokens and reading files.',
    summary='The preprocessing pipeline, tokens and types, Punkt sentence splitting, Treebank word tokens, vocabularies and BPE subwords.',
    keywords=['tokenisation', 'tokenization', 'sentence segmentation', 'Punkt', 'word_tokenize', 'tokens', 'types', 'vocabulary', 'BPE', 'subword', 'NLTK'],
    recap='<p>Text becomes data in steps: sentences, then tokens, then a vocabulary of types with an index each. The conventions (split punctuation, split contractions, keep abbreviations) decide what gets counted as the same word.</p>')
