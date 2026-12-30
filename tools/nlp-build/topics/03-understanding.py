# Chapter 1.3: can machines understand language. Source: lecture 2 and 3 (Marr's tri-level hypothesis and the robot
# fly activity, the four camps of AI, the Turing test and its problems, qualia, the Total Turing Test, NLP against CL
# against NLU, ELIZA and SHRDLU, building blocks of NLU, metrics including BLEU, surprisal and dependency length,
# Firth and Shannon, the octopus test, Ettinger, and the NLP trinity) plus lecture 1 (symbol grounding, Chinese room).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('metrics', r'''
# Precision, recall and F1 for a tiny named entity tagger
gold = {"Ram", "Jodhpur", "IIT"}            # entities a person marked
pred = {"Ram", "Jodhpur", "Monday"}         # entities the system found

tp = len(gold & pred)                       # found and correct
fp = len(pred - gold)                       # found but wrong
fn = len(gold - pred)                       # missed
precision = tp / (tp + fp)
recall = tp / (tp + fn)
f1 = 2 * precision * recall / (precision + recall)
print("tp, fp, fn =", tp, fp, fn)
print("precision =", round(precision, 3), " recall =", round(recall, 3), " F1 =", round(f1, 3))
''')

K.code('deplen', r'''
# Total dependency length: add the distance from every word to its head
words = ["John", "gave", "Mary", "a", "book"]
heads = [2, 0, 2, 5, 2]          # 1 based position of each head, 0 marks the root

total = 0
for i, h in enumerate(heads, start=1):
    if h:
        d = abs(i - h)
        total += d
        print(f"{words[i-1]:5} -> {words[h-1]:5} distance {d}")
print("total dependency length =", total)
''')

K.lesson('marr', 'Marr\'s three levels and the robot that flies', f'''
<h3>Three people look at a mill</h3>
<p>Three people are standing in front of an old watermill. The first asks: &ldquo;What is it for?&rdquo; It makes flour out of grain. The second asks: &ldquo;How does it do it?&rdquo; The grain runs between two stones, the upper one turns, and the flour comes out at the edge. The third knocks on the wood: &ldquo;What is it made of?&rdquo; Oak, iron and a stream.</p>
<p>All three are talking about the same mill, and none of the answers can replace another. You can know every cogwheel and still not know that this is about bread. And you can want bread and have no idea how to build a mill.</p>
<p>David Marr wrote this down for the brain and for computers in 1982. He was interested in how we see. In the lecture it becomes the frame for the whole course.</p>
{table(['Level (Marr, 1982)', 'Question', 'What it specifies'], [
    ['1. Computational', 'What and why?', 'The goal of the computation and why it is the right goal'],
    ['2. Algorithmic or representational', 'How?', 'The representation of input and output, and the algorithm that turns one into the other'],
    ['3. Implementational', 'Where?', 'The physical substrate: neurons, gears, silicon']])}
<p>The great question is: can a machine understand language? If thinking is a processing of information, and a computer also processes information, then we can at least ask whether it could do the same. But then we have to say on which of the three floors it is supposed to be the same. The brain is made of cells and the computer of silicon. On the lowest floor they will never be alike. On the top one perhaps.</p>
{steps('Class activity: make a robot fly', [
    'Computational: the goal is flight, so produce an upward force greater than the weight (more than 9.8 newtons for every kilogram).',
    'Algorithmic: flap the wings to make thrust, keep a streamlined body, run a control loop of ground, climb, balance, descend, ground.',
    'Implementational: wings, motors, light materials and sensors.',
    'Design runs top down. "Flap" in level 2 already predicts that level 3 needs a wing. Validation runs bottom up: a wing that flaps confirms the algorithm and the goal.'])}
<p>In class people were asked to make a robot fly. Look at how it goes from top to bottom. First what is wanted: a force that is greater than the weight. Then how: with wings that beat, for instance. If this is what you decide on, you already know that you will need something like a wing at the bottom. An aeroplane has the same goal and a completely different way.</p>
<p>If you want to check whether it is right, you go in the other direction. The wing beats, so the plan works, so it flies. Designing goes down, checking goes up.</p>
<p>Marr himself took a cash register as an example. It is supposed to add up. It does this in columns with a carry. And inside there used to be cogwheels, and today there are transistors. Whoever only looks at the cogwheels sees something turning. They won&rsquo;t find out that it is adding up unless somebody has told them what the thing is for.</p>
{note('The professor calls jumping straight to hardware and algorithms "the rush that all computer engineers make". A purely data driven language model is tuned at levels 2 and 3 without a clear level 1 answer to what understanding is.', 'warn')}
<p>This is a warning that is still valid today. With a language model we know the lowest floor exactly and the middle one quite well. What is supposed to be written on the top one, what understanding actually is, is something that nobody has written down in such a way that everybody would agree.</p>
''', kw=['Marr', 'tri-level hypothesis', 'computational level', 'algorithmic level', 'implementational level', 'robot fly', 'cash register', 'information processing', 'reverse engineering cognition'])

K.lesson('turing', 'The Turing test and what it misses', f'''
<h3>The pen friend</h3>
<p>For years somebody writes letters to a pen friend in another country. They have never seen each other. The letters are clever and warm-hearted. One day the question comes up: how do I actually know that there is a person at the other end?</p>
<p>With this thought a famous test begins. But first a look at what is even meant by a machine that thinks. There are four answers in the textbooks, and they fit into a square.</p>
{table(['', 'Like humans', 'Rationally'], [
    ['Thinking', 'Systems that think like humans (Haugeland, Bellman)', 'Systems that think rationally (Charniak and McDermott, Winston)'],
    ['Acting', 'Systems that act like humans (Kurzweil, Rich and Knight)', 'Systems that act rationally (Schalkoff, Luger and Stubblefield)']])}
<p>Read the square with two questions. Is it about what goes on inside, or about what comes out? And is the measure the human being, or what would be reasonable? The two aren&rsquo;t the same. A machine that behaves like a human being would have to miscalculate now and then.</p>
<p>In 1950 Alan Turing chose one of the four fields. He said that the question of whether machines can think is too vague. Let&rsquo;s take one that can be checked. Somebody sits in front of a screen and writes to two others. One is a human being, the other a machine. If they can&rsquo;t tell reliably which is which, the machine has passed. What goes on inside it isn&rsquo;t asked.</p>
<p>It is a clever move, and at the same time it is the point that is criticised. The lecture lists two things.</p>
<ul><li>It can&rsquo;t be repeated properly. One judge is fooled in five minutes, another asks better questions. A measuring device that shows something different for each person who reads it isn&rsquo;t a good one.</li><li>It all takes place in writing. Whether the machine can catch a ball or recognise a face doesn&rsquo;t matter.</li></ul>
<p>A student added a third. Behaviour doesn&rsquo;t say anything about whether it feels like something to be this machine. Philosophers have thought up lovely stories for this. What is it like to be a bat? Or Mary, who knows everything that can be known about colours but has lived in a black and white room all her life. If one day she sees a tomato, does she learn something new? Most people say yes. And then there is something that isn&rsquo;t contained in the knowledge about colours.</p>
<h3>The test for the whole machine</h3>
<p>Stevan Harnad suggested a stricter test. The machine shouldn&rsquo;t only write. It should be in the room with us, see, reach for things and hear. For this it needs seven abilities.</p>
{table(['Capability', 'Why'], [
    ['Natural language processing', 'Talk with the examiner'], ['Knowledge representation', 'Store what it is told'],
    ['Automated reasoning', 'Answer questions and draw conclusions'], ['Machine learning', 'Adapt and find patterns'],
    ['Vision', 'Recognise the examiner\'s actions and objects'], ['Motor control', 'Act on objects when asked'], ['Other senses', 'Hearing, touch, smell']])}
<p>Language is one of the seven. This is also the reason why the course on which these chapters are based deals with seeing and speaking together. Take something as simple as buying a drink from a machine by talking to it. The words, the picture of the row at the top and the hand on the lever all have to come together.</p>
''', kw=['Turing test', 'imitation game', 'operational definition', 'Russell and Norvig', 'four camps of AI', 'qualia', 'hard problem', 'Mary room', 'Total Turing Test', 'Harnad'])

K.lesson('eliza-shrdlu', 'ELIZA and SHRDLU: talking against understanding', f'''
<h3>The good listener and the good assistant</h3>
<p>You know two kinds of people. The one nods, repeats your last words and says: &ldquo;And how did that make you feel?&rdquo; After an hour you feel wonderfully understood, and only on the way home do you notice that they haven&rsquo;t said a thing. The other hardly says anything. But when you say &ldquo;Pass me the small one, no, the other one&rdquo;, you have the right screwdriver in your hand.</p>
<p>Both of these exist as programs. They are more than fifty years old, and nothing explains the difference between talking and understanding better.</p>
{viz('eliza')}
<p>ELIZA came into being in 1966. Joseph Weizenbaum had it play a therapist. Type in the first sentence and see what happens. The program looks for a pattern that it knows. It finds &ldquo;my&rdquo;, swaps &ldquo;me&rdquo; for &ldquo;you&rdquo;, and puts your own words into a ready-made sentence. That is all.</p>
<p>Then type &ldquo;My dog died yesterday&rdquo;. The answer sounds sympathetic. The program doesn&rsquo;t know what a dog is, or what yesterday is, or what dying is. Now switch off the swapping of the pronouns, and the magic is gone in a moment.</p>
<p>What is remarkable about it isn&rsquo;t the program but the people. They poured out their hearts to it. Weizenbaum&rsquo;s own secretary is said to have asked him to leave the room so that she could talk to it alone. This inclination of ours to see somebody behind smooth sentences is still called the ELIZA effect. Remember it for the next time that a chatbot is nice to you.</p>
{viz('blocks')}
<p>SHRDLU came a few years later, by Terry Winograd. It lived in a tiny world of blocks and pyramids. Tell it to grasp the pyramid. There are two. It doesn&rsquo;t guess but asks which one you mean. Then type &ldquo;Grasp the blue pyramid&rdquo;, and it reaches for it. Ask for a purple block, and it says honestly that it can&rsquo;t see one.</p>
{table(['', 'ELIZA (1966)', 'SHRDLU (about 1970)'], [
    ['Creator', 'Joseph Weizenbaum, MIT', 'Terry Winograd, MIT'],
    ['Pipeline', 'Language → pattern match → response', 'Language → world model → reasoning → action → response'],
    ['Grounding', 'None, text in and text out', 'In a simulated micro world'],
    ['Domain', 'General chat', 'Blocks world only'],
    ['Lesson', 'Fluent is not understanding', 'Language can be procedure tied to knowledge and action, at small scale']])}
<p>Go through the row with the grounding. With ELIZA words lead to words. With SHRDLU a word leads to a block. &ldquo;Pyramid&rdquo; isn&rsquo;t a pattern of letters for it but something it can grasp, that is in the way or that nothing can be stacked on. That is why it can say &ldquo;I can&rsquo;t&rdquo; and mean it.</p>
{note('SHRDLU\'s "OK" matters because it reports that a grounded action was carried out, closing the loop between language and behaviour.', 'tip')}
<p>But then came the disappointment. Its world was as large as a table. Every attempt to do the same for the real world, with doors, friendships and tax returns, got stuck. There is simply too much to write down. So since then we have had to choose: something that can talk about everything and understands nothing, or something that understands and can only talk about blocks. Today&rsquo;s models have made this choice less clear, and the argument about it is all the livelier.</p>
''', kw=['ELIZA', 'Weizenbaum', 'Rogerian', 'pattern matching', 'ELIZA effect', 'SHRDLU', 'Winograd', 'blocks world', 'grounding', 'declarative and procedural knowledge'])

K.lesson('building', 'NLP, CL and NLU, and how systems are measured', f'''
<h3>Baking a cake or understanding dough</h3>
<p>One person wants the cake to be good. Another wants to know why dough rises. They stand in the same kitchen, use the same flour and read partly the same books. And still they would each say of the other that they do something different.</p>
{table(['Field', 'Orientation', 'Goal'], [
    ['NLP', 'Engineering, application driven', 'Build tools: search, speech to text, translation, sentiment'],
    ['Computational linguistics', 'Science, theory driven', 'Model the human cognitive system for language'],
    ['NLU', 'The shared end goal', 'A system that really understands, built from description to representation to evaluation']])}
<p>The course uses all three names, and often the same methods are behind them. If somebody asks you in an exam what the difference is, don&rsquo;t answer with the methods but with the goal: a tool, a theory, or real understanding.</p>
<h3>What you need for it</h3>
<p>To build something with language, you need three things. First, text to which somebody has added something, for instance which word is a verb. This is called an annotated corpus. For many languages there is a common scheme for it, Universal Dependencies. Second, a model, written by hand or learned from the text. And third, a way of finding out whether it is any good.</p>
<p>The third is underestimated. So let&rsquo;s spend a moment on it.</p>
{fxs(
    fx('Precision, recall, F1', 'P = ' + frac('TP', 'TP + FP') + ', R = ' + frac('TP', 'TP + FN') + ', F1 = ' + frac('2PR', 'P + R'), 'Precision: how much of what you found is right. Recall: how much of the truth you found.', key=True),
    fx('BLEU', 'BLEU = BP · exp(Σ<sub><i>n</i></sub> <i>w</i><sub><i>n</i></sub> log <i>p</i><sub><i>n</i></sub>)', '<i>p</i><sub><i>n</i></sub> is clipped n-gram precision, BP = 1 if <i>c</i> &gt; <i>r</i>, else e<sup>1 − <i>r</i>/<i>c</i></sup>. Papineni et al. 2002.', key=True),
    fx('Surprisal', 'S(<i>w</i>) = −log<sub>2</sub> P(<i>w</i> | context)', 'Surprising words take longer to read (Hale 2001, Levy 2008).'),
    fx('Dependency length', 'DL = Σ<sub><i>i</i></sub> |<i>i</i> − head(<i>i</i>)|', 'Human sentences keep related words close (Gibson 2000).'))}
<p>For the first formula imagine a dog that has been trained to look for truffles. Precision asks: of all the places where it scratched, how many had a truffle? Recall asks: of all the truffles in the wood, how many did it find? A dog that only scratches once and is right is very precise and useless. A dog that digs up the entire wood finds everything and is no use either. F1 is only high if both are good.</p>
{code('metrics')}
<p>Three names should have been found, and the program found three. Two were right. One was wrong, &ldquo;Monday&rdquo; isn&rsquo;t a name. One was missed. That makes two thirds both times, and so F1 is two thirds as well.</p>
{viz('bleu')}
<p>BLEU does something similar for translations. It counts how many words and word pairs of the machine are also in a human translation. Try &ldquo;the the the the the the&rdquo;. Without the trick of clipping it would be a perfect result, because each word does occur. And then type a correct sentence with different words. It gets few points. The measure doesn&rsquo;t know that &ldquo;sitting on the rug&rdquo; means nearly the same. Keep this in mind when you read of a BLEU of 40 somewhere.</p>
<h3>Do people find it hard as well</h3>
<p>The other kind of measure doesn&rsquo;t ask whether something is right but whether the model finds the same things difficult as we do.</p>
{viz('surprisal')}
<p>&ldquo;Apples and ...&rdquo; You expect oranges. If oranges come, you read on without noticing. If coconut comes, you hesitate for a tiny moment, and this can be measured with a camera pointed at the eyes. The number behind it is called surprisal. The rarer something is at this point, the more bits it has. In the animation oranges with one half have exactly one bit. Coconut with a twentieth has a little over four.</p>
{code('deplen')}
<p>The last measure looks at how far apart words are that belong together. In &ldquo;John gave Mary a book&rdquo; only the book is three steps away from the verb, the rest are right beside it. Together that makes six. People build their sentences in such a way that this sum stays small. Otherwise you would have to hold too much in your head at once.</p>
''', kw=['NLP vs CL vs NLU', 'computational linguistics', 'corpus', 'annotation', 'Universal Dependencies', 'precision', 'recall', 'F1', 'BLEU', 'brevity penalty', 'surprisal', 'dependency length', 'cognitive metrics'])

K.lesson('form-meaning', 'Can form alone give meaning?', f'''
<h3>The dictionary in a foreign language</h3>
<p>Imagine you are locked in a library in a country whose language you can&rsquo;t speak. No pictures, nobody to ask. There is a thick dictionary. You look up a word and find ten others that explain it. You don&rsquo;t know any of them. So you look up these ten. After a year you know exactly which words often stand next to each other. You could even put together sentences that look right. Would you know what a single one means?</p>
<p>This is about the most exciting question in the field. Is it enough to have read an endless amount of text?</p>
<h3>What speaks for it</h3>
<p>Firth said in 1957 that you know a word by the company it keeps. This has turned out to be amazingly true. Words with similar neighbours really do have similar meanings, and everything that you will learn about word vectors rests on it. Shannon showed that you can calculate with information without asking about its meaning. And the models that were built from these two ideas write letters, explain jokes and pass exams. That is quite a lot for something that supposedly doesn&rsquo;t understand anything.</p>
<h3>What speaks against it</h3>
<p>First, the amount. A child learns to speak with a tiny fraction of the text. And for most languages in the world there isn&rsquo;t even that much on the internet.</p>
<p>Then there is the story of the octopus, which Bender and Koller told in 2020. Two people are living on two islands and talk through a cable at the bottom of the sea. An octopus listens in. It doesn&rsquo;t understand anything, but it notices what usually comes after what. One day it cuts the cable and answers itself. For a long time it goes well. Then one of them writes: &ldquo;A bear is attacking me! I&rsquo;ve only got sticks. How do I make a weapon out of them?&rdquo; The octopus has never seen a bear or a stick. It will answer something that sounds suitable. It won&rsquo;t help.</p>
<p>Allyson Ettinger tested a well-known model, BERT, with sentences from psychology. &ldquo;A robin is a ...&rdquo; It said bird. &ldquo;A robin is not a ...&rdquo; It said bird. The little word &ldquo;not&rdquo;, on which everything depends, had hardly left a trace.</p>
<p>And finally two old thoughts. Harnad&rsquo;s is the one with the dictionary: if words are only explained by words, at some point one of them has to touch the ground. Searle&rsquo;s is the Chinese room. Somebody who can&rsquo;t speak a word of Chinese sits in it with a thick rule book. Slips come in, slips go out, and from the outside it looks as if somebody in there could speak perfect Chinese.</p>
<p>One more practical point: what is rare tells us the most, and it is precisely what is rare that a program which learns by counting sees least often.</p>
<h3>Three axes on which every task lies</h3>
<p>The lecture closes with a picture that will help you to sort things later. Every task has a place on three axes. Which language? Hindi, Marathi, English, French. Which problem? From the parts of words to whole conversations, and it gets harder and harder. And which method? If you have solved it at one point, you haven&rsquo;t automatically solved it at another. A program that recognises verbs in English knows nothing about Marathi.</p>
{ladder(
    '<p>A parrot can repeat words without knowing what they mean. A computer that copies patterns from text may also sound clever without understanding. To understand, words must connect to real things and real goals.</p>',
    '<p>Processing maps input text to output text with learned statistics. Understanding also links symbols to referents and intentions. ELIZA processes. SHRDLU understands a little, inside its blocks world.</p>',
    '<p>The debate maps onto Marr: large models are optimised at the algorithmic level with a proxy goal (next token prediction) whose relation to the computational level goal (meaning, intent) is unclear. Diagnostic suites such as Ettinger\'s test specific competences rather than overall scores.</p>',
    '<p>Open questions include whether distributional signals implicitly encode reference, how multimodal and embodied training changes grounding, how to learn from rare but informative events, and how to evaluate understanding when benchmarks leak into training data.</p>')}
<h3>A second example: the parrot of Funchal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small bar by the harbour of Funchal on Madeira there lives a grey parrot. It belongs to Fernanda. It has been sitting beside the counter for twelve years, and it can talk. When somebody comes in, it says &ldquo;Good morning, rain again?&rdquo; When somebody gets out their purse, it says &ldquo;That&rsquo;s all right.&rdquo; Tourists love it.</p>
<p>One afternoon Duarte is sitting there, a student who comes from the village up on the hill and is preparing for an exam. &ldquo;He understands everything,&rdquo; says an old man beside him. &ldquo;Watch.&rdquo; The door opens, somebody comes in, soaking wet. &ldquo;Good morning, rain again?&rdquo; says the parrot. Everybody laughs.</p>
<p>Duarte becomes curious. He goes out and comes in again. The sun has just come through. &ldquo;Good morning, rain again?&rdquo; He takes his purse out of his pocket and puts it back without paying. &ldquo;That&rsquo;s all right.&rdquo; Fernanda looks up from the glasses. &ldquo;Hey,&rdquo; she says. She doesn&rsquo;t mean the parrot.</p>
<p>&ldquo;He knows what fits,&rdquo; says Duarte. &ldquo;He doesn&rsquo;t know what it means.&rdquo; &ldquo;And where&rsquo;s the difference?&rdquo; asks the old man. &ldquo;It always fits.&rdquo; Duarte thinks about it. He finds that this isn&rsquo;t such a bad question.</p>
<p>Then a glass falls over. Beer runs across the counter towards the old man&rsquo;s hat. &ldquo;Fernanda, a cloth!&rdquo; he calls. The parrot says &ldquo;Cheers.&rdquo; Fernanda&rsquo;s little daughter, who is three and can hardly say whole sentences, slides down from her stool, fetches the cloth and gives it to him.</p>
<p>&ldquo;There,&rdquo; says Duarte. The old man wipes his hat. He looks at the parrot for a while and then at the girl. &ldquo;But he&rsquo;s got the better pronunciation,&rdquo; he says.</p>
<h3>A wrong belief: either it understands or it doesn&rsquo;t</h3>
<p>The argument is usually carried on as if there were a switch. But think of yourself. Do you understand how a fridge works? A little. You know that it gets cold inside and warm at the back. A technician understands more, a physicist something different. Understanding has degrees and sides. SHRDLU understood blocks. ELIZA nothing. A large model of today connects words with thousands of others and sometimes with pictures as well. It is more useful to ask: what exactly can it do, with which questions does it fail, and does it matter for what I want to use it for? You can test that. The switch you can&rsquo;t.</p>
<h3>What you should take with you</h3>
<p>You can look at everything that processes information from three heights: what for, how, and out of what. Turing only looks at behaviour, and this is the strength and the weakness of his test. ELIZA shows that smooth talk isn&rsquo;t yet understanding, and SHRDLU that real understanding succeeded in a tiny world. You measure how good something is with precision, recall and BLEU, and how human with surprisal and distance. Whether meaning can come from text alone is an open question. You now know the best arguments on both sides.</p>
<p>Something for today: ask a chatbot something for which you have to have touched something. For example, whether a wet bar of soap can be stacked on a ball. Look not only at whether the answer is right but also at how it could have come about.</p>
''', kw=['Firth', 'distributional hypothesis', 'Shannon information', 'octopus test', 'Bender and Koller', 'Ettinger', 'negation', 'symbol grounding', 'Chinese room', 'NLP trinity', 'coreference', 'low resource'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which of Marr\'s levels answers the question "what is the goal and why"?', ['Computational', 'Algorithmic', 'Implementational', 'None'], 0,
       'The top level.', 'The computational level states the goal and the logic of the strategy.')
K.quiz('e', 'ELIZA produced its replies by', ['Deep semantic analysis', 'Keyword pattern matching and templates', 'A world model', 'Neural networks'], 1,
       'Remember the pronoun swap.', 'It matched keywords, swapped pronouns and filled templates. No meaning was represented.')
K.quiz('e', 'The Turing test judges a machine by', ['Its hardware', 'Whether a judge can tell it from a person in text conversation', 'Its accuracy on a benchmark', 'Its speed'], 1,
       'An operational definition.', 'Intelligence is defined by indistinguishable behaviour in a text chat.')
K.quiz('m', 'What does SHRDLU do that ELIZA cannot?', ['Use capital letters', 'Ground words in a world model, reason and act', 'Talk about mothers', 'Run faster'], 1,
       'Think of the blocks.', 'SHRDLU links phrases to objects, plans and moves them, and asks when a reference is ambiguous.')
K.quiz('m', 'Which is the engineering, application driven field?', ['Computational linguistics', 'NLP', 'Phonology', 'Philosophy of mind'], 1,
       'Search, translation, speech to text.', 'NLP builds tools. CL models the human language system. NLU is the shared goal.')
K.quiz('m', 'Which is a cognitive metric rather than a performance metric?', ['F1', 'Accuracy', 'Surprisal', 'BLEU'], 2,
       'Which one links to reading times?', 'Surprisal relates to human processing difficulty, measured for example with eye tracking.')
K.quiz('m', 'BLEU\'s brevity penalty exists because', ['Long outputs are always wrong', 'Precision alone rewards very short safe outputs', 'References are short', 'It speeds up scoring'], 1,
       'What if the output is just "the"?', 'A tiny output can have perfect precision. The penalty e^(1 − r/c) lowers the score when c is shorter than r.')
K.quiz('h', 'The octopus test argues that', ['Octopuses are intelligent', 'A system trained only on linguistic form cannot learn meaning, which needs links to referents and intent', 'BLEU is flawed', 'Data is never useful'], 1,
       'Bender and Koller, 2020.', 'The octopus masters the statistics of the messages but has never touched a coconut or a bear.')
K.quiz('h', 'Ettinger found that BERT was largely insensitive to', ['Spelling', 'Negation', 'Punctuation', 'Word length'], 1,
       'A robin is (not) a ...', 'Its completions barely changed when "not" was added, a failure a system that understood would not make.')
K.quiz('h', 'Which capability is NOT on the Total Turing Test list?', ['Vision', 'Motor control', 'Knowledge representation', 'Quantum computing'], 3,
       'Seven capabilities, all about perceiving, knowing and acting.', 'NLP, knowledge representation, reasoning, learning, vision, motor control and other senses.')
K.quiz('x', 'In Marr\'s terms, the main critique of pure next word prediction models is that', ['They are slow at level 3', 'They are optimised at levels 2 and 3 without a clear level 1 account of what understanding is', 'They lack level 2', 'They use the wrong hardware'], 1,
       'Which level asks "why this goal"?', 'Next word prediction is a proxy goal. Whether it is the right computational goal for understanding is not argued.')
K.quiz('x', 'The NLP trinity says a solution at one point does not transfer for free. Which change moves along the problem axis?', [
    'From Hindi to French', 'From POS tagging to coreference resolution', 'From HMM to CRF', 'From GPU to CPU'], 1,
    'The three axes are language, problem and algorithm.', 'Morphology, POS tagging, chunking, parsing, semantics and discourse are steps along the problem axis.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A tagger finds 8 entities, 6 of them correct. What is its precision?', '0.75', 'Correct found ÷ all found.',
       ['TP = 6, everything found = 8.', eq('P = 6 ÷ 8 = 0.75'), 'Three quarters of what it reports is right.'], check=0.75)
K.calc('e', 'There are 10 true entities and the tagger finds 6 of them. What is its recall?', '0.6', 'Correct found ÷ all true.',
       ['TP = 6, true entities = 10.', eq('R = 6 ÷ 10 = 0.6'), 'It misses 4 of the 10.'], check=0.6)
K.calc('m', 'With precision 0.75 and recall 0.6, what is F1? Give three decimals.', '0.667', 'F1 = 2PR ÷ (P + R).',
       ['2 × 0.75 × 0.6 = 0.9.', 'P + R = 1.35.', eq('F1 = 0.9 ÷ 1.35 ≈ 0.667')], check=0.9 / 1.35, tol=0.0005)
K.calc('e', 'P(oranges | apples and) = 0.5. What is its surprisal in bits?', '1', 'S = −log<sub>2</sub> P.',
       ['log<sub>2</sub> 0.5 = −1.', eq('S = −(−1) = 1 bit'), 'An even chance carries exactly one bit.'], check=1)
K.calc('m', 'P(coconut | apples and) = 0.05. What is its surprisal? Give two decimals.', '4.32', 'S = −log<sub>2</sub> 0.05.',
       ['log<sub>2</sub> 0.05 = ln 0.05 ÷ ln 2 = −2.9957 ÷ 0.6931.', '≈ −4.3219.', eq('S ≈ 4.32 bits'), 'Over four times the surprisal of "oranges".'], check=4.3219, tol=0.005)
K.calc('m', 'Candidate "the the the the" against reference "the cat is on the mat". What is the clipped unigram precision?', '0.5', '"the" appears twice in the reference.',
       ['The candidate has 4 unigrams, all "the".', 'Clip the count of "the" to its reference count, 2.', eq('p<sub>1</sub> = 2 ÷ 4 = 0.5')], check=0.5)
K.calc('m', 'A candidate has 4 words and the closest reference has 6. What is the brevity penalty? Give four decimals.', '0.6065', 'BP = e<sup>1 − r/c</sup> when c ≤ r.',
       ['r ÷ c = 6 ÷ 4 = 1.5.', '1 − 1.5 = −0.5.', eq('BP = e<sup>−0.5</sup> ≈ 0.6065')], check=0.6065, tol=0.00006)
K.calc('h', 'BLEU with N = 2, BP = 1, p<sub>1</sub> = 0.8 and p<sub>2</sub> = 0.45. Give three decimals.', '0.6', 'Geometric mean of the two precisions.',
       ['Uniform weights 1/2 each.', 'exp(0.5 ln 0.8 + 0.5 ln 0.45) = √(0.8 × 0.45).', eq('√0.36 = 0.6'), 'BLEU = 1 × 0.6 = 0.600.'], check=0.6)
K.calc('h', 'For "John gave Mary a book" with heads John→gave, Mary→gave, a→book, book→gave, what is the total dependency length?', '6', 'Add |position − head position| for every word except the root.',
       ['Positions: John 1, gave 2, Mary 3, a 4, book 5.', 'Distances: John |1 − 2| = 1, Mary |3 − 2| = 1, a |4 − 5| = 1, book |5 − 2| = 3.', eq('DL = 1 + 1 + 1 + 3 = 6')], check=6)
K.calc('x', 'A model gives P = 0.25 to each of 4 possible next words. What is the average surprisal (entropy) in bits?', '2', 'Every word has the same surprisal.',
       ['Each surprisal is −log<sub>2</sub> 0.25 = 2 bits.', 'The average of four equal values is that value.', eq('H = 4 × 0.25 × 2 = 2 bits')], check=2)
K.calc('x', 'Two judges each guess "human or machine" for 100 chats. A machine passes if judges are right at most 55% of the time. Judge A is right 52 times and judge B 61 times. How many judges did the machine fool by this rule?', '1', 'Compare each score with 55.',
       ['Judge A: 52 ≤ 55, fooled.', 'Judge B: 61 &gt; 55, not fooled.', eq('fooled judges = 1'), 'The same machine passes with one judge and fails with another, which is the reproducibility problem of the Turing test.'], check=1)

# ---------------------------------------------------------------- assignments
K.assign('prf', 'e', 'Precision, recall and F1',
         '<p>Write <code>prf(gold, pred)</code> for two sets. Return <code>[precision, recall, f1]</code>, each rounded to 3 decimals. If a denominator is 0, use 0 for that value.</p>',
         '''
def prf(gold, pred):
    # your code here
    pass
''', [("prf({'Ram', 'Jodhpur', 'IIT'}, {'Ram', 'Jodhpur', 'Monday'})", [0.667, 0.667, 0.667]), ("prf({'a', 'b'}, {'a'})", [1.0, 0.5, 0.667]), ("prf({'a'}, set())", [0, 0.0, 0])],
         '''
def prf(gold, pred):
    tp = len(gold & pred)
    p = tp / len(pred) if pred else 0
    r = tp / len(gold) if gold else 0
    f = 2 * p * r / (p + r) if p + r else 0
    return [round(p, 3), round(r, 3), round(f, 3)]
''', 'tp is the size of the intersection.', '<p>An empty prediction has undefined precision. Libraries such as scikit-learn report 0 and warn, which is the same choice made here.</p>')
K.assign('bleu1', 'm', 'Clipped unigram precision',
         '<p>Write <code>p1(candidate, references)</code>. Both are strings of words separated by spaces, <code>references</code> is a list. Count each candidate word at most as many times as it appears in the reference where it appears most. Return matches ÷ candidate length, rounded to 4 decimals.</p>',
         '''
def p1(candidate, references):
    # your code here
    pass
''', [("p1('the the the the', ['the cat is on the mat'])", 0.5), ("p1('the cat is on the mat', ['there is a cat on the mat', 'the cat sat on the mat'])", 1.0),
      ("p1('a dog barked', ['the cat sat'])", 0.0)],
         '''
def p1(candidate, references):
    c = candidate.split()
    match = 0
    for w in set(c):
        best = max(r.split().count(w) for r in references)
        match += min(c.count(w), best)
    return round(match / len(c), 4)
''', 'Loop over the distinct candidate words, clip each count, and add.', '<p>This is p<sub>1</sub> of BLEU. The full score multiplies the geometric mean of p<sub>1</sub> to p<sub>4</sub> by the brevity penalty.</p>')
K.assign('deplen', 'm', 'Total dependency length',
         '<p>Write <code>dep_length(heads)</code>. <code>heads[i]</code> is the 1 based position of the head of word <code>i + 1</code>, or 0 for the root. Return the sum of |position − head| over all non root words.</p>',
         '''
def dep_length(heads):
    # your code here
    pass
''', [('dep_length([2, 0, 2, 5, 2])', 6), ('dep_length([0])', 0), ('dep_length([2, 0, 2])', 2), ('dep_length([4, 4, 4, 0])', 6)],
         '''
def dep_length(heads):
    return sum(abs(i - h) for i, h in enumerate(heads, start=1) if h)
''', 'Use enumerate with start=1 and skip the root.', '<p>Comparing this sum for real sentences and for shuffled ones shows the dependency locality effect from the lecture.</p>')

K.must('Marr', 'Computational (what and why), algorithmic (how, representation), implementational (where). Design top down, validate bottom up.')
K.must('Turing test', 'Operational, text only, not reproducible. Qualia are outside it. The Total Turing Test adds perception and action, seven capabilities.')
K.must('ELIZA and SHRDLU', 'ELIZA: keyword patterns, no understanding. SHRDLU: world model, reasoning, action and clarifying questions in a blocks world.')
K.must('Fields and pipeline', 'NLP builds tools, CL models cognition, NLU is the shared goal. Corpus and annotation, model, then validation.')
K.must('Metrics', 'P = TP ÷ (TP + FP), R = TP ÷ (TP + FN), F1 = 2PR ÷ (P + R). BLEU = BP · exp(Σ w log p). Surprisal −log₂ P. Dependency length.')
K.must('Form against meaning', 'Firth and Shannon support data. The octopus test, Ettinger, symbol grounding and the Chinese room warn that form is not meaning.')

T = K.topic(
    slug='machine-understanding', topic='understanding', step=(1, 'Language and meaning', 'nlp-language', 'What language is, why it is ambiguous, and what it would mean for a machine to understand it.', 'School and college'),
    title='Can machines understand language?', short='Machine understanding', badge='1.3', minutes=45,
    lead='Use Marr\'s three levels to frame the question, see why the Turing test is not enough, chat with an ELIZA and command a tiny SHRDLU, then learn how NLU systems are built and measured and why form alone may not give meaning.',
    desc='Marr\'s tri-level hypothesis, the Turing test and the Total Turing Test, qualia, ELIZA and SHRDLU, NLP against CL against NLU, corpora and annotation, precision, recall, F1, BLEU, surprisal, dependency length, the octopus test, Ettinger and the NLP trinity.',
    summary='Marr\'s levels, Turing and Total Turing tests, ELIZA against SHRDLU, how NLU systems are built and scored, and the debate on form and meaning.',
    keywords=['natural language understanding', 'Marr', 'Turing test', 'ELIZA', 'SHRDLU', 'BLEU', 'F1', 'surprisal', 'octopus test', 'symbol grounding', 'NLP trinity'],
    recap='<p>Fluent output is not proof of understanding. Marr asks for the goal first, the Total Turing Test asks for perception and action, SHRDLU shows grounding at small scale, and metrics from F1 to surprisal measure different things.</p>')
