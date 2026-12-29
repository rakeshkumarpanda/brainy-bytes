# Chapter 8.1: situation calculus and deductive planning. The uploaded slides and transcripts do not cover planning,
# so this chapter follows Russell and Norvig, AIMA 3rd ed. section 10.4.2, McCarthy and Hayes (1969), Green (1969)
# and Reiter (1991). The robot and gold world is our own small example, and every plan in it was checked by running
# the code of this chapter.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('ssa', r'''
# Successor state axioms for a robot, two rooms A and B, and a bar of gold.
# A state holds the fluents: where the robot is, where the gold is, and whether the robot holds it.
def possible(action, s):
    if action == "Grab":
        return s["gold"] == s["robot"] and not s["holding"]
    if action == "Release":
        return s["holding"]
    return action in ["Go(A)", "Go(B)"]

def result(action, s):
    # At(Robot, x, Result(a, s)) <=> a = Go(x) or (At(Robot, x, s) and a is not a Go action)
    robot = action[3] if action.startswith("Go") else s["robot"]
    # At(Gold, x, Result(a, s)) <=> (Holding(Gold, s) and a = Go(x)) or (At(Gold, x, s) and not (Holding(Gold, s) and a is a Go action))
    gold = robot if s["holding"] and action.startswith("Go") else s["gold"]
    # Holding(Gold, Result(a, s)) <=> a = Grab or (Holding(Gold, s) and a != Release)
    holding = action == "Grab" or (s["holding"] and action != "Release")
    return {"robot": robot, "gold": gold, "holding": holding}

s = {"robot": "A", "gold": "B", "holding": False}
print("S0", s)
plan = ["Go(B)", "Grab", "Go(A)", "Release"]
for i in range(len(plan)):
    if not possible(plan[i], s):
        print("not possible:", plan[i])
        break
    s = result(plan[i], s)
    print("S" + str(i + 1), s, " after", plan[i])
''')

K.code('green', r'''
# Planning as finding a situation term: search the terms Result(a, s) breadth first until the goal holds.
def possible(action, s):
    robot, gold, holding = s
    if action == "Grab":
        return gold == robot and not holding
    if action == "Release":
        return holding
    return True

def result(action, s):
    robot, gold, holding = s
    if action.startswith("Go"):
        robot = action[3]
        if holding:
            gold = robot
    if action == "Grab":
        holding = True
    if action == "Release":
        holding = False
    return (robot, gold, holding)

start = ("A", "B", False)            # robot in A, gold in B, not holding
queue = [(start, "S0")]
seen = [start]
while queue:
    s, term = queue.pop(0)
    if s[1] == "A" and not s[2]:     # goal: gold lies in room A
        print("answer: s =", term)
        break
    for a in ["Go(A)", "Go(B)", "Grab", "Release"]:
        if possible(a, s):
            t = result(a, s)
            if t not in seen:
                seen.append(t)
                queue.append((t, "Result(" + a + ", " + term + ")"))
''')

K.lesson('plan', 'What planning is', f'''
<h3>The suitcase before the journey</h3>
<p>You want to be at the sea tomorrow with a packed suitcase. The suitcase is on top of the wardrobe, the swimming things are in the washing machine, the train leaves at nine. Nobody hands you a list. You make one yourself: first hang up the washing, then get the chair, then the suitcase. You think in your head about what will be after each step, without lifting a finger.</p>
<p>This is called planning. You know where you are, you know where you want to be, and you look for actions that lead from the one to the other.</p>
{src('Russell and Norvig, AIMA 3rd ed., chapter 10 and 4th ed., chapter 11. The uploaded slides do not cover planning, so this step follows the textbook and the papers it cites.')}
<p>Now you will say: we already had that. Search, step 2. Yes, and planning is search. But there somebody had to write for each new task which state follows from which, and how one estimates the distance. For the water jugs one piece of program, for Romania another. Now somebody only writes down what the actions do. &ldquo;If you hang up the washing, it will be dry.&rdquo; The rest is done by one and the same planner, whether it is about suitcases or satellites.</p>
{wwh('Planning is finding a sequence of actions that takes an agent from a starting state to a state where its goals hold. Classical planning assumes the world is fully observable, deterministic, static and known.',
     'A search agent (step 2) needs a hand written successor function and a heuristic for each new problem. A planning agent reads a general description of its actions in logic, so the same planner works in every domain, and it can use the structure of the description (which facts an action changes) to search much faster.',
     'Describe states with logical facts, and actions with what they need (preconditions) and what they change (effects). Then search for a plan, either by logical deduction (this chapter), by searching through states with STRIPS actions (chapter 8.2), or by refining a partial plan (chapter 8.3).')}
<p>Four things are taken for granted in this chapter, and one should say them aloud once. The planner knows everything that matters. Its actions always do what they are supposed to. Nobody else changes the world in the meantime. And it knows all the actions there are. With the suitcase none of this is quite true, for the washing machine may still be running, and your sister may already have taken the chair. This is called classical planning, and it is a clean exercise room in which one learns the moves before one goes out into the wind.</p>
{table(['Planning language', 'States', 'Actions', 'Main use'], [
    ['Situation calculus (McCarthy, 1963)', 'situations: terms such as Result(Go(B), S0)', 'axioms in first order logic', 'Deductive planning, theory of action'],
    ['STRIPS (Fikes and Nilsson, 1971)', 'sets of ground facts', 'precondition, add list, delete list', 'Fast state space planners'],
    ['PDDL (1998)', 'like STRIPS, with types and more', 'action schemas with parameters', 'The standard language of planning competitions']])}
<p>These are three languages in which one can say what an action does. This chapter takes the oldest, from 1963. It is the most careful and the slowest. The next one, STRIPS, is the most practical. The third is what people use today. Whoever has understood the first knows what the other two left out, and why.</p>
''', kw=['planning', 'classical planning', 'plan', 'planning language', 'PDDL'])

K.lesson('sitcalc', 'Situation calculus', f'''
<h3>The photo album</h3>
<p>The logic from the last chapters has a peculiarity: it does not know any time. &ldquo;The suitcase is on the wardrobe&rdquo; is true or false. But the suitcase will be on the bed in a moment. Then the same sentence would be true and false, and with a contradiction in the pot everything follows, even nonsense.</p>
<p>Think of a photo album. On the first photo the suitcase is on the wardrobe. On the second it is on the bed. There is no contradiction in this, because each sentence belongs to one photo. &ldquo;On photo 1 the suitcase is on the wardrobe.&rdquo;</p>
{src('McCarthy and Hayes, 1969, and AIMA 3rd ed., section 10.4.2.')}
{wwh('Situation calculus is a way to describe change in first order logic. A <b>situation</b> is a snapshot of the world after a sequence of actions. The function Result(a, s) names the situation after doing action a in situation s.',
     'Plain first order logic has no notion of time: a fact is just true or false. To plan, we must say what is true before and after each action, and reason about sequences of actions.',
     'Add one extra argument, the situation, to every relation that can change. At(Robot, A, S0) says the robot is in room A at the start. Write axioms that say when an action is possible and how it changes these relations.')}
<p>That is the whole idea of situation calculus. Everything that can change gets one more place in the sentence, namely for the photo. Such a photo is called a situation. And the new photo gets its name from what one did: <code>Result(Go(B), S0)</code>, &ldquo;the photo that comes out when, starting from S0, one goes into room B&rdquo;. If one does something else after that, the name simply gets longer. So the name of a photo tells the whole story of how one got there.</p>
{table(['Part', 'Meaning', 'Example'], [
    ['Initial situation S0', 'the start', 'At(Robot, A, S0), At(Gold, B, S0)'],
    ['Result(a, s)', 'the situation after action a in s', 'S1 = Result(Go(B), S0)'],
    ['Fluent', 'a relation or function whose value changes, with the situation as last argument', 'Holding(Gold, s)'],
    ['Atemporal (eternal) predicate', 'true or false in every situation', 'Gold(G1), Adjacent(A, B)'],
    ['Possibility axiom', 'when an action can be done', 'Poss(Grab, s) ⇔ ∃x At(Gold, x, s) ∧ At(Robot, x, s) ∧ ¬Holding(Gold, s)'],
    ['Effect axiom', 'what an action changes', 'Poss(Grab, s) ⇒ Holding(Gold, Result(Grab, s))']])}
<p>The most important new word in the table is fluent, from &ldquo;flowing&rdquo;. That is a fact that can change, such as where the robot is. The opposite is something that is the same on every photo, such as that a room is next to another. This does not need a place for the photo.</p>
<p>And one more small sentence is hidden in all this that nobody notices until it is missing: that different actions really are different. If one does not tell logic that <code>Grab</code> and <code>Release</code> are two different things, it will say: &ldquo;Perhaps they&rsquo;re the same.&rdquo; These are called unique action axioms. It is the same story as with Richard&rsquo;s two brothers in chapter 7.3.</p>
<p>And with every action there are two things to say. When is it possible at all: you can only grab the gold if you are standing next to it. And what does it do: after grabbing you are holding it.</p>
{viz('sitcalc')}
<p>In the animation a robot walks between two rooms. You write the actions into the field, and with each step a new photo is added. Take the second tip as well. There the robot wants to grab the gold although it is standing in the other room. The plan breaks off at this place, because the condition is not fulfilled. An honest planner says &ldquo;it doesn&rsquo;t work from here on&rdquo; and does not just pretend.</p>
''', kw=['situation calculus', 'situation', 'Result', 'fluent', 'possibility axiom', 'effect axiom', 'McCarthy'])

K.lesson('frame', 'The frame problem and successor state axioms', f'''
<h3>What nobody has said</h3>
<p>You ask a friend to go to the baker&rsquo;s. He comes back and says: &ldquo;I&rsquo;ve got the rolls.&rdquo; You do not ask whether the house is still standing. You do not ask whether your sister is still called Laura. It is clear to both of you that going to the baker&rsquo;s does not change that.</p>
<p>It is not clear to logic. If you tell it &ldquo;after Go(B) the robot is in room B&rdquo;, it knows exactly that. And if you then ask whether the gold is still in room B, it says: &ldquo;I don&rsquo;t know. Nobody said anything about it.&rdquo;</p>
{src('McCarthy and Hayes, 1969 (the frame problem), and Reiter, 1991 (successor state axioms).')}
<p>This is called the frame problem. The name comes from cartoon films: the frame is the background in front of which something moves, and which stays the same from picture to picture. It sounds like hair-splitting. But it occupied some of the cleverest people in the field for more than twenty years.</p>
{table(['Version of the problem', 'What goes wrong'], [
    ['Representational frame problem', 'Writing a frame axiom such as At(Gold, x, s) ∧ ¬Holding(Gold, s) ⇒ At(Gold, x, Result(Go(y), s)) for every pair of action and fluent: A × F axioms'],
    ['Inferential frame problem', 'Carrying every unchanged fact forward one action at a time costs time for every fact at every step'],
    ['Qualification problem', 'Listing every condition for an action to succeed is endless: the robot can grab the gold unless it is glued down, too heavy, ...'],
    ['Ramification problem', 'Indirect effects: when the robot moves while holding the gold, the gold moves too']])}
<p>There are really several problems. The first is writing. For every action and every fact one would have to say: &ldquo;and this does not change through it.&rdquo; With 20 actions and 50 facts that is up to a thousand sentences about nothing happening. The second is calculating, because one has to carry each of these sentences along from photo to photo.</p>
<p>The third is nice. &ldquo;If you turn the key, the engine starts.&rdquo; Unless the battery is empty. Or there is a potato in the exhaust. Or somebody has stolen the engine. One will never have finished listing what could prevent it. And the fourth is what happens as well: if you carry the suitcase to the station, the toothbrush is at the station too, although nobody touched it.</p>
<h3>The way out</h3>
<p>The solution is so simple that one is annoyed at not having thought of it. One does not ask for each action what it changes and leaves. One asks for each fact: when is it true afterwards?</p>
{fxs(fx('Successor state axiom (one per fluent F)', 'Poss(a, s) ⇒ [F(Result(a, s)) ⇔ (a made F true) ∨ (F(s) ∧ a did not make F false)]', 'A fluent is true after an action if the action made it true, or if it was already true and the action did not make it false.', key=True))}
<p>In words: it is true afterwards if the action made it true. Or if it was true before and the action did not make it false. There is no third way. This is called a successor state axiom, and one needs exactly one for each fact. No longer a thousand, only fifty.</p>
{steps('The successor state axioms of the robot world', [
    'Holding(Gold, Result(a, s)) ⇔ a = Grab ∨ (Holding(Gold, s) ∧ a ≠ Release).',
    'At(Robot, x, Result(a, s)) ⇔ a = Go(x) ∨ (At(Robot, x, s) ∧ ¬∃y a = Go(y)).',
    'At(Gold, x, Result(a, s)) ⇔ (Holding(Gold, s) ∧ a = Go(x)) ∨ (At(Gold, x, s) ∧ ¬(Holding(Gold, s) ∧ ∃y a = Go(y))). This also handles the ramification: the held gold moves with the robot.',
    'Unique action axioms say different action names are different: Grab ≠ Release, Go(x) ≠ Grab, and Go(x) = Go(y) only if x = y.',
    eq('F successor state axioms replace A × F frame axioms')])}
<p>Read the first line aloud. &ldquo;I&rsquo;m holding the gold afterwards if I have just grabbed it, or if I was holding it before and have not let go.&rdquo; You would say that to a child too. In the third line the toothbrush is hidden: if I am holding the gold and walk to x, then it is at x as well.</p>
{code('ssa')}
<p>In the program each of the three sentences is one line. <code>holding = action == "Grab" or (s["holding"] and action != "Release")</code> is the first one, word for word. Follow the output. In S1 the robot is in B, the gold has stayed where it was. In S2 it is holding it. In S3 both are in A. In S4 it has let go, and the gold stays in A. Nobody has said that explicitly. It follows from &ldquo;it was there, and nobody has moved it&rdquo;.</p>
''', kw=['frame problem', 'frame axiom', 'successor state axiom', 'Reiter', 'qualification problem', 'ramification problem', 'unique action axioms'])

K.lesson('deductive', 'Deductive planning: a plan is a proof', f'''
<h3>A plan that is a proof</h3>
<p>Now comes a beautiful idea from the year 1969, by Cordell Green. If one can describe everything in logic, one does not need a planner at all. One simply asks a proof machine: &ldquo;Is there a photo on which the gold is lying in room A?&rdquo; If it can prove it, it has to name such a photo. And the name of a photo is, as we know, the story of how one gets there.</p>
{src('Green, 1969, "Application of theorem proving to problem solving".')}
{wwh('In deductive planning the goal is a query to a theorem prover: is there a situation s in which the goal holds? A constructive proof must name such an s, and that name is the plan.',
     'It uses one general reasoner for everything: the same prover answers questions and makes plans. Every plan comes with a proof that it works.',
     'Ask ∃s At(Gold, A, s) ∧ ¬Holding(Gold, s). A resolution prover with answer extraction (it keeps track of what the variable s was bound to) returns s = Result(Release, Result(Go(A), Result(Grab, Result(Go(B), S0)))). Read the term from the inside out to get the plan: Go(B), Grab, Go(A), Release.')}
{code('green')}
<p>Look at the answer in the output and read it from the inside to the outside. <code>S0</code>, the beginning. <code>Go(B)</code> around it. <code>Grab</code> around that. <code>Go(A)</code>. <code>Release</code>. The name of the photo is the plan. One has asked a question and got a set of instructions.</p>
<p>Compare this with somebody who asks for directions. &ldquo;Is there a way from here to the station?&rdquo; &ldquo;Yes&rdquo; would be a correct answer, but you would be annoyed. You want to hear the way itself. Logicians distinguish between proofs that only show that there is something, and those that show it to you. For planning only the second kind is of any use, and Green&rsquo;s machine was built in such a way that it writes the answer down along the way.</p>
{note('The search above is not a resolution prover. It looks through the same situation terms breadth first, which is what a fair prover ends up doing for this small problem, and it finds the same answer term.', 'tip')}
{table(['Strength of deductive planning', 'Weakness'], [
    ['Very expressive: quantifiers, functions, partial knowledge', 'General theorem provers are slow and have no planning heuristics'],
    ['A proof that the plan works', 'No guarantee of a short plan'],
    ['Clear meaning (semantics)', 'The frame problem must be handled with care, and the search space of proofs is huge']])}
<p>As beautiful as it is, it did not catch on. A proof machine does not know that one wants to get anywhere. It tries out everything that can be proved, including that one can walk to and fro between the rooms a hundred times. In addition, it is satisfied with the first proof, even if the plan makes a detour through all the rooms.</p>
<p>So in 1971 Richard Fikes and Nils Nilsson went a different way. They kept the best part, the condition and the effect of an action. They threw out the rest of the logic. That is the next chapter.</p>
''', kw=['deductive planning', 'Green', 'answer extraction', 'constructive proof', 'theorem proving'])

K.lesson('maths', 'The maths: counting axioms and situations', f'''
<h3>Counting what one saves</h3>
{fxs(
    fx('Frame axioms needed', 'A × F', 'One for each action and fluent pair that the action does not change. 20 actions and 50 fluents: up to 1,000.', key=True),
    fx('Successor state axioms needed', 'F', 'One per fluent, however many actions there are. 50 fluents: 50 axioms.', key=True),
    fx('Situations up to depth d', '1 + b + b² + ... + b<sup>d</sup>', 'b actions possible in each situation. Situations are terms, so two different action sequences are always two different situations, even when the world looks the same.'))}
<p>A times F against F. That is the difference between a phone book and a page. And if a new action is added, one does not have to write 50 sentences about what it does not do. One only looks at the few facts that it touches.</p>
<p>The third box shows why the album gets so thick. The names of the photos keep all the stories apart. Whoever goes to B and back again is standing where they were before, but the photo has a different name.</p>
{steps('Worked example: 4 actions, depth 3', [
    'Depth 0: 1 situation (S0).',
    'Depth 1: 4. Depth 2: 16. Depth 3: 64.',
    '1 + 4 + 16 + 64 = 85.',
    eq('85 situation terms, but only 6 different world states in the robot world')])}
<p>85 photos, but only six different states. A proof machine that looks at the names searches among 85. A search that looks at the states, as in chapter 1.2, notices that it has been there before, and looks at six. The deeper, the bigger the difference.</p>
{steps('Worked example: is Release possible in S2 = Result(Grab, Result(Go(B), S0))?', [
    'Poss(Release, s) ⇔ Holding(Gold, s).',
    'Holding(Gold, Result(Grab, S1)) ⇔ Grab = Grab ∨ ... which is true.',
    'So Holding(Gold, S2) holds.',
    eq('Release is possible in S2')])}
<p>And here a small proof is carried out by hand. May one let go in S2? One may if one is holding something. One is holding something if one has just grabbed. In S2 one has just grabbed. So yes. Every question of the kind &ldquo;does this plan work?&rdquo; can be settled in this way, backwards, one photo after another.</p>
''', kw=['frame axioms count', 'successor state axioms count', 'situation terms', 'worked example'])

K.lesson('compare', 'Situation calculus against other ways to describe actions', f'''
<h3>Three ways of telling a story</h3>
{versus('Representing actions', ['', 'Situation calculus', 'STRIPS and PDDL', 'Event calculus'], [
    ['Logic', 'Full first order', 'Ground facts, no quantifiers in states', 'First order, time points'],
    ['Frame problem', 'Solved by successor state axioms', 'Solved by the STRIPS assumption: facts not in the delete list stay', 'Solved by circumscription over events'],
    ['Actions at the same time', 'Hard', 'No (sequential plans)', 'Yes, events happen at time points'],
    ['Planner speed', 'Slow (theorem proving)', 'Fast (heuristic search)', 'Slow'],
    ['Used for', 'Theory, GOLOG robot programs, reasoning about what is known', 'Practical planners, competitions', 'Narratives, commonsense reasoning']],
    'situation calculus gives the clearest meaning to actions and change. STRIPS keeps the useful part, preconditions and effects, and gives up expressiveness for speed.')}
<p>Imagine three people telling you about the same day. The first tells it with photos, in order: first this, then that. The second only tells you what has changed, and assumes that you will think of the rest yourself. The third has a clock: &ldquo;From three to five the washing machine was running, and at four the bell rang.&rdquo; For things that happen at the same time, you need the third.</p>
{scene('Shakey the robot', '<p>Shakey (SRI, 1966 to 1972) was the first mobile robot that reasoned about its own actions. Its first planner, QA3, used Green\'s deductive planning. It was too slow, so the team built STRIPS, and also the A* search algorithm (Hart, Nilsson and Raphael, 1968) to plan its routes.</p>')}
<p>That is where all this comes from. In the 1960s a tall wobbly thing on wheels rolled through corridors in California, with a camera on its head, and pushed boxes. It thought for a long time. Between two movements one could drink a cup of coffee. But it was the first machine that considered beforehand what it was going to do. The A* from chapter 3.1 was invented for the very same robot.</p>
''', kw=['comparison', 'event calculus', 'GOLOG', 'Shakey', 'STRIPS assumption'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the photo to the research</h3>
{ladder(
    '<p>Keep a diary of the world: what is true at the start, and after each action. A rule for each fact says how one action changes it, and everything else stays as it was.</p>',
    '<p>Situations S0, Result(a, s). Fluents take a situation argument. Possibility and effect axioms. The frame problem and Reiter\'s successor state axioms. Green\'s deductive planning extracts a plan from a proof of ∃s Goal(s).</p>',
    '<p>Reiter\'s basic action theories make regression possible: to check if a goal holds after a plan, rewrite it step by step into a question about S0 only. GOLOG (1997) builds a programming language on top of situation calculus, and knowledge fluents describe what the agent knows after sensing.</p>',
    '<p>Research continues on epistemic planning (planning about other agents\' knowledge), verification of GOLOG agent programs, and on mixing logic based action theories with probabilistic and learned models.</p>')}
<h3>A second example: the film shoot in Poprad</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small film is being shot in Poprad, and Zuzana has the job that nobody in the cinema ever notices: continuity. She has to see to it that everything fits together. If somebody has a full glass in their hand in one scene, it must not be empty in the next unless they have drunk something. Films are shot in small pieces and out of order, so she takes a photo after each piece.</p>
<p>In the first week she writes under each photo everything that is on it. Glass full. Curtain half open. Jacket on the chair. Lamp on. Newspaper on the table, page 3. Clock ten past four. After two days her fingers hurt, and Matej, the assistant, asks: &ldquo;Why do you write down that the lamp is on? It was on before as well.&rdquo; &ldquo;Because somebody will ask,&rdquo; says Zuzana. &ldquo;And if it isn&rsquo;t there, then I don&rsquo;t know whether I forgot it or whether it was off.&rdquo;</p>
<p>He thinks about it. &ldquo;And if you agree with yourself that everything stays as it was if nothing is there?&rdquo; &ldquo;Then I have to be able to rely on somebody having written down every change.&rdquo; So they do it the other way round. In front there is one list with all the things that matter: glass, curtain, jacket, lamp, newspaper, clock. And for each of them it says by what it can change. The glass: somebody drinks, somebody pours. The jacket: somebody puts it on, somebody takes it off, somebody moves the chair.</p>
<p>&ldquo;The chair?&rdquo; asks Matej. &ldquo;If the jacket&rsquo;s hanging on the chair and somebody moves the chair, the jacket is somewhere else,&rdquo; says Zuzana. &ldquo;Nobody touched it.&rdquo; She has seen this go wrong three times in her life.</p>
<p>Now after each take there is only one line: &ldquo;He drinks. She moves the chair.&rdquo; In the evening the director comes. &ldquo;In scene 14, is the jacket on the left or on the right?&rdquo; There is no photo of scene 14, it will not be shot until tomorrow. Zuzana goes through the lines from the front: on the chair at the start. Scene 9, chair moved to the left. Scene 11, he puts it on. Scene 12, he takes it off and hangs it on the door. After that nothing about the jacket. &ldquo;On the door,&rdquo; she says.</p>
<p>The director looks at her. &ldquo;You wrote that down?&rdquo; &ldquo;No,&rdquo; says Zuzana. &ldquo;I wrote down that nobody has touched it since. That is, I wrote down nothing. That&rsquo;s why I know.&rdquo;</p>
<p>Two weeks later Matej finds the first mistake. In scene 22 the curtain is open and nobody has a line about it. They look for a long time. In the end it turns out that the wind did it, through a window that somebody had opened for the smoke. &ldquo;The wind isn&rsquo;t on your list,&rdquo; says Matej. Zuzana adds it, in pencil, next to the curtain. &ldquo;That&rsquo;s how it is with the list,&rdquo; she says. &ldquo;It&rsquo;s right until something comes along that nobody has thought of.&rdquo;</p>
<h3>A wrong belief: what nobody has mentioned has stayed the same</h3>
<p>For people that is true, and that is exactly why it is so hard to see that it is an assumption. Between two people it works because both know the world. A machine has to be told: &ldquo;What is not on the list of changes has not changed.&rdquo; And then somebody has to make sure that the list is complete. Many errors in programs are of precisely this kind. Somebody moved the chair and did not think of the jacket.</p>
''', kw=['regression', 'basic action theory', 'GOLOG', 'epistemic planning'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Planning means looking for actions that lead from here to the goal, and one describes only what the actions do. Situation calculus gives each moment its own name, made up of the actions that led there. The hard part is not what changes but what stays the same. The solution is one sentence for each fact: it is true afterwards if the action made it true, or if it was already true and the action did not destroy it. If one asks a proof machine for a moment at which the goal holds, its answer is the plan.</p>
{recap([
    'Classical planning finds action sequences in a fully observable, deterministic, static and known world.',
    'Situation calculus names situations with S0 and Result(a, s). Fluents take the situation as an extra argument. Possibility and effect axioms describe actions.',
    'The frame problem: effect axioms do not say what stays the same. Successor state axioms fix it with one axiom per fluent instead of A × F frame axioms.',
    'Deductive planning (Green, 1969) proves ∃s Goal(s). The binding of s, read from the inside out, is the plan.',
    'Theorem proving is slow for planning, which led to STRIPS.'],
    'chapter 8.2 describes actions with STRIPS and searches through states, and shows how sub goals can interact.')}
<p>Something for today: take three things in your kitchen, such as the kettle, the window and the bread. For each write down by which actions it can change, and also what moves along with it. Then let somebody do five things, only read out the actions to you, and say at the end how everything looks.</p>
{nbcard('situation-calculus', 'Run successor state axioms on a plan and find the plan term by search, then write the axioms, a plan checker and a planner yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In situation calculus, Result(a, s) is', ['a truth value', 'the situation after doing a in s', 'an action', 'a fluent'], 1,
       'A term.', 'It names a new situation.')
K.quiz('e', 'A fluent is', ['a fixed fact', 'a relation whose truth can change from one situation to the next', 'an action', 'a plan'], 1,
       'It flows with time.', 'It takes the situation as its last argument.')
K.quiz('e', 'Which axiom says when an action can be done?', ['effect axiom', 'possibility axiom', 'frame axiom', 'unique names axiom'], 1,
       'Poss(a, s).', 'Poss(a, s) ⇔ preconditions.')
K.quiz('e', 'The frame problem is about', ['drawing pictures', 'saying what does not change after an action', 'robots falling over', 'the size of the plan'], 1,
       'The unchanged background.', 'Effect axioms only say what changes.')
K.quiz('m', 'How many successor state axioms do 30 fluents and 10 actions need?', ['10', '30', '300', '40'], 1,
       'One per fluent.', 'Each axiom covers every action.')
K.quiz('m', 'Holding(Gold, Result(a, s)) ⇔ a = Grab ∨ (Holding(Gold, s) ∧ a ≠ Release). After Go(B) while holding the gold,', ['the robot drops it', 'the robot still holds it', 'it is unknown', 'Go(B) is impossible'], 1,
       'Second part.', 'Go(B) ≠ Release, so holding continues.')
K.quiz('m', 'In deductive planning, the plan comes from', ['a heuristic', 'the binding of s in a proof of ∃s Goal(s)', 'a truth table', 'random search'], 1,
       'Answer extraction.', 'Read the Result term from the inside out.')
K.quiz('m', 'The ramification problem is about', ['too many rules', 'indirect effects, such as held gold moving with the robot', 'missing preconditions', 'slow provers'], 1,
       'Side effects.', 'Effects that follow from other effects.')
K.quiz('h', 'Why were unique action axioms needed?', ['To make actions faster', 'Without them, the logic cannot rule out Grab = Release, and the successor state axioms break', 'To count actions', 'They are not needed'], 1,
       'Different names.', 'FOL does not assume different names mean different things.')
K.quiz('h', 'The qualification problem says', ['plans are too long', 'listing every condition under which an action succeeds is endless', 'fluents have no values', 'goals are unknown'], 1,
       'Endless conditions.', 'There is always one more thing that could stop the action.')
K.quiz('x', 'In the style of a Stanford CS221 exam: two different action sequences lead to the same world. In situation calculus they are', ['the same situation', 'different situations, since Result terms differ', 'not allowed', 'merged by the frame axioms'], 1,
       'Terms, not states.', 'Situations are histories, so search over situations repeats states.')
K.quiz('x', 'In the style of an MIT 6.034 exam: why did STRIPS replace deductive planning on Shakey?', ['Logic was wrong', 'General theorem proving was too slow and had no planning heuristics', 'Shakey had no sensors', 'STRIPS is more expressive'], 1,
       'Speed.', 'STRIPS searches states directly with a restricted language.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Frame axioms for 5 actions and 8 fluents (one per pair)?', '40', 'A × F.',
       ['5 actions.', '8 fluents.', eq('5 × 8 = 40')], check=40)
K.calc('e', 'Successor state axioms for the same domain?', '8', 'One per fluent.',
       ['8 fluents.', 'One axiom each.', eq('8')], check=8)
K.calc('e', 'How many Result(...) wrappers does the plan term for Go(B), Grab, Go(A), Release have?', '4', 'One per action.',
       ['Each action adds one Result.', '4 actions.', eq('4')], check=4)
K.calc('m', 'Situation terms up to depth 3 with 4 actions possible each time.', '85', '1 + 4 + 16 + 64.',
       ['Depth 0 to 3: 1, 4, 16, 64.', 'Add them.', eq('85')], check=85)
K.calc('m', 'Different world states in the robot world (robot in A or B, gold in A or B or held). Held gold is where the robot is.', '6', 'Robot 2 × gold 3.',
       ['Robot: 2 rooms.', 'Gold: in A, in B, or held.', eq('2 × 3 = 6 states')], check=6)
K.calc('m', 'With 20 actions and 50 fluents, how many times more frame axioms than successor state axioms?', '20', '1000 ⁄ 50.',
       ['Frame axioms: 20 × 50 = 1,000.', 'Successor state axioms: 50.', eq('1,000 ⁄ 50 = 20 times more')], check=20)
K.calc('h', 'Situation terms at exactly depth 6 with b = 3.', '729', '3⁶.',
       ['3² = 9, 3³ = 27.', '27 × 27.', eq('729')], check=729)
K.calc('h', 'Breadth first search in the green example keeps a list of seen states. At most how many states can it expand in the robot world?', '6', 'Count the distinct world states.',
       ['2 robot rooms times 3 gold places.', 'Each is expanded at most once.', eq('6')], check=6)
K.calc('h', 'Start: robot in A, gold in B. Plan Go(B), Grab, Go(B), Go(A), Release. How many of its actions change no fluent at all?', '1', 'Go(B) when already in B.',
       ['Go(B) moves the robot. Grab changes Holding.', 'The second Go(B) changes nothing: the robot is already in B. Go(A) and Release change fluents.', eq('1 action changes nothing')], check=1)
K.calc('x', 'In the style of a Stanford CS221 problem: a domain has 12 fluents. Each action changes on average 2 of them. Over a 10 action plan, how many fluent values are carried over unchanged by frame reasoning?', '100', '(12 − 2) per action.',
       ['Each action leaves 12 − 2 = 10 fluents as they were.', 'Over 10 actions.', eq('10 × 10 = 100 carried over values: the inferential frame problem')], check=100)

# ---------------------------------------------------------------- assignments
ROBOT = '''
# A state is a dictionary: "robot" is "A" or "B", "gold" is "A" or "B", "holding" is True or False.
ACTIONS = ["Go(A)", "Go(B)", "Grab", "Release"]
'''
K.assign('ssa', 'e', 'Successor state axioms',
         '<p>Write <code>result(action, s)</code> that returns the new state after the action, using the successor state axioms of this chapter. The robot moves with Go(x). If it holds the gold, the gold moves too. Grab makes holding true, Release makes it false. Assume the action is possible.</p>',
         ROBOT + '''
def result(action, s):
    # your code here
    pass
''', [("result('Go(B)', {'robot': 'A', 'gold': 'B', 'holding': False})", {'robot': 'B', 'gold': 'B', 'holding': False}),
      ("result('Grab', {'robot': 'B', 'gold': 'B', 'holding': False})", {'robot': 'B', 'gold': 'B', 'holding': True}),
      ("result('Go(A)', {'robot': 'B', 'gold': 'B', 'holding': True})", {'robot': 'A', 'gold': 'A', 'holding': True}),
      ("result('Release', {'robot': 'A', 'gold': 'A', 'holding': True})", {'robot': 'A', 'gold': 'A', 'holding': False})],
         ROBOT + '''
def result(action, s):
    robot = s["robot"]
    if action.startswith("Go"):
        robot = action[3]
    gold = s["gold"]
    if s["holding"] and action.startswith("Go"):
        gold = robot
    holding = action == "Grab" or (s["holding"] and action != "Release")
    return {"robot": robot, "gold": gold, "holding": holding}
''', 'Compute each fluent on its own: robot from Go, gold from robot when holding and moving, holding from Grab and Release.', '<p>Test 3 is the ramification: the held gold moves with the robot.</p>')
K.assign('check', 'm', 'Check a plan with possibility axioms',
         '<p>Write <code>run_plan(s, plan)</code>. For each action, if it is not possible (Grab needs the robot and the gold in the same room and not holding, Release needs holding, Go is always possible), return None. Otherwise apply it. Return the final state. The starter gives a correct <code>result</code>.</p>',
         ROBOT + '''
def result(action, s):
    robot = action[3] if action.startswith("Go") else s["robot"]
    gold = robot if s["holding"] and action.startswith("Go") else s["gold"]
    holding = action == "Grab" or (s["holding"] and action != "Release")
    return {"robot": robot, "gold": gold, "holding": holding}

def run_plan(s, plan):
    # your code here
    pass
''', [("run_plan({'robot': 'A', 'gold': 'B', 'holding': False}, ['Go(B)', 'Grab', 'Go(A)', 'Release'])", {'robot': 'A', 'gold': 'A', 'holding': False}),
      ("run_plan({'robot': 'A', 'gold': 'B', 'holding': False}, ['Grab'])", None),
      ("run_plan({'robot': 'A', 'gold': 'A', 'holding': False}, ['Release'])", None),
      ("run_plan({'robot': 'A', 'gold': 'B', 'holding': False}, [])", {'robot': 'A', 'gold': 'B', 'holding': False})],
         ROBOT + '''
def result(action, s):
    robot = action[3] if action.startswith("Go") else s["robot"]
    gold = robot if s["holding"] and action.startswith("Go") else s["gold"]
    holding = action == "Grab" or (s["holding"] and action != "Release")
    return {"robot": robot, "gold": gold, "holding": holding}

def possible(action, s):
    if action == "Grab":
        return s["gold"] == s["robot"] and not s["holding"]
    if action == "Release":
        return s["holding"]
    return True

def run_plan(s, plan):
    for action in plan:
        if not possible(action, s):
            return None
        s = result(action, s)
    return s
''', 'Write possible(action, s) from the possibility axioms, then loop over the plan.', '<p>An empty plan returns the start state unchanged.</p>')
K.assign('find', 'h', 'Find the shortest plan',
         '<p>Write <code>find_plan(s, goal_gold)</code>: a shortest list of actions after which the gold lies in room goal_gold and is not held. Use breadth first search over states, trying actions in the order of ACTIONS, and skip actions that are not possible. Return [] if the goal already holds.</p>',
         ROBOT + '''
def result(action, s):
    robot = action[3] if action.startswith("Go") else s["robot"]
    gold = robot if s["holding"] and action.startswith("Go") else s["gold"]
    holding = action == "Grab" or (s["holding"] and action != "Release")
    return {"robot": robot, "gold": gold, "holding": holding}

def possible(action, s):
    if action == "Grab":
        return s["gold"] == s["robot"] and not s["holding"]
    if action == "Release":
        return s["holding"]
    return True

def find_plan(s, goal_gold):
    # your code here
    pass
''', [("find_plan({'robot': 'A', 'gold': 'B', 'holding': False}, 'A')", ['Go(B)', 'Grab', 'Go(A)', 'Release']),
      ("find_plan({'robot': 'B', 'gold': 'B', 'holding': False}, 'A')", ['Grab', 'Go(A)', 'Release']),
      ("find_plan({'robot': 'A', 'gold': 'A', 'holding': False}, 'A')", []),
      ("find_plan({'robot': 'A', 'gold': 'A', 'holding': True}, 'B')", ['Go(B)', 'Release'])],
         ROBOT + '''
def result(action, s):
    robot = action[3] if action.startswith("Go") else s["robot"]
    gold = robot if s["holding"] and action.startswith("Go") else s["gold"]
    holding = action == "Grab" or (s["holding"] and action != "Release")
    return {"robot": robot, "gold": gold, "holding": holding}

def possible(action, s):
    if action == "Grab":
        return s["gold"] == s["robot"] and not s["holding"]
    if action == "Release":
        return s["holding"]
    return True

def find_plan(s, goal_gold):
    queue = [(s, [])]
    seen = [s]
    while queue:
        state, plan = queue.pop(0)
        if state["gold"] == goal_gold and not state["holding"]:
            return plan
        for a in ACTIONS:
            if possible(a, state):
                t = result(a, state)
                if t not in seen:
                    seen.append(t)
                    queue.append((t, plan + [a]))
    return None
''', 'Keep a queue of (state, plan) pairs and a list of seen states. Test the goal when you take a state from the queue.', '<p>Breadth first search returns a shortest plan because it looks at all plans of length k before any of length k + 1.</p>')

K.must('Situations', 'S0, Result(a, s). Fluents take s as last argument. Atemporal predicates do not.')
K.must('Axioms', 'Possibility: Poss(a, s) ⇔ preconditions. Effect: Poss(a, s) ⇒ effect in Result(a, s).')
K.must('Frame problem', 'Effect axioms do not say what stays. A × F frame axioms, or F successor state axioms (Reiter).')
K.must('SSA form', 'F(Result(a, s)) ⇔ a made F true ∨ (F(s) ∧ a did not make F false). Needs unique action axioms.')
K.must('Deductive planning', 'Green 1969: prove ∃s Goal(s), extract s. Slow, so STRIPS (1971).')

T = K.topic(
    slug='situation-calculus', topic='situation-calculus', step=(8, 'Planning', 'cai-planning', 'Find a sequence of actions with logic: situation calculus, deductive planning, STRIPS, sub goals and partial order planning.', 'College'),
    title='Situation calculus and deductive planning', short='Situation calculus', badge='8.1', minutes=45,
    lead='Describe a changing world in logic and plan by proving theorems. Learn situations, fluents and action axioms, see the frame problem and how successor state axioms solve it, and extract a plan from a proof.',
    desc='What classical planning is, planning languages, situation calculus with S0, Result and fluents, possibility and effect axioms, the frame, qualification and ramification problems, successor state axioms and unique action axioms, Green\'s deductive planning with answer extraction, and why STRIPS followed.',
    summary='Situations, fluents, action axioms, the frame problem, successor state axioms and deductive planning.',
    keywords=['situation calculus', 'fluent', 'frame problem', 'successor state axiom', 'deductive planning', 'Green', 'Reiter', 'possibility axiom'],
    recap='<p>Situation calculus describes change in FOL. Successor state axioms solve the frame problem. A proof of ∃s Goal(s) gives a plan.</p>',
    nb={'ssa': 'Successor state axioms on a plan', 'green': 'Finding the plan term by search'})
