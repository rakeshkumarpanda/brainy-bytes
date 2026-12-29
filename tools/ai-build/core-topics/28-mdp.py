# Chapter 10.1: Markov decision processes. The uploaded slides and transcripts do not cover this step, so it follows
# AIMA 3rd ed. chapter 17 (4th ed. chapter 16), Bellman (1957) and Howard (1960). The racing car MDP is from Berkeley
# CS188. Every number in this chapter was checked by running its code and the gridmdp animation.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()
STEP10 = (10, 'Reinforcement learning', 'cai-rl', 'Decide over time and learn from rewards: Markov decision processes, policies, Q-values, passive and active reinforcement learning, and policy search.', 'College')

K.code('vi', r'''
# Value iteration on the racing car MDP (Berkeley CS188). The car can be cool or warm. Overheated ends the race.
# T[state][action] is a list of (probability, next state, reward).
T = {"cool": {"slow": [(1.0, "cool", 1)],
              "fast": [(0.5, "cool", 2), (0.5, "warm", 2)]},
     "warm": {"slow": [(0.5, "cool", 1), (0.5, "warm", 1)],
              "fast": [(1.0, "over", -10)]}}
gamma = 0.9
V = {"cool": 0.0, "warm": 0.0, "over": 0.0}

for k in range(1, 4):
    new = {"over": 0.0}
    for s in T:
        best = None
        for a in T[s]:
            q = sum(p * (r + gamma * V[s2]) for p, s2, r in T[s][a])
            if best is None or q > best:
                best = q
        new[s] = best
    V = new
    print("after sweep", k, ":", {s: round(V[s], 3) for s in ["cool", "warm"]})
''')

K.code('pi', r'''
# Policy iteration on the same racing car MDP. Policy evaluation solves two linear equations exactly.
T = {"cool": {"slow": [(1.0, "cool", 1)],
              "fast": [(0.5, "cool", 2), (0.5, "warm", 2)]},
     "warm": {"slow": [(0.5, "cool", 1), (0.5, "warm", 1)],
              "fast": [(1.0, "over", -10)]}}
g = 0.9

def evaluate(pi):
    # V(s) = sum p (r + g V(s')). Write it as a V(cool) + b V(warm) = c for each state, then solve.
    rows = []
    for s in ["cool", "warm"]:
        a_c, a_w, c = 0.0, 0.0, 0.0
        for p, s2, r in T[s][pi[s]]:
            c = c + p * r
            if s2 == "cool":
                a_c = a_c + g * p
            if s2 == "warm":
                a_w = a_w + g * p
        rows.append((a_c, a_w, c))
    (p1, q1, c1), (p2, q2, c2) = rows
    # (1 - p1) Vc - q1 Vw = c1 and -p2 Vc + (1 - q2) Vw = c2
    det = (1 - p1) * (1 - q2) - q1 * p2
    vc = (c1 * (1 - q2) + q1 * c2) / det
    vw = ((1 - p1) * c2 + p2 * c1) / det
    return {"cool": vc, "warm": vw, "over": 0.0}

pi = {"cool": "slow", "warm": "slow"}
while True:
    V = evaluate(pi)
    print("policy", pi, "-> V =", {s: round(V[s], 2) for s in ["cool", "warm"]})
    new = {}
    for s in T:
        new[s] = max(T[s], key=lambda a: sum(p * (r + g * V[s2]) for p, s2, r in T[s][a]))
    if new == pi:
        break
    pi = new
print("optimal policy:", pi)
''')

K.lesson('mdp', 'Markov decision processes', f'''
<h3>The icy pavement</h3>
<p>It is icy, and you want to get to the bus stop. The short way leads along the canal, without a railing. The long one goes round the houses. In summer you would take the short way without thinking. Today you take the long one. Not because you would certainly slip. But because you slip sometimes, and because slipping there costs something different from slipping in front of the bakery.</p>
<p>Up to now our agents walked on dry ground. If one wanted to go right, one went right. The answer was a list of steps. On ice a list is of no use. &ldquo;Three steps straight ahead, then left&rdquo; is pointless if after the second step you are lying somewhere else.</p>
{src('Bellman (1957), Howard (1960), and AIMA 3rd ed., sections 17.1 to 17.3 (4th ed., 16.1 and 16.2). The 4 × 3 world is AIMA figure 17.1. The racing car example is from Berkeley CS188. The uploaded slides and transcripts do not cover this step.')}
{wwh('A <b>Markov decision process</b> (MDP) is a problem where an agent acts again and again in a world with chance. It has states, actions, a transition model P(s′ | s, a), a reward for each state (or each move), and usually a discount γ. The <b>Markov</b> property says the next state depends only on the current state and action, not on the past.',
     'Search assumed every action has one sure result. Real robots slip, markets move, opponents surprise. A plan as a fixed list of actions breaks the first time something unexpected happens.',
     'Instead of a plan, find a <b>policy</b> π(s): the action to take in every state. The best policy π* gets the highest expected total discounted reward from every state. It is found with the Bellman equation.')}
<p>What you need is a rule for every place: wherever I happen to be, what do I do there? This is called a policy. It is like a map with an arrow drawn on every square. If one slips, one looks at the arrow on the square on which one has landed. Nothing has to be planned anew.</p>
{table(['Part', '4 × 3 world', 'Racing car'], [
    ['States', '11 squares', 'cool, warm, overheated (end)'],
    ['Actions', 'Up, Down, Left, Right', 'slow, fast'],
    ['Transitions', 'intended move 0.8, each side 0.1', 'cool + fast: cool or warm (0.5 each), warm + fast: overheated'],
    ['Rewards', 'R = −0.04 per step, +1 and −1 at the end squares', 'slow +1, fast +2, overheating −10'],
    ['Discount', 'γ = 1', 'γ = 0.9']])}
<p>These are the parts. States: where I can be. Actions: what I can do. The transition model: where I will end up with which probability. And the rewards: what I get or pay for each step. The two examples will accompany us through the whole chapter. In the first a robot walks across a small board and slips to the side in two out of ten cases. In the second a racing car can drive slowly or fast, and if it drives fast when it is warm, it overheats and the race is over.</p>
<p>The word Markov in the name is a promise: what happens next depends only on where I am now and not on how I got there. The ice does not remember whether you came from the left or the right. If something from the past does matter, one has to put it into the state. That is why the racing car has &ldquo;warm&rdquo; as a state.</p>
<p>Compare the two examples with the road. The robot&rsquo;s board is a pavement with ice: every step can go slightly wrong, and one square is the canal. The racing car is a person at work: slow is safe and brings in little, fast brings in more, but when one is already worn out, going on fast means a breakdown. In both there is no list of steps that one could write down in the morning. There are only sentences of the kind &ldquo;if this is how it is, do that&rdquo;.</p>
{fxs(fx('Utility of a reward sequence', 'U = R₀ + γ R₁ + γ² R₂ + ... = Σ γᵗ Rₜ', 'γ between 0 and 1. With γ < 1 the sum is at most R_max ÷ (1 − γ).', key=True),
     fx('Utility of a state under π', 'U^π(s) = E[Σ γᵗ R(Sₜ) | S₀ = s, actions from π]', 'Expected discounted reward when starting in s.'),
     fx('Optimal policy', 'π*(s) = argmax over a of Σ P(s′ | s, a) U(s′)', 'One step look ahead with the true utilities.'))}
<p>One more thing is new: rewards come one after another, perhaps for ever. How does one add that up? Usually one lets later ones count a little less. γ, gamma, is this factor. With 0.9 a coin tomorrow is worth 90 cents today, the day after tomorrow 81. That is what people do too. Most would rather have ten euros today than eleven in a year.</p>
{note('Why discount: a reward now is worth more than the same reward later, an agent may stop at any time, and with γ < 1 infinite sums stay finite. γ close to 1 means a patient agent.', 'tip')}
''', kw=['MDP', 'Markov decision process', 'policy', 'transition model', 'reward', 'discount', 'utility', 'Markov property'])

K.lesson('bellmanl', 'The Bellman equation and value iteration', f'''
<h3>What is it worth to be standing here</h3>
<p>Imagine that every square had a price tag on it: &ldquo;Whoever is standing here can expect this much from now on, if they do everything right.&rdquo; If you had these price tags, everything would be simple. At each place you would look at the neighbouring squares, take into account how probable each one is, and go in the direction in which the average is highest.</p>
<p>But where do the price tags come from? What a square is worth depends on what its neighbours are worth. And that depends on their neighbours. It goes round in a circle.</p>
{src('Bellman (1957), and AIMA 3rd ed., section 17.2.')}
{wwh('The <b>Bellman equation</b> says the utility of a state is its reward plus the discounted expected utility of the next state, if the agent then acts optimally. <b>Value iteration</b> solves it by repeating the equation as an update until the values stop changing.',
     'There is one equation per state, but the max makes them non linear, so they cannot be solved like ordinary linear equations. Repeating the update always works and is simple.',
     'Start with U(s) = 0. In each sweep, set every U(s) to R(s) + γ max over a of Σ P(s′ | s, a) U(s′), using the old values. Stop when the largest change is small. Then read the policy from the values.')}
{fxs(fx('Bellman equation', 'U(s) = R(s) + γ max over a of Σ over s′ of P(s′ | s, a) U(s′)', 'One equation per state.', key=True),
     fx('Bellman update', 'U_(i+1)(s) ← R(s) + γ max over a of Σ P(s′ | s, a) U_i(s′)', 'Value iteration repeats this.'),
     fx('Contraction', '‖U_(i+1) − U‖ ≤ γ ‖U_i − U‖', 'Each sweep shrinks the error by at least γ (in the max norm), so value iteration always converges for γ < 1.'),
     fx('Stopping rule', 'if ‖U_(i+1) − U_i‖ < ε (1 − γ) ÷ γ then ‖U_(i+1) − U‖ < ε', 'A safe test for "close enough".'))}
<p>The first box puts the circle in one line, the Bellman equation. The value of a square is what I get here plus what the best next step is worth on average, a little discounted. Richard Bellman wrote it down in the 1950s, and a large part of what programs learn today is based on it.</p>
<p>&ldquo;The best next step on average&rdquo; is the part that has been added since minimax. There an opponent chose the worst for you. Here nobody chooses. The robot wants to go up, and in one case out of ten it lands on the left, in one on the right. So for each direction one adds up three neighbours, 0.8 times the one in front, 0.1 times each of the two at the side. Then one takes the direction with the biggest sum. It is expectimax from chapter 6.3, only with the price tags instead of a tree that never ends.</p>
<p>And the way out of the circle is charmingly simple. Begin with wrong price tags, all 0. Then go from square to square and write a new one, calculated from the old ones of the neighbours. That is still wrong, but less so. And again. The error gets smaller with each round, by at least the factor γ. At some point nothing moves any more. This is called value iteration.</p>
{viz('gridmdp', alg='vi')}
<p>In the first tip you see the value spread out from the exit with +1, as warmth does from a stove. First only the square next to it knows that something good is there. After the second round its neighbours do. After 22 rounds everything is calm. Then look at the arrows. In the corner at the bottom left the robot goes round the top, although the way past the −1 would be just as short. That is the canal.</p>
<p>Then try the third and the fourth. If every step hurts terribly, the robot rushes to the nearest exit, even if it is the bad one. If every step is pleasant, it never wants to go out at all. The rule of the board is the same. Only the feeling for time is different.</p>
{code('vi')}
{steps('Worked example: the first sweep for square (3,3) of the 4 × 3 world', [
    'All utilities start at 0, except the end squares: +1 and −1.',
    'Action Right: 0.8 × U(4,3) + 0.1 × U(3,3) + 0.1 × U(3,2) = 0.8 × 1 + 0 + 0 = 0.8.',
    'No other action does better.',
    eq('U₁(3,3) = −0.04 + 1 × 0.8 = 0.76')])}
<p>In the program it is the racing car. After the first round &ldquo;cool&rdquo; is worth 2 and &ldquo;warm&rdquo; is worth 1, for so far one only sees one step ahead. After the second 3.35 and 2.35. After the third 4.565 and 3.565. So the numbers climb, and they will go on climbing for a while. But look at the difference: always exactly 1. What one should do has been certain since the first round.</p>
''', kw=['Bellman equation', 'Bellman update', 'value iteration', 'contraction', 'convergence', 'stopping rule'])

K.lesson('pil', 'Policy iteration and Q-values', f'''
<h3>Then why not look at the arrows straight away</h3>
<p>This is an observation that leads to the second method. If the arrows are already right long before the price tags are, why does one wait for the price tags?</p>
{src('Howard (1960), Puterman and Shin (1978) for modified policy iteration, and AIMA 3rd ed., section 17.3.')}
{wwh('<b>Policy iteration</b> works with policies, not values. It alternates two steps: policy evaluation (find U^π for the current policy) and policy improvement (change the action in each state to the best one under those values). A <b>Q-value</b> Q(s, a) is the expected utility of taking action a in state s and acting optimally afterwards.',
     'Often the policy becomes optimal long before the values stop changing. Policy iteration stops as soon as the policy stops changing, usually after very few rounds. Q-values let an agent pick the best action without a transition model, which is the key to Q-learning in chapter 10.3.',
     'Evaluation: with the action in each state fixed, the Bellman equations lose the max and become linear, so solve them exactly (or with a few sweeps, as in modified policy iteration). Improvement: π(s) ← argmax over a of Σ P(s′ | s, a) U(s′). Stop when nothing changes.')}
<p>Policy iteration begins with any old set of arrows. &ldquo;Always go right.&rdquo; Then it asks two questions in turn. First: how good is that, if one stubbornly keeps to it? For this one calculates the price tags that belong to exactly these arrows. Second: is there a square on which another arrow would be better? If so, turn it round. If not, done.</p>
<p>It is like a shop with a set way of doing things. First you see how it is going. Then you change what is obviously stupid. Then you see again. Usually three or four rounds are enough.</p>
{fxs(fx('Policy evaluation', 'U^π(s) = R(s) + γ Σ P(s′ | s, π(s)) U^π(s′)', 'n linear equations, O(n³) to solve exactly.', key=True),
     fx('Q-value', 'Q(s, a) = Σ P(s′ | s, a) [R(s, a, s′) + γ max over a′ of Q(s′, a′)]', 'U(s) = max over a of Q(s, a).'),
     fx('Termination', 'there are |A|^|S| policies and each round is at least as good as the last', 'So policy iteration ends after a finite number of rounds.'))}
<p>Why is the first question easier than before? Because one does not have to choose any more. The arrow is fixed. So &ldquo;the best of all&rdquo; disappears from the equation, and what is left are quite ordinary equations with unknowns, such as at school.</p>
<p>In the second box there is a term that will become important in the next chapters, the Q-value. The price tag U says what it is worth to stand on a square. Q says what it is worth to stand there and do something particular. Not &ldquo;how good is this crossroads&rdquo;, but &ldquo;how good is turning left at this crossroads&rdquo;. Whoever has Q does not need a map any more in order to decide. They only have to take the largest.</p>
{viz('gridmdp', alg='pi')}
<p>The second tip lets the same robot learn in this way. Count the rounds, there are only a few.</p>
{code('pi')}
<p>The program begins cautiously with the racing car: always slow. That is worth 10 in both states, for 1 per round, for ever, with 0.9, that makes 1 divided by 0.1. Then it turns round one arrow: fast if cool. 15.5 and 14.5. After that there is nothing left to improve.</p>
{steps('Worked example: evaluate the policy (cool: fast, warm: slow) of the racing car with γ = 0.9', [
    'V(cool) = 0.5 (2 + 0.9 V(cool)) + 0.5 (2 + 0.9 V(warm)) = 2 + 0.45 V(cool) + 0.45 V(warm).',
    'V(warm) = 0.5 (1 + 0.9 V(cool)) + 0.5 (1 + 0.9 V(warm)) = 1 + 0.45 V(cool) + 0.45 V(warm).',
    'Subtract: V(cool) − V(warm) = 1. Put V(cool) = V(warm) + 1 into the second line: V(warm) = 1.45 + 0.9 V(warm).',
    eq('V(warm) = 14.5, V(cool) = 15.5')])}
<p>The two equations with two unknowns can be solved on a beer mat. The trick is to subtract them from each other. Then nearly everything falls away, and &ldquo;cool is worth 1 more than warm&rdquo; is left. That is the difference that we already saw above.</p>
<p>Which of the two should one remember? Value iteration asks &ldquo;what is it worth?&rdquo; and gets the arrows as a present at the end. Policy iteration asks &ldquo;what shall I do?&rdquo; and uses the values only to check. The first is a patient accountant, the second a craftsman who tries something, looks, and improves it. At the end both have the same map in their hands, and that has been proved.</p>
{deep('Partially observable MDPs', '<p>When the agent cannot see the state, it keeps a <b>belief state</b> b(s), a probability for each state, and updates it with Bayes’s rule after each action and percept. A POMDP is an MDP over belief states, which are continuous, so it is much harder: finding optimal POMDP policies is PSPACE-hard even for finite horizons (Papadimitriou and Tsitsiklis, 1987). Point based value iteration and online search such as POMCP make large POMDPs practical.</p>')}
<p>The box describes the hardest case: fog on the ice. You do not know exactly which square you are standing on. Then you no longer carry a place in your head but a distribution, &ldquo;probably here, perhaps there&rdquo;. And this distribution is the new state.</p>
''', kw=['policy iteration', 'policy evaluation', 'policy improvement', 'modified policy iteration', 'Q-value', 'POMDP', 'belief state'])

K.lesson('maths', 'The maths: bounds and counts', f'''
<h3>How long, how much, how certain</h3>
{fxs(
    fx('Bound on utilities', '|U(s)| ≤ R_max ÷ (1 − γ)', 'Geometric series: R_max (1 + γ + γ² + ...).', key=True),
    fx('Sweeps needed', 'N = ⌈log(2 R_max ÷ (ε (1 − γ))) ÷ log(1 ÷ γ)⌉', 'Enough sweeps for error below ε, starting from 0. It grows fast as γ nears 1.'),
    fx('Policy loss', 'if ‖U_i − U‖ < ε then ‖U^(π_i) − U‖ < 2 ε γ ÷ (1 − γ)', 'The greedy policy is good even before the values have fully converged.'),
    fx('Number of policies', '|A|^|S|', '4 × 3 world: 4⁹ = 262,144 policies for the 9 squares where a choice matters.'))}
<p>The first box you can check in your head. If I get at most 2 per round and the factor is 0.9, then altogether there can never be more than 2 divided by 0.1, that is 20. With 0.99 it would be 200. A patient agent sees more, but it also needs more rounds until its price tags are right.</p>
<p>The second says something reassuring. One does not have to wait until all the price tags are exact. If they are nearly right, then the arrows that one reads off them are also nearly the best.</p>
{steps('Worked example: two sweeps of value iteration on the racing car (γ = 0.9)', [
    'Sweep 1 (from 0): cool: slow gives 1, fast gives 2, so 2. warm: slow gives 1, fast gives −10, so 1.',
    'Sweep 2, cool, fast: 0.5 (2 + 0.9 × 2) + 0.5 (2 + 0.9 × 1) = 1.9 + 1.45 = 3.35. Slow: 1 + 0.9 × 2 = 2.8. So 3.35.',
    'Sweep 2, warm, slow: 0.5 (1 + 1.8) + 0.5 (1 + 0.9) = 1.4 + 0.95 = 2.35. Fast: −10. So 2.35.',
    eq('V₂(cool) = 3.35, V₂(warm) = 2.35')])}
<p>Calculate the second round along with it, it is only four small averages. Cool and fast: half the time one stays cool, half the time one gets warm. Each time 2 plus nine tenths of the old price tag. 1.9 plus 1.45. If you can do this, you can calculate every one of these problems. The rest is diligence.</p>
''', kw=['utility bound', 'number of sweeps', 'policy loss bound', 'number of policies'])

K.lesson('compare', 'MDP solvers compared', f'''
<h3>Which method when</h3>
{versus('Solving a known MDP', ['', 'Value iteration', 'Policy iteration', 'Modified policy iteration', 'Linear programming', 'Expectimax search (6.3)'], [
    ['Works on', 'utilities', 'policies', 'policies, with a few sweeps for evaluation', 'utilities as LP variables', 'a tree from the current state'],
    ['Cost per round', 'O(|S|² |A|)', 'O(|S|³) for exact evaluation plus O(|S|² |A|)', 'O(k |S|²) plus O(|S|² |A|)', 'polynomial overall', 'exponential in the depth'],
    ['Rounds', 'many when γ is near 1', 'few', 'few', 'one LP', 'one search per move'],
    ['Best for', 'simple and general', 'small state spaces', 'the usual choice in practice', 'theory: MDPs are solvable in polynomial time', 'huge state spaces, online decisions']],
    'value iteration is the easiest to write, and policy iteration usually needs fewer rounds. All of them need the full model, which reinforcement learning (next chapters) does without.')}
<p>If there are few states, policy iteration, it needs few rounds. If there are many, value iteration, each round is cheap. And if there are so many that nobody can put a price tag on each, for example in chess, one can only look ahead from where one is standing, as in chapter 6.3. Or one learns the values, and that is what the next three chapters are about.</p>
{scene('MDPs in the real world', '<p>MDPs plan maintenance (when to repair a machine as it wears), stock control (how much to order each week), medical treatment plans (when to change a drug), and robot navigation with wheel slip. Airline seat pricing and the energy grid also use dynamic programming over MDP models.</p>')}
<p>The examples in the scene have something in common. &ldquo;Repair now or later.&rdquo; &ldquo;Order now or wait.&rdquo; &ldquo;Change the medicine or watch for another week.&rdquo; Each time today&rsquo;s best is not the best in the long run, and each time chance has a say. As soon as you notice these two, you have one of these problems in front of you.</p>
''', kw=['comparison', 'linear programming', 'expectimax', 'applications'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the ice to the fog</h3>
{ladder(
    '<p>A policy is a rule book: in this situation, do this. The value of a situation is how much reward you expect from it on average if you follow the best rule book.</p>',
    '<p>MDP = states, actions, P(s′ | s, a), R, γ. Bellman equation, value iteration (contraction by γ), policy iteration (evaluate, improve), Q-values.</p>',
    '<p>Bounds: utilities at most R_max ÷ (1 − γ), stopping rule ε (1 − γ) ÷ γ, policy loss 2εγ ÷ (1 − γ). MDPs are P-complete (Papadimitriou and Tsitsiklis, 1987), POMDPs are much harder.</p>',
    '<p>Research: approximate dynamic programming with function approximation, factored MDPs that exploit structure, safe and constrained MDPs, and large scale planning with learned models (as in MuZero, Schrittwieser and others, 2020).</p>')}
<h3>A second example: the coffee machine in Oradea</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Radu runs a tiny café in Oradea with one big Italian machine. On a normal day he has 100 lei left over. The machine calcifies. One hears it: it hisses. As long as it does not hiss, it goes on without trouble, and on one day out of five it begins to hiss. When it hisses, he can descale it, which costs him half the morning, and then only 40 lei are left for that day. Or he goes on. Then it breaks down on one day out of two, and the repair costs 500.</p>
<p>It is hissing. &ldquo;Today 100 or today 40,&rdquo; says Radu to his sister Ioana, who is a bookkeeper. &ldquo;That&rsquo;s not difficult.&rdquo; &ldquo;Today,&rdquo; says Ioana. &ldquo;And tomorrow?&rdquo;</p>
<p>She takes a serviette and draws three circles: quiet, hissing, broken. &ldquo;What is it worth to have a machine that&rsquo;s quiet?&rdquo; &ldquo;100.&rdquo; &ldquo;No. That&rsquo;s what it brings in today. What&rsquo;s it worth from now on, with everything that comes?&rdquo; Radu does not know. Neither does she. &ldquo;Then we&rsquo;ll guess,&rdquo; says Ioana. &ldquo;Everything nought.&rdquo; She counts tomorrow&rsquo;s money at nine tenths, because nobody knows what will be.</p>
<p>Round one: quiet brings 100, hissing also 100 if one goes on. Broken −500. Round two. Quiet: 100, and then 0.9 of what comes. Hissing and going on: 100, and then half of the time broken, with its −500. That is suddenly no longer 100. That is minus 80. And descaling: 40, plus nine tenths of a quiet machine, 130. &ldquo;It&rsquo;s turned round,&rdquo; says Radu. &ldquo;It turned round in the second round,&rdquo; says Ioana, &ldquo;but we&rsquo;ll go on until it settles.&rdquo;</p>
<p>It takes them two serviettes and a calculator. At the end there are three numbers. Quiet: about 908. Hissing: about 858, if one descales. If one goes on, only 629. Broken: about 318. &ldquo;So the difference isn&rsquo;t 60 lei,&rdquo; says Radu slowly. &ldquo;It&rsquo;s 229. In the other direction.&rdquo;</p>
<p>&ldquo;And if it&rsquo;s not hissing, should I descale it as a precaution?&rdquo; That is a good question. They work it out: 858 against 908. No. Listen first.</p>
<p>He sticks a note on the machine: &ldquo;Quiet: carry on. Hissing: descale.&rdquo; Two lines. Ioana looks at it. &ldquo;You don&rsquo;t need anything else. No matter what happened yesterday.&rdquo;</p>
<p>In the autumn a man comes who wants to take over the café. Radu still has it for four days. It is hissing. He stands there with the descaler in his hand and thinks about it, and he is ashamed of what he is thinking. If somebody only has four days left, the later ones count for nothing. Then it would be better to go on. &ldquo;What does your note say?&rdquo; asks Ioana on the phone. He descales it. &ldquo;But not because of the numbers,&rdquo; he says.</p>
<h3>A wrong belief: the best action is the one that brings in the most today</h3>
<p>100 is more than 40. That is why so many machines break down, and not only machines. The value of an action consists of two parts: what it gives now, and where it leaves you. The second is invisible, it is not written on any receipt. All that the Bellman equation does is to write a number next to it, so that the two can be compared.</p>
''', kw=['P-complete', 'factored MDP', 'approximate dynamic programming', 'MuZero'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>If chance has a say, one does not need a list but an arrow for every place. For that one gives each state a value: what I get here plus the discounted average of the best next step. One begins with wrong values and repeats the calculation until nothing moves any more. Or one begins with any old arrows, calculates how good they are, and turns round the bad ones. How patient one is is contained in γ, and it can turn the best decision round.</p>
{recap([
    'An MDP has states, actions, P(s′ | s, a), rewards and a discount γ. A solution is a policy π(s).',
    'Bellman equation: U(s) = R(s) + γ max over a of Σ P(s′ | s, a) U(s′).',
    'Value iteration repeats the Bellman update. It converges because each sweep shrinks the error by γ. In the 4 × 3 world U(1,1) = 0.705.',
    'Policy iteration alternates exact evaluation (linear equations) and greedy improvement, and stops after a few rounds.',
    'Q(s, a) = Σ P(s′ | s, a) [R + γ max Q(s′, a′)] gives the best action without a model, the bridge to reinforcement learning.'],
    'chapter 10.2 learns utilities when the agent does not know P or R: passive reinforcement learning.')}
<p>Something for today: find something that you put off again and again. Draw three states and the arrows between them, and guess how probable each is per week. Then compare not what today brings, but where each of the two decisions leaves you.</p>
{nbcard('mdp', 'Run value iteration and policy iteration on the racing car MDP, then write discounted returns, a Bellman update and value iteration with policy extraction yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A policy π in an MDP is', ['a fixed list of actions', 'a rule giving an action for every state', 'the reward function', 'the transition model'], 1,
       'State to action.', 'It works whatever state the agent ends up in.')
K.quiz('e', 'The Markov property says the next state depends on', ['the whole history', 'only the current state and action', 'only the reward', 'nothing'], 1,
       'No memory needed.', 'P(s′ | s, a).')
K.quiz('e', 'With γ = 0.5, the rewards 1, 1, 1 are worth', ['3', '1.75', '1.5', '2'], 1,
       '1 + 0.5 + 0.25.', 'Each later reward counts half as much.')
K.quiz('e', 'Value iteration starts with', ['the optimal policy', 'U(s) = 0 for all states (or any values)', 'a random transition model', 'Q = 1'], 1,
       'Any start works.', 'The contraction pulls every start to the same answer.')
K.quiz('m', 'Why does value iteration converge when γ < 1?', ['the states are finite', 'the Bellman update is a contraction by γ in the max norm', 'rewards are positive', 'it uses search'], 1,
       'Error shrinks each sweep.', '‖U_(i+1) − U‖ ≤ γ ‖U_i − U‖.')
K.quiz('m', 'Policy evaluation is easier than solving the Bellman equation because', ['it has fewer states', 'with the action fixed there is no max, so the equations are linear', 'it ignores rewards', 'it is random'], 1,
       'No max.', 'Solve n linear equations.')
K.quiz('m', 'In the 4 × 3 world with R = −0.04, the policy in square (3,1) goes', ['Up, towards −1', 'Left, the long way round', 'Right', 'Down'], 1,
       'Risk of slipping into −1.', 'Going Up from (3,1) to (3,2) passes next to the −1 square, so the long way is safer.')
K.quiz('m', 'U(s) and Q(s, a) are linked by', ['U = Q × γ', 'U(s) = max over a of Q(s, a)', 'Q = U + R', 'they are unrelated'], 1,
       'Best action.', 'The utility of a state is the value of its best action.')
K.quiz('h', 'With R_max = 1 and γ = 0.9, utilities can be at most', ['1', '9', '10', '0.9'], 2,
       'R_max ÷ (1 − γ).', '1 ÷ 0.1 = 10.')
K.quiz('h', 'Policy iteration always stops because', ['it uses a stopping rule on values', 'there are finitely many policies and each round never gets worse', 'γ < 1', 'the model is known'], 1,
       '|A|^|S| policies.', 'A policy cannot repeat once improved.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: in the 4 × 3 world, as R becomes very negative (R < −1.63), the optimal policy', ['avoids both exits', 'heads for the nearest exit, even the −1 square', 'stays still', 'goes round the long way'], 1,
       'Life hurts more than −1.', 'Ending fast costs less than staying.')
K.quiz('x', 'In the style of a Stanford CS234 exam: which statement about modified policy iteration is true?', ['it never converges', 'it runs only k sweeps of evaluation per round, which sits between value iteration (k = 1) and policy iteration (k → ∞)', 'it needs no model', 'it is slower than both'], 1,
       'Interpolates.', 'With k = 1 it is close to value iteration.')

# ---------------------------------------------------------------- calc
K.calc('e', 'Discounted return of rewards 1, 1, 1, ... for ever, with γ = 0.9.', '10', 'Geometric series.',
       ['1 + 0.9 + 0.81 + ...', '= 1 ÷ (1 − 0.9).', eq('10')], check=10)
K.calc('e', 'A trial in the 4 × 3 world: 7 steps at −0.04, then +1. Its total reward with γ = 1.', '0.72', '−0.28 + 1.',
       ['7 × (−0.04) = −0.28.', 'Add the +1.', eq('0.72')], check=0.72, tol=0.0005)
K.calc('e', 'Upper bound on utilities with R_max = 2 and γ = 0.8.', '10', 'R_max ÷ (1 − γ).',
       ['1 − 0.8 = 0.2.', '2 ÷ 0.2.', eq('10')], check=10)
K.calc('m', 'First sweep of value iteration for (3,3) in the 4 × 3 world.', '0.76', 'Action Right reaches +1 with 0.8.',
       ['Σ P U = 0.8 × 1 + 0.1 × 0 + 0.1 × 0 = 0.8.', 'Add R = −0.04.', eq('0.76')], check=0.76, tol=0.0005)
K.calc('m', 'Racing car, γ = 0.9: V₂(cool) after two sweeps from 0.', '3.35', 'V₁ = (cool 2, warm 1).',
       ['fast: 0.5 (2 + 1.8) + 0.5 (2 + 0.9) = 1.9 + 1.45.', 'slow: 1 + 1.8 = 2.8.', eq('max = 3.35')], check=3.35, tol=0.0005)
K.calc('m', 'Racing car, γ = 0.9: V₂(warm).', '2.35', 'slow is best.',
       ['slow: 0.5 (1 + 1.8) + 0.5 (1 + 0.9) = 1.4 + 0.95.', 'fast: −10.', eq('2.35')], check=2.35, tol=0.0005)
K.calc('m', 'How many deterministic policies does the 4 × 3 world have (9 squares where a choice matters, 4 actions)?', '262144', '4⁹.',
       ['4 choices in each of 9 squares.', '4⁹ = 262,144.', eq('262144')], check=262144)
K.calc('h', 'Racing car, γ = 0.9, policy (cool: fast, warm: slow): V(cool).', '15.5', 'Solve the two linear equations.',
       ['V(cool) − V(warm) = 1.', 'V(warm) = 1.45 + 0.9 V(warm), so V(warm) = 14.5.', eq('V(cool) = 15.5')], check=15.5, tol=0.0005)
K.calc('h', 'Stopping rule: with ε = 0.01 and γ = 0.9, stop when the largest change is below ε(1 − γ) ÷ γ. Give 5 decimals.', '0.00111', '0.01 × 0.1 ÷ 0.9.',
       ['0.01 × 0.1 = 0.001.', 'Divide by 0.9.', eq('≈ 0.00111')], check=0.00111, tol=0.00001)
K.calc('x', 'Policy loss bound: values within ε = 0.01 of optimal, γ = 0.9. Bound on ‖U^π − U‖ = 2εγ ÷ (1 − γ).', '0.18', '2 × 0.01 × 0.9 ÷ 0.1.',
       ['2 × 0.01 × 0.9 = 0.018.', 'Divide by 0.1.', eq('0.18')], check=0.18, tol=0.0005)

# ---------------------------------------------------------------- assignments
CAR = '''T = {"cool": {"slow": [(1.0, "cool", 1)],
              "fast": [(0.5, "cool", 2), (0.5, "warm", 2)]},
     "warm": {"slow": [(0.5, "cool", 1), (0.5, "warm", 1)],
              "fast": [(1.0, "over", -10)]}}   # T[s][a] = list of (probability, next state, reward)
'''
K.assign('ret', 'e', 'Discounted return',
         '<p>Write <code>discounted_return(rewards, gamma)</code> = Σ gammaᵗ × rewards[t].</p>',
         '''
def discounted_return(rewards, gamma):
    # your code here
    pass
''', [("discounted_return([1, 1, 1], 0.5)", 1.75), ("round(discounted_return([-0.04] * 7 + [1], 1), 2)", 0.72),
      ("round(discounted_return([0, 0, 10], 0.9), 2)", 8.1), ("discounted_return([], 0.9)", 0.0)],
         '''
def discounted_return(rewards, gamma):
    total = 0.0
    factor = 1.0
    for r in rewards:
        total = total + factor * r
        factor = factor * gamma
    return total
''', 'Keep a factor that starts at 1 and is multiplied by gamma after each reward.', '<p>Test 3: 10 × 0.9² = 8.1.</p>')
K.assign('bellman', 'm', 'One Bellman update',
         '<p>Write <code>bellman(V, gamma)</code> for the racing car T: return a new dictionary with V(s) = max over a of Σ p (r + gamma V(s′)) for "cool" and "warm", and 0.0 for "over".</p>',
         CAR + '''
def bellman(V, gamma):
    # your code here
    pass
''', [("bellman({'cool': 0.0, 'warm': 0.0, 'over': 0.0}, 0.9)", {'cool': 2.0, 'warm': 1.0, 'over': 0.0}),
      ("{s: round(v, 2) for s, v in bellman({'cool': 2.0, 'warm': 1.0, 'over': 0.0}, 0.9).items()}", {'cool': 3.35, 'warm': 2.35, 'over': 0.0}),
      ("{s: round(v, 2) for s, v in bellman({'cool': 15.5, 'warm': 14.5, 'over': 0.0}, 0.9).items()}", {'cool': 15.5, 'warm': 14.5, 'over': 0.0})],
         CAR + '''
def bellman(V, gamma):
    new = {"over": 0.0}
    for s in T:
        best = None
        for a in T[s]:
            q = 0.0
            for p, s2, r in T[s][a]:
                q = q + p * (r + gamma * V[s2])
            if best is None or q > best:
                best = q
        new[s] = best
    return new
''', 'For each state, compute a Q value per action and keep the largest.', '<p>Test 3: the optimal values do not change under the update, since they solve the Bellman equation.</p>')
K.assign('vi', 'h', 'Value iteration with the policy',
         '<p>Write <code>solve(gamma)</code> for the racing car: repeat Bellman updates from all zeros until the largest change is below 1e-9, then return (V, policy), where policy maps "cool" and "warm" to the best action.</p>',
         CAR + '''
def solve(gamma):
    # your code here
    pass
''', [("solve(0.9)[1]", {'cool': 'fast', 'warm': 'slow'}), ("round(solve(0.9)[0]['cool'], 2)", 15.5),
      ("solve(0.1)[1]", {'cool': 'fast', 'warm': 'slow'}), ("round(solve(0.5)[0]['warm'], 3)", 2.5)],
         CAR + '''
def q_value(V, s, a, gamma):
    total = 0.0
    for p, s2, r in T[s][a]:
        total = total + p * (r + gamma * V[s2])
    return total

def solve(gamma):
    V = {"cool": 0.0, "warm": 0.0, "over": 0.0}
    while True:
        new = {"over": 0.0}
        change = 0.0
        for s in T:
            best = max(q_value(V, s, a, gamma) for a in T[s])
            new[s] = best
            change = max(change, abs(best - V[s]))
        V = new
        if change < 1e-9:
            break
    policy = {}
    for s in T:
        best_a = None
        for a in T[s]:
            if best_a is None or q_value(V, s, a, gamma) > q_value(V, s, best_a, gamma):
                best_a = a
        policy[s] = best_a
    return V, policy
''', 'Loop until the change is tiny, then pick the action with the largest Q value in each state.', '<p>Test 4, γ = 0.5: V(cool) − V(warm) = 1 still holds, and V(warm) = 1.25 + 0.5 V(warm) gives V(warm) = 2.5.</p>')

K.must('MDP', 'States, actions, P(s′ | s, a), R, γ. Solution: policy π(s). Utility = E[Σ γᵗ Rₜ] ≤ R_max ÷ (1 − γ).')
K.must('Bellman', 'U(s) = R(s) + γ max_a Σ P(s′ | s, a) U(s′). Q(s, a) = Σ P [R + γ max Q(s′, a′)]. U = max_a Q.')
K.must('Value iteration', 'Repeat the update. Contraction by γ. Stop when δ < ε(1 − γ) ÷ γ. 4 × 3: U(1,1) = 0.705.')
K.must('Policy iteration', 'Evaluate (linear equations, O(n³)), improve greedily, stop when unchanged. Few rounds.')
K.must('Racing car', 'γ = 0.9: V₁ = (2, 1), V₂ = (3.35, 2.35). Optimal: cool fast, warm slow, V = (15.5, 14.5).')

T = K.topic(
    slug='mdp', topic='mdp', step=STEP10,
    title='Markov decision processes', short='MDPs', badge='10.1', minutes=55,
    lead='Plan when actions have chance outcomes. Describe the problem as states, actions, transitions and rewards, then find the best policy with the Bellman equation, value iteration, policy iteration and Q-values.',
    desc='Markov decision processes, the Markov property, policies, utilities of reward sequences and discounting, the Bellman equation, value iteration and its contraction proof, the stopping rule and policy loss bound, policy iteration with exact evaluation, modified policy iteration, Q-values, the 4 × 3 world, the racing car MDP and partially observable MDPs.',
    summary='MDPs, the Bellman equation, value iteration, policy iteration and Q-values.',
    keywords=['MDP', 'policy', 'discount', 'Bellman equation', 'value iteration', 'policy iteration', 'Q-value', 'contraction', 'POMDP'],
    recap='<p>U(s) = R(s) + γ max Σ P U(s′). Value iteration repeats it, policy iteration evaluates and improves.</p>',
    nb={'vi': 'Value iteration on the racing car', 'pi': 'Policy iteration on the racing car'})
