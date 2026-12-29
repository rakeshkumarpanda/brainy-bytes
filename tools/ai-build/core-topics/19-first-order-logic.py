# Chapter 7.3: first order logic, syntax and semantics. Follows Russell and Norvig, AIMA 4th ed., chapter 8
# (why first order logic, ontological commitments, models with Richard, John and the crown, terms, atomic and complex
# sentences, quantifiers and their pitfalls, equality, database semantics, the kinship domain, the wumpus world in
# first order logic, and the knowledge engineering process).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('model', r'''
# A small model: the objects and which relations hold. Then check quantified sentences by looping over objects.
objects = ["Richard", "John", "TheCrown"]
person = {"Richard", "John"}
king = {"John"}
crown = {"TheCrown"}
on_head = {("TheCrown", "John")}
brother = {("Richard", "John"), ("John", "Richard")}

# for all x: King(x) => Person(x)
print("all kings are persons:", all((x not in king) or (x in person) for x in objects))
# for all x: King(x) and Person(x)   (the common mistake)
print("everything is a king and a person:", all((x in king) and (x in person) for x in objects))
# exists x: Crown(x) and OnHead(x, John)
print("a crown is on John's head:", any((x in crown) and ((x, "John") in on_head) for x in objects))
# for all x: Person(x) => exists y: Brother(x, y)
print("every person has a brother:", all((x not in person) or any((x, y) in brother for y in objects) for x in objects))
''')

K.code('kin', r'''
# The kinship domain: define new relations from Parent with rules, then use them.
parent = [("Elizabeth", "Charles"), ("Philip", "Charles"), ("Elizabeth", "Anne"),
          ("Charles", "William"), ("Charles", "Harry")]

def children(p):
    return [c for a, c in parent if a == p]

def grandparents(x):
    # GrandParent(g, x) <=> exists p: Parent(g, p) and Parent(p, x)
    out = []
    for g, p in parent:
        if (p, x) in parent and g not in out:
            out.append(g)
    return out

def siblings(x):
    # Sibling(x, y) <=> x != y and exists p: Parent(p, x) and Parent(p, y)
    out = []
    for p, c in parent:
        if c == x:
            for s in children(p):
                if s != x and s not in out:
                    out.append(s)
    return out

print("grandparents of William:", grandparents("William"))
print("siblings of Charles:", siblings("Charles"))
print("siblings of Harry:", siblings("Harry"))
''')

K.lesson('why', 'Why we need more than propositional logic', f'''
<h3>The noticeboard with sixteen notes</h3>
<p>A holiday camp has sixteen huts. The manager wants to say: &ldquo;Whoever lives in a hut cleans it.&rdquo; She could write a note for every hut. &ldquo;Whoever lives in hut 1 cleans hut 1. Whoever lives in hut 2 cleans hut 2.&rdquo; Sixteen notes. If a hut is built on, she has to write a new one. Nobody does that. She writes one sentence with &ldquo;every&rdquo; in it.</p>
<p>The logic from the last two chapters could not do this. It only knew whole statements with a letter for each. &ldquo;Hut 1 is clean&rdquo; was P, &ldquo;hut 2 is clean&rdquo; was Q, and it did not see that the two have anything to do with each other. For it they were as foreign to each other as butter and Tuesday.</p>
{src('Russell and Norvig, AIMA 4th ed., section 8.1. The uploaded slides do not cover logic, so this step follows the textbook.')}
{wwh('First order logic (FOL, also called predicate logic) talks about <b>objects</b>, the <b>relations</b> between them and <b>functions</b> that map objects to objects. Quantifiers let one sentence speak about all objects, or about some object.',
     'Propositional logic has no way to say "a room is breezy if and only if a neighbouring room has a pit" once. It needs a separate sentence for every room: 16 rooms, 16 sentences, and a new set for every cave size. Natural language and mathematics talk about objects and their relations all the time.',
     'Replace fixed symbols like P<sub>1,2</sub> by atoms such as Pit([1,2]) built from a predicate and terms, and add ∀ (for all) and ∃ (there exists). One sentence, ∀s Breezy(s) ⇔ ∃r Adjacent(r, s) ∧ Pit(r), now covers every room of every cave.')}
<p>First order logic looks inside the sentence. There are things: huts, people, crowns. There are relations between them: lives in, is the brother of, is lying on. And there are two small words that change everything: every and some.</p>
{table(['Language (AIMA figure 8.1)', 'What exists in the world (ontological commitment)', 'What an agent believes about facts (epistemological commitment)'], [
    ['Propositional logic', 'facts', 'true, false, unknown'],
    ['First order logic', 'facts, objects, relations', 'true, false, unknown'],
    ['Temporal logic', 'facts, objects, relations, times', 'true, false, unknown'],
    ['Probability theory', 'facts', 'a degree of belief between 0 and 1'],
    ['Fuzzy logic', 'facts with a degree of truth between 0 and 1', 'a known interval value']])}
<p>The table asks two questions of each language. What does it think there is in the world? And what can one believe about it? Our new language thinks that there are things and relations. But it is just as stubborn as the old one when it comes to believing: true, false, or I don&rsquo;t know. &ldquo;Probably&rdquo; does not exist for it. For that there is probability, and that begins with step 9.</p>
''', kw=['first order logic', 'predicate logic', 'objects', 'relations', 'functions', 'ontological commitment', 'epistemological commitment'])

K.lesson('syntax', 'Syntax: terms, atoms and sentences', f'''
<h3>Names, relations, and &ldquo;the mother of&rdquo;</h3>
<p>&ldquo;Anna is the sister of Ben.&rdquo; In it there are two names and one relation. &ldquo;Ben&rsquo;s mother is tired.&rdquo; There something else appears. &ldquo;Ben&rsquo;s mother&rdquo; is also somebody, but one has not used her name. One has got to her by way of Ben.</p>
{src('AIMA 4th ed., section 8.2.')}
{table(['Element', 'What it names', 'Examples'], [
    ['Constant symbol', 'one object', 'Richard, John, M1, 2'],
    ['Predicate symbol', 'a relation (true or false for its arguments)', 'Brother(·, ·), King(·), Adjacent(·, ·)'],
    ['Function symbol', 'a function: objects in, one object out', 'LeftLeg(·), Mother(·), +'],
    ['Variable', 'any object, to be fixed by a quantifier', 'x, y, s'],
    ['Term', 'a constant, a variable, or a function applied to terms', 'John, x, LeftLeg(John), Mother(Mother(x))'],
    ['Atomic sentence', 'a predicate applied to terms, or term = term', 'Brother(Richard, John), Father(x) = John'],
    ['Complex sentence', 'atoms joined by ¬ ∧ ∨ ⇒ ⇔', 'King(Richard) ∨ King(John)'],
    ['Quantified sentence', '∀x S or ∃x S', '∀x King(x) ⇒ Person(x)']])}
<p>So there are three kinds of words. Constants are names: Richard, John. Predicates are relations or properties. One puts the things in, and what comes out is true or false: <code>Brother(Richard, John)</code>, <code>King(John)</code>. Functions are the &ldquo;the … of&rdquo;. One puts a thing in, and another thing comes out: <code>Mother(John)</code>.</p>
<p>The difference between the last two is important, and it is easy to confuse them because they are written in the same way. Ask: can I answer it with yes or no? &ldquo;King(John)&rdquo;: yes. So it is a sentence. &ldquo;LeftLeg(John)&rdquo;: &ldquo;yes&rdquo; is a silly answer to that. So it is a term, a description of a thing. It is the difference between &ldquo;Is John king?&rdquo; and &ldquo;John&rsquo;s leg&rdquo;.</p>
<p>A function always has to deliver exactly one thing. &ldquo;The mother of&rdquo; is all right, everybody has one. &ldquo;The brother of&rdquo; is not, because some have none and some have three. That is why &ldquo;brother&rdquo; is a relation.</p>
{note('In this course and in the animations, names that start with a lower case letter are variables, and names that start with a capital letter are constants, predicates or functions. Prolog uses the opposite convention.', 'tip')}
''', kw=['syntax', 'constant', 'predicate', 'function symbol', 'variable', 'term', 'atomic sentence', 'quantifier'])

K.lesson('semantics', 'Semantics: models and interpretations', f'''
<h3>A small stage</h3>
<p>When is such a sentence true? For that one needs a world again. But now a world is not a row of ticks any more. It is a small stage with things on it.</p>
{src('AIMA 4th ed., section 8.2.1 and figure 8.2.')}
{steps('The textbook model (figure 8.2)', [
    'Domain: Richard the Lionheart, King John, the left legs of each, and a crown. Five objects.',
    'Relations: the brother relation holds for (Richard, John) and (John, Richard). OnHead holds for (crown, John). Person holds for Richard and John. King holds for John only. Crown holds for the crown.',
    'Function: LeftLeg maps Richard to Richard\'s left leg and John to John\'s left leg.',
    'Brother(Richard, John) is true here, King(Richard) is false.',
    eq('an atom is true when the objects named by its terms are in the relation named by its predicate')])}
<p>Imagine it as a puppet theatre. There are five things on the stage: Richard, John, one left leg each, and a crown. Then somebody determines who is what. The names are hung round the puppets&rsquo; necks. For &ldquo;king&rdquo; there is a list with one entry. For &ldquo;brother&rdquo; there is a list with two pairs. And for &ldquo;left leg of&rdquo; there is an arrow from each to his leg.</p>
<p>The list with the pairs deserves a second look. A relation is nothing more mysterious than a list of all those for whom it is true. <code>Brother</code> is the list (Richard, John), (John, Richard). If somebody asks, one looks it up.</p>
{viz('folmodel')}
<p>In the animation you see the list and the sentence. With &ldquo;for all&rdquo; the program goes through one thing after another and has to say yes for each. With &ldquo;there is&rdquo; it goes through them until one works. Take the first tip and pay attention to the crown. &ldquo;All kings are persons.&rdquo; The crown is not a king. So the promise &ldquo;if king, then person&rdquo; is not broken for it. It is counted as true. That is the uncle on the rainy Sunday from chapter 7.1.</p>
{code('model')}
<p>The program has the same stage. <code>all(...)</code> is &ldquo;for all&rdquo;, <code>any(...)</code> is &ldquo;there is&rdquo;. The first two lines of the output are the important ones. &ldquo;All kings are persons&rdquo; is true. &ldquo;Everything is a king and a person&rdquo; is false, because the crown is neither one nor the other, and Richard is not a king. In English the two sound related. In logic they are miles apart.</p>
{note('First order logic has infinitely many models: any domain size from 1 upwards, and every interpretation of every symbol. So entailment cannot be checked by listing models, as we did with truth tables.', 'warn')}
<p>With the old logic one could write down all the worlds. Here that no longer works. The stage may hold three things or three million. So there are infinitely many worlds, and nobody will ever have gone through all of them. How one can nevertheless prove something is what the next chapter is about.</p>
''', kw=['model', 'domain', 'interpretation', 'Richard', 'King John', 'crown'])

K.lesson('quant', 'Quantifiers and their traps', f'''
<h3>Every and some</h3>
{src('AIMA 4th ed., section 8.2.6.')}
{table(['Sentence', 'Read as', 'True when'], [
    ['∀x King(x) ⇒ Person(x)', 'all kings are persons', 'for every object, if it is a king then it is a person'],
    ['∃x Crown(x) ∧ OnHead(x, John)', 'some crown is on John\'s head', 'at least one object is a crown and on John\'s head'],
    ['∀x ∃y Loves(x, y)', 'everybody loves somebody', 'for each x there is a y (maybe different for each x)'],
    ['∃y ∀x Loves(x, y)', 'there is someone whom everybody loves', 'one y works for all x']])}
<p>Read the last two lines very slowly. &ldquo;Everybody loves somebody.&rdquo; You love your sister, your neighbour loves his dog&rsquo;s vet, each has somebody of their own. &ldquo;There is somebody whom everybody loves.&rdquo; One single person, loved by all. The words are almost the same, only the order is different. The second is a much bigger claim.</p>
<p>You can hear this in everyday life. &ldquo;Every room has a key&rdquo; and &ldquo;there is a key for every room&rdquo; are both normal sentences in a hotel. In the first case the porter hands you yours. In the second he has a master key in his pocket. If you order the locks, you had better ask what was meant.</p>
{table(['Rule of thumb', 'Why'], [
    ['∀ goes with ⇒', '∀x King(x) ∧ Person(x) says everything is a king and a person, which is far too strong'],
    ['∃ goes with ∧', '∃x Crown(x) ⇒ OnHead(x, John) is true as soon as one object is not a crown, so it says almost nothing'],
    ['Order matters for mixed quantifiers', '∀x ∃y and ∃y ∀x mean different things'],
    ['The same kind can be swapped', '∀x ∀y ≡ ∀y ∀x, ∃x ∃y ≡ ∃y ∃x']])}
<p>The first two lines contain the two mistakes that nearly everybody makes at the beginning. **&ldquo;Every&rdquo; goes with &ldquo;if … then&rdquo;.** &ldquo;All the children in the class have an exercise book&rdquo; does not mean: everything in the world is a child in the class and has an exercise book. It means: if something is a child in the class, then it has one. All the others are not meant.</p>
<p>**&ldquo;Some&rdquo; goes with &ldquo;and&rdquo;.** &ldquo;There is a child with a red jacket&rdquo; means: there is a thing which is a child and has a red jacket. If one wrote &ldquo;if&rdquo; here, any old thing would do. The table is not a child, so the promise is kept, so the sentence is true. But one did not want to say anything about tables.</p>
{fxs(
    fx('De Morgan for quantifiers', '∀x ¬P ≡ ¬∃x P, ¬∀x P ≡ ∃x ¬P, ∀x P ≡ ¬∃x ¬P, ∃x P ≡ ¬∀x ¬P', '"Nobody likes parsnips" = "everybody dislikes parsnips".', key=True),
    fx('∀ as a big AND, ∃ as a big OR', '∀x P(x) ≡ P(o<sub>1</sub>) ∧ P(o<sub>2</sub>) ∧ ..., ∃x P(x) ≡ P(o<sub>1</sub>) ∨ P(o<sub>2</sub>) ∨ ...', 'Over a finite domain with objects o<sub>1</sub>, o<sub>2</sub>, ...'))}
<p>The first box you use without noticing. &ldquo;Nobody likes parsnips&rdquo; is the same as &ldquo;everybody dislikes parsnips&rdquo;. &ldquo;Not everybody has paid&rdquo; is the same as &ldquo;somebody has not paid&rdquo;. When a &ldquo;not&rdquo; jumps over an &ldquo;every&rdquo;, it turns into a &ldquo;some&rdquo;, and the other way round. The reason is in the second box: &ldquo;every&rdquo; is a very long &ldquo;and&rdquo;, &ldquo;some&rdquo; is a very long &ldquo;or&rdquo;, and that is De Morgan.</p>
<p>Then there is one more small sign, the equals sign. &ldquo;Richard has at least two brothers.&rdquo; If you write: &ldquo;there is an x and a y, both are his brothers&rdquo;, then x and y could be the same person whom one has counted twice. One has to say explicitly that they are different. People take that for granted. Logic takes nothing for granted.</p>
{deep('Database semantics', '<p>Databases and Prolog assume three extra things: <b>unique names</b> (different constants name different objects), the <b>closed world</b> assumption (an atom not known to be true is false), and <b>domain closure</b> (there are no objects other than those named). Under these rules "Richard has two brothers, John and Geoffrey" is simply Brother(John, Richard) ∧ Brother(Geoffrey, Richard). In full first order logic you must add ¬(John = Geoffrey) and say that no one else is a brother.</p>')}
<p>The box describes how databases save themselves this trouble. They agree on three things: two names are two people, what is not in the list is false, and there is nobody but those in the list. This is how a guest list works at the door. Whoever is not on it is not invited. Pure logic would say: &ldquo;I don&rsquo;t know anything about you.&rdquo;</p>
''', kw=['universal quantifier', 'existential quantifier', 'nested quantifiers', 'De Morgan quantifiers', 'equality', 'database semantics', 'closed world'])

K.lesson('use', 'Using first order logic: kinship and the wumpus world', f'''
<h3>A family, a cave</h3>
<p>The best exercise ground is one&rsquo;s own family. One relation is enough as a basis: who is a parent of whom. Everything else can be defined.</p>
{src('AIMA 4th ed., section 8.3.')}
{table(['Kinship axiom', 'Meaning'], [
    ['∀m, c Mother(c) = m ⇔ Female(m) ∧ Parent(m, c)', 'a mother is a female parent'],
    ['∀w, h Husband(h, w) ⇔ Male(h) ∧ Spouse(h, w)', 'a husband is a male spouse'],
    ['∀p, c Parent(p, c) ⇔ Child(c, p)', 'parent and child are inverse relations'],
    ['∀g, c Grandparent(g, c) ⇔ ∃p Parent(g, p) ∧ Parent(p, c)', 'a grandparent is a parent of a parent'],
    ['∀x, y Sibling(x, y) ⇔ x ≠ y ∧ ∃p Parent(p, x) ∧ Parent(p, y)', 'siblings share a parent and are different people']])}
<p>A grandparent is a parent of a parent. A sibling is somebody else with whom one shares a parent. With the last one there is a small x ≠ y, and if one forgets it, everybody is their own sibling. That is no joke. It is one of the most common mistakes in real databases.</p>
{code('kin')}
<p>The program has five pairs, nothing else. From these it gets grandparents and siblings. Nobody ever told it that Harry is William&rsquo;s brother. For <code>grandparents</code> it looks for someone in the middle: somebody who is a child of g and a parent of x. That is the &ldquo;there is a p&rdquo; in the sentence. For <code>siblings</code> there is <code>if s != x</code>, that is the small ≠.</p>
{table(['Wumpus world in FOL', 'Meaning'], [
    ['∀x, y, a, b Adjacent([x, y], [a, b]) ⇔ (x = a ∧ (y = b − 1 ∨ y = b + 1)) ∨ (y = b ∧ (x = a − 1 ∨ x = a + 1))', 'which rooms are neighbours, for any cave size'],
    ['∀s Breezy(s) ⇔ ∃r Adjacent(r, s) ∧ Pit(r)', 'one sentence for every room'],
    ['∀t, s At(Agent, s, t) ∧ Breeze(t) ⇒ Breezy(s)', 'what a percept at time t tells about room s']])}
<p>And here is the reward for all our efforts. In the old logic the breeze needed a rule for each room, sixteen of them. Now one line says it for all rooms, in a cave of any size. &ldquo;A room is breezy if and only if there is a neighbouring room with a hole.&rdquo; This is the sentence you would say to a person as well.</p>
{steps('The knowledge engineering process (AIMA 8.4)', [
    'Identify the questions the KB must answer.',
    'Assemble the relevant knowledge, often by talking to experts.',
    'Decide on a vocabulary of predicates, functions and constants (an ontology).',
    'Encode general knowledge about the domain as axioms.',
    'Encode the specific problem instance as facts.',
    'Pose queries to an inference procedure and get answers.',
    eq('debug the KB: a wrong answer means a missing or wrong axiom')])}
<p>These are the steps when one really builds such a thing. The third one, choosing the words, is the most difficult and the most important. Should &ldquo;red&rdquo; be a property or a thing? Is &ldquo;marriage&rdquo; a relation between two people, or a thing of its own with a date and a place? There is no right answer that would be true for all time. It depends on what one wants to ask later. If somebody asks &ldquo;since when?&rdquo;, it has to be a thing.</p>
''', kw=['kinship', 'axioms', 'wumpus world FOL', 'adjacent', 'knowledge engineering', 'ontology'])

K.lesson('maths', 'The maths: counting interpretations', f'''
<h3>Counting stages</h3>
{fxs(
    fx('Interpretations over a fixed domain of d objects', 'd<sup>c</sup> × (2<sup>d</sup>)<sup>u</sup> × (2<sup>d²</sup>)<sup>b</sup>', 'c constants (each names one of d objects), u unary predicates (each is any subset of the d objects), b binary predicates (any subset of the d² pairs). Functions add more.', key=True),
    fx('A k-ary relation', '2<sup>d<sup>k</sup></sup> possible extensions', 'There are d<sup>k</sup> tuples, each in or out.'),
    fx('Grounding ∀', '∀x P(x) becomes d ground sentences', 'Over a finite domain, FOL can be turned into propositional logic. Functions make the set of ground terms infinite.'))}
<p>How many different stages can one build with d things? For each name one chooses who wears it: d possibilities. For each property one goes through the things and decides yes or no: 2 to the power of d. For each relation between two one goes through all the pairs, that is d times d. And everything is multiplied together.</p>
{steps('Worked example: 2 constants, 1 binary predicate, d = 2 objects', [
    'Constants: 2² = 4 ways to map 2 constants to 2 objects.',
    'Binary predicate: d² = 4 pairs, so 2⁴ = 16 possible relations.',
    '4 × 16 = 64.',
    eq('64 interpretations for d = 2, and more for every larger d')])}
<p>Two names, one relation, two things. 4 ways of hanging up the names, 16 ways of filling the list, 64 stages altogether. And that is for two things only. With three it is already 9 × 512, that is 4,608.</p>
{steps('Worked example: ∀x ∃y Loves(x, y) over d = 3 people', [
    'Grounded, it is (L(a, a) ∨ L(a, b) ∨ L(a, c)) ∧ (L(b, a) ∨ ...) ∧ (L(c, a) ∨ ...).',
    'That is 3 clauses of 3 literals each.',
    'Each person needs at least one person they love.',
    eq('3 × 3 = 9 ground atoms involved')])}
<p>And here you see how a sentence with &ldquo;every&rdquo; and &ldquo;some&rdquo; turns into one without. With three people one can write everything out. &ldquo;Every&rdquo; becomes three lines with &ldquo;and&rdquo; between them, &ldquo;some&rdquo; becomes &ldquo;or&rdquo; in each line. Everybody has to love somebody, and who may be one of the three, themselves included. As long as the number of things is fixed, one can always go back to the old logic in this way.</p>
''', kw=['number of interpretations', 'grounding', 'k-ary relation', 'counting models'])

K.lesson('compare', 'First order logic against its neighbours', f'''
<h3>How much a language should be able to do</h3>
{versus('Choosing a logic', ['', 'Propositional', 'First order', 'Higher order', 'Description logics'], [
    ['Talks about', 'fixed facts', 'objects, relations, functions', 'also relations of relations', 'classes and properties'],
    ['Can quantify over', 'nothing', 'objects', 'relations and functions too', 'objects, in limited patterns'],
    ['Entailment decidable', 'Yes', 'Semidecidable: a yes answer is found if true, but a search may never end if false', 'No complete proof method exists', 'Yes, for most variants'],
    ['Compactness', 'Low: one sentence per case', 'High', 'Highest', 'High for taxonomies'],
    ['Used in', 'SAT, hardware checking', 'Theorem provers, Prolog, databases', 'Proof assistants such as Coq and Lean', 'Web ontologies (OWL), medical terms (SNOMED)']],
    'first order logic is the usual choice: rich enough for most knowledge, with sound and complete proof methods (chapter 7.4), at the price that a proof search for a false query may not stop.')}
<p>More expressive is not simply better. The more one can say, the harder it gets to check it. With the old logic there is always an answer, even if it takes a while. With the new one there is only half a guarantee: if something follows, one can find that out. If it does not follow, it may be that one goes on searching for ever and never learns it. That is not a weakness of the programs. It was proved in 1936 that nobody will ever be able to build a better one.</p>
<p>That is why there are languages that deliberately can do less. Like a kitchen knife with a guard.</p>
{scene('SQL is first order logic', '<p>A relational database query is a first order formula. SELECT name FROM person p WHERE EXISTS (SELECT * FROM parent q WHERE q.child = p.name) asks for all x with ∃y Parent(y, x). Codd built the relational model on this link in 1970, and database query languages still follow it.</p>')}
<p>You may have been using this logic for years without knowing it. Every query to a database is a sentence with &ldquo;some&rdquo; and &ldquo;every&rdquo;. <code>WHERE EXISTS</code> is &ldquo;there is&rdquo;. And if somebody writes &ldquo;customers who have never ordered anything&rdquo;, this is a &ldquo;there is no&rdquo;.</p>
''', kw=['comparison', 'higher order logic', 'description logic', 'semidecidable', 'SQL', 'Codd'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the hut to the undecidable</h3>
{ladder(
    '<p>Instead of a separate yes or no fact for every room, say things about all rooms at once: "every room next to a pit is breezy". First order logic gives you words for things (objects), how they relate, and "all" and "some".</p>',
    '<p>Terms name objects, atoms are predicates on terms, sentences combine atoms with connectives, ∀ and ∃. A model has a domain and an interpretation. Use ∀ with ⇒ and ∃ with ∧. Quantifier order matters. Equality and database semantics change what a list of facts means.</p>',
    '<p>Gödel\'s completeness theorem (1929): every entailed sentence has a proof, so entailment is semidecidable. Church and Turing (1936): entailment is not decidable. Löwenheim and Skolem: a set of sentences with an infinite model has models of every infinite size, so FOL cannot pin down the natural numbers exactly.</p>',
    '<p>Research uses decidable fragments of FOL (the two variable fragment, guarded fragments, description logics), SMT solvers that combine SAT with theories such as arithmetic, and the encoding of commonsense knowledge (Cyc, knowledge graphs) in first order style.</p>')}
<h3>A second example: the keys of Gmunden</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small sailing club in Gmunden has a new caretaker, Resi, and she gets a sheet with rules from her predecessor. &ldquo;Every boat has a key. There is a key for the boathouse. Every member may use some boat. Nobody may use a boat that is being repaired.&rdquo; Resi thinks that is clear. By the end of May she knows that not a single sentence was clear.</p>
<p>It begins with &ldquo;every boat has a key&rdquo;. She orders eleven locks. The predecessor, old Alois, comes along and sees them. &ldquo;Why so many? It&rsquo;s one key.&rdquo; &ldquo;It says every boat has a key.&rdquo; &ldquo;Yes. The same one.&rdquo; He meant: there is a key that fits every boat. He had written: for every boat there is one. Eleven locks lie on the table and look at the two of them.</p>
<p>Then &ldquo;every member may use some boat&rdquo;. Young Severin comes on a Saturday and wants to use the big yacht. &ldquo;It says I may use some boat.&rdquo; Resi had read it like this: for every member there is a certain boat, and it is written on a list. Severin had read it like this: any one that I like. They look for the list. There is one, in a drawer. Next to Severin&rsquo;s name it says &ldquo;the green dinghy&rdquo;.</p>
<p>Resi begins to rewrite the rules in the evening. Her niece Lea, who is studying mathematics, sits next to her. &ldquo;Write if in it whenever it says every,&rdquo; says Lea. &ldquo;&rsquo;If something is a boat of the club, then the big key fits it.&rsquo;&rdquo; &ldquo;That sounds stiff.&rdquo; &ldquo;But then nobody can say that the key also has to fit your car.&rdquo;</p>
<p>With the repairs it is a bit more difficult. &ldquo;Nobody may use a boat that is being repaired.&rdquo; &ldquo;Who is nobody?&rdquo; asks Lea. &ldquo;Nobody.&rdquo; &ldquo;Not the mechanic either?&rdquo; Resi puts down her pencil. The mechanic has to take it out on the lake for a trial. In the end it says: &ldquo;If a boat is being repaired and somebody uses it, then this person is the mechanic.&rdquo;</p>
<p>They also find two that nobody has ever noticed. &ldquo;Every member has a deputy.&rdquo; &ldquo;May one be one&rsquo;s own deputy?&rdquo; asks Lea. It turns out that four people had written down themselves. So &ldquo;somebody else&rdquo; is added. And: &ldquo;The deputy of a member pays the fee if the member does not pay it.&rdquo; &ldquo;&rsquo;The deputy&rsquo; only works if there is exactly one,&rdquo; says Lea. Two have three deputies. All of them had thought that one of the others was paying.</p>
<p>The new sheet has nine sentences instead of four. Alois reads it, moves his lips, and says: &ldquo;That&rsquo;s exactly what I meant.&rdquo; Resi hangs it on the door, beside the hook with the one key.</p>
<h3>A wrong belief: &ldquo;all unicorns are pink&rdquo; must be false, because there are none</h3>
<p>In logic it is true. The sentence is a promise: &ldquo;if something is a unicorn, it is pink.&rdquo; To break it, one would need a unicorn that is not pink. There is none. So nobody can have broken it. &ldquo;All unicorns are green&rdquo; is just as true. In everyday life it sounds absurd, because we hear along with &ldquo;all&rdquo; that there are some. If one wants to say that, one has to say it as well. In a program this is a real trap. &ldquo;All tests have passed&rdquo; is also true if no test was run.</p>
''', kw=['Gödel completeness', 'Church Turing', 'Löwenheim Skolem', 'SMT', 'decidable fragments', 'knowledge graphs'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>First order logic has names, properties, relations and &ldquo;the … of&rdquo;, and it has &ldquo;every&rdquo; and &ldquo;some&rdquo;. A world is a stage with things on it and with lists of who stands in which relation. &ldquo;Every&rdquo; goes together with &ldquo;if … then&rdquo;, &ldquo;some&rdquo; goes together with &ldquo;and&rdquo;. The order of the two makes a big difference. When a &ldquo;not&rdquo; jumps over one of them, it turns into the other. One sentence can now speak about all rooms, and the price is that nobody can list all the worlds any more.</p>
{recap([
    'First order logic talks about objects, relations and functions, and quantifies over objects with ∀ and ∃.',
    'Terms (constants, variables, functions of terms) name objects. Atoms apply predicates to terms. Sentences combine atoms.',
    'A model has a domain and an interpretation. There are infinitely many models, so we cannot list them.',
    'Use ∀ with ⇒ and ∃ with ∧. ∀x ∃y differs from ∃y ∀x. ¬∀x P ≡ ∃x ¬P.',
    'Knowledge engineering: questions, knowledge, vocabulary, general axioms, instance facts, queries, debugging.'],
    'chapter 7.4 shows how to reason in first order logic: unification, chaining and resolution.')}
<p>Something for today: find a rule on a notice, in a stairwell or on a ticket, with &ldquo;every&rdquo;, &ldquo;all&rdquo;, &ldquo;no&rdquo; or &ldquo;a&rdquo; in it. Write down two ways in which one can understand it, and describe a case in which they give a different answer.</p>
{nbcard('first-order-logic', 'Check quantified sentences in a small model and derive kinship relations, then write quantifier checks, kinship rules and an interpretation counter yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In first order logic, LeftLeg(John) is', ['a sentence', 'a term that names an object', 'a predicate', 'a quantifier'], 1,
       'It is a leg.', 'A function applied to a term gives a term.')
K.quiz('e', 'Which quantifier means "there exists"?', ['∀', '∃', '¬', '⇒'], 1,
       'Backwards E.', '∃x P(x): some object makes P true.')
K.quiz('e', 'What does FOL add to propositional logic?', ['Numbers only', 'Objects, relations, functions and quantifiers', 'Probabilities', 'Time'], 1,
       'Ontological commitment.', 'Facts plus objects and relations.')
K.quiz('e', 'A model of FOL consists of', ['a truth table', 'a domain of objects and an interpretation of the symbols', 'only constants', 'a list of rules'], 1,
       'Section 8.2.', 'The interpretation fixes what each symbol means.')
K.quiz('m', 'The right way to say "all kings are persons" is', ['∀x King(x) ∧ Person(x)', '∀x King(x) ⇒ Person(x)', '∃x King(x) ⇒ Person(x)', '∃x King(x) ∧ Person(x)'], 1,
       '∀ with ⇒.', 'The ∧ form claims everything is a king.')
K.quiz('m', '¬∀x Likes(x, Parsnips) is equivalent to', ['∀x ¬Likes(x, Parsnips)', '∃x ¬Likes(x, Parsnips)', '¬∃x Likes(x, Parsnips)', '∃x Likes(x, Parsnips)'], 1,
       'De Morgan for quantifiers.', 'Not everybody likes them = somebody does not.')
K.quiz('m', '∀x ∃y Loves(x, y) means', ['someone is loved by everyone', 'everyone loves somebody', 'everyone loves everyone', 'nobody loves anyone'], 1,
       'For each x, some y.', 'The y may be different for each x.')
K.quiz('m', 'Under database semantics, which assumption says that unknown atoms are false?', ['unique names', 'closed world', 'domain closure', 'equality'], 1,
       'Like a database table.', 'If a fact is not stored, it is taken as false.')
K.quiz('h', 'Why does "Richard has at least two brothers" need ¬(x = y)?', ['It does not', 'Without it, x and y could name the same brother', 'Because Brother is symmetric', 'Equality is not allowed in FOL'], 1,
       'Two variables can name one object.', 'Different variables do not have to mean different objects.')
K.quiz('h', 'Why can we not check FOL entailment with a truth table?', ['FOL has no models', 'FOL has infinitely many models (any domain size)', 'Truth tables only allow 3 symbols', 'Quantifiers are not truth functional'], 1,
       'Domains can be any size.', 'There is no finite list of models to check.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: ∃x Crown(x) ⇒ OnHead(x, John). In a model with one crown, not on John\'s head, and one other object, this sentence is', ['false', 'true, because the other object is not a crown', 'undefined', 'true only if John is a king'], 1,
       'An implication with a false premise.', 'x = the other object makes Crown(x) false, so the implication holds.')
K.quiz('x', 'In the style of an MIT 6.034 exam: entailment in FOL is', ['decidable', 'semidecidable: a proof is found if the sentence is entailed, but the search may run for ever if not', 'not semidecidable', 'decidable in polynomial time'], 1,
       'Gödel and Turing.', 'Complete proof procedures exist, but no procedure can always say no.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Domain of 3 objects. How many ways can one constant be interpreted?', '3', 'It names one object.',
       ['A constant names exactly one object.', 'Any of the 3.', eq('3')], check=3)
K.calc('e', 'Domain of 3 objects. How many possible extensions does a unary predicate have?', '8', 'Any subset.',
       ['Each object is in or out.', '2 × 2 × 2.', eq('2³ = 8')], check=8)
K.calc('e', 'Domain of 3 objects. How many ordered pairs can a binary predicate hold for?', '9', 'd².',
       ['3 choices for the first, 3 for the second.', '3 × 3.', eq('9 pairs')], check=9)
K.calc('m', 'Domain of 2 objects, 2 constants, 1 binary predicate. How many interpretations?', '64', 'd<sup>c</sup> × 2<sup>d²</sup>.',
       ['Constants: 2² = 4.', 'Binary predicate: 2⁴ = 16.', eq('4 × 16 = 64')], check=64)
K.calc('m', 'Domain of 3 objects, 1 unary and 1 binary predicate, no constants. How many interpretations?', '4096', '2³ × 2⁹.',
       ['Unary: 2³ = 8.', 'Binary: 2⁹ = 512.', eq('8 × 512 = 4096')], check=4096)
K.calc('m', 'Ground ∀x ∀y Adjacent(x, y) ⇒ Adjacent(y, x) over 4 rooms. How many ground sentences?', '16', 'One per pair (x, y).',
       ['x has 4 values.', 'y has 4 values.', eq('4 × 4 = 16 ground implications')], check=16)
K.calc('h', 'The propositional wumpus KB needs one breeze rule per room. How many for a 10 × 10 cave? (First order logic needs 1.)', '100', 'One per room.',
       ['10 × 10 rooms.', 'One sentence B<sub>x,y</sub> ⇔ (...) each.', eq('100 sentences, against 1 in FOL')], check=100)
K.calc('h', 'How many possible extensions does a ternary (3 place) relation have over 2 objects?', '256', '2<sup>d<sup>3</sup></sup>.',
       ['d³ = 2³ = 8 triples.', 'Each triple in or out.', eq('2⁸ = 256')], check=256)
K.calc('h', 'Kinship data: Parent(Elizabeth, Charles), Parent(Philip, Charles), Parent(Charles, William), Parent(Charles, Harry). How many (g, c) pairs satisfy Grandparent(g, c)?', '4', 'Elizabeth and Philip, times William and Harry.',
       ['Grandparents through Charles: Elizabeth, Philip.', 'Grandchildren through Charles: William, Harry.', eq('2 × 2 = 4 pairs')], check=4)
K.calc('x', 'In the style of a Stanford CS221 problem: domain {a, b}. In how many interpretations of the binary predicate L is ∀x ∃y L(x, y) true?', '9', 'Each x needs at least one y.',
       ['For x = a: the pairs (a, a), (a, b) are any subset except the empty one: 3 choices.', 'For x = b: the same, 3 choices.', eq('3 × 3 = 9 of the 16 relations')], check=9)

# ---------------------------------------------------------------- assignments
K.assign('quant', 'e', 'Check quantified sentences in a model',
         '<p>A unary predicate is given as a Python set of the objects it holds for. Write <code>forall_implies(objects, p, q)</code> for ∀x P(x) ⇒ Q(x), and <code>exists_and(objects, p, q)</code> for ∃x P(x) ∧ Q(x).</p>',
         '''
def forall_implies(objects, p, q):
    # your code here
    pass

def exists_and(objects, p, q):
    # your code here
    pass
''', [("forall_implies(['Richard', 'John', 'TheCrown'], {'John'}, {'Richard', 'John'})", True),
      ("forall_implies(['Richard', 'John'], {'Richard', 'John'}, {'John'})", False),
      ("exists_and(['Richard', 'John', 'TheCrown'], {'TheCrown'}, {'TheCrown'})", True),
      ("exists_and(['Richard', 'John'], {'Richard'}, {'John'})", False),
      ("forall_implies([], {'A'}, set())", True)],
         '''
def forall_implies(objects, p, q):
    for x in objects:
        if x in p and x not in q:
            return False
    return True

def exists_and(objects, p, q):
    for x in objects:
        if x in p and x in q:
            return True
    return False
''', 'For ∀ look for a counterexample: an x in p but not in q. For ∃ look for one example in both sets.', '<p>The last test is an empty domain: there is no counterexample, so the ∀ sentence is true. (Standard FOL requires a non empty domain, but the code still has to give an answer.)</p>')
K.assign('kin', 'm', 'Kinship rules from Parent facts',
         '<p>parent is a list of (parent, child) pairs. Write <code>grandparents(parent, x)</code> and <code>siblings(parent, x)</code>, each returning a sorted list without repeats. Siblings share at least one parent and are not the same person.</p>',
         '''
def grandparents(parent, x):
    # your code here
    pass

def siblings(parent, x):
    # your code here
    pass
''', [("grandparents([('Elizabeth', 'Charles'), ('Philip', 'Charles'), ('Charles', 'William'), ('Charles', 'Harry')], 'William')", ['Elizabeth', 'Philip']),
      ("siblings([('Elizabeth', 'Charles'), ('Philip', 'Charles'), ('Charles', 'William'), ('Charles', 'Harry')], 'Harry')", ['William']),
      ("siblings([('Elizabeth', 'Charles'), ('Elizabeth', 'Anne'), ('Philip', 'Charles'), ('Philip', 'Anne')], 'Anne')", ['Charles']),
      ("grandparents([('A', 'B')], 'B')", [])],
         '''
def grandparents(parent, x):
    out = []
    for g, p in parent:
        if (p, x) in parent and g not in out:
            out.append(g)
    return sorted(out)

def siblings(parent, x):
    out = []
    for p, c in parent:
        if c == x:
            for p2, other in parent:
                if p2 == p and other != x and other not in out:
                    out.append(other)
    return sorted(out)
''', 'Grandparent: some p with Parent(g, p) and Parent(p, x). Sibling: some parent p of x who has another child.', '<p>Test 3 checks that Charles is listed once, even though he shares two parents with Anne.</p>')
K.assign('interp', 'm', 'Count interpretations',
         '<p>Write <code>count_interpretations(d, constants, unary, binary)</code>: the number of interpretations over a domain of d objects with that many constant symbols, unary predicates and binary predicates (no functions).</p>',
         '''
def count_interpretations(d, constants, unary, binary):
    # your code here
    pass
''', [("count_interpretations(2, 2, 0, 1)", 64), ("count_interpretations(3, 0, 1, 1)", 4096),
      ("count_interpretations(1, 3, 2, 2)", 16), ("count_interpretations(3, 1, 0, 0)", 3)],
         '''
def count_interpretations(d, constants, unary, binary):
    total = d ** constants
    total = total * (2 ** d) ** unary
    total = total * (2 ** (d * d)) ** binary
    return total
''', 'Multiply: d choices per constant, 2<sup>d</sup> per unary predicate, 2<sup>d²</sup> per binary predicate.', '<p>With d = 1 every constant names the only object, and each predicate is either true or false of it: 1 × 2² × 2² = 16.</p>')

K.must('Syntax', 'Constants, predicates, functions, variables. Terms name objects, atoms are true or false.')
K.must('Semantics', 'Model = domain + interpretation. Infinitely many models, so no truth tables.')
K.must('Quantifier traps', '∀ with ⇒, ∃ with ∧. ∀x ∃y ≠ ∃y ∀x. ¬∀x P ≡ ∃x ¬P.')
K.must('Equality', 'x = y means same object. Needed for "at least two". Database semantics: unique names, closed world, domain closure.')
K.must('Engineering', 'Questions, knowledge, vocabulary, general axioms, instance facts, queries, debug.')

T = K.topic(
    slug='first-order-logic', topic='first-order-logic', step=(7, 'Logic and knowledge', 'cai-logic', 'Agents that know facts and reason with them: propositional logic, inference rules, resolution, chaining, first order logic and unification.', 'College'),
    title='First order logic: syntax and semantics', short='First order logic', badge='7.3', minutes=50,
    lead='Say things about all objects at once. Learn the parts of first order logic, what a model and an interpretation are, how ∀ and ∃ work and where they trick people, and how to write the kinship and wumpus worlds in it.',
    desc='Why propositional logic is not enough, ontological commitments, constants, predicates, functions, terms and atoms, models with a domain and an interpretation, universal and existential quantifiers and their traps, nested quantifiers, De Morgan for quantifiers, equality, database semantics, kinship axioms, the wumpus world in FOL and the knowledge engineering process.',
    summary='Objects, relations, functions, quantifiers, models and how to write knowledge in FOL.',
    keywords=['first order logic', 'predicate logic', 'quantifier', 'forall', 'exists', 'model', 'interpretation', 'kinship', 'knowledge engineering'],
    recap='<p>FOL talks about objects with predicates, functions and quantifiers. ∀ goes with ⇒, ∃ with ∧.</p>',
    nb={'model': 'Quantified sentences in a small model', 'kin': 'Kinship relations from Parent facts'})
