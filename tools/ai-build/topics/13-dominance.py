# Chapter 5.1: dominance and the dominant strategy equilibrium. Source: lecture 6 (strict domination, how to check it
# in a table and the mistake made twice in class, the Prisoner's Dilemma, the altruistic version, Rock Paper Scissors,
# the Marketing War partial ranking, dominating, dominated, dominant and submissive, the strict partial order proof,
# weak domination and the slide against textbook definitions, the voting example and its correction, domination by a
# mixed strategy, the dominant strategy equilibrium, the uniqueness lemma and theorem, existence, uniqueness and
# invariance report, which payoff changes do not matter, and theorem 4 that rational players never play dominated
# strategies) and practice problems B1, B3 and C from the lecture 6 notes.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('dominates', r'''
# Strict and weak dominance for the row player of a bimatrix
mkt = [[(6, 6), (2, 8), (0, 4)],
       [(8, 2), (4, 4), (1, 3)],
       [(4, 0), (3, 1), (2, 2)]]
names = ["L", "M", "H"]

def strict(t, a, b):          # row a strictly dominates row b
    return all(t[a][c][0] > t[b][c][0] for c in range(len(t[0])))

def weak(t, a, b):            # textbook version: >= everywhere and > somewhere
    ge = all(t[a][c][0] >= t[b][c][0] for c in range(len(t[0])))
    return ge and any(t[a][c][0] > t[b][c][0] for c in range(len(t[0])))

for a in range(3):
    for b in range(3):
        if a != b and strict(mkt, a, b):
            print(names[a], "strictly dominates", names[b])
print("M vs H:", strict(mkt, 1, 2), " H vs M:", strict(mkt, 2, 1), " so M and H are not comparable")
''')

K.code('belief', r'''
# Theorem 4: a strictly dominated strategy is worse under every belief about the other player
import random
random.seed(1)
C_row = [-1, -4]          # Prisoner's Dilemma, player 1 confesses, against (M, C)
M_row = [-2, -5]          # player 1 stays mum
for trial in range(5):
    p = random.random()                    # belief that player 2 stays mum
    eC = p * C_row[0] + (1 - p) * C_row[1]
    eM = p * M_row[0] + (1 - p) * M_row[1]
    print(f"belief P(M) = {p:.2f}: E[C] = {eC:6.2f}  E[M] = {eM:6.2f}  C better: {eC > eM}")
''')

K.lesson('strict', 'Strict domination', f'''
<h3>A choice one never has to regret</h3>
<p>You are sitting in the car and have two ways home. One goes through the town, the other along the river. Usually it depends on the traffic. But today there is a building site on the way through the town, half an hour, whatever the traffic is like. The river is quicker if there is a traffic jam, and it is quicker if there is none. You do not have to turn on the radio any more. You know enough.</p>
<p>That is a rare piece of luck in a game. Normally one has to guess what the others will do. But sometimes one of my possibilities is better than another whatever they do. Then the guessing is over, at least about these two.</p>
{fxs(
    fx('Strict domination', '<i>s</i><sub><i>i</i></sub> ▷<sub><i>i</i></sub> <i>s</i>′<sub><i>i</i></sub> ⟺ <i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>) &gt; <i>v</i><sub><i>i</i></sub>(<i>s</i>′<sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>) for every <i>s</i><sub>−<i>i</i></sub>', 'Only player i\'s own payoffs are compared, once for each situation the others can create.', key=True),
    fx('Weak domination', '<i>s</i><sub><i>i</i></sub> ⊵<sub><i>i</i></sub> <i>s</i>′<sub><i>i</i></sub> ⟺ ≥ for every <i>s</i><sub>−<i>i</i></sub>', 'Textbooks add "and &gt; for at least one s₋ᵢ". State which version you use in an exam.'))}
<p>The little sign between the two is a triangle that points to the loser. s ▷ t is read: &ldquo;s strictly dominates t&rdquo;. For that s has to be really better in every single case. Not on average, not usually. A single tie, and it is only weakly dominated. A single case in which it is the other way round, and it is nothing at all.</p>
<p>And note whose numbers are compared: only my own. Whether it hurts or helps the other one does not come into it.</p>
{note('The mistake made twice in class: checking player 1 by mixing in the second number of each cell, or by moving down a column. Rule: for the row player compare first numbers, moving across columns. For the column player compare second numbers, moving down rows. Moving along the other player\'s strategies is exactly "for every s₋ᵢ".', 'warn')}
<p>This mistake has already been made twice in class, and therefore a trick for the hand. If you are the row player, put two rulers under the two rows you want to compare. Now go from left to right and only look at the first number in each box. Is the upper one always bigger? If you are the column player, turn everything round: two columns, from top to bottom, only the second numbers.</p>
{steps('Lecture examples', [
    'Prisoner\'s Dilemma: against M, C gives −1 &gt; −2. Against C, −4 &gt; −5. So C ▷₁ M, and by symmetry C ▷₂ M.',
    'With altruism ½ the table is (−3, −3), (−5.5, −3.5), (−3.5, −5.5), (−6, −6). Now −3 &gt; −3.5 and −5.5 &gt; −6, so M ▷₁ C. The direction reversed.',
    'Rock, Paper, Scissors: each strategy is the only best reply to something, so nothing dominates anything, not even weakly.',
    eq('Marketing War: M ▷₁ L (8 &gt; 6, 4 &gt; 2, 1 &gt; 0), but M and H are not comparable (1 &lt; 2 against H)')])}
<p>In the first example confessing is always better by one. In the second the two are siblings, and suddenly it is keeping silent. This shows how delicate the matter is. The rooms, the police and the possibilities have stayed the same.</p>
<p>With rock, paper, scissors there is nothing at all. Rock is best against scissors, scissors against paper, paper against rock. Whoever is the best answer to something cannot be beaten in every case. That is a quick check: go through the columns and circle the best number in each. Whoever has a circle is safe from strict domination.</p>
{viz('dominance')}
<p>In the animation you choose the player and two of their possibilities. Then one box after another is compared. Take the second tip slowly: 8 against 4, 4 against 3, everything looks good, and then 1 against 2. Finished. One reversal is enough.</p>
{code('dominates')}
<p>The program does this for all pairs of the marketing war. <code>all(...)</code> is the &ldquo;in every case&rdquo;. The output has two lines. M beats L. And M and H cannot be compared, in neither direction.</p>
''', kw=['strict domination', 'weak domination', 'dominance check', 'row player', 'column player', 'altruism reversal'])

K.lesson('vocab', 'Dominating, dominated, dominant, submissive', f'''
<h3>Four words that sound alike</h3>
<p>Dominating, dominated, dominant, submissive. In an exam these four are mixed up more than anything else, because they are so similar. Think of a table tennis club. Somebody has beaten one other person: they are dominating with regard to this one. Somebody has lost to one other person: dominated. Somebody has beaten everybody: dominant. Somebody has lost to everybody: submissive.</p>
{table(['Term', 'Needs', 'Meaning for strategy sᵢ'], [
    ['Dominating', 'at least one', 'sᵢ beats some other strategy'],
    ['Dominated', 'at least one', 'some other strategy beats sᵢ'],
    ['Dominant', 'all others', 'sᵢ beats every other strategy'],
    ['Submissive', 'all others', 'every other strategy beats sᵢ']])}
<p>So the first two only need one opponent. The last two need all of them. And one can very well be the first two at the same time: beat Anna and lose to Bernd.</p>
{table(['Strategy', 'Dominating', 'Dominated', 'Dominant', 'Submissive'], [
    ['PD: C', 'yes', 'no', 'yes', 'no'], ['PD: M', 'no', 'yes', 'no', 'yes'],
    ['Marketing: M', 'yes', 'no', 'no, does not beat H', 'no'], ['Marketing: L', 'no', 'yes', 'no', 'no, H does not beat it'],
    ['Marketing: H', 'no', 'no', 'no', 'no'], ['RPS: any', 'no', 'no', 'no', 'no']])}
<p>Look at the row for M in the marketing war. It dominates something, namely L. But it is not dominant, for it does not beat H. And look at H: &ldquo;no&rdquo; everywhere. H neither beats anybody nor is it beaten by anybody. Such players exist in every club, the ones who somehow never have a match.</p>
<p>Why does the difference matter? In order to delete a possibility, it is enough that a single one beats it. Why should one still choose it if one can have the better one? In order to choose a possibility without thinking about it, it must beat all of them. The first is common, the second rare. With the two suspects one does not notice any of this, because each has only two possibilities. If there are only two in the club, whoever beats one has beaten all.</p>
<h3>Three rules, almost by themselves</h3>
{steps('Theorem 1: strict domination is a strict partial order', [
    'Irreflexive: sᵢ ▷ sᵢ would need a number strictly bigger than itself.',
    'Asymmetric: sᵢ ▷ s′ᵢ and s′ᵢ ▷ sᵢ would give x &gt; y and y &gt; x at the same s₋ᵢ.',
    'Transitive: for every s₋ᵢ, a &gt; b and b &gt; c give a &gt; c.',
    eq('Not complete: M and H in the Marketing War, or any pair in RPS, are incomparable')])}
<p>Nobody beats themselves. If A beats B in every case, B cannot beat A in every case. And if A always beats B and B always beats C, A always beats C. In table tennis this is not always true. Here it is, because it is about numbers. What is missing is that one can compare any two. That is why it is called a partial order.</p>
<h3>The strength of a mixture</h3>
{deep('Domination by a mixed strategy', '<p>Player 1 has U = (3, 0), M = (0, 3) and D = (1, 1) against (L, R). Neither U nor M dominates D. But the 50/50 mix of U and M earns 1.5 against L and 1.5 against R, more than D\'s 1 in both. D is strictly dominated by a mixture. This course uses pure strategies for now, and a fuller elimination later removes such strategies too.</p>')}
<p>This box contains something that one hardly believes at first. D brings 1 in every case. U sometimes brings 3 and sometimes nothing, M the other way round. Neither U nor M is always better than D. But toss a coin between U and M, and you have 1.5 on average, whatever the other one does. The coin beats D. So one can sometimes improve on a cautious possibility by letting chance decide between two daring ones.</p>
{scene('the voting correction', '<p>In class, voting for your favourite candidate was offered as a weakly dominant strategy in plurality voting with alphabetical tie breaks. It is not. Voter 3 ranks c ≻ b ≻ a. Voter 1 votes a and voter 2 votes b. Voting sincerely for c makes a three way tie that a wins, her worst outcome. Voting for b makes b win. What is true is that voting for your least favourite is weakly dominated. The Gibbard Satterthwaite theorem says every non dictatorial rule with three or more candidates sometimes rewards insincere voting.</p>')}
<p>The voting example is a warning against jumping to conclusions. &ldquo;I vote for my favourite, nothing can go wrong with that.&rdquo; It can. If your favourite has no chance, your vote may be missing for your second favourite, and then the one you like least wins. What really never goes wrong is only the other thing: do not vote for the one you like least.</p>
''', kw=['dominant', 'dominated', 'dominating', 'submissive', 'partial order', 'mixed strategy domination', 'voting', 'Gibbard Satterthwaite'])

K.lesson('dse', 'The dominant strategy equilibrium', f'''
<h3>Everyone has such a choice</h3>
<p>If one player has a dominant possibility, they are fine. If every player has one, the whole game is solved. Everyone takes theirs, nobody has to think about anybody else. This is called a dominant strategy equilibrium.</p>
{fxs(
    fx('Strict dominant strategy equilibrium', '<i>s</i><sup>D</sup> with <i>s</i><sub><i>i</i></sub><sup>D</sup> strictly dominant for every player <i>i</i>', 'Everyone plays the strategy that is best against everything. No one needs to predict anyone.', key=True),
    fx('Rational players and dominated strategies', 'E<sub>μ</sub>[<i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>)] − E<sub>μ</sub>[<i>v</i><sub><i>i</i></sub>(<i>s</i>′<sub><i>i</i></sub>)] = ∑ μ(<i>s</i><sub>−<i>i</i></sub>)[<i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>) − <i>v</i><sub><i>i</i></sub>(<i>s</i>′<sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>)] &gt; 0', 'Theorem 4: whatever the belief μ, a strictly dominated strategy has lower expected payoff, so a rational player never uses it.', key=True))}
<p>It is the most robust prediction there is in this subject. It does not need any &ldquo;I know that you know&rdquo;. It would even still be true if the others were drunk or in love, or if they made their choices with dice. That is what the second box says: whatever you believe about the others, the dominated possibility is worse on average as well. For an average of nothing but losses is a loss.</p>
{steps('Theorem 3: a strict dominant strategy equilibrium is unique (the proof many students missed the first time)', [
    'Assume two different ones, s and s′. Then some player j has sⱼ ≠ s′ⱼ.',
    'In s, sⱼ is strictly dominant, so it beats s′ⱼ: vⱼ(sⱼ, s₋ⱼ) &gt; vⱼ(s′ⱼ, s₋ⱼ) for all s₋ⱼ.',
    'In s′, s′ⱼ is strictly dominant, so vⱼ(s′ⱼ, s₋ⱼ) &gt; vⱼ(sⱼ, s₋ⱼ) for all s₋ⱼ.',
    'Fix one s₋ⱼ. The first line says x &gt; y and the second y &gt; x. Impossible.',
    eq('So there is at most one. With ≥ instead of &gt; the argument breaks, and weak ones can be many.')])}
<p>The proof was missing in many exams the first time. It is short. If there were two different ones, some player would have to have two possibilities, each of which always beats the other. That cannot be. So it is unique, if it exists.</p>
{viz('altruism')}
<p>In the animation you can see how much the two suspects have to care about each other so that everything turns round. The two lines say how much better confessing is, once if the other one keeps silent and once if they confess. As long as both are above zero, confessing is dominant. At one third both hit zero at the same time. If the two care about each other more than that, both lines are below zero, and keeping silent is dominant.</p>
{code('belief')}
<p>The program rolls dice for five opinions about the other one, from &ldquo;surely confesses&rdquo; to &ldquo;surely keeps silent&rdquo;. Each time confessing is better by exactly 1.00. It does not matter what one believes.</p>
<h3>What this method is good for and what it is not</h3>
{table(['Property', 'Strict DSE', 'Why'], [
    ['Existence', 'Fails', 'RPS, Marketing War, Cournot, Bertrand, streetlamp have none'],
    ['Uniqueness', 'Holds', 'Theorem 3 (fails for the weak version)'],
    ['Invariance', 'Fails', 'Altruism ½ flips (C, C) to (M, M)'],
    ['Pareto optimality', 'Fails', 'PD picks (C, C), the only wasteful profile']])}
<p>It is unique, that is good. But it very often does not exist, it is easily turned round, and it may pick out just the one box that is bad for everybody. So it is like a key that fits very few locks but fits those perfectly.</p>
{deep('Which payoff changes cannot affect dominance', '<p>Dominance compares player i\'s own payoffs with s₋ᵢ held fixed. So it is unchanged by any strictly increasing f(vᵢ), and by adding any term h(s₋ᵢ) that depends only on the others: f(vᵢ(sᵢ, s₋ᵢ)) + h(s₋ᵢ) &gt; f(vᵢ(s′ᵢ, s₋ᵢ)) + h(s₋ᵢ) exactly when vᵢ(sᵢ, s₋ᵢ) &gt; vᵢ(s′ᵢ, s₋ᵢ). Altruism is not of this form because vⱼ depends on player i\'s own choice too, which is why it could flip the prediction.</p>')}
<p>The second box answers a good question: which changes to the numbers do not matter? You may stretch your numbers as you like, as long as bigger remains bigger. And somebody may give you something that only depends on the others: &ldquo;If your neighbour plants a tree, you get 5.&rdquo; That does not change what is best for you, for you cannot do anything about it.</p>
<h3>Checking step by step in an exam</h3>
<p>A pattern that has proved itself, and it takes two minutes per table. First: write &ldquo;1st numbers, across&rdquo; next to the row player and &ldquo;2nd numbers, down&rdquo; next to the column player. This prevents the mistake from the note. Second: for each column circle the best number of the row player, for each row the best one of the column player. Whatever has a circle cannot be strictly dominated. Third: if a row has all the circles, it is dominant, and you are finished with this player. Fourth: if a row has no circle, it is under suspicion, but not yet convicted. It may be second best everywhere, each time behind somebody else. So compare it with each of the others separately. If none of them beats it everywhere, try the mixture as well, half and half.</p>
<p>Do this with the marketing war. Player 1 has a circle on the 8 of M in the first column, on the 4 of M in the second, and in the third on the 2 of H. L has none. Suspicious. Compare it with M: 6 against 8, 2 against 4, 0 against 1. Convicted. H has a circle, so it is safe. M has two out of three, so it is not dominant. All of this without a single long calculation.</p>
<p>And always write down the comparisons and not only the verdict. &ldquo;M dominates L because 8 > 6, 4 > 2, 1 > 0&rdquo; gets the full marks. &ldquo;M dominates L&rdquo; gets half of them, even if it is right.</p>
{ladder(
    '<p>If one choice is better than another no matter what anyone else does, never make the worse choice. If one choice beats all the others, make it.</p>',
    '<p>sᵢ ▷ s′ᵢ needs vᵢ larger for every s₋ᵢ. Dominant beats all, dominated is beaten by one. A strict DSE is unique when it exists, but often does not exist, is not robust, and can be Pareto dominated.</p>',
    '<p>Strict domination by pure or mixed strategies is equivalent to never being a best response to any belief (for two players, via linear programming duality). Dominant strategy implementation is the strongest form of incentive compatibility in mechanism design.</p>',
    '<p>Strategy proof mechanisms, where truth telling is dominant, include the Vickrey auction and its generalization VCG. The Gibbard Satterthwaite theorem limits them for voting, and work on large markets and approximate strategy proofness studies how close practical systems such as school choice can get.</p>')}
''', kw=['dominant strategy equilibrium', 'uniqueness proof', 'rationality theorem', 'beliefs', 'existence', 'invariance', 'strategy proof'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('the free umbrella', '<p>If carrying an umbrella costs nothing and keeps you dry when it rains, carrying it is at least as good as leaving it in every kind of weather, and strictly better when it rains. Leaving it is weakly dominated.</p>')}
{steps('Work it out: domination by a mixture', ['Row payoffs against two columns: A (3, 0), B (0, 3), C (1, 1).', 'No pure strategy beats C in both columns: A loses to C in column 2, B loses in column 1.', 'Mix A and B with probability 0.5 each: (1.5, 1.5).', eq('1.5 > 1 in both columns, so C is strictly dominated by the mixture')])}
<p>The umbrella is the everyday form of weak domination. It is never worse and sometimes better. One would think that one can cross out the other without hesitation. With weak domination, however, caution is necessary, as the next chapter will show.</p>
<h3>A second example: Luka&rsquo;s ice cream van in Pula</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Luka drives an ice cream van in Pula, and in the morning he has to decide where he will stand. There are three places: at the lighthouse, at the campsite and at the harbour. There is a second van, Marija&rsquo;s, and he does not know where she will be. Whoever is in a place first, stays there, and if both of them arrive, they share.</p>
<p>He has been writing down for two summers what he earned, always with Marija&rsquo;s place next to it. One evening he makes a table out of it. At the lighthouse: 40 euros if she is at the harbour, 35 if she is at the campsite, 20 if she is at the lighthouse too. At the campsite: 60, 45 and 50. At the harbour: 50, 70 and 55.</p>
<p>He loves the lighthouse. There is wind there, and in the afternoons the water is quite green. He looks at the first row, then at the second. 40 against 60. 35 against 45. 20 against 50. &ldquo;Never,&rdquo; he says aloud. &ldquo;Not once.&rdquo; His sister Petra looks over his shoulder. &ldquo;What never?&rdquo; &ldquo;The lighthouse. Whatever Marija does, I&rsquo;d have been better off at the campsite. For two years.&rdquo; He crosses out the row, and it hurts him a little.</p>
<p>&ldquo;So campsite,&rdquo; says Petra. Luka runs his finger along the other two. If Marija is at the harbour, the campsite is better, 60 to 50. If she is at the campsite herself, the harbour, 70 to 45. &ldquo;No,&rdquo; he says. &ldquo;That one doesn&rsquo;t beat that one. For that I&rsquo;d have to know what she&rsquo;s doing.&rdquo; So he has got rid of one bad idea, but he has not found a best one. That is the usual state of things. For the rest of June he guesses.</p>
<p>In July the owner of the campsite speaks to him. The guests want ice cream every day and not only when it suits him. &ldquo;If you come every day without fail, I&rsquo;ll give you 30 on top of it.&rdquo; At home Luka adds 30 to the row. 90, 75, 80. He compares it with the harbour. 90 against 50. 75 against 70. 80 against 55. He looks at it for a long time. &ldquo;Now I don&rsquo;t mind at all any more what Marija does,&rdquo; he says to Petra. &ldquo;Isn&rsquo;t that boring?&rdquo; &ldquo;It&rsquo;s wonderful,&rdquo; says Luka. &ldquo;I get up and drive off.&rdquo;</p>
<p>And Marija? She drives to the harbour every day from then on, because she knows where he is. In August they meet at the petrol station. &ldquo;Since you&rsquo;ve been so predictable,&rdquo; she says, &ldquo;I&rsquo;ve been sleeping better too.&rdquo;</p>
<p>Sometimes in the evening, when the van is empty, he drives to the lighthouse. Without ice cream.</p>
<h3>Rules that make it easy</h3>
{deep('the analysis', '<p>A strategy can survive every pure dominance check and still be dominated by a mixed strategy. A rational player never uses a strictly dominated strategy, and in two player games a strategy is never a best response to any belief exactly when it is strictly dominated, possibly by a mixture. This equivalence is the link between dominance and rationalisability.</p>')}
{deep('the research view', '<p>Mechanism design builds rules where telling the truth is a dominant strategy, called dominant strategy incentive compatibility. The Vickrey-Clarke-Groves mechanism achieves it for efficient allocation, and variants run in online advertising and spectrum auctions.</p>')}
<p>The owner of the campsite did something clever. He did not persuade Luka. He changed a number so that the thing he wanted became dominant. A whole field lives on this idea, it is called mechanism design. One does not ask: &ldquo;What will people do in this game?&rdquo; but: &ldquo;Which game do I have to build so that they do the right thing by themselves?&rdquo; The best rules are those in which one does not need to be clever and does not need to know anything about the others. The chapter after next has a beautiful one, an auction in which it is best to tell the truth.</p>
{note('Strict and weak dominance behave differently. Removing weakly dominated strategies can remove equilibria and depends on the order of removal.', 'warn')}
<h3>Domination in everyday language</h3>
<p>One can train one&rsquo;s ear for it. &ldquo;Either way, it&rsquo;s better if...&rdquo; is domination. &ldquo;If it rains, then this, otherwise that&rdquo; is not. &ldquo;I&rsquo;ve got nothing to lose&rdquo; usually means a weakly dominant possibility: in the bad case the same, in the good case more. If somebody uses this sentence to talk you into something, check whether it is true. Is there really no case in which it would be worse? Usually there is one, only they have not mentioned it. The time it costs. The promise one can no longer give to somebody else afterwards.</p>
<p>It is also useful to look for it in one&rsquo;s own habits. There are things that one does although they are worse in every case that occurs to one. The old route, the expensive electricity supplier, the cup with the crack. Nobody has ever decided on them. They have simply been left over from a time when the table was different. Going through one&rsquo;s habits once a year with Luka&rsquo;s table does not take long, and what one crosses out there one never has to think about again.</p>
<h3>A wrong belief: if it usually works better, it dominates</h3>
<p>&ldquo;The motorway is quicker nine times out of ten, so I always take the motorway.&rdquo; That may be a good habit. But it is not domination. For this one case is missing, and if this case happens today, the other way would have been better. Domination is about all cases and not about most. The difference is important because with domination you may stop listening. With &ldquo;usually&rdquo; you had better go on listening to the traffic news.</p>
<p>The reverse is just as important. If something is really dominated, no story about the others will save it. &ldquo;But if Marija does this and that&rdquo; does not help the lighthouse. All the cases are in the table already.</p>
<h3>What you should take with you</h3>
<p>One possibility strictly dominates another if it is better for me in every single case. For this I only compare my own numbers, along the others&rsquo; choices. A dominated one should never be chosen, and one that beats it is enough. A dominant one beats all the others, and it is rare. If everyone has one, the game is solved without anybody having to guess about anybody else, and this solution is unique. But it may be missing, and it may be bad for everyone. Sometimes a mixture of two possibilities beats a third that neither of them beats alone.</p>
<p>Something for today: write down three ways of spending your lunch break and three things that could happen, rain, sun, a colleague joining you. Fill in the nine boxes with numbers and look for a row that is beaten everywhere. Cross it out, even if you like it.</p>
''', kw=['strict dominance', 'mixed strategy dominance', 'rationalisability', 'mechanism design', 'VCG'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'sᵢ strictly dominates s′ᵢ when', ['vᵢ(sᵢ, s₋ᵢ) > vᵢ(s′ᵢ, s₋ᵢ) for some s₋ᵢ', 'vᵢ(sᵢ, s₋ᵢ) > vᵢ(s′ᵢ, s₋ᵢ) for every s₋ᵢ', 'The other player prefers sᵢ', 'sᵢ has the largest single payoff'], 1,
       'Every situation.', 'Strict domination needs a strict win against every choice of the others.')
K.quiz('e', 'To check dominance for the row player you compare', ['Second numbers down a column', 'First numbers across the columns', 'Totals', 'Diagonals'], 1,
       'Own payoff, each column.', 'Row player: first numbers, one comparison per column.')
K.quiz('e', 'In the Prisoner\'s Dilemma, C is', ['Strictly dominated', 'Strictly dominant', 'Submissive', 'Incomparable with M'], 1,
       'Better against both.', 'C wins against M and against C.')
K.quiz('e', 'The dominant strategy equilibrium of the PD with altruism ½ is', ['(C, C)', '(M, M)', '(M, C)', 'None'], 1,
       'Altruism flips dominance.', '−3 > −3.5 and −5.5 > −6, so M dominates.')
K.quiz('m', 'In the Marketing War, M and H are', ['M dominates H', 'H dominates M', 'Incomparable', 'Equal'], 2,
       'Check against H.', 'M wins against L and M but loses against H (1 < 2).')
K.quiz('m', 'A strategy beaten by at least one other strategy is', ['Dominant', 'Dominated', 'Submissive', 'Dominating'], 1,
       'At least one.', 'Submissive would need every other strategy to beat it.')
K.quiz('m', 'Does Rock, Paper, Scissors have any dominated strategy?', ['Yes, Rock', 'Yes, all of them', 'No, not even weakly', 'Only weakly'], 2,
       'Each is a best reply to something.', 'A strategy that is the unique best reply to some s₋ᵢ cannot be dominated.')
K.quiz('m', 'Strict domination as a relation is', ['A total order', 'A strict partial order', 'An equivalence relation', 'Symmetric'], 1,
       'Irreflexive, asymmetric, transitive.', 'It need not be complete, so it is partial.')
K.quiz('h', 'Why can each player have at most one strictly dominant strategy?', ['By definition', 'Two would each strictly beat the other, contradicting asymmetry', 'Because of Pareto', 'Because games are finite'], 1,
       'Lemma 2.', 'If sᵢ and s′ᵢ were both dominant, sᵢ ▷ s′ᵢ and s′ᵢ ▷ sᵢ.')
K.quiz('h', 'Which change can never alter dominance for player i?', ['Adding altruism', 'Replacing vᵢ by 2vᵢ + 7', 'Changing another player\'s strategy set', 'Swapping rows'], 1,
       'Increasing transforms keep comparisons.', 'Dominance uses only > between player i\'s own payoffs with s₋ᵢ fixed.')
K.quiz('x', 'D = (1, 1) is not dominated by U = (3, 0) or M = (0, 3). It is strictly dominated by', ['Nothing', 'The 50/50 mixture of U and M', 'U alone', 'M alone'], 1,
       'Average U and M.', 'The mix earns 1.5 against both columns, more than 1.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'PD: by how much does C beat M for player 1 when player 2 plays M?', '1', '−1 against −2.',
       ['v₁(C, M) = −1.', 'v₁(M, M) = −2.', eq('difference = 1')], check=1)
K.calc('e', 'Marketing War: how many columns must you check to test whether M ▷₁ L?', '3', 'One per strategy of player 2.',
       ['Player 2 has L, M, H.', 'Each gives one comparison of first numbers.', eq('3 comparisons: 8 &gt; 6, 4 &gt; 2, 1 &gt; 0')], check=3)
K.calc('e', 'PD with altruism ½: what is v₁(C, M)?', '-3.5', '−1 + ½(−5).',
       ['Own payoff −1.', 'Half of the other\'s −5 is −2.5.', eq('−3.5')], check=-3.5)
K.calc('m', 'Altruistic PD: by how much does M beat C for player 1 when player 2 plays C?', '0.5', '−5.5 against −6.',
       ['v₁(M, C) = −5.5.', 'v₁(C, C) = −6.', eq('difference = 0.5')], check=0.5)
K.calc('m', 'Mixed domination: what does the 50/50 mix of U = (3, 0) and M = (0, 3) earn against column L?', '1.5', 'Average the first column.',
       ['U gives 3 against L.', 'M gives 0 against L.', eq('½ × 3 + ½ × 0 = 1.5 &gt; 1')], check=1.5)
K.calc('m', 'With U = (3, 0), M = (0, 3), D = (1, 1): the mix αU + (1 − α)M beats D against R when 3(1 − α) &gt; 1. What is the largest α allowed?', '0.6667', 'Solve 3 − 3α = 1.',
       ['Against R the mix earns 0α + 3(1 − α).', 'Need 3 − 3α &gt; 1, so α &lt; 2/3.', eq('largest α (not included) = 0.6667'), 'Against L the mix needs 3α &gt; 1, so α &gt; 1/3. Any α strictly between 1/3 and 2/3 works.'], check=2 / 3, tol=0.00005)
K.calc('m', 'How many ordered pairs of strategies must you test to find all strict dominance relations for a player with 4 strategies?', '12', 'Each ordered pair once.',
       ['Choose the dominator: 4 ways.', 'Choose a different dominated strategy: 3 ways.', eq('4 × 3 = 12')], check=12)
K.calc('h', 'Practice B1: rows T = (4, 2) and B = (3, 1) for player 1, columns L = (3, 1) and R = (4, 2) for player 2. How many strictly dominant strategies are there in total?', '2', 'Check each player.',
       ['Player 1: T beats B (4 &gt; 3, 2 &gt; 1), so T is dominant.', 'Player 2 (second numbers): R gets 4 against T and 2 against B, L gets 3 and 1. R is dominant.', eq('2 dominant strategies, DSE (T, R) = (2, 4)')], check=2)
K.calc('h', 'Altruistic PD with weight α: for which α does M become strictly better than C against M? Give the threshold, four decimals.', '0.3333', 'v₁(M, M) − v₁(C, M) = −1 + 3α.',
       ['v₁(M, M) = −2 − 2α and v₁(C, M) = −1 − 5α.', 'Difference = −1 + 3α.', eq('Positive when α &gt; 1/3 = 0.3333')], check=1 / 3, tol=0.00005)
K.calc('h', 'Expected payoffs with belief P(player 2 plays M) = 0.3 in the PD: what is E[C] − E[M] for player 1?', '1', 'The gap is 1 in each column.',
       ['E[C] = 0.3 × (−1) + 0.7 × (−4) = −3.1.', 'E[M] = 0.3 × (−2) + 0.7 × (−5) = −4.1.', eq('E[C] − E[M] = 1, whatever the belief')], check=1)
K.calc('x', 'Weak IESDS on the order game T = (1,1)(0,0), M = (1,1)(2,1), B = (0,0)(2,1): deleting T first, what payoff does player 1 end with?', '2', 'Then compare L and R for player 2.',
       ['After T goes, rows M and B. Player 2: R = (1, 1) against L = (1, 0), so R weakly dominates L.', 'Delete L. Player 1 gets 2 in column R from M or B.', eq('Final payoff to player 1 = 2'), 'Deleting B first instead leads to payoff 1, so weak elimination depends on order.'], check=2)

# ---------------------------------------------------------------- assignments
K.assign('dom', 'e', 'Does one row strictly dominate another?',
         '<p>Write <code>row_dominates(table, a, b)</code> for a bimatrix (list of rows of [x, y]). Return True if row a strictly dominates row b for the row player.</p>',
         '''
def row_dominates(table, a, b):
    # your code here
    pass
''', [("row_dominates([[[-2, -2], [-5, -1]], [[-1, -5], [-4, -4]]], 1, 0)", True), ("row_dominates([[[6, 6], [2, 8], [0, 4]], [[8, 2], [4, 4], [1, 3]], [[4, 0], [3, 1], [2, 2]]], 1, 2)", False),
      ("row_dominates([[[6, 6], [2, 8], [0, 4]], [[8, 2], [4, 4], [1, 3]], [[4, 0], [3, 1], [2, 2]]], 1, 0)", True)],
         '''
def row_dominates(table, a, b):
    return all(table[a][c][0] > table[b][c][0] for c in range(len(table[0])))
''', 'Use only the first number of each cell, column by column.', '<p>The tests are C over M in the PD, and M against H and L in the Marketing War.</p>')
K.assign('dse', 'm', 'Find the dominant strategy equilibrium',
         '<p>Write <code>dse(table)</code> for a bimatrix. Return [row, col] if each player has a strictly dominant strategy, otherwise None.</p>',
         '''
def dse(table):
    # your code here
    pass
''', [("dse([[[-2, -2], [-5, -1]], [[-1, -5], [-4, -4]]])", [1, 1]), ("dse([[[-3, -3], [-5.5, -3.5]], [[-3.5, -5.5], [-6, -6]]])", [0, 0]),
      ("dse([[[6, 6], [2, 8], [0, 4]], [[8, 2], [4, 4], [1, 3]], [[4, 0], [3, 1], [2, 2]]])", None)],
         '''
def dse(table):
    R, C = len(table), len(table[0])
    row = [r for r in range(R) if all(all(table[r][c][0] > table[o][c][0] for c in range(C)) for o in range(R) if o != r)]
    col = [c for c in range(C) if all(all(table[r][c][1] > table[r][o][1] for r in range(R)) for o in range(C) if o != c)]
    if row and col:
        return [row[0], col[0]]
    return None
''', 'A dominant row beats every other row in every column. A dominant column beats every other column in every row, using second numbers.',
         '<p>The PD gives (C, C), the altruistic PD gives (M, M), and the Marketing War has no dominant strategy equilibrium.</p>')

K.must('Strict domination', 'sᵢ ▷ s′ᵢ: vᵢ(sᵢ, s₋ᵢ) > vᵢ(s′ᵢ, s₋ᵢ) for every s₋ᵢ. Row player: first numbers across columns. Column player: second numbers down rows.')
K.must('Vocabulary', 'Dominating/dominated: beats/is beaten by at least one. Dominant/submissive: beats/is beaten by all. One dominator is enough to delete.')
K.must('Partial order', '▷ is irreflexive, asymmetric, transitive, not complete (RPS, M and H in the Marketing War). Weak: ≥ (textbook adds > once).')
K.must('DSE', 'Everyone plays a strictly dominant strategy. Unique if it exists. PD (C, C), altruistic PD (M, M), RPS and Marketing War none.')
K.must('Rationality', 'A rational player never plays a strictly dominated strategy under any belief. Increasing transforms and h(s₋ᵢ) do not change dominance.')

T = K.topic(
    slug='dominance', topic='dominance', step=(5, 'Dominance and iterated elimination', 'aai-dom', 'Predict play without guessing: dominance, the dominant strategy equilibrium, iterated elimination, and applications to Cournot, auctions and voting.', 'Masters'),
    title='Dominance and the dominant strategy equilibrium', short='Dominance', badge='5.1', minutes=50,
    lead='Spot strategies that are worse whatever others do, learn the exact vocabulary, prove that a dominant strategy equilibrium is unique, and see where this first solution concept fails.',
    desc='Strict and weak domination and how to check them in a table, the Prisoner\'s Dilemma, altruism, RPS and the Marketing War, dominating, dominated, dominant and submissive, the partial order proof, mixed strategy domination, the voting correction, the dominant strategy equilibrium, its uniqueness proof, the rationality theorem and its report card.',
    summary='Strict and weak dominance, the four dominance words, the dominant strategy equilibrium with its uniqueness proof, and its limits.',
    keywords=['dominance', 'strictly dominated', 'dominant strategy', 'dominant strategy equilibrium', 'partial order', 'altruism', 'rationality'],
    recap='<p>A strictly dominated strategy is worse whatever others do, so a rational player never uses it. When everyone has a dominant strategy the outcome is unique, but often no such strategy exists.</p>')
