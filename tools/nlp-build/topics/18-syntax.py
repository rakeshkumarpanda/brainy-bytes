# Chapter 5.5: syntax. Source: lecture 9 (POS deck slides 36 to 44: constituents, phrase structure and bracket notation,
# Fed raises interest rates, the movement test, dependency structure with "The boy put the tortoise on the rug",
# argument and modifier labels, the comparison table, the elephant in my pajamas, the tools) and problems H5 to H10.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('brackets', r'''
# Read a bracketed tree and count phrase nodes, part of speech nodes and leaves (problem H5)
s = "(S (NP (Det the) (N dog)) (VP (V chased) (NP (Det a) (N cat))))"
toks = s.replace("(", " ( ").replace(")", " ) ").split()
phrases, pos, leaves, stack = [], [], [], []
i = 0
while i < len(toks):
    if toks[i] == "(":
        label = toks[i + 1]
        if toks[i + 2] not in "()":
            pos.append(label)
            leaves.append(toks[i + 2])
            i += 4
            continue
        phrases.append(label)
        i += 2
    else:
        i += 1
print("phrase nodes:", phrases, " part of speech nodes:", pos)
print("non terminals:", len(phrases) + len(pos), " leaves:", leaves)
''')

K.code('cfg', r'''
# A tiny context free grammar and every sentence it generates
G = {"S": [["NP", "VP"]], "NP": [["Det", "N"]], "VP": [["V", "NP"], ["V"]],
     "Det": [["the"]], "N": [["dog"], ["cat"]], "V": [["chased"], ["slept"]]}

def expand(sym):
    if sym not in G:
        return [[sym]]
    out = []
    for rhs in G[sym]:
        parts = [[]]
        for x in rhs:
            parts = [p + q for p in parts for q in expand(x)]
        out += parts
    return out

sents = [" ".join(s) for s in expand("S")]
print(len(sents), "sentences:")
print(sents)
''')

K.code('deps', r'''
# Check that a dependency analysis is a tree: one head per word, a single root, no cycles, and whether it is projective
words = ["The", "boy", "put", "the", "tortoise", "on", "the", "rug"]
head = [2, 3, 0, 5, 3, 3, 8, 6]           # head of word i + 1, 0 = ROOT
roots = [i + 1 for i, h in enumerate(head) if h == 0]
ok = True
for i in range(1, len(words) + 1):        # follow heads upwards, it must reach ROOT
    seen, j = set(), i
    while j != 0 and j not in seen:
        seen.add(j)
        j = head[j - 1]
    ok = ok and j == 0
arcs = [(min(h, d), max(h, d)) for d, h in enumerate(head, 1) if h]
cross = [(a, b) for a in arcs for b in arcs if a[0] < b[0] < a[1] < b[1]]
print("root:", [words[r - 1] for r in roots], " acyclic:", ok, " arcs:", len(head), " projective:", not cross)
print("children of put:", [words[d - 1] for d, h in enumerate(head, 1) if h == 3])
''')

K.code('pcfg', r'''
# Problem H9: the two elephant parses differ in one rule each
R = {"S->NP VP": 1.0, "NP->Pro": 0.3, "NP->Det N": 0.5, "NP->NP PP": 0.2,
     "VP->V NP": 0.7, "VP->VP PP": 0.3, "PP->P NP": 1.0}
vp_attach = ["S->NP VP", "NP->Pro", "VP->VP PP", "VP->V NP", "NP->Det N", "PP->P NP", "NP->Det N"]
np_attach = ["S->NP VP", "NP->Pro", "VP->V NP", "NP->NP PP", "NP->Det N", "PP->P NP", "NP->Det N"]

def prob(rules):
    p = 1.0
    for r in rules:
        p *= R[r]
    return p

a, b = prob(vp_attach), prob(np_attach)
print("VP attachment:", round(a, 5), " NP attachment:", round(b, 5), " ratio:", round(a / b, 2))
''')

K.code('catalan', r'''
# Parses of "V NP" followed by k prepositional phrases grow as the Catalan numbers C(k + 1)
from math import comb
for k in range(1, 7):
    n = k + 1
    print(k, "PPs:", comb(2 * n, n) // (n + 1), "parses")
''')

K.lesson('constituency', 'Constituents and phrase structure', f'''
<h3>The mobile above the cot</h3>
<p>Above a cot there is a mobile. At the top a stick. From it hang two shorter sticks, and from these more threads, and right at the bottom there are fish and stars. If you hold on to one of the sticks, everything that hangs from it turns with it, and the rest stays still.</p>
<p>A sentence is hung up like this. &ldquo;The dog chased a cat.&rdquo; You hear one word after the other, in a row. But in your head it isn&rsquo;t a row. &ldquo;The&rdquo; hangs with &ldquo;dog&rdquo;. &ldquo;A&rdquo; with &ldquo;cat&rdquo;. &ldquo;Chased&rdquo; and &ldquo;a cat&rdquo; hang from the same stick. And right at the top the two halves meet: who, and what they did.</p>
<p>Every stick is called a constituent, or a phrase. Everything that hangs from it turns together.</p>
{fxs(fx('Bracket notation', '(S (NP (N Fed)) (VP (V raises) (NP (N interest) (N rates))))', 'Each opening bracket starts a node and names its label. Treebanks store trees this way, on one line, called a linearised tree.', key=True))}
<p>The way of writing it down in this box looks frightening at first. But it is just the mobile, pressed flat. A bracket opens, that is a stick. The word directly behind it is its name. Then comes everything that hangs from it. Then the bracket closes. The large collections of trees are stored like this because a computer can read a single line more easily than a drawing.</p>
{viz('parsetree')}
<p>The animation makes the mobile out of the brackets again. Begin with &ldquo;Fed raises interest rates&rdquo;. Then load the second reading. The same four words! But now &ldquo;Fed raises&rdquo; hangs together, as if they were rises by the bank, and &ldquo;interest&rdquo; is suddenly what they do. Nobody would mean it like this, but the grammar allows it.</p>
<p>Each stick has one word that is the most important in it. In &ldquo;the small yellow dog&rdquo; that is the dog. You can leave out &ldquo;small&rdquo; and &ldquo;yellow&rdquo; and even &ldquo;the&rdquo;, and it is still about a dog. This word is called the head, and the phrase is named after it.</p>
<h3>How do you know what hangs together</h3>
<p>You can&rsquo;t see the sticks. But you can pull on them and see what moves.</p>
{table(['Test', 'What you do', '"about drugs" in "John talked to the children about drugs"'], [
    ['Movement', 'Move the group as a block', 'John talked [about drugs] [to the children]: fine'],
    ['Fragment answer', 'Use it alone as an answer', 'What did John talk about? About drugs.'],
    ['Substitution', 'Replace it with a pro form (it, there, did so)', 'John talked to the children about it.'],
    ['Coordination', 'Join it with a similar group', 'about drugs and about school'],
    ['Clefting', '"It was X that …"', 'It was about drugs that John talked to the children.']])}
<p>Five little tests. Move the group to a different place. Use it as an answer to a question. Replace it with one short word. Join it with a similar one. Put &ldquo;it was ... that&rdquo; around it. If all this works, there is a stick above it. &ldquo;What did John talk about?&rdquo; &ldquo;About drugs.&rdquo; A complete answer.</p>
<p>Now try it with &ldquo;drugs to the children&rdquo;. &ldquo;What did John talk about to?&rdquo; That isn&rsquo;t even a question. The words are next to each other but hang from different sticks. If you pull on them, the mobile gets tangled.</p>
<p>The tests aren&rsquo;t perfect. Sometimes a group passes three of the five and fails at the fourth. &ldquo;Chased a cat&rdquo; can be replaced by &ldquo;did so&rdquo;, but you can&rsquo;t easily move it to the front. This is why you take several and look at what most of them say. It is as with an old piece of furniture. You knock on it, smell it, look at the joints, and at the end you say: probably oak.</p>
{steps('Problem H5: read a tree', [
    'Tree: (S (NP (Det the) (N dog)) (VP (V chased) (NP (Det a) (N cat)))).',
    'Root S has two children, NP and VP. VP has V and a second NP.',
    'Constituents: [the dog] NP, [a cat] NP, [chased a cat] VP, [the dog chased a cat] S.',
    'Phrase nodes S, NP, VP, NP: 4. Part of speech nodes Det, N, V, Det, N: 5.',
    eq('9 non terminals and 5 leaves')])}
<p>This is a typical exam question. Count the sticks and the threads. The sticks: S at the top, NP, VP and one more NP inside it, so four. The labels directly above the words, five. The words, five. If you confuse the labels above the words with the sticks, you get nine instead of four, so read what exactly is being asked for.</p>
{code('brackets')}
''', kw=['constituent', 'phrase', 'phrase structure', 'bracket notation', 'treebank', 'head', 'movement test', 'substitution', 'fragment', 'coordination', 'cleft', 'H5', 'H6'])

K.lesson('cfg', 'Context free grammars', f'''
<h3>The recipe book for sentences</h3>
<p>In a recipe book it says: a layer cake is a base and a filling. Turn the page: a base is dough that has been baked. Turn again: dough is flour, eggs and sugar. In this way you get from the finished cake to things that you can buy in the shop. At flour the book stops. There is no recipe for flour.</p>
<p>A grammar for a computer is exactly like this. A sentence is a noun phrase and a verb phrase. A noun phrase is an article and a noun. A noun is &ldquo;dog&rdquo; or &ldquo;cat&rdquo;. And at &ldquo;dog&rdquo; it stops.</p>
{fxs(fx('CFG four tuple', '(<i>N</i>, Σ, <i>R</i>, <i>S</i>)', '<i>N</i> non terminals (S, NP, VP …), Σ terminals (the words), <i>R</i> rules of the form A → β, and the start symbol <i>S</i>. A sentence is grammatical if S can be rewritten into it, and the rewriting history is its parse tree.', key=True))}
<p>Four things. The dishes for which there is a recipe, called non-terminals. The ingredients, called terminals, those are the words. The recipes. And the dish that you are aiming for, S. It is called context free because each recipe always applies, whatever is on the table next to it. A base is a base, whether for a wedding or for a birthday.</p>
{table(['Rule', 'Reads as'], [
    ['S → NP VP', 'a sentence is a noun phrase followed by a verb phrase'],
    ['NP → Det N', 'a noun phrase can be a determiner and a noun'],
    ['VP → V NP | V', 'a verb phrase is a verb with or without an object'],
    ['Det → the, N → dog | cat, V → chased | slept', 'the lexicon: which words fill each slot']])}
{code('cfg')}
<p>With this tiny book you can make twelve sentences. The program writes out all of them. Read through the list. &ldquo;The dog chased the cat&rdquo; is fine. &ldquo;The dog slept the cat&rdquo; isn&rsquo;t. The book has a recipe that says: a verb with something after it. And it doesn&rsquo;t know that you can&rsquo;t sleep something.</p>
<p>And &ldquo;the cat chased the cat&rdquo; sounds strange, but nothing is wrong with it. Perhaps there are two. A grammar looks at whether everything is hung up correctly. Whether it makes any sense isn&rsquo;t its business. The linguist Noam Chomsky wrote a sentence for this that has become famous: &ldquo;Colorless green ideas sleep furiously.&rdquo; Perfectly hung up, and complete nonsense.</p>
<p>You could improve the book. Instead of one kind of verb you make two, the ones that need something after them, and the ones that don&rsquo;t. Then &ldquo;the dog slept the cat&rdquo; is gone. But every improvement makes the book thicker. There are verbs that need two things, like &ldquo;give&rdquo;. There are some that want a whole sentence after them, like &ldquo;believe&rdquo;. Whoever has tried to write down the grammar of their own language completely has got respect for every three-year-old who simply speaks it.</p>
<p>If you allow one more article, &ldquo;a&rdquo;, there are suddenly 40 sentences. This is how it works. A few recipes, and there are more sentences than anybody could ever say.</p>
<p>Of course nobody writes all of the recipes for English down by hand. People drew the trees for about a million words from a business newspaper. From these you can read off the recipes and even count how often each is used. We need that in the last lesson.</p>
{deep('Why not a finite state machine?', '<p>Sentences can nest without limit: "the rat the cat the dog chased ate died". Matching each subject with its verb needs a stack, which an FSA does not have. Formally, centre embedding produces patterns like a<sup>n</sup>b<sup>n</sup>, which no FSA can recognise but a CFG can. In practice deep nesting is rare, which is why finite state tools still cover most local patterns. Parsing a CFG takes O(n³) with the CKY chart algorithm, the parsing cousin of Viterbi.</p>')}
<p>This box answers the question of why the machine with the arrows from chapter 5.2 isn&rsquo;t enough. Think of Russian dolls. If you open five, you have to close five again, and in the reverse order. A machine that only knows which situation it is in can&rsquo;t remember how many are still open. &ldquo;The rat that the cat that the dog chased ate died.&rdquo; You lose the thread as well. But that is because of your memory, not because of the grammar.</p>
''', kw=['context free grammar', 'CFG', 'rules', 'non terminal', 'terminal', 'start symbol', 'lexicon', 'Penn Treebank', 'centre embedding', 'CKY'])

K.lesson('dependency', 'Dependency structure', f'''
<h3>Who is holding whose hand</h3>
<p>On a school trip the teacher says: everybody holds on to somebody. The small ones hold on to a big one, the big ones hold on to the teacher. The teacher holds on to nobody. Now you can ask each child: who are you holding on to? And everybody gives exactly one answer.</p>
<p>You can also hang up a sentence like this, without any sticks. Each word holds on to another word. &ldquo;The&rdquo; holds on to &ldquo;boy&rdquo;. &ldquo;Boy&rdquo; holds on to &ldquo;put&rdquo;. &ldquo;Put&rdquo; is the teacher.</p>
{viz('deptree')}
<p>Follow the arcs in the picture. &ldquo;Put&rdquo; has three who hold on to it directly: the boy, the tortoise and &ldquo;on&rdquo;. &ldquo;The&rdquo; and &ldquo;rug&rdquo; aren&rsquo;t among them. They hold on to somebody who holds on to it. Grandchildren, not children. In the exam this is asked again and again.</p>
<p>Then load the second version. Now &ldquo;rug&rdquo; holds on to &ldquo;put&rdquo; and &ldquo;on&rdquo; holds on to &ldquo;rug&rdquo;. Both are right. There are two schools. The one finds small words like &ldquo;on&rdquo; important because they make the connection. The other lets the words with content hold on to each other. You only have to know which school a data set belongs to.</p>
{table(['Kind', 'Labels', 'Meaning'], [
    ['Argument', 'nsubj, obj, iobj', 'the participants the verb needs: who paints, what is painted, to whom'],
    ['Modifier', 'det, amod, nmod, advmod', 'optional extras: determiners, adjectives, noun and adverb modifiers']])}
<p>On every arc there is a label that says what kind of connection it is. nsubj is the one who does it. obj is what it is done to. These are the ones that the verb needs. &ldquo;Put&rdquo; without somebody and without something isn&rsquo;t a sentence. Others are only decoration. &ldquo;Yellow&rdquo;, &ldquo;very&rdquo;, &ldquo;yesterday&rdquo;. You can leave them out, and it still stands.</p>
{steps('Problem H7: The student reads books', [
    'The root is the main verb: reads ← ROOT.',
    'student → head reads, nsubj. books → head reads, obj. The → head student, det.',
    'Each word has exactly one head. 4 words give 4 arcs including ROOT.',
    'No cycles, and no arcs cross when drawn above the sentence, so the tree is projective.'])}
<p>Work through it by asking the teacher&rsquo;s question for each word. &ldquo;The&rdquo;, who are you holding? student. &ldquo;Student&rdquo;? reads. &ldquo;Books&rdquo;? reads. &ldquo;Reads&rdquo;? Nobody. Four words, four answers, and &ldquo;nobody&rdquo; counts as one.</p>
{code('deps')}
<p>The program checks whether somebody has made a mistake. It walks upwards from each word until it gets to the teacher. If it goes round in a circle, three children are holding on to each other and nobody is holding on to the teacher. It also checks whether two arcs cross. In English they hardly ever do. In German, Czech or Hindi it happens more often.</p>
{note('A student asked whether this is a DAG, as in compilers. It is stricter: a tree. Every word has exactly one head, there are no cycles, and a sentence of n words has exactly n arcs counting the ROOT arc.', 'exam')}
{table(['', 'Dependency structure', 'Phrase structure'], [
    ['Shows', 'head to dependent relations, with function labels', 'nested phrases with category labels (NP, VP)'],
    ['Nodes', 'only the words', 'words plus phrase nodes'],
    ['Good for', 'free word order, relation extraction, who did what to whom', 'phrase boundaries, coordination, grammar engineering'],
    ['Treebank', 'Universal Dependencies, 100+ languages', 'Penn Treebank']])}
<p>When do you take which? If you want to know who did what to whom, take the hands. There you only have to look at which word is on nsubj. If you want to know what a whole phrase is, where it begins and where it ends, take the mobile. For languages in which the words may change places freely, the hands are more practical. If you swap two children in the row, they are still holding the same hand.</p>
''', kw=['dependency', 'head', 'dependent', 'root', 'nsubj', 'obj', 'det', 'Universal Dependencies', 'projective', 'tree', 'DAG', 'H7'])

K.lesson('attachment', 'Attachment ambiguity and PCFGs', f'''
<h3>Who was wearing the pyjamas</h3>
<p>Groucho Marx says in a film: &ldquo;One morning I shot an elephant in my pajamas. How he got into my pajamas I don&rsquo;t know.&rdquo;</p>
<p>The first sentence sounds harmless. Everybody thinks: he was still in his nightclothes. Then comes the second, and suddenly the elephant is standing there with buttons down the front. The joke works because &ldquo;in my pajamas&rdquo; can hang from two different sticks. From &ldquo;shot&rdquo;: then I was wearing them. From &ldquo;elephant&rdquo;: then he was.</p>
<p>The words are the same. Only the thread is tied on somewhere else. This is called an attachment ambiguity, and it is in nearly every longer sentence. &ldquo;She saw the man with the telescope.&rdquo; &ldquo;We sell chairs for children with wooden legs.&rdquo; You usually don&rsquo;t notice it because one of the two is silly. A machine doesn&rsquo;t know what is silly.</p>
<p>So people gave it numbers. How often is each recipe used?</p>
{fxs(fx('Probabilistic CFG', 'P(tree) = ∏<sub>rules A → β used</sub> P(β | A), &nbsp; with Σ<sub>β</sub> P(β | A) = 1 for each A', 'Rule probabilities come from treebank counts: P(VP → V NP) = C(VP → V NP) ÷ C(VP). Choose the tree with the higher product.', key=True))}
<p>The recipes from the last lesson each get a chance. Of all the times that somebody made a noun phrase, how often was it &ldquo;article and noun&rdquo;? You count that in the trees from the newspaper. A tree is then worth as much as all its recipes multiplied by each other. You take the one that is worth more.</p>
{viz('pcfg')}
<p>Before you calculate, guess. How often in your life have you read about animals in clothes? Hardly ever, apart from picture books. So for you the matter was settled before you had finished reading the sentence. The machine doesn&rsquo;t have your picture books. It has only one thing, a list with recipes and a number behind each. Look at how far it gets with that.</p>
{steps('Problem H9: who wore the pajamas?', [
    'Both parses use S → NP VP, NP → Pro, VP → V NP, PP → P NP and NP → Det N twice.',
    'VP attachment adds VP → VP PP (0.3). NP attachment adds NP → NP PP (0.2).',
    'Shared factor: 1.0 × 0.3 × 0.7 × 1.0 × 0.5 × 0.5 = 0.0525.',
    eq('VP attachment = 0.0525 × 0.3 = 0.01575, &nbsp; NP attachment = 0.0525 × 0.2 = 0.0105'),
    'Ratio 1.5, so the PCFG says "I was in my pajamas". It never looked at the words elephant or pajamas.'])}
<p>Both trees need nearly the same recipes. They differ in a single one. The first hangs the pyjamas on the verb phrase, chance 0.3. The second on the noun phrase, 0.2. So the first wins, one and a half times as good. I was wearing them.</p>
<p>That sounds good. But look at what the machine used for it. Not that elephants don&rsquo;t wear pyjamas. Not that you can&rsquo;t shoot properly in pyjamas. It only knows: in newspapers such things hang from the verb somewhat more often. If it said &ldquo;I shot an elephant in my garden&rdquo;, or &ldquo;an elephant with big ears&rdquo;, it would give the same answer. For the ears it would be wrong. In the animation raise the second control to 0.4. And there he stands, buttoned up.</p>
{code('pcfg')}
<h3>When there are more of them</h3>
<p>Two readings, that can be dealt with. But look at &ldquo;I saw the man on the hill with a telescope&rdquo;. Who has the telescope? I, the man, or the hill? And who is on the hill?</p>
<p>If the man is on the hill, there are three possibilities for the telescope. If I did the seeing on the hill, only two, because otherwise the threads would cross. Five in all.</p>
{fxs(fx('Catalan growth', '<i>C<sub>n</sub></i> = ' + frac('(2<i>n</i>)!', '(<i>n</i> + 1)! <i>n</i>!') + ' &nbsp; parses with <i>k</i> PPs = <i>C</i><sub><i>k</i>+1</sub>: 2, 5, 14, 42, 132 …', 'Exponential growth, just like tag sequences. Chart parsers (CKY) share sub trees in O(n³) time.'))}
{code('catalan')}
<p>With each further addition it more than doubles. With six there are 429 trees, for a sentence that you read without a second thought. In long sentences from contracts there are millions. You already know the way out from chapter 5.3. You don&rsquo;t draw every tree but keep a table, and for each piece of the sentence you only remember the best that can be made out of it.</p>
{table(['Tool', 'What it gives you'], [
    ['NLTK', 'corpora (Brown, Penn Treebank sample), n-gram and perceptron taggers, chunkers, CFG and PCFG parsers'],
    ['spaCy', 'fast pipelines: tokens, POS, lemmas, dependency parse, named entities'],
    ['Stanza', 'neural pipeline for 60+ languages with UPOS, XPOS, UD dependency parsing and NER']])}
<p>Nobody has to build this themselves. There are three finished tools, and with a few lines you have the tree of your own sentence.</p>
{note('In spaCy, every token knows its text, t.pos_, t.dep_ and t.head.text. Running it on the elephant sentence shows which attachment the trained parser picked.', 'tip')}
{scene('a legal contract search', '<p>A law firm searches contracts for "payment to the supplier within 30 days". A dependency parser finds that "within 30 days" attaches to payment, not to supplier, so the system extracts a deadline on the payment. Read with the wrong attachment, the clause would describe a supplier located within 30 days, which is nonsense. Getting attachment right is what turns text into the correct database row.</p>')}
{ladder(
    '<p>Sentences have structure. Words group into phrases, or each word hangs from another word. The same words can sometimes be grouped two ways, and that changes the meaning.</p>',
    '<p>Constituents pass movement, substitution and fragment tests. CFGs generate trees. Dependency trees have one head per word and n arcs. A PCFG multiplies rule probabilities to pick between parses.</p>',
    '<p>CKY parses a CFG in Chomsky normal form in O(n³ |G|). The inside algorithm sums over trees like the forward algorithm. Lexicalised PCFGs (Collins 1999) and Hindle and Rooth\'s attachment statistics fix the blindness of plain PCFGs to words. Transition based and graph based dependency parsers work in linear or cubic time.</p>',
    '<p>Neural parsers with biaffine attention reach about 95% unlabelled attachment on English. Research covers non projective parsing, cross lingual parsing with Universal Dependencies, and probing whether large language models encode syntax trees in their hidden states.</p>')}
<h3>A second example: the shopping list of Cadaqués</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Cadaqués on the Catalan coast, Montserrat has a small restaurant with eight tables. Every morning she writes a note for her son Biel, who goes to the market. She writes as she speaks, in one go, without commas.</p>
<p>On Wednesday it says: &ldquo;Bring the fish with the blue box from Pere.&rdquo; Biel goes to Pere, who sells fish. &ldquo;She wants the one in the blue box,&rdquo; he says. Pere has a blue box. There are sardines in it. Biel takes them. At home Montserrat looks at him. &ldquo;And the box?&rdquo; &ldquo;What box?&rdquo; &ldquo;The blue one! It&rsquo;s been at Pere&rsquo;s since Sunday. You were supposed to take the box and put the fish in it.&rdquo;</p>
<p>They look at the note together. &ldquo;The fish with the blue box.&rdquo; He had hung the box on the fish. She had hung it on the bringing. And &ldquo;from Pere&rdquo;? He had thought the fish were from Pere. She meant the box. They could have been from anybody.</p>
<p>&ldquo;You could write it more clearly,&rdquo; says Biel. &ldquo;I&rsquo;ve written it clearly,&rdquo; says his mother. &ldquo;You could think about it. When have I ever told you which box Pere should take them out of?&rdquo;</p>
<p>He does think about it. In eleven years she has never once said anything about Pere&rsquo;s boxes. If she writes &ldquo;with&rdquo;, it is nearly always something that he has to take along. With a bag. With the trolley. With cash. Only with food is it different. Bread with olives. There the olives are in the bread.</p>
<p>On Friday the note says: &ldquo;Get tomatoes for the soup from the garden.&rdquo; He stops at the door. The tomatoes from the garden, or the soup? He knows that there is no soup in the garden. So he goes round the back of the house and doesn&rsquo;t even have to go to the market. When he comes in with the basket, his mother has already put on the water. &ldquo;You see,&rdquo; she says.</p>
<h3>A wrong belief: every sentence has one correct tree</h3>
<p>You would like to believe it, and in the textbook it even looks like it. But for many sentences there are two that are both possible, and only somebody who was there knows which was meant. And even if there is no doubt about the meaning, two linguists sometimes draw it differently, because they belong to different schools. A tree is a tool for bringing order into something, like the lines on a map. Nobody has ever found one in a sentence when they cut it open.</p>
<h3>What you should take with you</h3>
<p>Words in a sentence don&rsquo;t stand in a row, they hang from each other. You can draw this as a mobile with phrases, or as children who are each holding on to one hand. Groups that hang together can be moved, replaced and given as an answer. A grammar is a recipe book, and if you know how often each recipe is used, you can choose between two trees. It then chooses what is usual and not what makes sense.</p>
<p>Something for today: write a sentence with &ldquo;with&rdquo; in it that can be read in two ways. Draw both mobiles. Then change one single word so that only one of them is still possible. You have just done what a good editor does all day long.</p>
''', kw=['attachment ambiguity', 'elephant in my pajamas', 'PCFG', 'rule probability', 'H9', 'Catalan', 'H10', 'CKY', 'NLTK', 'spaCy', 'Stanza'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A constituent is', ['Any two words', 'A group of words that acts as one unit', 'A single letter', 'A sentence boundary'], 1,
       'Think of "the yellow dog".', 'It can move, be replaced by a pro form and answer a question as a unit.')
K.quiz('e', 'In (S (NP (N Fed)) (VP …)), the label of the root is', ['NP', 'S', 'VP', 'N'], 1,
       'The first label after the first bracket.', 'S, the sentence.')
K.quiz('e', 'In a dependency tree, the root of "The student reads books" is', ['The', 'student', 'reads', 'books'], 2,
       'The main verb.', 'reads is attached to ROOT.')
K.quiz('m', 'How many immediate children does put have in "The boy put the tortoise on the rug"?', ['2', '3', '5', '7'], 1,
       'Not grandchildren.', 'boy, tortoise and on.')
K.quiz('m', 'Which test shows that "about drugs" is a constituent?', ['It contains a noun', 'It can move as a block and answer a question alone', 'It is short', 'It ends the sentence'], 1,
       'Movement and fragment tests.', 'John talked [about drugs] [to the children], and "About drugs." as an answer.')
K.quiz('m', 'A dependency tree for 9 words has how many arcs, counting the ROOT arc?', ['8', '9', '10', '18'], 1,
       'One head per word.', 'Each word has exactly one incoming arc.')
K.quiz('m', 'nsubj and obj are', ['Modifier dependencies', 'Argument dependencies', 'POS tags', 'Chunk tags'], 1,
       'Participants the verb needs.', 'Subject and object are arguments of the verb.')
K.quiz('m', 'In Universal Dependencies, "on the rug" attaches as', ['put → on, on → rug', 'put → rug (obl), rug → on (case)', 'rug → put', 'on → put'], 1,
       'Content words are heads.', 'The noun heads the phrase and the preposition is a case marker.')
K.quiz('h', 'In the elephant sentence, the two parses differ in', ['Every rule', 'VP → VP PP against NP → NP PP', 'The lexicon', 'The start symbol'], 1,
       'Shared rules cancel.', 'Only those two rules differ, so the decision compares them.')
K.quiz('h', 'A plain PCFG chooses attachment using', ['The meaning of pajamas', 'Rule frequencies only, not the words', 'A dictionary', 'Word embeddings'], 1,
       'Look at what the product contains.', 'It never looks at elephant or pajamas, which lexicalised parsers fix.')
K.quiz('h', 'Why can a finite state automaton not handle all of English?', ['Too many words', 'Centre embedding needs a stack, like a<sup>n</sup>b<sup>n</sup>', 'It cannot read spaces', 'It has no start state'], 1,
       'Nesting without limit.', 'Matching each subject with its verb needs memory that grows with depth.')
K.quiz('x', 'With 3 prepositional phrases after "V NP", how many projective parses are there?', ['5', '8', '14', '42'], 2,
       'C(k + 1).', 'C₄ = 14.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many arcs, including ROOT, does a dependency tree for a 12 word sentence have?', '12', 'One head per word.',
       ['Every word has exactly one head.', 'The root word\'s head is ROOT.', eq('12 arcs')], check=12, tol=0.01)
K.calc('e', 'Problem H5: (S (NP (Det the) (N dog)) (VP (V chased) (NP (Det a) (N cat)))). How many non terminal nodes?', '9', 'Phrase nodes plus part of speech nodes.',
       ['Phrase nodes: S, NP, VP, NP = 4.', 'Part of speech nodes: Det, N, V, Det, N = 5.', eq('4 + 5 = 9')], check=9, tol=0.01)
K.calc('e', 'With VP → V NP at 0.7 and VP → VP PP at 0.3, are the VP rules a valid distribution? Give their sum.', '1', 'Rules for one non terminal sum to 1.',
       ['VP rules: V NP and VP PP.', '0.7 + 0.3.', eq('= 1.0, valid')], check=1, tol=0.001)
K.calc('m', 'Problem H9: shared rules 1.0 × 0.3 × 0.7 × 1.0 × 0.5 × 0.5. What is the shared factor? Four decimals.', '0.0525', 'Multiply the six.',
       ['1.0 × 0.3 = 0.3.', '× 0.7 = 0.21, × 1.0 = 0.21.', eq('× 0.5 × 0.5 = 0.0525')], check=0.0525, tol=0.00005)
K.calc('m', 'Problem H9: P(VP attachment) = shared 0.0525 × P(VP → VP PP) 0.3. Five decimals.', '0.01575', 'One more rule.',
       ['Shared factor: 0.0525.', 'Extra rule: 0.3.', eq('0.0525 × 0.3 = 0.01575')], check=0.01575, tol=0.000005)
K.calc('m', 'Problem H9: ratio of VP attachment (0.01575) to NP attachment (0.0105)?', '1.5', 'Shared factors cancel.',
       ['Only 0.3 against 0.2 differ.', '0.01575 ÷ 0.0105.', eq('= 1.5, VP attachment wins')], check=1.5, tol=0.001)
K.calc('m', 'A CFG has S → NP VP, NP → Det N with Det → the | a and N → dog | cat, and VP → V NP | V with V → chased | slept. How many sentences does it generate?', '40', 'Count NPs and VPs.',
       ['NP: 2 determiners × 2 nouns = 4.', 'VP: V NP gives 2 × 4 = 8, V alone gives 2, so 10.', eq('S: 4 × 10 = 40')], check=40, tol=0.01)
K.calc('h', 'Problem H10: how many projective parses does "I saw the man on the hill with a telescope" have?', '5', 'Case on where "on the hill" attaches.',
       ['on → man: with → saw, man or hill. 3 parses.', 'on → saw: with → saw or hill, man would cross. 2 parses.', eq('3 + 2 = 5 = C₃')], check=5, tol=0.01)
K.calc('h', 'Catalan C₅ = 10! ÷ (6! × 5!) gives the parses for 4 PPs. Compute it.', '42', '10! = 3,628,800.',
       ['6! = 720 and 5! = 120, product 86,400.', '3,628,800 ÷ 86,400.', eq('= 42')], check=42, tol=0.01)
K.calc('h', 'In the pcfg animation, P(VP → V NP) = 1 − P(VP → VP PP). With P(VP → VP PP) = 0.3, what P(NP → NP PP) makes the two parses tie?', '0.3', 'Set the two differing products equal.',
       ['VP attach ∝ 0.3 × 0.7.', 'NP attach ∝ 0.7 × P(NP → NP PP).', eq('0.21 = 0.7 x gives x = 0.3')], check=0.3, tol=0.001)
K.calc('x', 'CKY parsing costs about n³ × |G|. For a 30 word sentence and |G| = 1,000 rules, how many basic steps?', '27000000', 'Cube then multiply.',
       ['n³ = 27,000.', '× 1,000 rules.', eq('27,000,000')], check=27000000, tol=0.5)

# ---------------------------------------------------------------- assignments
K.assign('count', 'm', 'Read a bracketed tree',
         '<p>Write <code>tree_stats(s)</code> for a bracketed tree string. Return (phrase nodes, part of speech nodes, leaves) as counts. A part of speech node is a bracket whose only child is a word.</p>',
         '''
def tree_stats(s):
    # your code here
    pass
''', [('tree_stats("(S (NP (Det the) (N dog)) (VP (V chased) (NP (Det a) (N cat))))")', (4, 5, 5)),
      ('tree_stats("(S (NP (N Fed)) (VP (V raises) (NP (N interest) (N rates))))")', (4, 4, 4))],
         '''
def tree_stats(s):
    t = s.replace("(", " ( ").replace(")", " ) ").split()
    phrases = pos = 0
    for i in range(len(t) - 3):
        if t[i] == "(":
            if t[i + 2] not in "()" and t[i + 3] == ")":
                pos += 1
            else:
                phrases += 1
    return (phrases, pos, pos)
''', 'Split the brackets into tokens. After "(", look two tokens ahead: a word there means a part of speech node.', '<p>Every leaf hangs from exactly one part of speech node, so leaves equal part of speech nodes in a treebank style tree.</p>')
K.assign('dtree', 'h', 'Is it a valid projective dependency tree?',
         '<p>Write <code>check(head)</code>. head[i] is the head of word i + 1, with 0 for ROOT. Return (is_tree, is_projective). is_tree means exactly one root and every word reaches ROOT without a cycle. is_projective means no two arcs cross (arcs a and b cross when a.left &lt; b.left &lt; a.right &lt; b.right). If it is not a tree, return False for both.</p>',
         '''
def check(head):
    # your code here
    pass
''', [('check([2, 3, 0, 5, 3, 3, 8, 6])', (True, True)), ('check([2, 0, 2, 2])', (True, True)),
      ('check([2, 1, 0])', (False, False)), ('check([0, 4, 1, 1])', (True, False))],
         '''
def check(head):
    n = len(head)
    if sum(1 for h in head if h == 0) != 1:
        return (False, False)
    for i in range(1, n + 1):
        seen, j = set(), i
        while j != 0:
            if j in seen:
                return (False, False)
            seen.add(j)
            j = head[j - 1]
    arcs = [(min(h, d), max(h, d)) for d, h in enumerate(head, 1) if h]
    for a in arcs:
        for b in arcs:
            if a[0] < b[0] < a[1] < b[1]:
                return (True, False)
    return (True, True)
''', 'Follow heads upwards from each word, remembering where you have been.', '<p>In the last test the arc 1 → 3 and the arc 4 → 2 cross, so the tree is valid but not projective.</p>')
K.assign('pcfgp', 'm', 'Score a parse with a PCFG',
         '<p>Write <code>tree_prob(rules, used)</code>. rules maps a rule string such as "VP->V NP" to its probability and used lists the rules a parse uses, with repeats. Return the product rounded to 6 decimals.</p>',
         '''
def tree_prob(rules, used):
    # your code here
    pass
''', [('tree_prob({"S->NP VP": 1.0, "NP->Pro": 0.3, "NP->Det N": 0.5, "VP->V NP": 0.7, "VP->VP PP": 0.3, "PP->P NP": 1.0}, ["S->NP VP", "NP->Pro", "VP->VP PP", "VP->V NP", "NP->Det N", "PP->P NP", "NP->Det N"])', 0.01575),
      ('tree_prob({"S->NP VP": 1.0, "NP->Pro": 0.3, "NP->Det N": 0.5, "NP->NP PP": 0.2, "VP->V NP": 0.7, "PP->P NP": 1.0}, ["S->NP VP", "NP->Pro", "VP->V NP", "NP->NP PP", "NP->Det N", "PP->P NP", "NP->Det N"])', 0.0105)],
         '''
def tree_prob(rules, used):
    p = 1.0
    for r in used:
        p *= rules[r]
    return round(p, 6)
''', 'A parse is just a bag of rules. Multiply them.', '<p>These are the two elephant parses from problem H9.</p>')

K.must('Constituents', 'Groups that act as one unit. Tests: movement, substitution by a pro form, fragment answer, coordination, clefting.')
K.must('CFG', 'Four tuple (N, Σ, R, S). Rules A → β. Bracket notation stores trees. Penn Treebank supplies trees and rule counts.')
K.must('Dependencies', 'Head → dependent arcs with labels (nsubj, obj, det). A tree: one head per word, n arcs with ROOT, no cycles. UD makes content words heads.')
K.must('PCFG', 'P(tree) = product of rule probabilities, rules for each non terminal sum to 1. Elephant: VP attach 0.01575 against 0.0105, ratio 1.5.')
K.must('Ambiguity growth', 'k PPs give Catalan C(k + 1) parses: 2, 5, 14, 42. CKY parses in O(n³).')

T = K.topic(
    slug='syntax', topic='syntax', step=(5, 'Tagging and syntax', 'nlp-syntax', 'Tag every word with its part of speech using HMMs and Viterbi, mark chunks and names with IOB, and draw constituency and dependency trees.', 'College and masters'),
    title='Constituency and dependency syntax', short='Syntax', badge='5.5', minutes=50,
    lead='Find the phrases a sentence is built from, draw them as constituency and dependency trees, and let a probabilistic grammar decide who wore the pajamas.',
    desc='Constituents and the tests that find them, bracket notation and Fed raises interest rates, context free grammars, dependency trees with The boy put the tortoise on the rug, argument and modifier labels, Universal Dependencies, the elephant in my pajamas decided by a PCFG, Catalan growth of attachment ambiguity, and NLTK, spaCy and Stanza.',
    summary='Constituency tests, CFGs, dependency trees, PCFGs, attachment ambiguity and Catalan growth.',
    keywords=['constituency', 'dependency', 'CFG', 'PCFG', 'parse tree', 'attachment ambiguity', 'Universal Dependencies', 'Catalan'],
    recap='<p>Phrase structure nests words into constituents that pass movement and substitution tests. Dependency structure links each word to its head in a tree. When a sentence has several trees, a PCFG multiplies rule probabilities to choose, and the number of candidate trees grows as the Catalan numbers.</p>')
