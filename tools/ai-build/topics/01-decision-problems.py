# Chapter 1.1: decision problems and preference relations. Source: lecture 1 (the decision problem A, X, c and the
# preference relation, weak and strict preference, indifference, the A > B ~ C example, incomplete and cyclic
# preferences, completeness and transitivity, the homework on whether properties pass from weak preference to strict
# preference and indifference, equality against indifference, incompleteness against indifference).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('relation', r'''
# A preference relation is a set of ordered pairs (x, y) meaning "x is at least as good as y"
X = ["A", "B", "C"]
weak = {("A", "A"), ("B", "B"), ("C", "C"), ("A", "B"), ("A", "C"), ("B", "C"), ("C", "B")}

strict = {(x, y) for (x, y) in weak if (y, x) not in weak}
indiff = {(x, y) for (x, y) in weak if (y, x) in weak}

complete = all((x, y) in weak or (y, x) in weak for x in X for y in X)
transitive = all((x, z) in weak for (x, y) in weak for (y2, z) in weak if y == y2)

print("strict  :", sorted(strict))
print("indiff  :", sorted(indiff))
print("complete:", complete, " transitive:", transitive)
''')

K.code('cycle', r'''
# A money pump: an agent with the cycle A > B > C > A pays 1 coin for every swap it likes
better = {("A", "B"), ("B", "C"), ("C", "A")}     # (x, y) means x is strictly better than y
holding, coins = "A", 10
offer = {"A": "C", "B": "A", "C": "B"}            # always offer the item the agent prefers to what it holds
for trade in range(6):
    new = offer[holding]
    if (new, holding) in better:
        holding, coins = new, coins - 1
        print("swap to", new, " coins left:", coins)
print("after 6 swaps the agent holds", holding, "again and has lost", 10 - coins, "coins")
''')

K.lesson('problem', 'What a decision problem is', f'''
<h3>The ice cream counter</h3>
<p>There is a long queue behind you, and the woman behind the counter is holding the scoop in the air. &ldquo;What would you like?&rdquo; In these three seconds something happens in your head that is worth looking at slowly. You see what there is. You imagine what each kind would taste like. You compare. And you say: &ldquo;Pistachio.&rdquo;</p>
<p>Machines have to choose too. A robot vacuum cleaner chooses a direction, a navigation device a street, an advertising program a picture. If one wants them to do it well, one has to be able to say precisely what choosing is. That is what this chapter does, and it needs only three things and one arrow for it.</p>
{fxs(
    fx('A decision problem', '( <i>A</i>, <i>X</i>, <i>c</i>, ⪰ )', 'A is the set of actions you can take. X is the set of outcomes that can happen. c is the map that says which outcome each action leads to. ⪰ is your preference over outcomes.', key=True),
    fx('The consequence map', '<i>c</i> : <i>A</i> → <i>X</i>', 'With certainty, each action leads to exactly one outcome. Later chapters let an action lead to a lottery over outcomes.'),
    fx('Action value', '<i>v</i>(<i>a</i>) = <i>u</i>( <i>c</i>(<i>a</i>) )', 'We like outcomes, not actions. An action is worth whatever its outcome is worth.'))}
<p>What you can do: say &ldquo;pistachio&rdquo;, say &ldquo;lemon&rdquo;, walk away. This is the set of actions, A. What can come out: a cone with green ice cream, a cone with yellow, no cone. These are the outcomes, X. The arrow c says which action leads to which outcome. And then there is the odd sign ⪰, like a &ldquo;greater than&rdquo; with a bend in it. That is your preference: what you like at least as much as something else.</p>
{table(['Part', 'Everyday example', 'AI example'], [
    ['Actions A', 'Go to INOX or go to PVR', 'Move left, right, up or down'],
    ['Outcomes X', 'The film you end up watching', 'The square the robot reaches'],
    ['Consequence c', 'INOX shows Aliens', 'Moving right from (1, 1) reaches (2, 1)'],
    ['Preference ⪰', 'Aliens is better than Casablanca', 'The charging dock is better than the stairs']])}
<p>Why keep action and outcome apart? At the ice cream counter it seems pedantic. If you say &ldquo;pistachio&rdquo;, you get pistachio. But go to the cinema. You do something: go to one cinema or the other. What you get is the film that is on there. You do not have an opinion about walking to the left or to the right. You have an opinion about the films. An action in itself is neither good nor bad. It borrows its value from what comes out of it.</p>
<p>That is a sentence worth keeping: one likes outcomes, and one chooses actions.</p>
<p>Later this difference becomes important, because then one and the same action will sometimes lead to this and sometimes to that. In this chapter everything is still certain. Whoever says &ldquo;pistachio&rdquo; gets pistachio.</p>
{scene('a delivery robot', '<p>A warehouse robot can take the lift, take the ramp or wait. The lift reaches the shelf in 40 seconds, the ramp in 70 seconds, and waiting reaches nothing. Write A = {{lift, ramp, wait}}, X = {{shelf in 40 s, shelf in 70 s, no delivery}}, and c(lift) = shelf in 40 s. Once the robot can rank the three outcomes, picking an action is a lookup.</p>')}
<p>The robot with the shelf shows how far one gets with this. It has three things it can do, and three things that can come out. As soon as somebody has told it which outcome it is to prefer, it does not need any intelligence any more in order to decide. It looks it up. All the difficulty is in the preference. And that is why the rest of the chapter is about it.</p>
''', kw=['decision problem', 'actions', 'outcomes', 'consequence function', 'action value', 'rational agent'])

K.lesson('relations', 'Weak preference, strict preference and indifference', f'''
<h3>At least as good as</h3>
<p>When two people talk about food, they say: &ldquo;I like fish better than meat.&rdquo; Or: &ldquo;I don&rsquo;t mind.&rdquo; These are two different kinds of sentence, and mathematics has a surprisingly clever way of getting both from one.</p>
<p>The one sentence is: &ldquo;x is at least as good as y.&rdquo; It is written x ⪰ y and called weak preference. Weak, because it leaves open whether the two might be equally good.</p>
{fxs(
    fx('Weak preference', '<i>x</i> ⪰ <i>y</i>', 'x is at least as good as y. It allows a tie.', key=True),
    fx('Strict preference', '<i>x</i> ≻ <i>y</i> ⟺ <i>x</i> ⪰ <i>y</i> and not <i>y</i> ⪰ <i>x</i>', 'x is better and the reverse does not hold.', key=True),
    fx('Indifference', '<i>x</i> ∼ <i>y</i> ⟺ <i>x</i> ⪰ <i>y</i> and <i>y</i> ⪰ <i>x</i>', 'Both directions hold, so the two are equally good.', key=True))}
<p>Now ask two questions. Is fish at least as good as meat? Yes. Is meat at least as good as fish? No. Then fish is really better, that is strict preference. If the answer is yes both times, neither is better, that is indifference. And if the answer is no both times? Then you cannot compare them. We will come to that.</p>
<p>So one single kind of question is enough, asked in both directions. You can do this with any friend: &ldquo;Would a walk be at least as good for you as the cinema? And the other way round?&rdquo;</p>
{table(['Relation', 'Pairs it contains'], [
    ['⪰ weak', '(A, A), (B, B), (C, C), (A, B), (A, C), (B, C), (C, B)'],
    ['≻ strict', '(A, B), (A, C)'],
    ['∼ indifference', '(A, A), (B, B), (C, C), (B, C), (C, B)']])}
<p>In the table the sentences have been written as a list of pairs. That looks strange at first. But a preference really is nothing more than a list of all the pairs to which one says &ldquo;yes, at least as good&rdquo;. (A, B) is in it if A is at least as good as B. And (A, A) is in it as well, because everything is at least as good as itself. A machine can store such a list, and that is the reason why we write it like this.</p>
{viz('prefmatrix')}
<p>In the animation each box in the grid stands for a pair. Type in <code>A &gt; B ~ C</code> and look at the filled boxes: seven. Then take the second tip. There nothing has been said about B and C, and two boxes are red. The third is a circle, that will be the important one in a moment. And in the last one somebody does not mind anything at all: everything is filled in, and yet they have no opinion about what is better.</p>
{code('relation')}
<p>The program does exactly the two questions. <code>strict</code> collects the pairs whose reverse is not in the list. <code>indiff</code> those whose reverse is in it. The third line of the output says that this preference is complete and transitive, two words that come up straight away.</p>
{steps('Worked example from the lecture: A ≻ B ∼ C ≻ D', [
    'Start with the reflexive pairs, since every outcome is at least as good as itself: (A, A), (B, B), (C, C), (D, D).',
    'A beats everything below it: (A, B), (A, C), (A, D).',
    'B and C both beat D: (B, D), (C, D).',
    'B and C tie, so both directions go in: (B, C), (C, B).',
    eq('|⪰| = 4 + 3 + 2 + 2 = 11 pairs'),
    'Strict pairs are those whose reverse is missing: (A, B), (A, C), (A, D), (B, D), (C, D), so 5. Indifference pairs are the 4 reflexive ones plus (B, C) and (C, B), so 6.'])}
<p>Go through the example with four things on paper, without looking. First the four with themselves. Then everything that A is at least as good as. Then what is better than D. And then the tie, in both directions, that is what most people forget. Eleven pairs altogether.</p>
{note('Equality and indifference are different ideas. Equality means two things are the same object. Indifference means two different outcomes are judged equally good. Tea and coffee are not equal, but you may be indifferent between them.', 'warn')}
<p>The note points to something small that causes a lot of confusion. &ldquo;I don&rsquo;t mind tea or coffee&rdquo; does not mean that tea is coffee. Two things can be equally good and quite different.</p>
''', kw=['weak preference', 'strict preference', 'indifference', 'relation', 'ordered pairs', 'reflexive'])

K.lesson('rational', 'Completeness and transitivity', f'''
<h3>Two simple requirements</h3>
<p>What would one want to demand of somebody who is to choose sensibly? Not that they have good taste. Whoever likes pineapple on pizza may do so. Only two things: that they can compare, and that they do not go round in a circle.</p>
{fxs(
    fx('Completeness', 'for all <i>x</i>, <i>y</i> ∈ <i>X</i>: &nbsp; <i>x</i> ⪰ <i>y</i> or <i>y</i> ⪰ <i>x</i>', 'You can always compare. You may say better, worse or equally good, but you may not leave a pair unanswered.', key=True),
    fx('Transitivity', '<i>x</i> ⪰ <i>y</i> and <i>y</i> ⪰ <i>z</i> ⟹ <i>x</i> ⪰ <i>z</i>', 'Rankings chain together without contradiction.', key=True),
    fx('Rational preference', 'rational = complete + transitive', 'A rational agent has such a preference and picks an action whose outcome it likes most.'))}
<p>The first is completeness. For every pair you have an answer: this one, that one, or both the same. The second is transitivity. If tea is at least as good as juice, and juice at least as good as water, then tea is at least as good as water. A preference that can do both is called rational here. This word means less in this field than in everyday life. It does not mean clever or selfish. It means: free of gaps and free of circles.</p>
<h3>When somebody cannot say</h3>
<p>You are standing in front of two cars. One is cheap, weak and reliable. The other is expensive, strong and often in the garage. Which one is better? You think, you shrug your shoulders. That is a gap. And it is something different from &ldquo;they&rsquo;re equally good&rdquo;.</p>
<p>There is a nice test for this. Suppose the first car were ten euros cheaper. If the two really were equally good for you, then you would now have to take the first one, for it has become a tiny bit better. If you still cannot decide, they were never equal. You just do not know how much power is worth compared with reliability.</p>
<h3>When somebody goes round in a circle</h3>
<p>And now the more dangerous case. A is better than B. B is better than C. And C is better than A. Each of the three sentences on its own sounds harmless.</p>
<p>But somebody who thinks like that can be milked. They are holding A. &ldquo;Would you like C for A? It only costs one coin.&rdquo; Gladly, C is better. &ldquo;And B for C?&rdquo; &ldquo;And A for B?&rdquo; Then they are holding A again, just as at the beginning, and three coins are missing. And everything can begin again from the beginning.</p>
{code('cycle')}
<p>The program does it six times. Look at the output: after the third and the sixth exchange the agent is holding A, and each time it was satisfied with every single exchange. This is called a money pump. It is the reason why one insists on transitivity. Not because circles are ugly, but because they are expensive.</p>
{steps('Homework 1: if ⪰ is transitive, is ≻ transitive?', [
    'Assume x ≻ y and y ≻ z. Then x ⪰ y and y ⪰ z, so transitivity of ⪰ gives x ⪰ z.',
    'We still need "not z ⪰ x". Suppose instead that z ⪰ x.',
    'From z ⪰ x and x ⪰ y transitivity gives z ⪰ y.',
    'But y ≻ z says z ⪰ y is false. That is a contradiction.',
    eq('So x ≻ z, and strict preference is transitive.')])}
{steps('Homework 2: if ⪰ is transitive, is ∼ transitive?', [
    'Assume x ∼ y and y ∼ z. That gives four facts: x ⪰ y, y ⪰ x, y ⪰ z, z ⪰ y.',
    'Chain x ⪰ y and y ⪰ z to get x ⪰ z.',
    'Chain z ⪰ y and y ⪰ x to get z ⪰ x.',
    eq('Both directions hold, so x ∼ z.')])}
<p>These two are homework tasks from the course, and the way of thinking in them will come up again and again. In the first one assumes the opposite, and shows that it cannot be. In the second one simply chains the sentences together, once forwards and once backwards. Try to say each step in words: &ldquo;If juice were at least as good as tea after all, then...&rdquo;</p>
{table(['Does it carry over from ⪰?', 'To ≻', 'To ∼'], [
    ['Transitivity', 'Yes, proof above', 'Yes, proof above'],
    ['Completeness', 'No. If x ∼ y then neither x ≻ y nor y ≻ x', 'No. If x ≻ y then x ∼ y is false and so is y ∼ x'],
    ['Reflexivity', 'No. x ≻ x never holds', 'Yes. x ⪰ x in both directions']])}
<p>The table sums up what is inherited. If one can compare everything with &ldquo;at least as good&rdquo;, one still cannot compare everything with &ldquo;better&rdquo;. For with a tie neither of the two is better. That is no contradiction, it is only the reason why one begins with the weak sentence.</p>
{deep('Why completeness implies reflexivity', '<p>Completeness says that for every pair x, y at least one of x ⪰ y or y ⪰ x holds. Nothing stops us from choosing y = x. Then the statement reads "x ⪰ x or x ⪰ x", so x ⪰ x. A complete relation is therefore always reflexive. This is why every rational weak preference contains the diagonal pairs (A, A), (B, B) and so on.</p>')}
<h3>How to ask without putting words in somebody&rsquo;s mouth</h3>
<p>If you want to find out somebody&rsquo;s preference, how you ask is important. &ldquo;You like the red one better, don&rsquo;t you?&rdquo; already contains the answer. The clean way uses the one sentence from the second lesson and asks it in both directions. &ldquo;Would the red one be at least as good for you as the blue one? And would the blue one be at least as good as the red one?&rdquo; From the two answers you can read everything. Yes and no means that red is better. No and yes, blue. Twice yes, it does not matter. Twice no, there is a gap, and you should find out what is missing.</p>
<p>With three things there are three pairs, with four six, with ten already 45. The person answering gets tired. That is where the second requirement helps. If somebody has said that red beats blue and blue beats green, one may leave out the question about red and green, provided one trusts in transitivity. In this way one gets by with far fewer questions, just as one sorts a hand of cards without comparing each one with every other. A shop that recommends films to you does precisely this. It has never asked you about every pair. It has concluded.</p>
<p>And that is also where the danger lies. If your answers do contain a circle, the shop has concluded something false from them without noticing. Good programs therefore ask some pairs a second time or check a conclusion now and then. If a contradiction appears, that is no reason to scold the person. It usually means that the question was unclear, or that the person was thinking of something else the second time, of dinner instead of breakfast.</p>
{ladder(
    '<p>To choose well you must be able to compare any two options, and your comparisons must not go round in a circle.</p>',
    '<p>A preference is a set of ordered pairs. Strict preference and indifference are built from weak preference. A rational preference is complete and transitive. Transitivity of ⪰ passes to ≻ and to ∼, but completeness does not.</p>',
    '<p>A complete and transitive relation is a total preorder. Its indifference classes are equivalence classes, and ≻ orders those classes strictly. Dropping completeness gives a partial preorder, which is the starting point of multi criteria decision making and Pareto analysis.</p>',
    '<p>Experiments by Tversky (1969) found intransitive choices in people when options differ slightly on several attributes. Research on regret theory, context dependent preferences and incomplete preference models (Aumann 1962, Bewley 1986) asks how much of rational choice survives once these axioms are weakened.</p>')}
''', kw=['completeness', 'transitivity', 'rational preference', 'money pump', 'cycle', 'incomplete preference', 'homework', 'total preorder'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
<p>Everything that follows in this subject, probabilities, games, negotiations, rests on these two requirements. So it is worth looking at them from close up once more.</p>
{scene('the money pump at a juice stall', '<p>Suppose Riya prefers tea to juice, juice to coffee and coffee to tea. A stall owner hands her tea, then offers juice for a small fee of 1 rupee, then coffee for another rupee, then tea again for a third. Each swap looks good to her, yet after three swaps she holds the same tea and is 3 rupees poorer. Cyclic preferences can be exploited without end, which is why transitivity is treated as a rule of rational choice.</p>')}
{steps('Work it out: is this preference transitive?', ['Riya: tea ≻ juice, juice ≻ coffee, coffee ≻ tea.', 'Transitivity would need tea ≻ coffee from the first two.', 'But she states coffee ≻ tea, so the relation has a cycle.', eq('Not transitive. Each round of the pump costs her 3 rupees.')])}
<p>Riya has said three sentences, and none of them is silly. Perhaps she prefers tea to juice because it is warm, juice to coffee because it is healthier, and coffee to tea because it wakes her up. Each time she has had a different reason. That is the most frequent source of circles, and one does not notice it oneself.</p>
<h3>A second example: the dog from the shelter in Cēsis</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ilze and her daughter Marta drive to the animal shelter in Cēsis on a Saturday. They want a dog. There are three they could imagine: Bruno, Tito and Muris. Ilze has made up her mind to do it sensibly, always comparing two and keeping the better one.</p>
<p>Bruno or Tito? Bruno is calmer, and he is younger too. Tito is only a bit smaller. &ldquo;Bruno,&rdquo; says Marta. Then Tito or Muris? Tito is calmer and smaller, Muris is only younger. &ldquo;Tito.&rdquo; So Bruno is the best, for he beats Tito, and Tito beats Muris. Ilze already takes out her pen for the form.</p>
<p>&ldquo;But compare Bruno with Muris as well,&rdquo; says the woman from the shelter, &ldquo;just to be certain.&rdquo; Ilze does not see what for. But all right. Muris is smaller than Bruno. And younger. Bruno is only calmer. &ldquo;Muris,&rdquo; says Marta. They look at each other. Bruno is better than Tito, Tito better than Muris, and Muris better than Bruno.</p>
<p>&ldquo;One of us has made a mistake,&rdquo; says Ilze. They go through it again. None of the three sentences is wrong. In each comparison they have chosen the one that was ahead on two of three points. It is just that it was a different two every time.</p>
<p>They sit down on a bench in front of the kennels. &ldquo;If we go on like this, we&rsquo;ll be here till the evening,&rdquo; says Marta, &ldquo;and each time we&rsquo;ll take one back and get another.&rdquo; The woman laughs. &ldquo;I&rsquo;ve had people who came three times. Each time they were sure.&rdquo;</p>
<p>Then Ilze says: &ldquo;It&rsquo;s no use to count who&rsquo;s ahead more often. What really matters to us?&rdquo; Marta does not have to think for long. Their flat is on the fourth floor, without a lift. Her grandmother is often there. &ldquo;Calm,&rdquo; she says. &ldquo;Calm is worth more than small and young put together.&rdquo; With that it is over at once. Bruno, then Tito, then Muris. No circle any more. They did not have to know anything more about the dogs. They had to find something out about themselves.</p>
<p>On the drive home Bruno sleeps on the back seat. &ldquo;And if he&rsquo;d been really huge?&rdquo; asks Marta. &ldquo;Then we&rsquo;d have had to say how much calmer is worth how much bigger,&rdquo; says Ilze. &ldquo;That would have taken longer.&rdquo;</p>
<h3>What happens in groups</h3>
{deep('the analysis', '<p>A complete and transitive weak preference is called a weak order. With n options there are n! strict rankings with no ties, but more weak orders, because ties are allowed. For 3 options there are 6 strict rankings and 13 weak orders, for 4 options 24 and 75. These are the ordered Bell (Fubini) numbers. Every weak order can be drawn as a ladder of indifference classes, best class on top.</p>')}
{deep('the research view', '<p>Arrow’s impossibility theorem (1951) shows that even when every person is transitive, a group may not be. Three voters with rankings A B C, B C A and C A B make the majority prefer A to B, B to C and C to A: the Condorcet paradox. In AI this matters for preference learning from many annotators, where pooled human comparisons can cycle and a single reward model cannot fit them all.</p>')}
<p>Ilze&rsquo;s three points are like three voters. Calm, small, young, each has its own order, and each of the orders is perfectly fine. But if they vote on pairs, a circle comes out. That was discovered by the Marquis de Condorcet in the 18th century, and Kenneth Arrow proved in 1951 that no voting procedure can avoid all such trouble. Today this is an everyday problem in AI. If thousands of people judge which of two answers from a chat program is better, their judgements together may contain circles, even if each person on their own is quite consistent.</p>
{note('Completeness does not mean you like every option. It means you can compare any two, possibly by saying you are indifferent.', 'warn')}
<h3>What a machine makes of it</h3>
<p>Back to the robot with its shelf. It has no taste of its own. Somebody has to write its preference into it, and this somebody makes mistakes. Suppose they tell it: &ldquo;Arriving quickly is better than arriving slowly. Not bumping into anybody is better than bumping into somebody.&rdquo; And they forget to say what is worse, being slow or bumping into somebody. Now there is a gap in the list, and the robot stands in front of an old lady in the corridor and has no answer. What happens then depends on chance, on which line of the program comes first.</p>
<p>With a circle it is even stranger. The robot goes to the left because left is better than waiting, then waits because waiting is better than the right, then goes to the right because the right is better than the left. From outside it looks as if it were dancing. The two requirements are therefore not a matter of taste for philosophers. They are a checklist that one can go through before switching a machine on: has every pair got an answer? Is there a circle anywhere? A computer checks both in a fraction of a second, exactly as the program in the second lesson does.</p>
<h3>A wrong belief: &ldquo;I don&rsquo;t mind&rdquo; and &ldquo;I don&rsquo;t know&rdquo; are the same</h3>
<p>Both end with a shrug. But whoever does not mind can let somebody else decide and will be satisfied with either. Whoever does not know may be unhappy afterwards. A program that confuses the two does damage. If it asks a customer &ldquo;A or B?&rdquo; and the customer does not answer, it should not write down &ldquo;equally good&rdquo;. It should ask what is missing.</p>
<h3>What you should take with you</h3>
<p>A decision problem consists of what one can do, what can come out, the arrow between the two and a preference. One likes outcomes and chooses actions. From the single sentence &ldquo;at least as good as&rdquo; one gets &ldquo;better&rdquo; and &ldquo;equally good&rdquo; by asking in both directions. A preference is called rational if it has no gaps and no circles. Whoever has a gap cannot choose. Whoever has a circle can be milked.</p>
<p>Something for today: write down five things you like to eat, and have somebody ask you about all ten pairs in a mixed-up order. Look for a circle afterwards. If you find one, find out for which reason you decided each time.</p>
''', kw=['money pump', 'weak order', 'Condorcet paradox', 'Arrow theorem', 'preference learning'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In a decision problem (A, X, c, ⪰), what does c do?', ['Ranks the outcomes', 'Maps each action to its outcome', 'Lists the actions', 'Measures cost in money'], 1,
       'c stands for consequence.', 'c : A → X tells you which outcome each action produces.')
K.quiz('e', 'What does x ⪰ y mean?', ['x is strictly better than y', 'x is at least as good as y', 'x equals y', 'x cannot be compared with y'], 1,
       'The bar under the symbol allows a tie.', 'Weak preference allows x to be better than or equally good as y.')
K.quiz('e', 'Which two properties make a preference rational in this course?', ['Completeness and transitivity', 'Symmetry and transitivity', 'Continuity and convexity', 'Reflexivity and symmetry'], 0,
       'One is about comparing, one about chaining.', 'Rational preference = complete + transitive.')
K.quiz('e', 'Utility is assigned to', ['Actions', 'Outcomes', 'Agents', 'Probabilities'], 1,
       'You enjoy what you receive.', 'Utility is given to outcomes, and an action is valued through its outcome: v(a) = u(c(a)).')
K.quiz('m', 'You cannot rank two cars that differ in price, power and reliability. Which property fails?', ['Transitivity', 'Completeness', 'Reflexivity', 'None, this is indifference'], 1,
       'Can you compare them at all?', 'No comparison in either direction is incompleteness. Indifference would mean you judge them equal.')
K.quiz('m', 'A ≻ B, B ≻ C and C ≻ A. What is wrong?', ['It is incomplete', 'It is not transitive', 'Nothing', 'It is not reflexive'], 1,
       'Chain the first two.', 'Transitivity would force A ≻ C, but the agent says C ≻ A. The cycle has no best element.')
K.quiz('m', 'If ⪰ is complete, must ≻ be complete?', ['Yes', 'No, a tie x ∼ y gives neither x ≻ y nor y ≻ x', 'Only for finite X', 'Only when ⪰ is transitive'], 1,
       'Think about a tie.', 'Ties are compared by ⪰ but by neither direction of ≻.')
K.quiz('m', 'If ⪰ is transitive, is ∼ transitive?', ['Yes', 'No', 'Only for three outcomes', 'Only if ⪰ is complete'], 0,
       'Chain both directions.', 'x ∼ y and y ∼ z give x ⪰ z and z ⪰ x, so x ∼ z.')
K.quiz('h', 'For X = {A, B, C, D} with A ≻ B ∼ C ≻ D, how many pairs are in ⪰?', ['8', '10', '11', '16'], 2,
       'Reflexive pairs, pairs from A, pairs to D, and the tie.', '4 reflexive + 3 from A + 2 to D + 2 for the tie = 11.')
K.quiz('h', 'Why does every complete relation contain (x, x) for all x?', ['By definition of a set', 'Completeness with y = x gives x ⪰ x', 'Because of transitivity', 'It does not have to'], 1,
       'Apply completeness to one outcome.', 'Choosing y = x in "x ⪰ y or y ⪰ x" gives x ⪰ x.')
K.quiz('h', 'An agent with a preference cycle can be exploited by', ['A money pump', 'A lottery', 'A discount factor', 'A mixed strategy'], 0,
       'Trading in circles.', 'Each swap looks like an improvement, yet the agent ends where it started having paid every time.')
K.quiz('x', 'A complete and transitive relation is called', ['A total preorder', 'An equivalence relation', 'A strict partial order', 'A lattice'], 0,
       'It can have ties.', 'It is total (complete) and a preorder (reflexive and transitive). The ties form equivalence classes.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'X = {A, B, C} with A ≻ B, A ≻ C and B ∼ C. How many pairs are in the weak relation ⪰?', '7', 'Reflexive pairs, plus A over each, plus the tie both ways.',
       ['Reflexive pairs: (A, A), (B, B), (C, C), so 3.', 'A over B and A over C, so 2.', 'B ∼ C gives (B, C) and (C, B), so 2.', eq('|⪰| = 3 + 2 + 2 = 7')], check=7)
K.calc('e', 'For the same example, how many pairs are in the strict relation ≻?', '2', 'Keep only the pairs whose reverse is missing.',
       ['Reflexive pairs have their reverse (themselves), so drop them.', '(B, C) and (C, B) reverse each other, so drop them.', eq('≻ = {(A, B), (A, C)}, so 2 pairs')], check=2)
K.calc('e', 'X has 4 outcomes. How many unordered pairs must a complete preference compare, not counting an outcome with itself?', '6', 'Choose 2 from 4.',
       ['Each pair of different outcomes needs an answer.', 'The number of such pairs is C(4, 2).', eq('C(4, 2) = 4 × 3 ÷ 2 = 6')], check=6)
K.calc('m', 'For A ≻ B ∼ C ≻ D, how many pairs are in ∼?', '6', 'Reflexive pairs plus the tie.',
       ['Reflexive pairs: 4.', 'B ∼ C gives (B, C) and (C, B).', eq('|∼| = 4 + 2 = 6')], check=6)
K.calc('m', 'A complete relation on n outcomes contains at least how many ordered pairs? Find it for n = 5.', '15', 'Reflexive pairs plus at least one direction of every other pair.',
       ['Each outcome is compared with itself: n pairs.', 'Each unordered pair of different outcomes needs at least one direction: n(n − 1)/2 pairs.', 'For n = 5: 5 + 10.', eq('minimum |⪰| = 15')], check=15)
K.calc('m', 'A strict ranking of 5 outcomes with no ties contains how many pairs in ⪰?', '15', 'No ties means each unordered pair appears once.',
       ['Reflexive pairs: 5.', 'Every unordered pair appears in exactly one direction: C(5, 2) = 10.', eq('|⪰| = 5 + 10 = 15')], check=15)
K.calc('m', 'If all 5 outcomes are tied, how many pairs are in ⪰?', '25', 'Every ordered pair is in.',
       ['Every outcome is at least as good as every other.', 'So every ordered pair (x, y) belongs to ⪰.', eq('|⪰| = 5 × 5 = 25')], check=25)
K.calc('h', 'An agent with the cycle A ≻ B ≻ C ≻ A pays 2 coins per swap. How many coins are lost after 3 full trips round the cycle?', '18', 'One trip is 3 swaps.',
       ['One trip round the cycle: 3 swaps.', 'Three trips: 9 swaps.', eq('loss = 9 × 2 = 18 coins'), 'The agent holds the same item it started with.'], check=18)
K.calc('h', 'How many of the 2⁴ = 16 possible relations on X = {A, B} are complete?', '3', 'Reflexive pairs must be in, and at least one of (A, B), (B, A).',
       ['(A, A) and (B, B) must be in, which fixes 2 of the 4 pairs.', 'Of (A, B) and (B, A), at least one must be in: 3 choices out of 4.', eq('3 complete relations: A ≻ B, B ≻ A, A ∼ B')], check=3)
K.calc('h', 'A preference on n = 4 outcomes is a strict ranking. How many strict pairs does ≻ contain?', '6', 'Every unordered pair of different outcomes is strict.',
       ['No ties, so every pair of different outcomes is strictly ranked.', 'Each unordered pair gives exactly one strict ordered pair.', eq('|≻| = C(4, 2) = 6')], check=6)
K.calc('x', 'How many complete and transitive relations (weak orders) exist on 3 outcomes?', '13', 'Count rankings with ties by how many tied groups there are.',
       ['3 groups, all strict: 3! = 6.', '2 groups: choose which pair ties (3 ways) and whether the pair is on top or bottom (2 ways), so 6.', '1 group, all tied: 1.', eq('6 + 6 + 1 = 13 weak orders'), 'These are the ordered Bell (Fubini) numbers 1, 3, 13, 75, 541.'], check=13)

# ---------------------------------------------------------------- assignments
K.assign('props', 'e', 'Check a preference relation',
         '<p>Write <code>is_rational(X, weak)</code>. X is a list of outcomes and weak is a set of pairs (x, y) meaning x ⪰ y. Return True only if the relation is complete and transitive.</p>',
         '''
def is_rational(X, weak):
    # your code here
    pass
''', [("is_rational(['A', 'B', 'C'], {('A','A'),('B','B'),('C','C'),('A','B'),('A','C'),('B','C'),('C','B')})", True),
      ("is_rational(['A', 'B'], {('A','A'),('B','B')})", False),
      ("is_rational(['A', 'B', 'C'], {('A','A'),('B','B'),('C','C'),('A','B'),('B','C'),('C','A')})", False)],
         '''
def is_rational(X, weak):
    complete = all((x, y) in weak or (y, x) in weak for x in X for y in X)
    transitive = all((x, z) in weak for (x, y) in weak for (y2, z) in weak if y == y2)
    return complete and transitive
''', 'Completeness checks every pair of X. Transitivity checks every chain (x, y), (y, z).',
         '<p>The second relation leaves A and B unranked, so it is incomplete. The third is the cycle from the lecture.</p>')
K.assign('split', 'm', 'Split weak preference into strict and indifferent',
         '<p>Write <code>split(weak)</code> that returns a pair (number of strict pairs, number of indifference pairs) for the weak relation given as a set of pairs.</p>',
         '''
def split(weak):
    # your code here
    pass
''', [("split({('A','A'),('B','B'),('C','C'),('A','B'),('A','C'),('B','C'),('C','B')})", [2, 5]),
      ("split({('A','A'),('B','B'),('C','C'),('D','D'),('A','B'),('A','C'),('A','D'),('B','D'),('C','D'),('B','C'),('C','B')})", [5, 6])],
         '''
def split(weak):
    strict = [p for p in weak if (p[1], p[0]) not in weak]
    indiff = [p for p in weak if (p[1], p[0]) in weak]
    return [len(strict), len(indiff)]
''', 'A pair is strict when its reverse is not in the set, and indifferent when it is.',
         '<p>These are the two examples from lecture 1: A ≻ B ∼ C and A ≻ B ∼ C ≻ D.</p>')

K.must('Decision problem', '(A, X, c, ⪰): actions, outcomes, consequence map c : A → X, preference. Utility goes on outcomes, v(a) = u(c(a)).')
K.must('Three relations', 'Weak x ⪰ y. Strict x ≻ y means x ⪰ y and not y ⪰ x. Indifference x ∼ y means both directions.')
K.must('Rationality', 'Complete (every pair compared) plus transitive (rankings chain). Cycles have no best element and allow a money pump.')
K.must('What carries over', 'Transitivity of ⪰ passes to ≻ and ∼. Completeness does not pass to either.')
K.must('Indifference is not incompleteness', 'Indifferent: equally good. Incomplete: cannot compare. Equality: the same object.')

T = K.topic(
    slug='decision-problems', topic='decision-problems', step=(1, 'Rational choice', 'aai-choice', 'Turn choice into mathematics: preferences, utility functions and picking the best action when outcomes are certain.', 'School and college'),
    title='Decision problems and preferences', short='Preferences', badge='1.1', minutes=40,
    lead='Write any choice as actions, outcomes and a preference, learn the three preference relations, and see why rational preferences must be complete and transitive.',
    desc='The decision problem (A, X, c, ⪰), weak and strict preference, indifference written as sets of pairs, incomplete and cyclic preferences, completeness and transitivity, the money pump, and the lecture 1 homework proofs.',
    summary='Decision problems, the three preference relations, completeness, transitivity, cycles and what carries over from weak to strict preference.',
    keywords=['decision problem', 'preference relation', 'weak preference', 'strict preference', 'indifference', 'completeness', 'transitivity', 'rationality'],
    recap='<p>A decision problem lists actions, outcomes, the map between them and a preference. A rational preference can compare any two outcomes and never goes round in a circle.</p>')
