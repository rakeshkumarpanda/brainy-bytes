# Chapter 5.4: chunking and named entity tagging. Source: lecture 9 (POS deck slides 31 to 34: perceptron and neural
# taggers, IOB chunking with "We saw the yellow dog", the United and San Francisco NER example, chunk against
# constituent from the class question) and problem H4.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('encode', r'''
# Spans to IOB tags: B- on the first word of a chunk, I- on the rest, O outside
words = ["The", "quick", "brown", "fox", "jumped", "over", "the", "lazy", "dog"]
spans = [(0, 4, "NP"), (4, 5, "VP"), (6, 9, "NP")]       # (start, end, type), end not included
tags = ["O"] * len(words)
for s, e, typ in spans:
    tags[s] = "B-" + typ
    for i in range(s + 1, e):
        tags[i] = "I-" + typ
print(list(zip(words, tags)))
''')

K.code('decode', r'''
# IOB tags back to spans. An I- after O (or after another type) is repaired as a B-
words = ["Sidharth", "Ranjan", "teaches", "at", "IIT", "Jodhpur"]
tags = ["B-PER", "I-PER", "O", "O", "B-ORG", "I-ORG"]
spans, cur = [], None
for i, t in enumerate(tags + ["O"]):
    if cur and not (t.startswith("I-") and t[2:] == cur[2]):
        spans.append((" ".join(words[cur[0]:i]), cur[2]))
        cur = None
    if t.startswith("B-") or (t.startswith("I-") and cur is None):
        cur = (i, i, t[2:])
print(spans)
''')

K.code('regex', r'''
# A tiny regular expression chunker over POS tags, like NLTK's RegexpParser with NP: {<DT>?<JJ>*<NN.*>+}
import re
sent = [("We", "PRP"), ("saw", "VBD"), ("the", "DT"), ("yellow", "JJ"), ("dog", "NN"), ("near", "IN"),
        ("heavy", "JJ"), ("rain", "NN"), ("clouds", "NNS")]
tagstr = "".join("<" + t + ">" for _, t in sent)
pattern = r"(<DT>)?(<JJ>)*(<NN[A-Z]*>)+"
for m in re.finditer(pattern, tagstr):
    start = tagstr[:m.start()].count("<")
    n = m.group(0).count("<")
    print("NP:", " ".join(w for w, _ in sent[start:start + n]))
''')

K.code('spanf1', r'''
# Entity level scoring: a predicted span counts only if its start, end and type all match
gold = {(0, 2, "PER"), (4, 6, "ORG"), (8, 9, "LOC")}
pred = {(0, 2, "PER"), (4, 5, "ORG"), (8, 9, "LOC"), (10, 11, "LOC")}
tp = len(gold & pred)
p, r = tp / len(pred), tp / len(gold)
print("true positives:", tp, " precision:", p, " recall:", round(r, 3), " F1:", round(2 * p * r / (p + r), 3))
''')

K.lesson('chunks', 'What a chunk is', f'''
<h3>Packing a removal van</h3>
<p>When you move house, you don&rsquo;t carry each spoon down on its own. You put the spoons with the forks, the towels with the bed linen, and the lamp in a box with its cable. In the end there are twenty boxes instead of two thousand things. Nobody has to know yet which box goes in which room. They only have to know what belongs together.</p>
<p>You do this with sentences too, without noticing. &ldquo;The yellow dog near the river ate my sandwich.&rdquo; You don&rsquo;t hear ten words. You hear: the yellow dog. Near the river. Ate. My sandwich. Four boxes.</p>
<p>Such a box is called a chunk. The term simply means a piece. &ldquo;Fast&rdquo; is a word and &ldquo;food&rdquo; is a word, but &ldquo;fast food&rdquo; is one thing. Whoever cuts it in the middle has lost something.</p>
{table(['', 'Chunk', 'Constituent'], [
    ['Shape', 'flat, never nested', 'nested inside a full tree'],
    ['Example', '[the yellow dog]', '[[the yellow dog] [in [the park]]]'],
    ['Defined by', 'any useful group, often base noun and verb phrases', 'grammar: noun phrase, verb phrase, adjective phrase'],
    ['Cost', 'fast and robust, a tagging problem', 'slower, needs a parser (chapter 5.5)']])}
<p>In the next chapter there will be something more precise, called a constituent, with boxes inside boxes inside boxes. Chunks are the simple version. They are next to each other, never inside each other, and some words are in no box at all. &ldquo;It is only half the work,&rdquo; you could say. But it is quickly done, it rarely goes wrong, and for many tasks it is enough. If you are looking for all the products in ten thousand complaints, you don&rsquo;t need the whole tree. You need the boxes.</p>
<h3>A template made of labels</h3>
<p>How does a machine find the boxes? The quickest way is a template. A box for a thing nearly always looks like this: perhaps an article at the front, then as many qualities as you like, and at the end one or more nouns. &ldquo;The yellow dog.&rdquo; &ldquo;Heavy rain clouds.&rdquo; &ldquo;A small old green wooden table.&rdquo;</p>
<p>Notice that the words don&rsquo;t occur in the template at all. It only says article, quality, noun. This is why the labels from chapter 5.1 had to come first. If somebody has already stuck DT, JJ and NN on them, you only have to look for this sequence.</p>
<p>Try it on a sentence of your own before you read on. &ldquo;My little sister found an old coin under the kitchen table.&rdquo; Go through it with the template. &ldquo;My&rdquo; isn&rsquo;t an article for the tagger but has a label of its own, so the box begins at &ldquo;little&rdquo;. Little sister. An old coin. The kitchen table. Three boxes, and &ldquo;found&rdquo; and &ldquo;under&rdquo; are left over. You could now change the template so that &ldquo;my&rdquo; may stand at the front as well. This is how such rules come about in practice. Somebody looks at what is missing and adds something. After thirty additions nobody understands it any more, and this is the moment at which you move on to a method that learns by itself.</p>
{code('regex')}
<p>The program writes the labels of the sentence one after the other like a chain and lays the template on top. The question mark means &ldquo;may be missing&rdquo;, the star &ldquo;as many as you like&rdquo;, the plus &ldquo;at least one&rdquo;. It finds two boxes. &ldquo;We&rdquo; is not among them, because it has the label PRP, and nobody has allowed for that. A rule only ever finds what somebody has thought of.</p>
{note('This is why POS tagging comes first. The chunker never looks at the words, only at the tags, so tagging errors flow straight into chunking errors.', 'tip')}
<p>This note has a catch that is important in practice. If the tagger has made a mistake, the chunker makes one as well, and it doesn&rsquo;t know anything about it. If in &ldquo;book a room&rdquo; the &ldquo;book&rdquo; has been given the label for a thing, then all of a sudden there is a box around it. Mistakes go downstream, like dirt in a river. If the result looks odd, begin to look at the top.</p>
''', kw=['chunk', 'chunking', 'shallow parsing', 'base noun phrase', 'constituent', 'flat', 'nested', 'regular expression chunker', 'RegexpParser'])

K.lesson('iob', 'IOB: spans as tags', f'''
<h3>Brackets that are not brackets</h3>
<p>You want to mark the boxes in a sentence. With a pencil you would draw brackets around them. But a tagger can&rsquo;t draw brackets. It can do one single thing: stick a label on each word.</p>
<p>So somebody had an idea. If you can only stick labels, then let the labels say where the bracket is. There are three kinds. B means: here a box begins. I means: I am still in it. O means: I don&rsquo;t belong to any. And that is enough. From these three letters you can put every bracket back.</p>
<p>It is like the carriages of a train. If on each carriage it says whether it is the first of a group, belongs to the group before it or is on its own, you know how they are coupled without seeing the couplings.</p>
{fxs(fx('IOB tags', '<b>B-</b><i>X</i> begins a chunk of type <i>X</i> &nbsp; <b>I-</b><i>X</i> is inside it &nbsp; <b>O</b> is outside every chunk', 'With k chunk types there are 2k + 1 labels. The input can be the words and their POS tags.', key=True))}
<p>If there are several kinds of box, you hang the name on it. B-NP is the beginning of a box for a thing. B-VP that of one for an action. The I has a name as well. With five kinds that makes five B, five I and one O, eleven labels.</p>
<p>The professor said: everything stays the same. That is the beauty of it. All the machines from chapters 5.1 to 5.3 go on working. The HMM, the grid, the way back along the arrows. You only give them new labels.</p>
{viz('iob')}
<p>Load the sentence about United and San Francisco. &ldquo;United&rdquo; is a B-ORG and stands alone. &ldquo;San&rdquo; is a B-LOC, and &ldquo;Francisco&rdquo; an I-LOC, so it still belongs to it. Then change the label at &ldquo;San&rdquo; to O. Now &ldquo;Francisco&rdquo; says &ldquo;I&rsquo;m still in it&rdquo;, but there is nothing that it could be in. A machine really does make such mistakes. The usual repair is to read the I as a B.</p>
<p>You can also have the same thing shown in two other ways of writing. One has five letters instead of three and marks the end as well. The other shows real brackets.</p>
{steps('Problem H4, both directions', [
    'Encode [NP The quick brown fox] [VP jumped] over [NP the lazy dog].',
    'The/B-NP quick/I-NP brown/I-NP fox/I-NP jumped/B-VP over/O the/B-NP lazy/I-NP dog/I-NP.',
    'over is outside every chunk, so it gets O. Each chunk starts with B and continues with I of the same type.',
    'Decode Sidharth/B-PER Ranjan/I-PER teaches/O at/O IIT/B-ORG Jodhpur/I-ORG.',
    'A span is one B-X plus the I-X tags that follow it: [Sidharth Ranjan] PER and [IIT Jodhpur] ORG.'])}
<p>Practise this in both directions. From the brackets to the letters: walk along word by word and ask yourself, am I the first, am I still in it, or am I outside? &ldquo;Over&rdquo; is outside and gets the O. The other way round: at every B open a bracket, go on as long as there is an I with the same name, then close it.</p>
{code('encode')}
{code('decode')}
<p>You might ask why one makes it so complicated when brackets are so easy to read. The reason is the machine and not the human. Everything that you have learned about up to now, the counting, the grid, the way back along the arrows, needs one label per word. If you turn boxes into labels, you get all of that for free. It is a trick that you will meet again and again in this subject: don&rsquo;t build a new machine, but reshape the task until it fits an old one.</p>
<p>In the first program there are the brackets as numbers. From word 0 to before word 4 it is an NP. &ldquo;To before&rdquo; is how Python does it, and it is the most common reason for being off by one. The second goes back and gets &ldquo;Sidharth Ranjan&rdquo; and &ldquo;IIT Jodhpur&rdquo; in one piece.</p>
{note('Why B at all? Two chunks of the same type can sit side by side: "gave [the girl] [a book]". With only I and O, the girl a book would merge into one span. B marks where the second one starts.', 'tip')}
<p>A lot of people ask why you need the B at all. Wouldn&rsquo;t &ldquo;inside&rdquo; and &ldquo;outside&rdquo; be enough? As long as there is always something between the boxes, yes. But then somebody gives the girl a book. There two boxes are directly next to each other, and without a B it would become one single &ldquo;the girl a book&rdquo;. The B is the gap between two parked cars.</p>
{deep('IOB1, IOB2 and BIOES', '<p>IOB2, used above, puts B on the first word of every chunk. The older IOB1 (Ramshaw and Marcus 1995) uses B only when a chunk directly follows another of the same type. BIOES, also called BILOU, adds E for the last word and S for a single word chunk, giving 4k + 1 labels. The extra labels give the model more precise targets and often help slightly for named entities. Ill formed sequences such as O then I-X are usually repaired by reading the I-X as B-X.</p>')}
''', kw=['IOB', 'BIO', 'B- tag', 'I- tag', 'O tag', 'span encoding', 'H4', 'IOB2', 'BIOES', 'BILOU', 'repair'])

K.lesson('ner', 'Named entity tagging', f'''
<h3>The guest list in the letter</h3>
<p>You get a long letter from a relative. While reading, you only want to know: who is coming, from where, and when? You fly over the lines, and your eye stays on &ldquo;Aunt Hilde&rdquo;, &ldquo;Hamburg&rdquo; and &ldquo;on Saturday&rdquo;. Everything else you hardly notice.</p>
<p>This is one of the most used things in the whole of language processing. It is called named entity recognition. Find all the names of people, companies, places, and with them dates and sums of money. It is behind it when your mailbox suggests entering an appointment. It is behind it when a newspaper wants to know how often a minister was mentioned.</p>
<p>And it is nothing but chunking with different boxes. Instead of &ldquo;thing&rdquo; and &ldquo;action&rdquo; they are now called &ldquo;person&rdquo; and &ldquo;place&rdquo;.</p>
{steps('Reading the slide example', [
    'United/B-ORG cancelled/O the/O flight/O from/O San/B-LOC Francisco/I-LOC.',
    'A span starts at each B- and continues through the following I- tags of the same type.',
    'Spans: [United] ORG and [San Francisco] LOC. Everything tagged O is outside any entity.'])}
{table(['Type', 'Examples'], [
    ['PER (person)', 'Sidharth Ranjan, Marie Curie'],
    ['ORG (organisation)', 'United, IIT Jodhpur, the World Health Organization'],
    ['LOC or GPE (place)', 'San Francisco, the Falkland Islands, India'],
    ['DATE, MONEY, PERCENT', 'next Tuesday, 500 rupees, 12%']])}
<p>This looks easy until you try it. &ldquo;Washington&rdquo; is a man, a city, a state and, in the newspaper, a whole government. &ldquo;Apple&rdquo; is a fruit and a company. &ldquo;May&rdquo; is a month, a word and a surname. &ldquo;Jordan&rdquo; is a country, a river and a basketball player. A list with all the names in the world isn&rsquo;t enough, because the same name is in it three times.</p>
<p>Think about how you do it yourself. &ldquo;Paris arrived late again.&rdquo; You know at once that it is a person, although Paris is one of the most famous cities in the world. Cities don&rsquo;t arrive. &ldquo;I&rsquo;m flying to Paris.&rdquo; Now it is the city. You didn&rsquo;t look up anything. You looked at the neighbour. In the first case the neighbour is something that only somebody with legs can do. In the second there is a &ldquo;to&rdquo; that likes to have a place after it.</p>
<p>So as many clues as possible are needed. Is it written with a capital letter? Not of much use at the beginning of a sentence. Is there &ldquo;Dr.&rdquo; before it? Then a person. Does it say &ldquo;in&rdquo; before it? Then rather a place. What does the shape look like, large letter and then small ones, or only large ones, like NASA? Is it in a list of all the cities? Each clue on its own is weak. Together they are strong.</p>
<p>There is one kind of model that is especially popular for this, the conditional random field. It is a bouncer in the sense of chapter 5.1, but one who looks at the whole row and not only at one guest. It can learn that after &ldquo;beginning of a person&rdquo; there never comes &ldquo;still inside a place&rdquo;. An I must fit the B in front of it.</p>
<h3>How it is marked</h3>
<p>Here is a trap into which whole companies have fallen. You count for how many words the label is right. 96 percent! Everybody is pleased.</p>
<p>But in a normal text nine words out of ten are an O. If a program always says O, without even looking, it gets 90 percent. It hasn&rsquo;t found a single name.</p>
{fxs(fx('Entity level F1', 'P = ' + frac('correct spans', 'predicted spans') + ' &nbsp; R = ' + frac('correct spans', 'gold spans') + ' &nbsp; F1 = ' + frac('2PR', 'P + R'), 'A predicted span counts only if its start, end and type all match. Token accuracy is misleading because most tokens are O.', key=True))}
<p>So you don&rsquo;t count words but boxes. And strictly. A box is only right if beginning, end and kind are all right. &ldquo;Kotak&rdquo; instead of &ldquo;Kotak Mahindra Bank&rdquo; is wrong, not one third right. Two questions are asked: of the ones that you found, how many were real? And of the real ones, how many did you find? The first is called precision, the second recall. And F1 puts both into one number that only becomes large if both are large.</p>
{code('spanf1')}
<p>There are three real ones in the example. The program has offered four. Two of them fit exactly. At the ORG the end was one word too early, so it counts as wrong. And a place it simply made up. 2 out of 4 are 0.5, 2 out of 3 are 0.667, and together 0.571. Notice that the ORG costs you twice: a wrong one was offered, and a real one was missed.</p>
{scene('a bank reading cheque requests', '<p>A bank\'s email system receives "Please transfer 25,000 rupees to Asha Verma at Kotak Mahindra Bank by Friday". An NER tagger marks MONEY, PER, ORG and DATE spans, and a form is filled in for a human to approve. A missed boundary, such as tagging only "Kotak" as ORG, would count as wrong under entity level scoring, which is exactly the strictness the bank needs.</p>')}
<p>Whoever builds such a thing has to decide which mistake is worse. If a hospital wants to black out all the names before it gives data to researchers, it mustn&rsquo;t miss a single one. A few words too many that are blacked out don&rsquo;t hurt anybody. There recall counts. If a newspaper automatically makes links to its articles about people, each wrong link is embarrassing, and a missing one isn&rsquo;t noticed by anybody. There precision counts. F1 treats both as equally important. This is practical for comparing, but it isn&rsquo;t always what you need.</p>
<p>For the bank this strictness is right. If you send money to &ldquo;Kotak&rdquo;, it doesn&rsquo;t arrive.</p>
{ladder(
    '<p>Mark groups of words that belong together, and names of people and places, by giving every word a small label: begin, inside or outside.</p>',
    '<p>IOB turns span finding into tagging with 2k + 1 labels. Rule chunkers use regular expressions over POS tags. NER uses the same taggers with richer features and is scored with entity level precision, recall and F1.</p>',
    '<p>Linear chain CRFs model P(Y | X) ∝ exp(Σ θ · f(y<sub>i−1</sub>, y<sub>i</sub>, X, i)) and decode with Viterbi. They avoid the label bias of left to right classifiers (MEMMs). Encoding choice (IOB2 or BIOES) changes what the transition weights can express.</p>',
    '<p>Nested NER (an organisation inside a location name) breaks flat IOB and uses span based or hypergraph models. Low resource NER uses cross lingual transfer, and large language models can extract entities from instructions with few or no examples.</p>')}
<h3>A second example: the parish register of Kazimierz Dolny</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kazimierz Dolny on the Vistula, Bogumiła is copying an old parish register onto a computer. Two hundred years of births, weddings and deaths, all in one handwriting that was in a hurry. Her nephew Olek is helping her. He has brought three highlighters. Yellow for people, green for places, blue for dates.</p>
<p>At first it goes quickly. &ldquo;Jan Kowalski, from Janowiec, on the third of May.&rdquo; Yellow, green, blue. Then Olek marks a line: &ldquo;Anna Maria Zofia Nowak.&rdquo; All of it yellow, one long stripe. &ldquo;How many people is that?&rdquo; asks Bogumiła. &ldquo;One.&rdquo; &ldquo;It&rsquo;s a baptism. There are two.&rdquo; He looks at it again. Anna Maria is the child, and Zofia Nowak is the godmother. There is nothing between them, no comma, no &ldquo;and&rdquo;. In yellow it had looked like a single one.</p>
<p>They think of something. At the beginning of every name he now makes a small vertical line with a pen. The line says: here somebody new begins. After that the page looks as if it had grown a hedge, but it can be read.</p>
<p>In the evening Bogumiła checks his work. On the first page there were twelve names. He has marked eleven. &ldquo;Nearly everything!&rdquo; says Olek. She takes a ruler and goes through them. With two of them the surname is missing, because it is on the next line. One &ldquo;Rose&rdquo; isn&rsquo;t a woman but the inn. &ldquo;So I have eight,&rdquo; says Olek. &ldquo;Out of twelve,&rdquo; says Bogumiła. &ldquo;And you&rsquo;ve handed me eleven.&rdquo;</p>
<p>&ldquo;But I&rsquo;ve coloured nearly every word correctly,&rdquo; he says. He counts. On the page there are three hundred words, and with 294 of them it is right. &ldquo;Yes,&rdquo; says his aunt. &ldquo;Because two hundred and seventy don&rsquo;t need any colour.&rdquo;</p>
<p>The next day he does it more slowly. With &ldquo;Rose&rdquo; he now always looks at what is in front of it. If it says &ldquo;at the&rdquo;, he puts the highlighter down.</p>
<h3>A wrong belief: a name is a name</h3>
<p>It is tempting to think that names are something fixed that only has to be recognised. But whether something is a name, and which one, is decided by the sentence. &ldquo;The White House said&rdquo; isn&rsquo;t a building, because buildings don&rsquo;t speak. &ldquo;He walked past the White House&rdquo; is one. And who decides whether &ldquo;the Bavarian government&rdquo; is an organisation or only a description? Two people who mark the same newspaper don&rsquo;t agree on everything. Before you let a machine learn it, write down on one page what is supposed to count and what isn&rsquo;t. This page is often worth more than a better model.</p>
<h3>What you should take with you</h3>
<p>Chunks are groups of words that belong together, next to each other and never inside each other. You can find them with a template made of labels, or you turn the brackets into letters: B for the beginning, I for still inside, O for outside. Then every tagger can do it. If the boxes are called person, place and company, it is named entity recognition. And you count whole boxes, with exact beginning and end, because nearly every word is outside and it is easy to be right there.</p>
<p>Something for today: take a short report from the newspaper and three coloured pencils. Mark people, places and dates. Then give it to somebody else who does the same without looking. Compare. Where you don&rsquo;t agree, it will be difficult for a machine as well.</p>
''', kw=['named entity recognition', 'NER', 'PER ORG LOC', 'gazetteer', 'perceptron', 'CRF', 'BiLSTM CRF', 'BERT', 'entity level F1', 'precision', 'recall'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In IOB, the tag O means', ['Object', 'Outside any chunk', 'Open chunk', 'Ordinal'], 1,
       'Three letters: B, I, O.', 'The word belongs to no chunk.')
K.quiz('e', 'Which is a chunk?', ['"the"', '"heavy rain"', '"."', '"is"'], 1,
       'A group of words that belong together.', 'heavy rain is one unit of meaning.')
K.quiz('e', 'Chunking is also called', ['Deep parsing', 'Shallow parsing', 'Stemming', 'Smoothing'], 1,
       'Flat pieces, no full tree.', 'It finds non overlapping groups without building a full tree.')
K.quiz('m', 'Decode San/B-LOC Francisco/I-LOC. The span is', ['[San] [Francisco]', '[San Francisco] LOC', 'No span', '[Francisco] LOC'], 1,
       'B plus following I of the same type.', 'One location span of two words.')
K.quiz('m', 'How many IOB2 labels are needed for 4 entity types?', ['4', '8', '9', '17'], 2,
       '2k + 1.', '4 B tags, 4 I tags and O.')
K.quiz('m', 'Why do we need B and not only I and O?', ['For speed', 'To separate two adjacent chunks of the same type', 'For punctuation', 'Because O is ambiguous'], 1,
       'gave [the girl] [a book].', 'Without B the two noun phrases would merge.')
K.quiz('m', 'How is a chunk different from a constituent?', ['Chunks are nested', 'Chunks are flat and never nested, constituents form a nested tree', 'They are the same', 'Constituents are single words'], 1,
       'Think of [[the dog] [in the park]].', 'Chunks do not contain other chunks.')
K.quiz('m', 'A tag sequence O I-PER is', ['Valid', 'Ill formed, usually repaired as O B-PER', 'A new entity type', 'Always an error to drop'], 1,
       'I must continue something.', 'An I with nothing to continue is read as the start of a span.')
K.quiz('h', 'Why is token accuracy a poor score for NER?', ['Too slow', 'Most tokens are O, so tagging everything O already scores high', 'It ignores O', 'It needs gold spans'], 1,
       'Class imbalance.', 'Entity level F1 counts only whole correct spans.')
K.quiz('h', 'A model predicts [IIT] ORG where gold has [IIT Jodhpur] ORG. Under entity level scoring this is', ['Correct', 'Wrong, a boundary error counts as both a false positive and a false negative', 'Half correct', 'Ignored'], 1,
       'Start, end and type must all match.', 'The predicted span is wrong and the gold span is missed.')
K.quiz('h', 'Which model normalises over the whole tag sequence and avoids label bias?', ['MEMM', 'CRF', 'Unigram tagger', 'Regex chunker'], 1,
       'Global normalisation.', 'A linear chain CRF divides by a sum over all label sequences.')
K.quiz('x', 'How many BIOES labels are needed for k types?', ['2k + 1', '3k + 1', '4k + 1', '5k'], 2,
       'B, I, E and S for each type, plus O.', '4k + 1.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'With 3 entity types (PER, ORG, LOC), how many IOB2 labels are there?', '7', '2k + 1.',
       ['B- for each type: 3.', 'I- for each type: 3.', eq('3 + 3 + O = 7')], check=7, tol=0.01)
K.calc('e', 'How many chunks are in The/B-NP quick/I-NP brown/I-NP fox/I-NP jumped/B-VP over/O the/B-NP lazy/I-NP dog/I-NP?', '3', 'Count the B tags.',
       ['Each chunk starts with exactly one B.', 'B tags: The, jumped, the.', eq('3 chunks')], check=3, tol=0.01)
K.calc('e', 'In the sentence above, how many tokens are tagged O?', '1', 'Words outside every chunk.',
       ['List the tags.', 'Only over has O.', eq('1')], check=1, tol=0.01)
K.calc('m', 'A tagger predicts 8 entity spans. 6 are exactly right. Gold has 10 spans. What is precision?', '0.75', 'Correct over predicted.',
       ['Correct spans: 6.', 'Predicted spans: 8.', eq('6 ÷ 8 = 0.75')], check=0.75, tol=0.001)
K.calc('m', 'Same tagger: what is recall?', '0.6', 'Correct over gold.',
       ['Correct spans: 6.', 'Gold spans: 10.', eq('6 ÷ 10 = 0.6')], check=0.6, tol=0.001)
K.calc('m', 'Same tagger: what is F1? Four decimals.', '0.6667', 'Harmonic mean.',
       ['P = 0.75, R = 0.6.', '2PR = 0.9 and P + R = 1.35.', eq('0.9 ÷ 1.35 = 0.6667')], check=2 / 3, tol=0.0001)
K.calc('m', 'In a 1,000 token NER test set, 880 tokens are O. What token accuracy does a tagger get by tagging everything O? Two decimals.', '0.88', 'Share of O tokens.',
       ['Right on every O token: 880.', 'Wrong on every entity token: 120.', eq('880 ÷ 1,000 = 0.88, with entity F1 = 0')], check=0.88, tol=0.001)
K.calc('h', 'Gold spans {(0,2,PER), (4,6,ORG), (8,9,LOC)}, predicted {(0,2,PER), (4,5,ORG), (8,9,LOC), (10,11,LOC)}. What is the entity F1? Three decimals.', '0.571', 'Only exact matches count.',
       ['Exact matches: (0,2,PER) and (8,9,LOC), so 2.', 'P = 2 ÷ 4 = 0.5, R = 2 ÷ 3 = 0.667.', 'F1 = 2 × 0.5 × 0.667 ÷ (0.5 + 0.667).', eq('= 0.571')], check=4 / 7, tol=0.0005)
K.calc('h', 'How many BIOES labels are needed for 4 entity types?', '17', 'B, I, E, S per type, plus O.',
       ['Four labels per type.', '4 × 4 = 16.', eq('16 + 1 = 17')], check=17, tol=0.01)
K.calc('h', 'An HMM chunker with 2k + 1 = 7 labels has how many transition parameters (a full 7 × 7 table)?', '49', 'q².',
       ['q = 7 labels.', 'Every pair (previous, next) has a parameter.', eq('7 × 7 = 49, though moves like O → I-PER should get 0')], check=49, tol=0.01)
K.calc('x', 'With k types under IOB2, how many transitions into an I- tag are valid (from B-X or I-X of the same type X)? Give it for k = 3.', '6', 'Two valid sources per I tag.',
       ['There are k I tags.', 'Each I-X may follow only B-X or I-X.', eq('2k = 6 for k = 3')], check=6, tol=0.01)

# ---------------------------------------------------------------- assignments
K.assign('enc', 'e', 'Spans to IOB',
         '<p>Write <code>to_iob(n, spans)</code>. n is the number of words and spans is a list of (start, end, type) with end not included. Return the list of IOB2 tags.</p>',
         '''
def to_iob(n, spans):
    # your code here
    pass
''', [('to_iob(9, [(0, 4, "NP"), (4, 5, "VP"), (6, 9, "NP")])', ['B-NP', 'I-NP', 'I-NP', 'I-NP', 'B-VP', 'O', 'B-NP', 'I-NP', 'I-NP']),
      ('to_iob(4, [(1, 2, "NP"), (2, 4, "NP")])', ['O', 'B-NP', 'B-NP', 'I-NP'])],
         '''
def to_iob(n, spans):
    tags = ["O"] * n
    for s, e, typ in spans:
        tags[s] = "B-" + typ
        for i in range(s + 1, e):
            tags[i] = "I-" + typ
    return tags
''', 'Fill with O, then write B on each start and I on the rest.', '<p>The second test has two adjacent noun phrases. Only the B tells them apart.</p>')
K.assign('dec', 'm', 'IOB to spans',
         '<p>Write <code>from_iob(tags)</code> that returns a list of (start, end, type) with end not included. An I-X that does not continue a span of type X starts a new span.</p>',
         '''
def from_iob(tags):
    # your code here
    pass
''', [('from_iob(["B-PER", "I-PER", "O", "O", "B-ORG", "I-ORG"])', [(0, 2, 'PER'), (4, 6, 'ORG')]),
      ('from_iob(["O", "I-LOC", "I-LOC", "B-LOC"])', [(1, 3, 'LOC'), (3, 4, 'LOC')]),
      ('from_iob(["B-PER", "I-ORG"])', [(0, 1, 'PER'), (1, 2, 'ORG')])],
         '''
def from_iob(tags):
    spans, cur = [], None
    for i, t in enumerate(tags + ["O"]):
        if cur and not (t.startswith("I-") and t[2:] == cur[1]):
            spans.append((cur[0], i, cur[1]))
            cur = None
        if t.startswith("B-") or (t.startswith("I-") and cur is None):
            cur = (i, t[2:])
    return spans
''', 'Close the open span whenever the next tag does not continue it. A sentinel O at the end closes the last one.', '<p>The second and third tests check the repair rule for ill formed input.</p>')
K.assign('f1', 'm', 'Entity level F1',
         '<p>Write <code>span_f1(gold, pred)</code> where both are lists of (start, end, type). Return (precision, recall, F1), each rounded to 3 decimals. If there are no predictions or no gold spans, the corresponding value is 0, and F1 is 0 when P + R is 0.</p>',
         '''
def span_f1(gold, pred):
    # your code here
    pass
''', [('span_f1([(0, 2, "PER"), (4, 6, "ORG"), (8, 9, "LOC")], [(0, 2, "PER"), (4, 5, "ORG"), (8, 9, "LOC"), (10, 11, "LOC")])', (0.5, 0.667, 0.571)),
      ('span_f1([(0, 1, "PER"), (3, 5, "LOC")], [(0, 1, "PER"), (3, 5, "LOC")])', (1.0, 1.0, 1.0))],
         '''
def span_f1(gold, pred):
    tp = len(set(gold) & set(pred))
    p = tp / len(pred) if pred else 0
    r = tp / len(gold) if gold else 0
    f = 2 * p * r / (p + r) if p + r else 0
    return (round(p, 3), round(r, 3), round(f, 3))
''', 'Use sets of tuples so exact matches are a set intersection.', '<p>The boundary error on ORG costs both a false positive and a false negative.</p>')

K.must('Chunk', 'A flat, non overlapping group of words such as [the yellow dog]. Chunking is shallow parsing. Constituents nest, chunks do not.')
K.must('IOB', 'B-X begins, I-X continues, O is outside. 2k + 1 labels. Turns span finding into tagging with the same models.')
K.must('Decoding IOB', 'A span is a B-X plus the following I-X tags. An I-X after O or another type is repaired as B-X.')
K.must('NER', 'PER, ORG, LOC, DATE, MONEY. Perceptron, CRF, BiLSTM CRF and BERT. Features: capitals, shape, gazetteers, neighbours.')
K.must('Scoring', 'Entity level precision, recall and F1 with exact start, end and type. Token accuracy is inflated by O.')

T = K.topic(
    slug='chunking', topic='chunking', step=(5, 'Tagging and syntax', 'nlp-syntax', 'Tag every word with its part of speech using HMMs and Viterbi, mark chunks and names with IOB, and draw constituency and dependency trees.', 'College and masters'),
    title='Chunking and named entities', short='Chunking and NER', badge='5.4', minutes=40,
    lead='Group words into flat chunks, turn spans into tags with IOB, find people, places and organisations, and score them fairly.',
    desc='Chunks against constituents, a regular expression chunker over POS tags, IOB encoding and decoding with problem H4, IOB2 and BIOES, named entity recognition with the United and San Francisco example, the perceptron and CRF, and entity level precision, recall and F1.',
    summary='Chunks, regex chunkers, IOB and BIOES encoding, NER models and entity level F1.',
    keywords=['chunking', 'IOB', 'BIOES', 'NER', 'named entity', 'CRF', 'F1', 'shallow parsing'],
    recap='<p>Chunking finds flat groups of words. IOB tags turn those groups into a tagging problem, so HMMs, CRFs and neural taggers all apply. Named entity recognition is chunking with entity types, scored by exact span precision, recall and F1.</p>')
