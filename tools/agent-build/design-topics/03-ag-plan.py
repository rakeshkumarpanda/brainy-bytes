# Agent design 1.3: planning and reasoning. Checked against the papers: chain of thought prompting (Wei et al. 2022),
# ReAct: Synergizing Reasoning and Acting (Yao et al., arXiv October 2022, ICLR 2023), Plan-and-Solve prompting (Wang et
# al. 2023), Reflexion (Shinn et al. 2023, verbal self reflection stored and reused on the next attempt), Tree of
# Thoughts (Yao et al. 2023, Game of 24 solved 74% with tree search against 4% with chain of thought on GPT-4), and
# Anthropic's posts on extended thinking (Claude 3.7 Sonnet, February 2025) and the "think" tool (March 2025).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-plan')
K = Kit()

K.code('react', r'''
# ReAct: Thought, Action, Observation, repeated. A scripted "model" stands in for the real one.
TRAINS = {"Intercity": {"price": 375, "seats": 0}, "Deccan": {"price": 410, "seats": 12}, "Pragati": {"price": 390, "seats": 3}}

def act(action, arg):
    if action == "search":
        return sorted(TRAINS, key=lambda t: TRAINS[t]["price"])
    if action == "seats":
        return TRAINS[arg]["seats"]

def model(seen):
    if not seen:
        return "I need the trains first.", "search", None
    ranked = seen[0][2]
    checked = [arg for a, arg, obs in seen if a == "seats"]
    for t in ranked:
        if t not in checked:
            return "Check seats on the next cheapest: " + t, "seats", t
        if dict((arg, obs) for a, arg, obs in seen if a == "seats")[t] > 0:
            return "Found one: " + t + " has seats.", "finish", t

seen = []
while True:
    thought, action, arg = model(seen)
    print("Thought:", thought)
    if action == "finish":
        print("Answer:", arg)
        break
    obs = act(action, arg)
    print("Action:", action, arg or "", "| Observation:", obs)
    seen.append((action, arg, obs))
''')

K.code('reflect', r'''
# Reflexion: after a failed try, write a short lesson and give it to the next try.
def attempt(lessons):
    # A stand in for the model: without the lesson it slips on 7 x 8, with the lesson it double checks.
    if any("check multiplication" in lesson for lesson in lessons):
        return 7 * 8
    return 54

lessons = []
for trial in range(1, 4):
    got = attempt(lessons)
    ok = got == 56
    print("trial", trial, "answer", got, "correct" if ok else "wrong")
    if ok:
        break
    lessons.append("check multiplication with a second method")
    print("  reflection saved:", lessons[-1])
''')

TS_TODO = r'''
// A to-do list tool, like the one coding agents use to plan: one item in progress at a time.
type Status = "pending" | "in_progress" | "completed";
type Todo = { text: string; status: Status };
const todos: Todo[] = [];

function plan(items: string[]): void {
  for (const text of items) todos.push({ text, status: "pending" });
}

function start(i: number): string {
  if (todos.some((t) => t.status === "in_progress")) return "finish the current item first";
  todos[i].status = "in_progress";
  return `working on: ${todos[i].text}`;
}

function done(i: number): void { todos[i].status = "completed"; }
const show = () => todos.map((t) => (t.status === "completed" ? "[x] " : t.status === "in_progress" ? "[>] " : "[ ] ") + t.text).join("\n");

plan(["Run the tests", "Find the failing function", "Fix it", "Run the tests again"]);
console.log(start(0));
console.log(start(1));
done(0);
console.log(start(1));
console.log(show());
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Thinking before and while acting', f'''
<h3>A feast and a broken burner</h3>
<p>In the evening 20 guests are coming. Mrs Das sits down at the kitchen table in the morning and writes a list. Soak the rice. Put on the dal first, it takes the longest. Then grind the spices. The sweets last, in the afternoon. She is not doing this because she enjoys writing. She is doing it because the stove has four burners, and the dal needs three hours. If she only thinks of the dal at five, then no talent in the world will help.</p>
<p>At eleven the second burner fails. The gas is still coming, but it does not light any more. Now there are two kinds of cooks. The first says, &ldquo;On the list it says burner 2,&rdquo; and stands there holding a match for an hour. The second looks at the pot, looks at the clock, moves the dal to burner 1, and pushes the sweets back. She crosses something out on her list and writes something else next to it. She does not throw the list away. Most of it still applies.</p>
<p>A plan is a guess about the future. You need one, because some things take a long time and because some have to come before others. And you have to be prepared to change it, because the future does not read plans.</p>
{wwh('Deciding the steps toward a goal, and changing them when results surprise you.',
     'Long tasks without a plan wander, repeat work and miss steps. Plans without checks fail silently.',
     'Reason step by step, keep a visible plan or to-do list, check each result, and replan after failures. Reflect on mistakes before the next try.')}
<h3>Two temperaments</h3>
<p>With agents there are two styles, and you know both from people.</p>
<p>One acts step by step. &ldquo;First I will look at which trains there are. Aha, three. Now I will look at whether there are seats.&rdquo; They never have more in their heads than the next step. This is called ReAct.</p>
<p>The other sits down first and writes everything down. &ldquo;1. Trains. 2. Seats. 3. Hotel. 4. Add up. 5. Ask. 6. Book.&rdquo; Then they work through it. This is called plan and execute.</p>
{scene('cooking a festival meal', '<p>Before a festival dinner, a cook writes a list: soak the rice, grind the masala, start the dal first because it takes longest. Halfway through, the gas runs out on one burner. A good cook does not follow the list blindly. She moves the dal to the other burner and pushes the sweets to later. Plan, act, check, replan.</p>')}
{viz('agplan')}
<h3>The same mishap, twice</h3>
<p>In the animation the task is a journey to Goa, and step 2 goes wrong: no seats. First play the version with a plan. You see the whole list before anything happens. At step 2 it stops, a new step is put in, &ldquo;try the next day&rsquo;s cheapest train&rdquo;, and the rest of the plan remains. The hotel, the sum, the question, all still correct.</p>
<p>Now take the same with ReAct. There is no list that would have to be changed. The agent sees &ldquo;no seats&rdquo; and thinks of something. It seems lighter. But try to answer the question, &ldquo;How far along are we?&rdquo; You cannot. It cannot either.</p>
<p>Then set the failing step to 0 and to 5. When a plan fails right at the end, you see what it was good for: nearly everything is done. And ask yourself with each of the three tasks which style you would choose. For the failing test hardly anybody would write a plan with six points. For the monthly report hardly anybody would do without one.</p>
''', kw=['planning', 'reasoning', 'replanning', 'ReAct', 'plan and execute'])

K.lesson('react', 'ReAct: reason, act, observe', f'''
<h3>Thinking out loud</h3>
<p>A good doctor thinks out loud when there are students standing next to her. &ldquo;She has a fever and a stiff neck. This could be something serious. So I will check the reflexes first. All right, they are normal. Then it is probably not that. Let us look at the blood.&rdquo; The students learn from this. And something else happens: while she is saying it, she notices when something does not fit.</p>
<p>ReAct is the short form of reasoning and acting. In October 2022 Shunyu Yao and colleagues showed that a model works better if it alternates. A thought. An action. What came of it. The next thought. If you only let it think, it makes things up, since nothing contradicts it. If you only let it act, it runs around without an aim.</p>
{run('react')}
<h3>Reading the monologue</h3>
<p>The task is the cheapest train that still has seats. Read the output like a play.</p>
<p>&ldquo;I need the trains first.&rdquo; Then it searches and gets three names, sorted by price. &ldquo;Check seats on the next cheapest: Intercity.&rdquo; It looks, 0 seats. &ldquo;Check seats on the next cheapest: Pragati.&rdquo; 3 seats. &ldquo;Found one.&rdquo; Answer: Pragati.</p>
<p>What would have happened without the observation? The model would have said &ldquo;Intercity&rdquo;, the cheapest, and it would have sounded entirely convincing. The zero in the fifth line prevented it. A thought alone cannot know whether a train is full.</p>
{table(['Part', 'What it is', 'In a modern agent'], [
    ['Thought', 'A short piece of reasoning about what to do next', 'Text or thinking before a tool call'],
    ['Action', 'One tool call with arguments', 'A tool_use block'],
    ['Observation', 'The result of the action', 'A tool_result block'],
    ['Repeat', 'Until the goal is met', 'The agent loop, until end_turn']])}
<h3>Where this is today</h3>
<p>You will not find the words Thought and Action in modern agents any more. They were a trick with which one got a model to alternate before there were neat tool calls. Today the thought is a text or a thinking block before the call, the action is a tool_use, the observation is a tool_result. If you look at the third column of the table, you recognise the loop from the second chapter. So you have been using ReAct for a long time. It simply became so ordinary that nobody mentions it by name any more.</p>
<p>The thoughts are also useful for you. If an agent has done something strange, read what it wrote beforehand. &ldquo;I assume that the date is meant in the American way.&rdquo; That is where it went wrong. Without this sentence you would only see a wrong booking.</p>
<h3>Where thoughts go wrong</h3>
<p>If you read the thoughts of an agent for a while, you begin to recognise a few patterns. Each of them has a remedy of its own.</p>
<p>It assumes. &ldquo;The user probably means the train tomorrow.&rdquo; Whenever the word &ldquo;probably&rdquo; occurs before an action that costs something, it should ask. You can say this in the instructions, literally.</p>
<p>It overlooks. The result says &ldquo;0 seats&rdquo;, and the next thought is, &ldquo;Good, there are seats.&rdquo; This happens more often when the result is long and the important number is in the middle. Shorten the result, and put what matters at the front.</p>
<p>It gives up too early. &ldquo;No train found, so there is none.&rdquo; It searched with one spelling. A tool that answers, &ldquo;Nothing found for &rsquo;Bombay&rsquo;. The station is called Mumbai CSMT,&rdquo; saves it.</p>
<p>And it circles. The same thought three times with slightly different words. Here it does not help to think more. Something from the outside has to come in: a limit on the steps, or a hint, &ldquo;You have already tried this twice. Try something else, or ask.&rdquo;</p>
<p>A doctor who trains students listens for exactly this. Not for whether the result is right, since that will turn out anyway. For the point at which the thought took the wrong turning.</p>
''', kw=['ReAct', 'thought', 'action', 'observation', 'chain of thought', 'grounding'])

K.lesson('plan', 'Plans you can see and change', f'''
<h3>The sheet on the fridge</h3>
<p>Two flatmates are moving house. One has the plan in his head. The other has hung a sheet on the fridge: 14 points, some of them ticked off. Which of them can you help? With the second you look at the sheet and take point 9. And you say, &ldquo;Wait, the electricity should be deregistered before the handing over of the keys, not after.&rdquo; With the first you only find out when it is dark.</p>
<p>A visible plan is not only for the one who works. It is for everybody who is watching.</p>
<p>This is why coding agents keep a list as a tool of their own. They write down the steps, mark the one they are working on, and tick it off. You can stop it after ten seconds and say, &ldquo;Not number 3, we do that differently.&rdquo; Afterwards this would have cost an hour.</p>
{tsrun('todo_tool', TS_TODO, {2: 'Three states for each item.', 11: 'A rule: only one item may be in progress.', 16: 'Finishing an item frees the agent to start the next.', 21: 'Starting a second item fails while the first is open.', 23: 'After done(0), item 1 can start.'})}
<h3>One thing at a time</h3>
<p>The program has a simple rule: only one item may be in progress. If somebody starts a second one while the first is open, an error comes. As soon as the first is ticked off, it works.</p>
<p>Why so strict? Think of your own kitchen when you are cooking three things at once and the telephone rings. With an agent it is the same. If it has begun something and jumps over to something else, the first one is often left lying, half finished, and in the end it says that everything is done. The rule forces it to decide each time: am I finished with this or not?</p>
{steps('A good planning prompt asks the model to', [
    'Restate the goal and what counts as done.',
    'List the steps, with the riskiest or slowest first.',
    'Say which steps need the user’s approval.',
    'After each step, check the result against what was expected.',
    'If a step fails twice, stop and replan, or ask the user.'])}
<h3>The five points, applied to a small thing</h3>
<p>&ldquo;Tidy up my photo folder.&rdquo; Before it begins, the agent could write: &ldquo;Finished means: no duplicates, one folder per year, nothing is deleted without asking.&rdquo; This is point 1, and it saves you from a disaster, since you see that it is thinking about deleting. &ldquo;First I will look at how many there are and how they are named. This is the riskiest part, because if the dates are missing, everything is different.&rdquo; Point 2. &ldquo;Before I move duplicates to the bin, I will show you ten examples.&rdquo; Point 3. &ldquo;After each year I will count whether the number is still right.&rdquo; Point 4. &ldquo;If I cannot find a date for more than a hundred, I will ask.&rdquo; Point 5.</p>
<p>Read through it again. Would you let somebody get to work on your photographs who cannot write down these five sentences? You can ask for them. It costs one message.</p>
<h3>Finding the order in a plan</h3>
<p>Look at Mrs Das&rsquo;s list once more and add the times. Soaking the rice: 30 minutes. Dal: 3 hours. Grinding the spices: 20 minutes, and they are needed for the dal after the first hour. Sweets: 1 hour. Frying the vegetables: 40 minutes, only just before the guests come.</p>
<p>If she did one after another, it would be 5 hours and 30 minutes. But most of it can run side by side. The dal is on the stove, and in the meantime she grinds the spices and makes the sweets. The longest chain decides: the dal with its three hours and after it the vegetables. 3 hours and 40 minutes. It cannot be done any faster, no matter how many hands are helping.</p>
<p>An agent can make the same plan if for each step it writes down not only what is to be done but also what it is waiting for.</p>
<ul><li>Step A, dal: waits for nothing.</li><li>Step B, spices: waits for nothing, has to be finished one hour after A begins.</li><li>Step C, sweets: waits for nothing.</li><li>Step D, vegetables: waits for A.</li></ul>
<p>Now one can see what can start immediately, namely A, B and C. And one can see what has to be changed if something goes wrong. If the sweets fail, nobody is waiting for them, and the plan stays as it is. If the dal burns, D has to be moved. A plan without the column &ldquo;waits for&rdquo; is only a list. With it, it can tell you what a mishap costs.</p>
''', kw=['plan and execute', 'to-do list', 'visible plan', 'one in progress', 'replan'])

K.lesson('reflect', 'Learning from mistakes', f'''
<h3>The note in the cookery book</h3>
<p>In grandmother&rsquo;s cookery book there are small notes in pencil at the edge. &ldquo;Too much salt! Half is enough.&rdquo; &ldquo;Longer in this oven, 50 min.&rdquo; She did not become a better cook because of this in general. But the second cake was better than the first, and if somebody else bakes from the book, their first is already as good as her second.</p>
<p>In 2023 Noah Shinn and colleagues described the same thing for agents and called it Reflexion. After a failed attempt the agent writes one sentence about what went wrong. In the next attempt it reads this sentence first. The model itself is not changed at all. Only the note in the margin is added.</p>
{run('reflect')}
<h3>One sentence, one better attempt</h3>
<p>The task is a multiplication. First attempt: 54, wrong. The note: &ldquo;check multiplication with a second method&rdquo;. Second attempt: 56, right.</p>
<p>The important thing is that somebody said &ldquo;wrong&rdquo;. Without this referee there is nothing to think about. This is why it works so well with programs, in which there are tests, and so badly with poems. If you ask an agent, &ldquo;Are you sure?&rdquo; without giving it anything new, it often changes a right answer into a wrong one, simply because you asked. It takes doubt for information.</p>
<p>And look at how the note is worded. &ldquo;I made a mistake&rdquo; would be useless. &ldquo;7 times 8 is 56&rdquo; would only help with this one exercise. &ldquo;Check it with a second method&rdquo; helps with the next one too. A good note is as general as possible and as concrete as necessary.</p>
{versus('Reasoning helpers', ['Method', 'Idea', 'Cost'], [
    ['Chain of thought', 'Write the steps before the answer', 'Low'],
    ['ReAct', 'Interleave thoughts with tool calls and observations', 'Low to medium'],
    ['Plan and execute', 'Write a plan first, follow and revise it', 'Medium'],
    ['Reflexion', 'Write lessons after failures, reuse them', 'Medium'],
    ['Tree of Thoughts', 'Explore and score several branches', 'High']],
    'Start with ReAct or a short plan. Add reflection for tasks with clear failure signals, such as tests.')}
<h3>The last row in the table</h3>
<p>Tree of Thoughts is the most elaborate method. At each step not one but several ways are tried out, assessed, and the best are followed up. This is how a chess player thinks. With a number puzzle, the Game of 24, in which you have to make 24 out of four numbers, it solved 74 per cent, where ordinary step-by-step thinking only managed 4.</p>
<p>This is an impressive number. But look at what it cost: many times as many calls. For a puzzle in which one single idea decides, this is worth it. For, &ldquo;Where is my parcel?&rdquo; it would be as if you called a conference in order to decide on whether to put on a jacket.</p>
''', kw=['Reflexion', 'self reflection', 'Tree of Thoughts', 'Game of 24', 'search'])

K.lesson('think', 'Thinking models and the think tool', f'''
<h3>Sleeping on it</h3>
<p>There are questions that you answer straight away. &ldquo;What time is it?&rdquo; And there are some with which you say, &ldquo;Let me sleep on it.&rdquo; Somebody who answers everything straight away makes bad decisions. Somebody who sleeps on everything never gets the shopping done.</p>
<p>Many models can take their time today. Since February 2025 there has been extended thinking with Claude: before the answer the model writes down its considerations, in a block of its own, and you decide on how much it may spend. In an agent this can also happen between two tools. It gets a result, thinks about what it means, and only then does something.</p>
<p>There is an even simpler version, and it is almost funny. Anthropic described a tool that does nothing at all. It is called think. The model can call it and write a thought into it, and the answer is &ldquo;ok&rdquo;. That is all. And yet it helped in tasks with many rules, for example in customer service of an airline, in which twelve conditions have to be checked before a flight is changed. The model got a place at which it could stop for a moment.</p>
{table(['When to spend thinking', 'When not to'], [
    ['Multi step plans with many constraints', 'Simple lookups and formatting'],
    ['Checking tool results against rules or policy', 'Tasks a fixed workflow already handles'],
    ['Debugging and maths', 'Very high volume, low value requests']])}
<h3>How much is enough</h3>
<p>Thinking costs tokens and time, and more does not always make things better. A good way of finding the right amount: take 20 of your tasks. Run them with little, medium and a lot. If the medium one is just as good as the most, then take the medium one. With simple questions it can even be harmful. Someone who thinks about &ldquo;What is your name?&rdquo; for five minutes begins to doubt.</p>
<p>And do not confuse thinking with looking. If an agent does not know whether the train is full, no amount of thinking will help. It has to look. Before you turn up the thinking, check whether a tool is missing.</p>
{see('agents', 'ag-patterns', 'Workflow patterns', 'Sometimes a fixed workflow is a better plan than any reasoning.')}
''', kw=['extended thinking', 'thinking budget', 'think tool', 'interleaved thinking'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Plan, act, check, plan again.</p>',
    '<p>ReAct loops and a visible to-do list with one item in progress.</p>',
    '<p>Picks styles per task, replans on failure, adds reflection, limits thinking cost.</p>',
    '<p>Measures planning methods on real tasks, knows when not to plan at all.</p>')}
{grow('Know why plans matter.', 'Write a ReAct loop.', 'Choose and measure planning styles.')}
<h3>A second example: a mountain rescue</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At 16:20 a call comes in. Two walkers have not returned. Ana Kovač leads the operation. She has eleven people, one dog, and two and a half hours until it is dark.</p>
<p>She does not run off. She takes three minutes, and everybody finds these three minutes unbearable. On a board she writes: &ldquo;Aim: find them before dark, nobody from our side gets hurt.&rdquo; Then come the steps. She begins with what is the most uncertain and changes the most: &ldquo;Which path did they take? The landlord may know.&rdquo; If one only finds out after two hours that they were on the other side, everything was for nothing.</p>
<p>Then she divides it up. One group to the hut, one along the stream. Agreement: everybody reports in every 20 minutes. If nobody has found anything by 17:40, they meet and think again. This is the most important point of the plan, and it is not about where to search. It is about when the plan is to be doubted.</p>
<p>16:52, message: the bridge over the stream is gone. A bad leader says, &ldquo;Then swim.&rdquo; A bad one of the other kind says, &ldquo;Everybody back, we will start again.&rdquo; She takes the chalk, crosses out one line, and writes, &ldquo;Group 2: over the upper ford, 25 minutes longer.&rdquo; The other lines remain. Group 1 does not even notice.</p>
<p>17:15, the dog has picked up a scent, but it leads away from the planned path. The handler does not ask for permission for each step. He follows, looks, follows. For what lies directly in front of him there is no plan, and there cannot be one. This is ReAct. Above it lies the plan, which says that he has to report in after 20 minutes. So both styles are working here at the same time, one inside the other. This is how good agents are built as well: a rough plan, and within each step free movement.</p>
<p>17:31, found. One has sprained her ankle. Everybody down by 19:00.</p>
<p>And then comes the part that nobody films. On the same evening, with wet socks, they sit down for 15 minutes and ask, &ldquo;What did we not know?&rdquo; One sentence is written into the book: &ldquo;After heavy rain call first whether the bridge is still there.&rdquo; Three years later somebody else leads an operation, reads this sentence, calls, and saves 25 minutes. They have never met Ana. This is reflection, and it is only worth something because it was written down.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A good agent makes a perfect plan and carries it out.&rdquo; If a plan never has to be changed, then you did not need an agent. Then the steps were known beforehand, and a workflow would have been cheaper. Judge an agent by what it does at the moment at which step 2 fails. Does it notice? Does it say so? Does it keep what is still good? Or does it hold a match to the broken burner?</p>
{lab('Watch a plan change', 'Ask any AI assistant to plan a one day school trip for 30 students with a budget of 15,000 rupees, as a numbered list. Then tell it the museum is closed that day. Note which steps it keeps, which it changes and whether it checks the budget again. Repeat and ask it to write a short lesson learned before replanning.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Plan something for tomorrow that takes about two hours and write down the steps, the riskiest first. Next to each one write how you will recognise that it was successful. And decide on a time at which you will look at the plan again, whatever happens. In the evening count: how many steps were as planned, how many had to be changed, and how many were missing? Finally write one single sentence for the next time into the margin.</p>
<p>Then let step 5 fail in the animation, once with each style, and think about which of the two you would rather receive as a report if you were the boss.</p>
{recap([
    '<b>Planning</b>: decide steps toward a goal, check results, replan when the world disagrees.',
    '<b>ReAct</b> (2022): thought, action, observation in a loop. The core of tool using agents.',
    '<b>Plan and execute</b>: a visible plan or to-do list, one item in progress, revised after failures.',
    '<b>Reflexion</b> (2023): write a lesson after a failure and reuse it. Tree of Thoughts explores branches at high cost.',
    '<b>Thinking</b>: extended thinking and the think tool help on hard steps. Spend tokens where decisions are hard.'],
    'Agent design 2.1: workflow patterns that often beat free planning.')}
{files('Two tasks: run a to-do list, and replan after a failure.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'ReAct stands for', ['React.js', 'Reasoning and acting', 'Read and act', 'Retry and catch'], 1, 'Two ideas.', 'Thoughts plus actions.')
K.quiz('e', 'In ReAct, the result of an action is called', ['A thought', 'An observation', 'A plan', 'A prompt'], 1, 'What you see.', 'It grounds the next thought.')
K.quiz('e', 'A step in the plan fails. A good agent', ['Ignores it', 'Replans', 'Deletes the plan', 'Stops forever'], 1, 'Adapt.', 'Keep finished steps, change the rest.')
K.quiz('e', 'Why show the plan to the user?', ['It looks nice', 'They can correct it before work goes wrong', 'It is required by law', 'It saves tokens'], 1, 'Early correction.', 'Cheap to fix a plan.')
K.quiz('m', 'A to-do tool allows one item in progress at a time to', ['Save memory', 'Keep the agent focused and the plan honest', 'Look tidy', 'Speed up the model'], 1, 'Focus.', 'No half done items everywhere.')
K.quiz('m', 'Reflexion improves the next attempt by', ['Retraining weights', 'Giving it a short written lesson from the failure', 'Using a bigger model', 'Deleting history'], 1, 'Words, not weights.', 'Verbal self reflection.')
K.quiz('m', 'Tree of Thoughts is best for', ['Every request', 'Hard puzzles where exploring branches pays off', 'Formatting text', 'Greetings'], 1, 'Costly search.', 'Many more calls.')
K.quiz('m', 'ReAct suits short uncertain tasks. Plan and execute suits', ['Nothing', 'Longer tasks where a reviewable plan helps', 'Only maths', 'Only images'], 1, 'Long tasks.', 'Plans can be read and changed.')
K.quiz('h', 'Interleaved thinking means', ['Thinking only at the start', 'Reasoning between tool calls about each result', 'Two models at once', 'No thinking'], 1, 'Between calls.', 'Reflect on each observation.')
K.quiz('h', 'When is extra thinking a waste?', ['Hard multi step plans', 'Simple lookups at very high volume', 'Debugging', 'Policy checks'], 1, 'Easy and many.', 'Tokens and time cost money.')
K.quiz('x', 'Interview: your coding agent often fixes the wrong file after a test fails. How would you change its planning?', ['Remove tests', 'Make it write a short plan, read the failure and explain it before editing, keep one to-do item in progress, rerun tests after each change, and reflect after two failed fixes', 'Use a random file', 'Turn off tools'], 1, 'Plan, check, reflect.', 'Ground each step in the observation.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A plan has 6 steps. 4 are done. What percent is done? Round to a whole number.', '67', 'Divide.', ['4 / 6.', '= 0.667.', eq('67%')], check=66.7, tol=0.5)
K.calc('e', 'A ReAct loop uses one model call per thought. 7 thoughts are needed. How many calls?', '7', 'One each.', ['7 thoughts.', '7 calls.', eq('7')], check=7)
K.calc('m', 'Each step succeeds 90% of the time with no checks. Chance a 6 step plan has no failures? 3 decimals.', '0.531', 'Power.', ['0.9<sup>6</sup>.', '= 0.531.', eq('0.531')], check=0.531, tol=0.0005)
K.calc('m', 'With a check and one retry per step, a step succeeds 0.9 + 0.1 &times; 0.9 of the time. Chance all 6 succeed? 3 decimals.', '0.941', 'New rate.', ['0.99 per step.', '0.99<sup>6</sup>.', eq('&asymp; 0.941')], check=0.941, tol=0.0005)
K.calc('h', 'Tree of Thoughts tries 5 branches at each of 3 levels and scores each branch with one call. How many scoring calls?', '15', 'Multiply.', ['5 per level.', '3 levels.', eq('15')], check=15)
K.calc('h', 'Game of 24: 100 puzzles. ToT solves 74%, chain of thought 4%. How many more puzzles does ToT solve?', '70', 'Subtract.', ['74 &minus; 4.', 'Per 100.', eq('70')], check=70)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('todo', 'e', 'Run a to-do list',
         '<p>Write <code>run(items, fail)</code>. items is a list of step names. Go through them in order. If a step name is in the set fail, mark it "failed" and stop. Otherwise mark it "done". Steps never reached are "pending". Return the list of (name, status) pairs.</p>',
         '''
def run(items, fail):
    # your code here
    pass
''', [('run(["a", "b", "c"], set())', [('a', 'done'), ('b', 'done'), ('c', 'done')]),
      ('run(["a", "b", "c"], {"b"})', [('a', 'done'), ('b', 'failed'), ('c', 'pending')]),
      ('run([], {"x"})', [])],
         '''
def run(items, fail):
    out, stopped = [], False
    for name in items:
        if stopped:
            out.append((name, "pending"))
        elif name in fail:
            out.append((name, "failed"))
            stopped = True
        else:
            out.append((name, "done"))
    return out
''', 'Keep a flag once a step fails.', '<p>A real agent would replan at the failure.</p>')
K.assign('replan', 'm', 'Replan after a failure',
         '<p>Write <code>replan(plan, failed, fix)</code>. plan is a list of steps, failed is the name of a step that failed, fix is a new step. Return a new list where fix is inserted right after failed. If failed is not in the plan, return the plan unchanged. Do not change the original list.</p>',
         '''
def replan(plan, failed, fix):
    # your code here
    pass
''', [('replan(["search", "book", "pay"], "book", "try next day")', ['search', 'book', 'try next day', 'pay']),
      ('replan(["a"], "z", "y")', ['a']), ('replan(["a", "b"], "b", "c")', ['a', 'b', 'c'])],
         '''
def replan(plan, failed, fix):
    if failed not in plan:
        return list(plan)
    i = plan.index(failed)
    return plan[:i + 1] + [fix] + plan[i + 1:]
''', 'Slicing builds a new list without changing the old one.', '<p>Keep finished steps, add the fix, keep the rest of the plan.</p>')

K.must('Planning loop', 'Plan, act, check the result, replan when it disagrees. Keep finished steps finished.')
K.must('ReAct', 'Yao et al. 2022: thought, action, observation, repeat. The core of tool using agents.')
K.must('Plan and execute', 'Write a visible plan or to-do list first, one item in progress, revise after failures. Good for long tasks.')
K.must('Reflexion and ToT', 'Reflexion (2023): reuse a written lesson after failure. Tree of Thoughts: explore branches, Game of 24 74% against 4%, high cost.')
K.must('Thinking', 'Extended thinking (Feb 2025) and the think tool: spend reasoning on hard steps, between tool calls too. Skip it for easy, high volume work.')

T = K.topic(
    slug='ag-plan', topic='ag-plan', step=(1, 'Context, memory and planning', 'ag-d1', 'What the model sees, what it remembers, and how it plans ahead.', 'Agent design'),
    title='Planning and reasoning', short='Planning', badge='1.3', minutes=40,
    lead='How agents decide what to do next: ReAct loops, visible plans and to-do lists, replanning after failures, Reflexion and Tree of Thoughts, and extended thinking and the think tool.',
    desc='planning, reasoning, ReAct, thought action observation, chain of thought, plan and execute, to-do list, replanning, Reflexion, Tree of Thoughts, Game of 24, extended thinking, interleaved thinking, think tool, TypeScript',
    summary='Planning styles for agents and when each one pays off.',
    keywords=['planning', 'ReAct', 'Reflexion', 'extended thinking'],
    recap='<p>Plan, act, check and replan. Use ReAct for short uncertain tasks, a visible plan for long ones, reflection when failures are clear, and thinking where decisions are hard.</p>',
    added='2026-12-08')
