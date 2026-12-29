# Chapter 5.3: dominance at work. Source: lecture 6 (section 9, IESDS in the Cournot duopoly with the halving intervals
# [0, 45], [22.5, 45], [22.5, 33.75] and the limit 30; practice problems E1 with a = 130 giving 40, E2 the second price
# auction, E3 the first price auction, E4 below cost Bertrand prices only weakly dominated, E5 asymmetric Cournot,
# D5 the Hotelling location game, D6 discrete Bertrand, F1 the streetlamp with refunds, F2 guess two thirds of the
# average) and the voting side topic.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('halving', r'''
# IESDS in the Cournot duopoly: the surviving interval [lo, hi] shrinks towards (a - c) / 3b
a, b, c = 100, 1, 10

def br(q):
    return max(0.0, (a - c - b * q) / (2 * b))

lo, hi = 0.0, float("inf")
hi = br(0)                                  # round 1: nothing above the monopoly quantity
print("round 1:", [lo, hi])
for k in range(2, 9):
    if k % 2 == 0:
        lo = br(hi)                         # too small is now dominated
    else:
        hi = br(lo)                         # too large is now dominated
    print(f"round {k}:", [round(lo, 4), round(hi, 4)])
print("limit (a - c) / 3b =", (a - c) / (3 * b))
''')

K.code('vickrey', r'''
# Second price auction: bidding your value v never does worse than any other bid
v = 60
bids = [40, 60, 80]
rivals = [30, 50, 70, 90]
for B in rivals:                            # highest rival bid
    row = []
    for b in bids:
        pay = v - B if b > B else 0         # win and pay the second price, or lose
        row.append(pay)
    print(f"rival bid {B}: payoff when bidding 40, 60, 80 -> {row}")
''')

K.lesson('cournot', 'IESDS solves the Cournot duopoly', f'''
<h3>Nobody has a best, and yet it comes out</h3>
<p>The two airlines from chapter 4.2 are back. Each decides on a number of seats. There is no number that is always the best, for it depends on how much the other one offers. So nothing dominant. Is that the end of the method? No. For even if there is no always-best number, there are always-silly ones. And one can cross those out.</p>
<p>Think of cooking for a party. You do not know how many are coming. But forty eggs are too many in any case, even if everybody comes. So cross out forty. Your brother, who is bringing the salad, knows that you will not cook forty eggs, and can now cross something out himself.</p>
{fxs(
    fx('Profit with the rival fixed', 'π<sub><i>i</i></sub> = (<i>a</i> − <i>c</i> − <i>bq</i><sub><i>j</i></sub>) <i>q</i><sub><i>i</i></sub> − <i>b q</i><sub><i>i</i></sub>²', 'An upside down parabola in qᵢ, with its peak at the best response.'),
    fx('Best response', 'BR<sub><i>i</i></sub>(<i>q</i><sub><i>j</i></sub>) = max{{ 0, ' + frac('<i>a</i> − <i>c</i> − <i>bq</i><sub><i>j</i></sub>', '2<i>b</i>') + ' }}', 'With a = 100, b = 1, c = 10 this is max{0, (90 − qⱼ)/2}.', key=True),
    fx('Without calculus', '<i>Kq</i> − <i>bq</i>² = −<i>b</i>(<i>q</i> − ' + frac('<i>K</i>', '2<i>b</i>') + ')² + ' + frac('<i>K</i>²', '4<i>b</i>'), 'Completing the square shows the peak at q = K/2b, where K = a − c − bqⱼ.'))}
<p>The profit is a hill turned over a number of seats: too few brings little, too many ruins the price. The top lies at the best response. And the hill moves. The more the other one offers, the further to the left it is. The third box shows how one finds the top without a derivative, only by rearranging. This is useful if one has forgotten the rule.</p>
{steps('The rounds of elimination', [
    'Round 1: the peak is largest when the rival makes 0, at the monopoly quantity 45. Any q above 45 is beaten by 45 whatever the rival does. Survivors [0, 45].',
    'Round 2: the rival makes at most 45, so every peak is at least BR(45) = 22.5. Any q below 22.5 is beaten by 22.5. Survivors [22.5, 45].',
    'Round 3: the rival makes at least 22.5, so every peak is at most BR(22.5) = 33.75. Survivors [22.5, 33.75].',
    'Round 4: BR(33.75) = 28.125. Survivors [28.125, 33.75]. The width halves each round.',
    eq('Limit q* = (a − c)/3b = 30, the only survivor')])}
<p>Follow it round by round. If the other one makes nothing at all, my top is at 45. Further to the right it never is. So everything above 45 is silly, whatever happens. That is true for both. But if the other one makes 45 at most, then my top is never further to the left than 22.5. So everything below 22.5 is silly too. But if the other makes 22.5 at least, ... and so on. Each sentence begins with what the previous one has shown.</p>
{viz('cournotiesds')}
<p>In the animation this is a square that gets smaller. To the right the first company&rsquo;s quantity, upwards the second one&rsquo;s. After each round a strip falls away. Press Step and say beforehand on which side it will be cut off. It alternates.</p>
{code('halving')}
<p>The program needs two numbers, <code>lo</code> and <code>hi</code>, and cuts in turns. After eight rounds between 29.88 and 30.23 are left. The distance halves each time. After twenty rounds one could not see it with a magnifying glass any more. In the limit only 30 is left, the same number that we found in chapter 4.2 in a completely different way.</p>
<p>One should stop for a moment here. The game has infinitely many possibilities. No table can be drawn. And yet this method, whose only knowledge is what is silly, finds the one right place.</p>
{steps('Practice E1: p = 130 − Q and c = 10', [
    'BR(q) = (120 − q)/2. Round 1: [0, 60].',
    'Round 2: BR(60) = 30, so [30, 60]. Round 3: BR(30) = 45, so [30, 45].',
    'Round 4: BR(45) = 37.5. Round 5: BR(37.5) = 41.25.',
    eq('Limit 120/3 = 40, price 130 − 80 = 50, profit 40 × 40 = 1,600 each')])}
''', kw=['Cournot IESDS', 'halving interval', 'monopoly quantity', 'best response', 'completing the square', 'practice E1'])

K.lesson('auctions', 'Auctions: when truth telling is dominant', f'''
<h3>What do you write into the envelope</h3>
<p>A chair is being sold. Everybody writes a sum into an envelope, the highest gets the chair. The chair is worth 60 euros to you. What do you write?</p>
<p>If you have to pay what you have written, then certainly not 60. For then you would have a chair worth 60 for 60, and nothing is gained. So 50? Or 45? Now you begin to guess what the others will write, and that never ends.</p>
<p>William Vickrey had an idea in 1961 that sounds strange at first. The highest wins, but pays only the second highest sum.</p>
{fxs(
    fx('Second price (Vickrey)', 'payoff = <i>v</i> − <i>B</i> if <i>b</i> &gt; <i>B</i>, otherwise 0', 'The winner pays the second highest bid. Bidding b = v weakly dominates every other bid.', key=True),
    fx('First price', 'payoff = <i>v</i> − <i>b</i> if <i>b</i> &gt; <i>B</i>, otherwise 0', 'The winner pays her own bid. Overbidding is weakly dominated, but bidding v is not dominant.', key=True))}
<p>&ldquo;Then I&rsquo;ll write a million!&rdquo; is the first thought of many. &ldquo;I only pay the second one after all.&rdquo; But if the second one has written 80, you pay 80 for a chair that is worth 60 to you. &ldquo;Then I&rsquo;ll write less in order to pay less!&rdquo; But you do not pay your own sum. Writing less does not make it any cheaper. It only makes you lose sometimes when you would have liked to win.</p>
{table(['Second price, value v', 'Rival bid B below v', 'B between v and the overbid', 'B above both'], [
    ['Bid v', 'win, v − B', 'lose, 0', 'lose, 0'],
    ['Overbid b &gt; v', 'win, v − B (same)', 'win, v − B &lt; 0 (worse)', 'lose, 0']])}
<p>Go through the three columns. The only case in which writing too much makes a difference is the one in the middle, and there it does harm.</p>
{steps('Why underbidding is never better in a second price auction', [
    'If B is below the low bid, both bids win and pay B: same payoff.',
    'If B is between the low bid and v, the truthful bid wins v − B &gt; 0 while the low bid loses.',
    'If B is above v, both lose.',
    eq('Never worse, sometimes strictly better: b = v is weakly dominant')])}
<p>And too little: again there is only one case in which it makes a difference, and there it does harm as well. So the truth is never worse and sometimes better. One writes down what the thing is worth to one, closes the envelope and goes home. No guessing, no spying, no sleepless night.</p>
{viz('auction')}
<p>In the animation the violet line is the truth and the orange one your alternative. Along the bottom there is what the highest of the others has written. Take an alternative of 80 and look at where the orange line dips below zero. Then switch to the first kind of auction, in which one pays one&rsquo;s own sum. Now the violet line lies at zero everywhere, and the orange one is above it in one place. There the truth is not the best.</p>
{code('vickrey')}
<p>The output is a small table for a value of 60. In the second line, rival 50: whoever only wrote 40 gets nothing, the others 10. In the third, rival 70: whoever wrote 80 has lost 10. The middle column, the truth, is never the worst one.</p>
{scene('online ad auctions', '<p>Search engines sell ad slots in automated auctions millions of times a day. Early systems used a first price rule and bidders kept adjusting their bids against each other. The move to second price style rules was meant to make simple truthful bidding safe. Display advertising later moved back to first price with automated bid shading, which shows the trade offs are still debated.</p>')}
''', kw=['auction', 'second price', 'Vickrey', 'first price', 'truthful bidding', 'weakly dominant', 'bid shading'])

K.lesson('more', 'Voting, prices and puzzles', f'''
<h3>Two ice cream stalls on the beach</h3>
<p>A long beach, five places next to each other, one person lying at each. Two sellers choose a place. Everybody goes to the nearer one. Where do you put your stall?</p>
{steps('IESDS in the location game', [
    'Round 1: position 2 beats 1 against every rival position (4 &gt; 2.5, 2.5 &gt; 1, 2 &gt; 1.5, 2.5 &gt; 2, 3 &gt; 2.5). By symmetry 4 beats 5. Delete 1 and 5.',
    'Round 2: against rivals in {{2, 3, 4}}, position 3 earns (3, 2.5, 3), beating both 2 and 4, which earn (2.5, 2, 2.5).',
    eq('Both candidates stand at 3, the median voter')])}
<p>The outermost places are beaten by the ones next to them. One gets everything from the edge anyway, for these people have no other choice, and one is closer to the middle as well. When the edges have been crossed out, the next ones are the edges. In the end both are standing in the middle, back to back.</p>
{viz('iesds', pre='hotel', mode='all')}
<p>If you have ever wondered why three bakeries are in the same street and none in the next one, or why two parties sound so similar before an election, here is part of the answer. For the bathers it would have been better if the stalls had been at the second and at the fourth place. Then nobody would have had far to walk. But there nobody stays voluntarily.</p>
<h3>Prices in whole numbers</h3>
{steps('Prices 1 to 5, unit cost 1, 10 buyers', [
    'Against a rival price of 1 every price earns 0, so no price beats another strictly in every column. Strict IESDS deletes nothing.',
    'Weak elimination: 2 weakly beats 1 and 4 weakly beats 5. Then 3 beats 4, then 2 beats 3.',
    eq('Weak IESDS ends at (2, 2), one step above cost'),
    'But (1, 1), (2, 2) and (3, 3) are all self enforcing. Weak elimination threw two of them away.'])}
<p>Here one sees once again why one should be careful with weak crossing out. It ends at (2, 2) and has thrown away two other stable boxes on the way. If prices may be whole numbers only, there is a smallest step for undercutting, and this step protects a small profit.</p>
<p>And a price below one&rsquo;s own costs? One would think that is strictly silly. But if the other one is cheaper still, one sells nothing and makes no loss. So there is a case with a tie, and it is only weakly beaten. The strict method cannot even begin.</p>
{viz('iesds', pre='dbert', mode='weak', order='first')}
{table(['Puzzle', 'Answer'], [
    ['F1. Streetlamp with refunds when the lamp is not built', 'Contributing ties with not contributing when nobody else pays, wins with one other payer, and loses with two. Still no dominance. Refunds remove the risk but not the free riding.'],
    ['F2. Two players guess an integer in [0, 100]. Closer to two thirds of the average wins', 'The lower guess always wins, so 0 weakly dominates every other guess, but not strictly: if the rival guesses above you, both 0 and your guess win.']])}
{viz('lamp', refund=True)}
<p>The first puzzle in the table is the dark street with a refund. Now paying cannot do any harm any more, and yet it is not dominant, for if the two others pay, one would still like to be the third who does not. In the last animation you can switch the refund on and off and compare.</p>
{deep('Mechanism design in one line', '<p>The Vickrey auction and the subsidy in the Marketing War (chapter 5.2) share an idea: instead of predicting play in a given game, change the rules so that the outcome you want becomes dominant. That reverse question, choosing a game to get a desired equilibrium, is mechanism design, and the Gibbard Satterthwaite theorem marks where it runs out for voting.</p>')}
<p>This box turns the whole view round. Up to now a game was given, and we asked what happens. Vickrey asked: what do I want to happen, and what do the rules have to look like for it? This is what one does when one writes house rules, a tax law or the rules for an examination.</p>
<h3>Why the auction with an auctioneer is the same thing</h3>
<p>You know auctions from films. Somebody calls out sums, hands go up, a hammer falls. This looks completely different from the envelopes, and yet it is nearly the same game. When do you stop raising your hand? When it becomes more expensive than the thing is worth to you. If it is worth 60 to you, you stop at 60. And when does the hammer fall? When the last one but one stops. So the winner pays roughly what the second highest was willing to pay. Exactly like with Vickrey&rsquo;s envelopes.</p>
<p>So the strange rule is not strange at all. It is the usual auction, only without the hall. On many websites one enters a highest sum, and the program raises the bid for you bit by bit, just as far as is necessary. There, too, it is best to enter what the thing is really worth to you, and then to go for a walk.</p>
<p>Then why do people sit there and raise their sum at the last second? Partly because they only find out during the auction what it is worth to them. If somebody else offers 80, perhaps it really is worth more than one thought. And partly because losing hurts. Both have nothing to do with the calculation in the table, which assumes that everybody knows their own value beforehand. It is a good example of why one should always read the small print of a theorem.</p>
{ladder(
    '<p>Even when no single choice is always best, some choices are always bad. Removing them again and again can lead to one clear answer, as with two shops on a street both moving to the middle.</p>',
    '<p>Cournot IESDS halves the surviving interval each round to (a − c)/3b. In a second price auction bidding your value is weakly dominant. The location game ends at the median. Weak elimination can delete self enforcing outcomes, as in discrete Bertrand.</p>',
    '<p>For Cournot with more than two firms, IESDS no longer pins down a single quantity, while the Nash equilibrium is still unique. The revenue equivalence theorem shows first and second price auctions give the same expected revenue with independent private values.</p>',
    '<p>Generalized second price auctions for search ads are not truthful, which led to work on their equilibria (Edelman, Ostrovsky and Schwarz 2007, Varian 2007). Learning agents bidding repeatedly in first price auctions are now studied as online learning problems with regret guarantees.</p>')}
''', kw=['Hotelling', 'median voter', 'location game', 'discrete Bertrand', 'below cost prices', 'streetlamp refunds', 'guess two thirds', 'mechanism design'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('a sealed bid auction for a used bicycle', '<p>Each bidder writes a bid in an envelope. The highest bidder wins but pays the second highest bid. Your value for the bicycle is 70. Should you write 70, or try to be clever?</p>')}
{steps('Work it out: why bidding your value is safe', ['Others’ highest bid 60: bid 70, win and pay 60, gain 10. Bidding 50 loses, gain 0.', 'Others’ highest bid 80: bid 70, lose, gain 0. Bidding 90 wins but pays 80, gain −10.', 'Your bid only decides whether you win, never the price you pay.', eq('Bidding your true value is weakly dominant')])}
<p>The third line is the core. My sum decides whether I win, never what I pay. As soon as the two are separated, there is no longer any reason to cheat.</p>
<h3>A second example: the accordion of the choir in Varaždin</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The choir in Varaždin is clearing out its cellar. An accordion, red, almost as good as new, is to go to one of the members. The choir leader, Vesna, does not want any quarrelling. &ldquo;Everybody writes down in an envelope what it&rsquo;s worth to them. The highest gets it and pays what the second highest has written.&rdquo; There is a murmur. &ldquo;The second?&rdquo; &ldquo;The second.&rdquo;</p>
<p>Tena has wanted an accordion for years. She thinks about it at home. For this one she would pay 450 euros, honestly, not a cent more. But she is a careful person, and it goes against the grain with her to write such a sum on a slip. &ldquo;If I write 450, they&rsquo;ll know what I&rsquo;d pay,&rdquo; she says to her husband. She writes 320. Stjepan, a tenor, writes 400, because it is worth 400 to him. Miro writes 340.</p>
<p>On Thursday Vesna opens the envelopes. &ldquo;Stjepan, 400. He pays 340.&rdquo; Everybody claps. Tena does too, but not for long. On the way home she calculates. If she had written 450, she would have been the highest. She would have paid 400, Stjepan&rsquo;s sum. For something that was worth 450 to her. &ldquo;I wanted to save money,&rdquo; she says, &ldquo;and I&rsquo;ve saved myself the accordion.&rdquo;</p>
<p>&ldquo;But then you&rsquo;d have had to pay 400 and not 320,&rdquo; says her husband. &ldquo;I&rsquo;d never have paid 320,&rdquo; says Tena. &ldquo;That&rsquo;s the thing. What I write on the slip isn&rsquo;t the price. It&rsquo;s only the answer to the question of when I stop.&rdquo;</p>
<p>A week later an old bass drum is sold in the same way. Josip, a bass, would like to have it for his grandson. It is worth 50 to him. &ldquo;I&rsquo;ll be clever,&rdquo; he says beforehand in the pub. &ldquo;I&rsquo;ll write 200, then I&rsquo;ll get it for certain, and I&rsquo;ll pay what the second one has written, 20 or 30.&rdquo; The second one is a woman who plays in a brass band. She has written 120. Josip gets the drum. He pays 120. He carries it out past the others, and it is very quiet, apart from the drum.</p>
<p>At the third sale, a box of sheet music, everybody simply writes down what it is worth to them. It takes four minutes. &ldquo;That&rsquo;s how I&rsquo;d imagined it,&rdquo; says Vesna. &ldquo;Why didn&rsquo;t you tell us beforehand that it&rsquo;s best to be honest?&rdquo; asks Josip. &ldquo;I did,&rdquo; says Vesna. &ldquo;You didn&rsquo;t believe me.&rdquo;</p>
<h3>Why it is not done like this everywhere</h3>
{deep('the analysis', '<p>Proof sketch: let b be the highest other bid. If b < v, any bid above b wins and pays b, and bidding v does so. If b > v, winning means paying more than v, and bidding v avoids it. If b = v you get 0 either way. In no case does another bid do strictly better, and in some cases it does strictly worse.</p>')}
{deep('the research view', '<p>Search engines first ran generalised second price auctions for ad slots, which are not truthful, and much research compares them with the truthful VCG auction. Revenue equivalence says that under standard assumptions first price, second price and many other auctions earn the same expected revenue.</p>')}
<p>If this auction is so wonderful, why is not everything sold like this? For one thing one has to trust the auctioneer. Nobody sees whether the second sum really was in an envelope or was invented. For another it looks bad if somebody offers 400 and only has to pay 340. And with several advertising spaces at once, as in search engines, &ldquo;the second price&rdquo; is no longer the truth-telling rule, one has to be cleverer there. And a surprising result says that on average, under certain assumptions, the seller earns the same with the most different kinds of auction, because with the usual one everybody writes down less from the start.</p>
{note('In a second price auction you do not pay your own bid. Students who forget this conclude that shading the bid is wise.', 'warn')}
<h3>Building your own rule</h3>
<p>One can use the idea at home. Three children argue about who gets the seat at the window on the journey. &ldquo;Whoever shouts loudest&rdquo; is a rule too, but it rewards shouting. &ldquo;Whoever was quickest at the car&rdquo; rewards pushing. Try this one: each has ten points per journey and may put as many of them as they like on the window. The highest gets the seat and pays as many points as the second highest has put on it. The points that are left over count next time.</p>
<p>After three journeys something remarkable happens. Whoever feels sick in the middle puts a lot on it, and rightly so. Whoever does not really mind puts two on it and saves the rest for the choice of music. Nobody has to act or cry, because acting does not help. Whoever puts more on it than the window is worth to them will be missing the points later.</p>
<p>One will have to improve the rule, for children find every gap. That is part of it. The professionals who design auctions for radio frequencies have also overlooked gaps, and some of them were expensive. The question remains the same in a car and in a ministry: if everybody only does what is best for themselves, does what I want come out? If not, do not scold the players. Change the rule.</p>
<h3>A wrong belief: whoever says what they are willing to pay has lost</h3>
<p>In a bazaar that is true. There one&rsquo;s own word becomes the price. In this auction it is false, because the rule separates the two. So before you act cleverly, look at the rule. What does my answer influence? If it only decides whether I get something and not what I pay for it, being clever is just another word for making a mistake. Many good rules in life work like this. When children share a cake, one cuts and the other chooses. Nobody has to be an honest person for the pieces to be equally big.</p>
<h3>What you should take with you</h3>
<p>Even if no possibility is always the best, one can often cross out so many that are always bad that only one remains. With the two companies the interval halves each round until 30 is left. In an auction in which one pays the second highest sum it is best to write down one&rsquo;s true value, for one&rsquo;s own sum decides only on winning and not on the price. If one pays one&rsquo;s own sum, that is no longer true. Two sellers on a beach end up in the middle. And whoever writes rules should try to build them so that honesty is the best thing to do.</p>
<p>Something for today: divide something with somebody according to the rule &ldquo;one cuts, the other chooses&rdquo;. Then think about what would happen if the one who cuts also chose, and which possibility would then be the best for the one with the knife.</p>
''', kw=['second price auction', 'truthful bidding', 'Vickrey', 'ad auctions', 'revenue equivalence'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In the Cournot duopoly with a = 100, b = 1, c = 10, what survives round 1 of IESDS?', ['[0, 30]', '[0, 45]', '[22.5, 45]', '{30}'], 1,
       'Monopoly quantity.', 'Anything above BR(0) = 45 is dominated by 45.')
K.quiz('e', 'In a second price auction the winner pays', ['Her own bid', 'The second highest bid', 'Her value', 'Nothing'], 1,
       'Vickrey.', 'The winner pays the highest losing bid.')
K.quiz('e', 'In the location game with voters at 1 to 5, IESDS sends both candidates to', ['1', '2', '3', '5'], 2,
       'The median.', 'Positions 1 and 5 go first, then 2 and 4.')
K.quiz('e', 'In a first price auction, bidding exactly your value', ['Is dominant', 'Always gives payoff 0 when you win', 'Is dominated by overbidding', 'Guarantees a win'], 1,
       'v − v.', 'Winning at your value leaves no surplus, so shading can do better.')
K.quiz('m', 'Each round of Cournot IESDS', ['Doubles the interval', 'Halves the width of the surviving interval', 'Removes one point', 'Does nothing'], 1,
       'BR has slope −½.', 'The best response shrinks distances by a factor of 2.')
K.quiz('m', 'Why is bidding v weakly but not strictly dominant in a second price auction?', ['It is strictly dominant', 'Against some rival bids, other bids give the same payoff', 'It is dominated', 'Because of ties only'], 1,
       'Look at B below both bids.', 'When the rival bid is low, both bids win and pay B, a tie.')
K.quiz('m', 'Practice E1 (p = 130 − Q, c = 10) gives each firm', ['30', '40', '45', '60'], 1,
       '(a − c)/3b.', '120 ÷ 3 = 40.')
K.quiz('m', 'In discrete Bertrand, strict IESDS', ['Ends at (1, 1)', 'Ends at (2, 2)', 'Deletes nothing', 'Ends at (5, 5)'], 2,
       'Against a rival price of 1 everything ties.', 'Every price earns 0 against a price of 1, so no strict domination.')
K.quiz('h', 'Weak IESDS in discrete Bertrand ends at (2, 2). Which self enforcing profiles did it delete?', ['None', '(1, 1) and (3, 3)', '(4, 4)', '(5, 5)'], 1,
       'Weak elimination can remove equilibria.', 'At (1, 1) and (3, 3) no firm gains by deviating alone.')
K.quiz('h', 'Below cost prices in Bertrand are', ['Strictly dominated by c', 'Weakly but not strictly dominated by c', 'Dominant', 'Not dominated'], 1,
       'When the rival is cheaper.', 'If the rival is cheaper, both pᵢ < c and c earn 0, a tie.')
K.quiz('x', 'With refunds in the streetlamp game, contributing is', ['Strictly dominant', 'Weakly dominant', 'Not dominant either way', 'Strictly dominated'], 2,
       'Two other payers.', 'With two others paying, not paying gives 3 against 2, so free riding remains.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Cournot a = 100, b = 1, c = 10: what is BR(45)?', '22.5', '(90 − q)/2.',
       ['90 − 45 = 45.', 'Divide by 2.', eq('BR(45) = 22.5')], check=22.5)
K.calc('e', 'Same game: what is BR(22.5)?', '33.75', '(90 − 22.5)/2.',
       ['90 − 22.5 = 67.5.', 'Divide by 2.', eq('BR(22.5) = 33.75')], check=33.75)
K.calc('e', 'Second price auction, v = 60, rival bid 50. What is your payoff if you bid 60?', '10', 'You win and pay 50.',
       ['60 &gt; 50, so you win.', 'You pay the second price, 50.', eq('payoff = 60 − 50 = 10')], check=10)
K.calc('m', 'Second price auction, v = 60, rival bid 70. What is your payoff if you overbid 80?', '-10', 'You win and pay 70.',
       ['80 &gt; 70, so you win.', 'You pay 70 for an object worth 60.', eq('payoff = 60 − 70 = −10, while bidding 60 gives 0')], check=-10)
K.calc('m', 'First price auction, v = 60, rival bid 40. What is your payoff if you bid 50?', '10', 'You pay your own bid.',
       ['50 &gt; 40, so you win.', 'You pay 50.', eq('payoff = 60 − 50 = 10, better than 0 from bidding 60')], check=10)
K.calc('m', 'Practice E1: what is the market price at the limit?', '50', 'Each firm makes 40.',
       ['Q = 80.', 'P = 130 − 80.', eq('P = 50')], check=50)
K.calc('m', 'Cournot a = 100, c = 10: after round 4 the interval is [28.125, 33.75]. What is its width?', '5.625', 'Subtract.',
       ['33.75 − 28.125.', 'Round 1 width was 45.', eq('width = 5.625 = 45 ÷ 8')], check=5.625)
K.calc('h', 'Practice E5: p = 100 − Q, c₁ = 10, c₂ = 20. What is the market price at the IESDS limit? Two decimals.', '43.33', 'q₁ = 100/3, q₂ = 70/3.',
       ['q₁ = (90 − q₂)/2 and q₂ = (80 − q₁)/2 meet at q₁ = 33.33, q₂ = 23.33.', 'Q = 170/3 = 56.67.', eq('P = 100 − 56.67 = 43.33')], check=100 - 170 / 3, tol=0.005)
K.calc('h', 'Location game: what does position 3 earn against a rival at 2?', '3', 'Voters at 3, 4, 5 are nearer to 3.',
       ['Voter 1 and voter 2 are nearer to 2.', 'Voters 3, 4 and 5 are nearer to 3.', eq('3 votes')], check=3)
K.calc('h', 'Discrete Bertrand (prices 1 to 5, cost 1, 10 buyers): what does a firm earn at (3, 3)?', '10', 'Tie, half the market.',
       ['Tie, so 5 buyers each.', 'Margin 3 − 1 = 2.', eq('5 × 2 = 10')], check=10)
K.calc('x', 'Cournot IESDS with a = 100, b = 1, c = 10: how many rounds until the interval width is below 1?', '7', 'Width 45 / 2^(k−1).',
       ['After round k the width is 45 ÷ 2<sup>k−1</sup>.', 'Round 6: 45 ÷ 32 = 1.41. Round 7: 45 ÷ 64 = 0.70.', eq('7 rounds')], check=7)

# ---------------------------------------------------------------- assignments
K.assign('interval', 'm', 'Cournot elimination intervals',
         '<p>Write <code>cournot_rounds(a, b, c, k)</code> that returns the surviving interval [lo, hi] after k rounds, starting from [0, BR(0)] after round 1, then alternately raising lo to BR(hi) and lowering hi to BR(lo). Round each end to 4 decimals.</p>',
         '''
def cournot_rounds(a, b, c, k):
    # your code here
    pass
''', [("cournot_rounds(100, 1, 10, 1)", [0.0, 45.0]), ("cournot_rounds(100, 1, 10, 3)", [22.5, 33.75]), ("cournot_rounds(130, 1, 10, 5)", [37.5, 41.25])],
         '''
def cournot_rounds(a, b, c, k):
    br = lambda q: max(0.0, (a - c - b * q) / (2 * b))
    lo, hi = 0.0, br(0)
    for r in range(2, k + 1):
        if r % 2 == 0:
            lo = br(hi)
        else:
            hi = br(lo)
    return [round(lo, 4), round(hi, 4)]
''', 'Even rounds move the lower end, odd rounds the upper end.', '<p>The last test is practice E1 after five rounds.</p>')
K.assign('auction', 'e', 'Auction payoffs',
         '<p>Write <code>auction_payoff(kind, v, b, B)</code>. kind is "first" or "second", v the value, b your bid and B the highest rival bid. You win only if b &gt; B. Return your payoff.</p>',
         '''
def auction_payoff(kind, v, b, B):
    # your code here
    pass
''', [("auction_payoff('second', 60, 60, 50)", 10), ("auction_payoff('second', 60, 80, 70)", -10), ("auction_payoff('first', 60, 50, 40)", 10), ("auction_payoff('first', 60, 30, 40)", 0)],
         '''
def auction_payoff(kind, v, b, B):
    if b <= B:
        return 0
    return v - B if kind == "second" else v - b
''', 'Losing pays 0. The winner pays B in a second price auction and b in a first price auction.', '<p>The second test is the overbidding trap: winning at a price above your value.</p>')

K.must('Cournot IESDS', 'BR = max{0, (a − c − bq)/2b}. Rounds: [0, 45], [22.5, 45], [22.5, 33.75], … halving to (a − c)/3b = 30. E1: 40, price 50, profit 1,600.')
K.must('Second price auction', 'Payoff v − B if b > B. Bidding v weakly dominates every bid (never worse, sometimes better). Strategy proof.')
K.must('First price auction', 'Payoff v − b if you win. Overbidding weakly dominated, but bidding v not dominant: bidders shade.')
K.must('Location and prices', 'Hotelling 1 to 5: delete 1, 5 then 2, 4, both at 3 (median). Discrete Bertrand: strict deletes nothing, weak ends at (2, 2) losing (1, 1), (3, 3).')
K.must('Weak only', 'Below cost Bertrand prices and the guess game: weakly but not strictly dominated, so strict IESDS cannot start.')

T = K.topic(
    slug='dominance-applications', topic='dominance-applications', step=(5, 'Dominance and iterated elimination', 'aai-dom', 'Predict play without guessing: dominance, the dominant strategy equilibrium, iterated elimination, and applications to Cournot, auctions and voting.', 'Masters'),
    title='Dominance at work: Cournot, auctions and voting', short='Applications', badge='5.3', minutes=45,
    lead='Watch IESDS solve the Cournot duopoly by halving intervals, prove that truthful bidding is dominant in a second price auction, and see candidates move to the median voter.',
    desc='IESDS in the Cournot duopoly with and without calculus, practice problems E1 and E5, second and first price auctions, below cost Bertrand prices, the Hotelling location game, discrete Bertrand with strict and weak elimination, the streetlamp with refunds and the guess two thirds puzzle.',
    summary='Cournot solved by iterated elimination, truthful bidding in second price auctions, the median voter, and where weak dominance misleads.',
    keywords=['Cournot', 'IESDS', 'Vickrey auction', 'first price auction', 'Hotelling', 'median voter', 'mechanism design'],
    recap='<p>Iterated elimination solves the Cournot duopoly by halving the surviving interval to 30. In a second price auction bidding your value is weakly dominant, and two candidates on a line both end at the median.</p>')
