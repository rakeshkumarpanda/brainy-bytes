# Foundations 1.2: tokens and tokenizers. Checked against Sennrich, Haddow and Birch, "Neural Machine Translation of
# Rare Words with Subword Units" (2016, BPE for NLP), Gage's 1994 byte pair compression, Radford et al. (GPT-2, 2019,
# byte level BPE, vocabulary 50,257), Devlin et al. (BERT, WordPiece, vocabulary about 30,000), Kudo and Richardson
# (SentencePiece, 2018), Kudo (unigram language model tokenizer, 2018), Meta's Llama 3 model card (vocabulary
# 128,256), OpenAI's help article on tokens (about 4 characters or three quarters of an English word per token),
# Petrov et al., "Language Model Tokenizers Introduce Unfairness Between Languages" (2023), and Anthropic's token
# counting endpoint documentation (POST /v1/messages/count_tokens).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api

chapter('ga-tokens')
K = Kit()

K.code('bpe_train', r'''
# Train a tiny byte pair encoding (BPE) tokenizer on a few words
import re
from collections import Counter

words = Counter("low lower lowest new newest low".split())
seqs = {w: ["_" + w[0]] + list(w[1:]) for w in words}    # "_" marks the start of a word

def merge(s, a, b):                          # glue every neighbouring a, b into one token
    pattern = rf"(?<!\S){re.escape(a)} {re.escape(b)}(?!\S)"   # whole tokens only
    return re.sub(pattern, a + b, " ".join(s)).split()

for step in range(4):
    pairs = Counter()
    for w, s in seqs.items():
        pairs.update({p: words[w] for p in zip(s, s[1:])})
    (a, b), n = pairs.most_common(1)[0]
    seqs = {w: merge(s, a, b) for w, s in seqs.items()}
    print(f"merge {step + 1}: {a!r} + {b!r} (seen {n} times)")

for w, s in seqs.items():
    print(f"{w:7s} -> {s}")
''')

K.code('bpe_encode', r'''
# Use learned merge rules, in order, to split words the tokenizer has never seen
import re

merges = [("_l", "o"), ("_lo", "w"), ("e", "s"), ("es", "t")]

def encode(word):
    s = ["_" + word[0]] + list(word[1:])
    for a, b in merges:                     # apply each rule in the order it was learned
        pattern = rf"(?<!\S){re.escape(a)} {re.escape(b)}(?!\S)"
        s = re.sub(pattern, a + b, " ".join(s)).split()
    return s

for w in ["low", "lowest", "lowly", "best"]:
    print(f"{w:7s} -> {encode(w)}  ({len(encode(w))} tokens)")
''')

K.code('bytes', r'''
# Why tokenizers start from bytes: every character in every language becomes 1 to 4 bytes in UTF-8
for text in ["cat", "café", "नमस्ते", "你好", "👋"]:
    b = text.encode("utf-8")
    print(f"{text!r:12} characters={len(text):2d} bytes={len(b):2d}  {list(b)[:8]}")
''')

K.code('estimate', r'''
# A rough token estimate for English text: about 4 characters per token (a rule of thumb, not exact)
text = "Generative AI models read text as tokens, small pieces that are often parts of words."
chars = len(text)
words = len(text.split())
print("characters:", chars, " words:", words)
print("estimate from characters (/4):", round(chars / 4))
print("estimate from words (x 4/3):", round(words * 4 / 3))
print("For exact counts use the provider's own tokenizer or token counting endpoint.")
''')

COUNT_API = '''import anthropic

client = anthropic.Anthropic()
count = client.messages.count_tokens(
    model="claude-opus-5-6",
    messages=[{"role": "user", "content": "How many tokens is this sentence?"}],
)
print(count.input_tokens)'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Tokens: the pieces a model reads', f'''
<h3>The parcel with the building bricks</h3>
<p>In a box of building bricks there are no finished houses and no single grains of plastic. There are bricks: long ones, short ones, a few special ones such as a window or a wheel. With them you can build anything. If there were only the smallest bricks, a house would need thousands, and it would take for ever. If there were a finished piece for each thing in the world, the box would have to be as large as a town.</p>
<p>With text it is the same. One could take it apart into single letters. Then every sentence would be endlessly long. One could take whole words. Then the list would have to have millions of entries, with every ending and every typing mistake, and on the next day somebody invents a new one. So one takes something in between: frequent pieces. These are called tokens.</p>
<h3>What this looks like</h3>
<p>A frequent word such as &ldquo;the&rdquo; is one piece. A rare one such as &ldquo;unbelievable&rdquo; is put together from three: &ldquo;un&rdquo;, &ldquo;believ&rdquo;, &ldquo;able&rdquo;. The space usually belongs to the piece in front of which it stands. So &ldquo;cat&rdquo; at the beginning of a text and &ldquo; cat&rdquo; in the middle are two different bricks.</p>
<p>The model never sees letters. It gets a list of numbers, such as 464, 3797, 3332. Each number is a brick in its catalogue. This one fact explains a lot of strange things, and we will come across several of them in this chapter.</p>
{wwh('A token is a piece of text, often part of a word, that the model treats as one symbol. A tokenizer turns text into a list of token ids and back again.',
     'Words are too many to list (new names, typos, languages), and letters are too small (texts become very long). Subword tokens balance the two.',
     'A tokenizer learns a vocabulary of frequent pieces from lots of text, for example with byte pair encoding, then splits any new text into those pieces.')}
{table(['Text', 'Possible tokens', 'Why'], [
    ['the cat', '“the”, “ cat”', 'Common words are one token, and the space is part of the token'],
    ['unbelievable', '“un”, “believ”, “able”', 'Rarer words are split into common pieces'],
    ['GPT-4o', '“G”, “PT”, “-”, “4”, “o”', 'Names and numbers often break into many pieces'],
    ['नमस्ते', 'several byte pieces', 'Languages less common in training data need more tokens']])}
<h3>Reading the four rows</h3>
<p>&ldquo;the cat&rdquo;: two pieces. This is how it should be.</p>
<p>&ldquo;unbelievable&rdquo;: three. The pieces are chosen in such a way that they also fit into other words: &ldquo;un&rdquo; also into &ldquo;unhappy&rdquo;, &ldquo;able&rdquo; also into &ldquo;washable&rdquo;.</p>
<p>&ldquo;GPT-4o&rdquo;: five pieces for six characters. Names, numbers and abbreviations are rare, so they fall apart into crumbs.</p>
<p>And a greeting in Hindi: many small pieces, although it is only one word. Why is this so? Because the catalogue was made from texts in which there was a great deal of English and only a little Hindi. We will come back to this, since it costs real money.</p>
{fx('Rule of thumb for English', '1 token &asymp; 4 characters &asymp; 0.75 words', 'Only an estimate. Code, numbers and other languages often need more tokens per character.', key=True)}
<h3>Three calculations for everyday use</h3>
<p>A page of a book has about 300 words. 300 ÷ 0.75 = 400 tokens.</p>
<p>A book with 250 pages: 250 × 400 = 100,000 tokens.</p>
<p>An e-mail with 1,200 characters: 1,200 ÷ 4 = 300 tokens.</p>
<p>Remember one of these, for example &ldquo;a page is 400&rdquo;. With it you can estimate everything else in your head: whether your document fits in, and roughly what it costs. It is only a rule of thumb, for English. For a program with many brackets or for another language calculate more generously.</p>
''', kw=['token', 'tokenizer', 'token id', 'subword', 'vocabulary', '4 characters per token', 'pricing per token'])

K.lesson('bpe', 'Byte pair encoding, step by step', f'''
<h3>How words grow together</h3>
<p>If you say &ldquo;good morning&rdquo; fast and often enough, it turns into one single sound. Two neighbours who are always seen together get a common name in the village, &ldquo;the Millers&rdquo;. Things that often occur next to each other grow together.</p>
<p>This is precisely how the bricks are found. The method is called byte pair encoding. It was invented in 1994 in order to make files smaller, and in 2016 somebody had the idea of using it for language models. It needs no grammar and no dictionary. It only counts neighbours.</p>
{viz('gabpe')}
<h3>Following the animation</h3>
<p>The text is &ldquo;low lower lowest newer newest new new low&rdquo;. Eight words. At the beginning each one is cut up into single letters. The small line _ shows where a word begins. That makes 34 pieces.</p>
<p>Which two neighbours occur most often? &ldquo;_l&rdquo; and &ldquo;o&rdquo;, four times. They are glued together to &ldquo;_lo&rdquo;, everywhere at the same time. 34 minus 4 is 30 pieces.</p>
<p>Count again. &ldquo;_lo&rdquo; and &ldquo;w&rdquo;, four times. Glued: &ldquo;_low&rdquo;. 26. Then &ldquo;_n&rdquo; and &ldquo;e&rdquo;, and &ldquo;_ne&rdquo; and &ldquo;w&rdquo;. 18 pieces. After six rounds there are 14 left.</p>
<p>&ldquo;low&rdquo; is now one piece. &ldquo;lowest&rdquo; is &ldquo;_lowe&rdquo;, &ldquo;s&rdquo;, &ldquo;t&rdquo;. Nobody has told the machine that &ldquo;low&rdquo; is a word. It has found it out, since it occurred often.</p>
<p>Type &ldquo;banana bandana&rdquo; into it. &ldquo;a&rdquo; and &ldquo;n&rdquo; win at once, four times. And set the merges to 1 and then to 10. Few merges: a small catalogue, but long texts. Many merges: a large catalogue, short texts. One has to choose something in between. GPT-2 stopped at about 50,000.</p>
{run('bpe_train')}
<h3>The same in a program</h3>
<p>It learns four gluings from another small text: &ldquo;_l&rdquo;+&ldquo;o&rdquo;, &ldquo;_lo&rdquo;+&ldquo;w&rdquo;, &ldquo;_low&rdquo;+&ldquo;e&rdquo;, &ldquo;s&rdquo;+&ldquo;t&rdquo;. Then it shows how the words look afterwards. &ldquo;low&rdquo; is one piece. &ldquo;lower&rdquo; is &ldquo;_lowe&rdquo; and &ldquo;r&rdquo;. &ldquo;newest&rdquo; consists of five pieces, since &ldquo;new&rdquo; occurred too seldom for a gluing of its own.</p>
<p>Look at &ldquo;_lowe&rdquo;. It is a strange piece. No human being would cut &ldquo;lower&rdquo; like this, but &ldquo;low&rdquo; and &ldquo;er&rdquo;. The machine knows nothing about meaning. It has only counted. In the real catalogues there are thousands of such odd pieces, and they do no harm.</p>
{steps('The BPE training loop', ['Split every word into single characters (or bytes), with a mark for the word start.',
       'Count every pair of neighbouring symbols, weighted by how often each word appears.',
       'Merge the most frequent pair into one new symbol everywhere.',
       'Write the merge rule down in order, and add the new symbol to the vocabulary.',
       'Repeat until the vocabulary reaches the target size, such as 50,000 or 100,000.'])}
<h3>Why the order matters</h3>
<p>The rules are written down in the order in which they were found. If you want to cut up a new text later, you must apply them in the same order. &ldquo;First _l and o, then _lo and w.&rdquo; If you began with the second one, there would be no &ldquo;_lo&rdquo; yet, and it would not find anything. It is like a recipe. First you beat the eggs, then you add the flour.</p>
<p>A second consequence: a model and its catalogue belong together for ever. The model has learned that piece number 3797 is &ldquo; cat&rdquo;. If you give it a different catalogue in which 3797 is &ldquo; tax&rdquo;, it talks nonsense. So never mix the tokenizer of one model with another model.</p>
''', kw=['byte pair encoding', 'BPE', 'merge rule', 'Sennrich 2016', 'Gage 1994', 'GPT-2 50,257', 'vocabulary size'])

K.lesson('encode', 'Encoding new text and the byte fallback', f'''
<h3>The guest with the unknown name</h3>
<p>At a wedding there are cards with the names on the tables. Then an uncle comes whom nobody expected. There is no card for him. A bad host says, &ldquo;You do not exist.&rdquo; A good host takes a pen and writes one, letter by letter.</p>
<p>Older systems were bad hosts. If a word was not in their list, they put a sign in its place that meant &ldquo;unknown&rdquo;. If you wrote about &ldquo;Xochitl&rdquo;, the model read &ldquo;about [unknown]&rdquo;, and the name was lost.</p>
<p>A tokenizer of today is a good host. If a word is not in the catalogue as a whole, it is put together from smaller pieces, if need be from single letters.</p>
{run('bpe_encode')}
<h3>Four words that it has partly never seen</h3>
<p>&ldquo;low&rdquo;: one piece. &ldquo;lowest&rdquo;: &ldquo;_low&rdquo; and &ldquo;est&rdquo;, two. &ldquo;lowly&rdquo; was in no training text. All the same it finds &ldquo;_low&rdquo; and adds &ldquo;l&rdquo; and &ldquo;y&rdquo;. &ldquo;best&rdquo; is new as well, but &ldquo;est&rdquo; is known from &ldquo;lowest&rdquo;. So &ldquo;_b&rdquo; and &ldquo;est&rdquo;.</p>
<p>This is the beauty of it. From the pieces of old words it can read new ones, and often the pieces even help with the meaning. &ldquo;-est&rdquo; at the end smells of &ldquo;most&rdquo;.</p>
<h3>And what if it is not even a letter</h3>
<p>There are more than 150,000 characters in the world: Chinese ones, Arabic ones, musical notes, little faces. They cannot all be in the catalogue. So one goes down one storey further, to the bytes.</p>
<p>A computer stores each character as one to four small numbers between 0 and 255. There are only 256 such numbers, and all of them are in the catalogue. So any text can always be written, whatever it is.</p>
{run('bytes')}
<h3>What the lines show</h3>
<p>&ldquo;cat&rdquo;: three characters, three bytes. In English each letter is one.</p>
<p>&ldquo;café&rdquo;: four characters, five bytes. The é needs two.</p>
<p>The greeting in Hindi: six characters, 18 bytes. Three for each.</p>
<p>&ldquo;hello&rdquo; in Chinese: two characters, six bytes.</p>
<p>The waving hand: one character, four bytes.</p>
<p>If the catalogue has no larger pieces for a language, then in the worst case each byte becomes a token of its own. The Hindi greeting may then cost up to 18, while &ldquo;hello&rdquo; in English is one.</p>
{note('Because the space is usually glued to the following word, “ cat” and “cat” are different tokens. That is why tiny changes in spacing can change model behaviour.', 'warn')}
<h3>What this means for people</h3>
<p>Imagine a taxi that measures by turns of the wheel, and for some passengers it has smaller wheels. The same distance, three times the price. In 2023 a group of researchers compared the same texts in many languages. For some languages many times as many tokens were needed as for English. Those who speak these languages pay more, wait longer, and less of their text fits in. It was nobody&rsquo;s evil intention. It is a consequence of what was in the training text. Newer catalogues are larger and have more pieces for other languages, and the gap is getting smaller, but it has not disappeared. If you build something for people who do not write English, then count tokens with real texts in their language and never with English ones.</p>
''', kw=['encode', 'decode', 'byte level BPE', 'UTF-8', 'unknown token', 'byte fallback', 'leading space'])

K.lesson('kinds', 'BPE, WordPiece, Unigram and SentencePiece', f'''
<h3>Three ways of packing a suitcase</h3>
<p>Three people are packing for the same journey. The first begins with an empty suitcase and adds whatever she uses most often. The second also adds, but asks each time, &ldquo;How much better does it get if this goes in as well?&rdquo; The third puts everything in and then takes out what he will miss least. In the end all three have a full suitcase, and it looks similar, but not the same.</p>
<p>These are the three families of tokenizers.</p>
{versus('Tokenizer families', ['', 'BPE', 'WordPiece', 'Unigram'], [
    ['How it grows', 'Merge the most frequent pair', 'Merge the pair that best raises likelihood', 'Start big, remove the least useful pieces'],
    ['Used by', 'GPT family, Llama, many open models', 'BERT and its relatives', 'T5 and others, through SentencePiece'],
    ['Splitting new text', 'Apply merges in order', 'Longest match first', 'Most likely split (Viterbi)']],
    'All three learn subword pieces from data. Byte level BPE is the most common choice for chat models today.')}
<h3>What is behind them</h3>
<p>BPE takes the most frequent pair. You know this one.</p>
<p>WordPiece takes the pair which improves the text the most. A pair of two very frequent letters may be frequent by pure chance. WordPiece looks at whether the two occur together more often than one would expect. The model BERT uses it.</p>
<p>Unigram goes backwards. It begins with a huge list and throws out what is needed least. When cutting it asks, &ldquo;Of all the ways of dividing up this word, which is the most likely one?&rdquo;</p>
<p>And SentencePiece is not a fourth way but a tool that can do BPE and Unigram. Its special feature is that it treats the space as an ordinary character. This is important for Japanese and Chinese, where there are no spaces between words. A method that begins with &ldquo;First cut at the spaces&rdquo; stands there helplessly.</p>
<h3>How large should the catalogue be</h3>
<p>BERT had about 30,000 pieces. GPT-2 had 50,257. Llama 3 has 128,256. They are growing.</p>
<p>Let us do the sum on why one does not simply take a million. For each piece the model needs a row of numbers. With 4,096 numbers per piece and 128,256 pieces that is</p>
<p>128,256 × 4,096 = about 525 million numbers</p>
<p>only for the catalogue. With a million pieces it would be 4 billion, and most of the pieces would occur so seldom that the model hardly learns anything about them. On the other hand each larger piece makes the texts shorter, and shorter texts are cheaper and quicker. So people weigh it up, and at the moment they arrive at something between 100,000 and 250,000.</p>
<h3>Must you know all this</h3>
<p>For using a model, no. You take the tokenizer that belongs to it. But you should recognise the names, since you will meet them in every description of a model. And if you ever train a model of your own for a special area, for example for chemical formulas or for an old language, then a catalogue of your own may be the most effective step of all.</p>
{see('nlp', 'tokenisation', 'Classic tokenisation in the NLP subject', 'Sentence splitting, word tokens and vocabularies with NLTK, the older word based view.')}
''', kw=['WordPiece', 'Unigram', 'SentencePiece', 'BERT', 'Llama 3 128,256', 'vocabulary size', 'Viterbi'])

K.lesson('cost', 'Why tokens matter: cost, limits and odd mistakes', f'''
<h3>The telegram</h3>
<p>A hundred years ago people sent telegrams, and one paid for each word. So people wrote, &ldquo;ARRIVE TUESDAY NOON STOP BRING UMBRELLA&rdquo;. Nobody wrote, &ldquo;I would be very pleased if you could possibly bring an umbrella with you.&rdquo;</p>
<p>With language models one pays by the token as well. For what you send, and for what comes back. What comes back is more expensive, normally about five times as much. The reason is easy to understand. The model can read your whole question in one go. The answer has to be made piece by piece, and for each piece the whole machine has to run once.</p>
{run('estimate')}
<h3>Estimating with a real text</h3>
<p>85 characters, 15 words. By characters: 85 ÷ 4 = 21. By words: 15 × 4 ÷ 3 = 20. The two agree closely. The true value is probably somewhere near this. For a plan it is good enough. For a bill it is not.</p>
{fx('Cost of one request', 'cost = input tokens &times; input price + output tokens &times; output price', 'Prices are quoted per million tokens, so divide by 1,000,000. Output tokens usually cost several times more than input tokens.', key=True)}
<h3>What does one question cost</h3>
<p>Assume a price of 4 dollars per million tokens for reading and 20 for writing. You send 3,000 tokens and get 500 back.</p>
<p>Reading: 3,000 × 4 ÷ 1,000,000 = 0.012 Writing: 500 × 20 ÷ 1,000,000 = 0.010 Together: 0.022, so about two cents</p>
<p>This is nothing. But with 100,000 questions per day it is 2,200 dollars, every day. And now look at what the 3,000 consist of. Perhaps there are 1,000 tokens of instructions in them that nobody needs any more. If you throw these out, you save 400 per day. People who look after such systems spend a lot of time shortening telegrams.</p>
{api('count_tokens.py', COUNT_API, {4: 'The token counting endpoint returns the exact count for this model without generating an answer.', 6: 'Send exactly the messages you plan to send for real.', 8: 'input_tokens is the number you will be billed for as input.'})}
<h3>Counting precisely</h3>
<p>If you need the exact number, ask the provider. There is a separate address that only counts and does not answer. You send precisely what you would send in earnest. Do not take a counting program from another company. Each family of models has its own catalogue, and the same text can be 100 pieces with one and 130 with another.</p>
<h3>The word with the three r</h3>
<p>For a long time people made fun of the fact that clever models said &ldquo;strawberry&rdquo; had two r. Now you know why. The model does not see s-t-r-a-w. It sees perhaps two or three bricks, &ldquo;str&rdquo;, &ldquo;aw&rdquo;, &ldquo;berry&rdquo;, as numbers. How many r are in brick 19772? It would have to have learned this from somewhere. It is as if somebody asked you how many strokes the pen makes in the word &ldquo;house&rdquo;. You know the word well, but you have never counted that.</p>
<p>Newer models often get it right, since they spell the word out first and thus make single letters out of it. But the same trap is there with rhymes, with crossword puzzles, with &ldquo;write exactly 100 letters&rdquo;, and with long numbers. If you need something like this precisely, let a small program count and not the model.</p>
{note('Never estimate tokens with another provider’s tokenizer. Each model family has its own vocabulary, and even a new model from the same provider can count differently.', 'warn')}
''', kw=['token pricing', 'input tokens', 'output tokens', 'context window', 'count_tokens', 'strawberry problem', 'tokenizer unfairness', 'Petrov 2023'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Models chop text into small pieces called tokens. Common words are one piece, rare words are several. You pay per piece.</p>',
    '<p>Byte level BPE learns merge rules from data. Encoding applies the rules in order. Vocabulary sizes range from about 30,000 to over 100,000.</p>',
    '<p>Count tokens with the provider endpoint, budget the context window (prompt plus documents plus history plus answer), and track input and output tokens per request for cost.</p>',
    '<p>Tokenization affects arithmetic, spelling tasks and fairness across languages. Research explores byte level and tokenizer free models and better multilingual vocabularies.</p>')}
{grow('Explain tokens and estimate counts.', 'Train and apply a BPE tokenizer.', 'Plan budgets and study tokenizer effects on quality.')}
<h3>A second example: the stamp drawer of the printer Mrs Vidal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mrs Vidal has a small printing shop with a hand press, the kind for wedding cards. In the past there was a drawer with single metal letters. For &ldquo;Congratulations&rdquo; she picked out 15 letters, one after another, upside down. For a card with four lines she needed a quarter of an hour.</p>
<p>One winter she counts what she has set in the year. &ldquo;th&rdquo; 3,000 times. &ldquo;ing&rdquo; 1,400 times. &ldquo;wedding&rdquo; 600. So she has a few pieces cast on which there are several letters. First &ldquo;th&rdquo;. Then, since &ldquo;the&rdquo; was still frequent, &ldquo;the&rdquo;. Then &ldquo;ing&rdquo;. Then &ldquo;wedd&rdquo; and &ldquo;ing&rdquo; next to each other so often that she has a whole &ldquo;wedding&rdquo; made.</p>
<p>After three years there are 400 pieces in the drawer. The card takes four minutes. Her apprentice Jonas wants more. &ldquo;Why not a piece for each word?&rdquo; She opens the drawer. &ldquo;How many do you find in a minute? With 400 I find each of them blind. With 40,000 we would be running around in the cellar.&rdquo; And who would need the piece &ldquo;rhubarb&rdquo; twice in their life? So &ldquo;rhubarb&rdquo; is still set with &ldquo;rh&rdquo;, &ldquo;u&rdquo;, &ldquo;b&rdquo;, &ldquo;ar&rdquo;, &ldquo;b&rdquo;.</p>
<p>Then a couple comes with the family name Szczepanowski. Jonas looks at the drawer and goes pale. &ldquo;We do not have this.&rdquo; &ldquo;We have letters,&rdquo; says Mrs Vidal. It takes 13 of them. It works. It only takes longer.</p>
<p>In the spring a family orders invitations in Hungarian. All the pretty pieces are of no use. There is no &ldquo;the&rdquo; and no &ldquo;ing&rdquo;. Nearly everything has to be set letter by letter. The card takes 20 minutes. Mrs Vidal charges by the piece, as always, and the bill is three times as high. The grandmother of the family looks at it for a long time. &ldquo;It is just as many words as with the neighbours,&rdquo; she says. Mrs Vidal has to agree with her. She thinks about it for a night. Then she has 50 Hungarian pieces cast, &ldquo;sz&rdquo;, &ldquo;gy&rdquo;, &ldquo;ek&rdquo;, &ldquo;meg&rdquo;. The next order costs only a little more than an English one.</p>
<p>One day a teacher visits the shop with her class. A boy asks, &ldquo;How many letters e are there in this card?&rdquo; Jonas has just set it. He knows every piece of it. He opens his mouth, and nothing comes out. He took &ldquo;wedding&rdquo;, he took &ldquo;the&rdquo;, he took &ldquo;er&rdquo;. He has never counted the e. &ldquo;Wait,&rdquo; he says, takes a pencil, and writes the text out letter by letter on a sheet. &ldquo;Eleven.&rdquo; The boy is delighted that the printer has to count just like him.</p>
<p>When Mrs Vidal sells the shop, the buyer wants to have the drawer but would rather bring his own apprentice along. She warns him. &ldquo;The drawer and the hands belong together. Jonas reaches to the left at the back and knows that it is &rsquo;ing&rsquo;. Your apprentice will find &rsquo;sch&rsquo; there.&rdquo; He does not believe it. The first card he prints begins with &ldquo;Schank you&rdquo;.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A token is a word.&rdquo; It is a convenient lie, and it goes well for a while. Then you calculate the price for a customer in Thailand, and it is wrong by a factor of three. Or you cut a text after 1,000 &ldquo;words&rdquo; in order to fit it in, and it does not fit. Or you wonder why a table full of numbers eats up more than a novel. For a rough idea take three quarters of a word. For everything that involves money or a limit, count properly.</p>
''', kw=['beginner', 'expert', 'tokenizer free', 'byte level models'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down a sentence from your everyday life with ten words, in which there is one name, one number and one rare word. Draw lines where you would expect the pieces to be. Then look it up in one of the free tokenizer pages on the internet. Where were you wrong? It is nearly always the name.</p>
<p>Then take the same sentence in a second language that you or somebody in your family can speak. Compare the numbers. If there is a big difference, calculate what a month with 10,000 such messages would cost in each.</p>
{recap([
    '<b>Tokens</b> are subword pieces. English: about 4 characters or 0.75 words per token.',
    '<b>BPE</b>: start from bytes, merge the most frequent neighbour pair, repeat. Keep merge rules in order.',
    '<b>Encoding</b> applies the merges in order. Byte level means no unknown tokens, ever.',
    '<b>Families</b>: BPE (GPT, Llama), WordPiece (BERT), Unigram through SentencePiece. Vocab 30k to 128k+.',
    '<b>Why it matters</b>: price per token, context window in tokens, spelling and counting mistakes, language unfairness.',
    '<b>Count exactly</b> with the provider’s tokenizer or count_tokens endpoint.'],
    'Foundations 1.3: embeddings, the vectors that carry meaning.')}
{files('Two tasks: count neighbour pairs and apply merge rules to a word.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a token?', ['Always one whole word', 'A small piece of text the model treats as one symbol', 'A password for the API', 'One letter'], 1, 'Pieces.', 'Often part of a word, sometimes a whole word or a symbol.')
K.quiz('e', 'Roughly how many English characters is one token?', ['1', '4', '20', '100'], 1, 'Rule of thumb.', 'About 4 characters, or 0.75 words.')
K.quiz('e', 'Which costs more per token with most providers?', ['Input tokens', 'Output tokens', 'They are always equal', 'Neither is charged'], 1, 'Writing is harder.', 'Output tokens are priced several times higher.')
K.quiz('e', 'In BPE training, what gets merged at each step?', ['The rarest pair', 'The most frequent pair of neighbours', 'Two random letters', 'Whole sentences'], 1, 'Frequency.', 'The top pair becomes one new token.')
K.quiz('m', 'Why do modern tokenizers start from bytes?', ['Bytes are faster to type', 'Any text in any language can always be written, so no unknown tokens', 'It makes the vocabulary smaller than 10', 'Bytes cost less'], 1, 'UTF-8.', 'Every character is 1 to 4 bytes.')
K.quiz('m', 'Which model family is known for WordPiece?', ['GPT-2', 'BERT', 'Llama 3', 'Stable Diffusion'], 1, 'Google, 2018.', 'BERT uses WordPiece with about 30,000 pieces.')
K.quiz('m', 'Why did models miscount the r’s in “strawberry”?', ['They cannot count', 'They see tokens, not individual letters', 'The word is too long', 'r is a rare letter'], 1, 'The letters are hidden inside tokens.', 'Spelling tasks fight the tokenizer.')
K.quiz('m', 'What does the context window count?', ['Only the answer', 'Prompt, documents, history and answer, in tokens', 'Characters of the question only', 'The number of API calls'], 1, 'Everything the model sees and writes.', 'All of it must fit, measured in tokens.')
K.quiz('h', 'How does a BPE tokenizer split a new word?', ['It looks it up in a dictionary', 'It applies the learned merge rules in the order they were learned', 'It picks random pieces', 'It always uses single letters'], 1, 'Order matters.', 'Merges are applied in training order.')
K.quiz('h', 'What did Petrov and colleagues (2023) find?', ['All languages need the same number of tokens', 'Some languages need many more tokens for the same text, so cost and context differ', 'Tokenizers are not needed', 'Emojis are free'], 1, 'Unfairness.', 'Users of under represented languages pay more and fit less.')
K.quiz('x', 'A larger vocabulary has which trade off?', ['Fewer tokens per text but a bigger embedding table and output layer', 'More tokens per text and a smaller model', 'No effect', 'It removes the need for training'], 0, 'Two sides.', 'Each vocabulary entry needs its own embedding row and output weight.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A 2,000 character English document. Estimate the tokens with 4 characters per token.', '500', 'Divide by 4.', ['Rule of thumb: 1 token per 4 characters.', '2,000 / 4.', eq('500 tokens')], check=500)
K.calc('e', 'A reply has 300 words. Estimate tokens with 0.75 words per token.', '400', 'Words divided by 0.75.', ['tokens = words / 0.75.', '300 / 0.75.', eq('400 tokens')], check=400)
K.calc('m', 'Input price 4 dollars per million tokens, output 20 dollars per million. A request uses 3,000 input and 500 output tokens. Cost in dollars?', '0.022', 'Two parts.', ['Input: 3,000 &times; 4 / 1,000,000 = 0.012.', 'Output: 500 &times; 20 / 1,000,000 = 0.010.', eq('0.012 + 0.010 = 0.022 dollars')], check=round(3000 * 4 / 1e6 + 500 * 20 / 1e6, 4))
K.calc('m', 'The same request runs 10,000 times a day. Daily cost in dollars?', '220', 'Multiply.', ['One request costs 0.022 dollars.', '0.022 &times; 10,000.', eq('220 dollars per day')], check=round(0.022 * 10000, 2))
K.calc('m', 'Words with counts: low 2, lower 1. Split as _l o w and _l o w e r. How many times does the pair (_l, o) appear?', '3', 'Weight by word counts.', ['low has the pair once and appears 2 times: 2.', 'lower has it once and appears 1 time: 1.', eq('2 + 1 = 3')], check=3)
K.calc('h', 'A context window holds 200,000 tokens. The system prompt is 2,000, documents 150,000, history 30,000. How many tokens are left for the answer?', '18000', 'Subtract everything.', ['Used: 2,000 + 150,000 + 30,000 = 182,000.', '200,000 &minus; 182,000.', eq('18,000 tokens')], check=18000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pair_counts', 'e', 'Count neighbour pairs',
         '<p>Write <code>pair_counts(seqs)</code>. seqs is a dict that maps a tuple of symbols to how many times that word appears. Return a dict that maps each pair of neighbouring symbols, written as the string <code>a + " " + b</code>, to its total weighted count.</p>',
         '''
def pair_counts(seqs):
    # your code here
    pass
''', [('pair_counts({("l", "o", "w"): 2, ("l", "o"): 1})', {'l o': 3, 'o w': 2}), ('pair_counts({("a",): 5})', {}), ('pair_counts({})', {})],
         '''
def pair_counts(seqs):
    out = {}
    for s, n in seqs.items():
        for a, b in zip(s, s[1:]):
            key = a + " " + b
            out[key] = out.get(key, 0) + n
    return out
''', 'Loop over neighbours with zip(s, s[1:]) and add the word count.', '<p>This is the counting half of BPE training. The other half merges the winner.</p>')
K.assign('apply_merges', 'm', 'Apply merge rules',
         '<p>Write <code>apply_merges(symbols, merges)</code>. symbols is a list of strings, merges a list of (a, b) pairs in learned order. For each rule in order, replace every neighbouring a, b (left to right, no overlaps) with a + b. Return the final list.</p>',
         '''
def apply_merges(symbols, merges):
    # your code here
    pass
''', [('apply_merges(["l", "o", "w"], [("l", "o"), ("lo", "w")])', ['low']), ('apply_merges(["a", "a", "a"], [("a", "a")])', ['aa', 'a']), ('apply_merges(["x", "y"], [])', ['x', 'y'])],
         '''
def apply_merges(symbols, merges):
    s = list(symbols)
    for a, b in merges:
        out, i = [], 0
        while i < len(s):
            if i + 1 < len(s) and s[i] == a and s[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(s[i])
                i += 1
        s = out
    return s
''', 'Walk with an index, and skip two places after a merge.', '<p>This is exactly how a BPE tokenizer encodes new text.</p>')

K.must('Tokens', 'Subword pieces with ids. English: about 4 characters or 0.75 words per token. Spaces are usually glued to the next word.')
K.must('BPE', 'Start from bytes. Count neighbour pairs, merge the most frequent, record the rule, repeat to the target vocabulary size. Encode by applying rules in order.')
K.must('Families', 'BPE (GPT-2 50,257, Llama 3 128,256), WordPiece (BERT about 30,000), Unigram through SentencePiece. Bigger vocab: fewer tokens, bigger embedding table.')
K.must('Why it matters', 'Pricing per input and output token, context windows in tokens, letter counting mistakes, more tokens for under represented languages.')
K.must('Count exactly', 'Use the provider tokenizer or count_tokens endpoint. Never use another model family’s tokenizer.')

T = K.topic(
    slug='ga-tokens', topic='ga-tokens', step=(1, 'What a language model is', 'ga-f1', 'What generative AI is, the tokens a model reads and the vectors that carry meaning.', 'How LLMs work'),
    title='Tokens and tokenizers: how text becomes pieces', short='Tokens and tokenizers', badge='1.2', minutes=55,
    lead='What tokens are and why they matter, byte pair encoding trained step by step on your own text, encoding new words, byte fallback, WordPiece and Unigram, and how tokens drive cost, context windows and odd mistakes.',
    desc='token, tokenizer, subword, byte pair encoding, BPE, merge rules, byte level, UTF-8, WordPiece, Unigram, SentencePiece, vocabulary size, GPT-2, BERT, Llama 3, token pricing, context window, count_tokens, strawberry, tokenizer unfairness',
    summary='Tokens, BPE training and encoding, byte fallback, tokenizer families, and token counts for cost and context.',
    keywords=['token', 'tokenizer', 'BPE', 'WordPiece', 'SentencePiece', 'count tokens'],
    recap='<p>Models read tokens learned by BPE from bytes. Tokens set the price, fill the context window and explain some odd mistakes. Count them with the provider’s own tools.</p>',
    added='2026-12-02')
