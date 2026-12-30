# Chapter 1.2: ambiguity. Source: lecture 1 (bank, homonymy and polysemy, homophones, the cat over the wall,
# John saw Mary with a telescope) and lecture 2 (the 1985 "understands you like your mother" advert, ASR ambiguity,
# "copy the local patient files", lexical against structural ambiguity, how NLP resolves it).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('catalan', r'''
# How many parse trees does "verb + object + k prepositional phrases" have?
# Church and Patil (1982): the count follows the Catalan numbers C(k + 1).
from math import comb

def catalan(n):
    return comb(2 * n, n) // (n + 1)

for k in range(1, 7):
    print(k, "phrases ->", catalan(k + 1), "trees")
''')

K.code('lesk', r'''
# Simplified Lesk: pick the sense whose gloss shares most words with the sentence
STOP = {"the", "a", "an", "and", "of", "to", "in", "on", "i", "my", "near", "was"}
SENSES = {
    "money bank": "money deposit loan account cash savings branch",
    "river bank": "river water stream fishing grass shore edge",
}

def lesk(sentence):
    words = {w for w in sentence.lower().split() if w not in STOP}
    best, best_score = None, -1
    for sense, gloss in SENSES.items():
        score = len(words & set(gloss.split()))
        print(f"  {sense:11} shares {score}")
        if score > best_score:
            best, best_score = sense, score
    return best

for s in ["I sat on the bank fishing in the river", "I opened a savings account at the bank"]:
    print(s)
    print("  ->", lesk(s))
''')

K.lesson('lexical', 'Lexical ambiguity: one word, several meanings', f'''
<h3>The key that doesn&rsquo;t open anything</h3>
<p>&ldquo;Have you got the key?&rdquo; asks the pianist. The caretaker feels in his pocket. The pianist wanted to know in which key the song is to be played. Both have understood the word. They have only understood different words.</p>
<p>This happens to us all the time and we hardly notice. In the first lecture somebody said: &ldquo;I sat near a bank.&rdquo; Half of the class saw a counter with glass in front of it. The other half saw grass and water. Nobody had misheard. The sentence simply doesn&rsquo;t say.</p>
<p>What helps us in everyday life isn&rsquo;t the word but everything around it. What was being talked about before. What the other person likes to do. Whether you are standing in the high street or have wellingtons on. A computer has none of this at first. It has five letters.</p>
{table(['Term', 'What it means', 'Example'], [
    ['Homonymy', 'Same spelling and sound, unrelated meanings with different histories', 'bank (river, from Old Norse banki) and bank (money, from Italian banca, a bench)'],
    ['Polysemy', 'One word, several related senses from one origin', 'mouth of a person and mouth of a river, head of a company'],
    ['Homophone', 'Same sound, different spelling and meaning', 'pear and pair, write and right'],
    ['Homograph', 'Same spelling, different sound and meaning', 'lead the metal and lead the verb']])}
<p>You can picture the four rows as four kinds of mix-up. Two people with the same name who aren&rsquo;t related. Two cousins with the same name. Two people whose names sound the same on the phone but are spelled differently. And two whose names look the same on the doorbell but are pronounced differently. If you hear a text, the third is dangerous. If you read it, the fourth is. For a program that turns speech into writing, &ldquo;pear&rdquo; and &ldquo;pair&rdquo; are a real problem. For one that reads aloud, it is &ldquo;lead&rdquo;.</p>
<p>The first two rows are often mixed up, and in an exam it is worth a mark. The two banks have nothing to do with each other. They come from different corners and met by chance on the same spelling. The mouth of a person and the mouth of a river, on the other hand, are related. Somebody once saw that the one looks like the other. A simple question helps: could I explain to a child why both have the same name? If yes, they are related.</p>
<h3>Look at the neighbours</h3>
<p>How do you find out which one is meant? You look at who is standing next to it. If &ldquo;river&rdquo; is nearby, or &ldquo;fishing&rdquo;, the matter is clear. This is what the oldest method that really worked does. Michael Lesk described it in 1986. Take the explanation from the dictionary for each meaning. Count how many words it has in common with your sentence. The meaning with the most wins.</p>
{fx('Simplified Lesk', 'sense* = argmax<sub><i>s</i></sub> |context(<i>w</i>) ∩ gloss(<i>s</i>)|', 'Count the shared words between the sentence and each gloss, after removing very common words. Ties and zero overlaps fall back to the most frequent sense.', key=True)}
<p>You already know the thought behind it from daily life. If you want to know what somebody is like, look at who they spend their time with. The linguist Firth said this about words, and it will accompany us through the whole course.</p>
{viz('sensepick')}
<p>In the animation change &ldquo;river water&rdquo; to &ldquo;my savings account&rdquo;, and the winner changes. Then type only &ldquo;I sat near a bank&rdquo;. Zero to zero. The program would have to guess, and so would you.</p>
{code('lesk')}
<p>Look at the first line of the program. The very common words are thrown out beforehand. If they weren&rsquo;t, &ldquo;the&rdquo; and &ldquo;on&rdquo; would be counted as well, and they stand next to everything. It would be as if you wanted to judge somebody by the fact that they have shaken hands with the postman.</p>
<p>In the first example &ldquo;river&rdquo; and &ldquo;fishing&rdquo; are counted, so two to nothing. In the second &ldquo;savings&rdquo; and &ldquo;account&rdquo;. That works well as long as one of the words happens to be in the dictionary. If the sentence says &ldquo;I sat on the bank and dangled my feet&rdquo;, the method is lost. You aren&rsquo;t, because you know where people dangle their feet.</p>
<h3>Four pictures for one jump</h3>
<p>The formula contains a small word that is easily overlooked: ties. If both meanings have the same number, or if nobody has any, then the method says nothing at all. In this case you take the meaning that occurs most often in general. For &ldquo;bank&rdquo; that is the money, at least in the newspaper. This sounds lazy. But it is so hard to beat that for decades every new method had to be measured against it first. Many lost.</p>
<p>There is another kind that is less obvious. In class everybody was asked to draw the sentence &ldquo;The cat jumped over the wall.&rdquo; Four different pictures came out. In one the cat lands on the wall. In one it jumps beside it. In one it comes down from above. In most of them it flies in a high arc to the other side.</p>
<p>The word that does this is &ldquo;over&rdquo;. Listen to how many things it can do. A plane flies over a hill. A blanket lies over a bed. The lesson is over. George Lakoff showed in 1987 that these meanings are a family. They all hang on one picture in the head, something above something else, and each has moved a little further away from it.</p>
<p>The sentence simply leaves open how the cat does it. We don&rsquo;t notice, because we fill in the gap straight away with what we know about cats.</p>
''', kw=['lexical ambiguity', 'homonymy', 'polysemy', 'homophone', 'homograph', 'word sense disambiguation', 'WSD', 'Lesk algorithm', 'gloss overlap', 'bank', 'over', 'Lakoff'])

K.lesson('structural', 'Structural ambiguity: one string, several trees', f'''
<h3>The sign on the garden gate</h3>
<p>&ldquo;Beware of the dog with the children.&rdquo; Somebody has painted it by hand and hung it on a gate. Should you beware of the dog when you have children with you? Or of a dog that is with the children? There isn&rsquo;t a single unknown word on this sign. Every one is as clear as day. And still you don&rsquo;t know what you should do.</p>
<p>So it isn&rsquo;t the words this time. It is about which of them belong together. In the lecture there is a sentence for this that you will never forget again: &ldquo;John saw Mary with a telescope.&rdquo;</p>
{table(['Reading', 'Where the phrase attaches', 'Meaning'], [
    ['Instrument', 'To the verb phrase (high attachment)', 'John used a telescope to see Mary'],
    ['Possession', 'To the noun phrase Mary (low attachment)', 'John saw Mary, who had a telescope']])}
<p>Imagine the words were on slips of paper and you had paper clips. Either you clip &ldquo;with a telescope&rdquo; to &ldquo;saw&rdquo;. Then John is looking through it. Or you clip it to &ldquo;Mary&rdquo;. Then she is carrying it under her arm. The slips are the same, in the same order. Only the clip is in a different place.</p>
{viz('ppattach')}
<p>Switch the attachment back and forth. You see two trees growing out of one sentence. Below it there are two counts. How often has &ldquo;saw&rdquo; been seen with &ldquo;with&rdquo;, and how often &ldquo;Mary&rdquo;? With 60 and 25 the verb wins. Then enter &ldquo;the man&rdquo; and &ldquo;with a hat&rdquo;. Nobody looks with a hat. The counts have to be different, and the tree changes.</p>
<p>With food it becomes even clearer. &ldquo;Ate pizza with a fork.&rdquo; &ldquo;Ate pizza with olives.&rdquo; From the outside the two sentences look exactly the same. Only somebody who knows that forks aren&rsquo;t eaten can tell them apart.</p>
<h3>How two become a hundred</h3>
<p>There is a trick by which you can hear the difference. Replace a piece by &ldquo;her&rdquo; or &ldquo;it&rdquo;. &ldquo;John saw her with a telescope.&rdquo; Now only the first reading is left, because the telescope can no longer be clipped to &ldquo;her&rdquo;. If instead you replace the whole of &ldquo;Mary with a telescope&rdquo;, you get &ldquo;John saw her&rdquo;, and that was the second reading. What can be replaced together belongs together. In chapter 5.5 this trick becomes a proper test.</p>
<p>One such phrase gives two readings. What if there are several in one sentence? You would guess twice as many each time. It is much worse.</p>
{fx('Catalan numbers', '<i>C</i><sub><i>n</i></sub> = ' + frac('1', '<i>n</i> + 1') + ' × (2<i>n</i> choose <i>n</i>) = ' + frac('(2<i>n</i>)!', '(<i>n</i> + 1)! <i>n</i>!'), 'With <i>k</i> phrases the count is <i>C</i><sub><i>k</i>+1</sub>: 2, 5, 14, 42, 132 for <i>k</i> = 1 to 5.', key=True)}
<p>The numbers are called Catalan numbers, and they turn up wherever you want to know how many ways there are of putting brackets round something. In 1982 Church and Patil showed that they also count the trees of our sentences.</p>
{steps('Why "I saw the man on the hill with a telescope" has 5 readings', [
    'There are k = 2 phrases: "on the hill" and "with a telescope".',
    'The count is C<sub>3</sub> = (1 ÷ 4) × (6 choose 3) = 20 ÷ 4 = 5.',
    'Two of the five: I was on the hill using a telescope, or the man was on a hill that had a telescope on it.',
    'A third phrase ("in the morning") would give C<sub>4</sub> = 14 trees from a short, ordinary sentence.'])}
<p>Five readings for &ldquo;I saw the man on the hill with a telescope&rdquo;. Try to find all five before you go on. Who is on the hill, I or the man? Who has the telescope, I, the man or the hill? Not all combinations are possible, because the paper clips mustn&rsquo;t cross each other.</p>
{code('catalan')}
<p>Let&rsquo;s check the formula with a small number. For one phrase the count is the second Catalan number. In the formula n is 2: four choose two is 6, divided by 3 is 2. That is right, the verb or Mary. For two phrases n is 3: six choose three is 20, divided by 4 is 5. You don&rsquo;t have to be able to derive it. But it is good to know that you can check it in your head if somebody claims that it is six.</p>
<p>With six phrases there are 429. Such a sentence doesn&rsquo;t even sound strange. You will find one in every instruction manual. And you read over it without noticing 428 of the readings. For a computer that takes everything seriously which the grammar allows, this is a nightmare.</p>
<h3>A slogan with three meanings</h3>
<p>In the second lecture there was an advertisement from 1985. &ldquo;At last, a computer that understands you like your mother.&rdquo; It was meant kindly. The computer understands you as well as your mother does. But it can also mean that it understands that you like your mother. Or that it understands you just as well as it understands your mother, and perhaps it doesn&rsquo;t understand her at all.</p>
<p>If you hear the sentence instead of reading it, there is one more thing. &ldquo;You like your&rdquo; can sound almost like &ldquo;your lie cured&rdquo;. And if you look it up in a large dictionary, &ldquo;mother&rdquo; is also the slippery thing in a bottle of vinegar that makes the vinegar. One line, and on every floor from the last chapter there is a trap.</p>
<p>A more serious example is this one: &ldquo;Copy the local patient files to disk.&rdquo; Are the patients local, or are the files?</p>
{note('If an exam asks you to classify an example, ask one question: does any single word have two meanings? If yes, lexical. If every word is clear but the grouping can change, structural.', 'exam')}
''', kw=['structural ambiguity', 'PP attachment', 'prepositional phrase attachment', 'telescope', 'high attachment', 'low attachment', 'Catalan numbers', 'Church and Patil', 'understands you like your mother', 'local patient files', 'ASR ambiguity'])

K.lesson('resolving', 'How machines resolve ambiguity', f'''
<h3>Three ways of learning to guess well</h3>
<p>Somebody new starts at the lost property office. &ldquo;I&rsquo;ve lost my glasses in the tram with the blue frame.&rdquo; On the first day they ask: a tram with a blue frame? After a week they don&rsquo;t ask any more. How did they learn it? Perhaps somebody gave them a rule. Perhaps they noticed over time that people nearly always describe glasses by their frames. Or they have simply developed a feeling for it by listening to whole stories.</p>
<p>Research has tried out all three, in this order.</p>
{table(['Era', 'Approach', 'How it decides'], [
    ['1960s to 1980s', 'Rules and heuristics', 'Hand written grammar plus defaults such as right association (attach low, to the nearest phrase)'],
    ['1990s to 2000s', 'Statistics from treebanks', 'Count how often a verb or noun takes this preposition in a hand parsed corpus, choose the more likely tree'],
    ['2010s onward', 'Contextual neural models', 'Each word vector depends on the whole sentence, so telescope near astronomy and telescope near ship get different representations']])}
<p>First came the rules. &ldquo;If in doubt, attach it to what is nearest.&rdquo; With the glasses this would be the tram. Such rules of thumb are right surprisingly often and then blindly wrong.</p>
<p>Then people counted. If there is a large collection of sentences in which somebody has drawn in the paper clips by hand, you can look up how it was decided the last hundred times.</p>
{fx('Lexical association for attachment', 'P(verb attachment) ≈ ' + frac('<i>c</i>(verb, prep)', '<i>c</i>(verb, prep) + <i>c</i>(noun, prep)'), 'In the spirit of Hindle and Rooth (1993): compare how strongly the preposition goes with the verb and with the noun in a large corpus.')}
<p>Read the formula with the numbers from the animation. The verb was seen with this word 60 times and the noun 25. 60 out of 85 is 0.71. So with about seventy percent certainty the phrase belongs to the verb. It is nothing but a memory of earlier cases, and it is astonishingly good.</p>
<p>Here it is also clear where counting comes to an end. The count for &ldquo;with&rdquo; after &ldquo;ate&rdquo; doesn&rsquo;t know whether a fork or olives will follow. In both cases it is the same verb, the same noun and the same &ldquo;with&rdquo;. So the program always decides in the same way, and is always wrong with one of the two. Only when the last word is looked at as well does it get better. But then the counts become small, because &ldquo;ate, pizza, with, olives&rdquo; doesn&rsquo;t occur very often. This tug of war between looking closely and having enough examples will accompany you through the whole of the fourth step.</p>
<p>And since about 2018 most programs look at the entire sentence at once. &ldquo;Telescope&rdquo; next to &ldquo;stars&rdquo; becomes a slightly different string of numbers from &ldquo;telescope&rdquo; next to &ldquo;ship&rdquo;. You will learn how this works in the second section of the course.</p>
{ladder(
    '<p>Many sentences can mean two things. People pick the meaning that makes most sense in the situation. A computer has to learn the same habit from lots of examples.</p>',
    '<p>Lexical ambiguity is solved by word sense disambiguation, for example Lesk overlap. Structural ambiguity is solved by a parser that scores competing trees, for example with counts of which words go with which preposition.</p>',
    '<p>Probabilistic parsers (chapter 5.5) assign every tree a probability and return the most likely one. Attachment decisions are a classic benchmark. Lexicalised models that condition on the head words beat plain grammars because "eat with fork" and "eat with olives" differ only in the head noun of the phrase.</p>',
    '<p>Large models still fail on carefully built ambiguity tests. The class tried ChatGPT and Gemini live and found errors on these classic sentences. Research asks whether models represent several readings at once, how they use discourse to decide, and how to evaluate when even people disagree, as the class did on the cat and the wall.</p>')}
{scene('a voice assistant in a hospital', '<p>A nurse says "copy the local patient files to disk". If the assistant reads "local patient" it might search for patients from the local area. The safe design is to detect that two readings are possible and ask, exactly what SHRDLU did with "grasp the pyramid" (chapter 1.3). In medicine, a wrong guess costs more than one clarifying question.</p>')}
<p>The scene in the hospital contains an answer that you don&rsquo;t find in any of the three methods, and it is perhaps the best: ask. If two readings are possible and the wrong one costs a lot, one question is cheaper than any calculation. People who are good at their job do this all the time. With programs it was forgotten for a long time.</p>
<p>How do people actually do it? If you look at their eyes while they are reading, you can see that they don&rsquo;t wait until the end. They decide straight away, usually for the simplest tree, and go on. Only when it doesn&rsquo;t work out do they stumble and go back. &ldquo;While Anna dressed the baby slept.&rdquo; For a moment you think that Anna is dressing the baby. Then comes &ldquo;slept&rdquo;, and you have to tear everything down and build it up again. Such sentences are called garden path sentences, because they lead you up the garden path. So we too choose one reading, and very quickly. We are only good at noticing when it was the wrong one.</p>
<h3>A second example: the parcel for the cellar in Ribe</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ribe, the oldest town in Denmark, Asger drives round with a delivery bike. In the morning Inger gives him the parcels with small slips on them. She writes the way she talks, and she is always in a hurry.</p>
<p>On one slip it says: &ldquo;Give the box to the woman in the shop with the red door.&rdquo; Asger sets off. In the street there are two shops. One has a red door, and nobody is in it. In front of the other, which has a green one, there is a woman painting a door that is leaning against the wall. The door is red.</p>
<p>He stops and thinks. The slip fits both. The woman could be in the shop, and the shop has the red door. Or the woman has the red door. He looks at the box. It is heavy, and something is sloshing about in it. There is a paint shop written on the side. That settles it. He gives it to the woman with the brush, and she says: &ldquo;At last, I&rsquo;ve been waiting for the varnish.&rdquo;</p>
<p>In the evening he tells Inger about it. &ldquo;But it was perfectly clear,&rdquo; she says. &ldquo;To you,&rdquo; says Asger. &ldquo;You knew what was in it.&rdquo;</p>
<p>They look through the slips of the last week together. &ldquo;Leave the flowers for Mrs Holm in the kitchen.&rdquo; Is Mrs Holm in the kitchen, or should the flowers go there? &ldquo;Collect the old chairs and tables.&rdquo; Are the tables old as well? In all of them Inger had never seen more than one meaning.</p>
<p>Since then there has been a rule. If a slip can be read in two ways, Asger rings up before he sets off. In the first week he rang nine times. In the third week only once, because Inger had begun to read her slips again with his eyes. &ldquo;The hardest thing,&rdquo; she says, &ldquo;is to notice that there is a second one at all.&rdquo;</p>
<h3>A wrong belief: ambiguity is a mistake that could be got rid of</h3>
<p>You could wish for a language in which each word has exactly one meaning and each sentence exactly one tree. There are such languages. They are called programming languages, and nobody uses them to order a coffee. If you had to say everything so that no other reading remained, every sentence would be half a page long. Our language is short because it relies on the listener to think along. The many meanings aren&rsquo;t a defect in the machine. They are the price of being able to talk so quickly. And because of this a program that is to understand language needs more than a dictionary and a grammar.</p>
<h3>What you should take with you</h3>
<p>A word can have several meanings, and then the neighbours help. A sentence can have several trees, and then the question is what belongs to what. To tell the two apart, you look for a single word with two meanings. The number of trees grows alarmingly fast, 2, 5, 14, 42. Programs have learned to choose by means of rules, by counting and by looking at the whole. And where the wrong choice is expensive, you ask.</p>
<p>Something for today: look for a sign, a headline or a message that can be read in two ways. There is almost certainly one on your way home. Decide whether it is due to a word or to the paper clips.</p>
''', kw=['resolving ambiguity', 'right association', 'late closure', 'treebank', 'Penn Treebank', 'lexical association', 'Hindle and Rooth', 'contextual embeddings', 'clarifying question'])

# ---------------------------------------------------------------- quiz
K.quiz('e', '"I sat near a bank" is an example of which kind of ambiguity?', ['Structural', 'Lexical', 'Phonetic only', 'None'], 1,
       'Is one word responsible?', 'The single word bank has two meanings, so it is lexical ambiguity.')
K.quiz('e', '"John saw Mary with a telescope" is ambiguous because', ['telescope has two meanings', 'the phrase "with a telescope" can attach to the verb or to Mary', 'saw is a noun', 'English has no grammar'], 1,
       'Every word is clear.', 'Both trees are grammatical. The meaning changes with the attachment, which is structural ambiguity.')
K.quiz('e', 'Words that sound the same but differ in spelling and meaning, like pear and pair, are', ['Homographs', 'Homophones', 'Synonyms', 'Antonyms'], 1,
       'phone means sound.', 'Homophones share pronunciation only.')
K.quiz('m', 'mouth of a person and mouth of a river is an example of', ['Homonymy', 'Polysemy', 'A homophone', 'Structural ambiguity'], 1,
       'Are the senses related?', 'Both senses come from one origin and share the idea of an opening, which is polysemy.')
K.quiz('m', 'Simplified Lesk chooses a sense by', ['Picking the first sense always', 'Counting words shared between the context and each sense gloss', 'Parsing the sentence', 'Translating the word'], 1,
       'Gloss means dictionary definition.', 'The sense whose definition overlaps most with the surrounding words wins.')
K.quiz('m', 'How many parse trees does a verb, its object and 2 prepositional phrases have?', ['2', '4', '5', '6'], 2,
       'Catalan number C3.', 'C3 = 5. Church and Patil showed the count follows the Catalan numbers.')
K.quiz('m', 'Which reading of "a computer that understands you like your mother" was the advertiser\'s intended one?', [
    'The computer knows that you like your mother', 'The computer understands you as well as your mother does', 'The computer understands you as well as it understands your mother', 'The computer is your mother'], 1,
    'Think of the flattering one.', 'The other two readings are grammatical too, which is the point of the example.')
K.quiz('h', 'Right association (late closure) predicts that in "I saw the man with the telescope" the phrase attaches to', ['The verb saw', 'The nearest noun phrase, the man', 'The subject I', 'Nothing'], 1,
       'Attach to the most recent phrase.', 'The heuristic prefers low attachment to the nearest phrase. It is a default, often wrong when the verb strongly takes the preposition.')
K.quiz('h', 'A counts based attachment model sees c(ate, with) = 30 and c(pizza, with) = 10. Which attachment does it pick?', ['Noun', 'Verb', 'Both equally', 'It cannot decide'], 1,
       'Compute 30 ÷ 40.', 'P(verb) = 0.75, so it attaches to the verb. It gives the same answer for "with olives", which shows why head words of the phrase also matter.')
K.quiz('h', 'Why can "100% accuracy" be undefined for some ambiguous sentences?', ['Computers are slow', 'People themselves disagree on the reading when there is no context, so there is no single true answer', 'Accuracy is always undefined', 'Because of tokenisation'], 1,
       'Remember the class vote on the cat and the wall.', 'Without context there may be no gold label to score against, not just a hard one.')
K.quiz('x', 'Which pair shows that the right attachment depends on the head noun inside the prepositional phrase?', [
    'saw the man / saw the woman', 'ate pizza with a fork / ate pizza with olives', 'the bank / a bank', 'run / running'], 1,
    'Same verb, object and preposition.', 'Only the noun after "with" changes, yet the attachment flips, so a model must look at that noun.')
K.quiz('x', 'Spoken "you like your mother" against "your lie cured mother" is an ambiguity at which stage?', ['Morphology', 'Speech recognition (acoustic)', 'Pragmatics', 'Discourse'], 1,
       'Which system turns sound into words?', 'The audio is nearly identical, so the speech recogniser must choose the word sequence, usually with a language model.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'What is the Catalan number C<sub>2</sub>?', '2', 'C<sub>n</sub> = (2n)! ÷ ((n + 1)! n!).',
       ['n = 2: (2n)! = 4! = 24.', '(n + 1)! n! = 3! × 2! = 6 × 2 = 12.', eq('C<sub>2</sub> = 24 ÷ 12 = 2'), 'So one prepositional phrase gives 2 trees, the telescope case.'], check=2)
K.calc('e', 'A sentence has one ambiguous word with 3 senses and one with 2 senses. How many sense combinations are there?', '6', 'Multiply.',
       ['Word 1 can take 3 senses.', 'Word 2 can take 2 senses.', eq('3 × 2 = 6 combinations')], check=6)
K.calc('m', 'How many parse trees does "verb + object + 3 prepositional phrases" have?', '14', 'Use C<sub>k+1</sub> with k = 3.',
       ['k + 1 = 4.', 'C<sub>4</sub> = 8! ÷ (5! × 4!) = 40,320 ÷ (120 × 24) = 40,320 ÷ 2,880.', eq('C<sub>4</sub> = 14')], check=14)
K.calc('m', 'Lesk: the context words are {river, water, fishing, sat} and the river gloss is {river, water, stream, fishing, grass}. What is the overlap?', '3', 'Count the shared words.',
       ['river is in both.', 'water is in both.', 'fishing is in both. sat is not in the gloss.', eq('overlap = 3')], check=3)
K.calc('m', 'Counts: c(saw, with) = 60 and c(Mary, with) = 25. What is P(verb attachment)? Give three decimals.', '0.706', 'Divide the verb count by the total.',
       ['Total = 60 + 25 = 85.', eq('P = 60 ÷ 85 ≈ 0.706'), 'Above 0.5, so the model attaches to the verb.'], check=60 / 85, tol=0.0005)
K.calc('m', 'In a class poll on the cat and wall picture, 18 of 30 students chose the full arc. What fraction chose another path?', '0.4', 'Take the rest.',
       ['Other paths: 30 − 18 = 12.', eq('12 ÷ 30 = 0.4'), 'Forty percent disagree with the majority on a short, everyday sentence.'], check=0.4)
K.calc('h', 'What is C<sub>5</sub>, the number of trees for a verb, an object and 4 prepositional phrases?', '42', 'C<sub>5</sub> = (1 ÷ 6) × (10 choose 5).',
       ['10 choose 5 = 252.', '252 ÷ 6 = 42.', eq('C<sub>5</sub> = 42')], check=42)
K.calc('h', 'Catalan numbers grow roughly like 4<sup>n</sup>. Using exact values, what is C<sub>6</sub> ÷ C<sub>5</sub>? Give two decimals.', '3.14', 'C<sub>6</sub> = 132 and C<sub>5</sub> = 42.',
       ['C<sub>6</sub> = (1 ÷ 7) × (12 choose 6) = 924 ÷ 7 = 132.', 'Ratio 132 ÷ 42.', eq('≈ 3.14'), 'The ratio C<sub>n+1</sub> ÷ C<sub>n</sub> = 2(2n + 1) ÷ (n + 2) climbs towards 4 as n grows.'], check=132 / 42, tol=0.005)
K.calc('h', 'A sentence has 2 prepositional phrases (5 trees) and 2 ambiguous words with 2 senses each. If all are independent, how many full readings?', '20', 'Multiply trees by sense choices.',
       ['Trees: C<sub>3</sub> = 5.', 'Sense choices: 2 × 2 = 4.', eq('5 × 4 = 20 readings')], check=20)
K.calc('x', 'A parser chooses verb attachment when P(verb) ≥ 0.5. If c(noun, prep) = 45, what is the smallest whole verb count that gives verb attachment?', '45', 'Solve v ÷ (v + 45) ≥ 0.5.',
       ['v ÷ (v + 45) ≥ 0.5 means v ≥ 0.5v + 22.5.', '0.5v ≥ 22.5, so v ≥ 45.', eq('smallest v = 45'), 'At v = 45 the two are tied and the rule picks the verb.'], check=45)
K.calc('x', 'Using the formula C<sub>n+1</sub> = C<sub>n</sub> × 2(2n + 1) ÷ (n + 2), find C<sub>7</sub> from C<sub>6</sub> = 132.', '429', 'Use n = 6.',
       ['2(2 × 6 + 1) = 2 × 13 = 26.', 'n + 2 = 8.', eq('C<sub>7</sub> = 132 × 26 ÷ 8 = 3,432 ÷ 8 = 429')], check=429)

# ---------------------------------------------------------------- assignments
K.assign('catalan', 'e', 'Count the parse trees',
         '<p>Write <code>trees(k)</code> that returns how many parse trees a verb, its object and <code>k</code> prepositional phrases have, using the Catalan number C<sub>k+1</sub>.</p>',
         '''
def trees(k):
    # your code here
    pass
''', [('trees(1)', 2), ('trees(2)', 5), ('trees(3)', 14), ('trees(6)', 429)],
         '''
from math import comb

def trees(k):
    n = k + 1
    return comb(2 * n, n) // (n + 1)
''', 'C(n) = comb(2n, n) // (n + 1).', '<p>Six phrases already give 429 trees. A parser cannot list them all for long sentences, which is why chart parsing (chapter 5.5) shares work between trees.</p>')
K.assign('lesk', 'm', 'Simplified Lesk',
         '<p>Write <code>lesk(sentence, senses, stop)</code>. <code>senses</code> maps a sense name to a gloss string. Lower case the sentence, split on spaces, drop words in <code>stop</code>, and return the sense with the largest overlap. On a tie return the sense that comes first in the dictionary.</p>',
         '''
def lesk(sentence, senses, stop):
    # your code here
    pass
''', [("lesk('I fished from the river bank', {'money': 'cash loan account', 'river': 'river water fish'}, {'i', 'the', 'from'})", 'river'),
      ("lesk('my loan from the bank', {'money': 'cash loan account', 'river': 'river water fish'}, {'my', 'the', 'from'})", 'money'),
      ("lesk('a bank', {'money': 'cash', 'river': 'water'}, {'a'})", 'money')],
         '''
def lesk(sentence, senses, stop):
    words = {w for w in sentence.lower().split() if w not in stop}
    best, best_score = None, -1
    for sense, gloss in senses.items():
        score = len(words & set(gloss.split()))
        if score > best_score:
            best, best_score = sense, score
    return best
''', 'Use a set intersection and keep the best score seen so far. Use a strict greater than so the first sense wins ties.',
         '<p>The third test has no overlap at all, so the first sense is returned. Real systems fall back to the most frequent sense, which is a strong baseline.</p>')
K.assign('attach', 'm', 'Decide an attachment from counts',
         '<p>Write <code>attach(cv, cn)</code> that returns <code>\'verb\'</code> when cv ÷ (cv + cn) is at least 0.5 and <code>\'noun\'</code> otherwise. If both counts are 0 return <code>\'noun\'</code> (the right association default).</p>',
         '''
def attach(cv, cn):
    # your code here
    pass
''', [('attach(60, 25)', 'verb'), ('attach(5, 80)', 'noun'), ('attach(10, 10)', 'verb'), ('attach(0, 0)', 'noun')],
         '''
def attach(cv, cn):
    if cv + cn == 0:
        return 'noun'
    return 'verb' if cv / (cv + cn) >= 0.5 else 'noun'
''', 'Handle the zero total first to avoid dividing by zero.', '<p>Falling back to low attachment when there is no evidence is exactly the old right association heuristic.</p>')

K.must('Two kinds', 'Lexical: one word, several meanings (bank, over). Structural: one string, several trees (telescope).')
K.must('Word types', 'Homonymy (unrelated meanings), polysemy (related senses), homophones (same sound), homographs (same spelling).')
K.must('Lesk', 'Pick the sense whose gloss shares most words with the context. A counting version of Firth.')
K.must('Catalan growth', 'A verb, object and k prepositional phrases have C(k + 1) trees: 2, 5, 14, 42, 132.')
K.must('Resolution', 'Rules (right association), treebank statistics (lexical association), contextual neural models. Ask when the cost of a wrong guess is high.')
K.must('Lecture examples', 'I sat near a bank. The cat jumped over the wall. John saw Mary with a telescope. Understands you like your mother. Copy the local patient files.')

T = K.topic(
    slug='ambiguity', topic='ambiguity', step=(1, 'Language and meaning', 'nlp-language', 'What language is, why it is ambiguous, and what it would mean for a machine to understand it.', 'School and college'),
    title='Ambiguity: why language is hard for machines', short='Ambiguity', badge='1.2', minutes=35,
    lead='One word with two meanings, one sentence with two trees. See how the lecture examples break apart, count how fast the readings grow, and try the methods machines use to choose.',
    desc='Lexical and structural ambiguity, homonymy, polysemy, homophones, word sense disambiguation with Lesk, prepositional phrase attachment, Catalan numbers, the 1985 advert, and rule based, statistical and neural resolution.',
    summary='Lexical against structural ambiguity, the Lesk method, PP attachment, Catalan growth of parse trees and how machines resolve ambiguity.',
    keywords=['ambiguity', 'lexical ambiguity', 'structural ambiguity', 'word sense disambiguation', 'Lesk', 'PP attachment', 'Catalan numbers', 'homonymy', 'polysemy', 'telescope'],
    recap='<p>Ambiguity comes from single words (lexical) or from grouping (structural), and the readings multiply quickly. Machines choose with overlaps, counts or context vectors, and a careful system asks when it cannot be sure.</p>')
