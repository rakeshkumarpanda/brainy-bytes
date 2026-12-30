# NLP section, chapter 4.1: machine translation with sequence-to-sequence models. Source: FoVL lecture 3 slides 77 to
# 85, 109 to 111 (machine translation, NMT with an encoder RNN and a decoder RNN on "il a m' entarte" and "he hit me with a
# pie", test time argmax feeding, seq2seq for summarisation, dialogue, parsing and code, the conditional language model,
# training on a parallel corpus, the multi-layer encoder and decoder of Sutskever et al. 2014 and Luong et al. 2015, the
# bottleneck problem, the six low-resource NMT approaches and the Spanish to French parameter question).
from cvkit import Kit, fx, fxs, frac, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('condlm', r'''
# A conditional language model scores a translation word by word
import math
x = "il a m' entarte"
y = ["he", "hit", "me", "with", "a", "pie", "<END>"]
p = [0.62, 0.48, 0.81, 0.55, 0.70, 0.44, 0.90]      # P(y_t | y_<t, x) from the decoder
logp = sum(math.log(v) for v in p)
print("P(y | x) =", round(math.exp(logp), 5))
print("log P(y | x) =", round(logp, 4))
print("training loss J = -(1/T) sum log P =", round(-logp / len(p), 4))
''')

K.code('greedy', r'''
# Test time: feed the argmax word back in (greedy decoding) with a toy next word table
table = {
    "<START>": {"he": 0.6, "it": 0.3, "she": 0.1},
    "he": {"hit": 0.5, "struck": 0.4, "is": 0.1},
    "hit": {"me": 0.8, "him": 0.2},
    "me": {"with": 0.7, "<END>": 0.3},
    "with": {"a": 0.9, "the": 0.1},
    "a": {"pie": 0.6, "cake": 0.4},
    "pie": {"<END>": 1.0},
}
word, out, prob = "<START>", [], 1.0
while word != "<END>" and len(out) < 10:
    nxt = max(table[word], key=table[word].get)
    prob *= table[word][nxt]
    out.append(nxt)
    word = nxt
print(" ".join(out), " probability", round(prob, 4))
''')

K.code('count', r'''
# The Spanish to French question with one stated set of assumptions (no biases)
Vs, Vt, E, He, Hd = 35000, 45000, 256, 128, 256
parts = {
    "source embeddings Vs x E": Vs * E,
    "target embeddings Vt x E": Vt * E,
    "encoder RNN: E x He + He x He": E * He + He * He,
    "bridge from encoder to decoder state: He x Hd": He * Hd,
    "decoder RNN: E x Hd + Hd x Hd": E * Hd + Hd * Hd,
    "attention projection: Hd x He": Hd * He,
    "output on [s_t, context]: (Hd + He) x Vt": (Hd + He) * Vt,
}
for k, v in parts.items():
    print(k.ljust(48), format(v, ","))
print("total".ljust(48), format(sum(parts.values()), ","))
''')

K.lesson('mt', 'Neural machine translation', f'''
<h3>The interpreter with closed eyes</h3>
<p>At a wedding an uncle from Quebec gives a speech. Next to the bride&rsquo;s grandmother there is an interpreter. She doesn&rsquo;t translate word by word. She closes her eyes, listens to a whole sentence, nods and then says it in English. In between there is a moment in which the sentence is neither French nor English. It is only in her head.</p>
<p>This is exactly how a machine was built in 2014. A first network with a notebook reads the French sentence from beginning to end. It doesn&rsquo;t say anything. What is in its notebook at the end is the sentence in the head. A second network gets this notebook and begins to write. In English, word by word, until it is finished.</p>
<p>The first is called the encoder, the second the decoder, and the whole thing sequence to sequence, seq2seq for short. Sequence in, sequence out. The lovely thing about it is that the two may have different lengths. &ldquo;Il a m’ entarté&rdquo; is four pieces. &ldquo;He hit me with a pie&rdquo; is six.</p>
{table(['Part', 'What it does'], [['Encoder RNN', 'reads the source sentence "il a m’ entarté" and produces an encoding of it'], ['Encoding', 'the last encoder state, used as the initial hidden state of the decoder'], ['Decoder RNN', 'a language model that writes the target "he hit me with a pie", conditioned on the encoding'], ['At test time', 'each decoder output (the argmax word) is fed back in as the next input until &lt;END&gt;']])}
<p>Before that there was a completely different kind of machine translation. It had large tables with pairs of phrases, rules for the order, a language model for the smoothness, and many people who had been working on it for years. At Google about half a million lines of code were replaced by a few hundred in 2016.</p>
{viz('seq2seq')}
<p>Press Play and follow the orange. At first only the left side works. Then everything is handed over in one single point. And then the right side writes, and each word that it has written goes back in at the bottom as the next input. So it hears itself speak. Leave the tick for attention empty for the moment.</p>
{code('greedy')}
<p>A toy for the second half. After each word there is a small table with what could come next. The program always takes the largest. &ldquo;He&rdquo; 0.6, &ldquo;hit&rdquo; 0.5, &ldquo;me&rdquo; 0.8, and so on, until the sign for the end comes. Without this sign it would go on for ever. The chance of the whole sentence is 0.09. That sounds like little. But for a sentence of seven pieces it is a lot, because everything is multiplied.</p>
{fxs(fx('Encoder', 'h<sub>i</sub><sup>enc</sup> = RNN<sub>enc</sub>(h<sub>i−1</sub><sup>enc</sup>, x<sub>i</sub>), &nbsp; i = 1 ... n', 'Reads the source word by word.'),
     fx('Decoder', 's<sub>t</sub> = RNN<sub>dec</sub>(s<sub>t−1</sub>, y<sub>t−1</sub>), &nbsp; s<sub>0</sub> = h<sub>n</sub><sup>enc</sup>', 'Starts from the encoding and reads its own previous output.', key=True),
     fx('Output', 'P(y<sub>t</sub> | y<sub>&lt;t</sub>, x) = softmax(W<sub>o</sub> s<sub>t</sub>)', 'A distribution over the target vocabulary.'))}
<p>The three lines are old friends. The first is the network from chapter 3.1, only that nobody asks it anything. The second is the same once more, but it doesn&rsquo;t begin with an empty notebook. It begins with the full one from the first. That is the handover. The third is the softmax for the next word.</p>
{scene('translating a hotel review', '<p>A travel site shows a French review to an English reader. The encoder reads "le petit déjeuner était excellent", the decoder starts from its final state and writes "the", then "breakfast", then "was", then "excellent", then &lt;END&gt;. Every word choice depends both on the French sentence and on the English words already written.</p>')}
<p>Look at how the English word &ldquo;breakfast&rdquo; depends on two things. On the French sentence, because it says &ldquo;petit déjeuner&rdquo; in there. And on the English that is already on the page, because after &ldquo;the&rdquo; a noun fits. If either of these is missing, it goes wrong. Without the French you get smooth nonsense. Without the English you get a list of words.</p>
''', kw=['machine translation', 'NMT', 'seq2seq', 'encoder', 'decoder'])

K.lesson('conditional', 'A conditional language model', f'''
<h3>The storyteller with a photograph</h3>
<p>A storyteller can tell you a story that nobody has asked for. Each sentence fits the one before. That is a language model. Now you put a photograph on the table and say: &ldquo;Tell me what is happening there.&rdquo; They are still telling a story, and each sentence still has to fit the one before. But now everything also has to go with the photograph.</p>
<p>This is called a conditional language model. In the exam you should be able to explain both words. Language model, because it guesses the next word from the previous ones. Conditional, because with each word it also looks at the source sentence.</p>
{fxs(fx('NMT probability', 'P(y | x) = ∏<sub>t=1</sub><sup>T</sup> P(y<sub>t</sub> | y<sub>1</sub>, ..., y<sub>t−1</sub>, x)', 'Each factor conditions on the target words so far and on the entire source sentence.', key=True),
     fx('Training loss', 'J = ' + frac('1', 'T') + ' ∑<sub>t=1</sub><sup>T</sup> −log P(y<sub>t</sub><sup>gold</sup> | y<sub>&lt;t</sub><sup>gold</sup>, x)', 'Teacher forcing: the decoder reads the gold previous word.', key=True))}
<p>Compare the first line with the one in chapter 3.1. The only difference is the small x behind the bar. It is there in every single factor. The second line is the training. As before, the minus logarithm of the chance of the right word, averaged. And as before with the dictation in which somebody says the right word after each guess.</p>
{code('condlm')}
<p>Seven pieces with their chances. The product is 0.037. If you add up the logarithms, you get −3.30, and divided by seven the cost is 0.47. In practice people always add up logarithms and never multiply. With a long sentence the product would become so small that the computer would make a 0 of it.</p>
{steps('Score a three word translation', [
    'The decoder gives the gold words probabilities 0.5, 0.4 and 0.9.',
    eq('P(y | x) = 0.5 × 0.4 × 0.9 = 0.18'),
    'Losses: −ln 0.5 = 0.6931, −ln 0.4 = 0.9163, −ln 0.9 = 0.1054.',
    eq('J = (0.6931 + 0.9163 + 0.1054) ÷ 3 = 0.5716')])}
<p>Three numbers for you to work through. 0.5, 0.4 and 0.9. The product 0.18. The costs 0.69, 0.92 and 0.11. The middle one hurts the most, because that is where the model was least sure. The average is 0.57.</p>
<h3>What it learns from</h3>
<p>It needs pairs. A sentence and its translation, a million times. Where do you get those? From places that have to say everything in two languages by law: the European Parliament, the Canadian one, the United Nations. From film subtitles. From books. That is why machines used to translate parliamentary speeches so beautifully and were helpless with a joke.</p>
<p>The mistake is noticed on the right side, at the English word. From there the message runs back, through the decoder, through the handover and all the way to the first French word. Nobody tells the encoder what it is supposed to write in its notebook. It finds out what is helpful for the other. This is called end to end.</p>
{note('In the exam, name both parts: "language model" because it predicts the next target word, "conditional" because it conditions on the whole source x.', 'exam')}
''', kw=['conditional language model', 'P(y | x)', 'parallel corpus', 'teacher forcing', 'stacked RNNs'])

K.lesson('uses', 'Seq2seq is versatile', f'''
<h3>The same machine for quite different jobs</h3>
<p>A coffee mill can also grind pepper. It doesn&rsquo;t know what coffee is. Something coarse goes in, something fine comes out.</p>
<p>Seq2seq doesn&rsquo;t know what a translation is either. Something in a row goes in, something in a row comes out. As soon as you can write down your problem like this, you can use it.</p>
{table(['Task', 'Input sequence', 'Output sequence'], [['Summarisation', 'long text', 'short text'], ['Dialogue', 'previous utterances', 'next utterance'], ['Parsing', 'input text', 'the parse written as a sequence'], ['Code generation', 'natural language', 'Python code'], ['Speech recognition', 'audio frames', 'words'], ['Transliteration', 'Hindi in Devanagari letters', 'the same words in Latin letters']])}
<p>A long text into a short one: summarising. What you said into what I answer: a conversation. A description into a program. Sound into letters. The last line is about people who write Hindi with Latin letters on their phone.</p>
{steps('Parsing as a sequence', [
    'Input: "John has a dog".',
    'A tree can be written with brackets: (S (NP John) (VP has (NP a dog))).',
    'Treat every bracket and label as a token.',
    eq('The decoder writes the tree token by token, so a seq2seq model can parse')])}
<p>The third line of the table is the most surprising. A tree isn&rsquo;t a row, is it? But in chapter 5.5 of the first section you wrote a tree with brackets. That is a row. So the machine can write trees, one bracket after another. It doesn&rsquo;t know that it is drawing a tree. And it has to make sure by itself that every bracket is closed again, nobody helps it with that.</p>
<p>This trick, writing something as a row of signs, is the reason why the large models of today can do so much. A table, a chess game, a piece of music, a program: everything can be written in a row.</p>
{note('Encoder and decoder do not need to be RNNs. The encoder can be a CNN over an image (image captioning) and both can be transformers.', 'tip')}
<p>The two halves don&rsquo;t have to be made of the same stuff. If you put a network for pictures on the left, you have a machine that writes a caption under a photo. The decoder doesn&rsquo;t care where the notebook comes from.</p>
''', kw=['encoder-decoder', 'summarisation', 'dialogue', 'parsing', 'code generation'])

K.lesson('bottleneck', 'The bottleneck problem', f'''
<h3>A whole suitcase in a jacket pocket</h3>
<p>Back to the interpreter at the wedding. &ldquo;I love my niece.&rdquo; She nods and says it. &ldquo;When she was four, she sat in the garden with a hat that belonged to her grandfather, and because it was raining, the feathers, of which there had been three, two blue and one red, stuck to&rdquo; ... now she opens her eyes. She can&rsquo;t remember that. Nobody can.</p>
<p>The machine has the same problem, only it doesn&rsquo;t open its eyes. Everything that the encoder has read must fit into one row of numbers. If the sentence has five words, that is enough. If it has fifty, the row is still the same length.</p>
{viz('seq2seq', attn=False, src='the protests escalated over the weekend after the police arrived in the old city centre', tgt='die Proteste waren am Wochenende eskaliert')}
<p>There is a long sentence here. The left side reads and reads, and in the end there is one single orange point. Everything on the right has to come out of it. This place is called the bottleneck.</p>
{steps('How tight is the bottleneck?', [
    'A 50 word sentence with 256-dimensional embeddings holds 50 × 256 = 12,800 input numbers.',
    'The encoder must summarise them in a hidden state of 256 numbers.',
    eq('256 ÷ 12,800 = 2 percent of the input size for the whole sentence'),
    'The same 256 numbers must also hold the first word for as long as the decoder needs it.'])}
<p>Two percent. Of course a lot can be left out. Not every number in the input is equally important. But the machine has to decide what to leave out before it knows what will be needed later. As when you pack for a journey and don&rsquo;t know where you are going.</p>
<p>And there is something else. While the decoder is writing, it uses the same notebook for its own notes. What had been in there about the French sentence is overwritten bit by bit. The later the word, the less there is left.</p>
<p>One of the first remedies was rather funny. The French sentence was fed in backwards. That way the first French word was the last to go in, and it was still fresh when the first English word was needed. The beginning got better, and if the beginning is right, the rest often follows. Nobody would have thought of that who was thinking about language. It comes from thinking about the way.</p>
{deep('quality against sentence length', '<p>Cho et al. (2014) and Bahdanau et al. (2015) plotted BLEU against sentence length. The plain encoder-decoder was competitive up to about 20 words and then fell steadily, while the attention model stayed nearly flat up to 50 to 60 words. That plot is the clearest evidence for the bottleneck.</p>')}
<p>The curve described in the box convinced everybody. Up to about twenty words, all fine. Then it goes downhill, steadily. The new version stayed at the top. What was new about it was a very simple thought: why does the interpreter have to close her eyes? She could have the text lying in front of her and look at it with each word. This is attention, and it gets the next chapter.</p>
''', kw=['bottleneck', 'information loss', 'long sentences', 'reversing the source'])

K.lesson('params', 'Low-resource NMT and the parameter question', f'''
<h3>Seven thousand languages and only a few with a lot of paper</h3>
<p>For English and French there are millions of pairs of sentences. For most of the world&rsquo;s 7,000 languages there isn&rsquo;t even a newspaper. What do you do for them?</p>
{table(['Approach', 'Idea'], [['Transfer learning', 'train on a high-resource pair first, then fine-tune on the low-resource data'], ['Multilingual NMT', 'one model for many languages, low-resource languages share representations'], ['Back translation', 'translate monolingual target text back into the source to make synthetic parallel data'], ['Data augmentation', 'paraphrasing, noise injection, word replacement'], ['Pivot translation', 'A to English to B when direct A to B data is scarce'], ['Unsupervised NMT', 'only monolingual data, no parallel corpus at all']])}
<p>Take the six ideas as advice for somebody who is learning a rare language. First learn a related one that has good textbooks. That is transfer. Learn several at the same time, they help each other. That is multilingual. Take texts by people who write in this language, translate them into yours as well as you can, and then practise with the pairs in the other direction. That is back translation, and it works astonishingly well, because the side that you want to learn to write was written by real people. The mistakes are only on the input side. Vary your sentences. Go via a third language that both know. And the last one: listen to two radio stations until you notice that the patterns are alike. You know this from the two maps in chapter 2.5.</p>
<h3>The big count</h3>
<p>Now an exercise that takes up a whole page. From Spanish to French, with a vocabulary of 35,000 and 45,000 words. How many knobs?</p>
{table(['Component', 'Shape', 'Count'], [['Source embeddings', '35,000 × 256', '8,960,000'], ['Target embeddings', '45,000 × 256', '11,520,000'], ['Encoder RNN', '256 × 128 + 128 × 128', '49,152'], ['Bridge, encoder to decoder state', '128 × 256', '32,768'], ['Decoder RNN', '256 × 256 + 256 × 256', '131,072'], ['Attention projection (sizes differ)', '256 × 128', '32,768'], ['Output on [s<sub>t</sub>, c<sub>t</sub>]', '384 × 45,000', '17,280,000'], ['Total', '', '38,005,760']])}
<p>Take it slowly, connection by connection, as with the electrician. A table of addresses for the Spanish. One for the French. The encoder: word to notebook, notebook to notebook. The decoder likewise. The two notebooks have different sizes, 128 and 256, so you need an adapter for the handover and another one for attention. And at the end the table that turns the result into one of 45,000 words.</p>
{viz('paramcount', model='seq2seq', V=35000, V2=45000, E=256, H=128, H2=256)}
<p>The animation shows the same list. Halve the French vocabulary and look at what happens to the total. Then double the size of the encoder. You will be surprised at which of the two makes the bigger difference.</p>
{code('count')}
{note('Most of the parameters sit in the embeddings and the output layer, about 37.8 million of 38 million. The RNNs themselves are tiny. Variants change the total: concatenating the context to the decoder input adds 128 × 256 = 32,768, and a decoder with the same size as the encoder needs no bridge or projection.', 'exam')}
<p>Of 38 million, all but about a quarter of a million are in the addresses and in the last table. What actually thinks, the two networks with the notebook, is tiny. As with a library in which one single librarian works. Because of this people later began to cut the words into pieces, so that the vocabulary becomes smaller.</p>
<p>And notice that the task doesn&rsquo;t have one single right answer. Is there an adapter for the handover or not? What does the last table read? Write down what you are assuming. Then your number is right for your assumptions, and everybody can check it.</p>
{ladder(
    '<p>A translation model reads the whole sentence in one language, then writes it word by word in the other, each time looking at what it already wrote.</p>',
    '<p>Seq2seq models P(y | x) as a product of next word probabilities. It is trained on parallel sentences with teacher forcing and the average cross-entropy, and decodes by feeding outputs back in.</p>',
    '<p>The single context vector is a bottleneck. Parameter counts are dominated by |V| × d matrices, which is why subword vocabularies (BPE) and tying input and output embeddings matter in practice.</p>',
    '<p>Back translation (Sennrich et al. 2016) and multilingual models with a target language token (Johnson et al. 2017, zero-shot translation) are standard. Massively multilingual models such as NLLB-200 cover 200 languages with one network.</p>')}
<h3>A second example: the pattern maker of Takayama</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Takayama in the Japanese Alps, Haruka runs a workshop for wooden drawers. Once a year a carpenter from Tyrol comes, Leopold. He would like to build the same drawers at home. They don&rsquo;t speak each other&rsquo;s language. A cousin of Haruka&rsquo;s, Sota, has learned a little German and helps.</p>
<p>On the first day it goes well. Haruka says a sentence, Sota listens to the end and says it in German. &ldquo;Cut the board a finger wider than you need.&rdquo; Leopold nods and does it.</p>
<p>On the second day it gets to the dovetails. Haruka talks for three minutes without stopping. Which side first, at which angle, what happens if the wood is damp, and that you mustn&rsquo;t use the small saw, for a reason that she explains. Then she looks at Sota. He begins. The first two sentences are good. Then he hesitates. &ldquo;And something with damp wood.&rdquo; He can&rsquo;t remember what about the saw. Leopold uses the small saw.</p>
<p>&ldquo;Shorter sentences,&rdquo; Haruka says. That helps, but it isn&rsquo;t always possible. In some things the end belongs to the beginning.</p>
<p>In the evening Sota writes down for himself what happened. He can remember the last sentence of every explanation best. So he asks Haruka the next day to begin with what Leopold has to do last and to end with the first step. She thinks it is a silly idea, but she does it. It gets better. When Leopold begins, he has exactly the first step in his ear.</p>
<p>On the third day Leopold starts something himself. While Sota is speaking, he says each part of the sentence once more in his own words, and only then does Sota go on. If he had misunderstood something at the beginning, everything after that goes wrong as well. Once this ends with a drawer that opens from below.</p>
<p>On the last day Haruka fetches a large sheet of paper. Before she starts to speak, she draws each step as a small picture, one next to the other. Then she talks, for five minutes. When she has finished, the sheet is lying on the table between them. Sota translates, and at each sentence he puts his finger on the picture that it is about at the moment. He doesn&rsquo;t leave anything out.</p>
<p>&ldquo;Why didn&rsquo;t we do that on Monday?&rdquo; asks Leopold. Sota translates it. Haruka shrugs her shoulders. &ldquo;On Monday I still thought you could keep it in your head.&rdquo;</p>
<h3>A wrong belief: the machine translates word by word</h3>
<p>That would be easier to imagine, and that is how people did it in the 1950s. But seq2seq has no dictionary. There is nowhere in it where it says that &ldquo;pie&rdquo; is &ldquo;tarte&rdquo;. There is only the reading, the row of numbers and the writing. This is why its mistakes are different from those of a dictionary. They are smooth. A dictionary gives you a bumpy sentence in which the right words appear. This machine sometimes gives you a perfectly beautiful sentence that says something else. For somebody who doesn&rsquo;t know the source language, the second is more dangerous.</p>
<h3>What you should take with you</h3>
<p>One network reads, one writes, and between them there is a handover. The writer is a language model that also pays attention to the source sentence with each word. It learns from pairs, and the mistake runs back through both. Whatever can be written as a row can be handled in this way, even trees and programs. The weak point is the handover, because everything has to go through one single row of numbers, no matter how long the sentence was. And when counting the knobs you find nearly all of them where the vocabulary is.</p>
<p>Something for today: ask somebody to read you a sentence with about forty words once, in your own language. Put it into other words without looking. Then once more, but this time the text may lie in front of you. Pay attention to which part was missing the first time.</p>
''', kw=['low-resource NMT', 'back translation', 'pivot', 'parameter count', '38,005,760'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In seq2seq NMT the part that reads the source sentence is the', ['decoder', 'encoder', 'softmax', 'beam'], 1, 'Encoder RNN.', 'It produces the encoding.')
K.quiz('e', 'NMT is trained on', ['monolingual text only', 'a parallel corpus', 'images', 'a dictionary only'], 1, 'Slide 101.', 'Sentence pairs in both languages.')
K.quiz('e', 'Which is a seq2seq task?', ['spam detection', 'summarisation', 'POS counting', 'word frequency'], 1, 'Long text to short text.', 'Input and output are both sequences.')
K.quiz('e', 'At test time the decoder input at step t is', ['the gold word', 'its own previous output', 'a random word', 'the source word t'], 1, 'Slide 78 note.', 'The argmax output is fed back.')
K.quiz('m', 'Seq2seq is a conditional language model because', ['it uses conditions in code', 'its next word predictions also depend on the source x', 'it is trained conditionally', 'it uses if statements'], 1, 'Slide 101.', 'P(y<sub>t</sub> | y<sub>&lt;t</sub>, x).')
K.quiz('m', 'The bottleneck problem is that', ['the vocabulary is too big', 'the whole source must pass through one vector', 'training is too slow', 'the decoder has no softmax'], 1, 'Slide 85.', 'One vector for a whole sentence loses information.')
K.quiz('m', 'Back translation creates', ['a bigger vocabulary', 'synthetic parallel data from monolingual target text', 'a pivot language', 'more layers'], 1, 'Slide 109.', 'Translate target text into the source.')
K.quiz('m', 'Pivot translation from Hindi to Tamil via English is used when', ['Hindi and Tamil are the same', 'direct Hindi to Tamil data is scarce', 'English is unknown', 'the model is too large'], 1, 'A to English to B.', 'Two well resourced steps instead of one poor one.')
K.quiz('m', 'Gold word probabilities 0.5, 0.4, 0.9. P(y | x)?', ['0.18', '0.36', '0.45', '1.8'], 0, 'Multiply.', '0.5 × 0.4 × 0.9.')
K.quiz('h', 'In the Spanish to French question, the largest single matrix is', ['the encoder RNN', 'the target embeddings', 'the output layer (384 × 45,000)', 'the attention projection'], 2, '17.28 million.', 'Output layers over big vocabularies dominate.')
K.quiz('h', 'Why might the decoder need a projection for dot-product attention in that question?', ['to add bias', 'encoder states have 128 numbers and decoder states 256, so a dot product needs equal sizes', 'to reduce the vocabulary', 'it never does'], 1, 'Sizes differ.', 'A 256 × 128 matrix makes s<sup>T</sup>W h defined.')
K.quiz('h', 'Unsupervised NMT uses', ['only parallel data', 'only monolingual data', 'only a dictionary', 'labelled entities'], 1, 'Slide 109.', 'No parallel corpus.')
K.quiz('x', 'Reversing the source sentence (Sutskever 2014) helps because', ['it is shorter', 'the first source words end up close to the first target words', 'it removes stop words', 'it doubles the data'], 1, 'Short paths at the start.', 'Early target words get short gradient paths to their sources.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Gold word probabilities 0.5, 0.4, 0.9. Compute P(y | x).', '0.18', 'Product.',
       ['0.5 × 0.4 = 0.2.', '0.2 × 0.9.', eq('0.18')], check=0.18, tol=1e-9)
K.calc('e', 'Same probabilities. Average cross-entropy loss, four decimals.', '0.5716', 'Mean of −ln p.',
       ['0.6931 + 0.9163 + 0.1054 = 1.7148.', 'Divide by 3.', eq('0.5716')], check=1.7147984280919266 / 3, tol=5e-4)
K.calc('e', 'Source embeddings: vocabulary 35,000, dimension 256. Number of parameters.', '8960000', 'V × E.',
       ['35,000 × 256.', '= 35 × 256 thousand.', eq('8,960,000')], check=8960000, tol=1e-9)
K.calc('m', 'Output layer on [s<sub>t</sub>, c<sub>t</sub>] with s of size 256, c of size 128, target vocabulary 45,000. Parameters.', '17280000', '(256 + 128) × 45,000.',
       ['Input size 384.', 'Times 45,000.', eq('17,280,000')], check=17280000, tol=1e-9)
K.calc('m', 'Encoder RNN with E = 256, H = 128, no biases. Parameters.', '49152', 'E·H + H·H.',
       ['256 × 128 = 32,768.', '128 × 128 = 16,384.', eq('49,152')], check=49152, tol=1e-9)
K.calc('m', 'Decoder RNN with E = 256, H = 256, no biases. Parameters.', '131072', 'E·H + H·H.',
       ['256 × 256 = 65,536.', 'Twice.', eq('131,072')], check=131072, tol=1e-9)
K.calc('h', 'Full Spanish to French model with the lesson assumptions. Total parameters.', '38005760', 'Add the seven parts.',
       ['Embeddings 8,960,000 + 11,520,000 = 20,480,000.', 'RNNs, bridge and attention: 49,152 + 32,768 + 131,072 + 32,768 = 245,760. Output 17,280,000.', eq('38,005,760')], check=38005760, tol=1e-9)
K.calc('h', 'Same model. What fraction of the parameters is in the embeddings and the output layer? Three decimals.', '0.994', '(20,480,000 + 17,280,000) ÷ 38,005,760.',
       ['Numerator 37,760,000.', 'Divide by 38,005,760.', eq('0.994')], check=37760000 / 38005760, tol=5e-4)
K.calc('m', 'A 50 word source with 256-dimensional embeddings goes into a 256-number encoder state. What percent of the input size is the state?', '2', '256 ÷ (50 × 256).',
       ['Input numbers 12,800.', '256 ÷ 12,800 = 0.02.', eq('2 percent')], check=2, tol=1e-9)
K.calc('m', '100,000 real sentence pairs plus 900,000 back translated pairs. Fraction of synthetic data.', '0.9', 'synthetic ÷ total.',
       ['Total 1,000,000.', '900,000 synthetic.', eq('0.9')], check=0.9, tol=1e-9)
K.calc('h', 'Pivot translation: A to English is right 80 percent of the time and English to B 85 percent, independently. Chance both steps are right.', '0.68', 'Multiply.',
       ['0.8 × 0.85.', 'Errors compound across the two steps.', eq('0.68')], check=0.68, tol=1e-9)
K.calc('x', 'Greedy decoding on the toy table gives "he hit me with a pie &lt;END&gt;" with step probabilities 0.6, 0.5, 0.8, 0.7, 0.9, 0.6, 1.0. Probability of the output, four decimals.', '0.0907', 'Product.',
       ['0.6 × 0.5 = 0.3, × 0.8 = 0.24.', '× 0.7 = 0.168, × 0.9 = 0.1512.', eq('× 0.6 × 1.0 = 0.0907')], check=0.6 * 0.5 * 0.8 * 0.7 * 0.9 * 0.6, tol=5e-5)

# ---------------------------------------------------------------- assignments
K.assign('logp', 'e', 'Score a translation',
         '<p>Write <code>score(probs)</code> that returns (P, J): the product of the gold word probabilities and the average −ln p, both rounded to 4 decimals.</p>',
         '''
import math

def score(probs):
    pass
''', [('score([0.5, 0.4, 0.9])', (0.18, 0.5716)), ('score([1.0])', (1.0, 0.0)), ('score([0.5, 0.5])', (0.25, 0.6931))],
         '''
import math

def score(probs):
    P = 1.0
    for p in probs:
        P *= p
    J = sum(-math.log(p) for p in probs) / len(probs)
    return (round(P, 4), round(J, 4))
''', 'Multiply for P, average the negative logs for J.', '<p>J is −ln P divided by the length.</p>')
K.assign('greedy', 'm', 'Greedy decoding from a table',
         '<p>Write <code>greedy(table, start, end, max_len)</code>. table maps a word to a dict of next words and probabilities. Starting from start, repeatedly pick the most likely next word until end or max_len words. Return the list of words produced (including end if reached).</p>',
         '''
def greedy(table, start, end, max_len):
    pass
''', [('greedy({"S": {"a": 0.6, "b": 0.4}, "a": {"E": 1.0}, "b": {"E": 1.0}}, "S", "E", 5)', ['a', 'E']),
      ('greedy({"S": {"x": 1.0}, "x": {"x": 0.9, "E": 0.1}}, "S", "E", 3)', ['x', 'x', 'x']),
      ('greedy({"S": {"E": 1.0}}, "S", "E", 5)', ['E'])],
         '''
def greedy(table, start, end, max_len):
    out, w = [], start
    while len(out) < max_len:
        w = max(table[w], key=table[w].get)
        out.append(w)
        if w == end:
            break
    return out
''', 'Feed each chosen word back in.', '<p>The second test never reaches E, so max_len stops it, a real risk of greedy decoding.</p>')
K.assign('s2sparams', 'h', 'Seq2seq parameter count',
         '<p>Write <code>s2s_params(Vs, Vt, E, He, Hd)</code> with the lesson assumptions: both embedding tables, encoder and decoder RNNs, a bridge He × Hd and an attention projection Hd × He only when He differs from Hd, and an output layer on [s, c] of size Hd + He. No biases.</p>',
         '''
def s2s_params(Vs, Vt, E, He, Hd):
    pass
''', [('s2s_params(35000, 45000, 256, 128, 256)', 38005760), ('s2s_params(10, 10, 4, 3, 3)', 10 * 4 * 2 + 4 * 3 + 9 + 4 * 3 + 9 + 6 * 10), ('s2s_params(100, 200, 8, 4, 4)', 100 * 8 + 200 * 8 + 8 * 4 + 16 + 8 * 4 + 16 + 8 * 200)],
         '''
def s2s_params(Vs, Vt, E, He, Hd):
    total = Vs * E + Vt * E
    total += E * He + He * He
    total += E * Hd + Hd * Hd
    if He != Hd:
        total += He * Hd + Hd * He
    total += (Hd + He) * Vt
    return total
''', 'List every matrix with its shape, then add.', '<p>With equal sizes the bridge and projection are not needed.</p>')

K.must('Seq2seq', 'Encoder RNN reads x, its last state starts the decoder RNN, which writes y one word at a time and feeds its outputs back in at test time.')
K.must('Conditional LM', 'P(y | x) = ∏ P(y<sub>t</sub> | y<sub>&lt;t</sub>, x). Language model: predicts the next target word. Conditional: on the whole source. Trained on a parallel corpus.')
K.must('Uses', 'Translation, summarisation, dialogue, parsing, code generation: any task whose input and output are sequences.')
K.must('Bottleneck', 'The whole source passes through one vector, so long sentences lose information. Attention fixes it.')
K.must('Low-resource and parameters', 'Transfer, multilingual, back translation, augmentation, pivot, unsupervised. Spanish to French count with stated assumptions: 38,005,760, nearly all in embeddings and output.')

T = K.topic(
    slug='seq2seq-nmt', topic='nn-seq2seq', step=(4, 'Translation, attention and decoding', 'nn-seq2seq', 'Translate and generate text: the encoder-decoder model as a conditional language model, the bottleneck, attention with its worked problem, and greedy, beam and sampling decoders.', 'Masters'),
    title='Sequence-to-sequence models and machine translation', short='Seq2seq and NMT', badge='4.1', minutes=45, added='2026-11-01',
    lead='Translate with two RNNs: an encoder that reads the source and a decoder that writes the target, as a conditional language model, with the bottleneck, low-resource tricks and the parameter question.',
    desc='Neural machine translation with an encoder RNN and a decoder RNN, test time feeding of argmax outputs, the conditional language model P(y | x), training on a parallel corpus, seq2seq for summarisation, dialogue, parsing and code, the bottleneck problem, six low-resource NMT approaches and the Spanish to French parameter count with its assumptions.',
    summary='Encoder and decoder, conditional LM, training, uses, the bottleneck, low-resource NMT and parameter counting.',
    keywords=['seq2seq', 'NMT', 'encoder-decoder', 'conditional language model', 'bottleneck', 'back translation', 'parameter count'],
    recap='<p>Seq2seq NMT encodes the source with one RNN and decodes the target with another, modelling P(y | x) word by word. It is trained on parallel text, struggles with the single vector bottleneck, and can be helped in low-resource settings by transfer, multilingual training and back translation.</p>')
