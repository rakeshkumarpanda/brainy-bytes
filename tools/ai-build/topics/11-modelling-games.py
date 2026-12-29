# Chapter 4.2: modelling games. Source: lecture 5 (Cournot duopoly: the airline story, price taking, inverse demand
# P = a - bq, the two case payoff, S_i = [0, inf), best response s_i = (a - c_i - b s_j)/(2b), symmetric (a - c)/(3b)
# with a = 100, c = 10 giving 30, price 40, profit 900, practice problem B (a = 40 gives 10, 20, 100), practice problem F
# with c1 = 12 and c2 = 18 giving 18 and 12) and lecture 6 (Bertrand: S_i = [0, a], the three case payoff, the
# numerical check with p2 = 40, the Bertrand paradox; the streetlamp public good with v_i = 3 x 1[sum >= 2] - s_i, the
# 8 profiles, free riding and the self enforcing profiles; the modelling recipe players, strategies, payoffs by cases).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('cournot', r'''
# Cournot: iterate best responses from any start and watch them meet at (a - c) / 3b
a, b, c1, c2 = 100, 1, 10, 10

def br(c, other):
    return max(0, (a - c - b * other) / (2 * b))

q1, q2 = 0.0, 0.0
for step in range(8):
    q1 = br(c1, q2)
    q2 = br(c2, q1)
    print(f"step {step}: q1 = {q1:7.3f}  q2 = {q2:7.3f}")
P = a - b * (q1 + q2)
print("price", round(P, 3), " profits", round((P - c1) * q1, 1), round((P - c2) * q2, 1))
''')

K.code('bertrand', r'''
# Bertrand payoff of firm 1 with the rival fixed at p2 = 40
a, b, c = 100, 1, 10

def v1(p1, p2):
    if p1 < p2:
        q = (a - p1) / b               # whole market
    elif p1 == p2:
        q = (a - p1) / (2 * b)         # split in half
    else:
        q = 0                          # nobody buys from the dearer firm
    return p1 * q - c * q

for p1 in (30, 39.9, 40, 50):
    print(f"p1 = {p1:5}: profit {v1(p1, 40):8.2f}")
''')

K.code('lamp', r'''
# Streetlamp: built if at least 2 of 3 contribute 1, worth 3 to everyone
from itertools import product

def v(i, s):
    return 3 * (sum(s) >= 2) - s[i]

for s in product((1, 0), repeat=3):
    pay = [v(i, s) for i in range(3)]
    stable = all(v(i, s) >= v(i, s[:i] + (1 - s[i],) + s[i + 1:]) for i in range(3))
    print(s, pay, "self enforcing" if stable else "")
''')

K.lesson('recipe', 'How to write any game down', f'''
<h3>Before one starts calculating</h3>
<p>Somebody comes to you with a problem. &ldquo;The people opposite have opened a snack bar as well, and now I&rsquo;m earning less. What should I do?&rdquo; You could give advice immediately. But first you would have to know a few things. Is it only the two of you? What can you change at all, the prices, the opening hours, the quantity? What happens if you become cheaper and the other one does not?</p>
<p>These questions are the recipe with which every game begins.</p>
{steps('The modelling recipe', [
    'Players: who makes a decision?',
    'Strategies: what exactly does each player choose, a quantity, a price, contribute or not? What is the smallest and largest allowed value?',
    'Payoffs: split into cases. In each case write what the player receives minus what it costs.',
    eq('Game = ⟨N, {{Sᵢ}}, {{vᵢ}}⟩')])}
<p>It looks so simple that many skip it. The lecturer complained that almost all the mistakes in class came from precisely that. The second step is where it goes wrong most often. &ldquo;What does the company choose?&rdquo; &ldquo;Its profit!&rdquo; No. The profit comes out. Nobody can choose it, otherwise everybody would choose a lot. One chooses a quantity or a price or a colour.</p>
<p>A good test: could the person do this on Monday morning without asking anybody? &ldquo;Set out ten chairs more&rdquo; they can. &ldquo;Have more guests&rdquo; they cannot.</p>
<p>In this chapter we use the recipe three times. The first two games are about the same two companies, and only in the second step is there something different. You will be astonished at how different the result is.</p>
''', kw=['modelling', 'recipe', 'players', 'strategies', 'payoffs by cases'])

K.lesson('cournot', 'Cournot: competing in quantities', f'''
<h3>Two airlines and the number of seats</h3>
<p>Two airlines fly the same route. In winter each has to decide how many seats it will offer in the summer. It cannot simply set the price as well. If there are too many seats, they have to be sold off cheaply. If there are few, people pay a lot. So the price comes from what both together have put on the market.</p>
<p>Fishermen know this. If everybody comes back with full nets, the price at the harbour falls, for everybody, also for the one who only caught little.</p>
{fxs(
    fx('Inverse demand', '<i>P</i>(<i>q</i>) = <i>a</i> − <i>bq</i> if this is ≥ 0, and 0 otherwise', 'q is the total quantity of both firms. a and b are common knowledge.'),
    fx('Cournot payoff', '<i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>, <i>s</i><sub><i>j</i></sub>) = (<i>a</i> − <i>b</i>(<i>s</i><sub><i>i</i></sub> + <i>s</i><sub><i>j</i></sub>)) <i>s</i><sub><i>i</i></sub> − <i>C</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>), &nbsp; or −<i>C</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>) if the price would be negative', 'Strategy set Sᵢ = [0, ∞), so the game is infinite.', key=True),
    fx('Best response, linear cost cᵢ', '<i>s</i><sub><i>i</i></sub> = ' + frac('<i>a</i> − <i>c</i><sub><i>i</i></sub> − <i>b s</i><sub><i>j</i></sub>', '2<i>b</i>'), 'From ∂vᵢ/∂sᵢ = a − 2bsᵢ − bsⱼ − cᵢ = 0. Your best output falls by half of the rival\'s.', key=True),
    fx('Symmetric equilibrium', '<i>s</i>* = ' + frac('<i>a</i> − <i>c</i>', '3<i>b</i>'), 'Put sⱼ = s* in the best response: 3bs* = a − c.', key=True))}
<p>The first box is the harbour: the more is there altogether, the lower the price. The second is what one company has left over: price minus cost, times quantity. And the third is the best response. Read it in words. &ldquo;The more the other one makes, the less I should make.&rdquo; This is called a reaction curve, for one can draw it as a line.</p>
{viz('cournot')}
<p>In the animation there are two such lines, one for each company. Where they cross, both are giving the best answer to each other at the same time. Take the last tip: there the other one makes nothing. Then you are alone, and the best is 45. As soon as the other one is there as well, you go down to 30. But together you now make 60 and not 45, and that is good for the passengers.</p>
{steps('Lecture numbers: a = 100, b = 1, c = 10', [
    'Each firm: s* = (100 − 10) ÷ 3 = 30.',
    'Total Q = 60, so the price is 100 − 60 = 40.',
    'Profit of each firm = (40 − 10) × 30.',
    eq('= 900 each')])}
{code('cournot')}
<p>The program lets the two react to each other in turns. First the one looks and makes 45. The other sees this and makes 22.5. Then the first corrects itself to 33.75, the other to 28.125. And so on. After eight rounds both are at 30. They have never spoken to each other. The zigzag becomes smaller and smaller, because each correction is only half as big as the other one&rsquo;s was.</p>
<p>This is not quite what the game says, by the way. In the game there is only a single decision, at the same time. But it is a good way of seeing why 30 is the point at which nobody wants to change anything any more.</p>
{steps('Practice problem F: different costs, a = 60, b = 1, c₁ = 12, c₂ = 18', [
    'Best responses: s₁ = (48 − s₂) ÷ 2 and s₂ = (42 − s₁) ÷ 2.',
    'Substitute: s₁ = 13.5 + s₁ ÷ 4, so s₁* = 18 and s₂* = 12.',
    'General formula: s₁* = (a − 2c₁ + c₂) ÷ 3b = 54 ÷ 3 = 18.',
    eq('Price 30, profits 18 × 18 = 324 and 12 × 12 = 144'),
    'The cheaper firm makes more and earns more. Constant costs do not mean equal costs.'])}
<p>If one company is cheaper, it makes more and earns more per piece. That is why the difference in profit is bigger than one would think, 324 against 144, although the costs are only 6 apart.</p>
''', kw=['Cournot', 'quantity competition', 'inverse demand', 'best response function', 'reaction curve', 'practice problem F', 'duopoly'])

K.lesson('bertrand', 'Bertrand: competing in prices', f'''
<h3>The same two companies, now with price tags</h3>
<p>Now they choose the price, and the customers decide how much of it they buy. And let us assume that both sell exactly the same thing. Two petrol stations opposite each other, with big signs. Where do you turn in?</p>
{steps('Step 2 of the recipe: the strategy set', [
    'A firm chooses a price pᵢ, not a quantity.',
    'A price cannot be negative, so pᵢ ≥ 0.',
    'The highest price the market can produce is at q = 0, which gives p = a.',
    eq('Sᵢ = [0, a]'),
    'Prices above a sell nothing, exactly like a, so they add nothing. MRP, a legal price cap, plays no part in this model.'])}
<p>Look at how carefully the second step is taken here. A price below zero is nonsense. A price above a is pointless, for nobody buys then. So everything from 0 to a. In class it took three attempts until somebody said that.</p>
{fxs(
    fx('Quantity from price', '<i>q</i> = ' + frac('<i>a</i> − <i>p</i>', '<i>b</i>'), 'Turn the demand rule around: p = a − bq gives bq = a − p.'),
    fx('Bertrand payoff', '<i>v</i><sub><i>i</i></sub> = <i>p</i><sub><i>i</i></sub> ' + frac('<i>a</i> − <i>p</i><sub><i>i</i></sub>', '<i>b</i>') + ' − <i>C</i><sub><i>i</i></sub>(' + frac('<i>a</i> − <i>p</i><sub><i>i</i></sub>', '<i>b</i>') + ') if cheaper, &nbsp; half the market (divide by 2<i>b</i>) if tied, &nbsp; −<i>C</i><sub><i>i</i></sub>(0) if dearer', 'Three cases. The −Cᵢ(0) term is a fixed cost paid even when nothing sells.', key=True))}
<p>And now the profit. It has three cases, and that is something new. I am cheaper: everybody comes to me. We are equally expensive: half and half. I am more expensive: nobody comes. Whoever writes a single formula here has forgotten something.</p>
{table(['p₁ (with p₂ = 40)', 'Case', 'Quantity', 'Profit'], [
    ['30', 'cheaper', '70', '30 × 70 − 700 = 1,400'], ['39.9', 'cheaper', '60.1', '2,397.99 − 601 = 1,796.99'], ['40', 'tie', '30', '1,200 − 300 = 900'], ['50', 'dearer', '0', '0']])}
<p>Compare the second and third rows. At 40 you earn 900. At 39.9 you earn nearly 1,797. For the sake of ten cents twice as much! What would you do? And what will the other one do tomorrow when they see your 39.9? 39.8.</p>
{viz('bertrand')}
<p>Slowly push your own price past that of the rival in the animation and watch how the profit does not slide but falls off a cliff. With the second tip the other one is at 10, exactly what it costs. Then there is no longer any price at which you earn something.</p>
{code('bertrand')}
{note('The Bertrand paradox: with equal unit cost c, the only stable prices are p₁ = p₂ = c. Two firms are enough to drive profit to zero, while Cournot firms keep the price at 40, well above cost 10.', 'exam')}
<p>This is the famous paradox. With quantities both earned well, 900 each. With prices nothing at all, although there are only two of them. The only thing that has changed is what they choose. So the second step of the recipe is not a formality. It decides on whether the companies become rich or go bankrupt.</p>
<p>In reality it is seldom so extreme. The petrol stations have regular customers, one has the better coffee, one is on the right-hand side of the road. All of this blunts the cliff. That is why companies go to so much trouble to be a little different from each other. It is their way out of this game.</p>
''', kw=['Bertrand', 'price competition', 'strategy set', 'discontinuous payoff', 'undercutting', 'Bertrand paradox', 'MRP'])

K.lesson('lamp', 'The streetlamp: a public good', f'''
<h3>The dark street</h3>
<p>Three neighbours live in a street without a lamp. A lamp would be worth 3 to each of them. It will be built if at least two of them pay 1 each. If only one pays, it is not built, and the money is gone.</p>
{fxs(fx('Streetlamp payoff', '<i>v</i><sub><i>i</i></sub>(<i>s</i>) = 3 · 1[ ∑<sub><i>j</i></sub> <i>s</i><sub><i>j</i></sub> ≥ 2 ] − <i>s</i><sub><i>i</i></sub>, &nbsp; <i>s</i><sub><i>i</i></sub> ∈ {{0, 1}}', 'The indicator 1[·] is 1 when the statement is true and 0 otherwise. Split on the sum, not on the eight profiles one by one.', key=True))}
<p>This formula, too, comes from cases. The 3 only exists if the lamp is there. The 1 one pays only if one pays. The brackets with the condition are a switch: true is 1, false is 0. The important tip is in the last sentence. Do not go through all eight possibilities one by one. Ask only: how many of the others are paying?</p>
{table(['Others who pay', 'You pay', 'You do not pay', 'Better for you'], [
    ['0', '−1 (not built)', '0', 'Do not pay'], ['1', '2 (you complete it)', '0', 'Pay, you are pivotal'], ['2', '2', '3 (free ride)', 'Do not pay']])}
<p>Then only three lines are left, and each one is a small story. Nobody else pays: then my 1 is thrown away. One other pays: then it depends on me, I am the scale&rsquo;s last weight, and paying is worth it. Two others pay: then the lamp will be there anyway, and I can stay in bed and have the light for nothing.</p>
<p>That is what makes the game so unpleasant. There is no answer that is always right. It depends on what I believe about the others.</p>
{viz('lamp')}
<p>In the animation, with the slider for the contributors, go from 0 to 3. At 0 nobody wants to be the first. At 2 everything is stable. At 3 everybody would like to jump off. Then switch on the refund: now nobody can lose anything by paying. That does not remove the free riding, but it removes the fear.</p>
{code('lamp')}
<p>The program lists all eight cases. Four of them hold together by themselves: the three with exactly two payers, and the dark one in which nobody pays. That is a sobering message. The dark street is stable. It can stay dark for ten years, although everybody wants a lamp and everybody could afford it, simply because each one is waiting for the others.</p>
{scene('all or nothing crowdfunding', '<p>A crowdfunding campaign that only charges backers if a target is reached is a threshold public good. Everyone wants the project, but each backer hopes others will cover the target. Open source maintenance and herd immunity from vaccination have the same structure: a good that nobody can be excluded from and that needs enough contributors.</p>')}
{deep('Comparing the three models', '<p>Cournot payoffs are smooth and concave in a firm\'s own quantity, so calculus finds the best response, and the price stays above cost. Bertrand payoffs jump at pᵢ = pⱼ, so there is no smooth maximum and price falls to cost. The streetlamp is finite, with two strategies each, and its interest lies in coordination and free riding rather than in calculus. Choosing the right strategy variable changes the prediction completely.</p>')}
<h3>Who else could be meant by &ldquo;lamp&rdquo;</h3>
<p>Once one has understood the pattern with the lamp, one finds it in places where nobody would look for it. An encyclopedia on the internet that everybody reads and hardly anybody writes for. A vaccination that also protects those who have not had it. The one person in the family who refills the ice cube tray. Each time it is something that one cannot take away from those who have not done anything for it.</p>
<p>What helps? Three things have proved themselves, and each one changes a different place in the table. One can remove the fear, with the refund. One can make the contributions visible, a list on the noticeboard with the names of those who have paid. Then something is added to &ldquo;do not pay&rdquo; that does not feel good. And one can keep the group small. With three neighbours each one is important, and each one knows it. With three thousand each says, quite rightly, &ldquo;It doesn&rsquo;t depend on me.&rdquo; That is why it is often a good idea to turn one big lamp into many small ones, one per staircase.</p>
<p>What seldom helps is to appeal to people&rsquo;s conscience in general. &ldquo;Everybody should...&rdquo; does not change a single number. &ldquo;Mrs Virtanen, could you take over the third share?&rdquo; changes everything, for now somebody is asked, and it does depend on them.</p>
{ladder(
    '<p>To study a game, first write down who plays, what each can choose, and what each gets in every case. Firms that choose amounts behave differently from firms that choose prices, and shared goods tempt people to let others pay.</p>',
    '<p>Cournot: sᵢ = (a − cᵢ − bsⱼ)/2b and s* = (a − c)/3b, so 30 each, price 40, profit 900. Bertrand: Sᵢ = [0, a] and a three case payoff, and price falls to cost. Streetlamp: vᵢ = 3·1[Σ ≥ 2] − sᵢ.</p>',
    '<p>With n Cournot firms s* = (a − c)/((n + 1)b), and the price tends to c as n grows, so Cournot converges to perfect competition. Bertrand with capacity limits (Edgeworth) or differentiated products restores positive margins.</p>',
    '<p>Learning agents in repeated pricing games can learn to keep prices above the Bertrand level without communicating (Calvano et al. 2020, algorithmic collusion), which is now a question for competition law. Mechanism design asks how to set rules so that public goods are funded despite free riding.</p>')}
''', kw=['streetlamp', 'public good', 'free rider', 'indicator function', 'threshold', 'pivotal', 'crowdfunding'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('two tea stalls choosing how many cups to make', '<p>Two stalls sell tea on the same street. The more cups both make, the lower the price customers will pay. Each owner decides how many cups to prepare, knowing the other is doing the same. This is a Cournot game.</p>')}
{steps('Work it out: Cournot with P = 100 − q₁ − q₂ and cost 10 per cup', ['Profit of stall 1: (100 − q₁ − q₂ − 10) q₁. Best response q₁ = (90 − q₂) ÷ 2.', 'Symmetric equilibrium: q = (90 − q) ÷ 2, so q = 30 each, price 40.', 'Profit each: (40 − 10) × 30 = 900.', eq('A single owner would make 45 cups at price 55 for 2025, or 1012.5 each if shared, more than 900')])}
<p>The green line contains something that you know from the last chapter. If the two stalls belonged to one owner, they would earn 2,025 together, more than the 1,800 now. So both would like to agree on making less. And both would like to secretly make a little more after the agreement. The law has something against such agreements, and so, as we see, does the table.</p>
<h3>A second example: the gravel road near Kuopio</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a lake near Kuopio there is a private gravel road with four houses. After the winter it is full of holes. A man with a grader would put it in order, but he only comes if 600 euros are on the table. Aino, who lives in the second house, has made a suggestion: whoever wants to, pays 200. Three are enough.</p>
<p>In April she puts a note in every letterbox. In May nobody has paid. Not even Aino. &ldquo;I didn&rsquo;t want to be the fool,&rdquo; she admits to her grandson Eero, who is studying and is spending the weekend with her. Eero takes a pencil. &ldquo;Let&rsquo;s do it properly. Who&rsquo;s playing?&rdquo; &ldquo;The four houses.&rdquo; &ldquo;What can they do?&rdquo; &ldquo;Pay or not.&rdquo; &ldquo;How much is a good road worth to you?&rdquo; Aino thinks of her exhaust pipe. &ldquo;500 a year. For the others it&rsquo;s probably about the same.&rdquo;</p>
<p>He writes down the cases. Pay, and it is done: 300 left over. Do not pay, and it is done: 500. Pay, and it is not done: 200 lost. Do not pay, and nothing happens: 0. &ldquo;You see,&rdquo; he says, &ldquo;if you think that nobody else is paying, it&rsquo;d be silly to pay. And everyone&rsquo;s thinking that.&rdquo; &ldquo;So we&rsquo;re all sensible, and the road is full of holes,&rdquo; says Aino.</p>
<p>&ldquo;What does it mean, 200 lost?&rdquo; asks Eero. &ldquo;Do you keep the money if it doesn&rsquo;t come to anything?&rdquo; She had not thought about that at all. &ldquo;No, of course they&rsquo;d get it back.&rdquo; &ldquo;It doesn&rsquo;t say so on your note.&rdquo; In the evening she writes a new one. &ldquo;If there are not three by the 1st of June, everybody will get their money back.&rdquo; Now nobody can lose anything any more. On the next day there are two envelopes in her letterbox. She adds her own. Three.</p>
<p>The road becomes as smooth as a table. The fourth house, the Virtanens, has not paid. They drive on it nevertheless. &ldquo;That&rsquo;s the 500,&rdquo; says Eero. &ldquo;I know,&rdquo; says Aino. &ldquo;I&rsquo;m not even angry. If everybody else had paid, I&rsquo;d have thought of it too.&rdquo;</p>
<p>In August there are already new holes, big ones, near the turning to the shore. Aino cannot explain it. Then one evening she sees a van with a boat trailer, heavily loaded, which belongs to somebody from the city who has rented the jetty at the end of the road. He goes up and down there every weekend. Nobody had put a note in his letterbox, because he does not have one.</p>
<p>She rings up her grandson. &ldquo;We made a mistake right in the first step,&rdquo; she says. &ldquo;There are five of us.&rdquo; The man with the boat turns out to be friendly. Nobody had ever told him that the road is private. He pays 200 straight away, and offers to bring some gravel with him in the van.</p>
<h3>When programs set the prices</h3>
{deep('the analysis', '<p>Cournot competition gives more output and lower prices than a monopoly but less than perfect competition. Bertrand competition in prices with identical goods drives the price down to cost with just two firms, the Bertrand paradox, because undercutting by a tiny amount captures the whole market. The streetlamp shows the public good problem: each person’s contribution helps everyone, so each contributes too little.</p>')}
{deep('the research view', '<p>Calvano et al. (2020) showed that simple Q-learning pricing algorithms, playing a repeated Bertrand game, learn to keep prices above the competitive level without any communication. This has become a question for competition law as more prices are set by AI.</p>')}
<p>Today it is often no longer people who change the price tags but programs, every few minutes. According to the table they ought to undercut each other until nothing is left. In experiments something else has happened. The programs learned that undercutting is punished later, and stayed at the top, without anybody having told them to and without having agreed on anything. For the customers it makes no difference whether somebody has agreed on something or not. The courts are still thinking about this.</p>
{note('The Cournot equilibrium is not the joint best outcome for the firms. Each firm ignores that its extra output lowers the other’s price.', 'warn')}
<h3>Trying the model out on what one already knows</h3>
<p>How does one know whether a model is any good before one relies on it? Let it explain something that has already happened. Eero could have done that with the first note: his table says that nobody pays, and nobody did pay. A good sign. If the table had said that everybody pays, he would have had to look for the mistake in the table and not with the neighbours.</p>
<p>Then turn a screw and see whether the answer goes in a sensible direction. What if the road were worth 5,000 to everybody? Then one would expect somebody to pay the 600 alone in the end, and the table says so too, for 4,400 is more than nothing. What if it cost only ten euros? If something silly comes out in such an extreme case, something is wrong with the cases. This takes five minutes. Engineers do it before they build a bridge, and with rules for people one ought to do it as well.</p>
<h3>A wrong belief: the model is right if it is complicated</h3>
<p>Neither Aino&rsquo;s calculation nor the one with the airlines contains the weather, the mood or the name of the pilot. Beginners want to put everything in and end up with something that nobody can calculate any more. A model is meant to leave things out. But it must leave out the right things. A forgotten feeling is not bad. A forgotten player, a wrong choice of what is being chosen, a missing case: these three turn the result upside down. So use your time for the recipe and not for the decoration.</p>
<h3>What you should take with you</h3>
<p>First write down who is playing, what each one really chooses, and what they get in every case, receipts minus costs. If companies choose quantities, the price stays above the costs and both earn something. If they choose prices and sell the same thing, they undercut each other down to the costs. With something from which nobody can be excluded, everybody waits for the others, and &ldquo;nobody pays&rdquo; is stable. If one gives the money back when it does not work out, the fear disappears, but not the temptation to let the others pay.</p>
<p>Something for today: take something that is never done in your house or office, the coffee machine that nobody cleans. Write the recipe for it on a slip, with all the players and all the cases. Then change one thing about the rules, not about the people, and see which box becomes stable.</p>
''', kw=['Cournot', 'Bertrand paradox', 'public good', 'algorithmic collusion', 'best response'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In Cournot competition firms choose', ['Prices', 'Quantities', 'Advertising', 'Locations'], 1,
       'The market sets the price.', 'Each firm picks how much to supply and P = a − bq gives the price.')
K.quiz('e', 'In Bertrand competition the strategy set of each firm is', ['[0, ∞)', '[0, a]', '{0, 1}', 'The MRP'], 1,
       'Highest price is at q = 0.', 'Prices run from 0 to a, the price at which demand is zero.')
K.quiz('e', 'Cournot with a = 100, b = 1, c = 10 gives each firm', ['20', '30', '45', '90'], 1,
       '(a − c)/3b.', '90 ÷ 3 = 30.')
K.quiz('e', 'The streetlamp is built when', ['Anyone pays', 'At least 2 of the 3 pay', 'All 3 pay', 'Never'], 1,
       'The threshold.', 'Σ sⱼ ≥ 2.')
K.quiz('m', 'Cournot best response of firm i is', ['(a − c − bsⱼ)/(2b)', '(a − c)/(3b)', '(a − c)/b', 'a − bsⱼ'], 0,
       'Differentiate profit.', 'a − 2bsᵢ − bsⱼ − c = 0.')
K.quiz('m', 'In Bertrand, if p₁ = p₂ each firm sells', ['(a − p)/b', '(a − p)/(2b)', '0', 'a/b'], 1,
       'Split the market.', 'Half of total demand (a − p)/b.')
K.quiz('m', 'In the streetlamp game, when exactly one other neighbour pays, you should', ['Pay', 'Not pay', 'Either', 'Ask for a refund'], 0,
       'You are pivotal.', 'Paying gives 2, not paying gives 0.')
K.quiz('m', 'Why is (1, 1, 1) not self enforcing in the streetlamp game?', ['The lamp is not built', 'Each player gains 1 by stopping alone', 'It costs too much', 'It is Pareto dominated'], 1,
       'Free riding.', 'With the other two still paying, a quitter gets 3 instead of 2.')
K.quiz('h', 'The Bertrand paradox says that with equal unit cost c', ['Prices are (a + c)/2', 'Prices fall to c and profits to 0', 'One firm leaves', 'Prices equal a'], 1,
       'Undercutting.', 'Any price above c can be profitably undercut.')
K.quiz('h', 'Practice problem F (a = 60, c₁ = 12, c₂ = 18): firm 1 produces', ['12', '15', '18', '20'], 2,
       '(a − 2c₁ + c₂)/3b.', '(60 − 24 + 18)/3 = 18.')
K.quiz('x', 'With n identical Cournot firms, each produces', ['(a − c)/(nb)', '(a − c)/((n + 1)b)', '(a − c)/(2b)', '(a − c)/(3b)'], 1,
       'n = 2 gives 3b.', 'The symmetric solution of n best responses gives (a − c)/((n + 1)b).')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Cournot a = 100, b = 1, c = 10: what is the market price?', '40', 'Q = 60.',
       ['Each firm: 30.', 'Q = 60.', eq('P = 100 − 60 = 40')], check=40)
K.calc('e', 'Same game: what is each firm\'s profit?', '900', '(P − c) × q.',
       ['P − c = 30.', 'q = 30.', eq('profit = 900')], check=900)
K.calc('e', 'Practice problem B: a = 40, b = 1, c = 10. What does each firm produce?', '10', '(a − c)/3b.',
       ['a − c = 30.', '3b = 3.', eq('s* = 10')], check=10)
K.calc('m', 'Practice problem B: what is each firm\'s profit?', '100', 'Price 20.',
       ['Q = 20, so P = 40 − 20 = 20.', 'P − c = 10.', eq('profit = 10 × 10 = 100')], check=100)
K.calc('m', 'Cournot a = 100, b = 1, c = 10: what is firm 1\'s best response if firm 2 produces 50?', '20', 'Plug in.',
       ['sᵢ = (100 − 10 − 50) ÷ 2.', '= 40 ÷ 2.', eq('= 20')], check=20)
K.calc('m', 'Bertrand a = 100, b = 1, c = 10, p₂ = 40: what is firm 1\'s profit at p₁ = 35?', '1625', 'Cheaper, so the whole market.',
       ['q = 100 − 35 = 65.', 'Revenue 35 × 65 = 2,275, cost 650.', eq('profit = 1,625')], check=1625)
K.calc('m', 'Practice problem F: what is firm 2\'s profit?', '144', 'Price 30, s₂ = 12.',
       ['s₁ = 18, s₂ = 12, so Q = 30 and P = 30.', 'P − c₂ = 12.', eq('profit = 12 × 12 = 144')], check=144)
K.calc('h', 'Streetlamp: what is the total payoff of all three at (1, 1, 0)?', '7', 'Two payers, lamp built.',
       ['Payers get 3 − 1 = 2 each.', 'The free rider gets 3.', eq('2 + 2 + 3 = 7')], check=7)
K.calc('h', 'Cournot with 3 identical firms, a = 100, b = 1, c = 10: what is the price?', '32.5', 'Each makes (a − c)/4.',
       ['Each firm: 90 ÷ 4 = 22.5.', 'Q = 67.5.', eq('P = 100 − 67.5 = 32.5')], check=32.5)
K.calc('h', 'Cournot a = 100, b = 1, c = 10: a monopolist would produce (a − c)/2b. How much more total profit does the monopoly earn than the duopoly?', '225', 'Compare 2 × 900 with the monopoly profit.',
       ['Monopoly: q = 45, P = 55, profit 45 × 45 = 2,025.', 'Duopoly total: 2 × 900 = 1,800.', eq('2,025 − 1,800 = 225')], check=225)
K.calc('x', 'Asymmetric Cournot: a = 100, b = 1, c₁ = 10, c₂ = 20. What is s₁*? Two decimals.', '33.33', '(a − 2c₁ + c₂)/3b.',
       ['a − 2c₁ + c₂ = 100 − 20 + 20 = 100.', 'Divide by 3.', eq('s₁* = 33.33 and s₂* = (100 − 40 + 10)/3 = 23.33')], check=100 / 3, tol=0.005)

# ---------------------------------------------------------------- assignments
K.assign('cournot', 'm', 'Cournot equilibrium with different costs',
         '<p>Write <code>cournot(a, b, c1, c2)</code> that returns [s1, s2, price] at the Cournot equilibrium with linear costs, using s₁ = (a − 2c₁ + c₂)/3b and s₂ = (a − 2c₂ + c₁)/3b. Round each to 2 decimals.</p>',
         '''
def cournot(a, b, c1, c2):
    # your code here
    pass
''', [("cournot(100, 1, 10, 10)", [30.0, 30.0, 40.0]), ("cournot(60, 1, 12, 18)", [18.0, 12.0, 30.0]), ("cournot(40, 1, 10, 10)", [10.0, 10.0, 20.0])],
         '''
def cournot(a, b, c1, c2):
    s1 = (a - 2 * c1 + c2) / (3 * b)
    s2 = (a - 2 * c2 + c1) / (3 * b)
    return [round(s1, 2), round(s2, 2), round(a - b * (s1 + s2), 2)]
''', 'Compute both quantities, then the price from the inverse demand.', '<p>The tests are the lecture example and practice problems F and B.</p>')
K.assign('bertrand', 'e', 'Bertrand payoff',
         '<p>Write <code>bertrand(p1, p2, a, b, c)</code> that returns firm 1\'s profit with unit cost c and no fixed cost, using the three cases of the lecture. Round to 2 decimals.</p>',
         '''
def bertrand(p1, p2, a, b, c):
    # your code here
    pass
''', [("bertrand(30, 40, 100, 1, 10)", 1400.0), ("bertrand(40, 40, 100, 1, 10)", 900.0), ("bertrand(50, 40, 100, 1, 10)", 0.0), ("bertrand(39.9, 40, 100, 1, 10)", 1796.99)],
         '''
def bertrand(p1, p2, a, b, c):
    if p1 < p2:
        q = (a - p1) / b
    elif p1 == p2:
        q = (a - p1) / (2 * b)
    else:
        q = 0.0
    return round((p1 - c) * q, 2)
''', 'Find the quantity from the case, then profit = (p1 − c) × q.', '<p>These are the rows of the numerical check in the lecture notes.</p>')

K.must('Recipe', 'Players, strategies (with their range), payoffs split into cases. Game = ⟨N, Sᵢ, vᵢ⟩.')
K.must('Cournot', 'P = a − bq. sᵢ = (a − cᵢ − bsⱼ)/2b, s* = (a − c)/3b. a = 100, c = 10: 30 each, P = 40, profit 900.')
K.must('Asymmetric Cournot', 's₁* = (a − 2c₁ + c₂)/3b. Practice F: 18 and 12, P = 30, profits 324 and 144.')
K.must('Bertrand', 'Sᵢ = [0, a], q = (a − p)/b. Cheaper takes all, tie splits (divide by 2b), dearer gets −Cᵢ(0). Paradox: p = c.')
K.must('Streetlamp', 'vᵢ = 3·1[Σ ≥ 2] − sᵢ, 8 profiles. Pay only when pivotal. Stable: exactly two payers, or nobody.')

T = K.topic(
    slug='modelling-games', topic='modelling-games', step=(4, 'Games between rational agents', 'aai-games', 'Model interactions between several rational agents: normal form games, Cournot, Bertrand, public goods, solution concepts and Pareto optimality.', 'College and masters'),
    title='Modelling games: Cournot, Bertrand and the streetlamp', short='Modelling games', badge='4.2', minutes=50,
    lead='Turn three real stories into games: firms choosing quantities, firms choosing prices, and neighbours deciding whether to fund a streetlamp.',
    desc='The modelling recipe, Cournot competition with inverse demand, the two case payoff and best response function, the symmetric and asymmetric equilibria with practice problems B and F, Bertrand competition with its strategy set and three case payoff, the Bertrand paradox, and the streetlamp threshold public good.',
    summary='The modelling recipe, Cournot and Bertrand duopoly, and the streetlamp public good with free riding.',
    keywords=['Cournot', 'Bertrand', 'public good', 'streetlamp', 'best response function', 'duopoly', 'free rider'],
    recap='<p>Write every game as players, strategies and payoffs by cases. Cournot firms keep prices above cost, Bertrand firms drive them down to cost, and the streetlamp shows how free riding undermines shared goods.</p>')
