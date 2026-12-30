# Reinforcement 1.3: Markov decision processes and the Bellman equations. Checked against Sutton and Barto,
# Reinforcement Learning: An Introduction (2nd edition, 2018) chapter 3 and example 4.1 (the 4 x 4 gridworld),
# Bellman, Dynamic Programming (1957), Puterman, Markov Decision Processes (1994), Silver, UCL Course on RL lecture 2,
# and Norris, Markov Chains (1997) for stationary distributions.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items
from mlkit import link

chapter('ml-mdp')
K = Kit()

K.code('markov_chain', r'''
import numpy as np

states = ["sunny", "cloudy", "rainy"]
P = np.array([[0.7, 0.2, 0.1],                           # row = today, column = tomorrow
              [0.3, 0.4, 0.3],
              [0.2, 0.4, 0.4]])
print("each row sums to 1:", P.sum(axis=1))

rng = np.random.default_rng(0)
s, visits = 0, np.zeros(3)
for day in range(10000):                                 # walk the chain for 10,000 days
    visits[s] += 1
    s = rng.choice(3, p=P[s])                            # tomorrow depends only on today
print("share of days in each state:", (visits / visits.sum()).round(3))

dist = np.array([1.0, 0.0, 0.0])                          # start: certainly sunny
for _ in range(50):
    dist = dist @ P                                      # distribution after one more day
print("distribution after 50 days:", dist.round(3))
w, v = np.linalg.eig(P.T)
pi = np.real(v[:, np.argmin(abs(w - 1))])
print("stationary distribution (left eigenvector for eigenvalue 1):", (pi / pi.sum()).round(3))
print("two days ahead from rainy:", (np.array([0, 0, 1.0]) @ P @ P).round(3))
''', long=True)

K.code('mrp_value', r'''
import numpy as np

states = ["Wake", "Gym", "Work", "Couch", "End"]
P = np.array([[0.0, 0.5, 0.0, 0.5, 0.0],                 # Wake: gym or couch
              [0.0, 0.0, 0.8, 0.2, 0.0],                 # Gym: work or couch
              [0.0, 0.0, 0.0, 0.4, 0.6],                 # Work: couch or done for the day
              [0.4, 0.0, 0.0, 0.6, 0.0],                 # Couch: stay or wake up again
              [0.0, 0.0, 0.0, 0.0, 1.0]])                # End: stays there, no more reward
R = np.array([-1.0, -2.0, 10.0, -1.0, 0.0])              # reward for leaving each state
gamma = 0.9

V_exact = np.linalg.solve(np.eye(5) - gamma * P, R)      # Bellman equation V = R + gamma P V, solved at once
print("exact values:      ", {name: round(float(v), 3) for name, v in zip(states, V_exact)})

V = np.zeros(5)
for sweep in range(1, 101):
    V = R + gamma * P @ V                                # apply the Bellman equation as an update
    if sweep in (1, 2, 5, 20, 100):
        print("after", str(sweep).rjust(3), "sweeps:", V.round(3))
''')

K.code('gridworld_values', r'''
import numpy as np

# 4 x 4 grid, cells 0 to 15. Cells 0 and 15 are exits. Every move costs -1. Moves off the grid leave you in place.
n, gamma = 16, 1.0
moves = {"up": -4, "down": 4, "left": -1, "right": 1}

def step(s, a):
    if s in (0, 15):
        return s, 0.0
    r, c = divmod(s, 4)
    if (a == "up" and r == 0) or (a == "down" and r == 3) or (a == "left" and c == 0) or (a == "right" and c == 3):
        return s, -1.0
    return s + moves[a], -1.0

P, R = np.zeros((n, n)), np.zeros(n)                       # the random policy: each move with chance 1/4
for s in range(n):
    for a in moves:
        s2, r = step(s, a)
        P[s, s2] += 0.25
        R[s] += 0.25 * r
P[[0, 15]] = 0                                           # exits: no future
V = np.linalg.solve(np.eye(n) - gamma * P, R)
print("value of each cell under the random policy:")
print(V.reshape(4, 4).round(1))
''', long=True)

K.code('q_and_greedy', r'''
import numpy as np

n, gamma = 16, 1.0
moves = {"up": -4, "down": 4, "left": -1, "right": 1}

def step(s, a):
    if s in (0, 15):
        return s, 0.0
    r, c = divmod(s, 4)
    if (a == "up" and r == 0) or (a == "down" and r == 3) or (a == "left" and c == 0) or (a == "right" and c == 3):
        return s, -1.0
    return s + moves[a], -1.0

P, R = np.zeros((n, n)), np.zeros(n)
for s in range(n):
    for a in moves:
        s2, r = step(s, a)
        P[s, s2] += 0.25
        R[s] += 0.25 * r
P[[0, 15]] = 0
V = np.linalg.solve(np.eye(n) - gamma * P, R)            # value of the random policy

s = 6                                                    # row 1, column 2
for a in moves:
    s2, r = step(s, a)
    print(f"Q(cell 6, {a.ljust(5)}) = r + gamma * V(next) = {r:.0f} + ({V[s2]:.1f}) = {r + gamma * V[s2]:.1f}")
arrows = {"up": "^", "down": "v", "left": "<", "right": ">"}
grid = []
for s in range(n):
    if s in (0, 15):
        grid.append("X")
        continue
    q = {a: step(s, a)[1] + gamma * V[step(s, a)[0]] for a in moves}
    grid.append(arrows[max(q, key=q.get)])               # greedy with respect to the random policy's values
print("greedy policy from those values:")
for r in range(4):
    print(" ".join(grid[4 * r:4 * r + 4]))
''', long=True)

K.lesson('idea', 'The Markov property and Markov chains', f'''
<h3>The board game that does not care where you came from</h3>
<p>You are playing snakes and ladders with your niece. Your piece is on square 37. How did it get there? Perhaps you climbed a ladder, perhaps you slid down a snake twice. Your niece remembers every detail and is still outraged. The game does not care. From square 37 everything goes on in exactly the same way for everybody who is standing there. For the future only where you are now counts.</p>
<p>Chess is like this too. If somebody shows you a position, you can go on playing without having seen the first twenty moves. The position contains everything you need. A card game with hidden hands is different. There it matters very much what was played three rounds ago.</p>
<p>If the present contains everything that matters for the future, one says that the thing has the Markov property, after a mathematician who counted vowels and consonants in a novel in 1913. It is a simplification that is worth its weight in gold. Without it one would have to drag the whole past along for every decision.</p>
{src('Sutton and Barto (2018) section 3.1, and Norris, Markov Chains (1997) chapter 1.')}
{viz('mlmarkov')}
<p>The simplest case is a chain in which nobody decides anything. Tomorrow&rsquo;s weather depends only on today&rsquo;s. In the animation you walk through it day by day and count. For the first few days the shares jump about wildly. After a hundred they calm down. Take a different random number and start again. It wanders along differently and arrives at the same shares. Then change the numbers in a row so that rain nearly always stays rain, and look at how the shares shift.</p>
{wwh('A process has the <b>Markov property</b> when the future depends only on the present state, not on how it got there. A <b>Markov chain</b> is a set of states plus a <b>transition matrix</b> P, where P[i][j] is the chance of moving from state i to state j in one step. Each row adds up to 1.',
     'If the state holds everything that matters, the agent can decide using the state alone and forget the past. That makes planning possible. Markov chains also power PageRank, text generation by n grams, queueing models and MCMC sampling.',
     'Write the states, fill the transition matrix, and push a probability distribution forward with d<sub>next</sub> = d P. After many steps most chains settle into a <b>stationary distribution</b> &pi; with &pi; = &pi;P, whatever the start.')}
{run('markov_chain')}
<p>After a sunny day it is sunny again with 70 per cent, cloudy with 20, rainy with 10. Whoever walks for 10,000 days counts 46.8 per cent sunny days. Whoever calculates instead of walking gets 46.2. And the third way, with the word eigenvector, says 46.2 as well. Three ways, one answer.</p>
<p>Chains like this are at work in more places than one would think. The predictive text on a phone began as one: after &ldquo;good&rdquo; comes &ldquo;morning&rdquo; with a certain chance. The first ranking of web pages by Google was one as well. An imaginary person clicks from page to page at random for ever, and a page is important if this person is often there. That is nothing other than our weather with billions of kinds of weather.</p>
<p>This share has something remarkable about it. It does not depend on what the weather was like at the beginning. After fifty days the chain has forgotten its start. That is why tomorrow&rsquo;s forecast is good, next week&rsquo;s is so-so, and for a day in three months one can only say what it is usually like.</p>
{note('Walking the chain for 10,000 days gives shares 0.468, 0.304 and 0.228. Pushing the starting distribution through P 50 times gives 0.462, 0.308 and 0.231, the same as the left eigenvector of P for eigenvalue 1. Two days ahead from rainy, sunny has chance 0.2 &times; 0.7 + 0.4 &times; 0.3 + 0.4 &times; 0.2 = 0.34.', 'exam')}
<p>And what about a day after tomorrow, if it is raining today? Two steps, and you have to add up over all the ways in between: rain, sun, sun and rain, cloud, sun and rain, rain, sun. This gives 34 per cent. The computer does it with one multiplication of the table by itself.</p>
{fxs(fx('Markov property', 'P(S<sub>t+1</sub> | S<sub>t</sub>, S<sub>t&minus;1</sub>, ..., S<sub>0</sub>) = P(S<sub>t+1</sub> | S<sub>t</sub>)', 'The present holds all that matters.', key=True),
     fx('k steps ahead', 'd<sub>t+k</sub> = d<sub>t</sub> P<sup>k</sup>', 'Row vector times matrix powers.', key=True),
     fx('Stationary distribution', '&pi; = &pi; P, &Sigma; &pi;<sub>i</sub> = 1', 'Left eigenvector for eigenvalue 1.', key=True))}
''', kw=['Markov property', 'Markov chain', 'transition matrix', 'stationary distribution', 'eigenvector', 'PageRank'])

K.lesson('mdp', 'Markov reward processes and decision processes', f'''
<h3>A day with points</h3>
<p>Now each place gets a number. Imagine a day as a board game. You wake up. You go to the gym or lie down on the sofa. From the gym you go to work, or to the sofa after all. For every place that you leave there are points. Work gives plus 10, the sofa costs 1, the gym costs 2, because it is exhausting.</p>
<p>How much is it worth to be in the gym? If one only looks at the points, it is the worst place of all, minus 2. But from there you usually go to work, and there are 10 points waiting. So the gym is a good place, although it hurts. And the sofa costs only 1, but from there you do not get anywhere.</p>
<p>This is the difference between a reward and a value. The reward is what you get here. The value is what you can still expect from here on. A waiting room gives no pleasure, but if the doctor who can help you is behind the next door, then it is worth a great deal to be sitting there.</p>
{src('Sutton and Barto (2018) sections 3.1 to 3.5, and Silver, UCL Course on RL lecture 2.')}
{viz('mlbackup')}
<p>The second animation calculates the values of these places. At first all are 0. Then every place asks its neighbours: &ldquo;What are you worth?&rdquo; and adds its own points. After one round only its own points are visible. After two the 10 from work has reached the gym. After a few more it has seeped through everywhere. Set the reward for work to minus 5 and see how the gym loses its shine. Then set gamma to 0. Now nobody asks their neighbours any more, and every value is just the reward.</p>
{wwh('A <b>Markov reward process</b> (MRP) adds a reward R(s) to each state of a Markov chain and a discount &gamma;. The <b>value</b> V(s) is the expected discounted return starting from s. A <b>Markov decision process</b> (MDP) adds actions: the tuple (S, A, P, R, &gamma;), where P(s&prime; | s, a) depends on the action chosen. An MDP plus a fixed policy &pi; is again an MRP.',
     'The MDP is the standard language of RL. Every algorithm in this section, from dynamic programming to deep Q networks, solves an MDP or an estimate of one. Writing a problem as an MDP shows what the state must contain and what the agent controls.',
     'Values satisfy the <b>Bellman equation</b> V(s) = R(s) + &gamma; &Sigma;<sub>s&prime;</sub> P(s&prime; | s) V(s&prime;). In matrix form V = R + &gamma;PV, so V = (I &minus; &gamma;P)<sup>&minus;1</sup> R. For small problems solve this directly. For large ones, repeat the equation as an update until the values stop changing.')}
{run('mrp_value')}
<p>Work 9.179, gym 4.198, waking up minus 0.138, sofa minus 2.282. The gym costs 2 points and is still worth more than 4. Check the 9.179 yourself: 10 for work itself. After that with 40 per cent to the sofa, which is worth minus 2.282, and with 60 per cent the day is over, 0. So 10 plus 0.9 times 0.4 times minus 2.282. That is 9.18.</p>
<p>This little sum is the Bellman equation, the heart of the whole subject. In words: what a place is worth is what I get here, plus gamma times what the next places are worth on average. It looks as though it goes round in circles, because each value needs the others. But one can simply begin with zeros and let everybody ask over and over again. After 20 rounds it is right to within a hundredth.</p>
{note('Solving the linear system gives Work 9.179, Gym 4.198, Wake &minus;0.138 and Couch &minus;2.282. Repeating V &larr; R + &gamma;PV from all zeros reaches the same numbers: within 0.01 after 20 sweeps and exactly after 100. Check Work by hand: 10 + 0.9 &times; (0.4 &times; (&minus;2.282) + 0.6 &times; 0) = 9.179.', 'exam')}
{table(['Model', 'Has', 'Answers'], [
    ['Markov chain', 'States, transitions', 'Where will I be?'],
    ['Markov reward process', '+ rewards, &gamma;', 'How good is each state?'],
    ['Markov decision process', '+ actions', 'What should I do in each state?'],
    ['Partially observable MDP', '+ observations that hide the state', 'What should I do when I cannot see the state?']])}
<p>The third row of the table brings in what has been missing so far: somebody who decides. Up to now the places followed one another by chance. In a Markov decision process you choose an action in each place, and the world then answers with a new place and points. All the elements are now together: places, actions, chances, rewards, and gamma. If somebody can describe a task with these five things, then all the methods in the following chapters can be used on it.</p>
''', kw=['Markov reward process', 'Markov decision process', 'MDP tuple', 'value function', 'Bellman equation', 'linear system', 'POMDP'])

K.lesson('values', 'State values and action values for a policy', f'''
<h3>A house with two exits</h3>
<p>A person with a blindfold is staggering through a building with sixteen rooms, four by four. At two corners there are exits. They choose one of four directions at random each time. Each step costs a point. How many steps will they need on average?</p>
{src('Sutton and Barto (2018) section 3.5 and example 4.1, the 4 &times; 4 gridworld.')}
{wwh('For a policy &pi;, the <b>state value</b> v<sub>&pi;</sub>(s) is the expected return from s when following &pi;. The <b>action value</b> q<sub>&pi;</sub>(s, a) is the expected return from s if you first take action a and then follow &pi;. They are linked: v is the &pi; weighted average of q, and q is the reward plus the discounted value of the next state.',
     'Values turn a long future into one number per state, so the agent can compare choices locally. The action value is especially useful: picking the action with the largest q needs no model of the environment, which is the key to Q learning.',
     'Build the MRP that the policy creates, then solve its Bellman equation. Here the policy moves in all four directions with chance 1/4 on a 4 &times; 4 grid with exits in two corners and a cost of &minus;1 per move.')}
{run('gridworld_values')}
<p>Directly next to an exit: 14. That is astonishing, isn&rsquo;t it? The door is one step away, and nevertheless it takes fourteen on average, because in three out of four cases they go somewhere else. From the far corners 22. These numbers do not say how far away the exit is. They say how badly this person walks. The value always belongs to a place and a way of behaving.</p>
{note('These are the values from Sutton and Barto’s example 4.1. Next to an exit the random walker still needs 14 moves on average (value &minus;14), and in the far corners 22. Values are expected costs to finish, so they tell you how hopeless the random policy is, not how short the best path is.', 'exam')}
<p>Now we take off the blindfold for a single step. The person may choose once and then has to stagger on again. Which direction would be best? For this one asks not about the value of a place but about the value of an action in a place. It is called Q, and you will come across this letter constantly.</p>
{run('q_and_greedy')}
<p>In room 6: up minus 21, down minus 19, left minus 19, right minus 21. So down or left. The average of the four is minus 20, exactly the value of the room, because the staggering person takes all four equally often. Everything fits together.</p>
<p>And then something wonderful happens in the last picture. In each room one takes the best of the four directions and draws an arrow. All the arrows lead straight to the exit. We had measured nothing but the staggering of a blindfolded person. And yet these bad numbers contain the perfect way out. Whoever is even slightly closer to the door staggers there a little faster, and following this small difference is enough.</p>
{note('In cell 6 the four action values are &minus;21, &minus;19, &minus;19 and &minus;21, and their average is &minus;20, exactly v<sub>&pi;</sub>(6). Picking the best action in every cell gives arrows that already lead straight to the exits. Acting greedily on the values of even a poor policy gives a better policy. This is policy improvement, the next chapter’s main idea.', 'tip')}
{fxs(fx('State value', 'v<sub>&pi;</sub>(s) = E<sub>&pi;</sub>[G<sub>t</sub> | S<sub>t</sub> = s]', 'How good it is to be in s.', key=True),
     fx('Action value', 'q<sub>&pi;</sub>(s, a) = E<sub>&pi;</sub>[G<sub>t</sub> | S<sub>t</sub> = s, A<sub>t</sub> = a]', 'How good it is to take a in s.', key=True),
     fx('Links', 'v<sub>&pi;</sub>(s) = &Sigma;<sub>a</sub> &pi;(a|s) q<sub>&pi;</sub>(s, a), q<sub>&pi;</sub>(s, a) = &Sigma;<sub>s&prime;,r</sub> p(s&prime;, r | s, a)[r + &gamma; v<sub>&pi;</sub>(s&prime;)]', 'Average over actions, then over outcomes.', key=True))}
<p>Why does one need Q at all, if V is there? With V you know which room is good. In order to use this, you also have to know which door leads to which room. With Q it says on the door itself what it is worth. If you do not have a plan of the building, that is a gigantic advantage. In the chapter on Q learning this will be the whole trick.</p>
''', kw=['state value function', 'action value function', 'Q function', 'gridworld', 'policy evaluation', 'greedy policy'])

K.lesson('optimal', 'Optimal values and the Bellman optimality equation', f'''
<h3>The best that is possible</h3>
<p>So far we have asked: how good is this place if I behave like that? Now the more ambitious question: how good is it if I behave as well as at all possible?</p>
{src('Bellman, Dynamic Programming (1957), and Sutton and Barto (2018) section 3.6.')}
{wwh('The <b>optimal value</b> v*(s) is the largest value any policy can reach from s, and q*(s, a) the largest action value. They satisfy the <b>Bellman optimality equation</b>: v*(s) = max<sub>a</sub> &Sigma; p(s&prime;, r | s, a)[r + &gamma; v*(s&prime;)]. Any policy that is greedy with respect to q* is optimal.',
     'Every finite MDP has at least one deterministic optimal policy, and all optimal policies share the same v* and q*. So the whole problem of acting well reduces to finding q*, and then acting is just taking the argmax.',
     'The max makes the optimality equation nonlinear, so there is no single matrix solve. It is solved by repeating it as an update (value iteration), by alternating evaluation and greedy improvement (policy iteration), or from samples without a model (Q learning). The next chapters do each one.')}
{steps('Optimal values in the 4 &times; 4 gridworld, by reasoning', [
    'Every move costs &minus;1 and moves are certain, so the best policy walks the shortest path to the nearer exit.',
    'v*(s) = &minus;(number of moves to the nearer exit).',
    'Cell 6 (row 1, column 2) is 3 moves from both corners, so v*(6) = &minus;3, against &minus;20 for the random policy.',
    'q*(6, up) = &minus;1 + v*(2) = &minus;1 + (&minus;2) = &minus;3, and q*(6, right) = &minus;1 + v*(7) = &minus;3 as well. Several actions can be optimal.'])}
<p>In the building with sixteen rooms this is easy. The best person walks straight to the nearest exit. So a room three steps away is worth minus 3. Not minus 20 as with the blindfold. The difference of 17 is what could still be learned here.</p>
<p>The equation for this is nearly the same as before. Only one small word has changed. Before: the average over the neighbours. Now: the best of the neighbours. &ldquo;What this place is worth is what I get if I choose the best action, plus what the next place is worth if I go on choosing the best there as well.&rdquo;</p>
<p>There is a beautiful thought in it. If the whole way is the best, then every remaining part of it is the best too. If the fastest route from Delhi to Jaipur goes through Neemrana, then the piece from Neemrana to Jaipur is also the fastest one from there. Otherwise one could replace it and would be faster overall. That is why one can put together large solutions from small ones, instead of comparing all routes.</p>
{table(['Equation', 'Relates', 'Linear?', 'Solved by'], [
    ['Bellman expectation for v<sub>&pi;</sub>', 'A state and its successors under &pi;', 'Yes', 'Matrix solve or iterative evaluation'],
    ['Bellman optimality for v*', 'A state and its successors under the best action', 'No (max)', 'Value iteration, policy iteration'],
    ['Bellman optimality for q*', 'An action and the best next actions', 'No (max)', 'Q learning, DQN']])}
<p>And the prize at the end: if you have the best values, you no longer need to plan. You stand in a place, look at the doors, take the one with the highest number, and look no further. All the foresight is already in the number.</p>
{deep('Why the Bellman update always converges', '<p>Write the update as an operator T on value functions: (TV)(s) = max<sub>a</sub> &Sigma; p(s&prime;, r | s, a)[r + &gamma;V(s&prime;)]. For any two value functions U and V, the largest difference between TU and TV is at most &gamma; times the largest difference between U and V. So T is a <b>contraction</b> in the max norm when &gamma; &lt; 1, and by the Banach fixed point theorem it has exactly one fixed point, v*, which repeated updates reach from any start, with the error shrinking by a factor &gamma; each sweep. The same argument works for the expectation operator of a fixed policy. With &gamma; = 1 convergence needs every policy to reach a terminal state eventually, as in the gridworld.</p>')}
<p>The box says why the asking round always comes to an end. Each time everything that is wrong is multiplied by gamma, so with 0.9 it becomes a tenth smaller. After 50 rounds of 100 only half a point is left. An error that keeps shrinking by the same factor has to disappear, no matter how badly one began.</p>
''', kw=['optimal value function', 'Bellman optimality equation', 'optimal policy', 'greedy policy', 'contraction mapping', 'Banach fixed point'])

K.lesson('versus', 'Markov models compared', f'''
<h3>Four ways of being on the move</h3>
{versus('From chains to decisions', ['', 'Markov chain', 'Markov reward process', 'Markov decision process', 'Bandit'], [
    ['States', 'Many', 'Many', 'Many', 'One'],
    ['Actions', 'None', 'None', 'Yes', 'Yes'],
    ['Rewards', 'None', 'Per state', 'Per state and action', 'Per action'],
    ['Question', 'Long run behaviour', 'Value of each state', 'Best policy', 'Best arm'],
    ['Main equation', '&pi; = &pi;P', 'V = R + &gamma;PV', 'v* = max over actions of the Bellman backup', 'Q &larr; Q + (r &minus; Q)/N']],
    'write a decision problem as an MDP, check that the state is Markov, and use the matching Bellman equation.')}
<p>The chain is a leaf in a stream. It goes where the water takes it. The second one is the leaf with a counter on its back. The third is a swimmer. And the bandit is somebody who is standing in the same place every day and only chooses the bait.</p>
<p>If you have a task in front of you, go through three questions. What is a place, so what has to be written down so that the past no longer matters? What can I do? And what are the points? The first one is by far the most difficult. For a lift it is not enough to know which floor it is on. You also need to know whether it is going up or down, who has pressed a button, and perhaps what time it is. If you forget something, the machine will do strange things at certain moments, and you will not find any error in the code.</p>
''', kw=['Markov chain vs MDP', 'MRP vs MDP', 'bandit vs MDP'])

K.lesson('maths', 'The maths, all in one place', f'''
<h3>Everything on one card</h3>
{fxs(fx('MDP', '(S, A, p, R, &gamma;), p(s&prime;, r | s, a) = P(S<sub>t+1</sub> = s&prime;, R<sub>t+1</sub> = r | S<sub>t</sub> = s, A<sub>t</sub> = a)', 'The four argument dynamics function.', key=True),
     fx('MRP solution', 'V = (I &minus; &gamma;P)<sup>&minus;1</sup> R', 'Cost O(n<sup>3</sup>), fine for small n.', key=True),
     fx('Bellman expectation', 'v<sub>&pi;</sub>(s) = &Sigma;<sub>a</sub> &pi;(a|s) &Sigma;<sub>s&prime;,r</sub> p(s&prime;, r | s, a)[r + &gamma; v<sub>&pi;</sub>(s&prime;)]', 'Linear in v<sub>&pi;</sub>.', key=True),
     fx('Bellman optimality', 'v*(s) = max<sub>a</sub> &Sigma;<sub>s&prime;,r</sub> p(s&prime;, r | s, a)[r + &gamma; v*(s&prime;)]', 'Nonlinear because of the max.', key=True),
     fx('Optimal action value', 'q*(s, a) = &Sigma;<sub>s&prime;,r</sub> p(s&prime;, r | s, a)[r + &gamma; max<sub>a&prime;</sub> q*(s&prime;, a&prime;)]', 'Acting: &pi;*(s) = argmax<sub>a</sub> q*(s, a).'),
     fx('Contraction', '&#8214;TU &minus; TV&#8214;<sub>&infin;</sub> &le; &gamma; &#8214;U &minus; V&#8214;<sub>&infin;</sub>', 'Hence a unique fixed point.'),
     fx('Number of policies', '|A|<sup>|S|</sup> deterministic policies', 'Far too many to try one by one.'))}
{steps('Worked example: one Bellman expectation backup', [
    'State s has two actions, each chosen with chance 0.5. &gamma; = 0.9.',
    'Action a gives reward 1 and leads to a state with value 10. Action b gives reward 0 and leads to a state with value 4.',
    eq('q(s, a) = 1 + 0.9 &times; 10 = 10, q(s, b) = 0 + 0.9 &times; 4 = 3.6'),
    eq('v(s) = 0.5 &times; 10 + 0.5 &times; 3.6 = 6.8'),
    'The optimality backup would instead take the max: v*(s) = 10 if those next values were optimal.'])}
<p>Work through it once. Action a gives 1 point and leads to a place worth 10. With gamma 0.9 this makes 1 plus 9, so 10. Action b gives nothing and leads to a place worth 4, that makes 3.6. If one tosses a coin between them, the place is worth 6.8. If one always takes a, it is 10. Between 6.8 and 10 lies the value of a good decision.</p>
{deep('Partially observable MDPs', '<p>When the agent sees only an observation o that hides part of the state (a robot with noisy sensors, a card game with hidden hands), the process is a POMDP. The fix in theory is a <b>belief state</b>: the probability distribution over true states given all observations so far, updated with Bayes’ rule. The belief is Markov, so a POMDP is an MDP over beliefs, but that MDP has continuous states and is very hard to solve exactly. Practical agents approximate it by stacking recent observations (as DQN stacks 4 Atari frames) or by giving the policy a memory such as a recurrent network.</p>')}
<p>The box is about what happens when you cannot see everything. A robot with a bad camera does not know for sure which room it is in. The usual way out in practice is simple: one gives it the last four pictures instead of one, or a memory. With this one tries to patch the hole that the Markov property has here.</p>
<h3>A second example: the night bus in Nashik</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Nashik a small company runs a night bus for people coming home from the late shift. The driver, Prakash, decides at every stop: go straight on or wait for two more minutes? If he waits, somebody else may come running. If he waits too often, he arrives late at the railway station, and there his passengers miss the last train.</p>
<p>His niece Sneha studies statistics and wants to make a plan of it. &ldquo;What&rsquo;s a place in your case?&rdquo; Prakash says: &ldquo;Well, the stop.&rdquo; She writes down ten stops, collects the numbers from four weeks, and calculates. The plan says: at stop 4, always wait. Prakash tries it out. On Tuesday it is wonderful. On Friday he misses the train by three minutes. &ldquo;Your plan knows nothing,&rdquo; he says. &ldquo;On Friday I was already five minutes late when I got to stop 4!&rdquo;</p>
<p>So the past did matter after all. But that is not because the world is complicated. It is because the place was described too briefly. Sneha adds the delay. A place is now &ldquo;stop 4, three minutes late&rdquo;. That gives ten stops times eight steps of delay, 80 places instead of 10. And what happened before stop 4 is really of no importance any more. Whether the three minutes come from a red light or from a cow, from here on it is the same.</p>
<p>Now each place gets a value. For each passenger who gets on 1 point. For each one who misses the train at the end minus 6, because they then stand there at one in the morning. She calculates backwards, from the station to the start. The result fits on one card. At stop 4 with up to one minute&rsquo;s delay: wait. With two minutes or more: drive. At stop 7, where hardly anybody ever comes: always drive. At stop 9 he should even wait at four minutes&rsquo; delay, which Prakash thinks is wrong.</p>
<p>They look at the numbers. Stop 9 is by the hospital. Whoever comes running there comes every night at the same time, on average three people. Three points are certain, and behind it there is only one more stop. &ldquo;I always felt sorry for them in the mirror,&rdquo; says Prakash.</p>
<p>In the following two months 41 people miss the train instead of 97 before. The card is stuck next to the steering wheel. In the rainy season they make a second one.</p>
<h3>A wrong belief: good is what brings points</h3>
<p>The places with the most points are easy to find. But the value of a place lies in what comes after it. The gym costs points and is good. The sofa costs only one and is bad. A great many mistakes in life and in programs come from people comparing rewards where they should have compared values. When something hurts, ask where it leads. When something is pleasant, ask that too.</p>
''', kw=['MDP definition', 'Bellman expectation equation', 'Bellman optimality equation', 'q star', 'contraction', 'POMDP', 'belief state'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the board game to the card at the steering wheel</h3>
{ladder(
    '<p>An MDP describes a world where what happens next depends only on where you are now and what you do, and values say how good each place is.</p>',
    '<p>Build transition matrices, find stationary distributions, solve V = R + &gamma;PV for a small MRP, and compute v<sub>&pi;</sub> and q<sub>&pi;</sub> for a policy.</p>',
    '<p>Write the Bellman expectation and optimality equations for v and q, derive optimal values in simple MDPs, and explain greedy policy improvement.</p>',
    '<p>Prove the contraction property, study the linear programming formulation of MDPs, average reward and constrained MDPs, and POMDPs with belief states.</p>')}
<p>First you understand that the present is enough, if you describe it well. Then places get points, and points become values when everybody asks their neighbours. After that you decide yourself, and each door gets its own number. And in the end you know that the best door is all you need to know, and that the real work lay in finding the right description of the place.</p>
{grow('Explain the Markov property and what a value means.',
      'Model problems as MDPs and compute values.',
      'Analyse the Bellman equations and their solutions.')}
''', kw=['beginner', 'expert', 'linear programming MDP', 'constrained MDP'])

lc(509, 'Fibonacci Number', 'fibonacci-number', 'e', 'Each value comes from the two before it', 'Keep only the last two numbers and step forward. A value defined by earlier values is the simplest recursion, the same shape as a Bellman equation.', r"""
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
""", [('fib(2)', 1), ('fib(4)', 3), ('fib(10)', 55)])
lc(746, 'Min Cost Climbing Stairs', 'min-cost-climbing-stairs', 'e', 'Best cost to reach step i = min of the two ways in', 'The cheapest cost to stand on step i is the cheaper of coming from i &minus; 1 or i &minus; 2, plus that step’s cost. Choosing the best of several moves and adding a cost is a Bellman optimality backup with costs instead of rewards.', r"""
def min_cost_climbing_stairs(cost):
    a = b = 0
    for i in range(2, len(cost) + 1):
        a, b = b, min(b + cost[i - 1], a + cost[i - 2])
    return b
""", [('min_cost_climbing_stairs([10, 15, 20])', 15), ('min_cost_climbing_stairs([1, 100, 1, 1, 1, 100, 1, 1, 100, 1])', 6)])
lc(64, 'Minimum Path Sum', 'minimum-path-sum', 'm', 'Work backwards from the goal', 'The best total from a cell is its own cost plus the better of the best totals to the right and below. Filling the table from the goal backwards is exactly how optimal values are found in a deterministic gridworld.', r"""
def min_path_sum(grid):
    m, n = len(grid), len(grid[0])
    best = [[0] * n for _ in range(m)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if i == m - 1 and j == n - 1:
                best[i][j] = grid[i][j]
            elif i == m - 1:
                best[i][j] = grid[i][j] + best[i][j + 1]
            elif j == n - 1:
                best[i][j] = grid[i][j] + best[i + 1][j]
            else:
                best[i][j] = grid[i][j] + min(best[i + 1][j], best[i][j + 1])
    return best[0][0]
""", [('min_path_sum([[1, 3, 1], [1, 5, 1], [4, 2, 1]])', 7), ('min_path_sum([[1, 2, 3], [4, 5, 6]])', 12)])
lc(120, 'Triangle', 'triangle', 'm', 'Collapse the triangle from the bottom row up', 'Start with the bottom row as the best totals. Each number above adds the smaller of its two children. One pass from the bottom gives the answer at the top, in the style of a backward Bellman sweep.', r"""
def minimum_total(triangle):
    below = triangle[-1][:]
    for row in reversed(triangle[:-1]):
        below = [v + min(below[i], below[i + 1]) for i, v in enumerate(row)]
    return below[0]
""", [('minimum_total([[2], [3, 4], [6, 5, 7], [4, 1, 8, 3]])', 11), ('minimum_total([[-10]])', -10)])
lc(935, 'Knight Dialer', 'knight-dialer', 'm', 'Count numbers by pushing counts through the knight’s moves', 'Keep how many numbers end on each digit. Each step, every digit passes its count to the digits a knight can jump to. This is a Markov chain transition applied n &minus; 1 times, with counts instead of probabilities.', r"""
def knight_dialer(n):
    MOD = 10 ** 9 + 7
    jumps = {0: [4, 6], 1: [6, 8], 2: [7, 9], 3: [4, 8], 4: [0, 3, 9], 5: [], 6: [0, 1, 7], 7: [2, 6], 8: [1, 3], 9: [2, 4]}
    count = [1] * 10
    for _ in range(n - 1):
        nxt = [0] * 10
        for d in range(10):
            for e in jumps[d]:
                nxt[e] = (nxt[e] + count[d]) % MOD
        count = nxt
    return sum(count) % MOD
""", [('knight_dialer(1)', 10), ('knight_dialer(2)', 20), ('knight_dialer(3131)', 136006598)])
lc(174, 'Dungeon Game', 'dungeon-game', 'h', 'Go backwards from the princess: health needed on entering each room', 'Forward search fails because the best path depends on what comes later. Instead compute, from the goal backwards, the least health needed when entering each room: one less than the smaller need of the next rooms minus this room’s value, but at least 1. Backward induction like this is how finite horizon MDPs are solved.', r"""
def calculate_minimum_hp(dungeon):
    m, n = len(dungeon), len(dungeon[0])
    INF = float("inf")
    need = [[INF] * (n + 1) for _ in range(m + 1)]
    need[m][n - 1] = need[m - 1][n] = 1
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            need[i][j] = max(1, min(need[i + 1][j], need[i][j + 1]) - dungeon[i][j])
    return need[0][0]
""", [('calculate_minimum_hp([[-2, -3, 3], [-5, -10, 1], [10, 30, -5]])', 7), ('calculate_minimum_hp([[0]])', 1)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Bellman equations define a value from the values that follow it. These problems practise recursions from earlier values, best of several moves plus a cost, backward sweeps from a goal over grids and triangles, pushing counts through a transition table like a Markov chain, and backward induction when the future decides what is needed now. The page gives only a hint. Solve on LeetCode first, then compare with the downloadable solution.</p>'),
         kw=['LeetCode', 'dynamic programming', 'backward induction', 'grid DP', 'Markov chain counting'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>If the present contains everything that matters, one can forget the past. A value is what is still to come, not what there is now. The Bellman equation ties each value to its neighbours: what I get here, plus gamma times what comes next. V belongs to a place, Q to an action in a place. The best values say the best action without planning. And if a plan does strange things, something is probably missing from the description of the place.</p>
{recap([
    '<b>Markov property</b>: the next state depends only on the current one. A chain is states plus a transition matrix P.',
    'Distributions move as d P<sup>k</sup>. Most chains settle at a <b>stationary distribution</b> &pi; = &pi;P.',
    'An <b>MRP</b> adds rewards: V = R + &gamma;PV, so V = (I &minus; &gamma;P)<sup>&minus;1</sup>R. An <b>MDP</b> adds actions: (S, A, p, R, &gamma;).',
    'v<sub>&pi;</sub>(s) and q<sub>&pi;</sub>(s, a) are expected returns. v is the &pi; average of q, and q is reward plus discounted next v.',
    'The <b>Bellman optimality equation</b> uses a max. A policy greedy with respect to q* is optimal.',
    'The Bellman operator is a &gamma; contraction, so repeated backups converge to a unique answer.'],
    'Reinforcement 2.1 solves MDPs with dynamic programming: policy evaluation, policy iteration and value iteration.')}
<p>Something for today: take a decision that you make often, such as whether you catch the bus or walk. Write down what somebody would have to know at this moment in order to decide as well as you do, without knowing anything about your day so far. Weather, time, heavy bag, tired legs. That list is your state. It is nearly always longer than one thinks.</p>
{files('Three tasks: a distribution after k steps, MRP values by repeated backups, and a one step lookahead.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The Markov property says the next state depends on', ['The whole history', 'Only the current state (and action)', 'Nothing', 'The reward only'], 1, 'Memoryless.', 'The present holds all that matters.')
K.quiz('e', 'Each row of a transition matrix', ['Adds up to 0', 'Adds up to 1', 'Is all equal', 'Holds rewards'], 1, 'Probabilities.', 'From one state you must go somewhere.')
K.quiz('e', 'An MDP adds to a Markov reward process', ['States', 'Actions chosen by the agent', 'Rewards', 'A discount'], 1, 'Decisions.', '(S, A, p, R, &gamma;).')
K.quiz('e', 'The value V(s) of a state is', ['Its reward', 'The expected discounted return starting from s', 'The number of actions', 'A probability'], 1, 'Long run.', 'Not just the next reward.')
K.quiz('m', 'The stationary distribution &pi; of a chain satisfies', ['&pi; = P&pi;', '&pi; = &pi;P', '&pi; = 0', '&pi; = P<sup>2</sup>'], 1, 'Row vector.', 'Left eigenvector, eigenvalue 1.')
K.quiz('m', 'For a small MRP the values can be found exactly by', ['Guessing', 'Solving V = (I &minus; &gamma;P)<sup>&minus;1</sup>R', 'Sorting', 'Sampling once'], 1, 'Linear system.', 'Cubic cost in the number of states.')
K.quiz('m', 'q<sub>&pi;</sub>(s, a) differs from v<sub>&pi;</sub>(s) because it', ['Ignores rewards', 'Fixes the first action to a, then follows &pi;', 'Uses no discount', 'Is always larger'], 1, 'First action fixed.', 'v is the &pi; average of q.')
K.quiz('m', 'An MDP with a fixed policy becomes', ['A bandit', 'A Markov reward process', 'A neural network', 'Nothing useful'], 1, 'Actions are averaged out.', 'Then the linear Bellman equation applies.')
K.quiz('m', 'Acting greedily on the values of the random policy in the gridworld gives', ['A random policy', 'A much better policy that heads to the exits', 'The worst policy', 'No policy'], 1, 'Policy improvement.', 'The arrows already point to the exits.')
K.quiz('h', 'Why can the Bellman optimality equation not be solved with one matrix inverse?', ['It has no solution', 'The max over actions makes it nonlinear', 'It needs labels', 'Matrices are too small'], 1, 'Nonlinear.', 'Use value or policy iteration.')
K.quiz('h', 'Every finite MDP has', ['No optimal policy', 'At least one deterministic optimal policy', 'Only random optimal policies', 'Exactly one optimal action per state'], 1, 'Puterman (1994).', 'Ties allow several.')
K.quiz('h', 'Repeated Bellman backups converge for &gamma; &lt; 1 because the operator is', ['Linear', 'A contraction in the max norm', 'Random', 'Convex'], 1, 'Shrinks differences by &gamma;.', 'Banach fixed point theorem.')
K.quiz('x', 'In the style of a Stanford CS234 exam: an MDP has 10 states and 4 actions. How many deterministic stationary policies?', ['40', '10<sup>4</sup>', '4<sup>10</sup>', '14'], 2, 'One action per state.', '4<sup>10</sup> = 1,048,576.')
K.quiz('x', 'In the style of a Stanford CS234 exam: a POMDP becomes an MDP over', ['Observations', 'Belief states (distributions over hidden states)', 'Actions', 'Rewards'], 1, 'Bayes updates.', 'The belief is Markov.')

K.calc('e', 'P(sunny to sunny) = 0.7. Starting sunny, chance of two more sunny days in a row?', '0.49', 'Multiply the steps.', ['First day: 0.7.', 'Second day: 0.7 again.', eq('0.7 &times; 0.7 = 0.49')], check=0.49)
K.calc('e', 'R(s) = 2, &gamma; = 0.5, and s always moves to a state with value 4. V(s)?', '4', 'R + &gamma; V(next).', ['&gamma; &times; 4 = 2.', 'Add R = 2.', eq('2 + 2 = 4')], check=4)
K.calc('m', 'Weather chain: from rainy the chances are 0.2, 0.4, 0.4. Sunny row 0.7, 0.2, 0.1, cloudy row 0.3, 0.4, 0.3, rainy row 0.2, 0.4, 0.4. Chance of sunny two days after rainy?', '0.34', 'Sum over the middle day.', ['Via sunny: 0.2 &times; 0.7 = 0.14.', 'Via cloudy: 0.4 &times; 0.3 = 0.12. Via rainy: 0.4 &times; 0.2 = 0.08.', eq('0.14 + 0.12 + 0.08 = 0.34')], check=0.34)
K.calc('m', 'V(Work) = 10 + 0.9 &times; (0.4 &times; V(Couch) + 0.6 &times; 0) with V(Couch) = &minus;2.282. V(Work)?', '9.179', 'Plug in.', ['0.4 &times; (&minus;2.282) = &minus;0.9128.', '0.9 &times; (&minus;0.9128) = &minus;0.8215.', eq('10 &minus; 0.8215 = 9.179')], check=9.1785, tol=0.002)
K.calc('m', 'Two actions with chance 0.5 each, &gamma; = 0.9. Action a: reward 1, next value 10. Action b: reward 0, next value 4. v(s)?', '6.8', 'Average the two q values.', ['q(a) = 1 + 9 = 10.', 'q(b) = 0 + 3.6 = 3.6.', eq('0.5 &times; 10 + 0.5 &times; 3.6 = 6.8')], check=6.8)
K.calc('m', 'Cell 6 action values under the random policy are &minus;21, &minus;19, &minus;19, &minus;21. v<sub>&pi;</sub>(6)?', '-20', 'v = &Sigma; &pi; q.', ['Each action has chance 1/4.', 'Sum = &minus;80.', eq('&minus;80 / 4 = &minus;20')], check=-20)
K.calc('h', 'Gridworld with &minus;1 per move and exits in cells 0 and 15. Optimal value of cell 6 (row 1, column 2)?', '-3', 'Shortest path.', ['To cell 0: 1 up and 2 left = 3 moves.', 'To cell 15: 2 down and 1 right = 3 moves.', eq('v*(6) = &minus;3')], check=-3)
K.calc('h', 'Two state chain with P = [[0.9, 0.1], [0.5, 0.5]]. Stationary share of state 1?', '0.833', 'Balance the flows.', ['Flow out of 1: &pi;<sub>1</sub> &times; 0.1. Flow into 1: &pi;<sub>2</sub> &times; 0.5.', 'So &pi;<sub>1</sub> = 5&pi;<sub>2</sub> and &pi;<sub>1</sub> + &pi;<sub>2</sub> = 1.', eq('&pi;<sub>1</sub> = 5/6 = 0.833')], check=0.8333, tol=0.001)
K.calc('h', 'A state with reward &minus;1 stays with chance 0.6, else ends (value 0). &gamma; = 0.9. Its value?', '-2.174', 'V = &minus;1 + 0.9 &times; 0.6 V.', ['V &minus; 0.54V = &minus;1.', '0.46V = &minus;1.', eq('V = &minus;1 / 0.46 = &minus;2.174')], check=-2.1739, tol=0.002)
K.calc('x', 'In the style of a Stanford CS234 problem: how many deterministic stationary policies does an MDP with 10 states and 4 actions have?', '1048576', '|A|<sup>|S|</sup>.', ['4 choices in each of 10 states.', '4<sup>10</sup> = 2<sup>20</sup>.', eq('1,048,576')], check=1048576)

K.assign('step_distribution', 'e', 'Distribution after k steps',
         '<p>Write <code>step_distribution(dist, P, k)</code>. dist is a list of probabilities over states and P a transition matrix (list of rows). Return the distribution after k steps, each entry rounded to 3 decimals.</p>',
         """
def step_distribution(dist, P, k):
    # your code here
    pass
""", [('step_distribution([0, 0, 1], [[0.7, 0.2, 0.1], [0.3, 0.4, 0.3], [0.2, 0.4, 0.4]], 2)', [0.34, 0.36, 0.3]), ('step_distribution([1, 0], [[0.9, 0.1], [0.5, 0.5]], 1)', [0.9, 0.1]), ('step_distribution([1, 0], [[0.9, 0.1], [0.5, 0.5]], 50)', [0.833, 0.167])],
         """
def step_distribution(dist, P, k):
    d = list(dist)
    n = len(d)
    for _ in range(k):
        d = [sum(d[i] * P[i][j] for i in range(n)) for j in range(n)]
    return [round(v, 3) for v in d]
""", 'Each step, the new chance of j is the sum over i of d[i] times P[i][j].', '<p>After 50 steps the two state chain is at its stationary distribution, 5/6 and 1/6, whatever the start.</p>')
K.assign('mrp_values', 'm', 'Values by repeated backups',
         '<p>Write <code>mrp_values(P, R, gamma, sweeps)</code> that starts with all values 0 and repeats V &larr; R + &gamma;PV the given number of times. Return the values rounded to 3 decimals.</p>',
         """
def mrp_values(P, R, gamma, sweeps):
    # your code here
    pass
""", [('mrp_values([[0, 0.5, 0, 0.5, 0], [0, 0, 0.8, 0.2, 0], [0, 0, 0, 0.4, 0.6], [0.4, 0, 0, 0.6, 0], [0, 0, 0, 0, 1]], [-1, -2, 10, -1, 0], 0.9, 200)', [-0.138, 4.198, 9.179, -2.282, 0.0]), ('mrp_values([[0.6, 0.4], [0, 1]], [-1, 0], 0.9, 200)', [-2.174, 0.0]), ('mrp_values([[0, 1], [0, 1]], [5, 0], 0.5, 1)', [5.0, 0.0])],
         """
def mrp_values(P, R, gamma, sweeps):
    n = len(R)
    V = [0.0] * n
    for _ in range(sweeps):
        V = [R[s] + gamma * sum(P[s][t] * V[t] for t in range(n)) for s in range(n)]
    return [round(v, 3) for v in V]
""", 'Build the whole new list from the old one each sweep.', '<p>The first test matches the day MRP in the lesson. A synchronous update, which uses only old values, is the textbook form. Updating in place also converges and is often faster.</p>')
K.assign('one_step_lookahead', 'm', 'One step lookahead',
         '<p>Write <code>one_step_lookahead(P, R, V, gamma)</code> for one state. P[a] is the list of next state chances for action a, R[a] its expected reward, and V the list of next state values. Return the list of action values R[a] + &gamma; &Sigma; P[a][s&prime;] V[s&prime;], each rounded to 3 decimals.</p>',
         """
def one_step_lookahead(P, R, V, gamma):
    # your code here
    pass
""", [('one_step_lookahead([[1, 0], [0.5, 0.5]], [1, 2], [10, 0], 0.9)', [10.0, 6.5]), ('one_step_lookahead([[0, 1], [1, 0]], [-1, -1], [-20, -18], 1.0)', [-19.0, -21.0])],
         """
def one_step_lookahead(P, R, V, gamma):
    return [round(R[a] + gamma * sum(p * v for p, v in zip(P[a], V)), 3) for a in range(len(R))]
""", 'One line per action: reward plus discounted expected next value.', '<p>Taking the argmax of this list is the greedy step used by policy iteration and value iteration in the next chapter.</p>')

K.must('Markov', 'Next state depends only on the current state. Chain: P with rows adding to 1. d<sub>t+k</sub> = d<sub>t</sub>P<sup>k</sup>, stationary &pi; = &pi;P.')
K.must('MDP', '(S, A, p, R, &gamma;). MDP + fixed policy = MRP. MRP: V = R + &gamma;PV, V = (I &minus; &gamma;P)<sup>&minus;1</sup>R.')
K.must('Values', 'v<sub>&pi;</sub>(s) = E[G | s], q<sub>&pi;</sub>(s, a) = E[G | s, a]. v = &Sigma; &pi; q, q = &Sigma; p (r + &gamma;v).')
K.must('Optimality', 'v*(s) = max<sub>a</sub> &Sigma; p (r + &gamma;v*). Greedy on q* is optimal. Nonlinear, solved iteratively.')
K.must('Convergence', 'Bellman operator is a &gamma; contraction, unique fixed point, error shrinks by &gamma; per sweep.')
K.must('Gridworld', 'Random policy values &minus;14 to &minus;22, optimal values = &minus;distance to exit. Greedy on v<sub>&pi;</sub> improves &pi;.')

T = K.topic(
    slug='ml-mdp', topic='ml-mdp', step=(1, 'RL basics', 'ml-r1', 'Learn how an agent learns from rewards: returns and discounting, bandits that balance trying and using, and the Markov decision process behind every RL problem.', 'Intermediate'),
    title='Markov decision processes and Bellman equations', short='MDPs and Bellman', badge='1.3', minutes=50,
    lead='Frame every RL problem as a Markov decision process: the Markov property and chains, reward processes and their exact values, state and action values of a policy, and the Bellman expectation and optimality equations.',
    desc='Markov property, Markov chain, transition matrix, stationary distribution, Markov reward process, Markov decision process, value function, action value, Q function, Bellman expectation equation, Bellman optimality equation, optimal policy, gridworld, contraction, POMDP.',
    summary='Markov chains, reward processes, MDPs, state and action values, and the Bellman expectation and optimality equations.',
    keywords=['Markov decision process', 'MDP', 'Markov chain', 'Bellman equation', 'value function', 'Q function', 'optimal policy', 'stationary distribution', 'gridworld', 'POMDP'],
    recap='<p>An MDP is states, actions, transitions, rewards and a discount. Values obey the Bellman equations, a fixed policy gives a linear system, and the optimal policy acts greedily on q*.</p>',
    added='2026-11-13', leet=leet_items())
