# Chapter 2.2: stemming and lemmatisation. Source: lecture 1 side topic on morphemes, lecture 9 warm-up Q27
# (stem against lemma, named as exam material), the NLTK notebook stemming, lemmatisation and exercise cells.
# Every stem below was produced by NLTK 3.10 PorterStemmer, SnowballStemmer("english") and LancasterStemmer.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from nlpkit import listing

K = Kit()

K.code('conflate', r'''
# Why normalise? Five surface forms, one idea. A crude suffix stripper merges them into one type
SUFFIXES = ["ions", "ion", "ing", "ed", "s"]

def strip(word):
    for suf in SUFFIXES:                     # longest suffixes are listed first
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[:-len(suf)]
    return word

words = ["connect", "connected", "connecting", "connection", "connections"]
stems = [strip(w) for w in words]
print(stems)
print("types before:", len(set(words)), " types after:", len(set(stems)))
''')

K.code('measure', r'''
# Porter's measure m: write the word as [C](VC)^m[V] and count the VC pairs
def is_cons(word, i):
    ch = word[i]
    if ch in "aeiou":
        return False
    if ch == "y":                            # y after a consonant acts as a vowel (happy, ivy)
        return i == 0 or not is_cons(word, i - 1)
    return True

def measure(word):
    pattern = "".join("C" if is_cons(word, i) else "V" for i in range(len(word)))
    return pattern, pattern.count("VC")       # VC can only appear where a vowel run meets a consonant run

for w in ["tree", "trouble", "oats", "ivy", "troubles", "private"]:
    p, m = measure(w)
    print(w, p, "m =", m)
''')

K.code('step1', r'''
# Porter step 1a: plural endings. Rules are tried in order and the first match wins
RULES = [("sses", "ss"), ("ies", "i"), ("ss", "ss"), ("s", "")]

def step1a(word):
    for old, new in RULES:
        if word.endswith(old):
            return word[:len(word) - len(old)] + new
    return word

for w in ["caresses", "ponies", "caress", "cats", "bus"]:
    print(w, "->", step1a(w))
''')

K.code('lemma', r'''
# A tiny lemmatiser in the style of WordNet morphy: exceptions first, then suffix rules checked against a dictionary
EXCEPTIONS = {"n": {"children": "child", "geese": "goose", "mice": "mouse"},
              "v": {"saw": "see", "went": "go", "was": "be"}}
RULES = {"n": [("ies", "y"), ("es", ""), ("s", "")], "v": [("ing", "e"), ("ing", ""), ("ed", "e"), ("ed", ""), ("s", "")]}
LEXICON = {"child", "goose", "mouse", "leaf", "study", "box", "cat", "see", "go", "be", "love", "walk", "saw", "loving"}

def lemmatize(word, pos="n"):
    if word in EXCEPTIONS[pos]:
        return EXCEPTIONS[pos][word]
    for old, new in RULES[pos]:
        if word.endswith(old) and word[:-len(old)] + new in LEXICON:
            return word[:-len(old)] + new
    return word                               # unknown words come back unchanged

for w, pos in [("children", "n"), ("studies", "n"), ("boxes", "n"), ("loving", "n"), ("loving", "v"), ("saw", "n"), ("saw", "v"), ("walked", "v")]:
    print(w, pos, "->", lemmatize(w, pos))
''')

K.lesson('morphology', 'Words have parts', f'''
<h3>Six coats, one person</h3>
<p>A woman comes into the baker&rsquo;s in the morning in a raincoat. At midday she comes in a cardigan and in the evening in a sports jacket. The baker says &ldquo;Hello again&rdquo; each time. A camera that only looks at the clothes counts three customers.</p>
<p>With words we are the baker. &ldquo;Play, plays, played, playing, player, replay.&rdquo; You see one word in six coats. For a computer that compares letters they are six strangers. If it has learned something about &ldquo;played&rdquo;, this doesn&rsquo;t help it at all with &ldquo;playing&rdquo;.</p>
<p>This chapter is about how to take off the coat. There are two ways. One tears it off quickly, and sometimes a sleeve comes with it. The other looks in the wardrobe to see who it belongs to.</p>
<h3>What is under the coat</h3>
<p>To do this you have to know what a word consists of. In chapter 1.1 there were the morphemes, the smallest parts that mean something. Some can go out alone, like &ldquo;help&rdquo;. Others have to hold on to something, like &ldquo;un-&rdquo; and &ldquo;-ful&rdquo;. In the lecture four words were taken apart.</p>
{table(['Word', 'Morphemes', 'Count'], [
    ['rebuilding', 're- (bound prefix, again) + build (free root) + -ing (bound suffix, progressive)', '3'],
    ['unhelpful', 'un- (bound prefix, not) + help (free root) + -ful (bound suffix, full of)', '3'],
    ['teachers', 'teach (free root) + -er (bound suffix, one who) + -s (bound suffix, plural)', '3'],
    ['impossibility', 'im- (bound prefix, not) + possible (free root) + -ity (bound suffix, makes a noun)', '3']])}
<p>Do it with the last one yourself before you read the row. &ldquo;Impossibility&rdquo;. There is a &ldquo;not&rdquo; in it, a &ldquo;can be&rdquo; and an ending that turns it into a thing. Pay attention to how the word changes in the process. &ldquo;Possible&rdquo; loses its last letters when something is attached. That is one of the reasons why cutting is more difficult than it looks.</p>
<h3>Two kinds of ending</h3>
<p>There are endings that only tell you how many or when. &ldquo;Cats&rdquo; is more than one cat, &ldquo;walked&rdquo; is over. It is still the same word. And there are endings that make a new word. A &ldquo;teacher&rdquo; isn&rsquo;t a special kind of teaching but a person.</p>
{table(['', 'Inflection', 'Derivation'], [
    ['What it does', 'Adds grammar: number, tense, person, comparison', 'Makes a new word, often a new part of speech'],
    ['Examples', 'cat → cats, walk → walked, big → bigger', 'teach → teacher, happy → happiness, nation → national'],
    ['Part of speech', 'Stays the same', 'Often changes (verb → noun)'],
    ['Lemma', 'Same lemma as the base word', 'A different lemma with its own dictionary entry']])}
<p>This difference is the key to everything that follows. Ask yourself: would it have its own entry in the dictionary? &ldquo;Walked&rdquo; doesn&rsquo;t have one, you look under &ldquo;walk&rdquo;. &ldquo;Teacher&rdquo; does have one. The careful tool in this chapter only removes the first kind. The quick one doesn&rsquo;t ask and cuts off both.</p>
{code('conflate')}
<p>Five forms go in, one comes out. The program has a list with five endings, the longest first, and it makes sure that at least three letters are left. The order isn&rsquo;t a matter of taste. If &ldquo;s&rdquo; were at the top, &ldquo;connections&rdquo; would turn into &ldquo;connection&rdquo; and would then be finished.</p>
{fxs(
    fx('Vocabulary after normalisation', '<i>V</i><sub>after</sub> ≤ <i>V</i><sub>before</sub>, &nbsp; reduction = 1 − ' + frac('<i>V</i><sub>after</sub>', '<i>V</i><sub>before</sub>'), 'Merging forms can only lower the number of types. Above, 5 types become 1, a reduction of 80 percent.'),
    fx('Why counts improve', 'c(connect*) = c(connect) + c(connected) + c(connecting) + …', 'Evidence that was split over five rare types is pooled into one common type. Chapter 4 shows why fewer, larger counts give better probabilities.'))}
<p>What do you gain from this? Imagine you are to find out whether people in reviews talk about a lamp breaking. &ldquo;Breaks&rdquo; occurs twice, &ldquo;broke&rdquo; three times, &ldquo;breaking&rdquo; once. Each on its own looks like chance. Together they are six people who have the same problem. Small numbers that belong together become one that you can rely on.</p>
{scene('searching a news archive', '<p>A reader searches an Indian news archive for "flooding in Assam". Articles say "floods", "flooded" and "flood". With exact matching most relevant stories are missed. With stemming, flooding, floods and flooded all become flood, and the search finds them. The cost is that "flood of complaints" about a phone launch may also match.</p>')}
<p>The search in the news archive shows both sides. You find the floods that you would otherwise have missed. And you find a flood of complaints about a telephone, which nobody asked for. Whoever stretches a net with a wider opening catches more, and more of what they don&rsquo;t want.</p>
{note('Hindi, Turkish, Finnish and Tamil pack many more endings into one word than English does. One Turkish verb can have hundreds of forms, so normalisation matters even more for them.', 'tip')}
''', kw=['morphology', 'morpheme', 'free morpheme', 'bound morpheme', 'inflection', 'derivation', 'affix', 'normalisation', 'conflation'])

K.lesson('stemming', 'Stemming: chop with rules', f'''
<h3>The hedge trimmer</h3>
<p>There are gardeners who look at every branch. And there are gardeners with a hedge trimmer. They walk along, and whatever sticks out at the end is gone. It is quick, and from a distance it looks good. If you go closer, now and then half a flower is hanging there.</p>
<p>A stemmer is the hedge trimmer. It has a fixed list of endings and cuts. It hasn&rsquo;t got a dictionary. What is left is called the stem, and nobody has promised that this is a word.</p>
{listing("""from nltk.stem import PorterStemmer
ps = PorterStemmer()
stem_words = ["game", "gaming", "gamed", "games", "leaves", "cared", "children",
              "sportingly", "fairly", "saw", "loving", "boy's"]
for word in stem_words:
    print(ps.stem(word))""", "game\ngame\ngame\ngame\nleav\ncare\nchildren\nsportingli\nfairli\nsaw\nlove\nboy'")}
<p>Go through the twelve lines slowly. There is something to be learned from each.</p>
<ul><li>&ldquo;game&rdquo;, &ldquo;gaming&rdquo;, &ldquo;gamed&rdquo; and &ldquo;games&rdquo; all become &ldquo;game&rdquo;. This is what it was built for.</li><li>&ldquo;leaves&rdquo; becomes &ldquo;leav&rdquo;. The &ldquo;es&rdquo; is gone, and the thing about the f in &ldquo;leaf&rdquo; is something the trimmer doesn&rsquo;t know.</li><li>&ldquo;children&rdquo; stays as it is. There is no ending on the list that would turn it into &ldquo;child&rdquo;.</li><li>&ldquo;fairly&rdquo; becomes &ldquo;fairli&rdquo;. That looks like a mistake and is intended. A y at the end is turned into an i, so that &ldquo;happy&rdquo; and &ldquo;happiness&rdquo; meet at &ldquo;happi&rdquo;.</li><li>&ldquo;saw&rdquo; stays &ldquo;saw&rdquo;. It could be a tool or have to do with seeing. The trimmer doesn&rsquo;t ask.</li></ul>
<p>And that is quite all right. If you type &ldquo;fairly&rdquo; into a search engine, it doesn&rsquo;t show you &ldquo;fairli&rdquo;. It only has to make &ldquo;fairli&rdquo; out of the text as well. The two meet behind the curtain, and nobody sees what they are called there.</p>
{viz('porter')}
<p>Type in a word and play it step by step. Take &ldquo;leaves&rdquo;, then &ldquo;relational&rdquo;, then &ldquo;generously&rdquo;. You will see that most of the steps don&rsquo;t do anything at all. In the notepad it says why. That is the interesting part.</p>
<h3>Enough has to be left</h3>
<p>If you cut &ldquo;-ing&rdquo; off &ldquo;sing&rdquo;, an &ldquo;s&rdquo; is left. If you cut &ldquo;-ement&rdquo; off &ldquo;cement&rdquo;, a &ldquo;c&rdquo; is left. That can&rsquo;t be right. So Martin Porter thought up a way of measuring how much of a word is still there.</p>
<p>Write a C under every consonant and a V under every vowel. Neighbours that are the same count as one group. Now count how many times a V group is followed by a C group. That is all.</p>
{fxs(
    fx('Porter\'s word shape', '[C] (VC)<sup><i>m</i></sup> [V]', 'Square brackets mean optional. m counts how many times a vowel run is followed by a consonant run.', key=True),
    fx('Examples from Porter (1980)', 'm = 0: tree, by<br>m = 1: trouble, oats, ivy<br>m = 2: troubles, private', 'tr-ee is C V, so m = 0. tr-ou-bl-e is C V C V, so m = 1.'))}
<p>&ldquo;Tree&rdquo; is a C group and a V group. There is nothing after it, so 0. &ldquo;Trouble&rdquo; is C, V, C, V. Once there is a V with a C after it, so 1. &ldquo;Troubles&rdquo; has one more, so 2. You can imagine the number as a rough count of syllables. The more, the more you may cut off.</p>
{code('measure')}
<p>Pay attention to the y. In &ldquo;ivy&rdquo; it stands after a consonant and sounds like a vowel, so it is counted as one. In &ldquo;yes&rdquo; it is a consonant. Most people lose their mark in the exam because of this letter.</p>
<p>Now the rule for &ldquo;-ement&rdquo; can be read: only cut it off if the rest has a number greater than 1. &ldquo;Replacement&rdquo; leaves &ldquo;replac&rdquo;, which has 2. Off with it. &ldquo;Cement&rdquo; leaves &ldquo;c&rdquo;, which has 0. It stays.</p>
{note('In an exam, write the C and V pattern under the letters first, then count VC pairs. Most mistakes come from forgetting that y after a consonant is a vowel.', 'exam')}
''', kw=['stemming', 'stem', 'Porter stemmer', 'measure', 'consonant', 'vowel', 'suffix stripping', 'leav'])

K.lesson('porter-steps', 'Inside the Porter algorithm', f'''
<h3>Five stations at the car wash</h3>
<p>A car wash has several stations. First it is soaked, then scrubbed, then rinsed, then dried. No car goes through it backwards. And at each station only that is done which needs to be done there. A clean wheel isn&rsquo;t scrubbed.</p>
<p>The algorithm that Porter published in 1980 is built like this. It was made for search engines, and it is still in use today, more than forty years later.</p>
{table(['Step', 'Job', 'Example rules', 'Examples'], [
    ['1a', 'Plurals', 'SSES → SS, IES → I, SS → SS, S → nothing', 'caresses → caress, ponies → poni, cats → cat'],
    ['1b', 'Past tense and -ing', '(m &gt; 0) EED → EE, (*v*) ED → nothing, (*v*) ING → nothing, then tidy up', 'plastered → plaster, motoring → motor, hopping → hop, sing → sing'],
    ['1c', 'Final y', '(*v*) Y → I', 'happy → happi, sky → sky'],
    ['2', 'Double suffixes', '(m &gt; 0) ATIONAL → ATE, IZATION → IZE, FULNESS → FUL', 'relational → relate, vietnamization → vietnamize'],
    ['3', 'More endings', '(m &gt; 0) ICATE → IC, FUL → nothing, NESS → nothing', 'triplicate → triplic, hopeful → hope, goodness → good'],
    ['4', 'Long suffixes', '(m &gt; 1) AL, ANCE, ENCE, ER, IC, ABLE, IBLE, ANT, EMENT, MENT, ENT, ION, ISM, ATE, IVE … → nothing', 'revival → reviv, adjustable → adjust, adoption → adopt'],
    ['5', 'Tidy the end', '(m &gt; 1) E → nothing, (m &gt; 1 and double L) → single L', 'probate → probat, rate → rate, controll → control']])}
<p>You don&rsquo;t have to learn the table by heart. Look at the plan. First the endings that come at the very end are removed, plural and past. Then double endings are made simple. Then come the long ones. And at the end there is some tidying up, a superfluous e or a double l. An ending such as &ldquo;-izations&rdquo; is taken off in layers, like an onion.</p>
<p>At each station only one rule is used, the longest one that fits. For &ldquo;caresses&rdquo; both &ldquo;SSES&rdquo; and &ldquo;S&rdquo; would fit. If the short one were taken, it would be &ldquo;caresse&rdquo;. With the long one it is &ldquo;caress&rdquo;.</p>
<p>Remember the sign with the stars: there must be a vowel in what is left. With this &ldquo;motoring&rdquo; becomes &ldquo;motor&rdquo;, and &ldquo;sing&rdquo; may stay as it is.</p>
{steps('Trace: hopefulness with NLTK PorterStemmer', [
    'Step 1a and 1b: no plural, past or -ing ending. hopefulness stays.',
    'Step 2: FULNESS → FUL needs m &gt; 0 on the stem hope. m(hope) = 1, so hopefulness → hopeful.',
    'Step 3: FUL → nothing needs m &gt; 0 on hope. It applies, so hopeful → hope.',
    'Step 4: no long suffix matches hope.',
    'Step 5: E → nothing needs m &gt; 1 on the stem hop, but m(hop) = 1. The other branch (m = 1 and the stem hop does not end in consonant vowel consonant) fails too, because hop does end in c v c. So the e stays.',
    eq('hopefulness → hope')])}
<p>Go through this with a pencil. It is exactly what is asked in the exam. At each step you write down which rule would fit, which condition it has and whether this is fulfilled. In step 5 it gets tricky. The e in &ldquo;hope&rdquo; would like to go. The first rule says: only if the rest has more than 1. The rest is &ldquo;hop&rdquo; and has exactly 1. The second rule says: if it has exactly 1, only when it doesn&rsquo;t end in the pattern consonant, vowel, consonant. &ldquo;Hop&rdquo; does end like this. So the e stays, and &ldquo;hope&rdquo; remains a proper word.</p>
{code('step1')}
<p>Four rules, and the first one that fits wins. Look at &ldquo;caress&rdquo;. The third rule turns &ldquo;ss&rdquo; into &ldquo;ss&rdquo;. It does nothing at all, and precisely this is its job. It stands guard so that the fourth doesn&rsquo;t get to take away the last s. And &ldquo;bus&rdquo; becomes &ldquo;bu&rdquo;. There is no guard for that.</p>
{deep('NLTK mode against the original paper', '<p>NLTK\'s PorterStemmer runs in NLTK_EXTENSIONS mode by default. It adds a few fixes that the 1980 paper does not have. One is that a four letter word ending in ies keeps ie, so ties becomes tie in NLTK but ti in the paper. Another is a small exception list that maps forms such as dying and lying to die and lie. When an exam asks you to apply "the Porter rules", use the paper rules and say so.</p>')}
<h3>The same family</h3>
<p>Porter later improved his own work, and this version is called Snowball. A third, Lancaster, cuts much more radically.</p>
{table(['Word', 'Porter', 'Snowball', 'Lancaster'], [
    ['sportingly', 'sportingli', 'sport', 'sport'], ['fairly', 'fairli', 'fair', 'fair'], ['gaming', 'game', 'game', 'gam'],
    ['generously', 'gener', 'generous', 'gen'], ['organization', 'organ', 'organ', 'org'], ['studies', 'studi', 'studi', 'study'], ['maximum', 'maximum', 'maximum', 'maxim']])}
<p>Take &ldquo;organization&rdquo;. All three except one make &ldquo;organ&rdquo; out of it. Then somebody who is looking for an aid organisation finds articles about kidneys. Lancaster even goes down to &ldquo;org&rdquo;. On the other hand Lancaster is the only one that turns &ldquo;studies&rdquo; into the real word &ldquo;study&rdquo;. Each trimmer has its own way of getting it wrong. There isn&rsquo;t one that is best everywhere.</p>
''', kw=['Porter algorithm', 'step 1a', 'step 1b', 'Snowball', 'Porter2', 'Lancaster', 'Paice Husk', 'NLTK_EXTENSIONS', 'suffix rules'])

K.lesson('lemmatisation', 'Lemmatisation: look it up', f'''
<h3>Looking at the name tag</h3>
<p>At a children&rsquo;s birthday party there is a pile of jackets in the hall. You can guess by size. Or you can look inside at the collar, where the name is. It takes longer, but afterwards each child is wearing its own.</p>
<p>Lemmatising is looking at the collar. The lemma is the form under which you would find a word in the dictionary. For &ldquo;children&rdquo; it is &ldquo;child&rdquo;, for &ldquo;leaves&rdquo; it is &ldquo;leaf&rdquo;, for &ldquo;better&rdquo; it is &ldquo;good&rdquo;. There isn&rsquo;t a pair of scissors in the world that could turn &ldquo;better&rdquo; into &ldquo;good&rdquo;. You have to know it.</p>
<p>So the result is always a real word. The price for this is a dictionary, and one more thing.</p>
<h3>Noun or verb</h3>
<p>&ldquo;Saw&rdquo; can be hanging in the shed. Then its lemma is &ldquo;saw&rdquo;. Or somebody has seen something. Then it is &ldquo;see&rdquo;. &ldquo;Leaves&rdquo; are lying on the lawn, or somebody leaves the house. The same letters, two different entries. So the tool has to be told what kind of word it is. If you don&rsquo;t say anything, NLTK assumes that it is a noun.</p>
{listing("""lemma = nltk.wordnet.WordNetLemmatizer()
print(lemma.lemmatize('loving', 'v'))     # told it is a verb
for word in stem_words:
    print(lemma.lemmatize(word))          # no POS given, so noun is assumed""",
         "love\n\ngame\ngaming\ngamed\ngame\nleaf\ncared\nchild\nsportingly\nfairly\nsaw\nloving\nboy's")}
<p>The first line had been told that it was a verb, and out came &ldquo;love&rdquo;. After that nobody said anything any more. &ldquo;Children&rdquo; becomes &ldquo;child&rdquo;, &ldquo;leaves&rdquo; becomes &ldquo;leaf&rdquo;, very good. But &ldquo;gaming&rdquo;, &ldquo;cared&rdquo; and &ldquo;loving&rdquo; stay as they are. The tool looked under the nouns, found nothing suitable, and gave them back. It isn&rsquo;t broken. It was asked the wrong question.</p>
<p>How does it go about it?</p>
<ul><li>First it looks in a list of exceptions. &ldquo;Children&rdquo; is there, and &ldquo;geese&rdquo;.</li><li>If it isn&rsquo;t there, it tries a few simple rules. &ldquo;-ies&rdquo; becomes &ldquo;-y&rdquo;, &ldquo;-s&rdquo; disappears.</li><li>And now comes the difference from the trimmer: it only accepts the result if it is really in the dictionary.</li><li>If nothing works, the word stays as it was.</li></ul>
{code('lemma')}
<p>Compare the two lines with &ldquo;loving&rdquo;. As a noun nothing happens. As a verb the ending &ldquo;-ing&rdquo; becomes an &ldquo;e&rdquo;, and &ldquo;love&rdquo; is in the dictionary. Then the two with &ldquo;saw&rdquo;. Once a tool, once a look. All of this only depends on one letter that you give it.</p>
{note('Run a POS tagger first and pass each tag to the lemmatiser. Without the tag, most verbs and adjectives come back unchanged, exactly as in the notebook output above.', 'warn')}
<p>In practice the two always go together. First a program determines what kind of word each one is, and that is what chapter 5 is about. Then this information is passed on. Whoever leaves out the first step gets half of the words back unchanged and thinks that the lemmatiser is no good.</p>
{scene('a voice assistant booking cabs', '<p>A rider says "I booked a cab yesterday, cancel the bookings." The intent system has one entry for the action book and one for the object booking. A lemmatiser with POS tags maps booked (verb) to book and bookings (noun) to booking, which keeps the action and the object apart. A stemmer would turn both into book and blur the two.</p>')}
''', kw=['lemmatisation', 'lemmatization', 'lemma', 'WordNet', 'WordNetLemmatizer', 'morphy', 'part of speech', 'dictionary form'])

K.lesson('compare', 'Stem or lemma: choosing well', f'''
<h3>Scissors or name tag</h3>
<p>This question will be in the exam. The professor said so. &ldquo;What is a lemma and what is a stem? Answer with examples.&rdquo; So here is everything that belongs in the answer.</p>
{table(['', 'Stem', 'Lemma'], [
    ['Definition', 'What is left after rule based suffix stripping', 'The dictionary (citation) form of the word'],
    ['Real word', 'Not always: leaves → leav, studies → studi', 'Always: leaves → leaf, studies → study'],
    ['Needs', 'Only a rule list', 'A dictionary and the part of speech'],
    ['Irregular forms', 'Missed: children, saw, better unchanged', 'Handled: child, see (verb), good (adjective)'],
    ['Speed', 'Very fast', 'Slower (tagging plus lookup)'],
    ['Typical use', 'Search engines, quick text classification', 'Question answering, chatbots, linguistics']])}
<p>If you can only remember one example, take &ldquo;leaves&rdquo;. &ldquo;Leav&rdquo; is the stem, &ldquo;leaf&rdquo; is the lemma. The first isn&rsquo;t a word and the second is. It shows everything at once: the cutting without looking, and the looking up. For the second mark take &ldquo;saw&rdquo;, because it shows that the lemma needs to know what kind of word it is.</p>
{viz('stemcompare')}
<p>Load the examples one after another. With &ldquo;university, universe, universal&rdquo; all three end up at &ldquo;univers&rdquo;. A search for universities then also brings you galaxies. This is too much of a good thing. With &ldquo;alumnus&rdquo; and &ldquo;alumni&rdquo; it is the other way round. They belong together, and the trimmer leaves them standing next to each other as strangers.</p>
<p>The two mistakes have names. If things are thrown together that have nothing to do with each other, it is called over stemming. If things aren&rsquo;t put together that belong together, it is under stemming. No list of rules avoids both. If you make it stricter, there is more of the second. If you make it more generous, there is more of the first.</p>
{listing("""stem_words = ["alumnus", "running", "alumnu", "alumni", "alumna", "alumnae", "cats",
              "catty", "cat", "chocolates", "chocolatey", "choco", "children"]
print([snowball.stem(w) for w in stem_words])""",
         "['alumnus', 'run', 'alumnu', 'alumni', 'alumna', 'alumna', 'cat', 'catti', 'cat', 'chocol', 'chocolatey', 'choco', 'children']")}
<p>In the exercise there were thirteen words for two trimmers. They agreed on twelve. Only with &ldquo;alumnus&rdquo; did they do different things, and neither of them brought it together with &ldquo;alumni&rdquo;. Remember this when somebody argues for a long time about which one is better. The difference is usually smaller than you think.</p>
<h3>How do you notice that it helps</h3>
<p>Look at a search. Two things count. How many of the hits are of any use? And how many of the useful ones have been found at all?</p>
{fxs(
    fx('Precision and recall', '<i>P</i> = ' + frac('relevant returned', 'all returned') + ' &nbsp; &nbsp; <i>R</i> = ' + frac('relevant returned', 'all relevant'), 'Both lie between 0 and 1.', key=True),
    fx('F1 score', '<i>F</i><sub>1</sub> = ' + frac('2 <i>P R</i>', '<i>P</i> + <i>R</i>'), 'The harmonic mean. It is high only when both P and R are high.'))}
<p>With small numbers: there are 20 suitable articles in the archive. Without cutting you find 8, and all 8 are suitable. Precision 1, recall 0.4. With cutting you find 20, of which 16 are suitable. Precision 0.8, recall 0.8. The F1 goes up from 0.57 to 0.8. It was worth it here. If out of 40 hits only 16 had been suitable, the F1 would be 0.53, and it wouldn&rsquo;t have been worth it.</p>
{ladder(
    '<p>Stemming cuts the end off a word with simple rules, so playing and played both become play. Sometimes the result is not a real word, like leav. Lemmatising looks the word up and gives the dictionary word, like leaf.</p>',
    '<p>A stemmer applies ordered suffix rules with conditions on the measure m. A lemmatiser uses an exception list, detachment rules and a lexicon, and needs the POS tag. Stemming conflates inflection and derivation. Lemmatisation removes inflection only.</p>',
    '<p>Normalisation trades recall for precision in retrieval and reduces sparsity for count based models. Over stemming and under stemming are measured with conflation based indices (Paice, 1994). For morphologically rich languages, finite state transducers (two level morphology, Koskenniemi 1983) analyse words into lemma plus features, such as walked → walk +V +PAST.</p>',
    '<p>Neural models mostly replace explicit normalisation with subword tokens (chapter 2.1), which learn shared pieces like walk and ##ed from data. Lemmatisation remains useful for low resource languages, for interpretable features and for evaluation. Research studies neural morphological analysers and shared tasks such as SIGMORPHON reinflection.</p>')}
<h3>A second example: the seed drawers of Ptuj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ptuj, an old town on the Drava in Slovenia, Zdenka is taking over a seed shop. The old owner, Alojz, still comes by in the mornings. Along the wall there are two hundred little drawers. On each there is a word, and Alojz has used a new one each time that he felt like it.</p>
<p>&ldquo;Bean&rdquo; is written on one, &ldquo;beans&rdquo; on the next, and at the very bottom &ldquo;bean, small&rdquo;. Zdenka wants to put things in order. She has no time, the season is starting. So on the first evening she makes a rule. Only the first four letters count. Whatever begins in the same way goes together. In two hours she is finished.</p>
<p>In the morning Alojz is standing in front of it. He pulls out a drawer. &ldquo;Pepp&rdquo;, it says. In it are the peppers and the peppermint. He pulls out another. &ldquo;Pars&rdquo;. Parsley and parsnip. &ldquo;It&rsquo;s quick,&rdquo; he says. &ldquo;Yes,&rdquo; says Zdenka. &ldquo;And beans are together now.&rdquo; &ldquo;They are. That&rsquo;s right.&rdquo; He takes two paper bags out of the drawer and looks at them for a long time. &ldquo;Which one of these is it?&rdquo; She isn&rsquo;t sure either.</p>
<p>In the afternoon she begins again. This time with the thick seed catalogue beside her. She looks up each word. &ldquo;Bean, beans, bean, small&rdquo; are all under Phaseolus. They go together. Parsley and parsnip have different pages. It takes her four days, and she has to ask Alojz about eleven drawers. On one it says &ldquo;Turks&rdquo;. That isn&rsquo;t in any catalogue. &ldquo;That&rsquo;s what my mother called the maize,&rdquo; he says.</p>
<p>On the drawer with the maize it now says &ldquo;maize&rdquo;. Inside, on a slip of paper, there is also &ldquo;Turks&rdquo;. For the people from the village who still ask for it like that.</p>
<p>But for the pile of old invoices in the back room, a thousand sheets that nobody has ever sorted, she again takes only the first four letters. &ldquo;Why?&rdquo; asks Alojz. &ldquo;Because it&rsquo;s only for me,&rdquo; she says. &ldquo;And because I&rsquo;ll be finished by this evening.&rdquo;</p>
<h3>A wrong belief: the more exact one is always the better one</h3>
<p>It sounds as if the trimmer were only for people who don&rsquo;t know better. But a search engine with a billion pages has no time to look at every collar, and it doesn&rsquo;t have to. Nobody sees the stem. If &ldquo;fairli&rdquo; meets &ldquo;fairli&rdquo;, the purpose is fulfilled. The exact way is worth it where somebody reads the result, or where a mix-up costs something, with a question to a chatbot for example, or in medicine. And many of today&rsquo;s models do neither. They work with the bricks from chapter 2.1 and learn for themselves that &ldquo;walk&rdquo; and &ldquo;walk&rdquo; plus &ldquo;ed&rdquo; are related.</p>
<h3>What you should take with you</h3>
<p>Words wear coats, and there are two ways of taking them off. The stemmer cuts with fixed rules, is quick and leaves behind things that aren&rsquo;t always words. The lemmatiser looks it up, always gives a real word, and needs to know what kind of word it is. Porter&rsquo;s number m makes sure that enough is left. If you throw too much together, you lose precision, and if too little, you miss something. Which of the two mistakes is worse depends on what you want to do.</p>
<p>Something for today: take the five words &ldquo;studies&rdquo;, &ldquo;better&rdquo;, &ldquo;running&rdquo;, &ldquo;news&rdquo; and &ldquo;wolves&rdquo;. Write down next to each what the scissors would make of it and what is on the collar. With &ldquo;news&rdquo; you will have to smile.</p>
''', kw=['stem vs lemma', 'over stemming', 'under stemming', 'precision', 'recall', 'F1', 'information retrieval', 'alumnus'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Porter stems "leaves" to', ['leaf', 'leave', 'leav', 'leaves'], 2,
       'A stem need not be a real word.', 'The rule removed -es. Porter has no dictionary, so it cannot know the singular is leaf.')
K.quiz('e', 'What is the lemma of "children"?', ['childr', 'child', 'children', 'kid'], 1,
       'The dictionary form.', 'child. Stemmers leave children unchanged because no suffix rule handles this irregular plural.')
K.quiz('e', 'Which tool always returns a real word?', ['Porter stemmer', 'Lancaster stemmer', 'Lemmatiser', 'Snowball stemmer'], 2,
       'Which one uses a dictionary?', 'A lemmatiser only returns forms found in its lexicon, or the word itself.')
K.quiz('e', 'In the notebook, what did WordNetLemmatizer return for "loving" with no POS given?', ['love', 'loving', 'lov', 'loved'], 1,
       'The default POS is noun.', 'loving is not a noun form it can reduce, so it came back unchanged. With pos=\'v\' it gave love.')
K.quiz('m', 'Which pair shows inflection rather than derivation?', ['teach → teacher', 'happy → happiness', 'walk → walked', 'nation → national'], 2,
       'Which one keeps the part of speech?', 'walked is still a verb with a tense added. The others create new words.')
K.quiz('m', 'Porter and Snowball disagreed on which word in the notebook exercise list?', ['running', 'alumnus', 'chocolates', 'children'], 1,
       'Only one row differed.', 'Porter gave alumnu, Snowball kept alumnus.')
K.quiz('m', 'Why does Porter leave "sing" unchanged while "motoring" becomes "motor"?', [
    'sing is in a dictionary', 'Removing ing from sing leaves s, which has no vowel', 'sing is too common', 'Porter ignores verbs'], 1,
    'Look at the condition (*v*).', 'The rule (*v*) ING → nothing needs a vowel in what remains. s has none.')
K.quiz('m', 'university, universe and universal all become univers. This is', ['Under stemming', 'Over stemming', 'Lemmatisation', 'Tokenisation'], 1,
       'Different meanings were merged.', 'Words with different meanings collapsed into one stem.')
K.quiz('h', 'What is m for "troubles"?', ['0', '1', '2', '3'], 2,
       'Write C and V under each letter.', 'tr ou bl e s is C V C V C, which has two VC pairs, so m = 2.')
K.quiz('h', 'Which effect does stemming usually have on a search engine?', ['Higher precision, lower recall', 'Higher recall, possibly lower precision', 'Both always fall', 'No effect'], 1,
       'More forms match.', 'More relevant documents are found, but over stemming can also let unrelated ones in.')
K.quiz('h', 'A lemmatiser turns "better" into "good" only when', ['It is a noun', 'It is told the word is an adjective', 'It is at the start of a sentence', 'Always'], 1,
       'Lemmas depend on POS.', 'better is listed as an irregular comparative under adjectives.')
K.quiz('x', 'Which stemmer is the most aggressive of Porter, Snowball and Lancaster?', ['Porter', 'Snowball', 'Lancaster', 'They are equal'], 2,
       'Look at gaming and organization.', 'Lancaster gives gam and org, cutting further than the others.')
K.quiz('x', 'Why did BERT style models move away from stemming?', ['Stemming is illegal', 'Subword tokens learn shared pieces from data and keep the full word available', 'They only handle English', 'Lemmas are too long'], 1,
       'Think of chapter 2.1.', 'Subword vocabularies capture shared stems and endings without throwing information away.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'What is the measure m of "trouble"?', '1', 'Mark consonants and vowels.',
       ['t r → C', 'ou → V', 'b l → C', 'e → V', eq('C V C V = C (VC)<sup>1</sup> V, so m = 1')], check=1)
K.calc('e', 'Of the 12 notebook words, how many did PorterStemmer leave exactly unchanged?', '3', 'Compare each output with its input.',
       ['Unchanged: game, children, saw.', 'Every other word lost or changed its ending.', eq('3 words')], check=3)
K.calc('e', 'How many morphemes are in "unhelpful"?', '3', 'Prefix, root, suffix.',
       ['un- is a bound prefix meaning not.', 'help is the free root.', '-ful is a bound suffix meaning full of.', eq('un + help + ful = 3')], check=3)
K.calc('m', 'On the 12 tutorial words, how many stems differ between Porter and Snowball?', '3', 'Compare the two notebook outputs line by line.',
       ['sportingly: sportingli against sport.', 'fairly: fairli against fair.', "boy's: boy' against boy.", eq('3 differences')], check=3)
K.calc('m', 'With no POS given, how many of the 12 tutorial words did WordNetLemmatizer change?', '3', 'The default POS is noun.',
       ['games → game.', 'leaves → leaf.', 'children → child.', eq('3 words changed. All verb forms stayed as they were.')], check=3)
K.calc('m', 'connect, connected, connecting, connection and connections all stem to connect. By what percentage does the vocabulary shrink?', '80', 'Types before and after.',
       ['Before: 5 types.', 'After: 1 type.', eq('1 − 1/5 = 0.8 = 80%')], check=80)
K.calc('m', 'What is m for "generalization"? (Porter maps it to gener.)', '6', 'Count VC pairs in the full word.',
       ['g e n e r a l i z a t i o n', 'C V C V C V C V C V C V V C', 'VC pairs: en, er, al, iz, at, ion.', eq('m = 6')], check=6)
K.calc('h', 'There are 40 relevant documents. Without stemming the engine returns 25 documents, 20 of them relevant. With stemming it returns 50, 34 relevant. What is recall with stemming?', '0.85', 'Relevant returned over all relevant.',
       ['Without stemming: R = 20 / 40 = 0.5.', 'With stemming: relevant returned = 34.', eq('R = 34 / 40 = 0.85')], check=0.85, tol=0.001)
K.calc('h', 'In the same search, what is precision with stemming?', '0.68', 'Relevant returned over all returned.',
       ['Without stemming: P = 20 / 25 = 0.8.', 'With stemming: 34 relevant out of 50 returned.', eq('P = 34 / 50 = 0.68'), 'Recall rose, precision fell, as expected.'], check=0.68, tol=0.001)
K.calc('h', 'Compute F1 before and after stemming in that search. Give F1 after stemming to three decimals.', '0.756', 'F1 = 2PR / (P + R).',
       ['Before: 2 × 0.8 × 0.5 / 1.3 = 0.615.', 'After: 2 × 0.68 × 0.85 / 1.53.', eq('F<sub>1</sub> = 1.156 / 1.53 ≈ 0.756'), 'Stemming helped overall in this case.'], check=2 * 0.68 * 0.85 / 1.53, tol=0.0005)
K.calc('x', 'A tagger is 97% accurate on 10,000 tokens. When a tag is wrong, the lemma changes 30% of the time. How many wrong lemmas are expected?', '90', 'Errors times the share that matters.',
       ['Wrong tags: 10,000 × 0.03 = 300.', 'Lemma affected: 300 × 0.3.', eq('= 90 wrong lemmas'), 'Lemmatiser quality is capped by tagger quality.'], check=90)

# ---------------------------------------------------------------- assignments
K.assign('measure', 'm', "Porter's measure",
         '<p>Write <code>measure(word)</code> that returns Porter\'s m. Letters a e i o u are vowels. y is a vowel when it follows a consonant and a consonant otherwise (including at the start). m is the number of times a vowel is directly followed by a consonant.</p>',
         '''
def measure(word):
    # your code here
    pass
''', [("measure('tree')", 0), ("measure('trouble')", 1), ("measure('ivy')", 1), ("measure('troubles')", 2), ("measure('private')", 2), ("measure('yes')", 1)],
         '''
def measure(word):
    def cons(i):
        ch = word[i]
        if ch in "aeiou":
            return False
        if ch == "y":
            return i == 0 or not cons(i - 1)
        return True
    m = 0
    for i in range(1, len(word)):
        if not cons(i - 1) and cons(i):
            m += 1
    return m
''', 'Build a helper that says whether position i is a consonant, then count positions where a vowel is followed by a consonant.',
         '<p>ivy is V C V because the y follows the consonant v. yes starts with a consonant y, so it is C V C with m = 1.</p>')
K.assign('step1a', 'e', 'Porter step 1a',
         '<p>Write <code>step1a(word)</code> that applies the first matching rule in this order: sses → ss, ies → i, ss → ss, s → nothing. Words with none of these endings come back unchanged.</p>',
         '''
def step1a(word):
    # your code here
    pass
''', [("step1a('caresses')", 'caress'), ("step1a('ponies')", 'poni'), ("step1a('caress')", 'caress'), ("step1a('cats')", 'cat'), ("step1a('tree')", 'tree')],
         '''
def step1a(word):
    for old, new in [("sses", "ss"), ("ies", "i"), ("ss", "ss"), ("s", "")]:
        if word.endswith(old):
            return word[:len(word) - len(old)] + new
    return word
''', 'Order matters. If s were tried first, caress would lose its final s.', '<p>The ss → ss rule looks useless but it protects words like caress and glass from the last rule.</p>')
K.assign('lemmatize', 'h', 'A tiny noun lemmatiser',
         '<p>Write <code>lemmatize(word, lexicon)</code> for nouns. Check the exceptions children → child, geese → goose and mice → mouse first. Then try the rules ies → y, es → nothing, s → nothing in that order, and return the first result that is in <code>lexicon</code> (a set). Otherwise return the word unchanged.</p>',
         '''
def lemmatize(word, lexicon):
    # your code here
    pass
''', [("lemmatize('children', set())", 'child'), ("lemmatize('studies', {'study'})", 'study'), ("lemmatize('boxes', {'box'})", 'box'),
      ("lemmatize('cats', {'cat'})", 'cat'), ("lemmatize('loving', {'love'})", 'loving'), ("lemmatize('glasses', {'glass'})", 'glass')],
         '''
def lemmatize(word, lexicon):
    exc = {"children": "child", "geese": "goose", "mice": "mouse"}
    if word in exc:
        return exc[word]
    for old, new in [("ies", "y"), ("es", ""), ("s", "")]:
        if word.endswith(old) and word[:-len(old)] + new in lexicon:
            return word[:-len(old)] + new
    return word
''', 'Only accept a rule result that is a real dictionary word. That is the difference from a stemmer.',
         '<p>This is the shape of WordNet\'s morphy function. loving is returned unchanged because it is a verb form, the same thing the notebook showed.</p>')

K.must('Stem against lemma', 'Stem: rule based chop, may not be a word (leaves → leav). Lemma: dictionary form, uses POS (leaves → leaf, children → child).')
K.must('Porter measure', 'Word = [C](VC)^m[V]. tree 0, trouble 1, troubles 2. y after a consonant is a vowel.')
K.must('Notebook results', 'Porter: sportingli, fairli, boy\'. Snowball: sport, fair, boy. Exercise list differs only on alumnus.')
K.must('Lemmatiser needs POS', 'WordNetLemmatizer defaults to noun. loving stays loving, but with pos=\'v\' it becomes love.')
K.must('Errors and effect', 'Over stemming: university, universe → univers. Under stemming: alumnus and alumni stay apart. Stemming raises recall, may lower precision.')

T = K.topic(
    slug='stemming-lemmatisation', topic='stemming', step=(2, 'Text as data', 'nlp-text', 'Turn raw text into sentences, tokens, stems, lemmas and counts, exactly as the NLTK notebook does.', 'School and college'),
    title='Stems and lemmas', short='Stemming and lemmas', badge='2.2', minutes=35,
    lead='See why play, played and playing should count as one word, how the Porter stemmer chops endings with rules, how a lemmatiser looks words up, and how to answer the stem against lemma exam question.',
    desc='Morphology, inflection and derivation, the Porter algorithm step by step with the measure m, Snowball and Lancaster, WordNet lemmatisation with POS, the notebook outputs, over and under stemming, and the effect on precision and recall.',
    summary='Inflection and derivation, Porter stemming and the measure m, Snowball and Lancaster, WordNet lemmatisation, stem against lemma, and the precision and recall trade off.',
    keywords=['stemming', 'lemmatisation', 'lemmatization', 'Porter', 'Snowball', 'Lancaster', 'WordNet', 'lemma', 'stem', 'morphology', 'measure'],
    recap='<p>A stemmer cuts endings with ordered rules and may leave a non word. A lemmatiser uses a dictionary and the part of speech and always returns a real word. Both shrink the vocabulary so that counts are pooled.</p>')
