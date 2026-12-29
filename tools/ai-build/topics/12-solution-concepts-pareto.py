# Chapter 4.3: solution concepts and Pareto optimality. Source: lecture 5 (what a solution concept and an equilibrium
# are, why not a physics equilibrium, the vacuous concept against the dominant strategy concept, the four assumptions
# rational, intelligent, common knowledge, self enforcement, the lawyer threat example, existence, uniqueness and
# invariance, the Prisoner's Dilemma with altruism, Rock Paper Scissors as zero sum, the Marketing Campaign War,
# Pareto dominance and its two tests, the zero sum proof, practice problems A (farmers) and C (ride hailing), fairness)
# and lecture 6 (Pareto optimality in the dominance lecture).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('pareto', r'''
# Pareto optimal profiles of a bimatrix game
game = {("H","H"): (2,2), ("H","Mod"): (5,0),          # practice problem A, the farmers
        ("Mod","H"): (0,5), ("Mod","Mod"): (3,3)}

def dominates(x, y):            # x Pareto dominates y
    return all(a >= b for a, b in zip(x, y)) and any(a > b for a, b in zip(x, y))

for prof, pay in game.items():
    beaten_by = [p for p, q in game.items() if dominates(q, pay)]
    print(prof, pay, "Pareto optimal" if not beaten_by else f"dominated by {beaten_by[0]}")
''')

K.code('altruism', r'''
# Prisoner's Dilemma with altruism: add alpha times the other player's payoff
pd = {("M","M"): (-2,-2), ("M","C"): (-5,-1), ("C","M"): (-1,-5), ("C","C"): (-4,-4)}
for alpha in (0, 0.25, 0.5):
    g = {s: (a + alpha * b, b + alpha * a) for s, (a, b) in pd.items()}
    c_best = g[("C","M")][0] > g[("M","M")][0] and g[("C","C")][0] > g[("M","C")][0]
    print(f"alpha = {alpha}: (M,C) -> {g[('M','C')]},  confessing still dominant: {c_best}")
''')

K.lesson('concepts', 'What a solution concept is for', f'''
<h3>What will happen</h3>
<p>Now you can write down games. But a table is only a table. It says what could happen, and in it all the boxes stand next to each other as equals. If a friend asks you, &ldquo;And what&rsquo;ll the two of them do now?&rdquo;, you need something more. You need a rule that picks out a few boxes and leaves the others.</p>
<p>Such a rule is called a solution concept. It is a bit like a detective&rsquo;s method. The facts are on the table. One detective says: &ldquo;Always look for the money.&rdquo; Another one says: &ldquo;Always look for who had an opportunity.&rdquo; Different methods, and one can argue about which is better. What a method picks out is called an equilibrium of this method.</p>
<p>The word is misleading. One thinks of a swing that comes to rest. The lecturer warned against this. Nothing swings here. Equilibrium only means: &ldquo;This is what the rule has selected.&rdquo;</p>
{table(['Candidate concept', 'Prisoner\'s Dilemma answer', 'Verdict'], [
    ['"Anything can happen"', 'All four profiles', 'Always exists, but gives no advice or prediction'],
    ['Play a strategy that is best whatever others do', '(C, C)', 'Sharp and useful, but not always available'],
    ['Nash equilibrium (later in the course)', '(C, C)', 'Exists far more often']])}
<p>The first method in the table is a joke with a serious core. &ldquo;Anything can happen&rdquo; is never wrong. It is just that nobody can do anything with it. It is as if a weather service announced every day: &ldquo;There will be weather.&rdquo; The second method, &ldquo;do what is always best, whatever the others do&rdquo;, gives a sharp answer for the suspects. But in many games there is no such thing, and then it is silent. So a good method has to say something, and it has to say little.</p>
<h3>What one assumes about the people</h3>
{table(['Assumption', 'Meaning in this course'], [
    ['Rational', 'Each player maximizes her own (expected) payoff'],
    ['Intelligent', 'Each player knows every action, the outcome map and everyone\'s preferences, as well as the analyst does'],
    ['Common knowledge', 'That everyone is rational and intelligent is itself common knowledge'],
    ['Self enforcement', 'The equilibrium must hold without any outside enforcer']])}
<p>These four sentences are in the small print of every calculation in this subject. Rational does not mean cold. If somebody likes giving presents, then that is in their numbers. Intelligent here means: they have understood the game as well as you have. The third one is the tower from the last chapter, everybody knows that everybody knows. And the fourth is the one that is forgotten most quickly.</p>
{scene('the gang lawyer', '<p>Suppose each suspect in the Prisoner\'s Dilemma gets a lawyer from the same gang who threatens his family if he confesses. Both stay mum and (M, M) results. That outcome is not self enforcing. It holds only because of a third party. Remove the threat and each suspect gains by confessing alone.</p>')}
<p>With the lawyer both keep silent. So has the dilemma been solved? No, it has been replaced. The threat is in reality part of the numbers, it only did not appear in the table. If one wants to know what holds by itself, one has to take all the policemen, bosses and lawyers out of the picture, or write them honestly into the table.</p>
<h3>How one recognises a good method</h3>
{table(['Property', 'Question it asks'], [
    ['Existence', 'Does it give an answer for every game?'],
    ['Uniqueness', 'Does it pick a small set, ideally one profile? "Anything can happen" fails badly here.'],
    ['Invariance', 'Does a small change in payoffs that keeps every ranking leave the answer the same?']])}
<p>Three questions to every rule, and they are also good questions for a set of house rules. Does it always give an answer? Does it give one answer or fifteen? And does it stay the same if somebody changes something unimportant about it?</p>
''', kw=['solution concept', 'equilibrium', 'rational', 'intelligent', 'common knowledge', 'self enforcement', 'existence', 'uniqueness', 'invariance'])

K.lesson('pareto', 'Pareto optimality', f'''
<h3>Something that costs nobody anything</h3>
<p>At the school lunch table two children are unpacking their boxes. One has an apple and would rather have a banana. The other has a banana and would rather have an apple. If they swap, both are happier, and nobody has lost anything. An adult who sees this and says nothing has missed something.</p>
<p>This kind of improvement, somebody gains and nobody loses, is named after the Italian economist Vilfredo Pareto. As long as there is still such a swap, something is being wasted. If there is none left, the state is called Pareto optimal.</p>
{fxs(
    fx('Pareto dominance', '<i>s</i> Pareto dominates <i>s</i>′ ⟺ <i>v</i><sub><i>i</i></sub>(<i>s</i>) ≥ <i>v</i><sub><i>i</i></sub>(<i>s</i>′) for all <i>i</i>, and &gt; for at least one <i>j</i>', 'Nobody is worse off and someone is strictly better off.', key=True),
    fx('Pareto optimal', '<i>s</i>′ is not Pareto dominated by any profile', 'Also called Pareto efficient.', key=True))}
<p>Note the two different signs. For everybody &ldquo;at least as good&rdquo;, and for at least one &ldquo;really better&rdquo;. If nothing changes for anybody, it is not an improvement.</p>
<p>And note what this is not. It does not predict what will happen. It is a measuring stick that one holds up to a result afterwards. First one asks: &ldquo;What will they do?&rdquo; Then: &ldquo;Have they left something lying there?&rdquo;</p>
{table(['Test', 'How to apply it'], [
    ['Direct test', 'Search for a profile that is at least as good for everyone and strictly better for someone. If one exists, the candidate is not optimal.'],
    ['Improvement test', 'Try to make one player strictly better off. If every such move hurts someone, the candidate is optimal.']])}
<p>There are two ways of testing. Either one looks for a box that is better for everybody. Or one tries to do something good for one person and looks at whether it always hurts somebody. In a table the first is quicker. In real life one uses the second more often.</p>
{steps('Prisoner\'s Dilemma', [
    '(M, M) = (−2, −2) beats (C, C) = (−4, −4) for both players, so (C, C) is not Pareto optimal.',
    'Nothing beats (M, M): (M, C) is worse for player 1, (C, M) worse for player 2, (C, C) worse for both.',
    '(M, C) and (C, M) hold the best payoff for one player, so nothing can dominate them.',
    eq('Pareto optimal: (M, M), (M, C), (C, M). Not optimal: (C, C), the dominant strategy outcome')])}
<p>And there is our old acquaintance once more. Of the four boxes three are Pareto optimal. The only one that is not is precisely the one in which the two suspects end up. This is the reason why this little table has been taught for seventy years. It shows with four pairs of numbers that sensible people can arrive at the only place where something is wasted for all of them.</p>
{viz('pareto')}
<p>In the animation every box is a dot. To the right means better for the first, upwards better for the second. To test a dot, put a corner on it in your mind that opens to the top right. If there is another dot in this corner, yours is beaten. Green dots have an empty corner. Look at the marketing game with the last tip: there are three green dots, and one of them is quite lopsided.</p>
{code('pareto')}
<p><code>dominates</code> contains the two signs again: <code>all(a &gt;= b)</code> and <code>any(a &gt; b)</code>. In the output of the two farmers only the box in which both pump heavily is beaten. It is, you guessed it, the one that comes out.</p>
{steps('Marketing Campaign War (rows and columns L, M, H)', [
    'Payoffs: (L,L) 6,6. (L,M) 2,8. (L,H) 0,4. (M,L) 8,2. (M,M) 4,4. (M,H) 1,3. (H,L) 4,0. (H,M) 3,1. (H,H) 2,2.',
    '(L, L) = (6, 6) beats (M, M) and every profile with H, strictly for both players.',
    '(L, M) and (M, L) contain 8, the largest single payoff, so nothing dominates them. Nothing dominates (6, 6) either.',
    eq('Pareto optimal: (L, L), (L, M), (M, L)')])}
<p>With nine boxes it helps to look for the biggest single number first. Whoever has the 8 can only be improved by something with at least 8, and there is nothing else like that. So such a box is always safe.</p>
{note('Pareto optimality says nothing about fairness. (2, 8) and (8, 2) are Pareto optimal next to the balanced (6, 6). It only rules out waste.', 'warn')}
''', kw=['Pareto optimal', 'Pareto dominance', 'Pareto efficient', 'direct test', 'improvement test', 'Marketing Campaign War', 'fairness'])

K.lesson('zerosum', 'Zero sum games, altruism and the practice problems', f'''
<h3>If one wins, the other loses</h3>
<p>At rock, paper, scissors one gets exactly what the other loses. Such a game is called zero sum, for the two numbers in each box add up to zero. Two children and one last biscuit.</p>
<p>What does Pareto say about that? In class they began to check all nine boxes individually, and it became confusing. It can be done in three lines.</p>
{steps('Claim: in a two player zero sum game every profile is Pareto optimal', [
    'Suppose s Pareto dominates s′. Then v₁(s) ≥ v₁(s′) and v₂(s) ≥ v₂(s′), with one strict.',
    'Zero sum means v₂ = −v₁, so the second inequality says −v₁(s) ≥ −v₁(s′), that is v₁(s) ≤ v₁(s′).',
    'Together with v₁(s) ≥ v₁(s′) this forces v₁(s) = v₁(s′), and then v₂(s) = v₂(s′) too.',
    eq('No inequality is strict, a contradiction. Every profile is Pareto optimal.')])}
<p>In words: if there is only one biscuit, one can never give more to one without taking it from the other. So nothing is ever wasted. Every box is Pareto optimal, including the most unfair one. This also shows how weak the word &ldquo;optimal&rdquo; is here. And it shows something else that is important in life. Many people treat things as a biscuit that are not one. In a negotiation about a job there is not only the salary but also the working hours, the holidays, the desk by the window. As soon as two people consider different things important, there is something to swap.</p>
<h3>If one cares about the other</h3>
<p>Suppose the two suspects are brother and sister. The other one&rsquo;s years in prison hurt as well, not quite as much as one&rsquo;s own, say half as much.</p>
{fxs(fx('Altruistic payoff', '<i>v</i><sub><i>i</i></sub><sup>alt</sup>(<i>s</i>) = <i>v</i><sub><i>i</i></sub>(<i>s</i>) + ½ <i>v</i><sub><i>j</i></sub>(<i>s</i>)', 'Your own jail term at full weight plus half of the other\'s. Not an extra penalty added on top.', key=True))}
{table(['Profile', 'Original', 'With altruism ½'], [
    ['(M, M)', '(−2, −2)', '(−3, −3)'], ['(M, C)', '(−5, −1)', '(−5.5, −3.5)'], ['(C, M)', '(−1, −5)', '(−3.5, −5.5)'], ['(C, C)', '(−4, −4)', '(−6, −6)']])}
<p>Look at the first two lines. If the other one keeps silent, keeping silent now costs −3 and confessing −3.5. Suddenly keeping silent is better. The years are the same, the police are the same, the rooms are the same. Only that somebody now matters to somebody.</p>
{code('altruism')}
<p>The program tries three degrees of affection. With 0 confessing is always better. With a quarter still. With a half no longer. So a little affection is not enough, there is a threshold, and it lies at one third.</p>
{viz('pareto', pre='farmers')}
<p>Pull the slider for altruism slowly upwards and watch the orange ring. It marks what comes out. At one third it jumps to the good box.</p>
<h3>Two tasks to do on your own</h3>
{steps('Practice problem A: two farmers and one aquifer, pump Heavily (H) or Moderately (Mod)', [
    'Payoffs: (H,H) 2,2. (H,Mod) 5,0. (Mod,H) 0,5. (Mod,Mod) 3,3.',
    'H beats Mod for player 1 against H (2 &gt; 0) and against Mod (5 &gt; 3). The table is symmetric.',
    'So both pump heavily and get (2, 2). But (Mod, Mod) = (3, 3) Pareto dominates it.',
    eq('Pareto optimal: (Mod, Mod), (H, Mod), (Mod, H). The predicted outcome is the wasteful one.')])}
{steps('Practice problem C: two ride hailing apps choose driver incentives Small, Medium, Large', [
    'Payoffs: (S,S) 5,5. (S,Md) 9,2. (S,Lg) 3,3. (Md,S) 2,9. (Md,Md) 6,6. (Md,Lg) 1,4. (Lg,S) 3,3. (Lg,Md) 4,1. (Lg,Lg) 2,2.',
    '(Md, Md) = (6, 6) dominates (S, S) and all profiles with Lg.',
    '(S, Md) and (Md, S) contain 9, the largest payoff.',
    eq('Pareto optimal: (S, Md), (Md, S), (Md, Md)')])}
<p>The two farmers are perhaps the most important example in this chapter. The water under the fields belongs to nobody. Whoever pumps more has a better harvest this year. The water level falls for both. So both pump heavily, and in the end both have less. Replace the water with fish, with a road without a speed limit, or with the air.</p>
{deep('The tragedy of the commons', '<p>The farmers game is a two player preview of the tragedy of the commons, studied with n players and continuous effort next in the course. When each user of a shared resource gets the full benefit of extra use but bears only a share of the damage, self interest pushes total use above the level that would be best for the group. Elinor Ostrom\'s field work showed communities avoiding this with monitoring and graduated sanctions, which change the game rather than the players.</p>')}
<p>Elinor Ostrom travelled to such places, to fishing villages, alpine pastures and irrigation canals, and found something that comforts one. People are not helpless against this. They make themselves rules, watch each other, and hand out small punishments that grow if somebody goes on. For this she received the Nobel prize in 2009.</p>
<h3>Drawing the border</h3>
<p>If one draws all the boxes as dots, the Pareto optimal ones form a kind of edge at the top right, like the coastline of an island. This edge is called the Pareto frontier. Within the island one can still go somewhere where both have more. On the coast one can only walk along it: a bit more for one, a bit less for the other.</p>
<p>This picture is useful far beyond games. Whoever is buying a car wants it to be cheap and safe. Draw all the cars as dots. Many lie inside: there is another one that is cheaper and safer. One may cross those out without a bad conscience. On the coast remain perhaps six out of a hundred. Among these there is no &ldquo;best&rdquo;, one has to know how much safety is worth to one. The method does not decide for you, but it saves you 94 test drives.</p>
<p>With machines that learn it is the same. One program is more accurate, another one quicker, a third needs less memory. An honest comparison shows the coast and not a single winner. If somebody shows you only one dot and says &ldquo;the best model&rdquo;, ask what the axes are.</p>
{ladder(
    '<p>A rule for predicting games should always give an answer, a clear one, and not change wildly over tiny details. Separately, we can ask whether the result wastes anything that would make someone better off for free.</p>',
    '<p>Equilibrium analysis assumes rational, intelligent players, common knowledge of both, and self enforcement. Pareto dominance is ≥ for all and &gt; for one. In the Prisoner\'s Dilemma the dominant outcome (C, C) is the only profile that is not Pareto optimal. In zero sum games all profiles are optimal.</p>',
    '<p>The Pareto frontier of a game is the set of undominated payoff vectors. Folk theorems for repeated games show that patient players can sustain Pareto superior outcomes such as (M, M) as equilibria, which links efficiency to the shadow of the future.</p>',
    '<p>Measuring the price of anarchy (Koutsoupias and Papadimitriou 1999) quantifies how far equilibria can fall below the social optimum, for example in routing networks and congestion games. Multi agent learning research studies how to steer self interested learners towards Pareto efficient outcomes, through reward shaping, communication or opponent shaping.</p>')}
''', kw=['zero sum', 'Rock Paper Scissors', 'altruism', 'practice problem A', 'practice problem C', 'tragedy of the commons', 'price of anarchy'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('splitting a pizza', '<p>Two friends split a pizza 5 slices to 3. Moving one slice from one to the other helps one and hurts the other, so the split is Pareto optimal. Throwing a slice away hurts someone and helps no one, so any split that wastes slices is not. Pareto optimal does not mean fair: 8 slices to 0 is Pareto optimal too.</p>')}
{steps('Work it out: the prisoner’s dilemma', ['Payoffs: both cooperate (−1, −1), one defects (0, −3) or (−3, 0), both defect (−2, −2).', 'Defect is better for each player whatever the other does, so the equilibrium is (defect, defect).', 'Both cooperating gives (−1, −1), better for both.', eq('The equilibrium is Pareto dominated: total cost 4 against the optimum 2')])}
<p>This time the numbers are a little different from before, one year less everywhere. The pattern is the same. And the last line does something new: it counts how much is wasted altogether, 4 instead of 2.</p>
<h3>A second example: three rooms in Tønder</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Anders, Mette and Sofie are moving into a flat together in Tønder. There are three rooms: a big one facing the street, with a lorry going past at six in the morning. A small one facing the yard, as quiet as a church. And a medium one in the middle with an old stove, but dark. The rent is the same for everybody, that is how the landlord wants it.</p>
<p>They do not want to quarrel, so they draw lots. Anders gets the small quiet one. Mette the big loud one. Sofie the dark one with the stove. All of them say &ldquo;great&rdquo; and carry boxes.</p>
<p>After a week they are sitting in the kitchen. Mette has circles under her eyes. &ldquo;I&rsquo;m awake at six every morning,&rdquo; she says. &ldquo;And then I can&rsquo;t get to sleep any more.&rdquo; &ldquo;I&rsquo;m never awake at six,&rdquo; says Anders. &ldquo;Not even if the house is on fire. But I can&rsquo;t open the wardrobe if the bed&rsquo;s in there.&rdquo; They look at each other. Nobody says anything for three seconds. Then both stand up at the same time.</p>
<p>They swap. Anders sleeps through every lorry in the world, and Mette sleeps again. &ldquo;Why didn&rsquo;t we do that straight away?&rdquo; asks Mette. &ldquo;Because the lots were fair,&rdquo; says Anders. &ldquo;We thought that was enough.&rdquo; Sofie has watched the whole thing. &ldquo;And I like my stove,&rdquo; she says. &ldquo;I wouldn&rsquo;t swap with either of you.&rdquo; So now there is nothing left to swap. Every change would hurt somebody.</p>
<p>In spring Sofie moves out and Jeppe moves in. Jeppe is a carpenter, gets up at five, and says after two days: &ldquo;The big one would be wonderful for me. For the workbench.&rdquo; But the big one belongs to Anders, and he does not want to give it up. Jeppe would gain a lot from it, Anders would lose something. &ldquo;Then we&rsquo;ve got a problem,&rdquo; says Mette. &ldquo;Before, both of you wanted to give away what the other one wanted. This is different.&rdquo;</p>
<p>&ldquo;I could pay 60 euros more,&rdquo; says Jeppe, &ldquo;and you 60 less.&rdquo; Anders thinks about it. For nothing, no. For 20, no. For 60 a month the small table by the window would be all right with him, and he could save for a new bicycle. They swap. Now it is an improvement after all, for both, because the money has come into it.</p>
<p>&ldquo;And is that fair now?&rdquo; asks Mette in the evening. &ldquo;Jeppe&rsquo;s got the best room because he earns the most.&rdquo; Nobody has an answer to that straight away. Sofie, who has come to visit, warms her hands on her old stove. &ldquo;It&rsquo;s nobody&rsquo;s loss,&rdquo; she says finally. &ldquo;That&rsquo;s something different from fair.&rdquo;</p>
<h3>How much does it cost that nobody is in charge</h3>
{deep('the analysis', '<p>A good solution concept should exist for a wide class of games, give a small set of predictions, and not change under irrelevant details. Pareto optimality is a separate test of efficiency. The two can conflict, as the prisoner’s dilemma shows, which is the formal reason why contracts, repeated play and regulation exist.</p>')}
{deep('the research view', '<p>The price of anarchy (Koutsoupias and Papadimitriou 1999) is the ratio between the cost of the worst equilibrium and the optimal cost. In the dilemma above it is 4 ÷ 2 = 2. For selfish routing with linear delays it is at most 4/3 (Roughgarden and Tardos 2002), and Braess’s paradox shows adding a road can make every driver slower.</p>')}
<p>If everybody drives as suits them, the traffic becomes worse than if somebody distributed the cars sensibly. The proportion between the two is called the price of anarchy. The surprising thing is how small it often is. With simple roads the total delay is at most a third worse. So sometimes one can leave people alone. And sometimes one should build one road less: if everybody rushes to a new shortcut, everybody may take longer than before, those in the shortcut as well.</p>
{note('Pareto optimal and fair are different ideas. Pareto says nothing about how the total is shared.', 'warn')}
<h3>Why good swaps do not take place</h3>
<p>If a swap makes both happier, why does it not happen by itself? Anders and Mette lived for a week with the wrong rooms, and they saw each other every day. There were three reasons, and they are nearly always the same ones. They did not know it. Neither had said what was bothering them, out of politeness. They thought the matter was settled, because the lots had been fair. And each thought that if they said something, the other one would feel pushed.</p>
<p>With bigger things there are more reasons. One does not trust the other. Somebody would have to go first. The two never meet, because one lives in another city. A large part of the economy consists of removing precisely these obstacles. Markets, contracts, classified ads, a noticeboard in the entrance hall. They do not produce anything. They only help people who would both be glad about a swap to find each other and not to be afraid. In a flat it is enough if somebody asks once a month over dinner: &ldquo;Is there anything that one of us would gladly give away?&rdquo;</p>
<h3>A wrong belief: Pareto optimal means good</h3>
<p>The word &ldquo;optimal&rdquo; seduces one. But a kingdom in which one person owns everything and all the others nothing is Pareto optimal, for one would have to take something away from the king in order to help anybody. So Pareto is a minimum and not a goal. If something is not Pareto optimal, somebody should do something about it quickly, for it costs nobody anything. If it is, the real discussion only begins: who gets how much. No formula in this chapter takes this discussion off our hands, and it would be dishonest to pretend that one does.</p>
<h3>What you should take with you</h3>
<p>A solution concept is a rule that selects a few profiles from a game. What it selects is called an equilibrium, and it is meant to hold without a policeman. A good rule always gives an answer, and a small one. Pareto is something else, a measuring stick for afterwards: is there a box that is worse for nobody and better for somebody? With the two suspects precisely the result is wasteful. In zero sum games nothing is ever wasted. If people care enough about each other, the same table gives a better result. And Pareto optimal is not the same as fair.</p>
<p>Something for today: look for a swap in your surroundings that would hurt nobody and that nobody has suggested yet, shifts, seats, chores. Suggest it. If nothing occurs to you, ask two people what they would gladly give away.</p>
''', kw=['Pareto optimality', 'prisoner dilemma', 'price of anarchy', 'Braess paradox', 'efficiency'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Pareto optimality is', ['A solution concept that predicts play', 'A way to judge whether an outcome wastes payoff', 'The same as fairness', 'The same as Nash equilibrium'], 1,
       'It evaluates, it does not predict.', 'It asks whether someone could be made better off without hurting anyone.')
K.quiz('e', 'Which Prisoner\'s Dilemma profile is NOT Pareto optimal?', ['(M, M)', '(M, C)', '(C, M)', '(C, C)'], 3,
       'Compare with (M, M).', '(M, M) is better for both than (C, C).')
K.quiz('e', 'In a zero sum game', ['Some profiles are not Pareto optimal', 'Every profile is Pareto optimal', 'No profile is Pareto optimal', 'Only ties are Pareto optimal'], 1,
       'One player\'s gain is the other\'s loss.', 'Making one better off always makes the other worse off.')
K.quiz('e', 'Self enforcement means', ['A court enforces the outcome', 'No outside party is needed to keep the outcome', 'Players sign a contract', 'Nature picks the outcome'], 1,
       'The gang lawyer example.', 'An outcome kept only by a threat from outside is not self enforcing.')
K.quiz('m', 'The vacuous concept "anything can happen" fails which property?', ['Existence', 'Uniqueness', 'Invariance', 'Rationality'], 1,
       'It selects everything.', 'It always exists but never narrows the profiles.')
K.quiz('m', 'In the Marketing Campaign War, which profiles are Pareto optimal?', ['Only (L, L)', '(L, L), (L, M), (M, L)', 'All with H', '(M, M) only'], 1,
       '(6, 6) beats many.', '(L, L) dominates (M, M) and every H profile. (L, M) and (M, L) hold the payoff 8.')
K.quiz('m', 'In the PD with altruism ½, v₁(M, C) is', ['−5', '−5.5', '−3.5', '−6'], 1,
       '−5 + ½(−1).', 'Own −5 plus half of the other\'s −1.')
K.quiz('m', '"Intelligent" in equilibrium analysis means', ['High IQ', 'Knowing all actions, the outcome map and everyone\'s preferences', 'Maximizing payoff', 'Able to compute fast'], 1,
       'Separate from rational.', 'Rational is about maximizing. Intelligent is about knowing the game as well as the analyst.')
K.quiz('h', 'Practice problem A (farmers): the dominant strategy outcome is', ['(Mod, Mod), Pareto optimal', '(H, H), not Pareto optimal', '(H, Mod)', 'None'], 1,
       'H beats Mod against both.', '(H, H) = (2, 2) is dominated by (Mod, Mod) = (3, 3), the same structure as the Prisoner\'s Dilemma.')
K.quiz('h', 'Invariance asks that', ['The game has one equilibrium', 'Small payoff changes that keep every ranking do not change the answer much', 'All players are identical', 'Payoffs are integers'], 1,
       'Robustness.', 'A concept that flips with tiny rank preserving changes is fragile.')
K.quiz('x', 'Is (2, 8) in the Marketing War Pareto optimal?', ['No, it is unfair', 'Yes, nothing gives player 2 at least 8 with player 1 at least 2 and one strictly more', 'No, (6, 6) dominates it', 'Only if zero sum'], 1,
       'Check the column player\'s 8.', 'No profile gives player 2 eight or more except (L, M) itself.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'PD with altruism ½: what is v₁(M, M)?', '-3', '−2 + ½(−2).',
       ['Own payoff −2.', 'Half of the other\'s −2 is −1.', eq('−2 − 1 = −3')], check=-3)
K.calc('e', 'PD with altruism ½: what is v₂(M, C)?', '-3.5', 'Player 2 confessed.',
       ['Own payoff −1.', 'Half of player 1\'s −5 is −2.5.', eq('−1 − 2.5 = −3.5')], check=-3.5)
K.calc('e', 'How many profiles of the Marketing War are Pareto optimal?', '3', 'Use (6, 6).',
       ['(6, 6) dominates (M, M) and all five profiles with H.', '(L, M) and (M, L) contain the top payoff 8.', eq('3 Pareto optimal profiles')], check=3)
K.calc('m', 'How many of the 9 Rock, Paper, Scissors profiles are Pareto optimal?', '9', 'Zero sum.',
       ['Every cell sums to 0.', 'In a zero sum game no profile can dominate another.', eq('All 9')], check=9)
K.calc('m', 'Practice problem C: how many profiles does (Md, Md) Pareto dominate?', '6', 'Count cells with both payoffs below 6.',
       ['(S, S) = (5, 5).', '(S, Lg), (Md, Lg), (Lg, S), (Lg, Md), (Lg, Lg) are all below 6 in both.', eq('1 + 5 = 6')], check=6)
K.calc('m', 'PD: by how much does the total payoff fall from (M, M) to (C, C)?', '4', 'Sum both players.',
       ['(M, M) total: −4.', '(C, C) total: −8.', eq('fall = 4')], check=4)
K.calc('m', 'PD with altruism α: v₁(M, M) − v₁(C, M) = (−2 − 2α) − (−1 − 5α). For α = ½, what is it?', '0.5', 'Positive means M is the better reply to M.',
       ['−2 − 2α + 1 + 5α = −1 + 3α.', 'At α = ½: −1 + 1.5.', eq('= 0.5 &gt; 0, so M beats C against M')], check=0.5)
K.calc('h', 'PD with altruism α: at which α is player 1 indifferent between M and C against M? Four decimals.', '0.3333', 'Solve −1 + 3α = 0.',
       ['From the previous problem: v₁(M, M) − v₁(C, M) = −1 + 3α.', 'Against C: v₁(M, C) − v₁(C, C) = (−5 − α) − (−4 − 4α) = −1 + 3α as well.', eq('α = 1/3 = 0.3333')], check=1 / 3, tol=0.00005)
K.calc('h', 'Farmers game: what is the total payoff lost by self interest compared with the Pareto best symmetric outcome?', '2', '(Mod, Mod) against (H, H).',
       ['(Mod, Mod) total = 6.', '(H, H) total = 4.', eq('loss = 2')], check=2)
K.calc('h', 'A 3 × 3 game has payoffs (k, k) on the diagonal for k = 1, 2, 3 and (0, 0) elsewhere. How many profiles are Pareto optimal?', '1', 'Look for the best for both.',
       ['(3, 3) is at least as good as every cell for both players.', 'It is strictly better than every other cell for both.', eq('Only (3, 3) is Pareto optimal')], check=1)
K.calc('x', 'Price of anarchy for the PD as a cost game: total years at the worst equilibrium divided by the fewest total years. Give the ratio.', '2', 'Years, not payoffs.',
       ['Equilibrium (C, C): 4 + 4 = 8 years.', 'Best total: (M, M) with 2 + 2 = 4 years.', eq('8 ÷ 4 = 2')], check=2)

# ---------------------------------------------------------------- assignments
K.assign('pareto', 'm', 'Pareto optimal cells',
         '<p>Write <code>pareto_cells(table)</code> for a bimatrix (list of rows of [a, b]). Return the sorted list of [row, col] that no other cell Pareto dominates.</p>',
         '''
def pareto_cells(table):
    # your code here
    pass
''', [("pareto_cells([[[-2, -2], [-5, -1]], [[-1, -5], [-4, -4]]])", [[0, 0], [0, 1], [1, 0]]),
      ("pareto_cells([[[6, 6], [2, 8], [0, 4]], [[8, 2], [4, 4], [1, 3]], [[4, 0], [3, 1], [2, 2]]])", [[0, 0], [0, 1], [1, 0]]),
      ("pareto_cells([[[0, 0], [-1, 1]], [[1, -1], [0, 0]]])", [[0, 0], [0, 1], [1, 0], [1, 1]])],
         '''
def pareto_cells(table):
    cells = [(r, c, tuple(x)) for r, row in enumerate(table) for c, x in enumerate(row)]
    def dom(x, y):
        return all(a >= b for a, b in zip(x, y)) and any(a > b for a, b in zip(x, y))
    return [[r, c] for r, c, x in cells if not any(dom(y, x) for _, _, y in cells)]
''', 'Compare every cell with every other cell using the definition: ≥ in all coordinates and > in one.',
         '<p>The tests are the Prisoner\'s Dilemma, the Marketing War, and a small zero sum game where every cell is optimal.</p>')
K.assign('altruism', 'e', 'Add altruism to a game',
         '<p>Write <code>altruistic(table, alpha)</code> that returns a new bimatrix where each cell [a, b] becomes [a + alpha·b, b + alpha·a].</p>',
         '''
def altruistic(table, alpha):
    # your code here
    pass
''', [("altruistic([[[-2, -2], [-5, -1]], [[-1, -5], [-4, -4]]], 0.5)", [[[-3.0, -3.0], [-5.5, -3.5]], [[-3.5, -5.5], [-6.0, -6.0]]]),
      ("altruistic([[[1, 2]]], 0)", [[[1, 2]]])],
         '''
def altruistic(table, alpha):
    return [[[a + alpha * b, b + alpha * a] for a, b in row] for row in table]
''', 'A nested list comprehension keeps the shape.', '<p>The first test reproduces the slide: (−3, −3), (−5½, −3½), (−3½, −5½), (−6, −6).</p>')

K.must('Solution concept', 'Narrows profiles to reasonable ones. Its pick is an equilibrium. Not a physics equilibrium.')
K.must('Four assumptions', 'Rational (maximize), intelligent (know the game), common knowledge of both, self enforcement (no outside enforcer).')
K.must('Good concept', 'Existence, uniqueness, invariance. "Anything can happen" exists but is not unique.')
K.must('Pareto', 's dominates s′: ≥ for all, > for one. PD: only (C, C) fails. Marketing War: (L,L), (L,M), (M,L). Zero sum: all optimal.')
K.must('Altruism', 'vᵢ + ½vⱼ gives (−3,−3), (−5.5,−3.5), (−3.5,−5.5), (−6,−6). Mum becomes best. Pareto is not fairness.')

T = K.topic(
    slug='solution-concepts-pareto', topic='solution-concepts-pareto', step=(4, 'Games between rational agents', 'aai-games', 'Model interactions between several rational agents: normal form games, Cournot, Bertrand, public goods, solution concepts and Pareto optimality.', 'College and masters'),
    title='Solution concepts and Pareto optimality', short='Pareto', badge='4.3', minutes=45,
    lead='Learn what a solution concept must deliver and what equilibrium analysis assumes, then judge outcomes with Pareto optimality on the Prisoner\'s Dilemma, the Marketing War and zero sum games.',
    desc='Solution concepts and equilibria, the four assumptions of equilibrium analysis, self enforcement and the gang lawyer, existence, uniqueness and invariance, Pareto dominance and its two tests, the Prisoner\'s Dilemma, the Marketing Campaign War, the zero sum proof, altruism, and practice problems A and C.',
    summary='What solution concepts are, the assumptions behind them, and Pareto optimality with worked games and the zero sum proof.',
    keywords=['solution concept', 'Pareto optimality', 'equilibrium', 'zero sum', 'altruism', 'self enforcement', 'tragedy of the commons'],
    recap='<p>A solution concept picks reasonable outcomes and should exist, be sharp and be robust. Pareto optimality judges those outcomes: the Prisoner\'s Dilemma prediction (C, C) is the only wasteful profile.</p>')
