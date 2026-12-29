# Chapter 7.4: inference in first order logic. Follows Russell and Norvig, AIMA 4th ed., chapter 9 (universal and
# existential instantiation, propositionalisation, unification and Generalised Modus Ponens, forward chaining on the
# crime example, backward chaining and Prolog, conversion to CNF with Skolemisation, and resolution). The unification
# table and the forward chaining rounds were checked by running the code of this chapter.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('unify', r'''
# Unification. A variable is a string that starts with a lower case letter, a constant starts with a capital.
# A compound term or atom is a tuple: ("Knows", "John", "x") means Knows(John, x).
def is_var(t):
    return type(t) == str and t[0].islower()

def unify(x, y, theta):
    if theta is None:
        return None
    if x == y:
        return theta
    if is_var(x):
        return unify_var(x, y, theta)
    if is_var(y):
        return unify_var(y, x, theta)
    if type(x) == tuple and type(y) == tuple and len(x) == len(y):
        for a, b in zip(x, y):
            theta = unify(a, b, theta)
        return theta
    return None

def unify_var(v, t, theta):
    if v in theta:
        return unify(theta[v], t, theta)
    if is_var(t) and t in theta:
        return unify(v, theta[t], theta)
    if occurs(v, t, theta):
        return None
    new = dict(theta)
    new[v] = t
    return new

def occurs(v, t, theta):
    if t == v:
        return True
    if is_var(t) and t in theta:
        return occurs(v, theta[t], theta)
    if type(t) == tuple:
        return any(occurs(v, a, theta) for a in t)
    return False

def subst(theta, t):
    if is_var(t) and t in theta:
        return subst(theta, theta[t])
    if type(t) == tuple:
        return tuple(subst(theta, a) for a in t)
    return t

q = ("Knows", "John", "x")
for other in [("Knows", "John", "Jane"), ("Knows", "y", "Bill"), ("Knows", "y", ("Mother", "y")), ("Knows", "x", "Elizabeth")]:
    theta = unify(q, other, {})
    if theta is None:
        print(other, "-> fail")
    else:
        print(other, "->", {v: subst(theta, v) for v in theta})
''')

K.code('fcfol', r'''
# Forward chaining on the crime example. Facts are stored by predicate name, so a premise is only
# compared with facts of the same predicate. Facts have no variables, so matching is simple.
facts = {"American": [("West",)], "Missile": [("M1",)], "Owns": [("Nono", "M1")], "Enemy": [("Nono", "America")]}
rules = [([("Missile", "x")], ("Weapon", "x")),
         ([("Missile", "x"), ("Owns", "Nono", "x")], ("Sells", "West", "x", "Nono")),
         ([("Enemy", "x", "America")], ("Hostile", "x")),
         ([("American", "x"), ("Weapon", "y"), ("Sells", "x", "y", "z"), ("Hostile", "z")], ("Criminal", "x"))]

def match(args, values, theta):
    theta = dict(theta)
    for a, v in zip(args, values):
        if a[0].islower():                    # a variable: bind it, or check its binding
            if theta.get(a, v) != v:
                return None
            theta[a] = v
        elif a != v:                          # a constant must be equal
            return None
    return theta

def all_matches(premises, theta):
    if not premises:
        return [theta]
    out = []
    first = premises[0]
    for values in facts.get(first[0], []):
        t = match(first[1:], values, theta)
        if t is not None:
            out = out + all_matches(premises[1:], t)
    return out

for rnd in [1, 2]:
    new = []
    for premises, head in rules:
        for theta in all_matches(premises, {}):
            args = tuple([theta.get(a, a) for a in head[1:]])
            if args not in facts.get(head[0], []) and (head[0], args) not in new:
                new.append((head[0], args))
    print("round", rnd, "adds", ", ".join([p + "(" + ", ".join(a) + ")" for p, a in new]))
    for p, a in new:
        facts.setdefault(p, []).append(a)
''')

K.lesson('prop', 'From first order inference to propositional inference', f'''
<h3>The rule and the person at the counter</h3>
<p>At the swimming pool there is a sign: &ldquo;Everyone under six gets in free.&rdquo; Now Mila is standing at the counter, she is five. The woman at the counter does not need a list of all the children in the world with a tick next to each. She takes the sentence with &ldquo;everyone&rdquo;, puts Mila in it, and lets her through.</p>
<p>That is the whole question of this chapter. How does one get from a sentence about all to a sentence about this one here, without getting lost among the millions of others?</p>
{src('Russell and Norvig, AIMA 4th ed., section 9.1. The uploaded slides do not cover logic, so this step follows the textbook.')}
{table(['Rule', 'What it does', 'Example'], [
    ['Universal Instantiation (UI)', 'From ∀v α, infer α with v replaced by any ground term g', 'From ∀x King(x) ∧ Greedy(x) ⇒ Evil(x), infer King(John) ∧ Greedy(John) ⇒ Evil(John)'],
    ['Existential Instantiation (EI)', 'From ∃v α, infer α with v replaced by a brand new constant k (a Skolem constant)', 'From ∃x Crown(x) ∧ OnHead(x, John), infer Crown(C1) ∧ OnHead(C1, John)']])}
<p>There are two ways of getting rid of the small words. **&ldquo;Every&rdquo;** can be replaced by any name one likes. The sentence is true for everybody, so for Mila too, and for John. One can do it as often as one wants. **&ldquo;Some&rdquo;** is more delicate. &ldquo;Somebody has broken the window.&rdquo; You do not know who. But you can give them a new name in order to be able to talk about them: &ldquo;Let&rsquo;s call them the culprit.&rdquo; It must be a name that nobody has yet. If you said &ldquo;let&rsquo;s call them Ben&rdquo;, that would be an accusation. Such an invented name is called a Skolem constant, after the mathematician Thoralf Skolem.</p>
<p>If one does this with all the sentences, &ldquo;every&rdquo; and &ldquo;some&rdquo; have disappeared, and one is back with the simple logic, for which one already has methods. That is called propositionalisation, and in principle the problem is solved.</p>
{steps('Why that is not enough', [
    'With k constants, a rule with v variables becomes k<sup>v</sup> ground rules. Most of them are useless.',
    'With a function symbol such as Father(·), there are infinitely many ground terms: John, Father(John), Father(Father(John)), and so on.',
    'Herbrand\'s theorem saves completeness: if α is entailed, it is entailed by a finite part of the ground KB. So try terms of depth 0, then depth 1, then depth 2, until a proof is found.',
    'But if α is not entailed, this can go on for ever.',
    eq('first order entailment is semidecidable: a yes is always found, a no may never come')])}
<p>In principle. In practice one has to put every name into every rule. With three gaps in the rule and a hundred names that is a million sentences, and nearly all of them are silly: &ldquo;If the crown is under six, the crown gets in free.&rdquo; And as soon as there is a &ldquo;father of&rdquo;, it never ends. John, John&rsquo;s father, John&rsquo;s father&rsquo;s father. The box gives the comforting part: if something follows, then it follows from a finite piece. One will find it at some point. But if it does not follow, one goes on building fathers for ever.</p>
''', kw=['universal instantiation', 'existential instantiation', 'Skolem constant', 'propositionalisation', 'Herbrand', 'semidecidable'])

K.lesson('unify', 'Unification and lifting', f'''
<h3>Making two things fit</h3>
<p>The woman at the counter did it better. She did not go through all the names. She looked at who was standing there, and then at the rule, and asked: what do I have to put in so that the two fit?</p>
<p>This is called unification. It is like holding two forms on top of each other against the light. On the one it says &ldquo;Knows(John, ___)&rdquo;, on the other &ldquo;Knows(John, Jane)&rdquo;. The gap has to be Jane. Done.</p>
{src('AIMA 4th ed., section 9.2.')}
{wwh('Unification finds a substitution θ that makes two atoms look the same. Generalised Modus Ponens uses it to apply a rule to facts directly, without making every ground copy of the rule first. This is called <b>lifting</b> an inference rule to first order logic.',
     'Propositionalisation makes k<sup>v</sup> copies of each rule. Unification makes only the substitutions that the facts at hand need, so most useless work disappears.',
     'Compare the two atoms from the outside in. Same predicate and argument count: unify the arguments pair by pair. A variable meets a term: bind it, unless the variable occurs inside the term (the occurs check). Two different constants, or two different functions: fail. Keep the bindings in θ and apply them as you go.')}
{fxs(
    fx('Generalised Modus Ponens (GMP)', 'from p<sub>1</sub>′, ..., p<sub>n</sub>′ and (p<sub>1</sub> ∧ ... ∧ p<sub>n</sub> ⇒ q), infer SUBST(θ, q), where SUBST(θ, p<sub>i</sub>′) = SUBST(θ, p<sub>i</sub>) for every i', 'King(John), Greedy(y) and King(x) ∧ Greedy(x) ⇒ Evil(x) with θ = {x/John, y/John} give Evil(John).', key=True),
    fx('UNIFY', 'UNIFY(p, q) = θ where SUBST(θ, p) = SUBST(θ, q)', 'θ is written as a set of bindings variable/term.'))}
<p>What has to be put in is written as a list, θ, the Greek letter theta: <code>{{x/Jane}}</code>, read as &ldquo;x becomes Jane&rdquo;. The first box shows how one applies a rule with it. There is a rule with gaps, and there are facts. If a list can be found with which the conditions become the facts, one may write down the result with the same list. This is Modus Ponens with gaps, and it is called generalised Modus Ponens.</p>
{table(['p', 'q', 'θ = UNIFY(p, q)'], [
    ['Knows(John, x)', 'Knows(John, Jane)', '{x/Jane}'],
    ['Knows(John, x)', 'Knows(y, Bill)', '{x/Bill, y/John}'],
    ['Knows(John, x)', 'Knows(y, Mother(y))', '{y/John, x/Mother(John)}'],
    ['Knows(John, x)', 'Knows(x, Elizabeth)', 'fail: x cannot be John and Elizabeth'],
    ['Knows(John, x)', 'Knows(x17, Elizabeth)', '{x17/John, x/Elizabeth}, after standardising apart']])}
<p>Go through the lines like small puzzles. In the second, both forms have a gap: John belongs in the one, Bill in the other. In the third, something is passed on: y becomes John, and so &ldquo;Mother(y)&rdquo; becomes &ldquo;Mother(John)&rdquo;.</p>
<p>The fourth is a trap. &ldquo;John knows x&rdquo; and &ldquo;x knows Elizabeth.&rdquo; x would have to be John and Elizabeth at the same time. But that only looks like a contradiction. The two x come from two different sentences and only happen to have the same name, like two people called Peter in two villages. So before one starts, one gives one of the two a new name. This is called standardising apart. Then it works.</p>
<p>One more thing. &ldquo;Knows(John, x)&rdquo; and &ldquo;Knows(y, z)&rdquo; can be made to fit in many ways. One could say: y is John, and x and z are both John. That is right, but one has committed oneself without need. Better: y is John, and x is the same as z, whoever that may be. One always takes the most general solution, the one that leaves the most open. It is called the most general unifier, and apart from the names of the gaps there is only ever one.</p>
{viz('unify')}
<p>Try all five tips. The fourth is the strangest one: x is to be the same as F(x). &ldquo;I am my own mother.&rdquo; If one put this in, one would have to put it in again and again, for ever. So the program checks beforehand whether x appears in its own solution, and says no. This is the occurs check.</p>
{code('unify')}
<p>The function has three cases. If both are the same, there is nothing to do. If one of them is a gap, fill it. If both are composite, go through them piece by piece, and take the list along with you. The output shows four of the lines from the table. The last one says <code>fail</code>, because the program does not rename anything, it takes the two x to be the same.</p>
{note('The occurs check (does the variable appear inside the term?) makes unification cost quadratic in the size of the terms. Prolog leaves it out for speed, so Prolog can unify x with F(x) and build an endless term.', 'warn')}
''', kw=['unification', 'substitution', 'generalised modus ponens', 'lifting', 'standardising apart', 'most general unifier', 'occurs check'])

K.lesson('fc', 'Forward chaining: the crime example', f'''
<h3>The case of Colonel West</h3>
<p>In the textbooks there is a small crime story on which everybody practises. &ldquo;The law says that it is a crime for an American to sell weapons to hostile nations. The country Nono, an enemy of America, has some missiles, and all of its missiles were sold to it by Colonel West, who is American.&rdquo; The task is to prove that West is a criminal.</p>
{src('AIMA 4th ed., section 9.3.')}
<p>One reads this once and nods. Obviously. But how many steps did your head make there? The machine has to make all of them.</p>
{table(['Sentence in definite clauses', 'Meaning'], [
    ['American(x) ∧ Weapon(y) ∧ Sells(x, y, z) ∧ Hostile(z) ⇒ Criminal(x)', 'the law'],
    ['Owns(Nono, M1), Missile(M1)', 'Nono has a missile, M1 (EI on "Nono has some missiles")'],
    ['Missile(x) ∧ Owns(Nono, x) ⇒ Sells(West, x, Nono)', 'all of Nono\'s missiles were sold by West'],
    ['Missile(x) ⇒ Weapon(x)', 'missiles are weapons'],
    ['Enemy(x, America) ⇒ Hostile(x)', 'an enemy of America counts as hostile'],
    ['American(West), Enemy(Nono, America)', 'facts']])}
<p>First everything is put into recipes: conditions, arrow, one result. &ldquo;Nono has some missiles&rdquo; is a &ldquo;some&rdquo;, so one missile is given an invented name, M1. And two sentences appear that are not in the story. That a missile is a weapon. That an enemy of America counts as hostile. No reader notices that they are missing. A program stands still without them. This is the most tiring part of the whole business, writing down what everybody knows.</p>
{steps('Forward chaining', [
    'Round 1: Missile(x) ⇒ Weapon(x) with {x/M1} gives Weapon(M1).',
    'Round 1: Missile(x) ∧ Owns(Nono, x) ⇒ Sells(West, x, Nono) with {x/M1} gives Sells(West, M1, Nono).',
    'Round 1: Enemy(x, America) ⇒ Hostile(x) with {x/Nono} gives Hostile(Nono).',
    'Round 2: the law with {x/West, y/M1, z/Nono} gives Criminal(West).',
    eq('proved in 2 rounds, and a fixed point: nothing more can be added')])}
<p>Forward chaining is the look into the cupboard from the last chapter, only with gaps. In the first round one looks at which recipes can be cooked. M1 is a missile, so M1 is a weapon. M1 is a missile and belongs to Nono, so West sold it. Nono is an enemy, so hostile. In the second round all the four ingredients for the law are suddenly there: x is West, y is M1, z is Nono.</p>
{viz('folchain', mode='fc')}
<p>Watch in the animation how the gaps are filled and that the same letter gets the same value everywhere within a rule. The y that is a weapon has to be the same y that was sold. That is the whole art.</p>
{code('fcfol')}
<p><code>match</code> compares one condition with one fact and extends the list. <code>all_matches</code> does this for all the conditions one after another. The output has two lines, one for each round.</p>
{table(['Fact about first order forward chaining', 'Detail'], [
    ['Sound and complete for first order definite clauses', 'Every entailed atom is eventually derived'],
    ['Datalog', 'Definite clauses with no function symbols. Forward chaining then stops after polynomially many steps'],
    ['Pattern matching is hard', 'Finding all θ that match a rule\'s premises to the facts is like solving a CSP, and is NP-hard in general. Order the premises, most constrained first'],
    ['Incremental forward chaining', 'In round t, only try rules with a premise that matches a fact new in round t − 1'],
    ['Rete', 'Store partial matches in a network so new facts update them cheaply (used in rule engines)']])}
<p>The third line of the table contains a familiar face. &ldquo;Find values for x, y, z so that all the conditions are fulfilled.&rdquo; That is a constraint satisfaction problem, step 5. So the old advice helps here too: begin with the condition for which there are the fewest candidates. There is one American in the story. So begin with him, not with the weapons.</p>
''', kw=['forward chaining', 'crime example', 'Colonel West', 'Datalog', 'pattern matching', 'Rete', 'fixed point'])

K.lesson('bc', 'Backward chaining and Prolog', f'''
<h3>Beginning at the end</h3>
<p>A detective works the other way round. He has a suspicion and asks: what would have to be true for that?</p>
<p>Backward chaining starts with &ldquo;Criminal(West)&rdquo;. Which rule has &ldquo;Criminal&rdquo; as its result? The law. So x is West, and now there are four new questions. Is West an American? Yes, that is written there. Is there a weapon? For that there would have to be a missile. Is there one? Yes, M1. Did West sell M1? And to whom? The answer is carried from one question to the next, from left to right.</p>
{src('AIMA 4th ed., section 9.4.')}
{viz('folchain', mode='bc')}
<p>In the animation this grows as a tree from top to bottom. Try the third tip, where the question has a gap itself: &ldquo;Hostile(x)&rdquo;, who is hostile? Then the answer is not yes but a name. That is what makes the method so useful. One does not only ask whether, one asks who.</p>
{table(['Prolog feature', 'What it means'], [
    ['Syntax', 'criminal(X) :- american(X), weapon(Y), sells(X, Y, Z), hostile(Z). Upper case letters are variables'],
    ['Search', 'Depth first, rules in the order written, premises left to right'],
    ['Negation as failure', 'not P (written with a special operator in Prolog) succeeds if P cannot be proved. This is the closed world assumption, not real negation'],
    ['No occurs check', 'Faster unification, but unsound in rare cases'],
    ['Incomplete', 'A left recursive rule such as path(X, Z) :- path(X, Y), link(Y, Z) can loop for ever. Writing link first fixes it'],
    ['Tabling', 'Remembering solved subgoals (memoisation) avoids repeated work and many loops']])}
<p>A whole programming language is made out of this, Prolog, from the 1970s. One writes down facts and rules, asks a question, and the search is done by the machine. It feels like magic, until one meets the small print. Prolog goes into the depth, the rules in the order in which they are written. Take a rule for &ldquo;ancestor&rdquo; whose first condition is itself a question about ancestors. Then Prolog asks about ancestors, and to answer that it asks about ancestors again, and never comes back. If one puts the condition with &ldquo;parent&rdquo; first, it works. For logic both are the same. For the machine they are not.</p>
<p>&ldquo;Not&rdquo; is special here as well. If Prolog cannot prove something, it takes it to be false. That is the guest list at the door. It is practical, but it is not the same as real negation.</p>
{note('Backward chaining is the reason Prolog programs can be read as logic and run as programs. But the order of rules and premises changes what happens, which pure logic does not care about.', 'tip')}
''', kw=['backward chaining', 'Prolog', 'depth first', 'negation as failure', 'left recursion', 'tabling'])

K.lesson('res', 'Resolution in first order logic', f'''
<h3>One rule for all of it</h3>
<p>Recipes are not enough for everything. For the rest there is again resolution: bring everything into the &ldquo;or&rdquo; shape, add the opposite of the claim, and look for the empty clause.</p>
{src('AIMA 4th ed., section 9.5.')}
{steps('Conversion to CNF: "everyone who loves all animals is loved by someone"', [
    'Start: ∀x [∀y Animal(y) ⇒ Loves(x, y)] ⇒ [∃y Loves(y, x)].',
    'Remove ⇒: ∀x ¬[∀y ¬Animal(y) ∨ Loves(x, y)] ∨ [∃y Loves(y, x)].',
    'Move ¬ inwards (¬∀ becomes ∃¬): ∀x [∃y Animal(y) ∧ ¬Loves(x, y)] ∨ [∃y Loves(y, x)].',
    'Standardise variables: ∀x [∃y Animal(y) ∧ ¬Loves(x, y)] ∨ [∃z Loves(z, x)].',
    'Skolemise: each ∃ variable becomes a Skolem function of the ∀ variables around it: y becomes F(x), z becomes G(x). ∀x [Animal(F(x)) ∧ ¬Loves(x, F(x))] ∨ Loves(G(x), x).',
    'Drop ∀ and distribute ∨ over ∧:',
    eq('[Animal(F(x)) ∨ Loves(G(x), x)] ∧ [¬Loves(x, F(x)) ∨ Loves(G(x), x)]')])}
<p>The new thing here is what happens to &ldquo;some&rdquo;. &ldquo;Everyone who loves all animals is loved by someone.&rdquo; By whom? That depends on who one is talking about. For Anna it may be somebody other than for Ben. So one cannot simply say &ldquo;let&rsquo;s call them the culprit&rdquo;. One has to say &ldquo;Anna&rsquo;s admirer&rdquo;, &ldquo;Ben&rsquo;s admirer&rdquo;. The invented name becomes an invented function: G(x), &ldquo;the one who loves x&rdquo;. That is the difference between the two forms of Skolemisation. If the &ldquo;some&rdquo; stands behind an &ldquo;every&rdquo;, it depends on it, and that has to be visible in the name.</p>
{fxs(fx('Binary resolution', 'from ℓ<sub>1</sub> ∨ ... ∨ ℓ<sub>k</sub> and m<sub>1</sub> ∨ ... ∨ m<sub>n</sub> with UNIFY(ℓ<sub>i</sub>, ¬m<sub>j</sub>) = θ, infer SUBST(θ, all other literals)', 'Example: [Animal(F(x)) ∨ Loves(G(x), x)] and [¬Loves(u, v) ∨ ¬Kills(u, v)] with θ = {u/G(x), v/x} give Animal(F(x)) ∨ ¬Kills(G(x), x).', key=True))}
<p>Otherwise it is the rule from the last chapter with unification in it. The two things that are crossed out do not have to look the same any more. It is enough if one can make them the same.</p>
{steps('Resolution proof that West is a criminal (add ¬Criminal(West))', [
    '¬Criminal(West) with the law gives ¬American(West) ∨ ¬Weapon(y) ∨ ¬Sells(West, y, z) ∨ ¬Hostile(z).',
    'With American(West): ¬Weapon(y) ∨ ¬Sells(West, y, z) ∨ ¬Hostile(z). With ¬Missile(x) ∨ Weapon(x): ¬Missile(y) ∨ ¬Sells(West, y, z) ∨ ¬Hostile(z).',
    'With Missile(M1): ¬Sells(West, M1, z) ∨ ¬Hostile(z). With the Sells rule: ¬Missile(M1) ∨ ¬Owns(Nono, M1) ∨ ¬Hostile(Nono).',
    'With Missile(M1), then Owns(Nono, M1): ¬Hostile(Nono). With the Hostile rule: ¬Enemy(Nono, America). With Enemy(Nono, America): the empty clause.',
    eq('9 resolution steps, and they follow exactly the steps of backward chaining')])}
<p>And here once more is West, with the opposite: &ldquo;West is not a criminal.&rdquo; With the law it follows from this: then he is not an American, or it is not a weapon, or he did not sell it, or the country is not hostile. And now one of these excuses after another is taken away. American: he is. Weapon: it is. Sold: yes. Hostile: yes. Nothing is left. That is a cross-examination.</p>
{table(['Fact about first order resolution', 'Detail'], [
    ['Refutation complete (Robinson, 1965)', 'If KB ⊨ α, resolution with factoring derives { } from KB ∧ ¬α'],
    ['Factoring', 'Merge two literals of one clause that unify, for example P(x) ∨ P(A) becomes P(A)'],
    ['Equality', 'Needs extra rules: demodulation (rewrite with x = y) and paramodulation'],
    ['Strategies', 'Unit preference (resolve with short clauses), set of support (always use a clause from ¬α or derived from it), input resolution, subsumption (delete clauses implied by shorter ones)'],
    ['Used in', 'Theorem provers such as Vampire and E, and software verification']])}
''', kw=['resolution', 'CNF for FOL', 'Skolemisation', 'Skolem function', 'factoring', 'set of support', 'refutation complete', 'Robinson'])

K.lesson('maths', 'The maths: instances, ground terms and proof size', f'''
<h3>How many copies one saves</h3>
{fxs(
    fx('Ground instances of one rule', 'k<sup>v</sup>', 'k constants, v variables. The crime law has v = 3 and the KB has k = 4 constants (West, M1, Nono, America): 64 copies, of which forward chaining needs 1.', key=True),
    fx('Ground terms with one unary function F and one constant A, up to depth d', 'd + 1', 'A, F(A), F(F(A)), and so on.'),
    fx('Ground terms with c constants and one binary function, depth at most 1', 'c + c²', 'Each argument is a constant. Depth 2 grows much faster.'))}
<p>The first box shows why unification was worth the trouble. The law has three gaps, the story has four names, so 4 × 4 × 4 = 64 copies. &ldquo;If M1 is an American and West is a weapon and…&rdquo; Of these 64, one is needed. With a hundred names it would be one out of a million.</p>
{steps('Worked example: unify P(x, F(y)) with P(G(z), F(A))', [
    'Same predicate P with 2 arguments: unify pair by pair.',
    'x with G(z): x is a variable, so bind x/G(z).',
    'F(y) with F(A): same function, so unify y with A: bind y/A.',
    eq('θ = {x/G(z), y/A}, and both become P(G(z), F(A))')])}
{steps('Worked example: why P(x, x) does not unify with P(A, B)', [
    'First pair: x with A, bind x/A.',
    'Second pair: x with B. x is already bound to A, so compare A with B.',
    'A and B are different constants.',
    eq('fail')])}
<p>The two examples are worth doing by hand. In the first, everything fits one after another. In the second it goes wrong at the second gap, because x has already been given away. Imagine a form on which the same name has to be filled in twice. If one person puts &ldquo;Anna&rdquo; there and the other &ldquo;Ben&rdquo;, it is invalid.</p>
''', kw=['ground instances', 'k to the v', 'Herbrand terms', 'unification worked example'])

K.lesson('compare', 'Which first order inference method to use', f'''
<h3>Four ways to the same goal</h3>
{versus('Inference in first order logic', ['', 'Propositionalisation', 'Forward chaining', 'Backward chaining (Prolog)', 'Resolution'], [
    ['Works on', 'Any FOL KB', 'Definite clauses', 'Definite clauses', 'Any FOL KB in CNF'],
    ['Complete', 'Yes, with growing term depth', 'Yes', 'No with plain depth first search (loops), yes with tabling', 'Yes, refutation complete'],
    ['Main cost', 'k<sup>v</sup> copies of every rule', 'Matching premises to facts', 'Repeated subgoals', 'Many useless resolvents'],
    ['Best for', 'Small finite domains', 'Databases, rule engines, Datalog', 'Answering queries, logic programming', 'Mathematics, software verification']],
    'use forward chaining when facts stream in and many conclusions are wanted, backward chaining for one query at a time, and resolution when the knowledge is not in definite clause form.')}
<p>If the facts come in one after another and you want to know everything that follows from them, go forwards. If you have one question, go backwards. If there are real either-ors in it, resolution. And first making all the copies is only sensible if there are few names, because then one can use one of the fast SAT solvers.</p>
{scene('Proving theorems with computers', '<p>In 1996 the resolution style prover EQP proved the Robbins conjecture, an open question in algebra for over 60 years. Amazon uses automated reasoning to check access policies in its cloud, and chip companies prove properties of floating point units with first order and higher order provers.</p>')}
<p>The proof from 1996 in the scene was a small sensation. For more than sixty years people had tried to settle this question in algebra. The program found a chain of steps that was only a few lines long, but which nobody had seen. Since then, computers have not replaced mathematicians. But they are very patient colleagues.</p>
''', kw=['comparison', 'Robbins conjecture', 'EQP', 'automated reasoning'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the counter to the proof machine</h3>
{ladder(
    '<p>A rule with variables is a pattern. Unification is the matching step: it finds which values for the variables make the rule fit the facts you have.</p>',
    '<p>UI and EI reduce FOL to propositional logic but blow up. Unification and GMP lift inference instead. Forward chaining, backward chaining (Prolog) and resolution (with CNF and Skolemisation) are the three main methods. First order entailment is semidecidable.</p>',
    '<p>Unification can be done in linear time (Paterson and Wegman, 1978). Herbrand\'s theorem underlies propositionalisation. Resolution with a fair strategy is refutation complete. Datalog with stratified negation is the basis of deductive databases.</p>',
    '<p>Research continues on superposition calculi for equality, SMT solving that mixes theories, higher order unification (undecidable in general), and machine learned premise selection for large libraries of mathematics such as the Lean mathlib.</p>')}
<h3>A second example: the inheritance in Nafplio</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a notary&rsquo;s office in Nafplio there is a new trainee, Eleni. Her boss, Mr Pappas, puts a folder in front of her. &ldquo;The old aunt in the harbour street has died. No will. Who inherits the house?&rdquo; In the folder there are births, marriages, deaths, 140 sheets. On the wall hangs a piece of paper with the rules, much simplified, as Mr Pappas says. &ldquo;If somebody has died and has living children, the children inherit. If there are no children but living siblings, the siblings inherit. If a sibling has already died, that sibling&rsquo;s children take their place.&rdquo;</p>
<p>Eleni begins with the first sheet. Kostas is a son of Maria. She writes it down. Maria is a daughter of Dimitris. So Dimitris is Kostas&rsquo;s grandfather. She writes it down. After an hour she has found out 60 things, among them that the baker is the great-nephew of the dentist.</p>
<p>&ldquo;What do you want to know?&rdquo; asks Mr Pappas. &ldquo;Who inherits.&rdquo; &ldquo;From whom?&rdquo; &ldquo;From the aunt.&rdquo; &ldquo;Then write that at the top. Inherits, gap, aunt.&rdquo; She writes: Inherits(x, Sofia). &ldquo;And now look at the wall. Which rules have &rsquo;inherits&rsquo; as their result?&rdquo; Three. The first needs a child of Sofia&rsquo;s. Eleni leafs through the folder. None. The second needs a living brother or sister. &ldquo;Now there&rsquo;s a second gap,&rdquo; she says, &ldquo;first I need Sofia&rsquo;s parents, and then other children of those parents.&rdquo; She finds the parents, and then three siblings: Nikos, Anna, Petros.</p>
<p>Now it gets interesting. &ldquo;Nikos is dead,&rdquo; she says. &ldquo;2011.&rdquo; &ldquo;So?&rdquo; &ldquo;So he doesn&rsquo;t fit into the second rule. But he does fit into the third. Then I need his children.&rdquo; There she writes Nikos into the gap, and pays attention that it is the same Nikos, for there are four people in the folder with this name. She has put a small number beside each of them. &ldquo;Good,&rdquo; says Mr Pappas. &ldquo;That&rsquo;s the most common mistake in this job. Two people with the same name become one.&rdquo;</p>
<p>Nikos has a daughter, Ioanna. Anna is alive. Petros… there is no death certificate. &ldquo;So he&rsquo;s alive,&rdquo; says Eleni. Mr Pappas shakes his head slowly. &ldquo;You haven&rsquo;t found one. That&rsquo;s something different.&rdquo; He makes a phone call. Petros emigrated in 1974. There is a certificate, only not in this folder.</p>
<p>In the end there are two: Anna and Ioanna. Eleni has looked at 19 sheets out of 140. She draws the way down on a single page, from the top to the bottom, with the names written in the gaps and the number of the sheet next to each step. &ldquo;Anyone can check that,&rdquo; says Mr Pappas. &ldquo;That&rsquo;s what they pay us for. Not for the result. For the page.&rdquo;</p>
<h3>A wrong belief: with enough time the computer finds out whether something follows</h3>
<p>If it follows, yes. Then there is a proof, it has a finite length, and somebody who goes through all of them will reach it one day. But if it does not follow, the search may go on for ever, and one never knows whether one should wait another minute. That is not a question of better computers. Church and Turing showed in 1936 that no method can exist that always gives an answer here. This is called semidecidable. In practice people set a time limit, and &ldquo;no proof found&rdquo; then means exactly that and no more. You have seen this with Petros.</p>
''', kw=['linear unification', 'superposition', 'SMT', 'higher order unification', 'premise selection'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>One gets from &ldquo;every&rdquo; to a certain person by finding out what has to be put into the gaps so that rule and fact fit. That is unification, and it saves making millions of useless copies. For &ldquo;some&rdquo; one invents a new name, and if it depends on somebody, a function. Forward chaining collects everything that follows, backward chaining asks from the goal and fills the gaps on the way. Resolution can do everything the others can do and more. And if something does not follow, it may be that nobody ever finds that out.</p>
{recap([
    'Universal and existential instantiation turn FOL into propositional logic, but rules get k<sup>v</sup> copies and functions make it infinite. FOL entailment is semidecidable.',
    'Unification finds the most general θ that makes two atoms equal, with the occurs check. Standardise variables apart first.',
    'Generalised Modus Ponens applies a rule through unification. Forward chaining proves Criminal(West) in 2 rounds.',
    'Backward chaining (Prolog) works from the goal, depth first and left to right. It is fast but can loop.',
    'Resolution needs CNF with Skolem functions, and is refutation complete. The crime proof takes 9 resolution steps.'],
    'step 8 uses logic to plan: situation calculus, STRIPS and partial order planning.')}
<p>Something for today: write down five facts of the kind &ldquo;is a parent of&rdquo; from your family and a rule for &ldquo;cousin&rdquo;. Then ask the question &ldquo;Cousin(x, you)&rdquo; and go through it backwards on paper. For each step, note what you put into which gap.</p>
{nbcard('fol-inference', 'Run unification on the textbook pairs and forward chaining on the crime example, then write subst, unify and a forward chainer yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'UNIFY(Knows(John, x), Knows(John, Jane)) is', ['{John/Jane}', '{x/Jane}', 'fail', '{x/John}'], 1,
       'Bind the variable.', 'x is the only variable.')
K.quiz('e', 'Existential instantiation replaces the variable with', ['any constant already used', 'a brand new constant', 'a variable', 'True'], 1,
       'Skolem constant.', 'A new name that appears nowhere else.')
K.quiz('e', 'In the crime example, how many rounds does forward chaining need?', ['1', '2', '3', '4'], 1,
       'Weapon, Sells, Hostile first.', 'Round 1 adds three facts, round 2 adds Criminal(West).')
K.quiz('e', 'Prolog uses', ['forward chaining', 'backward chaining, depth first', 'resolution with set of support', 'model checking'], 1,
       'Goal driven.', 'Depth first, left to right.')
K.quiz('m', 'UNIFY(Knows(John, x), Knows(x, Elizabeth)) fails because', ['different predicates', 'x would need to be both John and Elizabeth', 'Elizabeth is a variable', 'of the occurs check'], 1,
       'One x, two values.', 'Standardising apart fixes it.')
K.quiz('m', 'The occurs check stops', ['unifying two constants', 'binding a variable to a term that contains it, such as x with F(x)', 'unifying two variables', 'all bindings'], 1,
       'Endless terms.', 'x = F(x) has no finite solution.')
K.quiz('m', 'In Skolemisation, ∀x ∃y Loves(x, y) becomes', ['∀x Loves(x, A)', '∀x Loves(x, F(x))', 'Loves(A, B)', '∃y Loves(y, y)'], 1,
       'y depends on x.', 'The Skolem term must be a function of the ∀ variable.')
K.quiz('m', 'Datalog is', ['FOL with equality', 'first order definite clauses without function symbols', 'Prolog with negation', 'propositional logic'], 1,
       'No functions.', 'So forward chaining always stops.')
K.quiz('h', 'Why can Prolog loop on path(X, Z) :- path(X, Y), link(Y, Z)?', ['It has no occurs check', 'Depth first search calls path again with no progress before using link', 'It uses breadth first search', 'path is not a definite clause'], 1,
       'Left recursion.', 'Putting link(X, Y) first makes each call consume a link.')
K.quiz('h', 'First order entailment is semidecidable. This means', ['nothing can be proved', 'if KB ⊨ α a complete method finds a proof, but if not it may run for ever', 'it is decidable for Horn clauses only', 'proofs are always short'], 1,
       'Gödel and Turing.', 'Yes answers come, no answers may not.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: UNIFY(P(x, G(x)), P(F(y), y)) is', ['{x/F(y), y/G(x)}', 'fail, because of the occurs check', '{x/y}', '{y/F(x)}'], 1,
       'Follow the bindings.', 'x/F(y), then y must unify with G(F(y)), which contains y.')
K.quiz('x', 'In the style of an MIT 6.034 exam: which resolution strategy keeps every step connected to the negated query?', ['unit preference', 'set of support', 'subsumption', 'factoring'], 1,
       'Goal directed.', 'Each resolution uses a clause from ¬α or one derived from it.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A rule with 2 variables, a KB with 3 constants. How many ground instances by UI?', '9', 'k<sup>v</sup>.',
       ['3 choices for the first variable.', '3 for the second.', eq('3² = 9')], check=9)
K.calc('e', 'The crime law has 3 variables and the KB has 4 constants. How many ground instances?', '64', '4³.',
       ['West, M1, Nono, America: k = 4.', 'x, y, z: v = 3.', eq('4³ = 64 instances, only 1 of them is useful')], check=64)
K.calc('e', 'How many bindings are in UNIFY(Knows(John, x), Knows(y, Bill))?', '2', 'One per variable.',
       ['y/John.', 'x/Bill.', eq('2 bindings')], check=2)
K.calc('m', 'Ground terms up to depth 3 with one constant A and one unary function F.', '4', 'A, F(A), F(F(A)), F(F(F(A))).',
       ['Depth 0: A. Depth 1: F(A).', 'Depth 2: F(F(A)). Depth 3: F(F(F(A))).', eq('4 terms')], check=4)
K.calc('m', 'Ground terms with 2 constants A, B and one binary function G, with depth at most 1.', '6', 'c + c².',
       ['Depth 0: A, B.', 'Depth 1: G(A, A), G(A, B), G(B, A), G(B, B).', eq('2 + 4 = 6')], check=6)
K.calc('m', 'How many facts are known after forward chaining ends on the crime example (start with 4)?', '8', '4 at the start, 3 in round 1, 1 in round 2.',
       ['Start: American(West), Missile(M1), Owns(Nono, M1), Enemy(Nono, America).', 'Round 1: Weapon(M1), Sells(West, M1, Nono), Hostile(Nono). Round 2: Criminal(West).', eq('4 + 3 + 1 = 8')], check=8)
K.calc('h', 'The resolution proof of Criminal(West) uses how many resolution steps?', '9', 'One step per premise solved, plus the subgoals.',
       ['Steps 1 to 4: the law, American, Weapon rule, Missile.', 'Steps 5 to 7: Sells rule, Missile, Owns. Steps 8 and 9: Hostile rule, Enemy.', eq('9 steps')], check=9)
K.calc('h', 'Unification with the occurs check scans the term each time a variable is bound. Two terms of size 50 with 10 bindings: at most how many term nodes are scanned for occurs checks?', '500', 'Up to the term size per binding.',
       ['Each check scans at most 50 nodes.', '10 bindings.', eq('10 × 50 = 500, which grows like n² for bigger terms')], check=500)
K.calc('h', 'Propositionalising a KB with 10 constants and a rule with 4 variables. How many ground rules?', '10000', '10⁴.',
       ['k = 10, v = 4.', '10 × 10 × 10 × 10.', eq('10,000 ground copies of one rule')], check=10000)
K.calc('x', 'In the style of a Stanford CS221 problem: how many Skolem functions or constants does CNF conversion of ∀x ∃y ∀z ∃w R(x, y, z, w) introduce, and how many arguments does the one for w take?', '2', 'One per ∃ variable. w is inside ∀x and ∀z.',
       ['y becomes F(x): it depends on x only.', 'w becomes G(x, z): it depends on x and z.', eq('2 Skolem functions, and G takes 2 arguments')], check=2)

# ---------------------------------------------------------------- assignments
TERMS = '''
# A variable is a string that starts with a lower case letter. A constant starts with a capital.
# A compound term or atom is a tuple: ("Knows", "John", "x") means Knows(John, x).
def is_var(t):
    return type(t) == str and t[0].islower()
'''
K.assign('subst', 'e', 'Apply a substitution',
         '<p>Write <code>subst(theta, t)</code>: replace every variable in t that is bound in theta, following chains of bindings (if x is bound to y and y to John, x becomes John).</p>',
         TERMS + '''
def subst(theta, t):
    # your code here
    pass
''', [("subst({'x': 'Jane'}, ('Knows', 'John', 'x'))", ('Knows', 'John', 'Jane')),
      ("subst({'y': 'John', 'x': ('Mother', 'y')}, ('Knows', 'y', 'x'))", ('Knows', 'John', ('Mother', 'John'))),
      ("subst({}, 'x')", 'x'),
      ("subst({'x': 'y', 'y': 'A'}, ('P', 'x'))", ('P', 'A'))],
         TERMS + '''
def subst(theta, t):
    if is_var(t) and t in theta:
        return subst(theta, theta[t])
    if type(t) == tuple:
        parts = []
        for a in t:
            parts.append(subst(theta, a))
        return tuple(parts)
    return t
''', 'A bound variable is replaced by subst of its value. A tuple is rebuilt from subst of each part. Anything else stays.', '<p>The second test needs the chain x to Mother(y) to Mother(John).</p>')
K.assign('unify', 'm', 'Unification with the occurs check',
         '<p>Write <code>unify(x, y, theta)</code> as in the textbook. Return the new dictionary of bindings, or None on failure. Use the occurs check. The starter gives is_var.</p>',
         TERMS + '''
def unify(x, y, theta):
    # your code here
    pass
''', [("unify(('Knows', 'John', 'x'), ('Knows', 'John', 'Jane'), {})", {'x': 'Jane'}),
      ("unify(('Knows', 'John', 'x'), ('Knows', 'y', 'Bill'), {})", {'y': 'John', 'x': 'Bill'}),
      ("unify(('Knows', 'John', 'x'), ('Knows', 'x', 'Elizabeth'), {})", None),
      ("unify(('P', 'x'), ('P', ('F', 'x')), {})", None),
      ("unify(('P', 'x', 'x'), ('P', 'A', 'A'), {})", {'x': 'A'})],
         TERMS + '''
def unify(x, y, theta):
    if theta is None:
        return None
    if x == y:
        return theta
    if is_var(x):
        return unify_var(x, y, theta)
    if is_var(y):
        return unify_var(y, x, theta)
    if type(x) == tuple and type(y) == tuple and len(x) == len(y):
        for i in range(len(x)):
            theta = unify(x[i], y[i], theta)
        return theta
    return None

def unify_var(v, t, theta):
    if v in theta:
        return unify(theta[v], t, theta)
    if is_var(t) and t in theta:
        return unify(v, theta[t], theta)
    if occurs(v, t, theta):
        return None
    new = dict(theta)
    new[v] = t
    return new

def occurs(v, t, theta):
    if t == v:
        return True
    if is_var(t) and t in theta:
        return occurs(v, theta[t], theta)
    if type(t) == tuple:
        for a in t:
            if occurs(v, a, theta):
                return True
    return False
''', 'Cases: same term, x is a variable, y is a variable, two tuples of the same length (unify element by element), otherwise fail. In unify_var, follow existing bindings, then do the occurs check, then bind.', '<p>The fourth test needs the occurs check. The last test binds x to A and then checks that the second A agrees.</p>')
K.assign('fcask', 'h', 'Forward chaining with variables',
         '<p>Write <code>fc_ask(facts, rules, query)</code>. facts is a list of ground atoms as tuples. rules is a list of <code>(premises, head)</code> pairs whose atoms may contain variables. Facts and query have no variables. Repeat rounds of forward chaining until the query is known (return True) or a round adds nothing (return False).</p>',
         TERMS + '''
def fc_ask(facts, rules, query):
    # your code here
    pass
''', [("fc_ask([('American', 'West'), ('Missile', 'M1'), ('Owns', 'Nono', 'M1'), ('Enemy', 'Nono', 'America')], "
       "[([('Missile', 'x')], ('Weapon', 'x')), ([('Missile', 'x'), ('Owns', 'Nono', 'x')], ('Sells', 'West', 'x', 'Nono')), "
       "([('Enemy', 'x', 'America')], ('Hostile', 'x')), "
       "([('American', 'x'), ('Weapon', 'y'), ('Sells', 'x', 'y', 'z'), ('Hostile', 'z')], ('Criminal', 'x'))], ('Criminal', 'West'))", True),
      ("fc_ask([('American', 'West'), ('Missile', 'M1')], [([('Missile', 'x')], ('Weapon', 'x'))], ('Criminal', 'West'))", False),
      ("fc_ask([('Parent', 'A', 'B'), ('Parent', 'B', 'C')], [([('Parent', 'x', 'y'), ('Parent', 'y', 'z')], ('Grandparent', 'x', 'z'))], ('Grandparent', 'A', 'C'))", True),
      ("fc_ask([('Parent', 'A', 'B'), ('Parent', 'B', 'C')], [([('Parent', 'x', 'y'), ('Parent', 'y', 'z')], ('Grandparent', 'x', 'z'))], ('Grandparent', 'B', 'C'))", False)],
         TERMS + '''
def match(pattern, fact, theta):
    if len(pattern) != len(fact) or pattern[0] != fact[0]:
        return None
    theta = dict(theta)
    for i in range(1, len(pattern)):
        p = pattern[i]
        f = fact[i]
        if is_var(p):
            if p in theta and theta[p] != f:
                return None
            theta[p] = f
        elif p != f:
            return None
    return theta

def all_matches(premises, facts, theta):
    if len(premises) == 0:
        return [theta]
    out = []
    for f in facts:
        t = match(premises[0], f, theta)
        if t is not None:
            out = out + all_matches(premises[1:], facts, t)
    return out

def fc_ask(facts, rules, query):
    facts = list(facts)
    if query in facts:
        return True
    while True:
        new = []
        for premises, head in rules:
            for theta in all_matches(premises, facts, {}):
                parts = [head[0]]
                for a in head[1:]:
                    parts.append(theta.get(a, a))
                fact = tuple(parts)
                if fact not in facts and fact not in new:
                    new.append(fact)
        if len(new) == 0:
            return False
        facts = facts + new
        if query in facts:
            return True
''', 'Write match(pattern, fact, theta) for one premise against one ground fact. all_matches tries the premises left to right, carrying theta. Each round, add every new head, then check the query.', '<p>Test 1 is the crime example: two rounds. Test 4 asks for a grandparent link that does not exist.</p>')

K.must('UI and EI', 'UI: any ground term, many times. EI: new Skolem constant, once. Propositionalisation: k<sup>v</sup> copies. Semidecidable.')
K.must('Unify', '{x/Jane}, {y/John, x/Bill}, {y/John, x/Mother(John)}, fail for Knows(x, Elizabeth). Occurs check. Standardise apart. MGU.')
K.must('GMP and FC', 'Generalised Modus Ponens with θ. Crime: round 1 Weapon, Sells, Hostile, round 2 Criminal(West). Datalog stops.')
K.must('BC', 'Goal driven, depth first, left to right (Prolog). Left recursion loops. Negation as failure.')
K.must('FOL resolution', 'CNF: remove ⇒, ¬ in, standardise, Skolemise (∃y inside ∀x gives F(x)), drop ∀, distribute. Refutation complete.')

T = K.topic(
    slug='fol-inference', topic='fol-inference', step=(7, 'Logic and knowledge', 'cai-logic', 'Agents that know facts and reason with them: propositional logic, inference rules, resolution, chaining, first order logic and unification.', 'College'),
    title='Inference in first order logic: unification, chaining and resolution', short='FOL inference', badge='7.4', minutes=60,
    lead='Reason with rules that have variables. Reduce first order logic to propositional logic and see why that blows up, then lift inference with unification, prove that Colonel West is a criminal by forward chaining, backward chaining and resolution, and meet Prolog.',
    desc='Universal and existential instantiation, propositionalisation and Herbrand, semidecidability, unification with the occurs check, standardising apart and the most general unifier, Generalised Modus Ponens, forward chaining on the crime example, Datalog and Rete, backward chaining and Prolog, CNF with Skolemisation, first order resolution and its strategies.',
    summary='Instantiation, unification, GMP, forward and backward chaining, and resolution in FOL.',
    keywords=['unification', 'generalised modus ponens', 'forward chaining', 'backward chaining', 'Prolog', 'resolution', 'Skolemisation', 'crime example', 'Datalog'],
    recap='<p>Unification lifts inference rules to FOL. Forward and backward chaining handle definite clauses, resolution handles everything.</p>',
    nb={'unify': 'Unification on the textbook pairs', 'fcfol': 'Forward chaining on the crime example'})
