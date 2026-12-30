# Chapter 7.1: knowledge based agents and propositional logic. The uploaded slides and class transcripts end with
# adversarial search, so this chapter follows Russell and Norvig, AIMA 4th ed., sections 7.1 to 7.4 (knowledge based
# agents, the wumpus world, logic, propositional logic, the wumpus knowledge base R1 to R5 and model checking with
# TT-ENTAILS). Every number about the wumpus knowledge base was checked by running the code of this chapter.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('connectives', r'''
# The truth table of the five connectives. True and False are written T and F.
def show(v):
    return "T" if v else "F"

print("P Q | not P | P and Q | P or Q | P => Q | P <=> Q")
for p in [True, False]:
    for q in [True, False]:
        implies = (not p) or q          # false only when P is true and Q is false
        iff = (p == q)                  # true when both have the same value
        print(show(p), show(q), "|  ", show(not p), "  |   ", show(p and q), "   |  ", show(p or q), "   |  ",
              show(implies), "   |   ", show(iff))
''')

K.code('entail', r'''
# Model checking: KB = {P or Q, P => R, Q => R}. Does the KB entail R? Does it entail P?
from itertools import product

def kb_true(p, q, r):
    return (p or q) and ((not p) or r) and ((not q) or r)

models = []
for p, q, r in product([True, False], repeat=3):     # all 8 models
    if kb_true(p, q, r):
        models.append((p, q, r))
print("models of the KB (P, Q, R):", models)

entails_r = all(r for p, q, r in models)             # R true in every model of the KB?
entails_p = all(p for p, q, r in models)
print("KB entails R:", entails_r)
print("KB entails P:", entails_p)
''')

K.lesson('kba', 'Knowledge based agents', f'''
<h3>The new flatmate</h3>
<p>A new flatmate moves in. On the first evening you tell her a few things. &ldquo;The big saucepan belongs to Jonas. If the light in the bathroom is on, somebody&rsquo;s inside. Rubbish goes down on Tuesdays.&rdquo; The next morning she is standing in the corridor, sees a light under the bathroom door and goes and makes herself a coffee first. Nobody had told her: &ldquo;If you get up at seven and the light is on, make coffee.&rdquo; She worked it out, from one sentence and one look.</p>
<p>The programs in the previous chapters could not do that. They knew places, routes, moves. They did not know anything one could tell them. From here on the course is about programs one can tell something.</p>
{src('Russell and Norvig, AIMA 4th ed., section 7.1. The uploaded slides stop at adversarial search, so this step follows the textbook.')}
{wwh('A knowledge based agent keeps a <b>knowledge base</b> (KB): a set of sentences in a formal language that say what the agent believes about the world. It adds new sentences with TELL and asks questions with ASK. The answer to ASK must follow from what was told.',
     'Search agents know only a fixed list of states and actions. They cannot use general facts such as "a breeze means a pit next door" in new situations. A KB lets an agent combine general rules with what it sees and work out facts it never saw directly.',
     'Each time step: TELL the KB what the agent perceives, ASK the KB which action is best, TELL the KB that this action was taken, then act. The reasoning happens inside ASK, by an inference procedure.')}
<p>Such a program has a knowledge base, a collection of sentences it takes to be true. Two things can be done with it. TELL puts a sentence in. ASK asks whether something follows from it. It is the difference between a drawer and a flatmate. The drawer only gives back what was put in. The flatmate also gives you what can be concluded from it.</p>
{algo('KB-AGENT', [
    'function KB-AGENT(percept) returns an action',
    '    persistent: KB, a knowledge base. t, a counter for time, at first 0',
    '    TELL(KB, MAKE-PERCEPT-SENTENCE(percept, t))',
    '    action = ASK(KB, MAKE-ACTION-QUERY(t))',
    '    TELL(KB, MAKE-ACTION-SENTENCE(action, t))',
    '    t = t + 1',
    '    return action'])}
<p>The loop is a small daily routine. First she reports to herself what she sees. Then she asks herself what is sensible now. Then she notes that she has done it, for tomorrow this belongs to what she knows. And the clock moves on by one.</p>
<p>There are two ways of teaching somebody something. You can say: &ldquo;At seven turn left, at the third door stop.&rdquo; That is procedural, a list of actions. Or you can say how things are and leave the rest to them. That is declarative. The first is quicker as long as nothing changes. The second still works when the bathroom has moved.</p>
''', kw=['knowledge base', 'KB', 'TELL', 'ASK', 'knowledge based agent', 'declarative', 'procedural'])

K.lesson('wumpus', 'The wumpus world', f'''
<h3>A cave with bad air</h3>
<p>For decades people have practised with a small fairy-tale cave, because everything one needs is in it. Sixteen rooms, four by four. In one of them there lives a monster, the wumpus. It does not move, but whoever goes in is eaten. In some rooms the floor is missing. And somewhere there is gold.</p>
{src('AIMA 4th ed., section 7.2.')}
<p>It is dark. One sees nothing of the next rooms. But one notices something. If there is a hole next door, there is a breeze. If the wumpus is next door, there is a stench. One never learns through which door it is coming.</p>
<p>That is not as far from everyday life as it sounds. A plumber does not see into the wall either. He sees a damp spot and has to work out which pipe it is.</p>
{table(['PEAS part', 'Wumpus world'], [
    ['Performance', '+1000 for climbing out with the gold, −1000 for falling into a pit or being eaten, −1 for each action, −10 for using the arrow'],
    ['Environment', '4 × 4 grid of rooms, agent starts in [1,1]. The wumpus and the gold are placed at random in other rooms, and each other room has a pit with probability 0.2'],
    ['Actuators', 'Forward, TurnLeft, TurnRight, Grab, Shoot, Climb'],
    ['Sensors', 'Stench (wumpus next door), Breeze (pit next door), Glitter (gold here), Bump (walked into a wall), Scream (the wumpus died)']])}
{steps('Reasoning in the first moves', [
    'In [1,1] the percept is [None, None, None, None, None]: no stench and no breeze. So [1,2] and [2,1] are safe.',
    'The agent moves to [2,1] and feels a Breeze. So there is a pit in [2,2] or [3,1], or both.',
    'It goes back and moves to [1,2]. It smells a Stench but feels no Breeze.',
    'No breeze in [1,2] means no pit in [2,2]. So the pit is in [3,1]. The stench in [1,2], with no stench in [2,1], puts the wumpus in [1,3].',
    eq('the agent has worked out facts it never saw directly: this is logical inference')])}
<p>Go along with it, it is only four steps. In the first room there is nothing to notice. So there is no danger in either of the two neighbouring rooms. The agent goes to the right and notices a breeze. Now one of the neighbours must have a hole: the one above or the one further to the right. Which one, it does not know. So it does the sensible thing. It goes back and tries the other direction. There it smells the wumpus but feels no breeze. And from this comes the nice conclusion: if there is no breeze here, the room between the two cannot have a hole. So the hole is further to the right.</p>
<p>Look at what has happened. It learned something about one room by standing in another one and noticing nothing there. That there was no breeze was the most important piece of news. The plumber knows this too. &ldquo;The cellar is dry, so it&rsquo;s not the main pipe.&rdquo;</p>
{note('Room names are [column, row]. [2,1] is one step right of the start, [1,2] is one step up.', 'tip')}
''', kw=['wumpus world', 'PEAS', 'breeze', 'stench', 'pit', 'percept'])

K.lesson('logic', 'Logic: syntax, semantics, models and entailment', f'''
<h3>What a sentence is, and when it is true</h3>
<p>A logic consists of two halves. The first says what a sentence may look like. The second says when it is true. You know this from school. &ldquo;Cat the on sits&rdquo; is not a sentence, although all the words are right. &ldquo;The cat is sitting on the roof&rdquo; is a sentence. Whether it is true, you only find out if you look at the roof.</p>
{src('AIMA 4th ed., section 7.3.')}
{table(['Idea', 'Meaning', 'Example'], [
    ['Syntax', 'Which strings are well formed sentences', 'x + y = 4 is a sentence, x4y+ = is not'],
    ['Semantics', 'When a sentence is true. A sentence is true or false in each possible world', 'x + y = 4 is true in the world where x = 2, y = 2'],
    ['Model', 'A possible world, fixed exactly. In propositional logic: a true or false value for every symbol', 'P = T, Q = F, R = T'],
    ['M(α)', 'The set of all models in which α is true', 'M(P ∨ Q) has 3 of the 4 models of P, Q'],
    ['Entailment KB ⊨ α', 'α is true in every model where the KB is true', '{x = 0} ⊨ x y = 0']])}
<p>The first is called syntax, the second semantics. The third word in the table is the most important in the whole chapter: model. A model is a possible world, a way things could be. If you do not know whether it is raining and whether the shop is open, there are four worlds for you: rain and open, rain and closed, dry and open, dry and closed. You are living in one of them, you just do not know in which one.</p>
<p>Every sentence somebody tells you crosses out worlds. &ldquo;It&rsquo;s raining.&rdquo; Two are left. &ldquo;If it rains, the shop&rsquo;s closed.&rdquo; One more is gone. Now there is only one left, and there the shop is closed. Nobody told you that. It is simply so in every world that is still possible.</p>
{fxs(fx('Entailment', 'KB ⊨ α if and only if M(KB) ⊆ M(α)', 'The more a KB says, the fewer models it has. If all of them make α true, α follows.', key=True))}
<p>That is what the formula says. The sign ⊨ is read as &ldquo;entails&rdquo;. What I know leads to α if α is true in all the worlds that are still possible. Not in most of them, not in the likely ones. In all.</p>
<p>The curious thing about it is the direction. The more one knows, the fewer worlds are left. Somebody who knows nothing has all the worlds. Somebody who knows everything has one. And somebody who believes a contradiction has none at all, and then anything follows, because &ldquo;in all of them&rdquo; is always true if there are none.</p>
{table(['Property of an inference procedure i', 'Meaning'], [
    ['KB ⊢<sub>i</sub> α', 'Procedure i derives α from the KB'],
    ['Sound (truth preserving)', 'It derives only entailed sentences: if KB ⊢<sub>i</sub> α then KB ⊨ α'],
    ['Complete', 'It can derive every entailed sentence: if KB ⊨ α then KB ⊢<sub>i</sub> α'],
    ['Grounding', 'The link between the sentences and the real world. It comes from the sensors and from learning, not from logic']])}
<p>A method that draws conclusions can have two good qualities. It is sound if it never says anything wrong. It is complete if it finds everything that follows. A friend who only ever talks when he is quite certain is sound. A friend who thinks of absolutely everything is complete. One would like to have both in one person.</p>
<p>The last line of the table is a warning. Logic guarantees that conclusions are right if the sentences are right. Whether they fit the world, it cannot know. If the light in the bathroom is on because somebody forgot to switch it off, the flatmate will draw a flawless conclusion and wait for a long time.</p>
''', kw=['syntax', 'semantics', 'model', 'entailment', 'sound', 'complete', 'grounding'])

K.lesson('pl', 'Propositional logic', f'''
<h3>Five small words</h3>
<p>The simplest logic has only whole statements, which are true or false. One writes a letter for each: P for &ldquo;it is raining&rdquo;, Q for &ldquo;the street is wet&rdquo;. And then there are five small words with which one can put them together.</p>
{src('AIMA 4th ed., section 7.4.')}
{table(['Connective', 'Name', 'Read as', 'True when'], [
    ['¬P', 'negation', 'not P', 'P is false'],
    ['P ∧ Q', 'conjunction', 'P and Q', 'both are true'],
    ['P ∨ Q', 'disjunction', 'P or Q', 'at least one is true'],
    ['P ⇒ Q', 'implication', 'if P then Q', 'P is false, or Q is true. False only for P = T, Q = F'],
    ['P ⇔ Q', 'biconditional', 'P if and only if Q', 'both have the same value']])}
<p>Not, and and if and only if mean what you think. With the other two one has to watch out.</p>
<p>Or here also means &ldquo;both&rdquo;. If somebody at the buffet says &ldquo;soup or salad&rdquo;, you may take one. If a form says &ldquo;Do you speak French or Spanish?&rdquo;, you may tick it if you speak both. Logic is the form.</p>
<p>If … then is the difficult one. Think of a promise. Your uncle says: &ldquo;If it&rsquo;s sunny on Sunday, I&rsquo;ll come.&rdquo; When has he lied? Only in one single case: it was sunny and he did not come. If it rained and he did not come, he kept his word. And if it rained and he came anyway, he did not lie either. He had not said anything about rain. That is exactly how the row for ⇒ looks in the table: false only when the first is true and the second is false.</p>
{code('connectives')}
<p>The program prints all four worlds. Follow the column <code>P =&gt; Q</code> from top to bottom: T, F, T, T. The F is the sunny Sunday without the uncle. In the code it says <code>(not p) or q</code>. Read it aloud: &ldquo;it wasn&rsquo;t sunny, or he came&rdquo;. That is the same promise in other words.</p>
<p>If several of these words are in one sentence, there is an order, as with times before plus. The strongest is not, then and, then or, then if, and at the end if and only if. ¬A ∧ B ∨ C ⇒ D is therefore ((¬A ∧ B) ∨ C) ⇒ D. If you are in doubt, put brackets. Nobody has ever complained about too many brackets.</p>
{note('P ⇒ Q is true whenever P is false. "If 5 is even, then Sam is smart" is true in propositional logic, whatever Sam is like. Implication does not mean that P causes Q.', 'warn')}
<p>The note shows where everyday language and logic part company. &ldquo;If 5 is even, then Sam is smart&rdquo; sounds like nonsense, because we hear a reason in &ldquo;if&rdquo;. Logic does not hear any reason. It only checks whether the promise was broken, and as long as 5 is not even, it cannot be.</p>
''', kw=['propositional logic', 'atomic sentence', 'connective', 'negation', 'conjunction', 'disjunction', 'implication', 'biconditional', 'precedence'])

K.lesson('wkb', 'A knowledge base for the wumpus world, and model checking', f'''
<h3>The cave as a table</h3>
<p>Now we can write down the cave. A letter for each question: is there a hole in this room, is there a breeze in that one.</p>
{src('AIMA 4th ed., sections 7.4.3 and 7.4.4. We ran the check ourselves and got the same numbers as the textbook.')}
{table(['Name', 'Sentence', 'Meaning'], [
    ['R1', '¬P<sub>1,1</sub>', 'no pit in the start room'],
    ['R2', 'B<sub>1,1</sub> ⇔ (P<sub>1,2</sub> ∨ P<sub>2,1</sub>)', 'a room is breezy if and only if a neighbour has a pit'],
    ['R3', 'B<sub>2,1</sub> ⇔ (P<sub>1,1</sub> ∨ P<sub>2,2</sub> ∨ P<sub>3,1</sub>)', 'the same rule for [2,1]'],
    ['R4', '¬B<sub>1,1</sub>', 'percept: no breeze in [1,1]'],
    ['R5', 'B<sub>2,1</sub>', 'percept: breeze in [2,1]']])}
<p>R2 is the rule that says what a breeze means: there is a breeze here if and only if there is a hole in one of the neighbouring rooms. Both directions are needed. &ldquo;If there is a hole next door, there is a breeze&rdquo; allows only one conclusion: no breeze, so no hole. But if there is a breeze, this half says nothing, because it might come from somewhere else. Only &ldquo;if and only if&rdquo; says that there is no other source.</p>
{steps('Model checking', [
    'There are 7 symbols: B<sub>1,1</sub>, B<sub>2,1</sub>, P<sub>1,1</sub>, P<sub>1,2</sub>, P<sub>2,1</sub>, P<sub>2,2</sub>, P<sub>3,1</sub>. So 2⁷ = 128 models.',
    'Only 3 of them make R1 to R5 all true: pits in [2,2] and [3,1], a pit in [2,2] only, or a pit in [3,1] only.',
    'P<sub>1,2</sub> is false in all 3, so KB ⊨ ¬P<sub>1,2</sub>: [1,2] is safe.',
    'P<sub>2,2</sub> is true in 2 and false in 1, so the KB entails neither P<sub>2,2</sub> nor ¬P<sub>2,2</sub>. The agent cannot tell yet.',
    eq('KB ⊨ ¬P<sub>1,2</sub>, KB ⊨ P<sub>2,2</sub> ∨ P<sub>3,1</sub>, but not KB ⊨ P<sub>2,2</sub>')])}
<p>And now one simply makes a list of all worlds. Seven questions, each yes or no, that is 128. In each one you check whether it fits everything one knows. Only three pass the test. In all three there is no hole in room [1,2]. So it is certain, although nobody has been there. In two of the three there is one in [2,2], in the third there is not. So nobody knows. This is an honest answer and an important one: &ldquo;it does not follow&rdquo; is not the same as &ldquo;it is false&rdquo;.</p>
{viz('truthtable', kb='P ∨ Q\nP ⇒ R\nQ ⇒ R', q='R')}
<p>In the animation each row is a world. A row becomes green when everything that is known is true in it. Then you look at the last column: if the query is true in all the green rows, it follows. Take the tip with &ldquo;P ⇒ Q&rdquo; and &ldquo;Q&rdquo; as well. Somebody says: &ldquo;If it rains, the street is wet. The street is wet. So it&rsquo;s raining.&rdquo; In the table you see the row that contradicts it. The street sweeper has just been here.</p>
<p>And try the last tip, the one with the contradiction. No row turns green at all. Then everything follows, even complete nonsense. It is like a witness who has told two different versions. From then on one cannot do anything more with their statement, not even with the true parts.</p>
{code('entail')}
<p>In the program there are three sentences: P or Q, if P then R, if Q then R. Three of the eight worlds are left. R is true in all of them, P only in two. So R follows and P does not. In words: &ldquo;He&rsquo;s coming by bus or by train. If he comes by bus, he&rsquo;ll be here at six. If he comes by train, he&rsquo;ll be here at six.&rdquo; When will he be here? At six. How is he coming? No idea. One can be sure about the one without knowing the other.</p>
{algo('TT-ENTAILS (truth table enumeration)', [
    'function TT-ENTAILS(KB, α): symbols = the symbols in KB and α',
    '    return TT-CHECK-ALL(KB, α, symbols, { })',
    '',
    'function TT-CHECK-ALL(KB, α, symbols, model):',
    '    if symbols is empty:',
    '        if PL-TRUE(KB, model): return PL-TRUE(α, model)',
    '        else: return true          (a model where KB is false does not matter)',
    '    P = FIRST(symbols), rest = REST(symbols)',
    '    return TT-CHECK-ALL(KB, α, rest, model ∪ {P = true}) and',
    '           TT-CHECK-ALL(KB, α, rest, model ∪ {P = false})'])}
<p>The method in the box goes through all the worlds. It is sound and it is complete, so it is the ideal friend. Only it is slow. With each new question the number of worlds doubles. At 7 there are 128, at 30 over a thousand million. It does not need much memory, because it looks at one world after another and forgets it again.</p>
''', kw=['wumpus knowledge base', 'model checking', 'TT-ENTAILS', 'truth table', '128 models'])

K.lesson('valid', 'Validity, satisfiability and equivalence', f'''
<h3>True, whatever happens</h3>
<p>There are sentences for which one does not have to look out of the window. &ldquo;It is raining or it is not raining.&rdquo; True, in every world. It is certain and tells you nothing. &ldquo;It is raining and it is not raining.&rdquo; False, in every world. And there are those in between, about which one can argue.</p>
{src('AIMA 4th ed., section 7.5.1.')}
{table(['Term', 'Meaning', 'Example'], [
    ['Valid (a tautology)', 'True in every model', 'P ∨ ¬P'],
    ['Satisfiable', 'True in at least one model', 'P ∧ Q'],
    ['Unsatisfiable', 'True in no model', 'P ∧ ¬P'],
    ['Equivalent, α ≡ β', 'True in exactly the same models. Same as α ⊨ β and β ⊨ α', 'P ⇒ Q ≡ ¬P ∨ Q']])}
<p>These are the words for it: valid is true everywhere, satisfiable is true at least somewhere, unsatisfiable is true nowhere. If you are planning a dinner and collect everybody&rsquo;s wishes, &ldquo;satisfiable&rdquo; is precisely the question: is there at least one evening that suits everybody?</p>
{fxs(
    fx('Deduction theorem', 'KB ⊨ α if and only if (KB ⇒ α) is valid', 'Entailment can be checked as validity.', key=True),
    fx('Proof by contradiction (refutation)', 'KB ⊨ α if and only if (KB ∧ ¬α) is unsatisfiable', 'Assume α is false and show this is impossible. Resolution (chapter 7.2) works this way.', key=True))}
<p>The second box contains one of the most useful tricks there is. If you want to show that something is certain, assume that it is not so, and show that this ends in nonsense. You do this yourself. &ldquo;The key must be in the flat. Suppose it isn&rsquo;t. Then I would have locked the door from outside without a key. That&rsquo;s impossible. So it&rsquo;s in the flat.&rdquo; In the next chapter a whole method will be built on it.</p>
{table(['Equivalence', 'Name'], [
    ['α ∧ β ≡ β ∧ α, α ∨ β ≡ β ∨ α', 'commutativity'],
    ['(α ∧ β) ∧ γ ≡ α ∧ (β ∧ γ), and the same for ∨', 'associativity'],
    ['¬(¬α) ≡ α', 'double negation'],
    ['α ⇒ β ≡ ¬β ⇒ ¬α', 'contraposition'],
    ['α ⇒ β ≡ ¬α ∨ β', 'implication elimination'],
    ['α ⇔ β ≡ (α ⇒ β) ∧ (β ⇒ α)', 'biconditional elimination'],
    ['¬(α ∧ β) ≡ ¬α ∨ ¬β, ¬(α ∨ β) ≡ ¬α ∧ ¬β', 'De Morgan'],
    ['α ∧ (β ∨ γ) ≡ (α ∧ β) ∨ (α ∧ γ), α ∨ (β ∧ γ) ≡ (α ∨ β) ∧ (α ∨ γ)', 'distributivity']])}
<p>These are sentences that say the same thing in different words. You do not have to learn them by heart, you can check each of them with a small table. Two are worth remembering, because people get them wrong all the time.</p>
<p>Contraposition: &ldquo;If he&rsquo;s at home, his bike&rsquo;s outside&rdquo; is the same as &ldquo;if his bike isn&rsquo;t outside, he&rsquo;s not at home&rdquo;. But it is not the same as &ldquo;if his bike is outside, he&rsquo;s at home&rdquo;.</p>
<p>De Morgan: &ldquo;It is not true that Anna and Ben are coming&rdquo; does not mean that neither is coming. It means that at least one is missing. On the other hand, &ldquo;it is not true that Anna or Ben is coming&rdquo; does mean that both are staying away.</p>
<p>The question whether a sentence is satisfiable is called SAT, and it is famous. It was the first one of which it was proved, in 1971, that a whole crowd of other difficult problems is hidden in it. Nobody knows a method that is quick for all cases. And yet there are programs that manage millions of letters in practice. You will meet them in the next chapter.</p>
''', kw=['valid', 'tautology', 'satisfiable', 'unsatisfiable', 'equivalence', 'deduction theorem', 'refutation', 'De Morgan', 'SAT', 'NP-complete'])

K.lesson('maths', 'The maths: counting models', f'''
<h3>Counting worlds</h3>
{fxs(
    fx('Number of models', '2<sup>n</sup> for n symbols', '3 symbols: 8 models. 7 symbols: 128. 30 symbols: over 10⁹.', key=True),
    fx('Number of different sentences up to equivalence', '2<sup>2<sup>n</sup></sup>', 'Each sentence is fixed by the set of models where it is true, and there are 2<sup>2<sup>n</sup></sup> such sets. For n = 2 there are 16 different truth tables.'),
    fx('Entailment as sets', 'KB ⊨ α ⟺ M(KB) ⊆ M(α) ⟺ M(KB) ∩ M(¬α) = ∅', 'The last form is proof by contradiction.'))}
<p>Each yes or no question doubles the number of worlds. That is the whole formula. The second box is about how many different things one can say at all. With two letters there are four worlds, and a sentence says of each of them whether it is allowed. Four times yes or no: 16. So with two letters there are only 16 different statements, however long the sentences are in which one wraps them.</p>
{steps('Worked example: how many models make P ∨ Q true, with symbols P, Q, R?', [
    '2³ = 8 models in total.',
    'P ∨ Q is false only when P = F and Q = F. R can then be T or F: 2 models.',
    '8 − 2 = 6.',
    eq('|M(P ∨ Q)| = 6 out of 8')])}
<p>Here it is quicker to count what does not work. &ldquo;P or Q&rdquo; fails only if both are false. R may then be what it likes, that makes two worlds. Eight minus two is six. When an &ldquo;or&rdquo; is in the task, look at the opposite first.</p>
{steps('Worked example: is (P ⇒ Q) ⇒ (¬Q ⇒ ¬P) valid?', [
    '¬Q ⇒ ¬P is equivalent to P ⇒ Q (contraposition).',
    'So the sentence is (P ⇒ Q) ⇒ (P ⇒ Q), which has the form α ⇒ α.',
    'α ⇒ α ≡ ¬α ∨ α, true in every model.',
    eq('valid')])}
<p>And here a sentence that looks complicated turns out to be a self-evident truth. &ldquo;If the promise &rsquo;if P then Q&rsquo; holds, then &rsquo;if not Q then not P&rsquo; holds as well.&rdquo; Both halves say the same thing. So the sentence says &ldquo;if something is so, it is so&rdquo;.</p>
''', kw=['number of models', 'two to the n', 'counting truth tables', 'worked example'])

K.lesson('compare', 'Logic against other ways to store knowledge', f'''
<h3>What one can say and what one cannot</h3>
{versus('Ways to represent what an agent knows', ['', 'Atomic states (search)', 'Propositional logic', 'First order logic (7.3)', 'Probability (step 9)'], [
    ['A state is', 'one name, no inside parts', 'true or false values for fixed facts', 'objects, relations and functions', 'a distribution over possible worlds'],
    ['Can say "pits cause breezes in every room" in one sentence', 'No', 'No, one sentence per room', 'Yes', 'Yes, with a rule per variable'],
    ['Handles uncertainty', 'No', 'Only by listing cases with ∨', 'Only by listing cases', 'Yes, with numbers'],
    ['Inference', 'Search', 'Model checking, resolution, chaining', 'Unification, chaining, resolution', 'Bayes rule, Bayesian networks'],
    ['Decidable', 'Yes', 'Yes (but NP-complete)', 'Only semidecidable', 'Yes for finite models']],
    'propositional logic is the simplest language with a clear meaning and sound, complete inference. Its weakness is that it cannot talk about many objects at once, which first order logic fixes.')}
<p>The first line contains the progress of this chapter. For the search programs a place was just a name, &ldquo;Arad&rdquo;. One could not look inside. Now a state consists of many small facts, and one can know one of them and not know another.</p>
<p>The second line contains the weakness. We cannot say: &ldquo;In every room there is a breeze if there is a hole next door.&rdquo; We have to say it for each room individually, sixteen times. It is like having to tell every guest personally that dinner is at seven. In chapter 7.3 there will be a language with &ldquo;every&rdquo; and &ldquo;some&rdquo;.</p>
{scene('Where propositional reasoning is used', '<p>Hardware verification: chip makers check that a circuit design meets its specification by turning the question into a SAT problem. Software package managers (such as the ones for Linux) decide which versions of packages to install with SAT solvers. Planning systems such as SATPlan turn "is there a plan of length T" into one big propositional sentence.</p>')}
<p>That something so simple is so useful is a surprise. When you install a program on Linux, a small solver checks in the background which versions go together. &ldquo;This one needs that one, but that one doesn&rsquo;t get on with this one.&rdquo; These are if-then sentences, thousands of them, and the question is whether there is a world in which all of them are true.</p>
''', kw=['comparison', 'representation', 'SAT solvers', 'hardware verification', 'package managers'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the promise to the research</h3>
{ladder(
    '<p>A knowledge base is a list of facts and rules the agent believes. If something must be true in every world that fits these facts, the agent can be sure of it, even without seeing it.</p>',
    '<p>Propositional logic has symbols and five connectives. KB ⊨ α means M(KB) ⊆ M(α). Truth table model checking is sound and complete but costs 2<sup>n</sup>. Validity, satisfiability and the deduction theorem connect entailment to SAT.</p>',
    '<p>SAT is NP-complete (Cook 1971, Levin 1973). Random 3-SAT shows a sharp phase change near 4.26 clauses per symbol, where problems are hardest. Propositional logic is compact: the same set of models can need exponentially long sentences in one normal form and short ones in another.</p>',
    '<p>Research looks at proof complexity (how long the shortest proof of an unsatisfiable formula must be in a given proof system), knowledge compilation into forms such as d-DNNF that answer many queries fast, and neurosymbolic systems that combine logic with learned models.</p>')}
<h3>A second example: the four jam jars of Mikulov</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a house in Mikulov the electricity keeps failing, always in the evening. Three things could be to blame: the old washing machine in the cellar, the heater on the first floor, or the lift. Old Mr Havel, who used to be a railwayman, sets out jam jars on the staircase windowsill and puts a slip of paper in each when somebody has noticed something.</p>
<p>The first slip: &ldquo;On Monday it failed. The washing machine or the heater or the lift was on, otherwise it never fails.&rdquo; The second, from the young woman on the second floor: &ldquo;If the heater is on, the light in the hallway flickers beforehand.&rdquo; The third, from the caretaker: &ldquo;On Monday nothing flickered. I was standing in the hallway the whole time.&rdquo; The fourth: &ldquo;When the washing machine is running, you can hear it in the cellar.&rdquo;</p>
<p>People stand around it and everybody has an opinion. &ldquo;It&rsquo;s the heater, I&rsquo;ve always said so,&rdquo; says Mrs Nováková. Mr Havel takes a sheet of paper and draws columns: washing machine, heater, lift. Below them, all eight possibilities. &ldquo;Now we&rsquo;ll cross out,&rdquo; he says.</p>
<p>The first slip crosses out one row, the one where nothing at all was on. Seven left. Then he takes the second and the third together. &ldquo;If the heater was on, it flickered. It didn&rsquo;t flicker.&rdquo; He crosses out every row with the heater, four of them. Three are left: washing machine alone, lift alone, both.</p>
<p>&ldquo;So it&rsquo;s the washing machine,&rdquo; says somebody. &ldquo;Or the lift,&rdquo; says Mr Havel. &ldquo;We don&rsquo;t know. But we do know that it wasn&rsquo;t the heater.&rdquo; Mrs Nováková folds her arms. &ldquo;It could still have been the heater.&rdquo; &ldquo;Only if one of the slips is wrong,&rdquo; says Mr Havel. &ldquo;Then we&rsquo;ll have to talk about the slip. Not about the heater.&rdquo;</p>
<p>That is a good moment, for now everybody looks at the caretaker. &ldquo;The whole time?&rdquo; &ldquo;Well,&rdquo; he says, &ldquo;I did go out for a smoke.&rdquo; For a moment it is quiet. Mr Havel takes the third slip out of its jar, tears it up and writes the four rows in again. Now nothing is certain any more, and that is the truth.</p>
<p>On Wednesday it fails again. This time three people are standing in the hallway, and nobody is smoking. No flickering. And the woman from the cellar flat says there was no sound from the washing machine. &ldquo;If it&rsquo;s running, you can hear it. You couldn&rsquo;t hear it. So it wasn&rsquo;t running,&rdquo; says Mr Havel, and crosses out two rows. One is left. The lift.</p>
<p>The electrician finds a scorched cable in the lift shaft. &ldquo;How did you know?&rdquo; he asks. Mr Havel shows him the sheet. The electrician looks at the seven crossed-out rows for a long time. &ldquo;You never found anything out about the lift,&rdquo; he says. &ldquo;No,&rdquo; says Mr Havel. &ldquo;Only about the others.&rdquo;</p>
<h3>A wrong belief: if something does not follow, it is false</h3>
<p>After Monday Mr Havel could not say that it was the washing machine. That did not mean that it was not the washing machine. There are three answers: it follows, its opposite follows, or neither of the two. The third is the most frequent one in life and the one we like least. A good program says it openly. A bad one, and many a person, makes a &ldquo;no&rdquo; out of an &ldquo;I can&rsquo;t tell from that&rdquo;.</p>
''', kw=['phase transition', 'proof complexity', 'knowledge compilation', 'neurosymbolic'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A knowledge base is a collection of sentences, and each sentence crosses out worlds. What is true in all the worlds that are left follows, whether somebody has said it or not. &ldquo;If P then Q&rdquo; is a promise that is only broken when P is true and Q is not. One can check everything by going through all the worlds, but their number doubles with every letter. And the best trick is: assume the opposite and look for nonsense.</p>
{recap([
    'A knowledge based agent TELLs its KB what it perceives and ASKs it what to do. The answers come from inference.',
    'In the wumpus world, the agent works out where pits and the wumpus are from breezes and stenches.',
    'A model fixes every fact. KB ⊨ α means α is true in every model of the KB: M(KB) ⊆ M(α). Sound procedures derive only entailed sentences, complete ones derive all of them.',
    'Propositional logic: symbols, ¬ ∧ ∨ ⇒ ⇔. P ⇒ Q is false only when P is true and Q is false.',
    'Model checking with a truth table is sound and complete but costs 2<sup>n</sup>. The wumpus KB R1 to R5 has 3 models out of 128 and entails ¬P<sub>1,2</sub>.'],
    'chapter 7.2 proves things without listing every model: inference rules, resolution and chaining.')}
<p>Something for today: listen for an &ldquo;if … then&rdquo; in a conversation, on the radio or in an advertisement. Write down the four cases and mark the only one in which the sentence would be a lie. Then look at which of the four the speaker wants you to believe in.</p>
{nbcard('propositional-logic', 'Print the truth table of the connectives and check entailment by listing models, then write a sentence evaluator, a model counter and TT-ENTAILS for the wumpus knowledge base.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'P ⇒ Q is false when', ['P is false and Q is true', 'P is true and Q is false', 'both are false', 'both are true'], 1,
       'Only one row.', 'An implication fails only when the premise holds and the conclusion does not.')
K.quiz('e', 'What does KB ⊨ α mean?', ['α is in the KB', 'α is true in every model where the KB is true', 'α is false', 'The KB is true in every model'], 1,
       'Models.', 'M(KB) ⊆ M(α).')
K.quiz('e', 'How many models do 4 symbols have?', ['4', '8', '16', '32'], 2,
       '2<sup>n</sup>.', '2⁴ = 16.')
K.quiz('e', 'A breeze in a wumpus world room means', ['The wumpus is next door', 'A pit is in a next door room', 'Gold is here', 'A wall was hit'], 1,
       'Pits make wind.', 'Breeze: a pit in an adjacent room.')
K.quiz('m', 'An inference procedure that derives only entailed sentences is', ['complete', 'sound', 'valid', 'satisfiable'], 1,
       'Truth preserving.', 'Sound: if KB ⊢ α then KB ⊨ α.')
K.quiz('m', 'Which sentence is valid?', ['P ∧ ¬P', 'P ∨ ¬P', 'P ⇒ ¬P', 'P'], 1,
       'True in every model.', 'Either P or ¬P is always true.')
K.quiz('m', 'In the wumpus KB R1 to R5, which sentence is entailed?', ['P<sub>2,2</sub>', '¬P<sub>1,2</sub>', 'P<sub>3,1</sub>', '¬P<sub>2,2</sub>'], 1,
       'Only one is true in all 3 models.', 'No breeze in [1,1] rules out a pit in [1,2].')
K.quiz('m', 'α ⇒ β is equivalent to', ['β ⇒ α', '¬α ⇒ ¬β', '¬β ⇒ ¬α', 'α ∧ β'], 2,
       'Contraposition.', '"If raining then wet" is the same as "if not wet then not raining".')
K.quiz('h', 'KB ⊨ α holds exactly when', ['KB ∧ α is valid', 'KB ∧ ¬α is unsatisfiable', 'KB ∨ α is satisfiable', '¬KB is valid'], 1,
       'Proof by contradiction.', 'No model makes KB true and α false.')
K.quiz('h', 'From P ⇒ Q and Q, can we conclude P?', ['Yes, by modus ponens', 'No: the model P = F, Q = T makes both true and P false', 'Yes, always', 'Only if P is valid'], 1,
       'Affirming the consequent.', 'Find a model of the KB where P is false.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: a KB is unsatisfiable. Which is true?', ['It entails nothing', 'It entails every sentence', 'It entails only valid sentences', 'It has exactly one model'], 1,
       'M(KB) is empty.', 'The empty set is a subset of every M(α).')
K.quiz('x', 'In the style of an MIT 6.034 exam: how many different Boolean functions (truth tables) of 3 symbols exist?', ['8', '64', '256', '512'], 2,
       '2<sup>2<sup>n</sup></sup>.', '2⁸ = 256.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many models do 7 symbols have?', '128', '2⁷.',
       ['2⁵ = 32.', '32 × 4.', eq('128')], check=128)
K.calc('e', 'With symbols P and Q, in how many models is P ∧ Q true?', '1', 'Both must be true.',
       ['4 models in total.', 'Only P = T, Q = T.', eq('1')], check=1)
K.calc('e', 'With symbols P and Q, in how many models is P ⇒ Q true?', '3', 'False only for P = T, Q = F.',
       ['4 models.', 'One of them makes it false.', eq('4 − 1 = 3')], check=3)
K.calc('m', 'With symbols P, Q, R, in how many models is P ∨ Q true?', '6', 'Count the false case and subtract.',
       ['8 models.', 'False only when P = F and Q = F: R free, 2 models.', eq('8 − 2 = 6')], check=6)
K.calc('m', 'The KB {P ∨ Q, P ⇒ R, Q ⇒ R} over P, Q, R. How many models does it have?', '3', 'R must be true, and P or Q.',
       ['If R = F: P ⇒ R needs P = F, Q ⇒ R needs Q = F, but then P ∨ Q is false. No model.', 'If R = T: the implications hold. P ∨ Q is true in 3 of the 4 choices of P, Q.', eq('3 models, all with R = T')], check=3)
K.calc('m', 'The wumpus KB R1 to R5: how many of its 128 models make the KB true?', '3', 'B values are fixed, P11 is false, P12 and P21 are false.',
       ['R4 and R5 fix B<sub>1,1</sub> = F and B<sub>2,1</sub> = T. R1 gives P<sub>1,1</sub> = F.', 'R2 with B<sub>1,1</sub> = F forces P<sub>1,2</sub> = F and P<sub>2,1</sub> = F.', 'R3 with B<sub>2,1</sub> = T needs P<sub>2,2</sub> ∨ P<sub>3,1</sub>: 3 of the 4 choices.', eq('3 models')], check=3)
K.calc('h', 'How many different Boolean functions of 2 symbols exist?', '16', '2<sup>2<sup>n</sup></sup>.',
       ['2 symbols give 2² = 4 rows.', 'Each row can be T or F.', eq('2⁴ = 16')], check=16)
K.calc('h', 'TT-ENTAILS checks 1 million models a second. About how many seconds for 30 symbols? Give the whole number.', '1074', '2³⁰ ⁄ 10⁶.',
       ['2³⁰ = 1,073,741,824.', 'Divide by 1,000,000.', eq('≈ 1074 seconds, about 18 minutes')], check=1074, tol=1)
K.calc('h', 'Each of the 16 wumpus rooms can have a pit or not, and a breeze or not. How many models for these 32 symbols? Give the power of 2.', '32', '2<sup>n</sup> with n = 32.',
       ['16 pit symbols plus 16 breeze symbols.', 'n = 32.', eq('2³² ≈ 4.3 × 10⁹ models')], check=32)
K.calc('x', 'In the style of a Stanford CS221 problem: KB = {A ∨ B, ¬A ∨ C}. Over A, B, C, how many models does KB ∧ ¬(B ∨ C) have?', '0', 'If B and C are both false, look at the KB.',
       ['¬(B ∨ C) means B = F and C = F.', 'A ∨ B needs A = T. ¬A ∨ C then needs C = T, but C = F.', eq('0 models, so KB ⊨ B ∨ C (this is resolution on A)')], check=0)

# ---------------------------------------------------------------- assignments
K.assign('pltrue', 'e', 'Evaluate a sentence in a model',
         '<p>Sentences are written as Python values. A symbol is a string such as <code>"P"</code>. A complex sentence is a tuple: <code>("not", s)</code>, <code>("and", a, b)</code>, <code>("or", a, b)</code>, <code>("implies", a, b)</code> or <code>("iff", a, b)</code>. A model is a dictionary from symbols to True or False. Write <code>value(s, model)</code>.</p>',
         '''
def value(s, model):
    # your code here
    pass
''', [("value('P', {'P': True})", True),
      ("value(('implies', 'P', 'Q'), {'P': True, 'Q': False})", False),
      ("value(('implies', 'P', 'Q'), {'P': False, 'Q': False})", True),
      ("value(('iff', 'B11', ('or', 'P12', 'P21')), {'B11': False, 'P12': False, 'P21': False})", True),
      ("value(('not', ('and', 'P', 'Q')), {'P': True, 'Q': True})", False)],
         '''
def value(s, model):
    if type(s) == str:
        return model[s]
    op = s[0]
    if op == "not":
        return not value(s[1], model)
    a = value(s[1], model)
    b = value(s[2], model)
    if op == "and":
        return a and b
    if op == "or":
        return a or b
    if op == "implies":
        return (not a) or b
    if op == "iff":
        return a == b
''', 'A string is looked up in the model. For a tuple, look at the first item and compute the parts with value itself.', '<p>The fourth test is R2 of the wumpus KB in a model with no breeze and no pits: both sides are false, so ⇔ is true.</p>')

WUMPUS = '''
SYMBOLS = ["B11", "B21", "P11", "P12", "P21", "P22", "P31"]
KB = [("not", "P11"),
      ("iff", "B11", ("or", "P12", "P21")),
      ("iff", "B21", ("or", "P11", ("or", "P22", "P31"))),
      ("not", "B11"),
      "B21"]

def value(s, model):
    if type(s) == str:
        return model[s]
    op = s[0]
    if op == "not":
        return not value(s[1], model)
    a = value(s[1], model)
    b = value(s[2], model)
    if op == "and":
        return a and b
    if op == "or":
        return a or b
    if op == "implies":
        return (not a) or b
    return a == b

def all_models(symbols):
    # every model as a dictionary, made by doubling the list once per symbol
    models = [{}]
    for name in symbols:
        bigger = []
        for m in models:
            t = dict(m)
            t[name] = True
            f = dict(m)
            f[name] = False
            bigger.append(t)
            bigger.append(f)
        models = bigger
    return models
'''
K.assign('count', 'm', 'Count the models of the wumpus KB',
         '<p>The starter gives the wumpus knowledge base R1 to R5, <code>value</code> and <code>all_models(symbols)</code>. Write <code>count_models(kb, symbols)</code>: the number of models in which every sentence of kb is true.</p>',
         WUMPUS + '''
def count_models(kb, symbols):
    # your code here
    pass
''', [("count_models(KB, SYMBOLS)", 3),
      ("count_models([('or', 'P', 'Q')], ['P', 'Q', 'R'])", 6),
      ("count_models([('or', 'P', 'Q'), ('implies', 'P', 'R'), ('implies', 'Q', 'R')], ['P', 'Q', 'R'])", 3),
      ("count_models([('and', 'P', ('not', 'P'))], ['P'])", 0)],
         WUMPUS + '''
def count_models(kb, symbols):
    count = 0
    for m in all_models(symbols):
        ok = True
        for s in kb:
            if not value(s, m):
                ok = False
        if ok:
            count = count + 1
    return count
''', 'Loop over all_models(symbols). A model counts when value(s, m) is True for every s in kb.', '<p>The wumpus KB has 3 models out of 128, as in the textbook.</p>')
K.assign('ttent', 'm', 'TT-ENTAILS for the wumpus world',
         '<p>Write <code>tt_entails(kb, alpha, symbols)</code>: True if alpha is true in every model where all sentences of kb are true. Use <code>all_models</code> and <code>value</code> from the starter.</p>',
         WUMPUS + '''
def tt_entails(kb, alpha, symbols):
    # your code here
    pass
''', [("tt_entails(KB, ('not', 'P12'), SYMBOLS)", True),
      ("tt_entails(KB, 'P22', SYMBOLS)", False),
      ("tt_entails(KB, ('not', 'P22'), SYMBOLS)", False),
      ("tt_entails(KB, ('or', 'P22', 'P31'), SYMBOLS)", True),
      ("tt_entails([('implies', 'P', 'Q'), 'Q'], 'P', ['P', 'Q'])", False)],
         WUMPUS + '''
def tt_entails(kb, alpha, symbols):
    for m in all_models(symbols):
        kb_ok = True
        for s in kb:
            if not value(s, m):
                kb_ok = False
        if kb_ok and not value(alpha, m):
            return False
    return True
''', 'Look for a counterexample: a model where the KB is true and alpha is false. If there is none, return True.', '<p>The KB entails ¬P<sub>1,2</sub> and P<sub>2,2</sub> ∨ P<sub>3,1</sub>, but neither P<sub>2,2</sub> nor ¬P<sub>2,2</sub>. The last test is affirming the consequent.</p>')

K.must('KB agent', 'TELL percepts, ASK for an action, TELL the action. Inference happens inside ASK.')
K.must('Entailment', 'KB ⊨ α iff M(KB) ⊆ M(α). Sound: derives only entailed. Complete: derives all entailed.')
K.must('Connectives', '¬ ∧ ∨ ⇒ ⇔, in that order of precedence. P ⇒ Q false only for P = T, Q = F.')
K.must('Wumpus KB', 'R1 ¬P11, R2 B11 ⇔ (P12 ∨ P21), R3 B21 ⇔ (P11 ∨ P22 ∨ P31), R4 ¬B11, R5 B21. 3 of 128 models. Entails ¬P12.')
K.must('Validity', 'KB ⊨ α iff KB ⇒ α is valid iff KB ∧ ¬α is unsatisfiable. SAT is NP-complete.')

T = K.topic(
    slug='propositional-logic', topic='propositional-logic', step=(7, 'Logic and knowledge', 'cai-logic', 'Agents that know facts and reason with them: propositional logic, inference rules, resolution, chaining, first order logic and unification.', 'College'),
    title='Knowledge, logic and propositional logic', short='Propositional logic', badge='7.1', minutes=50,
    lead='Build an agent that knows facts and works out new ones. Meet the wumpus world, learn what models and entailment mean, write sentences in propositional logic, and check entailment with a truth table.',
    desc='Knowledge based agents with TELL and ASK, the wumpus world, syntax, semantics, models and entailment, soundness and completeness, propositional logic and its connectives, the wumpus knowledge base R1 to R5, model checking with TT-ENTAILS, validity, satisfiability and the standard equivalences.',
    summary='Knowledge based agents, entailment, propositional logic and model checking.',
    keywords=['propositional logic', 'knowledge base', 'entailment', 'model', 'wumpus world', 'truth table', 'TT-ENTAILS', 'satisfiability', 'validity'],
    recap='<p>KB ⊨ α when α holds in every model of the KB. A truth table checks this for small problems.</p>',
    nb={'connectives': 'The truth table of the connectives', 'entail': 'Entailment by listing models'})
