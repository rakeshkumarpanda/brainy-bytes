# Chapter 4.4: the SRILM toolkit and assignment 2. Source: lecture 8 (slides 78 to 85: the SRILM workflow, the count
# file and the ARPA file of the toy corpus, reading the -debug 2 output, the default Good-Turing and Katz smoothing,
# in-class activity 2 on the Brown corpus) and the submitted answers of assignment 2 (unk and addsmooth, five
# smoothing methods as bigram and trigram, punctuation and stop word removal, the search over k and lambda).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('arpa', r'''
# Write the unigram part of an ARPA file by hand for the toy corpus (no smoothing)
from collections import Counter
from math import log10
corpus = ["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"]
c = Counter(w for line in corpus for w in line.split() + ["</s>"])
N = sum(c.values())

print("\\data\\")
print("ngram 1=" + str(len(c) + 2))           # + <s> and <unk>
print()
print("\\1-grams:")
print("-99\t<s>")                              # never predicted, so log 0
for w, n in sorted(c.items()):
    print(f"{log10(n / N):.7f}\t{w}")
print("-99\t<unk>")                            # count 0 without -addsmooth
''')

K.code('debug', r'''
# Read the per word lines of "ngram -ppl test.txt -debug 2" and add them up again
out = """p( Sam | <s> ) = [2gram] 0.6 [ -0.221849 ]
p( I | Sam ) = [2gram] 0.6 [ -0.221849 ]
p( do | I ) = [2gram] 0.2 [ -0.69897 ]
p( I | do ) = [2gram] 0.5 [ -0.30103 ]
p( like | I ) = [2gram] 0.4 [ -0.39794 ]
p( </s> | like ) = [2gram] 0.666667 [ -0.176091 ]"""

total = 0.0
for line in out.splitlines():
    total += float(line.split("[")[-1].split("]")[0])
words = 5
print("logprob =", round(total, 5))
print("ppl =", round(10 ** (-total / (words + 1)), 5), " ppl1 =", round(10 ** (-total / words), 5))
''')

K.code('compare', r'''
# Assignment 2: rank the five smoothing methods by bigram and trigram perplexity
rows = {"addsmooth 1": (2493.24, 3620.71), "absolute discounting": (391.85, 384.91),
        "Good-Turing": (642.33, 629.24), "Witten-Bell": (396.83, 385.06), "Kneser-Ney": (352.45, 340.18)}

for name, (bi, tri) in sorted(rows.items(), key=lambda kv: kv[1][0]):
    change = 100 * (tri - bi) / bi
    print(f"{name:22s} bigram {bi:8.2f}  trigram {tri:8.2f}  change {change:+.1f}%")
''')

K.lesson('workflow', 'SRILM in three commands', f'''
<h3>The recipe and the kitchen machine</h3>
<p>Somebody who has kneaded dough by hand knows how it has to feel. If they buy a machine after that, they notice straight away when it is too dry. Somebody who has only ever had the machine sees nothing. They press the button, and at the end there is something or other in the bowl.</p>
<p>You have now done everything by hand. You have counted, divided, multiplied and given away a little to the unknown. In this chapter you get the machine. It is called SRILM, and for more than twenty years research groups all over the world have used it to build language models. It does exactly what you have done, only with a million words instead of 22. And because you have the numbers from the small example, you can check whether it does the same as you.</p>
<p>It is used in three commands. You type them in a black window, one after the other. No mouse, no pictures.</p>
{table(['Step', 'Command', 'What it does'], [
    ['1. Count', '<code>ngram-count -text train.txt -order 2 -write train.count</code>', 'Writes every n-gram with its count'],
    ['2. Estimate', '<code>ngram-count -text train.txt -order 2 -lm train.lm -addsmooth 0</code>', 'Turns counts into probabilities and backoff weights, saved as an ARPA file'],
    ['3. Test', '<code>ngram -lm train.lm -ppl test.txt -debug 2</code>', 'Prints each word\'s probability, then logprob, ppl and ppl1']])}
<p>First count. Then make a model out of the counts. Then test the model on a new text. Three steps, three files. The word after the minus sign says what is meant: text is where it reads from, order is how many words long the pieces are, write is where it writes to.</p>
<p>You don&rsquo;t have to put in the signs for beginning and end. The program does it. If you put them in all the same, they are there twice, and the numbers are wrong. This is one of the commonest mistakes in the assignment.</p>
<h3>What is in the files</h3>
<p>The first file is easy to read. One line per piece, and after it how often it occurred. &ldquo;I am 2&rdquo;. You know it already.</p>
<p>The second one looks strange at first. All the numbers are negative. These are the logarithms, to the base ten, because of the small numbers from the last but one chapter. The format is called ARPA after the American authority that paid for it at the time.</p>
{table(['ARPA value', 'Check by hand'], [
    ['−0.6434527 for I, Sam and &lt;/s&gt;', 'log₁₀(5/22)'],
    ['−1.041393 for am and do', 'log₁₀(2/22)'],
    ['−0.8653014 for like', 'log₁₀(3/22)'],
    ['−0.2218488 for &lt;s&gt; Sam and Sam I', 'log₁₀(3/5)'],
    ['−0.1760913 for like &lt;/s&gt;', 'log₁₀(2/3)'],
    ['−99 for &lt;s&gt;', 'The ARPA stand in for log 0. &lt;s&gt; is never predicted.']])}
<p>Take the pocket calculator and check one line. Five divided by 22 is 0.227. The logarithm of that is −0.643. It is in the file. This is a good feeling, and you should give it to yourself. After that you will trust the machine for a different reason than before.</p>
<p>The last line is odd. −99 for the beginning of the sentence. It doesn&rsquo;t mean that it is terribly rare. It means: here I would have had to write minus infinity, and I can&rsquo;t. The beginning of a sentence is never guessed, so it has no chance either.</p>
{code('arpa')}
<p>The program writes the first part of such a file itself. Compare it with the table. In the head of the file it says 8, although we only have six words. The beginning sign and the place card for unknown words are counted as well.</p>
<h3>Reading what comes out</h3>
{viz('ngramlm', test='Sam I do I like\nSam I am', view='srilm')}
<p>Before you look at the output, think for a moment about who is speaking here. It is the finished model, and it is reading a text that it has never seen. At every word it says how surprised it was. As if somebody was reading the newspaper aloud next to you and after every single word murmured &ldquo;I thought so&rdquo; or &ldquo;oh&rdquo;. If you listen to them for a while, you don&rsquo;t only know how good they are at guessing. You also know what they are bad at.</p>
<p>This is what the third command prints. One line per word: what was guessed, what was before it, how long a piece was used, the chance and its logarithm. In the square brackets it says 2gram. This means the pair was found. If it says 1gram there, it had to go one step back. You know this from the last chapter. If you see a lot of 1gram, your training text doesn&rsquo;t fit your test text.</p>
{code('debug')}
<p>Here a small program takes the printed lines and adds up the logarithms once more. −2.01773. Then divided by six and by five, and the same two perplexities come out as in the last line. So the whole of the output hangs together, and nothing in it is secret.</p>
{fxs(
    fx('Flags for smoothing', '-addsmooth k, &nbsp; -cdiscount d, &nbsp; -wbdiscount, &nbsp; -kndiscount, &nbsp; -interpolate', 'Add-k, absolute discounting, Witten-Bell, Kneser-Ney, and making a method interpolated instead of backoff.'),
    fx('Default', 'no flag = Good-Turing discounting with Katz backoff', 'Heard as "good viewing" in the lecture recording.'))}
<p>These little words after the minus are the smoothing methods from the last chapter. If you don&rsquo;t give any, the program takes Good-Turing. You need to know this. Otherwise you write in your report &ldquo;without smoothing&rdquo;, and it isn&rsquo;t true.</p>
{note('If SRILM cannot be installed, NLTK\'s nltk.lm module (MLE, Laplace, KneserNeyInterpolated) reproduces the toy numbers. Check its padding and its token count for perplexity against SRILM\'s ppl and ppl1 before trusting it.', 'tip')}
''', kw=['SRILM', 'ngram-count', 'ngram -ppl', 'debug 2', 'count file', 'ARPA format', 'backoff weight', '-99', 'addsmooth', 'unk flag'])

K.lesson('brown', 'From the toy corpus to the Brown corpus', f'''
<h3>From the paddling pool to the sea</h3>
<p>You have learned to swim in a paddling pool with 22 words. Now it goes out to sea. The Brown corpus has about a million words. In 1961 somebody took 500 pieces from everything that was printed in America that year. Newspapers, prayers, instructions for gardens, crime novels, romances. Each about 2,000 words long. For its time it was enormous. Nowadays your phone could swallow it as a snack.</p>
<p>The mixture is the point of it. If you only take newspapers, your model believes that every person has a function and every sentence a date. The professor said: one part is invented, the other is true. A model has to be able to do both.</p>
<p>It comes already divided into three. A large heap to learn from, a small one to try things out, and one for the exam. You know why from chapter 4.2. If you count on the third heap even once, you have to throw it away.</p>
{steps('A sensible order of work', [
    'Count and estimate on brown-train only. Never let dev or test text into the counts.',
    'Run an unsmoothed bigram on dev and read the OOV and zeroprob counts. They will be large.',
    'Add -unk so unknown words are scored, and a smoothing flag so unseen bigrams get probability.',
    'Compare methods and settings on dev. Pick the best.',
    'Run the chosen model once on test and report that number.'])}
<p>There is one more thing that surprises everybody the first time. In the test text there are lots of words that don&rsquo;t occur in the training text, although that has around a million words. Names of places. The surname of a mayor. An old word for a tool. You know why from chapter 3.1: half of all the words in a text occur only once. If you take a second text of the same kind, it brings its own rare words with it, and most of them are different ones.</p>
<p>Go through these five steps, and in this order. The second is unpleasant, but important. You build the model without any smoothing and look at how many zeros it finds. There are a shocking number. Only then do you know what smoothing is for. Whoever switches it on straight away never sees the problem, and later can&rsquo;t say what the solution is good for.</p>
<p>Somebody asked how long it takes. Half an hour, said the professor. That is true for the typing. Understanding why the numbers are as they are takes longer, and that is the actual assignment.</p>
{note('The professor asked students to do the coding activities with their own hands and not with a chatbot: "knowing is one thing, doing it with your hand is a different experience". The widgets in this chapter show the results so you can check yours, not replace them.', 'tip')}
''', kw=['Brown corpus', 'in-class activity 2', 'train dev test', 'genres', 'OOV', 'smoothing flags'])

K.lesson('a2', 'Assignment 2, question by question', f'''
<h3>Five cooks and the same soup</h3>
<p>Five cooks get the same ingredients. The same carrots, the same water. At the end five quite different soups are on the table. The differences aren&rsquo;t in what they had but in what they did with it.</p>
<p>In the assignment the ingredients are the counts from the Brown corpus. They are the same for all. The five cooks are the five kinds of smoothing. And the taster is the test text.</p>
<h3>Question 1: why everything breaks at the unknown word</h3>
<p>There is always a word in the test text that wasn&rsquo;t in the training text. The place card for it is called unk. But if you switch smoothing off, there is a place card on which nothing is written. It has the count 0. So the chance is 0, and the logarithm is minus infinity. It is no use either to go one step back, because there is a 0 there as well.</p>
<p>It is worth asking what the machine should have done instead. Stopping would be the honest thing. &ldquo;I don&rsquo;t know this word, so I say nothing about the entire text.&rdquo; But then a single surname would make a test with three hundred thousand words useless. Leaving the word out would be convenient, but then the model that knows the least words gets the best mark, because it may leave out the most. So there is only one fair way. The unknown word has to count, and it has to have a price that isn&rsquo;t infinite.</p>
<p>The solution is two words long. -addsmooth 1 gives everybody one more, and -unk makes sure that the place card is really used. After that there are no unknown ones left and no zeros. The place card now has −5.428. That is about four in a million. Not much, but a number.</p>
<h3>Questions 2 and 3: who cooks best</h3>
{viz('srilmtable')}
<p>First set the order to bigram and look at the five. One sticks up like a tower. That is adding one, with 2,493. All the others are between 350 and 650. The tick at the bottom takes it away so that the rest can be compared. Then choose &ldquo;bigram and trigram side by side&rdquo;.</p>
{table(['SRILM option', 'Bigram ppl', 'Bigram ppl1', 'Trigram ppl', 'Trigram ppl1', 'log₁₀ P(&lt;unk&gt;)'], [
    ['-addsmooth 1', '2493.24', '3600.57', '3620.71', '5321.27', '−5.428'],
    ['Absolute discounting', '391.85', '518.76', '384.91', '509.14', '−1.401'],
    ['Good-Turing', '642.33', '870.35', '629.24', '851.77', '−5.408'],
    ['Witten-Bell', '396.83', '525.66', '385.06', '509.35', '−1.298'],
    ['Kneser-Ney', '352.45', '464.28', '340.18', '447.38', '−0.878']])}
<p>In this table there is something remarkable. For four of the five it gets better when the model remembers one word more. For the first it gets much worse, from 2,493 to 3,620. Think about the village and the bag of fruit. With a longer memory there are far more histories that have only occurred once. And to each of them you add one for each of forty thousand words. The one single real observation drowns.</p>
{code('compare')}
<p>Now look at the last column of the table, it explains more than all the others. There it says how much each of them gave to the place card. Kneser-Ney −0.878, that is about 13 percent. Adding one, four millionths. In the test text there really are unknown words. Each time the first one says &ldquo;there, I thought so&rdquo;, and the last one is completely taken aback. A large part of the difference comes from here alone. So Kneser-Ney isn&rsquo;t only cleverer at sharing out, it is also more modest.</p>
<h3>Question 4: may one throw away the small words</h3>
{viz('stopwords')}
{table(['Data version', 'Test words', 'Model unigrams', 'ppl', 'ppl1'], [
    ['Original', '305,056', '40,607', '396.83', '525.66'],
    ['Punctuation tokens removed', '268,236', '40,590', '610.78', '859.35'],
    ['Punctuation and stop words removed', '148,503', '40,262', '3,234.52', '7,019.32']])}
<p>People often say that you should remove full stops and small words like &ldquo;the&rdquo; because they don&rsquo;t mean anything. For some tasks this is right. If you do it here, the perplexity goes up from 397 to 611, and then to 3,235.</p>
<p>Look at how many words are left as well. First 305,056, then 268,236 without the punctuation, then 148,503. So more than half of the text was full stops, commas and small words. And that is just the half that is easy to foresee. After &ldquo;in&rdquo; there often comes &ldquo;the&rdquo;. After &ldquo;United States&rdquo; there often comes &ldquo;of&rdquo;. After a full stop a sentence begins.</p>
<p>Imagine a quiz in which every second question is &ldquo;What comes after Monday?&rdquo; You have many points. Then somebody takes out all the easy questions. You haven&rsquo;t become more stupid, but your average falls. Added to this is something else. If you cut &ldquo;the&rdquo;, &ldquo;of&rdquo; and &ldquo;a&rdquo; out of a sentence, words are suddenly next to each other that never stood there. &ldquo;House hill&rdquo; instead of &ldquo;the house on the hill&rdquo;. The memory looks back and sees something that nobody has ever said.</p>
<p>And because the number of words has changed, you may only read this as a direction. You know the rule: compare only if everything is the same.</p>
<h3>Question 5: two controls at once</h3>
{viz('addkgrid')}
<p>Now you turn two taps at the same time. The first is how much is added, k. The second is how strongly you trust the memory, lambda. For each k the best lambda was looked for on the practice heap.</p>
{table(['-addsmooth k', '1', '0.1', '0.01', '0.001', '0.0001'], [['Best λ', '0.3', '0.6', '0.7', '0.7', '0.6'], ['Dev ppl', '1123.66', '833.51', '656.01', '581.03', '582.25']])}
<p>With k = 1 the lambda is only 0.3. The model with memory is so watered down by all the adding that you had better not trust it. The smaller k becomes, the better it gets, and at a thousandth you have arrived. Even smaller doesn&rsquo;t help any more. 581 on the practice heap, and then once, one single time, on the exam heap: 681.</p>
<p>Be glad that the second number is worse. It has to be. You turned the controls until it fitted the practice heap particularly well. If the exam number had come out better, you should become suspicious.</p>
<p>And at the end a little humility. The carefully tuned mixture gets 681. Kneser-Ney, without anybody turning anything, 352. A good idea beats a lot of turning.</p>
{scene('choosing a model for a support chatbot', '<p>A team must pick a language model to rank reply suggestions. They follow the assignment\'s recipe: train on old tickets, tune on last month\'s tickets, test once on this week\'s. They also keep the tokenisation fixed across all candidates, because the stop word experiment showed how much perplexity moves when the vocabulary changes.</p>')}
{ladder(
    '<p>A toolkit does the counting and the arithmetic, and you check that its numbers match what you can do by hand on a small example.</p>',
    '<p>ngram-count builds counts and an ARPA model, ngram -ppl scores text. Read OOVs and zeroprobs before trusting a ppl. On Brown, Kneser-Ney beats Witten-Bell, absolute discounting, Good-Turing and add-one.</p>',
    '<p>ARPA stores log₁₀ probabilities and backoff weights so that any n-gram probability is a short look up. The best method depends on how it shares mass with unseen events, which is visible in log P(&lt;unk&gt;). Grid search over k and λ is model selection on held out data.</p>',
    '<p>Modern toolkits such as KenLM build modified Kneser-Ney models over billions of words with quantised tries. n-gram models are still used as fast first pass scorers, for data filtering, and as baselines when measuring how much a neural model really gains.</p>')}
<h3>A second example: the cheese scales of Bohinj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the valley of Bohinj in Slovenia, Francka makes cheese, as her mother did. For the mild one she has always gone by feel. She puts her elbow in the milk, then she knows. Now her son Luka has bought a device with a display. It measures the temperature, stirs, and at the end it prints a slip of paper.</p>
<p>&ldquo;First we do one together,&rdquo; says Francka. &ldquo;Your machine and my elbow. A small pot.&rdquo; Luka thinks that is a waste of time. She makes it from five litres and writes down every step. At 32 degrees the rennet. After 40 minutes she cuts it. The machine does the same next to her. At the end she looks at the slip. &ldquo;It says 34 here.&rdquo; &ldquo;Then it was 34.&rdquo; &ldquo;It was 32. My elbow has been 32 for forty years.&rdquo;</p>
<p>They look for it. In the settings there is a line: &ldquo;Without entry: standard programme.&rdquo; Luka hadn&rsquo;t entered anything and thought that then nothing would happen. But something does. The machine warms it up by two degrees, because most people want it like that.</p>
<p>He puts it right, and the second small pot is the same as hers. &ldquo;Now you can take the big one,&rdquo; says Francka.</p>
<p>With the 400 litre one Luka tries things out for a whole autumn. A little more salt, a little less time. He always tests on the same three neighbours. In November they are over the moon. Then he takes the cheese to the market in Bled. People buy it, but nobody is over the moon. &ldquo;It has become worse,&rdquo; says Luka. &ldquo;No,&rdquo; says Francka. &ldquo;You&rsquo;ve made a cheese for Janez, Marija and Tone. And you&rsquo;ve made it very well.&rdquo;</p>
<p>Next year three other neighbours get to taste it at the end, just once. And Luka now writes the settings at the top of every slip. Even the ones that he hasn&rsquo;t changed.</p>
<h3>A wrong belief: the tool always calculates what I mean</h3>
<p>A tool calculates what it says in the command, and if nothing is there, it takes something itself. Without a flag SRILM smooths with Good-Turing. Other programs count the beginning sign as well, or they divide by a different number, or take another logarithm. All of this is right in its own way, and still the numbers don&rsquo;t fit together. This is why you begin with a text whose result you have worked out by hand. Five sentences are enough. If the small one is right, you may trust the large one. If you start with the large one, you will never find out.</p>
<h3>What you should take with you</h3>
<p>SRILM does what you have done by hand, in three commands: count, build, test. The model file contains logarithms to the base ten, and −99 stands for &ldquo;never&rdquo;. Before you look at a perplexity, look at the number of unknown words and of zeros. On the Brown corpus adding one is by far the worst and Kneser-Ney the best, largely because it expects something unknown more often. Small words make the text easier, and whoever takes them out makes it harder. And the exam heap is opened once.</p>
<p>Something for today: check three lines of the ARPA table with a pocket calculator. Then write down for each of the three commands, in your own words, what goes in and what comes out. If you can do that without looking, you are ready for the assignment.</p>
''', kw=['assignment 2', 'Brown', 'Kneser-Ney', 'Witten-Bell', 'Good-Turing', 'absolute discounting', 'stop words', 'punctuation', 'k and lambda search', 'unk probability'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which SRILM program scores a test file?', ['ngram-count', 'ngram', 'arpa', 'srilm-test'], 1,
       'ngram-count builds, the other applies.', 'ngram -lm model -ppl test.txt prints logprob, ppl and ppl1.')
K.quiz('e', 'Does the SRILM training file need &lt;s&gt; and &lt;/s&gt; tags?', ['Yes, on every line', 'No, the toolkit adds them', 'Only &lt;/s&gt;', 'Only for trigrams'], 1,
       'One sentence per line.', 'SRILM adds the tags to each line itself.')
K.quiz('e', 'What does −99 mean in an ARPA file?', ['A probability of 0.99', 'log 0, a probability of 0', 'An error', 'A count of 99'], 1,
       'It stands in for −∞.', 'For example P(&lt;s&gt;) = 0 because &lt;s&gt; is never predicted.')
K.quiz('e', 'Without any smoothing flag, SRILM uses', ['Add-one', 'Kneser-Ney', 'Good-Turing discounting with Katz backoff', 'No smoothing'], 2,
       'The default.', 'Good-Turing with Katz backoff is the default.')
K.quiz('m', 'In the -debug 2 output, "[1gram]" next to a bigram query means', ['The bigram was found', 'The model backed off to the unigram', 'The word is OOV', 'The probability is 1'], 1,
       'Which order answered.', '[2gram] means the bigram was found, [1gram] that it backed off.')
K.quiz('m', 'Why did -addsmooth 0 give −∞ for the Brown test?', ['The file was empty', '&lt;unk&gt; had count 0 and nothing was smoothed', 'Trigrams were missing', 'ppl1 was used'], 1,
       'Question 1.', 'Without smoothing an unseen token has probability 0.')
K.quiz('m', 'Which method gave the lowest bigram perplexity in assignment 2?', ['Witten-Bell', 'Absolute discounting', 'Kneser-Ney', 'Good-Turing'], 2,
       '352.45.', 'Kneser-Ney beat all the others, as Chen and Goodman found.')
K.quiz('m', 'Removing stop words raised perplexity from 396.83 to 3234.52. The safest conclusion is', ['The model got worse', 'The task got harder and the vocabulary changed, so it is a trend, not a fair comparison', 'Stop words are noise', 'SRILM failed'], 1,
       'Same vocabulary rule.', 'Different token sets make perplexities incomparable in the strict sense.')
K.quiz('h', 'Going from bigram to trigram, add-one perplexity rose from 2493 to 3621. Why?', ['Trigrams are always worse', 'Add-one spreads mass over far more unseen trigram histories', 'The test set changed', 'Underflow'], 1,
       'kV per history.', 'Each trigram history gets kV extra counts, so seen trigrams lose even more.')
K.quiz('h', 'Which number best explains why Kneser-Ney and Witten-Bell beat Good-Turing here?', ['The ARPA header', 'log₁₀ P(&lt;unk&gt;)', 'The number of genres', 'The order'], 1,
       'Look at the last column.', 'They keep far more probability for unknown words, and the test set has many.')
K.quiz('h', 'In question 5 the dev ppl was 581.03 but the test ppl 681.35. This is', ['A bug', 'Expected: the settings were chosen on dev, so the dev number is optimistic', 'Proof of overfitting to test', 'Caused by ppl1'], 1,
       'Selection bias.', 'The choice was made with dev, so dev looks better than unseen data.')
K.quiz('x', 'The ARPA header says ngram 1=8 for a six token vocabulary. The two extra entries are', ['Two typos', '&lt;s&gt; and &lt;unk&gt;', 'Two bigrams', '&lt;/s&gt; twice'], 1,
       'One is never predicted, one has count 0.', 'Both appear with −99 when nothing is smoothed.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Check the ARPA entry for like: log₁₀(3/22)? Seven decimals.', '−0.8653014', 'like occurs 3 times in N = 22.',
       ['P(like) = 3/22 = 0.136364.', 'log₁₀ 3 = 0.4771213, log₁₀ 22 = 1.3424227.', eq('0.4771213 − 1.3424227 = −0.8653014')], check=-0.8653014, tol=0.0000005)
K.calc('e', 'An SRILM line shows [ −0.69897 ]. What is the probability? One decimal.', '0.2', '10 to the power of the value.',
       ['SRILM prints log₁₀ p.', 'p = 10<sup>−0.69897</sup>.', eq('p = 0.2 = 1/5')], check=0.2, tol=0.0005)
K.calc('e', 'Kneser-Ney bigram ppl on Brown is 352.45. How many bits per word is that? Two decimals.', '8.46', 'log₂ PP.',
       ['Bits per word = log₂ PP.', 'ln 352.45 = 5.865, ln 2 = 0.693.', eq('log₂ 352.45 = 8.46 bits')], check=8.461298, tol=0.005)
K.calc('m', 'How many times higher is the add-one bigram ppl (2493.24) than Kneser-Ney (352.45)? Two decimals.', '7.07', 'Divide.',
       ['2493.24 ÷ 352.45.', '352.45 × 7 = 2467.15, leaving 26.09.', eq('Ratio ≈ 7.07')], check=2493.24 / 352.45, tol=0.005)
K.calc('m', 'Kneser-Ney: by what percentage does trigram ppl (340.18) improve on bigram (352.45)? Two decimals.', '3.48', '(old − new) ÷ old × 100.',
       ['Difference 352.45 − 340.18 = 12.27.', '12.27 ÷ 352.45 = 0.03481.', eq('About 3.48% lower')], check=100 * 12.27 / 352.45, tol=0.005)
K.calc('m', 'What probability does Kneser-Ney give &lt;unk&gt; if log₁₀ P = −0.878? Three decimals.', '0.132', '10<sup>−0.878</sup>.',
       ['p = 10<sup>−0.878</sup>.', '10<sup>0.122</sup> = 1.324, so p = 1.324 ÷ 10.', eq('p ≈ 0.132')], check=10 ** -0.878, tol=0.0005)
K.calc('m', 'How many orders of magnitude more does Kneser-Ney give &lt;unk&gt; than add-one (log₁₀ −5.428)? Three decimals.', '4.55', 'Subtract the logs.',
       ['Kneser-Ney: −0.878. Add-one: −5.428.', 'The ratio of probabilities is 10 to the difference of the logs.', eq('−0.878 − (−5.428) = 4.55 orders of magnitude')], check=4.55, tol=0.0005)
K.calc('h', 'Removing stop words cut test words from 268,236 to 148,503. What percentage of tokens were stop words? One decimal.', '44.6', '(before − after) ÷ before.',
       ['Removed 268,236 − 148,503 = 119,733 tokens.', '119,733 ÷ 268,236 = 0.4464.', eq('About 44.6% of the tokens')], check=100 * 119733 / 268236, tol=0.05)
K.calc('h', 'The tuned mixture scored dev ppl 581.03 and test ppl 681.35. By what percentage is test higher? One decimal.', '17.3', '(681.35 − 581.03) ÷ 581.03.',
       ['Difference 100.32.', '100.32 ÷ 581.03 = 0.1727.', eq('About 17.3% higher on unseen text')], check=100 * 100.32 / 581.03, tol=0.05)
K.calc('h', 'SRILM line: logprob = −4.23070 for 5 words, 0 OOVs, 1 sentence. What is ppl1? Four decimals.', '7.0168', 'ppl1 divides by the 5 words only.',
       ['ppl uses 5 + 1 = 6 tokens: 10<sup>4.2307/6</sup> = 10<sup>0.70512</sup>.', 'ppl1 uses 5: 10<sup>0.84614</sup>.', eq('ppl1 = 7.0168, against ppl = 5.0713')], check=10 ** (4.2307 / 5), tol=0.0005)
K.calc('x', 'A file has 2 sentences, 8 words, 1 OOV and logprob −3.0. What is ppl? Four decimals.', '2.1544', 'Tokens = words − OOVs + sentences.',
       ['Tokens counted: 8 − 1 + 2 = 9.', 'Exponent: 3.0 ÷ 9 = 0.3333.', eq('ppl = 10<sup>0.3333</sup> = 2.1544')], check=10 ** (3 / 9), tol=0.0005)

# ---------------------------------------------------------------- assignments
K.assign('parse', 'e', 'Read an SRILM result line',
         '<p>Write <code>parse_line(s)</code> for a line such as <code>0 zeroprobs, logprob= -2.01773 ppl= 2.16914 ppl1= 2.53248</code>. Return a dict with the keys zeroprobs (int), logprob, ppl and ppl1 (floats).</p>',
         '''
def parse_line(s):
    # your code here
    pass
''', [('parse_line("0 zeroprobs, logprob= -2.01773 ppl= 2.16914 ppl1= 2.53248")', {'zeroprobs': 0, 'logprob': -2.01773, 'ppl': 2.16914, 'ppl1': 2.53248}),
      ('parse_line("2 zeroprobs, logprob= -1.4437 ppl= 2.29571 ppl1= 3.02853")["zeroprobs"]', 2)],
         '''
def parse_line(s):
    t = s.replace(",", "").split()
    return {"zeroprobs": int(t[0]), "logprob": float(t[3]), "ppl": float(t[5]), "ppl1": float(t[7])}
''', 'Remove the comma, split on spaces, and pick the tokens after each "name=".', '<p>Scripts like this are how a whole grid of SRILM runs, as in question 5, is turned into a table.</p>')
K.assign('arpa', 'm', 'The unigram section of an ARPA file',
         '<p>Write <code>arpa_unigrams(corpus)</code> that returns a dict from token to its log₁₀ MLE probability rounded to 7 decimals, for every word and &lt;/s&gt;, plus "&lt;s&gt;" and "&lt;unk&gt;" mapped to -99.</p>',
         '''
from math import log10

def arpa_unigrams(corpus):
    # your code here
    pass
''', [('arpa_unigrams(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"])["I"]', -0.6434527),
      ('arpa_unigrams(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"])["like"]', -0.8653014),
      ('arpa_unigrams(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"])["<s>"]', -99),
      ('len(arpa_unigrams(["I am Sam", "Sam I am", "Sam I like", "Sam I do like", "do I like Sam"]))', 8)],
         '''
from collections import Counter
from math import log10

def arpa_unigrams(corpus):
    c = Counter(w for line in corpus for w in line.split() + ["</s>"])
    N = sum(c.values())
    out = {w: round(log10(n / N), 7) for w, n in c.items()}
    out["<s>"] = -99
    out["<unk>"] = -99
    return out
''', 'N counts the words and one &lt;/s&gt; per line.', '<p>The length 8 matches the header "ngram 1=8" of the toy model.</p>')
K.assign('best', 'm', 'Pick the method on dev, report on test',
         '<p>Write <code>choose(dev, test)</code>. Both are dicts from method name to perplexity. Return a pair (name, test perplexity) where the name has the lowest dev perplexity. Never look at test to choose.</p>',
         '''
def choose(dev, test):
    # your code here
    pass
''', [('choose({"wb": 400, "kn": 350, "gt": 640}, {"wb": 390, "kn": 360, "gt": 600})', ('kn', 360)),
      ('choose({"a": 10, "b": 12}, {"a": 30, "b": 5})', ('a', 30))],
         '''
def choose(dev, test):
    name = min(dev, key=dev.get)
    return (name, test[name])
''', 'min with a key function finds the best dev entry.', '<p>The second test is the trap: b looks far better on test, but choosing it would be tuning on the test set.</p>')

K.must('Workflow', 'ngram-count -write (counts), ngram-count -lm (model), ngram -lm -ppl -debug 2 (scores). Add -unk to map unknown words.')
K.must('ARPA', 'log₁₀ probabilities and backoff weights. −99 = log 0. Toy header ngram 1=8, ngram 2=14. log₁₀(5/22) = −0.6434527.')
K.must('Default smoothing', 'Good-Turing with Katz backoff. Flags: -addsmooth k, -cdiscount, -wbdiscount, -kndiscount, -interpolate.')
K.must('Brown results', 'Bigram ppl: add-one 2493, GT 642, WB 397, absolute 392, KN 352. Trigram lowers all except add-one.')
K.must('Stop words and tuning', 'Removing punctuation and stop words raises ppl (397, 611, 3235), a trend only. Best k 0.001, λ 0.7, dev 581, test 681.')

T = K.topic(
    slug='srilm-lab', topic='srilm', step=(4, 'Language models', 'nlp-lm', 'Predict the next word with n-gram models, measure them with perplexity, smooth away the zeros and run the SRILM assignment.', 'College and masters'),
    title='The SRILM toolkit and assignment 2', short='SRILM and assignment 2', badge='4.4', minutes=40,
    lead='Match the toolkit to the hand calculation, read its count file, ARPA file and test output, and explore the Brown corpus results of assignment 2.',
    desc='The three SRILM commands, the count file and ARPA format of the toy model, reading the -debug 2 output, the default smoothing and its flags, in-class activity 2 on the Brown corpus, and assignment 2 rebuilt as charts: the unknown word problem, five smoothing methods as bigram and trigram, punctuation and stop word removal, and the joint search over k and λ.',
    summary='SRILM commands, count and ARPA files, test output, and the Brown corpus results of assignment 2.',
    keywords=['SRILM', 'ARPA', 'ngram-count', 'Brown corpus', 'assignment 2', 'Kneser-Ney', 'stop words', 'lambda search'],
    recap='<p>SRILM counts, estimates and scores in three commands, and every number it prints can be checked by hand on a small corpus. On the Brown corpus the discounting methods beat add-one by a factor of 4 to 7, with Kneser-Ney best, and settings must be chosen on dev before a single run on test.</p>')
