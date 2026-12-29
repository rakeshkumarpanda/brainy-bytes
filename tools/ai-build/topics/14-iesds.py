# Chapter 5.2: iterated elimination of strictly dominated strategies. Source: lecture 6 (why common knowledge lets us
# eliminate repeatedly, the blue eyed islanders, the IESDS algorithm and the two slide 9 corrections, the Marketing
# War to {M, H}, the slide 11 game cell by cell giving (U, L) = (4, 3) via C, then M and D, then R, self enforcement and
# Pareto of (U, L), theorems 5 to 8 with proofs, weak elimination depending on order, the report card) and lecture 5
# (section 8, practice problem E giving (Y, P) = (6, 7)), with practice problems D2, D3 and D7 from the lecture 6 notes.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('iesds', r'''
# IESDS on the slide 11 game: delete every strictly dominated row and column each round
G = {"U": {"L": (4, 3), "C": (5, 1), "R": (6, 2)},
     "M": {"L": (2, 1), "C": (8, 4), "R": (3, 6)},
     "D": {"L": (3, 0), "C": (9, 6), "R": (2, 8)}}
rows, cols = ["U", "M", "D"], ["L", "C", "R"]
k = 0
while True:
    dr = [r for r in rows if any(all(G[o][c][0] > G[r][c][0] for c in cols) for o in rows if o != r)]
    dc = [c for c in cols if any(all(G[r][o][1] > G[r][c][1] for r in rows) for o in cols if o != c)]
    if not dr and not dc:
        break
    k += 1
    print("round", k, "delete rows", dr, "columns", dc)
    rows = [r for r in rows if r not in dr]
    cols = [c for c in cols if c not in dc]
print("survivors:", rows, cols)
''')

K.lesson('why', 'Why we may eliminate again and again', f'''
<h3>Crossing out and looking again</h3>
<p>Do you know puzzles in which one has to find a number in each box, and each number may only occur once per row? You find one box, fill it in, and suddenly another box is clear that was completely open before. The first find has made the second one possible. You go round and round until there is nothing left.</p>
<p>The same thing works with games. In the last chapter we crossed out what is dominated. But as soon as a row is gone, the table is smaller. And in a smaller table something can be dominated that was not so before, because the one case that had saved it no longer exists. So: cross out, look again, cross out, look again. The full name is iterated elimination of strictly dominated strategies, IESDS for short. Iterated only means: again and again.</p>
<h3>What one has to know about the others</h3>
<p>For the first crossing out I only need to be sensible myself. For the second I need something more.</p>
{table(['Layer', 'Reasoning on the slide 11 game'], [
    ['0', 'Player 2 is rational, so she never plays column C (R beats it)'],
    ['1', 'Player 1 knows player 2 is rational, so he ignores C. In the smaller game M and D become dominated'],
    ['2', 'Player 2 knows player 1 knows she is rational, so she expects only row U. Now R is dominated'],
    ['k', 'Each round of elimination uses one more layer of "I know that you know that…"']])}
<p>Read the table like a story. She will not play C, for she is not silly. I know that she is not silly, so I can act as if C did not exist. Then two of my rows are silly. She knows that I know it, so she expects only my first row. With each round a further &ldquo;I know that you know&rdquo; is added. That is why the method is weaker than the one from the last chapter. There it was enough to be sensible oneself. Here one has to trust in the good sense of the others, and in their trust in mine.</p>
{fxs(
    fx('IESDS, round k', '<i>DS</i><sub><i>i</i></sub><sup><i>k</i></sup> = {{ <i>s</i><sub><i>i</i></sub> ∈ <i>S</i><sub><i>i</i></sub><sup><i>k</i></sup> : some <i>s</i>′<sub><i>i</i></sub> ∈ <i>S</i><sub><i>i</i></sub><sup><i>k</i></sup> beats it against every <i>s</i><sub>−<i>i</i></sub> ∈ <i>S</i><sub>−<i>i</i></sub><sup><i>k</i></sup> }}', 'Compare only against strategies that still survive.', key=True),
    fx('Update', '<i>S</i><sub><i>i</i></sub><sup><i>k</i>+1</sup> = <i>S</i><sub><i>i</i></sub><sup><i>k</i></sup> ∖ <i>DS</i><sub><i>i</i></sub><sup><i>k</i></sup>', 'Remove the elements. Stop when no player has a dominated strategy. Every profile of survivors is a prediction.', key=True))}
<p>The formulas say nothing more than this. In round k look at what is still there, collect everything that is beaten, and remove it. Important are the words &ldquo;still there&rdquo;, on both sides. The one that beats must still be in the game, and the cases in which one compares must still be there too.</p>
{note('Two small slip ups on slide 9: the dominator must range over the current set Sᵢᵏ, and the update is Sᵢᵏ minus DSᵢᵏ, not minus a set that contains DSᵢᵏ. Slide 6 also says "strictly" where it means "weakly" in two places. The formulas are the correct part.', 'tip')}
{scene('the blue eyed islanders', '<p>Islanders must leave on the night they work out that their own eyes are blue. A visitor announces "at least one of you has blue eyes". Everyone already knew it, yet the announcement makes it common knowledge, and with k blue eyed people all leave on night k. Each night peels off one layer of "knows that knows", just like each round of IESDS. In "guess two thirds of the average" experiments, real people stop after one to three layers, which is why predictions needing many rounds are less reliable in practice.</p>')}
<p>The islanders are a famous puzzle, and it gives one a headache. The strange thing about it is that the visitor says something that everybody already knew. Nevertheless something happens. For before it nobody was sure that everybody else knew that everybody knew. Each night that nothing happens is itself a piece of news: &ldquo;So there isn&rsquo;t only one.&rdquo; In the same way each round of crossing out is a piece of news about what the others are thinking.</p>
''', kw=['IESDS', 'common knowledge of rationality', 'layers of reasoning', 'algorithm', 'blue eyed islanders', 'guess two thirds'])

K.lesson('slide11', 'Worked examples: the Marketing War and slide 11', f'''
<h3>The marketing war</h3>
{steps('Marketing War (slide 10)', [
    'Round 1: M ▷₁ L (8 &gt; 6, 4 &gt; 2, 1 &gt; 0) and by symmetry M ▷₂ L. Delete row L and column L together.',
    'Round 2 on {{M, H}}: against M, 4 &gt; 3, but against H, 1 &lt; 2. No domination for either player.',
    eq('Survivors {{M, H}} × {{M, H}}: four profiles. IESDS says "nobody goes low" but no more'),
    'Among the four, only (M, M) and (H, H) are self enforcing. Finding them needs Nash equilibrium.'])}
<p>For both companies going &ldquo;low&rdquo; is beaten. In round 1 it goes for both at the same time. And then? M against H: 4 against 3, but 1 against 2. Stop. Four boxes remain. The method says honestly: &ldquo;Nobody goes low. I don&rsquo;t know any more.&rdquo; That is less than one would like, but it is something, and it is certain.</p>
<h3>The game that dissolves completely</h3>
<p>Now comes the example that is worth copying onto a sheet of paper. Really copy it. Take a pencil and cross things out as you read.</p>
{table(['Slide 11 game', 'L', 'C', 'R'], [['U', '4, 3', '5, 1', '6, 2'], ['M', '2, 1', '8, 4', '3, 6'], ['D', '3, 0', '9, 6', '2, 8']])}
{steps('Slide 11, cell by cell', [
    'Round 1, player 1: U is best against L (4) and D is best against C (9), so neither can be dominated. M is beaten by U against L but wins against C, so nothing goes.',
    'Round 1, player 2: R = (2, 6, 8) against C = (1, 4, 6): 2 &gt; 1, 6 &gt; 4, 8 &gt; 6, so R ▷₂ C. Delete C. One dominator is enough.',
    'Round 2, player 1 against L and R only: U = (4, 6) beats M = (2, 3) and D = (3, 2). Delete M and D.',
    'Round 3, player 2 with only row U: L gives 3, R gives 2. Delete R.',
    eq('IESDS equilibrium (U, L) with payoffs (4, 3). Order: C, then M and D, then R')])}
<p>Do you see how one thing leads to another? At the beginning player 1 had nothing to cross out. D was even the best answer to C with 9. Only when C had gone did D suddenly look poor. D had been living off a column that no sensible person would have chosen.</p>
{viz('iesds')}
<p>In the animation this happens step by step, and next to it you see which numbers have just been compared. Let it run once, then stop it after the first step and look for the next deletion yourself. In the third tip the order is changed. It ends in the same place.</p>
{code('iesds')}
<p>The program does exactly this in a loop. <code>dr</code> are the rows that are beaten, <code>dc</code> the columns. If both are empty, it stops. It prints three rounds, and what remains is U and L with 4 and 3.</p>
<p>In this game nobody had a dominant possibility. The method from the last chapter would have shrugged its shoulders. This one finds a single box. But is it a good box? (D, C) would have been 9 and 6, more than twice as much for both. The two never get there. She would switch from C to R at once, for 8 instead of 6, and he knows it.</p>
{steps('Lecture 5 practice problem E', [
    'Round 1: Z is dominated by Y for firm A (6 &gt; 1, 5 &gt; 0, 2 &gt; 0). Delete Z.',
    'Round 2: with rows X and Y, R is dominated by P for firm B (3 &gt; 1, 7 &gt; 0). Delete R.',
    'Round 3: with columns P and Q, X is dominated by Y (6 &gt; 4, 5 &gt; 3). Delete X.',
    eq('Round 4: in row Y, P gives 7 against Q\'s 6. IESDS gives (Y, P) = (6, 7)')])}
<p>Do this third one completely on your own first. Four rounds, each time only one deletion. If you have got it right, the last remaining box is (Y, P).</p>
''', kw=['Marketing War', 'slide 11', 'worked example', 'self enforcing', 'practice problem E', 'Pareto dominated equilibrium'])

K.lesson('theorems', 'Theorems about IESDS', f'''
<h3>Four things one can rely on</h3>
{table(['Theorem', 'Statement'], [
    ['5', 'If a strict dominant strategy equilibrium exists, IESDS leaves exactly it after one round'],
    ['6', 'Every Nash equilibrium survives IESDS'],
    ['7', 'In a finite game, if IESDS leaves one profile, it is the unique Nash equilibrium'],
    ['8', 'For strict dominance in finite games, the order of deletion does not change the survivors (Gilboa, Kalai and Zemel 1990)']])}
<p>The first says: this method can do everything that the one from the last chapter can do. The others have to do with a word that has not been defined properly yet.</p>
{fxs(fx('Nash equilibrium (preview)', '<i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>*, <i>s</i>*<sub>−<i>i</i></sub>) ≥ <i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>, <i>s</i>*<sub>−<i>i</i></sub>) for every <i>i</i> and every <i>s</i><sub><i>i</i></sub>', 'No player gains by a unilateral deviation. The course defines it fully in later lectures.', key=True))}
<p>The Nash equilibrium is a box that holds together by itself: nobody gains anything by changing alone. You have already clicked on such boxes. The course will come to it in detail later. For now one connection is enough: crossing out never throws away such a box.</p>
{steps('Proof of theorem 6: Nash equilibria are never deleted', [
    'Suppose some part of a Nash equilibrium s* is deleted. Let round k be the first time, and sᵢ* the strategy deleted.',
    'Before round k nothing of s* was deleted, so s*₋ᵢ is still available in round k.',
    'Deletion means some s′ᵢ beats sᵢ* against every surviving s₋ᵢ, in particular against s*₋ᵢ.',
    'So vᵢ(s′ᵢ, s*₋ᵢ) &gt; vᵢ(sᵢ*, s*₋ᵢ), and player i gains by deviating from s*.',
    eq('That contradicts s* being a Nash equilibrium.')])}
<p>The proof goes like this. Suppose some part of a stable box were crossed out, and look at the first time this happens. Then all the others from this box are still there. If it is crossed out, there is something better, in every case, also in the case that the others play this stable box. But then the person would have had a reason to switch, and the box was not stable. That contradicts it.</p>
<h3>Strict is safe, weak is dangerous</h3>
<p>Now to a trap. Could one not cross out the weakly dominated ones as well? They are never better, after all.</p>
{table(['Order game', 'L', 'R'], [['T', '1, 1', '0, 0'], ['M', '1, 1', '2, 1'], ['B', '0, 0', '2, 1']])}
{steps('Two orders, two answers', [
    'M weakly dominates both T and B for player 1.',
    'Delete T first: on rows M and B, R = (1, 1) weakly beats L = (1, 0). Delete L. Payoff (2, 1).',
    'Delete B first: on rows T and M, L = (1, 1) weakly beats R = (0, 1). Delete R. Payoff (1, 1).',
    eq('Different orders give different predictions, one reason the course uses strict dominance')])}
<p>The same game, the same rule, and depending on where one begins, a different result comes out. First T, then one ends up at 2 and 1. First B, then at 1 and 1. A method whose answer depends on who picks up the pencil first is not a good judge. With strict crossing out this cannot happen, and that is why the course uses only that.</p>
{viz('iesds', pre='weak', mode='weak', order='first')}
<p>In the animation choose the fourth tip and then change the order. You see how the two ways separate after the first step already.</p>
{table(['Property', 'IESDS', 'Why'], [
    ['Existence', 'Holds', 'A finite strict partial order always has an undominated element'],
    ['Uniqueness', 'Fails', 'Marketing War leaves four profiles, RPS deletes nothing'],
    ['Stronger than DSE', 'Yes', 'Finds any DSE in one round and solves slide 11, which has none'],
    ['Needs', 'Common knowledge', 'One more layer of "knows that knows" per round'],
    ['Pareto optimal', 'Fails', 'Slide 11 ends at (4, 3), dominated by (9, 6)']])}
{deep('Proof idea of theorem 8, order independence', '<p>Removing the opponents\' strategies only shrinks the list of s₋ᵢ to check, so a strategy strictly dominated in a game stays strictly dominated in every smaller game that keeps its dominator. If the dominator was deleted first, its own dominator takes over, by transitivity, and that chain ends at a survivor because the game is finite. So a deletion can be postponed but never lost, and every maximal sequence of deletions ends at the same sets. With weak dominance a tie can make the replacement fail, which is exactly what the order game shows.</p>')}
<p>The box explains why the order does not matter with strict domination. If something is beaten, it stays beaten, even if one waits. Removing other things only makes the number of cases smaller, and fewer cases cannot save it. And if the one that beats it goes first, then because something even better has beaten that one, and that one takes over.</p>
<h3>Keeping the paper tidy</h3>
<p>Many people understand the method and still lose points, because their paper looks like a battlefield after three rounds. So do not cross out in the original table. For each round write one line with four things: round, who, what goes, and why. &ldquo;Round 1. Player 2. C goes. R beats it: 2 > 1, 6 > 4, 8 > 6.&rdquo; Then draw the smaller table anew. This costs one minute per round and saves you from comparing with a number that is no longer there.</p>
<p>And after each round begin with both players again. This is the point where most people stop too early. They have crossed out a row, look at the rows once more, find nothing and write &ldquo;finished&rdquo;. But it is precisely the disappearance of a row that can bring down a column. The method is finished only when one has looked at rows and columns and found nothing in either.</p>
<p>At the end write down what is left, as sets and as a result in words: &ldquo;The survivors are U for player 1 and L for player 2, so the prediction is (U, L) with payoffs 4 and 3.&rdquo; If more than one box is left, say that too. &ldquo;The method does not decide between these four&rdquo; is a complete and correct answer, not an admission of weakness.</p>
{ladder(
    '<p>Cross out the choices nobody sensible would make, then look again: with fewer options left, more choices become silly. Keep going until nothing more can be crossed out.</p>',
    '<p>IESDS deletes all strictly dominated strategies, compared only within the current game, round after round. Slide 11 ends at (U, L) = (4, 3). Strict IESDS is order independent, always leaves something, finds any DSE, and keeps every Nash equilibrium. Weak IESDS depends on order.</p>',
    '<p>With mixed strategy domination, IESDS gives the rationalizable strategies in two player games (Bernheim 1984, Pearce 1984). Rationalizability is exactly what common knowledge of rationality implies, a weaker prediction than Nash equilibrium.</p>',
    '<p>Level k and cognitive hierarchy models (Stahl and Wilson, Camerer, Ho and Chong 2004) replace common knowledge with a small number of reasoning steps and fit laboratory data better. In AI, iterated best response and double oracle methods for large games are computational relatives of iterated elimination.</p>')}
''', kw=['theorems', 'Nash equilibrium preview', 'order independence', 'weak elimination', 'rationalizability', 'report card', 'level k'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('guess two thirds of the average', '<p>Everyone in a class writes a number from 0 to 100. The winner is closest to two thirds of the class average. No one should write more than 66.7, since two thirds of any average is at most that. If everyone knows this, no one should write more than 44.4, and so on.</p>')}
{steps('Work it out: the bound after k rounds of elimination', ['Round 1: guesses above 100 × 2/3 = 66.67 are dominated.', 'Round 2: above 100 × (2/3)² = 44.44.', 'After k rounds the bound is 100 × (2/3)<sup>k</sup>.', eq('After 5 rounds: 100 × 32 ÷ 243 = 13.17, and in the limit 0')])}
<p>This is the most famous thinking game of this kind. Everybody writes down a number from 0 to 100, and whoever is closest to two thirds of the average wins. Think briefly: which number would you write?</p>
<p>Above 66.7 makes no sense. If everybody knows this, nothing above 44.4 makes any. If everybody knows that everybody knows this, nothing above 29.6. And so on, down to 0. Following the method, everybody writes 0. We will now see whether they do.</p>
<h3>A second example: the school festival in Udupi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the summer festival of a school in Udupi the maths teacher, Kavya, has a stall. On the board it says: &ldquo;Write a number from 0 to 100. Whoever is closest to two thirds of the average wins a basket of mangoes.&rdquo; Forty people take part, parents, pupils, the caretaker. Kavya writes down a number herself, outside the competition, only for fun. She writes 0. She teaches this after all.</p>
<p>Her mother, who sells jasmine garlands at the gate, asks: &ldquo;What do I have to do?&rdquo; Kavya explains it to her. Her mother looks at the people in the queue. &ldquo;They don&rsquo;t look as if they&rsquo;re thinking for long,&rdquo; she says. &ldquo;They&rsquo;ll write something in the middle. 40 perhaps.&rdquo; She writes 25.</p>
<p>When the slips are counted, the average is 36. Two thirds of it are 24. Her mother gets the mangoes. Kavya is furthest away of all those who have thought about it. &ldquo;But 0 is right,&rdquo; she says. &ldquo;For whom?&rdquo; asks her mother and takes a mango out of the basket.</p>
<p>Kavya wants to know now. She writes the result on the board, average 36, winning number 24, and lets the same people play again. There is murmuring in the queue. One father says to his son: &ldquo;If they all write 24 now, then...&rdquo; This time the average is 21, and 14 wins. The third time it is 9, and 6 wins. A girl of about twelve wins it. Kavya asks her how she did it. &ldquo;I thought about what the others were thinking,&rdquo; says the girl, &ldquo;and then I went one further. But not two. Two is too many.&rdquo;</p>
<p>In the fifth round there are nearly only zeros and ones left. And one hundred. The caretaker wrote it. &ldquo;I wanted to see your face,&rdquo; he says.</p>
<p>In the evening mother and daughter carry the stall home together. &ldquo;So in the end you were right,&rdquo; says her mother. &ldquo;After five times,&rdquo; says Kavya. &ldquo;The first time I&rsquo;d have had to know how far they think. I was only calculating how far one can think.&rdquo; Her mother gives her the last mango. &ldquo;That&rsquo;s what I do all day at the gate.&rdquo;</p>
<h3>How far people think</h3>
{deep('the analysis', '<p>For strict dominance the order of elimination does not matter: every order reaches the same surviving set. Any Nash equilibrium survives the process, so if exactly one profile survives it is the unique equilibrium. For weak dominance neither statement holds in general, which is why exam questions specify strict elimination.</p>')}
{deep('the research view', '<p>In real experiments (Nagel 1995) average guesses cluster near 33 and 22, one or two rounds of reasoning, not 0. Level-k and cognitive hierarchy models capture this limited depth, and researchers now use the same game to test how many reasoning steps large language model agents perform.</p>')}
<p>In experiments the averages really are like those in Udupi at the beginning. Most people think one or two steps ahead and then stop. That is not stupidity. If the others only think two steps ahead, it is a mistake to think ten. That is why one gives players in such studies a level. Level 0 guesses. Level 1 answers level 0. Level 2 answers level 1. The girl at the stall described it perfectly.</p>
<p>Today the same game is also played with language models in order to see how many steps they think, and whether they adapt when they are told who they are playing with.</p>
{note('IESDS does not always leave one outcome. In many games, such as the restaurant game, nothing is dominated and every strategy survives.', 'warn')}
<h3>Crossing out in everyday life</h3>
<p>Without the word for it we do this all the time. Four friends are looking for an evening to eat together. Monday does not suit anybody, out it goes. Now that Monday is out, the restaurant by the river is out as well, for it was only open on Mondays and Fridays, and on Friday Tom is away. Because the river is out, one no longer needs a car, and so Anna can come after all, and so on. Each deletion makes the next one possible. If one had begun with &ldquo;Which combination of day, place and people is the best?&rdquo;, one would still be sitting there.</p>
<p>This way of working is useful for every decision that looks confusing. Do not look for the best straight away. Look for the certainly bad, take it off the table, and look again. The rest often becomes clear by itself. And if it does not, one is at least arguing about three things instead of thirty.</p>
<p>With one precaution, which you know from the theorems: only cross out what is really worse in every case. Whoever crosses out what is &ldquo;not quite as good, probably&rdquo; in a hurry can throw away the solution, and then it depends on who was the first to have the pencil in their hand.</p>
<h3>A wrong belief: the solution of the game is the best advice</h3>
<p>Kavya&rsquo;s 0 is the result of the method, with no mistake in it. It rests on a chain: I am sensible, I know that you are, you know that I know it, and so on, without end. In a hall with forty people this chain breaks at the second or third link. So always ask yourself how many rounds the crossing out needed. An answer after one round is firm, for it only requires that the others can recognise a bad idea. An answer after fifteen rounds is a beautiful piece of mathematics, and one should not bet any mangoes on it.</p>
<p>The advice also goes in the other direction. The more often the same people play the same game, the closer they come to the solution. For well-practised players the long calculation may be the right one.</p>
<h3>What you should take with you</h3>
<p>Cross out what is strictly dominated, then look at the smaller table and begin again, until nothing can be crossed out any more. Always compare only within what is still there. Each round needs one more layer of trust in the good sense of the others. With strict domination the order does not matter, something always remains, and no stable box is lost. Sometimes exactly one box is left, sometimes everything. With weak domination the result can depend on the order. And real people usually only cross out one or two rounds.</p>
<p>Something for today: play the game with two thirds of the average with your family or your colleagues, five people are enough. Write down your own number and the reason beforehand. Then play it a second time and see how much the average falls.</p>
''', kw=['IESDS', 'guessing game', 'order independence', 'level-k', 'cognitive hierarchy'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'IESDS stands for', ['Iterated elimination of strictly dominated strategies', 'Independent equilibrium of strategic decision systems', 'Iterated expected strategy decision search', 'None of these'], 0,
       'Elimination.', 'Delete strictly dominated strategies, then repeat in the smaller game.')
K.quiz('e', 'In slide 11, which strategy is deleted first?', ['M', 'C', 'R', 'U'], 1,
       'Look at player 2.', 'R strictly dominates C: 2 > 1, 6 > 4, 8 > 6.')
K.quiz('e', 'The IESDS outcome of slide 11 is', ['(M, C) = (8, 4)', '(D, C) = (9, 6)', '(U, L) = (4, 3)', '(U, R) = (6, 2)'], 2,
       'C, then M and D, then R.', 'Only U and L survive.')
K.quiz('e', 'What survives IESDS in the Marketing War?', ['(L, L)', '{M, H} for each player', '(H, H)', 'Everything'], 1,
       'L goes in round 1.', 'After L is deleted, M and H are incomparable.')
K.quiz('m', 'What justifies the second and later rounds of IESDS?', ['Pareto optimality', 'Common knowledge of rationality', 'Fairness', 'Randomness'], 1,
       'Knowing that others are rational.', 'Each round uses one more layer of "I know that you know".')
K.quiz('m', 'In slide 11, M and D become dominated only after', ['L is deleted', 'C is deleted', 'R is deleted', 'U is deleted'], 1,
       'D was best against C.', 'Without C, U beats M and D in both remaining columns.')
K.quiz('m', 'Does strict IESDS depend on the order of deletion in finite games?', ['Yes', 'No', 'Only with three players', 'Only in zero sum games'], 1,
       'Theorem 8.', 'Strict elimination always reaches the same survivors.')
K.quiz('m', 'Can IESDS remove a Nash equilibrium?', ['Yes, often', 'No, every Nash equilibrium survives', 'Only weak ones', 'Only in Cournot'], 1,
       'Theorem 6.', 'Deleting part of s* would give a profitable deviation, a contradiction.')
K.quiz('h', 'Is the slide 11 prediction (4, 3) Pareto optimal?', ['Yes', 'No, (9, 6) dominates it', 'No, (8, 4) is the only better one', 'It is zero sum'], 1,
       'Look at (D, C).', '(9, 6) is better for both. The Pareto optimal profiles are (9, 6) and (2, 8).')
K.quiz('h', 'In the weak order game, deleting T first gives player 1', ['1', '2', '0', 'Undefined'], 1,
       'Then R beats L.', 'The path ends at M or B with R, payoff 2.')
K.quiz('x', 'If IESDS leaves a single profile in a finite game, that profile is', ['Pareto optimal', 'The unique Nash equilibrium', 'A mixed equilibrium', 'Not self enforcing'], 1,
       'Theorem 7.', 'Every Nash equilibrium survives, and a single survivor must be stable.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Slide 11: how many rounds does IESDS take before nothing more can be deleted?', '3', 'C, then M and D, then R.',
       ['Round 1: delete C.', 'Round 2: delete M and D.', 'Round 3: delete R.', eq('3 rounds of deletion')], check=3)
K.calc('e', 'Marketing War: how many profiles survive IESDS?', '4', '{M, H} for each.',
       ['Each player keeps M and H.', 'Profiles = 2 × 2.', eq('4')], check=4)
K.calc('e', 'Slide 11: what is player 2\'s payoff at the IESDS outcome?', '3', '(U, L).',
       ['Survivor (U, L).', 'Payoffs (4, 3).', eq('player 2 gets 3')], check=3)
K.calc('m', 'Slide 11: what is the total payoff at (U, L) and at (D, C)? Give (D, C) minus (U, L).', '8', '15 against 7.',
       ['(U, L) total: 4 + 3 = 7.', '(D, C) total: 9 + 6 = 15.', eq('15 − 7 = 8')], check=8)
K.calc('m', 'Practice D7: in slide 11 change (U, R) to (6, 4). What is player 2\'s payoff at the new IESDS outcome?', '4', 'R becomes dominant.',
       ['Column R = (4, 6, 8) now beats L = (3, 1, 0) and C = (1, 4, 6).', 'Against R only: U = 6, M = 3, D = 2. Keep U.', eq('outcome (U, R) = (6, 4)')], check=4)
K.calc('m', 'Practice D8: Marketing War with a subsidy of 3 to any firm choosing L. What does each firm get in the new dominant strategy equilibrium?', '9', 'L becomes dominant.',
       ['Player 1\'s row L becomes (9, 5, 3), beating M = (8, 4, 1) and H = (4, 3, 2).', 'By symmetry L is dominant for player 2.', eq('(L, L) = (6 + 3, 6 + 3) = (9, 9)')], check=9)
K.calc('m', 'Lecture 5 practice E: what is the sum of payoffs at the IESDS outcome (Y, P)?', '13', '(6, 7).',
       ['Survivor (Y, P).', 'Payoffs (6, 7).', eq('6 + 7 = 13')], check=13)
K.calc('h', 'A 4 × 4 game where each round deletes exactly one row or one column, ending at a single profile. How many rounds?', '6', 'Count deletions.',
       ['Start with 4 rows and 4 columns, end with 1 and 1.', 'Rows to delete: 3. Columns to delete: 3.', eq('3 + 3 = 6 rounds')], check=6)
K.calc('h', 'Weak order game: deleting B first, what payoff does player 1 end with?', '1', 'Then L beats R.',
       ['Rows T and M left.', 'Player 2: L = (1, 1) weakly beats R = (0, 1). Delete R.', eq('In column L, T and M both give player 1 a payoff of 1')], check=1)
K.calc('h', 'Practice D2, the 4 × 4 game with rows A to D and columns W to Z (load the d2 preset). Run strict IESDS. How many profiles survive?', '6', 'W goes first, then D, then Z.',
       ['Round 1: column W is strictly dominated for player 2, since Z beats it in every row (4 &gt; 2, 1 &gt; 0, 1 &gt; 0, 8 &gt; 5). No row is dominated yet.', 'Round 2: without W, row D is strictly dominated for player 1.', 'Round 3: without D, column Z is strictly dominated.', eq('Survivors: rows A, B, C and columns X, Y, so 3 × 2 = 6 profiles'), 'IESDS narrows the game but does not solve it, so Nash equilibrium is needed.'], check=6)
K.calc('x', 'Guess two thirds of the average, guesses in [0, 100]. After k rounds of eliminating guesses above (2/3)ᵏ × 100, what is the upper bound after 5 rounds? Two decimals.', '13.17', '(2/3)⁵ × 100.',
       ['Round 1: no guess above 66.67 can be best.', 'Each round multiplies the bound by 2/3.', eq('(2/3)⁵ × 100 = 13.17'), 'With common knowledge the bound goes to 0, the only survivor.'], check=100 * (2 / 3) ** 5, tol=0.005)

# ---------------------------------------------------------------- assignments
K.assign('iesds', 'm', 'Run IESDS on a bimatrix',
         '<p>Write <code>iesds(table)</code> for a bimatrix (list of rows of [a, b]). Each round delete every strictly dominated row and column, comparing only surviving strategies. Return [surviving row indices, surviving column indices].</p>',
         '''
def iesds(table):
    # your code here
    pass
''', [("iesds([[[4, 3], [5, 1], [6, 2]], [[2, 1], [8, 4], [3, 6]], [[3, 0], [9, 6], [2, 8]]])", [[0], [0]]),
      ("iesds([[[6, 6], [2, 8], [0, 4]], [[8, 2], [4, 4], [1, 3]], [[4, 0], [3, 1], [2, 2]]])", [[1, 2], [1, 2]]),
      ("iesds([[[0, 0], [-1, 1], [1, -1]], [[1, -1], [0, 0], [-1, 1]], [[-1, 1], [1, -1], [0, 0]]])", [[0, 1, 2], [0, 1, 2]])],
         '''
def iesds(table):
    rows = list(range(len(table)))
    cols = list(range(len(table[0])))
    while True:
        dr = [r for r in rows if any(all(table[o][c][0] > table[r][c][0] for c in cols) for o in rows if o != r)]
        dc = [c for c in cols if any(all(table[r][o][1] > table[r][c][1] for r in rows) for o in cols if o != c)]
        if not dr and not dc:
            return [rows, cols]
        rows = [r for r in rows if r not in dr]
        cols = [c for c in cols if c not in dc]
''', 'Find both players\' dominated strategies first, then delete them together.',
         '<p>The tests are slide 11, the Marketing War, and Rock, Paper, Scissors, where nothing is ever deleted.</p>')
K.assign('ne', 'h', 'Check theorem 6 on a game',
         '<p>Write <code>ne_survive(table)</code>. Find every pure Nash equilibrium (no profitable unilateral deviation) and return True if each one survives strict IESDS, which it always should.</p>',
         '''
def ne_survive(table):
    # your code here
    pass
''', [("ne_survive([[[4, 3], [5, 1], [6, 2]], [[2, 1], [8, 4], [3, 6]], [[3, 0], [9, 6], [2, 8]]])", True),
      ("ne_survive([[[6, 6], [2, 8], [0, 4]], [[8, 2], [4, 4], [1, 3]], [[4, 0], [3, 1], [2, 2]]])", True)],
         '''
def ne_survive(table):
    R, C = len(table), len(table[0])
    ne = [(r, c) for r in range(R) for c in range(C)
          if all(table[x][c][0] <= table[r][c][0] for x in range(R)) and all(table[r][y][1] <= table[r][c][1] for y in range(C))]
    rows, cols = list(range(R)), list(range(C))
    while True:
        dr = [r for r in rows if any(all(table[o][c][0] > table[r][c][0] for c in cols) for o in rows if o != r)]
        dc = [c for c in cols if any(all(table[r][o][1] > table[r][c][1] for r in rows) for o in cols if o != c)]
        if not dr and not dc:
            break
        rows = [r for r in rows if r not in dr]
        cols = [c for c in cols if c not in dc]
    return all(r in rows and c in cols for r, c in ne)
''', 'Reuse your IESDS function and a check for unilateral deviations.',
         '<p>In the Marketing War the Nash equilibria (M, M) and (H, H) both lie inside the surviving {M, H} × {M, H}.</p>')

K.must('Algorithm', 'Each round delete every strictly dominated strategy of every player, comparing only survivors. Stop when nothing is dominated.')
K.must('Common knowledge', 'Round k uses k layers of "I know that you know". Real people manage about 1 to 3 layers.')
K.must('Slide 11', 'R ▷ C, then U ▷ M and D, then L ▷ R. Outcome (U, L) = (4, 3), self enforcing but Pareto dominated by (9, 6).')
K.must('Theorems', 'DSE found in one round. Every NE survives. Unique survivor = unique NE. Strict IESDS is order independent.')
K.must('Limits', 'Marketing War leaves {M, H}², RPS deletes nothing. Weak IESDS depends on order: (2, 1) or (1, 1).')

T = K.topic(
    slug='iesds', topic='iesds', step=(5, 'Dominance and iterated elimination', 'aai-dom', 'Predict play without guessing: dominance, the dominant strategy equilibrium, iterated elimination, and applications to Cournot, auctions and voting.', 'Masters'),
    title='Iterated elimination of dominated strategies', short='IESDS', badge='5.2', minutes=50,
    lead='Use common knowledge of rationality to cross out dominated strategies round after round, solve the slide 11 game cell by cell, and learn the four theorems that make the method trustworthy.',
    desc='Why common knowledge allows repeated elimination, the IESDS algorithm and slide corrections, the Marketing War, the slide 11 game, lecture 5 practice problem E, self enforcement and Pareto, theorems 5 to 8 with a proof that Nash equilibria survive, weak elimination and order dependence, and the report card.',
    summary='The IESDS algorithm, the slide 11 and Marketing War examples, theorems about IESDS and Nash equilibrium, and why weak elimination depends on order.',
    keywords=['IESDS', 'iterated elimination', 'dominated strategies', 'common knowledge', 'Nash equilibrium', 'order independence', 'rationalizability'],
    recap='<p>Delete strictly dominated strategies, then look again in the smaller game. The slide 11 game ends at (U, L) = (4, 3). Strict elimination never depends on order and never removes a Nash equilibrium.</p>')
