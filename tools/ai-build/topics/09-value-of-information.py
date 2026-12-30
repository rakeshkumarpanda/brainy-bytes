# Chapter 3.3: the value of information. Source: lecture 4 (the MBA decision with cost 10, market good 0.25,
# medium 0.5, poor 0.25, gross payoffs 32, 16, 12 with the MBA and 12, 8, 4 without; deciding first gives 9 against 8;
# the oracle gives 10.5; VOI 1.5; the student's mistake; VOI is never negative; the exploratory drilling and lease
# pricing case; practice problem C, the outdoor or indoor venue with VOI 10).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('voi', r'''
# Value of perfect information: best expected payoff with the oracle minus best without it
states = [("good", 0.25), ("medium", 0.5), ("poor", 0.25)]
pay = {"MBA":    {"good": 32 - 10, "medium": 16 - 10, "poor": 12 - 10},
       "no MBA": {"good": 12,      "medium": 8,       "poor": 4}}

without = {a: sum(p * pay[a][s] for s, p in states) for a in pay}
best_without = max(without.values())
with_info = sum(p * max(pay[a][s] for a in pay) for s, p in states)

print("decide first   :", without, " best =", best_without)
print("oracle first   :", with_info)
print("value of information =", with_info - best_without)
''')

K.code('imperfect', r'''
# An imperfect forecast for the venue problem: it is right with probability q
prior = {"sunny": 0.5, "rainy": 0.5}
pay = {"outdoor": {"sunny": 50, "rainy": -20}, "indoor": {"sunny": 30, "rainy": 25}}
best_without = max(sum(prior[s] * pay[a][s] for s in prior) for a in pay)

for q in (0.5, 0.7, 0.9, 1.0):
    total = 0
    for signal in prior:                              # the forecast says "sunny" or "rainy"
        joint = {s: prior[s] * (q if s == signal else 1 - q) for s in prior}
        p_signal = sum(joint.values())
        post = {s: joint[s] / p_signal for s in prior}  # Bayes rule
        total += p_signal * max(sum(post[s] * pay[a][s] for s in prior) for a in pay)
    print(f"forecast accuracy {q}: value of the forecast = {total - best_without:.2f}")
''')

K.lesson('mba', 'What is it worth to know first?', f'''
<h3>Ringing up before you drive off</h3>
<p>You need a certain screw. The hardware shop is twenty minutes away. You can simply drive there and hope. Or you ring up first: &ldquo;Have you got it?&rdquo; The call costs you two minutes. Is it worth it?</p>
<p>It depends. If the shop always has it, the call is superfluous. If you would drive there in any case, because you need paint as well, it is superfluous too. But if it could be that you turn round and go to another shop because of the answer, then the two minutes are well spent. That is the whole idea of this chapter. A piece of news is worth just as much as the better decisions that it makes possible. This can be calculated, down to the cent.</p>
<h3>The course that costs money</h3>
<p>The example from the lecture: somebody is considering whether to do an MBA, an expensive course of studies. It costs 10. Whether it is worth it depends on how the job market will be afterwards, and nobody knows that yet.</p>
{table(['Market (probability)', 'With MBA, gross', 'With MBA, net of 10', 'Without MBA'], [
    ['Good (0.25)', '32', '22', '12'], ['Medium (0.5)', '16', '6', '8'], ['Poor (0.25)', '12', '2', '4']])}
<p>Look at the table row by row. In a good market the MBA is far ahead, 22 against 12. In the other two it is behind, 6 against 8 and 2 against 4. So there is no answer that is right in every case. Precisely then news is worth something.</p>
{steps('Case A: decide before the market is known', [
    'E[MBA] = 0.25 × 22 + 0.5 × 6 + 0.25 × 2 = 5.5 + 3 + 0.5 = 9.',
    'E[no MBA] = 0.25 × 12 + 0.5 × 8 + 0.25 × 4 = 3 + 4 + 1 = 8.',
    eq('Get the MBA, expected payoff 9')])}
<p>Without news one has to choose one row of the table in one&rsquo;s head for all three worlds at once. The MBA brings 9 on average, no MBA 8. So take it. And be aware that in three cases out of four one will regret it afterwards. That is no contradiction, for in the fourth case it brings so much more.</p>
{steps('Case B: an oracle tells you the market first', [
    'Good: max(22, 12) = 22, get the MBA.',
    'Medium: max(6, 8) = 8, skip it. Poor: max(2, 4) = 4, skip it.',
    eq('E[with information] = 0.25 × 22 + 0.5 × 8 + 0.25 × 4 = 10.5')])}
<p>Now somebody comes who knows the future. An oracle. It tells you which world it will be, before you decide. If it says &ldquo;good&rdquo;, you do the MBA. If it says &ldquo;medium&rdquo; or &ldquo;poor&rdquo;, you leave it. The oracle does not make the market better. A bad market remains bad. But in each world you do the right thing for this world. This brings 10.5 on average.</p>
{fxs(
    fx('Value of perfect information', 'VOI = E[ max<sub><i>a</i></sub> <i>u</i>(<i>a</i>, <i>s</i>) ] − max<sub><i>a</i></sub> E[ <i>u</i>(<i>a</i>, <i>s</i>) ]', 'Best with the oracle (choose per state, then average) minus best without (average per action, then choose).', key=True),
    fx('MBA example', 'VOI = 10.5 − 9 = 1.5', 'Pay an oracle anything below 1.5. Above 1.5 you are better off deciding now.', key=True))}
<p>The two halves of the formula contain the same words in a different order, and in this order lies the whole secret. With the oracle: first choose, then average. Without: first average, then choose. The difference is the value of the news. Here 1.5. If the oracle wants 1 for its service, pay it. If it wants 2, say thank you and decide yourself.</p>
{viz('voi')}
<p>In the animation the table is in a text field, and you can write your own numbers into it. One line for each world: name, probability, and then what each action brings. Start with the MBA. Then pull the price the oracle asks for up to 3. Now it would be more expensive than it is useful.</p>
{code('voi')}
<p>The program does the two orders one after the other. <code>without</code> averages for each action and then takes the maximum. <code>with_info</code> takes the maximum in each state and then averages. The output shows 9.0, 10.5 and 1.5.</p>
{note('A student in class computed 0.25 × 22 + 0.5 × 8 + 0.25 × 4 as the no information value. That mixes actions across states, which you can only do once you know the state. Without information you must use one action in every state.', 'warn')}
<p>The mistake in the note is easy to make, and that is why it is worth understanding it. Somebody without information has calculated: &ldquo;In a good market I&rsquo;d get 22, in a medium one 8, in a bad one 4.&rdquo; But 22 is with an MBA and 8 without one. Nobody can have an MBA in one world and not in the other if they had to decide before they knew which world it is. Whoever mixes the rows has secretly already used the oracle.</p>
''', kw=['value of information', 'MBA', 'oracle', 'perfect information', 'decide first', 'job market'])

K.lesson('never', 'Information is never worth less than zero', f'''
<h3>News cannot do any harm</h3>
<p>Is it possible that one is worse off with news? Sometimes it feels like that. &ldquo;If only I hadn&rsquo;t asked.&rdquo; But if one looks closely, what hurts is the bad world and not the news of it.</p>
<p>The reason is so simple that one almost feels cheated. If the oracle tells you something, you may still do what you would have done without it. Nobody forces you to listen. So you have all the possibilities you had before and one more. And with more possibilities the best one cannot become worse.</p>
{steps('Proof that VOI ≥ 0', [
    'Let a* be the best action without information, so the no information value is E[u(a*, s)].',
    'For every state s, max<sub>a</sub> u(a, s) ≥ u(a*, s), since a* is one of the options.',
    'Take the expectation of both sides over s.',
    eq('E[max<sub>a</sub> u(a, s)] ≥ E[u(a*, s)], so VOI ≥ 0'),
    'Equality holds exactly when one action is best in every state. The oracle then never changes your choice.'])}
<p>The proof writes precisely this down. a* is what you would do without news. In every single world the best is at least as good as a*. So it is on average as well.</p>
<p>Look at the last line too. When is news worth exactly zero? When one action is the best in all worlds. Then the oracle may say whatever it likes, you do the same thing anyway. A friend who asks you for advice for the fifth time although the decision has long been made does not need any information. Perhaps they need something else.</p>
<h3>Two conditions</h3>
{steps('Practice problem C: book an outdoor or indoor venue before knowing the weather', [
    'Sunny 0.5, rainy 0.5. Outdoor pays 50 or −20. Indoor pays 30 or 25.',
    'No forecast: E[outdoor] = 15 and E[indoor] = 27.5, so book indoor, value 27.5.',
    'Perfect forecast: sunny pick outdoor 50, rainy pick indoor 25, so 0.5 × 50 + 0.5 × 25 = 37.5.',
    eq('VOI = 37.5 − 27.5 = 10')])}
<p>With the wedding room outdoors or indoors the news is worth 10, and that is a lot, more than a third of the whole. One can see why. The two actions are very different in the rain, −20 against 25. And both kinds of weather are equally probable.</p>
<p>From this two rules of thumb can be read. News is worth a lot if one really does not know, and if there is much at stake. If one is already almost certain, it changes little. If both choices bring almost the same, it does not matter. Nobody has the soil under a garden shed examined, but everyone does so under a skyscraper.</p>
{viz('voi', names='Outdoor, Indoor', tab='Sunny 0.5 50 30\nRainy 0.5 -20 25', fee=5)}
<p>Do the third tip now. There A is better than B in both worlds. The value drops to zero. Then change one of the numbers so that B is a little ahead in one world, and watch how a value appears out of nothing.</p>
{scene('exploratory drilling', '<p>An oil company can buy a lease at price X. From geology it already has probabilities for how oily the site is, which give an expected value Y without any survey. A survey costs money but reveals more. If X is far below Y the deal is good enough already and the survey adds little. If the survey is cheap compared with what it might change, survey first. The probabilities are known before drilling, exactly like the market probabilities in the MBA example. This is also one reason firms negotiate options on two or three sites instead of surveying one in depth.</p>')}
<p>The oil company shows the whole thing with real money. Before the survey it already has an opinion, the probabilities from geology. If this opinion together with the price already gives a clear answer, it can save itself the survey. If the answer is on the brink, even an expensive survey may be cheap. So it is not the exactness of a measurement that decides on its value but whether the decision is wobbling.</p>
''', kw=['VOI non negative', 'proof', 'practice problem C', 'venue', 'weather forecast', 'drilling', 'lease'])

K.lesson('imperfect', 'Imperfect information and Bayes', f'''
<h3>Oracles that are sometimes wrong</h3>
<p>There are no oracles. There are weather forecasts, doctors, test drives and aunts who have a feeling about something. All of them are right only sometimes. How much is such a half-knowledge worth?</p>
{fxs(
    fx('Bayes update', '<i>P</i>(<i>s</i> | signal) = ' + frac('<i>P</i>(signal | <i>s</i>) <i>P</i>(<i>s</i>)', '<i>P</i>(signal)'), 'The forecast shifts the probabilities, not the payoffs.', key=True),
    fx('Value of imperfect information', 'VOI = ∑<sub>signals</sub> <i>P</i>(signal) max<sub><i>a</i></sub> E[<i>u</i>(<i>a</i>, <i>s</i>) | signal] − max<sub><i>a</i></sub> E[<i>u</i>(<i>a</i>, <i>s</i>)]', 'Between 0 and the value of perfect information.'))}
<p>Three steps. Listen: the forecast says &ldquo;sunny&rdquo;. Change your mind, but only as far as the forecast deserves it. This is what Bayes&rsquo; rule does, you know it from the chapters about probability. If the forecast is right in nine cases out of ten, and before that both were equally probable, then afterwards the sun has 90 per cent. Choose what is best with these new probabilities. One does this for every possible answer and averages over how often each answer comes.</p>
{code('imperfect')}
<p>The program goes through four forecasts with different qualities. The output is instructive. With 0.5 the value is 0. With 0.7 it is only 0.25. With 0.9 suddenly 6.75, and with a perfect one 10.</p>
<p>So a forecast that is right 70 per cent of the time is worth almost nothing here. This surprises most people, because 70 per cent sounds quite good. The reason is again the same one. With 70 per cent sun the room outdoors is only just better, 29 against 28.5. The news hardly moves the decision over the edge. With 90 per cent it moves it far over.</p>
{steps('Venue problem with a forecast that is right 90% of the time', [
    'Forecast says sunny with probability 0.5. Then P(sunny | says sunny) = 0.45/0.5 = 0.9.',
    'Outdoor: 0.9 × 50 + 0.1 × (−20) = 43. Indoor: 0.9 × 30 + 0.1 × 25 = 29.5. Choose outdoor, 43.',
    'Forecast says rainy: P(sunny) = 0.1. Outdoor 5 − 18 = −13, indoor 3 + 22.5 = 25.5. Choose indoor, 25.5.',
    'Expected value with the forecast: 0.5 × 43 + 0.5 × 25.5 = 34.25.',
    eq('VOI = 34.25 − 27.5 = 6.75, less than 10 for a perfect forecast')])}
<p>Go through it once with a pencil. The two halves, 43 and 25.5, are what you get after &ldquo;sunny&rdquo; and after &ldquo;rainy&rdquo;. Averaged 34.25. Take away 27.5, what you would have had without a forecast. 6.75. If the weather service asks for 5, it is worth it. For 8 it is not.</p>
<h3>Being wrong reliably</h3>
{deep('A forecast that is right half the time is worth nothing', '<p>With q = 0.5 the posterior after either signal equals the prior, 0.5 and 0.5. The best action after each signal is the same as without the forecast, so the value is exactly 0. Information has value only if it can change what you do. Below q = 0.5 the forecast is still useful: reverse what it says.</p>')}
<p>The last sentence in the box is one to smile about, and it is true. If you have a friend who is wrong about every football result, they are worth just as much as one who is always right. You only have to bet on the opposite. Worthless is only somebody who is right exactly half the time, for with them you can do nothing in either direction.</p>
<h3>Tests at the doctor&rsquo;s</h3>
<p>The same calculation is behind a question that touches everybody at some time. Should one have a test done? Suppose there is an illness that one person in a hundred has. A test finds 90 per cent of the ill people, and with the healthy ones it raises a false alarm in 9 per cent of cases. The test comes back positive. How probable is it that you are ill?</p>
<p>Take a thousand people. Ten are ill, nine of them have a positive test. 990 are healthy, about 89 of them have a positive test as well. So 98 positives altogether, and only nine of them are really ill. That is 9 per cent. The test has raised the probability from one to nine per cent. That is a lot, and yet it is still far more probable that everything is all right.</p>
<p>Now comes the question of this chapter: does the news change what one does? If the treatment is harmless and the illness bad, one would perhaps treat already at 9 per cent. Then the test was worth something. If the treatment is hard and one would only begin it at 50 per cent, this test alone does not change anything. Then it only has a value if a second, more exact one follows. A good doctor thinks like this before they order something. You may ask as well, quite politely: &ldquo;What will we do differently, depending on what comes out?&rdquo;</p>
{ladder(
    '<p>Finding out before you decide can only help, because you can always ignore what you learn. It is worth paying for only when it might change your choice.</p>',
    '<p>VOI = E[best per state] − best E[per action]. MBA: 10.5 − 9 = 1.5. Venue: 37.5 − 27.5 = 10. VOI ≥ 0, and it is 0 when one action wins in every state.</p>',
    '<p>For imperfect signals, compute posteriors by Bayes and the value of sample information. Blackwell\'s theorem (1953) orders information structures: one experiment is more informative than another exactly when every decision maker values it at least as much.</p>',
    '<p>In active learning and Bayesian optimization, the next query is chosen to maximize expected information or knowledge gradient, a direct use of value of information. Exploration bonuses in reinforcement learning, such as information directed sampling, trade the value of information against the immediate regret.</p>')}
''', kw=['imperfect information', 'Bayes rule', 'posterior', 'forecast accuracy', 'Blackwell', 'value of sample information', 'active learning'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('a weather forecast before a picnic', '<p>An outdoor picnic is worth 100 if sunny and 0 if it rains. An indoor party is worth 60 whatever the weather. Rain has probability 0.3. How much should you pay for a perfect forecast?</p>')}
{steps('Work it out: the value of perfect information', ['Without a forecast: outdoors gives 0.7 × 100 = 70, indoors 60. Choose outdoors, 70.', 'With a forecast: sunny (0.7) choose outdoors 100, rain (0.3) choose indoors 60.', 'Expected value with the forecast: 0.7 × 100 + 0.3 × 60 = 88.', eq('Value of perfect information = 88 − 70 = 18')])}
<p>Check it yourself with the two rules. Without a forecast one goes outside. The forecast changes something only if it says rain, and that happens in 30 per cent of cases. Then one saves 60, because one is sitting inside. 0.3 times 60 is 18. This is a quick way of getting there: how often does the news change what I do, and how much do I gain each time?</p>
<h3>A second example: the walnut tree in Sighișoara</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Behind Ioana&rsquo;s house in Sighișoara there is a walnut tree, older than the house. In March a branch as thick as an arm lies on the grass after a stormy night. &ldquo;It&rsquo;s got to go,&rdquo; says her husband Radu. &ldquo;If the whole thing comes down, it&rsquo;ll fall on the roof.&rdquo;</p>
<p>Ioana does not want to. The tree gives shade, the children have a swing on it, and in October there are walnuts for the whole street. But she does not want it on the roof either. She fetches a sheet of paper. Having it felled costs 600, and what they would lose with it, she puts at 300. So felling costs 900, in any case. If they leave it and it is healthy, it costs nothing. If it is rotten inside, it will fall sooner or later, and then the roof costs 6,000.</p>
<p>&ldquo;How probable is it that it&rsquo;s rotten?&rdquo; asks Radu. &ldquo;The neighbour says one in ten.&rdquo; One in ten times 6,000, that is 600 on average for leaving it. 600 is less than 900. &ldquo;So we&rsquo;ll leave it,&rdquo; says Ioana. &ldquo;And sleep badly,&rdquo; says Radu.</p>
<p>He has read about a woman who examines trees. She knocks on the trunk with a small hammer, sticks sensors on it and can see on a screen whether it is hollow. She charges 150. &ldquo;150 for knocking on a tree,&rdquo; says Ioana. &ldquo;For that we can almost pay a quarter of the felling.&rdquo; But she goes on writing. If the woman says &ldquo;healthy&rdquo;, nine times out of ten, they leave it, and it costs nothing. If she says &ldquo;rotten&rdquo;, one time in ten, they fell it, 900. On average 90. &ldquo;Before it was 600,&rdquo; she says slowly. &ldquo;Now it&rsquo;s 90. So her knocking is worth 510 to us.&rdquo; She looks up. &ldquo;And she only wants 150.&rdquo;</p>
<p>&ldquo;I&rsquo;d also like to know how old it is,&rdquo; says Radu. &ldquo;She can tell us that too, for 40 more.&rdquo; Ioana thinks about it. &ldquo;What would we do if it&rsquo;s a hundred?&rdquo; &ldquo;Nothing.&rdquo; &ldquo;And if it&rsquo;s a hundred and fifty?&rdquo; &ldquo;Nothing either.&rdquo; &ldquo;Then it&rsquo;s worth nothing,&rdquo; says Ioana. &ldquo;I&rsquo;d still like to know it,&rdquo; says Radu. They leave it at that: he may pay the 40 from his own pocket, as a pleasure, and not as part of the decision.</p>
<p>The woman comes on a Thursday, knocks, sticks, looks. The trunk is sound. Only one more branch above the swing is hollow, and she advises them to have that one taken off. &ldquo;So we&rsquo;d have left it standing anyway,&rdquo; says Radu in the evening. &ldquo;Was the 150 wasted then?&rdquo; Ioana listens. Outside it is blowing hard, and for the first time since March she is not lying awake. &ldquo;We didn&rsquo;t know that,&rdquo; she says. &ldquo;And if she&rsquo;d said the other thing, you&rsquo;d have ordered the saw today.&rdquo;</p>
<p>The tree is a hundred and thirty, by the way.</p>
<h3>Asking before one acts</h3>
{deep('the analysis', '<p>Information is never worth less than zero: with information you could always make the same choice as without it, so E[max<sub>a</sub> V(a | signal)] ≥ max<sub>a</sub> E[V(a | signal)]. The gap is zero exactly when the best action is the same for every signal. Imperfect information is valued the same way, with posterior probabilities from Bayes’ rule.</p>')}
{deep('the research view', '<p>Active learning and Bayesian optimisation pick the next experiment or label by its expected value of information or information gain. AI assistants that ask a clarifying question before acting use the same calculation: ask only if the answer could change the action enough to repay the cost of asking.</p>')}
<p>This is of great practical importance for machines, for they can ask as well. A chat program that is to book a journey has not understood whether &ldquo;Friday&rdquo; means this one or the next. Should it ask? If it asks at every little thing, it becomes a nuisance. If it never asks, it books the wrong train. The right question is precisely Ioana&rsquo;s: would I do something different depending on the answer, and how bad would the wrong thing be? Then ask. Otherwise get on with it.</p>
<p>Learning programs also choose their exercises in this way. Out of a million unlabelled pictures one has a human look at the ones about which the program is wavering, for with the others it would learn nothing new.</p>
{note('If every forecast would lead to the same choice, the forecast is worth 0 to you, however accurate it is.', 'warn')}
<h3>Why one still does not like asking</h3>
<p>If news can never do any harm, why do people sometimes prefer not to know something? Somebody does not open a letter from the bank for weeks. Somebody does not step on the scales. In the calculation of this chapter that is never sensible, for one could open the letter and then do nothing.</p>
<p>But the calculation has left something out. Knowing itself feels like something. A bad number spoils the evening, even if one does not change anything because of it. That is a real cost, and one may add it to the bill. One should only do so honestly. Usually the unopened letter spoils more evenings than the opened one. And usually, in contrast to what one tells oneself, there would be something to be done. If you are avoiding a piece of news, use Ioana&rsquo;s test the other way round: &ldquo;If the worst is in it, what would I do then?&rdquo; If something occurs to you, open it today.</p>
<h3>A wrong belief: more information is always worth it</h3>
<p>It never does harm, that is what we have proved. But it was free in the proof. As soon as it costs something, money, time or nerves, it has to earn it. Reading a tenth review of a kettle does not change anything about the kettle you buy. The evening is gone nevertheless. The next time you go on searching, ask yourself: &ldquo;What would I have to find in order to decide differently?&rdquo; If nothing occurs to you, stop.</p>
<p>There is also the opposite mistake. Somebody pays for a report and does not act on it, because the decision has long been made. That report was worth nothing, however good it was.</p>
<h3>What you should take with you</h3>
<p>The value of a piece of news is the average with the news minus the average without it. With news one first chooses for each world and then averages. Without news one first averages and then chooses a single action. This value is never negative, and it is zero if one does the same thing in every world anyway. It is big if one is really uncertain and there is a lot at stake. Uncertain news is worth less than certain news, and often much less than one would think, because it has to push the decision over the edge.</p>
<p>Something for today: take a question that you wanted to look up or ask somebody about today. Before you do it, write down what you would do with each possible answer. If the same thing is written there twice, cross out the question.</p>
''', kw=['value of information', 'perfect information', 'Bayes', 'active learning', 'clarifying questions'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In the MBA example without information, which action is best?', ['Get the MBA, 9', 'Skip the MBA, 8', 'Indifferent', 'Ask the oracle'], 0,
       'Compare 9 and 8.', 'E[MBA] = 9 > E[no MBA] = 8.')
K.quiz('e', 'With the oracle, the expected payoff is', ['9', '10', '10.5', '22'], 2,
       'Pick per state, then average.', '0.25 × 22 + 0.5 × 8 + 0.25 × 4 = 10.5.')
K.quiz('e', 'The value of perfect information in the MBA example is', ['0.5', '1', '1.5', '2.5'], 2,
       '10.5 − 9.', 'You should pay up to 1.5 for the oracle.')
K.quiz('e', 'The value of information can be', ['Negative', 'Zero or positive', 'Only positive', 'Any number'], 1,
       'You can ignore what you learn.', 'Ignoring the information reproduces the no information value, so VOI ≥ 0.')
K.quiz('m', 'When is VOI exactly 0?', ['When the oracle is expensive', 'When one action is best in every state', 'When all states are equally likely', 'Never'], 1,
       'Would you ever change your mind?', 'If the same action wins in every state, knowing the state changes nothing.')
K.quiz('m', 'Practice problem C: the best choice without a forecast is', ['Outdoor, 15', 'Indoor, 27.5', 'Outdoor, 37.5', 'Indoor, 25'], 1,
       'Average each action.', 'Indoor 0.5 × 30 + 0.5 × 25 = 27.5 beats outdoor 15.')
K.quiz('m', 'Practice problem C: the value of a perfect forecast is', ['5', '10', '12.5', '37.5'], 1,
       '37.5 − 27.5.', 'With the forecast you get 37.5.')
K.quiz('m', 'An oracle for the MBA decision asks 2. Should you pay?', ['Yes', 'No, 2 > 1.5', 'Only if risk loving', 'It does not matter'], 1,
       'Compare with VOI.', 'Paying 2 leaves 10.5 − 2 = 8.5 < 9.')
K.quiz('h', 'Why is 0.25 × 22 + 0.5 × 8 + 0.25 × 4 not the no information value?', ['Arithmetic error', 'It uses different actions in different states, which needs the state to be known', 'The probabilities are wrong', 'The MBA cost is ignored'], 1,
       'One action for all states.', 'Without information, one action must be used whatever the state.')
K.quiz('h', 'A weather forecast that is right exactly half the time is worth', ['Half the perfect value', 'Nothing', 'The full perfect value', 'A negative amount'], 1,
       'Does it change beliefs?', 'With q = 0.5 the posterior equals the prior, so no decision changes.')
K.quiz('x', 'Blackwell\'s theorem compares', ['Utility functions', 'Information structures by how every decision maker values them', 'Discount factors', 'Strategies in games'], 1,
       'More informative experiments.', 'One experiment is more informative than another if every decision problem values it at least as much.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'MBA example: what is E[MBA] net of its cost?', '9', 'Net payoffs 22, 6, 2.',
       ['0.25 × 22 = 5.5.', '0.5 × 6 = 3 and 0.25 × 2 = 0.5.', eq('E = 9')], check=9)
K.calc('e', 'MBA example: what is E[no MBA]?', '8', 'Payoffs 12, 8, 4.',
       ['0.25 × 12 = 3.', '0.5 × 8 = 4 and 0.25 × 4 = 1.', eq('E = 8')], check=8)
K.calc('e', 'MBA example: what is the value of perfect information?', '1.5', 'With minus without.',
       ['With the oracle: 10.5.', 'Without: 9.', eq('VOI = 1.5')], check=1.5)
K.calc('m', 'Practice problem C: what is E[outdoor] without a forecast?', '15', '0.5 × 50 + 0.5 × (−20).',
       ['0.5 × 50 = 25.', '0.5 × (−20) = −10.', eq('E = 15')], check=15)
K.calc('m', 'Practice problem C: what is the expected payoff with a perfect forecast?', '37.5', 'Best per state.',
       ['Sunny: max(50, 30) = 50.', 'Rainy: max(−20, 25) = 25.', eq('0.5 × 50 + 0.5 × 25 = 37.5')], check=37.5)
K.calc('m', 'MBA example: if the MBA cost were 12 instead of 10, what would E[MBA] be?', '7', 'Subtract 2 more in every state.',
       ['Net payoffs become 20, 4, 0.', '0.25 × 20 + 0.5 × 4 + 0 = 5 + 2.', eq('E[MBA] = 7 &lt; 8, now skip it')], check=7)
K.calc('m', 'With MBA cost 12, what is the value of perfect information?', '2', 'Recompute both sides.',
       ['Without: max(E[MBA], E[no MBA]) = max(7, 8) = 8.', 'With the oracle: good max(20, 12) = 20, medium max(4, 8) = 8, poor max(0, 4) = 4.', 'Expected value with the oracle: 0.25 × 20 + 0.5 × 8 + 0.25 × 4 = 5 + 4 + 1 = 10.', eq('VOI = 10 − 8 = 2'), 'A dearer MBA makes the decision closer, so knowing the market is worth more.'], check=2)
K.calc('h', 'Venue problem with a forecast right 90% of the time: what is the value of the forecast?', '6.75', 'Bayes, choose per signal, average.',
       ['Says sunny (prob 0.5): P(sunny) = 0.9, outdoor 43 beats indoor 29.5.', 'Says rainy (prob 0.5): P(sunny) = 0.1, indoor 25.5 beats outdoor −13.', 'With the forecast: 0.5 × 43 + 0.5 × 25.5 = 34.25.', eq('Value = 34.25 − 27.5 = 6.75')], check=6.75)
K.calc('h', 'Venue problem: below what P(sunny) is indoor better than outdoor without a forecast? Four decimals.', '0.6923', 'Solve 50p − 20(1 − p) = 30p + 25(1 − p).',
       ['Outdoor: 70p − 20. Indoor: 5p + 25.', '70p − 20 = 5p + 25 gives 65p = 45.', eq('p = 45/65 = 0.6923')], check=45 / 65, tol=0.00005)
K.calc('h', 'Venue problem with P(sunny) = 0.8: what is the value of perfect information?', '9', 'Recompute with the new prior.',
       ['Without: outdoor 0.8 × 50 − 0.2 × 20 = 36, indoor 24 + 5 = 29, choose outdoor 36.', 'With: 0.8 × 50 + 0.2 × 25 = 45.', eq('VOI = 45 − 36 = 9')], check=9)
K.calc('x', 'Venue problem: what is the smallest forecast accuracy q at which the forecast has positive value? Four decimals.', '0.6923', 'After a "sunny" signal, outdoor must become best.',
       ['Before the signal indoor is best, so value appears once a signal flips the choice.', 'After "sunny": P(sunny | sunny) = 0.5q ÷ 0.5 = q.', 'Outdoor beats indoor when q &gt; 45/65.', eq('q &gt; 0.6923')], check=45 / 65, tol=0.00005)

# ---------------------------------------------------------------- assignments
K.assign('voi', 'e', 'Value of perfect information',
         '<p>Write <code>voi(probs, pay)</code>. probs is a list of state probabilities and pay maps an action to its list of payoffs, one per state. Return the value of perfect information rounded to 4 decimals.</p>',
         '''
def voi(probs, pay):
    # your code here
    pass
''', [("voi([0.25, 0.5, 0.25], {'MBA': [22, 6, 2], 'No': [12, 8, 4]})", 1.5), ("voi([0.5, 0.5], {'Out': [50, -20], 'In': [30, 25]})", 10.0),
      ("voi([0.5, 0.5], {'A': [10, 8], 'B': [5, 3]})", 0.0)],
         '''
def voi(probs, pay):
    without = max(sum(p * x for p, x in zip(probs, xs)) for xs in pay.values())
    with_info = sum(p * max(xs[i] for xs in pay.values()) for i, p in enumerate(probs))
    return round(with_info - without, 4)
''', 'Without: average each action, then take the max. With: take the max in each state, then average.', '<p>The third test has one action best in every state, so the information is worth 0.</p>')
K.assign('forecast', 'h', 'Value of an imperfect forecast',
         '<p>Write <code>forecast_value(prior, pay, q)</code> for two states. prior is [P(s0), P(s1)], pay maps action to [payoff in s0, payoff in s1], and the forecast names the true state with probability q. Return the value of the forecast rounded to 4 decimals.</p>',
         '''
def forecast_value(prior, pay, q):
    # your code here
    pass
''', [("forecast_value([0.5, 0.5], {'Out': [50, -20], 'In': [30, 25]}, 0.9)", 6.75), ("forecast_value([0.5, 0.5], {'Out': [50, -20], 'In': [30, 25]}, 0.5)", 0.0),
      ("forecast_value([0.5, 0.5], {'Out': [50, -20], 'In': [30, 25]}, 1.0)", 10.0)],
         '''
def forecast_value(prior, pay, q):
    without = max(sum(p * x for p, x in zip(prior, xs)) for xs in pay.values())
    total = 0
    for sig in (0, 1):
        joint = [prior[s] * (q if s == sig else 1 - q) for s in (0, 1)]
        ps = sum(joint)
        if ps == 0:
            continue
        total += max(sum(j * x for j, x in zip(joint, xs)) for xs in pay.values())
    return round(total - without, 4)
''', 'For each signal, the joint probabilities P(s and signal) already include P(signal), so the max of Σ joint × payoff is P(signal) times the posterior best.',
         '<p>q = 1 reproduces the perfect forecast value 10, and q = 0.5 is worthless.</p>')

K.must('VOI formula', 'VOI = E[max_a u(a, s)] − max_a E[u(a, s)]. Choose per state then average, minus average per action then choose.')
K.must('MBA', 'Cost 10, states 0.25/0.5/0.25. No info: 9 (MBA) vs 8. Oracle: 22, 8, 4 gives 10.5. VOI = 1.5.')
K.must('Never negative', 'You can ignore the oracle, so VOI ≥ 0. It is 0 when one action is best in every state.')
K.must('Venue practice C', 'Outdoor 50/−20, indoor 30/25 at 0.5 each. 27.5 without, 37.5 with, VOI = 10. 90% forecast: 6.75.')
K.must('Imperfect signals', 'Update by Bayes, pick the best per signal, average. Worth 0 if it cannot change the decision (q = 0.5).')

T = K.topic(
    slug='value-of-information', topic='value-of-information', step=(3, 'Decisions over time', 'aai-time', 'Plan several moves ahead: backward induction, discounting, consumption over time and the value of information.', 'College and masters'),
    title='The value of information', short='Value of information', badge='3.3', minutes=40,
    lead='Work out how much it is worth to learn the state of the world before you decide, prove it can never be negative, and price imperfect forecasts with Bayes\' rule.',
    desc='The MBA decision from lecture 4, deciding before and after an oracle, the value of perfect information and the common mistake, the proof that it is never negative, practice problem C, the drilling and lease case, imperfect forecasts with Bayes\' rule, and Blackwell\'s theorem.',
    summary='The value of perfect and imperfect information, the MBA and venue examples, and why information is never worth less than zero.',
    keywords=['value of information', 'perfect information', 'oracle', 'Bayes rule', 'MBA', 'forecast', 'decision analysis'],
    recap='<p>Information is worth the gain from choosing per state instead of once for all states. The MBA oracle is worth 1.5 and a perfect weather forecast 10.</p>')
