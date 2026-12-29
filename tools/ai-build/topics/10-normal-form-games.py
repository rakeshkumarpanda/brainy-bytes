# Chapter 4.1: static games, complete information and the normal form. Source: lecture 5 (multi agent interaction
# along two axes, static against dynamic as observation not clock time, complete information and its four parts,
# common knowledge and the course boycott example, the normal form game N, S_i, v_i, profiles, finite and infinite
# games, the bimatrix convention, the Prisoner's Dilemma story and payoffs, best responses and a first look at
# dominance, practice problem D) and lecture 6 (the s_-i notation and unilateral deviation).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('game', r'''
# A finite two player game as a dictionary from profile to (payoff 1, payoff 2)
S1, S2 = ["M", "C"], ["M", "C"]
v = {("M", "M"): (-2, -2), ("M", "C"): (-5, -1),
     ("C", "M"): (-1, -5), ("C", "C"): (-4, -4)}

def best_responses_1(s2):
    top = max(v[(s1, s2)][0] for s1 in S1)
    return [s1 for s1 in S1 if v[(s1, s2)][0] == top]

def best_responses_2(s1):
    top = max(v[(s1, s2)][1] for s2 in S2)
    return [s2 for s2 in S2 if v[(s1, s2)][1] == top]

for s2 in S2:
    print("if player 2 plays", s2, "player 1's best reply:", best_responses_1(s2))
for s1 in S1:
    print("if player 1 plays", s1, "player 2's best reply:", best_responses_2(s1))
''')

K.code('deviate', r'''
# Unilateral deviation: from a profile, can any single player gain by changing only her own choice?
S = ["M", "C"]
v = {("M", "M"): (-2, -2), ("M", "C"): (-5, -1), ("C", "M"): (-1, -5), ("C", "C"): (-4, -4)}

for prof in v:
    gains = []
    for i in (0, 1):
        for alt in S:
            new = list(prof)
            new[i] = alt
            if v[tuple(new)][i] > v[prof][i]:
                gains.append(f"player {i + 1} to {alt}")
    print(prof, v[prof], "->", gains if gains else "no one gains alone, self enforcing")
''')

K.lesson('static', 'Many agents: static games of complete information', f'''
<h3>Two people in front of a narrow door</h3>
<p>You are coming out of a shop, and at the same moment somebody wants to go in. You step to the left. So do they. You step to the right. So do they. Both of you laugh.</p>
<p>Something is different here from everything that came before. The weather did not care what you did. If you took an umbrella, it did not rain less for that. The person in the door does care. They are thinking about what you will do, and you are thinking about what they will do, and both of you know this. As soon as there is somebody like that, one speaks of a game. The word sounds like a board and dice, but it means wage negotiations, traffic, advertising and washing up in a shared flat just as much.</p>
<p>One sorts games according to two questions.</p>
{table(['Axis', 'One end', 'Other end'], [
    ['What do players know about each other?', 'Complete information', 'Incomplete information'],
    ['When do players act?', 'Static: choose without seeing others\' choices', 'Dynamic: some players see earlier moves']])}
<p>The second question is the one that is misunderstood most. &ldquo;Static&rdquo; does not mean that everybody acts in the same second. It means: when you decide, you have not seen what the others have done. If two people post a sealed letter, one on Monday and the other on Thursday, that is static, as long as nobody knows what is in the other one&rsquo;s. If somebody plays chess, they see every move. That is dynamic.</p>
{steps('Practice problem D: static or dynamic?', [
    'Sealed tenders opened together after both are submitted: static. Neither bidder sees the other bid.',
    'Chess: dynamic. Every move is seen before the next one.',
    'Two candidates reveal platforms at the same moment, drafted without seeing each other: static.',
    eq('Poker betting, where each player sees earlier bets: dynamic')])}
<p>Poker is the odd one out in the list. The cards of the others are hidden, but their bets are visible, and one reacts to them. The decisive thing is whether one sees the other person&rsquo;s actions, not whether one knows everything.</p>
<h3>Everyone knows that everyone knows</h3>
<p>In this chapter all the rules lie open on the table. Everybody knows who can do what, what comes of it, and what each person likes. And something more: everybody knows that everybody knows it.</p>
{fxs(fx('Common knowledge', '<i>E</i> is common knowledge ⟺ (everyone knows)<sup><i>n</i></sup> <i>E</i> for every <i>n</i> = 1, 2, 3, …', 'Knowing a fact privately is mutual knowledge. Common knowledge needs the whole infinite chain.', key=True))}
<p>That sounds like splitting hairs. But think of a birthday surprise. Everybody in the office knows about Peter&rsquo;s party. Peter has found out about it as well, by accident. So now everybody knows. But the others do not know that Peter knows, and so they go on whispering, and Peter pretends that he has not noticed anything. If somebody says out loud at lunch, &ldquo;Peter, your party tomorrow&rdquo;, nobody has learned anything new, everybody already knew. And yet everything is different afterwards. The whispering stops. This is the difference between &ldquo;everybody knows&rdquo; and common knowledge.</p>
{scene('the class boycott', '<p>The professor used the course itself. Grades are relative. Suppose the whole class secretly agrees that nobody writes anything in the exam. For that to hold, each student must be sure every other student is committed, and sure that everyone else is sure, and so on. The moment anyone suspects one classmate might study, writing a little becomes very attractive under relative grading. Without common knowledge of commitment, the boycott unravels.</p>')}
<p>The agreement of the class breaks at exactly this point. It is not enough that everybody has promised not to write anything. Each person has to be sure that the others are sure. A single &ldquo;I think Marie looked at her book yesterday&rdquo; is enough, and the whole tower falls.</p>
''', kw=['static game', 'dynamic game', 'complete information', 'common knowledge', 'mutual knowledge', 'practice problem D'])

K.lesson('normal', 'The normal form of a game', f'''
<h3>A game on one sheet of paper</h3>
<p>How does one write down something so entangled? Astonishingly briefly. Three things, no more.</p>
{fxs(
    fx('Normal form game', '⟨ <i>N</i>, {{<i>S</i><sub><i>i</i></sub>}}, {{<i>v</i><sub><i>i</i></sub>}} ⟩', 'N = {1, …, n} players. Sᵢ = pure strategies of player i. vᵢ = payoff of player i.', key=True),
    fx('Strategy profile', '<i>s</i> = (<i>s</i>₁, …, <i>s</i><sub><i>n</i></sub>) ∈ <i>S</i>₁ × … × <i>S</i><sub><i>n</i></sub>', 'One choice per player. In a static game a strategy is simply an action.'),
    fx('Payoff function', '<i>v</i><sub><i>i</i></sub> : <i>S</i>₁ × … × <i>S</i><sub><i>n</i></sub> → ℝ', 'Your payoff depends on the whole profile, not only on your own choice.', key=True),
    fx('Everyone else', '<i>s</i><sub>−<i>i</i></sub> = (<i>s</i>₁, …, <i>s</i><sub><i>i</i>−1</sub>, <i>s</i><sub><i>i</i>+1</sub>, …, <i>s</i><sub><i>n</i></sub>)', 'Read "s minus i". We write s = (sᵢ, s₋ᵢ).'))}
<p>Who is playing. What each one can do. And what each one gets out of it, for every combination. The third is the important one. My result no longer depends only on me. So my row of numbers does not have one number per action but one per action and per answer from the others.</p>
<p>A list in which there is one choice for each player is called a profile. &ldquo;Asha goes to the dosa place, Ben goes to the pizza place&rdquo; is a profile. If one knows all the profiles and what comes of each one, one knows the whole game.</p>
<h3>The table with two numbers in each box</h3>
<p>With two players one draws a table. One player chooses the row, the other the column. They meet in one box. In the box there are two numbers, first the one for the person who chose the row, then the one for the person who chose the column.</p>
<p>It is best to learn how to read this in the most famous game of all. Two suspects are sitting in separate rooms. Each may keep silent or confess. If both keep silent, one can only prove a small thing, two years for each. If both confess, four years each. If only one confesses, they are rewarded with one year, and the other gets five.</p>
{table(['Player 1 (rows), Player 2 (columns)', 'M', 'C'], [['M', '(−2, −2)', '(−5, −1)'], ['C', '(−1, −5)', '(−4, −4)']])}
<p>There is a minus in front, because years in prison are nothing good. −2 is better than −4. This trips up many people the first time. Read the box at the top right aloud: &ldquo;The first keeps silent, the second confesses. The first gets five years, the second one.&rdquo; If you can do that without hesitating, you can read every table of this kind.</p>
{viz('bimatrix')}
<p>In the animation you can propose a box with a click. Then arrows appear. They show what happens if one of the two changes their mind and the other does not. Green means: this person would be better off. Propose the box in which both keep silent. Both arrows are green. Each has a reason to leave this box. Now the box in which both confess. No green arrow anywhere. Nobody can gain anything alone.</p>
<p>Then try rock, paper, scissors. Go through all nine boxes. In every single one there is a green arrow. This explains why one can never &ldquo;solve&rdquo; this game by always doing the same thing.</p>
''', kw=['normal form', 'strategic form', 'strategy profile', 'payoff function', 'bimatrix', "Prisoner's Dilemma", 's minus i'])

K.lesson('br', 'Best responses and unilateral deviation', f'''
<h3>What would I do if I knew it</h3>
<p>Suppose you knew for certain what the others are doing. Then the game would be over, and you would only have to do what you learned in the first chapters: take the biggest number. This choice is called the best response.</p>
{fxs(
    fx('Best response', '<i>s</i><sub><i>i</i></sub> ∈ BR<sub><i>i</i></sub>(<i>s</i><sub>−<i>i</i></sub>) ⟺ <i>v</i><sub><i>i</i></sub>(<i>s</i><sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>) ≥ <i>v</i><sub><i>i</i></sub>(<i>s</i>′<sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>) for all <i>s</i>′<sub><i>i</i></sub>', 'Hold everyone else fixed and maximize your own payoff.', key=True),
    fx('Unilateral deviation', 'from <i>s</i> to (<i>s</i>′<sub><i>i</i></sub>, <i>s</i><sub>−<i>i</i></sub>)', 'Only player i changes. A profile where no unilateral deviation helps anyone is self enforcing.'))}
<p>So cover up all the columns but one with your hand. In what remains, look for the biggest among your numbers. This is your best response to this column. Then the next column. The covering up is important, for people always want to look at the whole table at once and are attracted by a beautiful box that they cannot reach alone.</p>
<p>The second box describes the arrows from the animation. A unilateral deviation means that one person changes something and all the others stay as they are. If in some box this does not bring anything to anybody, the box holds together by itself. No police are needed for it.</p>
{steps('Best responses in the Prisoner\'s Dilemma', [
    'If player 2 plays M, player 1 compares −2 (M) with −1 (C). C is better.',
    'If player 2 plays C, player 1 compares −5 (M) with −4 (C). C is better again.',
    'So C is player 1\'s best reply whatever player 2 does. The game is symmetric, so the same holds for player 2.',
    eq('Both confess and get (−4, −4), although (−2, −2) was better for both')])}
<p>Here is the sad thing about this game, calmly step by step. If the other keeps silent, I had better confess, one year instead of two. If the other confesses, I had better confess, four years instead of five. So confess in any case. The other one thinks the same. And so both of them sit there for four years, although they could have had two. Nobody has done anything stupid. Each has done the best for themselves in every case. And the result is bad for both.</p>
<p>You know this from everyday life. At a concert somebody in the first row stands up in order to see better. The one behind has to stand up as well. In the end everybody is standing, and nobody sees any better than before, only now their feet hurt.</p>
{code('game')}
<p>The program does the covering up. <code>best_responses_1(s2)</code> holds the column fixed and looks for the biggest in it. The four lines of the output all say the same thing: C.</p>
{code('deviate')}
<p>The second one goes through every box and tries out for each player whether changing alone brings something. For (M, M) both are named. For the mixed boxes one person each. And for (C, C) it says that nobody gains alone.</p>
{note('A best response is computed against fixed choices of the others. It is not a guess about what they will do. Whether the others actually play those choices is what a solution concept, in chapter 4.3, decides.', 'tip')}
<p>The note prevents a misunderstanding. A best response is an answer to an &ldquo;if&rdquo;. It does not say what the other one will really do. One can calculate the best response to something completely improbable.</p>
{deep('Static games and extensive form', '<p>A static game is a normal form game. A dynamic game is drawn as a tree, the extensive form, with information sets that group nodes a player cannot tell apart. A static game is the special case where each player\'s whole move sits in one information set, because she has seen nothing. Every extensive form game also has a normal form, whose strategies are full contingent plans, as in the R&D tree of chapter 3.1.</p>')}
<h3>Four games that one meets everywhere</h3>
<p>After a while one recognises certain tables, as one recognises trees by their leaves. It is worth knowing four of them.</p>
<p>The dilemma, that is the one with the suspects. Each has a reason to do the thing that is bad for all. You recognise it by the sentence &ldquo;If I&rsquo;m the only one to stop, I&rsquo;m the fool.&rdquo;</p>
<p>The meeting, that is the one with the restaurant. Both want to do the same thing, only which one? You recognise it by the sentence &ldquo;I don&rsquo;t mind, as long as we find each other.&rdquo; Which side of the road one drives on is a game of this kind. Left is as good as right. Only half and half is bad.</p>
<p>The stag hunt. Together one can bring down something big, alone only a rabbit. If I trust in the others, I go along. If I doubt, I take the rabbit. You recognise it by the sentence &ldquo;I&rsquo;d join in if I knew that the others would.&rdquo; Many good ideas in companies fail because of this and not because of ill will.</p>
<p>And the cat and mouse game, rock, paper, scissors, penalty kicks. One wants to be where the other one is, and the other one does not want that at all. You recognise it by the fact that it is best to be unpredictable.</p>
<p>The remedy is different for each. With the dilemma one has to change the numbers. With the meeting a single word is enough, &ldquo;seven o&rsquo;clock at the fountain&rdquo;. With the stag hunt one needs trust, a visible first step. With cat and mouse one needs a coin. Whoever mixes them up uses the wrong remedy, for example appeals for trust in a dilemma.</p>
{ladder(
    '<p>In a game, what you get depends on what others choose too. A table lists every combination of choices and what each player gets from it.</p>',
    '<p>A normal form game has players N, strategy sets Sᵢ and payoffs vᵢ on profiles. Static means unobserved choices, not same time. Complete information makes actions, outcomes, the map and preferences common knowledge. Best responses hold s₋ᵢ fixed.</p>',
    '<p>Common knowledge is the fixed point of the everyone knows operator. Aumann\'s agreement theorem and the muddy children puzzle show how public announcements create it. Normal forms of extensive games can be reduced by merging equivalent strategies.</p>',
    '<p>Multi agent reinforcement learning builds empirical normal form games from trained policies (PSRO, Lanctot et al. 2017) and computes best responses with RL. Epistemic game theory studies which solution concepts follow from which assumptions about knowledge and rationality.</p>')}
''', kw=['best response', 'unilateral deviation', 'self enforcing', 'extensive form', 'information set', 'dominance preview'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('two friends choosing a restaurant', '<p>Asha prefers the dosa place, Ben prefers the pizza place, but both would rather eat together than alone. Neither knows what the other picks. The outcome for each depends on both choices, which is what makes it a game rather than a single person decision.</p>')}
{steps('Work it out: best responses in the restaurant game', ['Payoffs (Asha, Ben): both dosa (2, 1), both pizza (1, 2), apart (0, 0).', 'If Ben picks dosa, Asha’s best response is dosa (2 > 0). If Ben picks pizza, it is pizza (1 > 0).', 'Ben’s best responses mirror this.', eq('Two stable outcomes: both dosa and both pizza')])}
<p>This is a completely different kind of game from the one with the suspects. Asha and Ben do not want to cheat each other. They want to find each other. Two boxes hold together by themselves here, and the table does not say which one they will land in. One phone call would solve everything. With the two suspects a phone call would not help, for each could promise something and then do the other thing.</p>
<h3>A second example: two guest houses in Matera</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a lane in Matera there are two guest houses opposite each other, five rooms each. One belongs to Rosa, the other to Donato. They get on well. Rosa waters his geraniums when he is away.</p>
<p>In spring the booking portal on which both of them are listed offers something new. For 300 euros a month one can be right at the top. Rosa thinks about it at her kitchen table. Without an advertisement she earns about 2,000 a month in the season, and Donato too. If she pays and Donato does not, some of his guests will come to her. She would have 2,400 after the 300, and he only 1,400. If he pays and she does not, it is the other way round. And if both pay? Then both are at the top, that is as if nobody were at the top. No more guests than before, and some discount on top of it to stand out. 1,700 each.</p>
<p>She draws a table, two rows, two columns, and covers up one half. If Donato does not pay: 2,000 or 2,400. Pay. She covers up the other half. If Donato pays: 1,400 or 1,700. Pay. &ldquo;Strange,&rdquo; she thinks. &ldquo;It doesn&rsquo;t matter at all what he does.&rdquo; She presses the button. When she looks out of the window, there is still a light on in Donato&rsquo;s kitchen.</p>
<p>At the end of May both have 1,700. They are sitting on the steps between the houses. &ldquo;You too?&rdquo; asks Donato. &ldquo;Me too,&rdquo; says Rosa. They laugh, but not very much. &ldquo;Then in June neither of us will do it,&rdquo; he says. &ldquo;Shake on it?&rdquo; They shake hands.</p>
<p>At home Rosa looks at her table again. If Donato keeps his word, 2,000. If she paid nevertheless, 2,400. She is ashamed of the thought, but it is there. And he has the same table, so he has the same thought. And he knows that she has it. &ldquo;It isn&rsquo;t about whether I trust him,&rdquo; she tells her daughter later. &ldquo;It&rsquo;s that the table hasn&rsquo;t changed. We shook hands next to it.&rdquo;</p>
<p>They really do keep to it in June. In July Donato has a leaking pipe and needs money, and he pays the 300. Rosa sees it immediately. In August they are both back at the top, and both back at 1,700.</p>
<p>In winter it is Donato who has the idea. &ldquo;We have to change the numbers,&rdquo; he says, &ldquo;not ourselves.&rdquo; They talk to the portal and register the two houses as one, ten rooms, &ldquo;Rosa and Donato, a lane in Matera&rdquo;. They pay for the place at the top together, 150 each. Now neither can take guests away from the other with an advertisement any more, because there is no longer one without the other. In the new table there is only one box in which one of them would want to be.</p>
<h3>Tables with very many boxes</h3>
{deep('the analysis', '<p>A normal form game is G = (N, (S<sub>i</sub>), (u<sub>i</sub>)): players, strategy sets and payoff functions. The table has ∏|S<sub>i</sub>| cells: three players with 2, 3 and 4 strategies give 24 strategy profiles, each with three payoffs. A profile is stable when no player gains by a unilateral deviation.</p>')}
{deep('the research view', '<p>Generative adversarial networks are a two player game between a generator and a discriminator, and multi agent reinforcement learning trains many agents whose payoffs depend on each other. Nash (1950) proved that every finite game has an equilibrium in mixed strategies, but finding one is computationally hard in general (the PPAD class).</p>')}
<p>With three players the table already becomes a cube, and with ten nobody can draw it any more. The idea remains the same. Some of today&rsquo;s picture generators are built from such a game. One network paints, the other says &ldquo;real&rdquo; or &ldquo;fake&rdquo;, and each becomes better because the other becomes better. That works only as long as neither runs away from the other, and finding the point at which both are satisfied is often really hard, even for big computers.</p>
{note('Payoff pairs are written (row player, column player). Swapping them is the most common slip in exam tables.', 'warn')}
<h3>Playing the same game again tomorrow</h3>
<p>One thing is different in life from the table. The two suspects never see each other again. Rosa and Donato see each other every day. If one of them breaks the agreement in July, the other one knows in August and can answer. So the future is a kind of policeman that costs nothing. Many things that ought to fail according to the table work very well between neighbours, colleagues and regular customers, because everybody wants to be able to look the others in the face tomorrow.</p>
<p>It only works if there really is a tomorrow, if one sees what the other one has done, and if one is patient enough to care. In a holiday resort where the guests come only once, the food is therefore often worse than in the village pub. And Donato&rsquo;s leaking pipe shows the limit: that July was more important to him than all the Augusts. Games that are repeated are a big subject of their own. For now it is enough to remember that a table always shows only a single evening.</p>
<h3>A wrong belief: if everybody did what is best for themselves, it would be best for all</h3>
<p>It is a comforting thought, and in a market with many buyers and sellers there is something to it. But the two suspects, the standing concert audience and the two guest houses show that it is not a law. Each does their best, and together they arrive at something that nobody wanted. If somebody then says &ldquo;People are just selfish&rdquo;, they have not looked closely. Rosa and Donato are friends. It was the table. Whoever wants another result should change the numbers in it, as the two did, instead of preaching to the players.</p>
<h3>What you should take with you</h3>
<p>A game exists as soon as my result depends on what others do as well. Static means that nobody has seen what the others have done. One writes a game down with three things: the players, their possibilities, and what each one gets out of every combination. With two players this becomes a table with two numbers in each box, first the row, then the column. The best response is what I would do if I knew the others&rsquo; choices, and one finds it by covering up. A box in which nobody can gain anything alone holds together by itself, even if it is not a good one.</p>
<p>Something for today: look for a situation in which everybody does the same annoying thing, talking louder in a restaurant, arriving earlier and earlier for a queue. Draw the table for two people with your own numbers and check with your hand which box holds together by itself.</p>
''', kw=['normal form', 'best response', 'coordination game', 'GAN', 'multi-agent RL'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A game is static when', ['All players act at the same clock time', 'No player sees another\'s actual choice before choosing', 'Payoffs do not change', 'There are two players'], 1,
       'Observation, not time.', 'Static is about what is observed, not about when actions happen.')
K.quiz('e', 'In a bimatrix cell (a, b), a is', ['The column player\'s payoff', 'The row player\'s payoff', 'The total', 'A probability'], 1,
       'Row first.', 'The first number belongs to the row player.')
K.quiz('e', 'The three parts of a normal form game are', ['Players, strategies, payoffs', 'Actions, outcomes, probabilities', 'States, rewards, policies', 'Players, trees, chance'], 0,
       '⟨N, S, v⟩.', 'A set of players, a strategy set for each, and a payoff function for each.')
K.quiz('e', 'Chess is', ['Static', 'Dynamic', 'Zero player', 'Infinite'], 1,
       'You see every move.', 'Each player observes earlier moves before choosing.')
K.quiz('m', 'Common knowledge of E means', ['Everyone knows E', 'Everyone knows E, knows that everyone knows E, and so on forever', 'E is written down', 'At least one player knows E'], 1,
       'An infinite chain.', 'Everyone knowing E is only mutual knowledge.')
K.quiz('m', 'In the Prisoner\'s Dilemma, player 1\'s best response to M is', ['M', 'C', 'Both', 'Neither'], 1,
       '−1 against −2.', 'Confessing gives −1, staying mum −2.')
K.quiz('m', 'A Cournot game where quantities can be any number in [0, ∞) is', ['Finite', 'Infinite', 'Zero sum', 'Dynamic'], 1,
       'Count the strategies.', 'An infinite strategy set makes the game infinite, even with two players.')
K.quiz('m', 's₋ᵢ denotes', ['Player i\'s strategy', 'The profile with player i\'s entry removed', 'The negative of sᵢ', 'A mixed strategy'], 1,
       'Minus i.', 'It lists every other player\'s choice.')
K.quiz('h', 'Why is (M, M) in the Prisoner\'s Dilemma not self enforcing?', ['It is not Pareto optimal', 'Each player gains by confessing alone', 'It needs mixed strategies', 'It is the worst outcome'], 1,
       'Unilateral deviation.', 'From (M, M) each player can move to C and get −1 instead of −2.')
K.quiz('h', 'Which of these is NOT part of complete information in lecture 5?', ['All actions', 'All outcomes', 'Everyone\'s preferences', 'What each player will actually choose'], 3,
       'Knowing the game, not the play.', 'Complete information is about the structure of the game. Choices are what the analysis predicts.')
K.quiz('x', 'How many pure strategy profiles does a game with 3 players having 2, 3 and 4 strategies have?', ['9', '12', '24', '81'], 2,
       'Multiply.', '2 × 3 × 4 = 24.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Prisoner\'s Dilemma: what is v₁(C, M)?', '-1', 'Player 1 confesses, player 2 stays mum.',
       ['The confessor gets 1 year.', 'Each year counts −1.', eq('v₁(C, M) = −1')], check=-1)
K.calc('e', 'How many profiles does the Prisoner\'s Dilemma have?', '4', 'Two strategies each.',
       ['Player 1: 2 strategies.', 'Player 2: 2 strategies.', eq('2 × 2 = 4')], check=4)
K.calc('e', 'Three players each choose 0 or 1. How many profiles?', '8', 'Multiply.',
       ['Each player has 2 choices.', 'By the counting principle, multiply.', eq('2³ = 8')], check=8)
K.calc('m', 'Prisoner\'s Dilemma: by how much does player 1 gain by deviating from (M, M) to (C, M)?', '1', 'Compare −2 and −1.',
       ['At (M, M) player 1 gets −2.', 'At (C, M) player 1 gets −1.', eq('gain = −1 − (−2) = 1')], check=1)
K.calc('m', 'Prisoner\'s Dilemma: what is the total payoff at (C, C) and at (M, M)? Give the difference (M, M) minus (C, C).', '4', 'Add both players.',
       ['(C, C): −4 + −4 = −8.', '(M, M): −2 + −2 = −4.', eq('−4 − (−8) = 4')], check=4)
K.calc('m', 'A game has 4 players with 3 strategies each. How many profiles?', '81', 'Power.',
       ['Each player has 3 strategies.', 'Profiles = 3 × 3 × 3 × 3.', eq('3⁴ = 81')], check=81)
K.calc('m', 'In a 3 × 3 bimatrix, how many cells must player 1 compare to find all her best responses?', '9', 'One column at a time.',
       ['For each of 3 columns, compare 3 entries.', '3 columns × 3 rows.', eq('9 entries')], check=9)
K.calc('h', 'In a 2 player game with m and k strategies, how many unilateral deviations must be checked to test one profile?', '5', 'Take m = 3, k = 4.',
       ['Player 1 can switch to any of m − 1 other rows.', 'Player 2 can switch to any of k − 1 other columns.', eq('(3 − 1) + (4 − 1) = 5')], check=5)
K.calc('h', 'Prisoner\'s Dilemma: how many of the 4 profiles have at least one profitable unilateral deviation?', '3', 'Check each cell.',
       ['(M, M): both gain by confessing.', '(M, C): player 1 gains by confessing. (C, M): player 2 gains.', '(C, C): moving to M gives −5 &lt; −4, nobody gains.', eq('3 profiles')], check=3)
K.calc('h', 'With 5 players each choosing 0 or 1, how many profiles have exactly 2 contributors?', '10', 'Choose 2 of 5.',
       ['A profile with exactly 2 ones picks which 2 players contribute.', 'C(5, 2) = 5 × 4 ÷ 2.', eq('= 10')], check=10)
K.calc('x', 'A normal form game has n players with 2 strategies each. How many numbers must the full payoff table store?', '384', 'Take n = 6.',
       ['Profiles: 2⁶ = 64.', 'Each profile stores one payoff per player: 6.', eq('64 × 6 = 384')], check=384)

# ---------------------------------------------------------------- assignments
K.assign('br', 'e', 'Best responses in a bimatrix',
         '<p>Write <code>best_rows(table, col)</code>. table is a list of rows, each a list of [a, b] cells. Return the sorted list of row indices that are best responses of the row player to column col.</p>',
         '''
def best_rows(table, col):
    # your code here
    pass
''', [("best_rows([[[-2, -2], [-5, -1]], [[-1, -5], [-4, -4]]], 0)", [1]), ("best_rows([[[1, 1], [0, 0]], [[1, 1], [2, 1]]], 0)", [0, 1]),
      ("best_rows([[[4, 3], [5, 1]], [[2, 1], [8, 4]], [[3, 0], [9, 6]]], 1)", [2])],
         '''
def best_rows(table, col):
    vals = [row[col][0] for row in table]
    top = max(vals)
    return [i for i, x in enumerate(vals) if x == top]
''', 'Collect the row player\'s payoffs in that column, then keep every row equal to the maximum.', '<p>The second test has a tie. A best response is a set, as arg max was in chapter 1.3.</p>')
K.assign('stable', 'm', 'Find the self enforcing cells',
         '<p>Write <code>stable_cells(table)</code> for a bimatrix (list of rows of [a, b]). Return the sorted list of [row, col] where no player gains by a unilateral deviation.</p>',
         '''
def stable_cells(table):
    # your code here
    pass
''', [("stable_cells([[[-2, -2], [-5, -1]], [[-1, -5], [-4, -4]]])", [[1, 1]]), ("stable_cells([[[4, 4], [0, 3]], [[3, 0], [3, 3]]])", [[0, 0], [1, 1]]),
      ("stable_cells([[[1, -1], [-1, 1]], [[-1, 1], [1, -1]]])", [])],
         '''
def stable_cells(table):
    out = []
    R, C = len(table), len(table[0])
    for r in range(R):
        for c in range(C):
            a, b = table[r][c]
            if all(table[r2][c][0] <= a for r2 in range(R)) and all(table[r][c2][1] <= b for c2 in range(C)):
                out.append([r, c])
    return out
''', 'A cell is stable when its first number is the largest in its column and its second number is the largest in its row.',
         '<p>These are the pure Nash equilibria that later chapters will name. Stag Hunt has two, Matching Pennies has none.</p>')

K.must('Two axes', 'Complete vs incomplete information. Static (no one sees others\' choices) vs dynamic. Static is about observation, not clock time.')
K.must('Common knowledge', 'Everyone knows, everyone knows everyone knows, forever. Complete info: actions, outcomes, map, preferences are common knowledge.')
K.must('Normal form', '⟨N, Sᵢ, vᵢ⟩ with vᵢ on full profiles. Finite if all Sᵢ finite. Bimatrix cell = (row payoff, column payoff).')
K.must('Prisoner\'s Dilemma', '(M,M) = (−2,−2), (M,C) = (−5,−1), (C,M) = (−1,−5), (C,C) = (−4,−4). C is the best reply to both.')
K.must('Best response', 'BRᵢ(s₋ᵢ) maximizes vᵢ(·, s₋ᵢ). A profile with no profitable unilateral deviation is self enforcing.')

T = K.topic(
    slug='normal-form-games', topic='normal-form-games', step=(4, 'Games between rational agents', 'aai-games', 'Model interactions between several rational agents: normal form games, Cournot, Bertrand, public goods, solution concepts and Pareto optimality.', 'College and masters'),
    title='Static games and the normal form', short='Normal form', badge='4.1', minutes=40,
    lead='Move from one decision maker to several: what static and complete information really mean, how to write a game as players, strategies and payoffs, and how to read best responses off a table.',
    desc='The two axes of multi agent interaction, static against dynamic, complete information and common knowledge with the class boycott example, the normal form ⟨N, S, v⟩, profiles and s₋ᵢ, finite and infinite games, the bimatrix convention, the Prisoner\'s Dilemma, best responses and unilateral deviation, and practice problem D.',
    summary='Static games of complete information, common knowledge, the normal form, the Prisoner\'s Dilemma and best responses.',
    keywords=['game theory', 'normal form', 'static game', 'common knowledge', "Prisoner's Dilemma", 'best response', 'bimatrix'],
    recap='<p>A static game lists players, their strategies and a payoff for every profile. Static means choices are unseen, and complete information means the whole game is common knowledge. In the Prisoner\'s Dilemma confessing is the best reply to anything.</p>')
