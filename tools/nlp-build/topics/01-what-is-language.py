# Chapter 1.1: what language is. Source: lecture 1 (definition, six levels, symbolic and interactive functions, the
# semiotic triangle, four realities, the speaker and hearer chain, Zipf and Grice) and the start of lecture 2
# (recursion, matrix and embedded clauses, the Piraha debate).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('morph', r'''
# Split a word into prefix, root and suffixes with a small list of English affixes
PREFIXES = ["un", "dis", "re", "in"]
SUFFIXES = ["ness", "ful", "ing", "ed", "s"]

def split(word):
    parts = []
    for p in PREFIXES:
        if word.startswith(p) and len(word) > len(p) + 2:
            parts.append(p + "-")
            word = word[len(p):]
            break
    tail = []
    changed = True
    while changed:
        changed = False
        for s in SUFFIXES:
            if word.endswith(s) and len(word) > len(s) + 2:
                tail.insert(0, "-" + s)
                word = word[:-len(s)]
                changed = True
                break
    if word.endswith("i"):              # happi -> happy, the spelling rule y -> i
        word = word[:-1] + "y"
    return parts + [word] + tail

for w in ["unhappiness", "distaste", "cats", "replaying"]:
    print(w, "->", split(w))
''')

K.code('truth', r'''
# The lecture conditional: "If it rains tomorrow, then I will not go to class"
# P = it rains, Q = I skip class. P -> Q is false only when P is true and Q is false.
def implies(p, q):
    return (not p) or q

print("P      Q      P -> Q")
for p in [True, False]:
    for q in [True, False]:
        print(f"{p!s:6} {q!s:6} {implies(p, q)}")
''')

K.code('nest', r'''
# Recursion in grammar: a clause can hold another clause, which can hold another
def nest(clauses):
    if len(clauses) == 1:                # the innermost clause stops the recursion
        return clauses[0]
    return clauses[0] + " that " + nest(clauses[1:])

parts = ["John said", "Mary thought", "Tom knew", "Ravi had left"]
for depth in range(1, len(parts) + 1):
    print(depth, ":", nest(parts[:depth]))
''')

K.lesson('definition', 'What language is', f'''
<h3>The plan for the summer house</h3>
<p>Two brothers are standing in a meadow. One of them has had a summer house in his head for weeks. He knows where the door will be and how the evening light will fall on the table. The other one sees a meadow. So the first begins to talk. &ldquo;Imagine the door here. And over there a bench.&rdquo; After five minutes the other one nods and says: &ldquo;Then the window would have to go on this side.&rdquo; Something has moved from one head to the other. Nobody has opened a skull, and no summer house has been built. There were only sounds in the air.</p>
<p>We do this all day long and hardly ever wonder about it. This entire course is about what happens there, and about whether a computer can do it too.</p>
<p>If you ask a class what language is, you get many answers, and each has something right about it. A means of communication. A mirror of thought. Words in the right order. Signs on paper. The lecture puts the pieces together into one sentence.</p>
{fx('Working definition from the lecture', 'Language is a <b>systematic, symbolic and structured</b> system that (1) starts as thought in the mind, (2) organises chaotic ideas into structure, and (3) lets those ideas be sent out, carried and rebuilt in another mind.', 'Every later topic in this course, from tokens to parse trees, is a way of recovering some part of this structure from text.', key=True)}
<p>Go through it with the summer house. It starts as a thought. The thought is a picture in which everything is there at the same time, the door, the light and the bench. Language makes a row out of it, one thing after another. And at the other end somebody builds a picture out of the row again. It isn&rsquo;t exactly the same picture. The bench in the brother&rsquo;s head may well be green.</p>
<h3>From the idea to the sentence</h3>
<p>The lecture describes the way with four steps. An idea forms. You make concepts out of it, that is, you decide what belongs to it. You find words for it. And you say it, write it or show it with your hands. Remember these four, because they will come back three times in this chapter.</p>
<p>The second step is the one that you notice least. Try it: close your eyes for half a minute and watch what goes through your mind. It jumps about. A smell, a worry, a tune, half a sentence. Only when you want to tell somebody about it do you have to put it in order. For this reason language is more than a pipe through which finished thoughts flow. It helps to finish them. Many people only know what they think once they have said it to somebody.</p>
<p>This also explains why linguists are interested in how people build sentences. You can&rsquo;t look at a thought. But you can look at the sentences that come out of it, like at footprints in the snow. They tell you something about whoever has walked there.</p>
{note('Structure creates meaning. "Dog bites man" and "man bites dog" use the same three words. A bag of words model that ignores order cannot tell them apart, which is why later chapters bother with tags, n-grams and parse trees.', 'tip')}
<p>&ldquo;Dog bites man&rdquo; is hardly worth a line in the newspaper. &ldquo;Man bites dog&rdquo; is on the front page. There are three words, the same three in both. If you throw them into a bag and shake it, the difference is gone. A great deal in this course is about how to keep the order, and what it costs.</p>
<h3>Two questions that lead in different directions</h3>
<p>You can ask two quite different things about a sentence.</p>
{table(['Question', 'What it needs', 'Where it leads'], [
    ['How do I manipulate this string of words?', 'String operations, patterns, counts and probabilities', 'Statistical NLP: n-gram models, classifiers and today the next word prediction of large language models'],
    ['What kind of system could produce this behaviour?', 'A theory of the representations and rules inside a mind or machine', 'Symbolic NLP, formal grammars and the cognitive science side of linguistics']])}
<p>The first question is that of a craftsman. What can I do with this row of signs? Count, search, compare, guess the next word. The second is that of a researcher. What kind of being is able to produce something like this? For a long time these were two camps that didn&rsquo;t have much to say to each other.</p>
<p>Then came the large language models. They only practise the first question, always the next word, billions of times. And suddenly they do things that look like an answer to the second. Whether it only looks like it is something that people are arguing about today. After chapter 1.3 you will be able to join in.</p>
''', kw=['what is language', 'definition of language', 'systematic symbolic structured', 'idea conceptualise articulate', 'window to the mind', 'structure creates meaning', 'two questions'])

K.lesson('six-levels', 'The six levels of linguistic structure', f'''
<h3>The house with six floors</h3>
<p>If a lamp in a house doesn&rsquo;t come on, a good electrician doesn&rsquo;t look everywhere at once. They ask first on which floor the fault is. With language it is the same. When somebody doesn&rsquo;t understand a sentence, it can be due to quite different things. The sound was blurred. The word is unknown. The order is wrong. Or everything was understood, and still they have missed the point.</p>
<p>Linguists have divided the house into six floors. Each one is built from the parts of the one below.</p>
{table(['Level', 'Unit studied', 'Question it answers', 'Example'], [
    ['Phonetics', 'Raw speech sounds', 'How are sounds produced, carried and heard?', '[k] is made by stopping air at the back of the mouth with no voice'],
    ['Phonology', 'Phonemes, the sound system', 'Which sound differences change meaning in this language?', '/p/ against /b/ turns "pat" into "bat"'],
    ['Morphology', 'Words and word parts', 'How are words built from meaningful parts?', 'dis + taste = distaste'],
    ['Syntax', 'Phrases and sentences', 'How do words combine into sentences?', '"The cat jumped" is subject then verb'],
    ['Semantics', 'Literal meaning', 'What does the sentence mean on its own?', '"The cat jumped" names a jumping event done by a cat'],
    ['Pragmatics', 'Meaning in context', 'What does the speaker intend here and now?', '"I sat near a bank": river or money?']])}
<p>Go up with one sentence. Somebody says &ldquo;The cats jumped.&rdquo; At the very bottom there are vibrations in the air. One floor up they become sounds that make a difference in English. Then words, and in them parts, <code>cat</code> and <code>-s</code>, <code>jump</code> and <code>-ed</code>. Then the order, who does it and what is done. Then the content: more than one cat, a jump, in the past. And on the top floor the question of why somebody is telling you this. Perhaps they mean: your dinner is lying on the floor.</p>
{viz('levels')}
<p>Pick an observation, make up your mind, and only then tick the answer. Start with the green ideas. &ldquo;Colourless green ideas sleep furiously&rdquo; sounds wrong, and yet the grammar is perfectly in order. An adjective, another one, a noun, a verb. The nonsense is one floor further up, in the meaning.</p>
<h3>The two lowest floors are easily mixed up</h3>
<p>Phonetics and phonology sound alike, and they like to ask about the difference in exams. The first is about the body. Where is the tongue, how much air is coming out? This is the same for all people in the world. The second is about the game that a language plays with these sounds. Which differences count?</p>
<p>Hold your hand in front of your mouth and say &ldquo;pin&rdquo; and then &ldquo;spin&rdquo;. With the first you feel a puff of air, with the second hardly any. In English nobody cares. It is the same p for them. In Hindi प and फ are two different sounds, and if you swap them, it is a different word. The air on your hand is the same. The rules of the game are different.</p>
<h3>Words can be taken apart</h3>
<p>On the third floor there are the smallest parts that mean something. They are called morphemes. This has nothing to do with syllables. &ldquo;Cats&rdquo; is a single syllable, but it has two parts, the animal and the more than one.</p>
<p>Some parts can stand alone: taste, cat, run. Others need something to hold on to: dis-, -s, -ness. If they stand in front, they are called prefixes, and behind it suffixes. In some languages they are put into the middle of the word, for instance in Tagalog. And German likes to put something in front and behind at the same time. From &ldquo;lob&rdquo;, praise, comes &ldquo;ge-lob-t&rdquo;, praised.</p>
{code('morph')}
<p>The program does what you would do as well. It looks at the front to see whether there is something it knows, then at the back, and again at the back. Follow &ldquo;unhappiness&rdquo;: first the un- goes, then the -ness, and what is left is &ldquo;happi&rdquo;. The last line turns this into &ldquo;happy&rdquo; again, because that is how it is spelled.</p>
<p>But it is only a list and not a head. It turns &ldquo;bless&rdquo; into &ldquo;bles&rdquo;, because there is an s at the end. You know that this s belongs to the word. The program would have to be told. In chapter 2.2 you will meet the grown-up relatives of this program, and they have the same problem.</p>
{ladder(
    '<p>Language is built in layers, like letters into words and words into sentences. Sounds make words, words make sentences, and sentences mean something. On top of that, the situation tells you what the person really wanted to say.</p>',
    '<p>The six levels are phonetics, phonology, morphology, syntax, semantics and pragmatics. A useful test: if a change in sound alters meaning, that is phonology. If the problem is word order, it is syntax. If the sentence is well formed but the meaning is odd, it is semantics. If you need the situation, it is pragmatics.</p>',
    '<p>NLP systems map onto these levels. Speech recognition works at the phonetic and phonological levels, tokenisers and stemmers at the morphological level, taggers and parsers at the syntactic level, semantic role labellers and entailment models at the semantic level, and dialogue systems at the pragmatic level. Errors propagate upward, which is why pipeline systems were replaced by joint models.</p>',
    '<p>The levels are not sealed. Prosody (a phonological property) changes pragmatic meaning, morphology and syntax trade off across languages (rich case marking allows free word order, as in Hindi), and neural models learn representations whose layers loosely track these levels, which probing studies try to measure. Whether such models need explicit linguistic structure is an open research question.</p>')}
''', kw=['six levels', 'phonetics', 'phonology', 'morphology', 'syntax', 'semantics', 'pragmatics', 'phoneme', 'morpheme', 'free morpheme', 'bound morpheme', 'prefix', 'suffix', 'infix', 'circumfix'])

K.lesson('symbolic', 'The symbolic function: words stand for concepts', f'''
<h3>The menu isn&rsquo;t the food</h3>
<p>Somebody sits in a restaurant and reads &ldquo;strawberry cake with cream&rdquo;. Their mouth waters. There isn&rsquo;t a strawberry anywhere near. There are only a few black marks on a card. If somebody bit into the card, everybody would laugh.</p>
<p>This is the first of two great abilities of language. Words stand for something that isn&rsquo;t there. You can talk about yesterday, about Australia, and about a cake that hasn&rsquo;t been baked yet. The lecture calls it the symbolic function.</p>
<p>Such symbols come in all sizes. The small dis- stands for something, namely &ldquo;not&rdquo;. A word stands for something. And an entire sentence as well: &ldquo;If it rains tomorrow, then I will not go to class.&rdquo; You can agree with this sentence or object to it. It is a finished thing.</p>
{fx('The key claim', 'Language does not directly represent the external world. It represents our <b>conceptualised experience</b> of the world.', 'Say "leopard" in a classroom. No leopard appears, yet everyone understands, because the word calls up a concept that speaker and listener already share.', key=True)}
<p>This is the most important sentence of the chapter, and it is easily read over. A word doesn&rsquo;t point at the world. It points at an idea in the head. When somebody says &ldquo;leopard&rdquo; in the classroom, nobody runs away. Everybody has the animal in their mind, and everybody has a slightly different one. We only understand each other because our ideas are similar enough.</p>
<h3>Five stations for one cat</h3>
<p>Take a real cat that is lying on the windowsill. Your eyes see something grey with ears. That is the first impression. Your head says: I know this, it is one of those small animals that purr. That is the concept. In your language people have agreed on a meaning for it. And for this meaning there is a form: the sound, or the letters c, a, t.</p>
{viz('triangle')}
<p>Press Play with the cat and watch the corners light up. Then choose the unicorn. The lower corner stays empty, because there aren&rsquo;t any. And yet the word works perfectly. The idea is put together from things that do exist, a horse and a horn. The philosopher Frege distinguished here between what a word means and what it points to. The first can exist without the second.</p>
<p>The line at the bottom is dashed. That isn&rsquo;t sloppiness. There is no direct road between the word and the thing. It always leads through a head. The picture is about a hundred years old and comes from Ogden and Richards, who published it in 1923.</p>
<p>Then look at the dollar sign. An S with a line through it. Nothing about it looks like money. We only take it as such because everybody else does. If we agreed on something else tomorrow, it would be just as good.</p>
<h3>What grammar lets you say in passing</h3>
<p>With one small change to the verb you say whether something is happening now, is over, or is only imagined.</p>
{table(['Reality', 'Example from the lecture', 'How grammar marks it'], [
    ['Present', 'The cat is sleeping.', 'Present tense with progressive aspect (is + verb + ing)'],
    ['Past', 'The cat was sleeping.', 'Past tense with progressive aspect (was + verb + ing)'],
    ['Imagined', 'Imagine a cat flying over the moon.', 'Irrealis mood, signalled by "imagine"'],
    ['Abstract', 'Justice is important.', 'A property turned into a noun with no physical referent']])}
<p>Compare the first two rows. &ldquo;The cat is sleeping&rdquo;, &ldquo;the cat was sleeping&rdquo;. One small word is different, and the cat has perhaps been awake for an hour. In linguistics people talk about tense, aspect and mood. When is it, is it still going on, and is it meant to be true at all? You decide on these three with every sentence without giving it any thought.</p>
<h3>A sentence that can be broken</h3>
<p>Back to the rain. &ldquo;If it rains tomorrow, then I will not go to class.&rdquo; When has somebody who says this not kept their word? Think about it before you look at the table.</p>
{code('truth')}
<p>Only in one of the four cases: it rains, and they go. If it doesn&rsquo;t rain, they have promised nothing at all. They can go or stay in bed.</p>
{note('Listeners usually also infer "if it does not rain, I will go", which the logic does not say. This gap between logical form and everyday meaning is one reason formal logic alone could not solve language understanding.', 'warn')}
<p>But nearly everybody hears something more. &ldquo;If it doesn&rsquo;t rain, I will come.&rdquo; The sentence doesn&rsquo;t say that. We add it ourselves, because otherwise nobody would talk like that. Remember this gap between what is said and what is heard. For a long time people tried to teach computers language with logic alone, and it was precisely in this gap that they got stuck.</p>
''', kw=['symbolic function', 'form meaning pair', 'semiotic triangle', 'Ogden and Richards', 'percept concept meaning form', 'IPA', 'convention', 'TAM', 'tense aspect mood', 'sense and reference', 'material conditional'])

K.lesson('interactive', 'The interactive function: from one mind to another', f'''
<h3>A note on the kitchen table</h3>
<p>&ldquo;Back at 6. Soup&rsquo;s in the fridge.&rdquo; Anybody who lives in this flat understands everything. Six in the evening. The soup is for you. Heat it up yourself. None of this is on the note. Whoever wrote it knew what the other one knows.</p>
<p>This is the second great ability of language. It connects two heads. In &ldquo;Let&rsquo;s meet tomorrow!&rdquo; there is a time, a suggestion and the question of whether that is all right with you, and all of this in three words. There is always somebody who packs and somebody who unpacks.</p>
{fx('The communication chain', 'Thought → linguistic representation → signal → linguistic representation → reconstructed thought', 'The first and last boxes are different. Communication never copies a thought. It only gives the hearer enough to rebuild an approximation.', key=True)}
<p>Look at the two ends of the chain. The first word is thought, and the last one is a thought that has been put together again. They aren&rsquo;t the same. Whoever unpacks has only received the note and builds the rest from what they know. If the two know a lot about each other, a short note is enough. If they don&rsquo;t, half a page is needed. The lecture calls it a problem with two bodies: you have to think not only about your own idea but also about what the other one already has in their head.</p>
<p>Engineers know the same picture. Shannon drew it in 1948 for the telephone: a sender, a line with noise on it, a receiver. What the message meant didn&rsquo;t matter to him. For him it only had to arrive. In this course the meaning is put back in.</p>
<h3>As short as possible, as long as necessary</h3>
<p>Whoever speaks would like to have it easy. Whoever listens would like to have it clear. The two pull in opposite directions, and language is what has come out of it.</p>
{fxs(
    fx('Zipf: least effort', '<i>f</i>(<i>r</i>) ≈ ' + frac('<i>C</i>', '<i>r</i><sup>α</sup>') + ', α ≈ 1', 'A few short words such as "the" are used constantly. Thousands of rare words are kept for precision. Chapter 3.1 measures this on real text.'),
    fx('Grice: the cooperative principle', 'Quantity, Quality, Relation, Manner', 'Say enough but not too much, be truthful, be relevant, be clear. Breaking a maxim on purpose creates an implied meaning.'))}
<p>The first formula is about the one who is speaking. The short, convenient words are used all the time, and the long exact ones only when it can&rsquo;t be avoided. If you count a text, a remarkably regular pattern comes out of this. You will see it in chapter 3.1.</p>
<p>The second is about what both can rely on. Grice noticed that in conversation we silently keep to four rules: say enough, but not too much. Tell the truth. Stay on the subject. Be clear. The interesting thing is what happens when somebody obviously breaks one. &ldquo;How was the concert?&rdquo; &ldquo;The chairs were comfortable.&rdquo; Nobody thinks that this is really about chairs.</p>
{scene('a customer support chat', '<p>A user types "my order hasn\'t arrived". A good reply follows the maxims: it gives the tracking status (quantity), does not invent a delivery date (quality), talks about this order and not a sale (relation) and avoids jargon (manner). A reply that repeats "I understand your frustration" three times breaks quantity and relation, and users feel they were not understood even though every sentence is polite.</p>')}
<p>The example with the parcel shows why this isn&rsquo;t only theory. Every single sentence in the bad reply is polite and correct. And still the customer is angrier than before, because rules one and three have been broken. If you ever build a chatbot, write the four rules on a slip next to your screen.</p>
{note('In an essay, link Zipf to the speaker side (minimise effort) and Grice to the shared contract between both sides.', 'exam')}
''', kw=['interactive function', 'speaker and hearer', 'encoder decoder', 'two body problem', 'Shannon Weaver model', 'speech chain', 'Zipf least effort', 'Grice maxims', 'cooperative principle', 'quantity quality relation manner'])

K.lesson('recursion', 'Recursion and the Pirahã debate', f'''
<h3>The box in the box in the box</h3>
<p>At a birthday somebody unpacks a large box. In it is a smaller one. In that one there is another. The children shriek with delight. At some point there is a ring, or a piece of chocolate, but it could have gone on. The only reason why it stops is that the boxes get too small.</p>
<p>With sentences they don&rsquo;t even get too small. A sentence can be packed into another one, and this one into the next.</p>
{steps('Building a recursive sentence, as in class', [
    'Matrix clause only: [John said that Mary had left.]',
    'Embed a clause: [John said that [Mary had left before Tom arrived]].',
    'Embed again: [John said that [Mary had left before [Tom, who was late, arrived]]].',
    'Each bracket is a clause with its own subject and verb, sitting inside a bigger clause. That self similar nesting is recursion.'])}
<p>Read the third step slowly. Tom arrives. Somebody says that he was late. Mary had left before that. And John says all of this. Four little sentences, each with somebody who does something, one inside the other. In linguistics this is called recursion. A clause may contain another of the same kind, and there is no rule that says how many times.</p>
{code('nest')}
<p>The program only has two lines that matter. If there is just one piece left, take it. Otherwise take the first one and put the same thing behind it, only with one fewer. It calls itself. In the same way that the box contains a box.</p>
<h3>A dispute about a small people in the Amazon</h3>
<p>In 2002 three well-known researchers, Hauser, Chomsky and Fitch, had a bold idea. Perhaps this packing of one into another is the one thing that human language has and no animal does. It would then have to be there in every language in the world.</p>
<p>Three years later Daniel Everett objected. He had lived with the Pirahã in the Brazilian rainforest for a long time. In their language, he said, there were no sentences in sentences. No exact words for numbers either, and no fixed words for colours. His explanation: they talk about what they themselves or somebody they know has experienced. The rest isn&rsquo;t of interest.</p>
<p>If this is right, the bold idea is in trouble. In 2009 others looked at Everett&rsquo;s own examples once more and came to a different result. To this day it hasn&rsquo;t been settled. For us something else about it is important. Whoever only knows English easily takes the habits of English for laws of nature.</p>
<p>This has practical consequences.</p>
<ul><li>Most programs for language were built with English in mind. What works there can fail in other languages.</li><li>If a language is only spoken by a few people, there is hardly any text on the internet from which a program could learn. This is called the problem of small resources, and it concerns thousands of languages.</li><li>Computers only know numbers. So you make a list of all the words, give each a number and count. This is how chapter 2 begins.</li></ul>
{deep('recursion in formal grammar', '<p>A context free rule such as S → NP VP with VP → V S lets a sentence appear inside a verb phrase, so the grammar generates sentences of unbounded depth. Finite state machines (chapter 5.2) cannot handle unbounded centre embedding like "the rat the cat the dog chased bit died", which is one classic argument that natural language is not a regular language. People struggle with more than two levels of centre embedding, so the formal capacity and real use are different things.</p>')}
<p>Try the sentence with the rat, the cat and the dog out loud. The grammar is all right. And still nobody can follow it. What the rules allow and what a head can manage are two different things.</p>
<h3>A second example: the sundial in Telč</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Telč, a small town in the south of Moravia, Bohdana repairs old clocks. One day Vilém comes in, a farmer from the next village. On the wall of his barn there used to be a sundial. His grandfather had told him about it. He would like to have it back.</p>
<p>&ldquo;What did it look like?&rdquo; asks Bohdana. &ldquo;Beautiful,&rdquo; says Vilém. She waits. He notices himself that this doesn&rsquo;t get them any further. In his head the dial has been finished for years. Now he has to find words for it, one after another, and he realises that he had never thought about some of it. Were there numbers on it, or only lines? &ldquo;Lines,&rdquo; he says after a while. &ldquo;And at the top a saying.&rdquo;</p>
<p>Bohdana draws something on the back of an invoice. &ldquo;Like this?&rdquo; &ldquo;No, rounder.&rdquo; She draws again. It goes back and forth six or seven times. Each time a bit of the picture in his head comes over to hers, and what comes back shows him what has got lost on the way.</p>
<p>&ldquo;And the saying?&rdquo; &ldquo;I only count the sunny hours.&rdquo; She nods and writes it down. &ldquo;You know that it doesn&rsquo;t say that it&rsquo;s a clock for good weather,&rdquo; she says. Vilém laughs. Of course not. Everybody in the village knew that the grandfather had meant something else by it.</p>
<p>In May the dial is on the wall. It has become more beautiful than the one in Vilém&rsquo;s head, or at least different. The hand is a bit longer. He stands in front of it with his granddaughter and explains: &ldquo;This is what Bohdana says that my grandfather always said.&rdquo; The girl thinks for a moment. &ldquo;And I&rsquo;ll say that you said it.&rdquo;</p>
<h3>A wrong belief: words are labels stuck on things</h3>
<p>It seems so natural. There is a table, and on it an invisible label that says table. Then learning a language would only mean learning labels, and translating would mean swapping them. But try it with &ldquo;justice&rdquo;, with &ldquo;tomorrow&rdquo; or with &ldquo;although&rdquo;. There is nothing there on which you could stick something. And even with the table the label isn&rsquo;t on the table but in our heads, and in every language it covers something slightly different. This is why a program that only swaps words translates so badly.</p>
<h3>What you should take with you</h3>
<p>Language makes a row out of a thought so that somebody else can build a thought out of it again. It has six floors, from the sound to the intention, and when something goes wrong, the first question is on which one. Words point at ideas and not at things. Whoever speaks and whoever listens share the work, and what isn&rsquo;t said they add themselves. And sentences can be packed into sentences, as many times as you like.</p>
<p>Something for today: take the next short message that you get and write down everything that you have understood although it isn&rsquo;t in it. It will probably be longer than the message.</p>
''', kw=['recursion', 'matrix clause', 'embedded clause', 'Piraha', 'Pirahã', 'Daniel Everett', 'Hauser Chomsky Fitch', 'immediacy of experience', 'low resource language', 'centre embedding'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which level of language studies how words are built from smaller meaningful parts?', ['Phonetics', 'Morphology', 'Syntax', 'Pragmatics'], 1,
       'Think of dis + taste.', 'Morphology studies morphemes, the smallest meaningful units, and how they combine into words.')
K.quiz('e', 'How many morphemes are in the word "cats"?', ['1', '2', '3', '4'], 1, 'One part names the animal, one part adds a meaning.',
       'cat + s. The plural -s is a bound morpheme. The word still has only one syllable, which is why morphemes are not syllables.')
K.quiz('e', 'Saying "It is cold in here" to ask someone to close a window is an example of', ['Phonology', 'Morphology', 'Semantics only', 'Pragmatics'], 3,
       'The intended meaning needs the situation.', 'The literal meaning is a temperature report. The request comes from context, which is pragmatics.')
K.quiz('e', 'In the semiotic triangle, which pair is NOT directly connected?', ['Symbol and concept', 'Concept and referent', 'Symbol and referent', 'All three are directly connected'], 2,
       'Look for the dashed edge.', 'A word reaches the world only through a concept in a mind. The symbol to referent edge is drawn dashed or left out.')
K.quiz('m', '"Colourless green ideas sleep furiously" shows that', ['A sentence can be grammatical but meaningless', 'English has no syntax', 'Phonology decides meaning', 'Every grammatical sentence is true'], 0,
       'Is the word order wrong?', 'The syntax is fine, the semantics is odd. Chomsky used it to show that grammaticality and meaning are separate levels.')
K.quiz('m', 'Which affix type wraps around a root on both sides at once?', ['Prefix', 'Suffix', 'Infix', 'Circumfix'], 3,
       'German ge-lob-t.', 'A circumfix has two parts placed before and after the root at the same time.')
K.quiz('m', 'English treats the breathy p of "pin" and the plain p of "spin" as one sound, but Hindi treats प and फ as two. This difference is studied in', ['Phonetics', 'Phonology', 'Morphology', 'Syntax'], 1,
       'The physical sounds are the same in both languages. What differs?', 'Which differences change meaning is a property of each language sound system, which is phonology.')
K.quiz('m', 'Which statement matches the lecture view of communication?', ['The listener receives an exact copy of the thought', 'The listener rebuilds an approximation of the thought from a signal', 'Meaning travels inside the sound wave', 'Only the speaker matters'], 1,
       'Look at the last box of the chain.', 'Thought → representation → signal → representation → reconstructed thought. The reconstruction is never a perfect copy.')
K.quiz('h', 'The conditional P → Q is false in exactly which case?', ['P false, Q false', 'P false, Q true', 'P true, Q false', 'P true, Q true'], 2,
       'When is a promise broken?', 'Only when the condition happens and the promised result does not. The other three rows keep the promise.')
K.quiz('h', 'Why did Everett\'s claims about Pirahã matter so much?', ['Pirahã has the largest vocabulary', 'If a human language lacks recursion, recursion cannot be a universal core of language', 'Pirahã has no sounds', 'It proved Chomsky right'], 1,
       'Hauser, Chomsky and Fitch, 2002.', 'They proposed recursion as the possibly unique core of the language faculty. A counterexample would weaken that claim. Critics dispute that Everett\'s data show it.')
K.quiz('h', 'Grice\'s maxim of Quantity says', ['Always speak briefly', 'Give as much information as needed, and no more', 'Never use numbers', 'Say only true things'], 1,
       'Quality is the one about truth.', 'Quantity balances too little against too much, the effort against clarity trade off from the lecture.')
K.quiz('x', '"Unicorn" is meaningful though no unicorn exists. The best explanation is', [
    'The word refers to horses', 'Meaning is tied to a concept built compositionally from parts that do have referents, a sense without a reference', 'The word is meaningless', 'It refers to a picture'], 1,
    'Frege separated sense and reference.', 'The concept horse plus single horn plus white is meaningful, so the word has a sense even though its reference in our world is empty.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many morphemes are in "unhappiness"?', '3', 'Look for a prefix, a root and a suffix.',
       ['Prefix un- means not.', 'Root happy (spelled happi before the suffix).', 'Suffix -ness turns an adjective into a noun.', eq('un + happy + ness = 3 morphemes')], check=3)
K.calc('e', 'Of the four rows of the truth table for P → Q, how many are false?', '1', 'Only one combination breaks the promise.',
       ['The rows are TT, TF, FT and FF.', 'P → Q fails only when P is true and Q is false.', eq('false rows = 1')], check=1)
K.calc('e', 'How many different orders can subject (S), verb (V) and object (O) be placed in?', '6', 'Count the arrangements of three different things.',
       ['The first slot has 3 choices, the second 2 and the last 1.', eq('3 × 2 × 1 = 3! = 6'), 'They are SOV (Hindi), SVO (English), VSO (Irish), VOS, OVS and OSV.'], check=6)
K.calc('m', 'A truth table for three propositions P, Q and R has how many rows?', '8', 'Each proposition is true or false.',
       ['Each of the 3 propositions has 2 values.', eq('2 × 2 × 2 = 2<sup>3</sup> = 8 rows'), 'In general n propositions need 2<sup>n</sup> rows.'], check=8)
K.calc('m', 'A sentence has two ambiguous words, each with 2 senses, and one attachment that can go 2 ways. If all choices are independent, how many readings are possible?', '8', 'Multiply the choices.',
       ['Word 1: 2 senses. Word 2: 2 senses.', 'Attachment: 2 trees.', eq('2 × 2 × 2 = 8 readings'), 'This multiplication is why ambiguity grows so fast in long sentences.'], check=8)
K.calc('m', 'How many clauses are in "John said that Mary had left before Tom, who was late, arrived"?', '4', 'Count the verbs that each have their own subject.',
       ['John said (the matrix clause).', 'Mary had left.', 'Tom arrived.', 'who (Tom) was late.', eq('4 clauses, one matrix and three embedded')], check=4)
K.calc('m', 'With Zipf\'s law f(r) = C ÷ r and the most common word seen 60,000 times, how often is the word of rank 3 expected?', '20000', 'C is the frequency of rank 1.',
       ['C = f(1) = 60,000.', 'f(3) = 60,000 ÷ 3.', eq('f(3) = 20,000')], check=20000)
K.calc('h', 'A vocabulary has 1,000 words. How many different 3 word strings can be formed if any word can go in any slot?', '1000000000', 'Each slot is filled independently.',
       ['Slot 1: 1,000 choices, slot 2: 1,000, slot 3: 1,000.', eq('1,000<sup>3</sup> = 10<sup>9</sup>'), 'Only a tiny share of these are grammatical, which is exactly what syntax and later language models must capture.'], check=10 ** 9)
K.calc('h', 'Using Shannon\'s capacity C = B log<sub>2</sub>(1 + S/N), what is C for B = 3,000 Hz and S/N = 1,023? Give bits per second.', '30000', 'log<sub>2</sub>(1,024) is a whole number.',
       ['1 + S/N = 1 + 1,023 = 1,024 = 2<sup>10</sup>.', 'log<sub>2</sub> 1,024 = 10.', eq('C = 3,000 × 10 = 30,000 bits per second'), 'This is the pure engineering limit. It says nothing about meaning, which is the lecture point.'], check=30000)
K.calc('x', 'The nesting program builds a sentence from a list of clauses joined by "that". With 4 clauses, how many times does the word "that" appear?', '3', 'Each step of the recursion adds one "that".',
       ['nest of 1 clause returns it unchanged, with no "that".', 'Each extra clause adds exactly one "that" in front of the inner part.', eq('number of "that" = clauses − 1 = 4 − 1 = 3')], check=3)
K.calc('x', 'A language has 30 phonemes. If words were any string of exactly 3 phonemes, how many distinct words would be possible?', '27000', 'Each of the 3 positions can hold any of the 30 phonemes.',
       ['Position 1: 30 choices.', 'Positions 2 and 3: 30 each.', eq('30<sup>3</sup> = 27,000'), 'Real languages use far fewer because phonology forbids many sound sequences (phonotactics).'], check=27000)

# ---------------------------------------------------------------- assignments
K.assign('affix', 'e', 'Strip a prefix',
         '<p>Write <code>strip_prefix(word, prefixes)</code>. If the word starts with one of the prefixes and at least 3 letters remain after it, return <code>[prefix, rest]</code>. Otherwise return <code>[word]</code>. Try the prefixes in the given order.</p>',
         '''
def strip_prefix(word, prefixes):
    # your code here
    pass
''', [("strip_prefix('distaste', ['un', 'dis'])", ['dis', 'taste']), ("strip_prefix('unhappy', ['un', 'dis'])", ['un', 'happy']),
      ("strip_prefix('under', ['un'])", ['un', 'der']), ("strip_prefix('uno', ['un'])", ['uno']), ("strip_prefix('cat', ['un', 'dis'])", ['cat'])],
         '''
def strip_prefix(word, prefixes):
    for p in prefixes:
        if word.startswith(p) and len(word) - len(p) >= 3:
            return [p, word[len(p):]]
    return [word]
''', 'Use str.startswith and slicing.', '<p>The third test shows the weakness of pure string rules: "under" is not un + der. Real morphological analysers check the remainder against a dictionary.</p>')
K.assign('implies', 'e', 'The truth table of a conditional',
         '<p>Write <code>table()</code> that returns the four rows of the truth table of P → Q as lists <code>[P, Q, result]</code>, in the order TT, TF, FT, FF.</p>',
         '''
def table():
    # your code here
    pass
''', [('table()', [[True, True, True], [True, False, False], [False, True, True], [False, False, True]]), ('sum(r[2] for r in table())', 3)],
         '''
def table():
    rows = []
    for p in [True, False]:
        for q in [True, False]:
            rows.append([p, q, (not p) or q])
    return rows
''', 'P → Q equals (not P) or Q.', '<p>Exactly one row is false. That is the row where it rains and you still go to class.</p>')
K.assign('nest', 'm', 'Recursive sentences',
         '<p>Write a recursive function <code>nest(clauses)</code> that joins a list of clauses with " that " so each clause contains the next, as in the lecture. Then write <code>depth(sentence)</code> that returns how many clauses a sentence built this way has.</p>',
         '''
def nest(clauses):
    # your code here
    pass

def depth(sentence):
    # your code here
    pass
''', [("nest(['John said', 'Mary left'])", 'John said that Mary left'), ("nest(['Tom left'])", 'Tom left'),
      ("nest(['A said', 'B thought', 'C left'])", 'A said that B thought that C left'), ("depth('A said that B thought that C left')", 3)],
         '''
def nest(clauses):
    if len(clauses) == 1:
        return clauses[0]
    return clauses[0] + " that " + nest(clauses[1:])

def depth(sentence):
    return sentence.count(" that ") + 1
''', 'The base case is a single clause.', '<p>The function calls itself on a shorter list. This mirrors a grammar rule that lets a clause appear inside a clause.</p>')

K.must('Working definition', 'Language is a systematic, symbolic and structured system that starts as thought, organises it, and lets it be rebuilt in another mind.')
K.must('Six levels', 'Phonetics, phonology, morphology, syntax, semantics, pragmatics. Each combines the units of the level below.')
K.must('Two functions', 'Symbolic: words stand for concepts, not directly for things (semiotic triangle). Interactive: a speaker encodes and a hearer reconstructs, never an exact copy.')
K.must('Form and meaning', 'A symbol is a conventional form meaning pair. Unicorn has a sense without a reference. TAM marks present, past and imagined reality.')
K.must('Effort and clarity', 'Zipf: least effort, f(r) ≈ C ÷ r. Grice: quantity, quality, relation, manner.')
K.must('Recursion', 'A clause inside a clause without limit. Everett claimed Pirahã lacks it, a challenge to Hauser, Chomsky and Fitch. Still debated.')

T = K.topic(
    slug='what-is-language', topic='what-is-language', step=(1, 'Language and meaning', 'nlp-language', 'What language is, why it is ambiguous, and what it would mean for a machine to understand it.', 'School and college'),
    title='What language is', short='What language is', badge='1.1', minutes=35,
    lead='Start where the course starts: a working definition of language, the six levels from sounds to context, how words stand for concepts, how a message travels between two minds, and why recursion caused one of the big debates in linguistics.',
    desc='Definition of language, the six levels of linguistic structure, morphemes, the symbolic and interactive functions, the semiotic triangle, tense aspect and mood, Zipf and Grice, recursion and the Piraha debate.',
    summary='The working definition, six levels from phonetics to pragmatics, symbols and the semiotic triangle, the speaker and hearer chain, Zipf and Grice, and recursion.',
    keywords=['language', 'linguistics', 'six levels', 'phonetics', 'phonology', 'morphology', 'syntax', 'semantics', 'pragmatics', 'semiotic triangle', 'Grice', 'recursion', 'Piraha'],
    recap='<p>Language turns thought into a structured, symbolic form that another mind can rebuild. It is studied in six levels, words reach the world only through concepts, and every message is a reconstruction, not a copy.</p>')
