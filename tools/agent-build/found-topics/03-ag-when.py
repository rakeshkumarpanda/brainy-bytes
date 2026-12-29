# Foundations 1.3: workflow or agent. Checked against Anthropic "Building effective agents" (December 2024: start
# with the simplest solution, workflows are predefined code paths, agents for open ended problems where the number of
# steps cannot be predicted, the augmented LLM, five workflow patterns, trade latency and cost for performance), the
# Anthropic evals guide (January 2026) for measuring success, and basic probability (independent steps multiply).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-when')
K = Kit()

K.code('reliable', r'''
# Why fewer, checked steps win: chance a whole run is right
def end_to_end(p, steps, check=0.0):
    per_step = p + (1 - p) * check      # a check catches some errors and fixes them
    return per_step ** steps

for steps in (1, 5, 10, 20):
    print(f"{steps:2} steps: no checks {end_to_end(0.95, steps):.3f}   "
          f"with checks that catch 80% {end_to_end(0.95, steps, 0.8):.3f}")
''')

K.code('choose', r'''
# The four questions as code. Each answer moves you up only when you must.
def choose(steps, steps_known, mistake_costly):
    if steps == 1:
        return "single model call"
    if steps_known == "yes":
        return "workflow"
    if steps_known == "mostly":
        return "workflow with routing"
    if mistake_costly:
        return "agent with human approval"
    return "autonomous agent inside limits"

cases = [
    ("Translate one email", 1, "yes", False),
    ("Read invoice, check totals, file it", 3, "yes", True),
    ("Answer support tickets of 4 kinds", 3, "mostly", True),
    ("Fix any failing test in a code base", 12, "no", True),
    ("Collect news links on a topic overnight", 15, "no", False),
]
for name, n, known, costly in cases:
    print(f"{name:42} -> {choose(n, known, costly)}")
''')

K.code('cost', r'''
# Cost and speed: a fixed workflow against an agent on the same job
calls_workflow, calls_agent = 3, 9             # the agent explores, retries and checks
cost_per_call, seconds_per_call = 0.006, 2.5
for name, calls in (("workflow", calls_workflow), ("agent", calls_agent)):
    print(f"{name:8}: {calls} calls, {calls * cost_per_call:.3f} dollars, {calls * seconds_per_call:.1f} seconds")
print("the agent is worth it only if it solves cases the workflow cannot")
''')

TS_CHOOSE = r'''
// The same decision in TypeScript. A union type lists every possible design.
type Design = "single call" | "workflow" | "workflow with routing" | "agent with approval" | "autonomous agent";
type Known = "yes" | "mostly" | "no";

function choose(steps: number, known: Known, costly: boolean): Design {
  if (steps === 1) return "single call";
  if (known === "yes") return "workflow";
  if (known === "mostly") return "workflow with routing";
  return costly ? "agent with approval" : "autonomous agent";
}

const cases: [string, number, Known, boolean][] = [
  ["Summarise one PDF", 1, "yes", false],
  ["Onboard a new employee in 5 systems", 5, "yes", true],
  ["Plan a 3 day trip within budget", 8, "no", true],
];
for (const [task, n, k, c] of cases) console.log(`${task.padEnd(36)} -> ${choose(n, k, c)}`);
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('simple', 'Start with the simplest thing that works', f'''
<h3>The birthday cake</h3>
<p>It is your nephew&rsquo;s birthday, and you want to give him a cake. You could hire a confectioner who comes to your house, looks at your kitchen, asks about your nephew&rsquo;s taste, tries out three creams, and bakes something that has never existed before. It would be wonderful. It would take two days and cost 15,000 rupees.</p>
<p>Or you take the recipe from the packet. Eggs, flour, 40 minutes, finished. Your nephew is six. He is happy about both.</p>
<p>And sometimes it is even simpler. The bakery round the corner has a chocolate cake in the window. You go in, you point at it, you go out.</p>
<p>Nobody would hire the confectioner for this. But with AI people do it every day. &ldquo;We need an agent for this,&rdquo; is said in a meeting, and half a year later there is a system that thinks for 40 seconds and costs a lot in order to do something that three fixed steps would have done better.</p>
<h3>The most useful advice on agents</h3>
<p>In December 2024 Anthropic published a guide with the title &ldquo;Building effective agents&rdquo;. They had worked with dozens of teams who were building something with language models. The most important sentence in it is surprisingly modest: the most successful ones did not use complicated frameworks. They used simple patterns that can be put together. And they recommend looking for the simplest solution first and only making it more complicated when it is necessary, which may mean building no agent at all.</p>
{wwh('A design choice between one call, a workflow with fixed steps, and an agent that chooses its own steps.',
     'Every step of extra freedom adds cost, delay and new ways to fail. The simplest design is easier to test and to trust.',
     'Ask four questions in order: more than one step? Steps known in advance? Mistakes costly? Then pick the lowest design that answers yes.')}
<h3>Three sizes</h3>
<p>There are three sizes, and you should try them on from the smallest upwards.</p>
<p>One single call. You give the model everything that it needs, and it answers. &ldquo;Here is an e-mail from a customer. Is it a complaint, a question or praise?&rdquo; One question, one answer. It takes a second. Astonishingly many tasks are finished with this. If the answer is not good enough, this is usually because something was missing in the question, and not because an agent was missing.</p>
<p>A workflow. There are several steps, but they are always the same. Read the invoice, calculate the sum, compare it with the order, file it. Your program runs the steps. The model helps in one or two of them.</p>
<p>An agent. The steps are not known beforehand. &ldquo;Find out why the test fails.&rdquo; It may be one line. It may be a different version of a library. Nobody can write down the way there before somebody has looked.</p>
{scene('bus or taxi', '<p>A school bus runs the same route every day, cheap and on time. A taxi can go anywhere but costs more and depends on the driver’s choices. If your trip is on the bus route, take the bus. A workflow is the bus. An agent is the taxi.</p>')}
<h3>Why the larger one has to earn its place</h3>
<p>An agent needs more calls, so it costs more and takes longer. It makes more decisions, so it makes more mistakes. It does something different each time, so it is harder to test. And if it goes wrong, it is harder to say why.</p>
<p>You pay all of this for one single advantage: it can deal with things that you did not foresee. If there is nothing unforeseen in your task, you pay for nothing. This is the whole consideration. The rest of the chapter shows how you can do it with numbers instead of with your gut.</p>
''', kw=['simplest solution', 'workflow', 'agent', 'Building effective agents', 'trade offs'])

K.lesson('decide', 'Four questions to choose a design', f'''
<h3>The questions of a good travel agent</h3>
<p>You go into a travel agency. A bad one shows you the most expensive cruise straight away. A good one asks. &ldquo;How many of you are there? Do you know where you want to go? Have you been there before? What is the worst thing that could happen?&rdquo; After four questions she either gives you a train ticket or plans a round trip with a guide. She does not begin with the product. She begins with the task.</p>
<p>For AI there are four such questions as well.</p>
<p>First: does it need more than one step? If not, one call is enough, and you are finished.</p>
<p>Second: can you write the steps down beforehand? Take a sheet of paper and try it. If you can do it, build exactly this, as a workflow.</p>
<p>Third: are they mostly the same, with a few branches? A customer writes, and it is either about a delivery, or about a bill, or about something broken. Then you need a switch at the beginning, and behind it three fixed ways. This is still a workflow.</p>
<p>And only if you are sitting in front of the sheet of paper and write, &ldquo;That depends,&rdquo; at every second line, do you need an agent. Then the fourth question comes: how bad is a mistake? If money, data or people&rsquo;s trust are at stake, then it has to stop before every such step and ask.</p>
{viz('agdecide')}
<h3>Turn the four controls</h3>
<p>At the start the animation is set to a task with six steps that are not known and in which mistakes are expensive. In the first step it does some arithmetic, and we will look at it more closely in the next lesson: if each step succeeds in 95 per cent of the cases, all six together succeed in 73.5 per cent. Then the questions come one after the other, and at the end it says: an agent that asks.</p>
<p>Now take the second suggestion. Everything remains the same, only the steps are known. The result jumps to a workflow. A single answer has changed the whole construction. Then set the cost of a mistake to low, with ten unknown steps. Now it is allowed to work alone, within limits.</p>
<p>Try to rebuild a task of your own with the four controls. Pay attention to which of them you hesitate at. It is nearly always the second. &ldquo;Well, actually we could write the steps down...&rdquo; This hesitation is worth a lot of money.</p>
{run('choose')}
<h3>Five tasks and five answers</h3>
<p>The program puts the four questions to five tasks. Translate one e-mail: one call. Read an invoice, check it and file it: workflow. Answer support questions of four kinds: workflow with a switch. Repair any failing test: agent with approval. Collect links to a subject overnight: an agent on its own, within limits.</p>
<p>Count: in three out of five it is not an agent. And these five were chosen for a course about agents. In an ordinary company it is more like nine out of ten.</p>
<p>Look at the last one. Why may this one work alone? Because the worst that can happen is that in the morning there is a link in the list that does not belong there. You delete it. The question about the mistake is not a question about the technology. It is a question about the morning after.</p>
''', kw=['decision', 'workflow vs agent', 'routing', 'approval', 'autonomous'])

K.lesson('reliable', 'Reliability: why steps multiply risk', f'''
<h3>The chain letter</h3>
<p>Twelve children are sitting in a row. The first whispers a sentence into the ear of the second, the second passes it on. Each child is good at listening. In 95 out of 100 cases it passes the sentence on correctly. How often does the right sentence arrive at the end?</p>
<p>Most people guess, &ldquo;Well, about 90 per cent.&rdquo; In truth it is about half. This is not because one of the children was bad. It is because there are so many of them.</p>
<h3>Why the steps multiply</h3>
<p>Let us take it slowly. After the first child the sentence is right in 95 out of 100 cases. Of these 95 the second also gets 95 per cent right: 95 × 0.95 = 90.25. Of these the third, again: 85.7. It goes down with each child, and never up again.</p>
<p>With agents it is the same. Each step is a child in the row: choose the right tool, put in the right value, read the result correctly.</p>
{fx('Chance a whole run is right', 'P = p<sup>n</sup>', 'p is the chance one step is right, n the number of steps. 0.95<sup>10</sup> &asymp; 0.60.', key=True)}
<p>p is the chance that a single step is right, n is the number of steps. With 0.95 and 10 steps you get 0.60. So of ten runs four go wrong, although the agent does everything right 95 per cent of the time. If somebody proudly tells you, &ldquo;Our agent is 95 per cent accurate,&rdquo; ask, &ldquo;Per step or per task?&rdquo;</p>
{fx('With a check after each step', 'P = (p + (1 &minus; p) c)<sup>n</sup>', 'c is the share of errors the check catches and fixes. With p = 0.95, c = 0.8: 0.99<sup>10</sup> &asymp; 0.90.')}
<h3>The teacher in between</h3>
<p>Now a teacher sits down between the children. After each one she briefly asks, &ldquo;What did you hear?&rdquo; and compares it with the slip of paper. She does not notice everything, but she does notice 80 per cent of the mistakes, and corrects them.</p>
<p>What does this do to a single step? 95 per cent were right anyway. Of the remaining 5 per cent she saves 80 per cent, so 4. This makes 99.</p>
<p>And now the chain. 0.99 multiplied by itself ten times is 0.904. From 60 to 90 per cent. Nobody replaced the children. Somebody only looked in between.</p>
{run('reliable')}
<h3>Reading the table</h3>
<p>The program calculates it for 1, 5, 10 and 20 steps. Read the column without a check from the top to the bottom: 0.950, 0.774, 0.599, 0.358. With 20 steps two out of three runs go wrong. Then read the column with a check: 0.990, 0.951, 0.904, 0.818.</p>
<p>There are three ways to improve this. Better steps: a better model, clearer tools. Fewer steps: a tool that does three things at once. Or checks in between. The third is often the cheapest, and it is the one that people think of last. A check does not have to be clever. &ldquo;Does the program still run?&rdquo; &ldquo;Is this number a number?&rdquo; &ldquo;Is the date in the future?&rdquo; Such questions cost nothing and catch a great deal.</p>
{note('This simple model assumes steps fail independently. Real agents can also recover from an error later, or one error can cause many more. Always measure real runs, as the Evaluation section shows.', 'tip')}
<h3>Where the calculation is too simple</h3>
<p>To be honest, this formula assumes that the steps have nothing to do with each other. In reality they do. A good agent notices a mistake three steps later and goes back. Then the chain is better than calculated. And a mistake at the beginning can spoil everything that comes after it. Then it is worse. Take the formula for what it is: a warning and not a prediction. If it says 36 per cent, you do not know whether it will really be 36. But you do know that you should not promise your boss 95.</p>
''', kw=['reliability', 'compounding errors', 'p to the n', 'checks', 'gates'])

K.lesson('cost', 'Cost, speed and control', f'''
<h3>The taxi meter</h3>
<p>The bus costs 20 rupees, no matter how much traffic there is. In the taxi the meter runs. The driver knows the city well, he takes a side street, then another one, and sometimes he is quicker than the bus. Sometimes he is standing in a traffic jam, and the meter goes on running.</p>
{run('cost')}
<h3>Three calls against nine</h3>
<p>The program compares the same task. The workflow needs three calls: 0.018 dollars, 7.5 seconds. The agent needs nine, since it has to look around first: 0.054 dollars, 22.5 seconds. Three times as expensive and three times as slow, for the same result.</p>
<p>A few cents sound like nothing. But calculate with 10,000 tasks a day. That is 180 dollars against 540. In a year it is 65,700 against 197,100. And 22 seconds are a long time if a customer is sitting in front of the screen.</p>
<p>And in truth the agent is even more expensive than the program says, since here each call costs the same. You know from the last chapter that with an agent each call is longer than the one before.</p>
{versus('Workflow against agent', ['', 'Workflow', 'Agent'], [
    ['Steps', 'Fixed in code', 'Chosen by the model'],
    ['Predictability', 'High', 'Lower'],
    ['Cost and delay', 'Lower', 'Higher'],
    ['Testing', 'Unit tests per step', 'Many end to end trials'],
    ['Handles new kinds of cases', 'Poorly', 'Well'],
    ['Audit trail', 'Code path', 'Transcript of thoughts and tool calls']],
    'Mix them: a workflow for the known path, an agent for the unknown part.')}
<h3>The row about the auditor</h3>
<p>Look at the last row of the table, the trail. Somebody asks, &ldquo;Why was this application refused?&rdquo; With the workflow you open a file and point to a line: &ldquo;Because the income was below this limit.&rdquo; With the agent you open the minutes, 14 pages, and look for the place at which it changed its mind. Perhaps you find it. In a bank or in a hospital this can decide on whether you may use it at all.</p>
<h3>Mix the two</h3>
<p>The best systems are often both. A letter arrives at an insurance company. 80 per cent of them are one of five ordinary cases. These go through a workflow, quick and cheap. The remaining 20 per cent do not fit anywhere. These go to an agent, which looks around, asks, and in the end makes a suggestion that a person looks at.</p>
<p>In this way you only pay for the taxi when the bus does not go there. And there is a pleasant side effect: after three months you look at what the agent has been doing. You find that half of its cases are always the same. You build a sixth fixed way for them. The agent is not only a tool. It also shows you where the next bus line is worth it.</p>
{see('agents', 'ag-patterns', 'Workflow patterns in depth', 'Chaining, routing, parallel calls, orchestrator and workers, evaluator and optimiser.')}
''', kw=['cost', 'latency', 'control', 'audit', 'hybrid'])

K.lesson('ts', 'The decision in TypeScript', f'''
<h3>A decision that everybody can read</h3>
<p>In many teams a decision such as this one is made in a meeting. Somebody speaks louder than the others. After half a year nobody knows any more why there is an agent.</p>
<p>If you write the four questions down as a small program, they are on the table.</p>
{tsrun('choose', TS_CHOOSE, {2: 'Every possible design as a union of string literals.', 5: 'The function must return one of them on every path.', 6: 'One step: one call.', 9: 'Open ended: an agent, with approval if mistakes are costly.', 12: 'A tuple type for each test case.'})}
<h3>What the types do here</h3>
<p>At the top there is a list of all the possible answers, from &ldquo;single model call&rdquo; to &ldquo;autonomous agent&rdquo;. The function has to return one of them. If somebody adds a branch and forgets the answer in it, the compiler complains. So there is no &ldquo;we will see about that later&rdquo;.</p>
<p>But the real benefit is a different one. If a colleague says, &ldquo;But our case is special,&rdquo; you can answer, &ldquo;Which of the four questions do we answer differently?&rdquo; Suddenly you are no longer talking about preferences. You are talking about whether the steps can be written down beforehand. That is something that you can find out in an hour, with a sheet of paper and three real examples.</p>
''', kw=['TypeScript', 'union type', 'design review'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Use the simplest tool for the job: a bus before a taxi.</p>',
    '<p>One call, workflow, routing, agent with approval, autonomous agent: pick with four questions.</p>',
    '<p>Measure end to end success and cost per task, add checks between steps, mix workflows and agents.</p>',
    '<p>Grow autonomy gradually from measured data, with clear audit trails and rollback.</p>')}
{grow('Know agents are not always needed.', 'Choose a design with the four questions.', 'Prove the choice with measurements.')}
<h3>A second example: the lost property office</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A railway company has a lost property office. Every day 300 messages arrive: &ldquo;I left my umbrella on the train.&rdquo; Somebody has the idea of building an agent that takes care of everything. It should read the message, search the database, ask questions, write to the station, arrange the dispatch. Let us go through the four questions with them.</p>
<p>Does it need more than one step? Yes. Can the steps be written down? They sit down with Mrs Haddad, who has been working there for 19 years, and ask her what she does. &ldquo;I look at what was lost, when, and on which train. If one of the three is missing, I ask. Then I look in the list. If I find it, I write that it can be picked up. If I do not find it, I write that we will keep looking for ten days.&rdquo; They write it down. It is seven steps with two branches.</p>
<p>And for how many of the 300 messages is this true? She thinks. &ldquo;For 270, I would say.&rdquo; And the others? &ldquo;Oh, the others.&rdquo; Somebody left a dog on the train. Somebody describes a bag in which there is medicine that they need today. Somebody writes in Finnish.</p>
<p>Now the picture is clear. 270 go through a workflow. A model reads the message and picks out three things: object, time, train. The rest is ordinary programming, and a search in a list. The other 30 go to Mrs Haddad. Not to an agent, but to Mrs Haddad. There are only 30, she is good at it, and a mistake with the medicine would be bad.</p>
<p>Perhaps in a year&rsquo;s time an agent will prepare the 30 for her: translate the Finnish, find out the connecting trains, suggest an answer. She then presses &ldquo;Send&rdquo; or changes something.</p>
<p>Compare this with the first idea. It would have been an agent for 300 cases. For 270 it would have been too expensive and too slow, and for 30 not good enough. The better solution contains less artificial intelligence, and it was found by asking somebody who has been doing the work for 19 years.</p>
<p>And calculate one thing more. The large agent would have needed about 12 steps per message. With 95 per cent per step this is 54 per cent success. So of the 270 simple cases about 124 would have gone wrong, cases that a plain list search solves without a single mistake.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If we do not build an agent, we are falling behind.&rdquo; Nobody ever came to a railway and said, &ldquo;What a pity that you found my umbrella with a workflow.&rdquo; People want their umbrella. The best engineers are not proud of what they have built. They are proud of what they were able to leave out.</p>
{lab('Redesign a chatbot', 'Pick a help desk you know, such as a college fee office. List five common requests. For each, decide single call, workflow, routing or agent, and write one sentence on why. Then estimate the end to end success of the longest one with p<sup>n</sup>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take three things that you do regularly at work or at home, and for each one try to write down the steps on a sheet of paper before you do it. Then do it, with the sheet next to you, and mark each place at which you deviated from it. If you have no marks, it is a workflow. One or two marks in places that you could have foreseen: a workflow with a switch. If the sheet is no longer recognisable, it is work for an agent, or for you.</p>
<p>Then set the animation to 12 steps with 0.95 and look at the percentage. Move the last control to 0.99. What would you rather invest a week of work in, a better model or a check after each step?</p>
{recap([
    '<b>Simplest first</b>: one call, then a workflow, then an agent only when steps cannot be known in advance.',
    '<b>Four questions</b>: more than one step, steps known, mistakes costly, then pick the design.',
    '<b>Reliability</b>: P = p<sup>n</sup>. Checks raise each step to p + (1 &minus; p)c.',
    '<b>Cost</b>: agents take more calls and time. Use them for the cases workflows cannot handle.',
    '<b>Hybrid</b>: workflow for the known path, an agent for the open ended part.'],
    'Foundations 2.1: how agents grew from 1966 to today.')}
{files('Two tasks: choose a design from task facts, and compute end to end success with checks.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What should you try before building an agent?', ['A bigger GPU', 'A single model call or a simple workflow', 'A second agent', 'Nothing'], 1, 'Simplest first.', 'Agents must earn their extra cost.')
K.quiz('e', 'In a workflow, who decides the steps?', ['The model', 'Your code, in advance', 'The user', 'Random'], 1, 'Fixed path.', 'Predefined code paths.')
K.quiz('e', 'Which task most needs an agent?', ['Translate one paragraph', 'Fix any failing test in an unknown code base', 'Add two numbers', 'Format a date'], 1, 'Steps unknown in advance.', 'Each failure needs different steps.')
K.quiz('e', 'Bus and taxi: the workflow is', ['The taxi', 'The bus', 'Neither', 'Both'], 1, 'Fixed route.', 'Cheap and predictable.')
K.quiz('m', 'With p = 0.95 per step, about how often do 10 steps all go right?', ['95%', '60%', '10%', '99%'], 1, '0.95<sup>10</sup>.', 'About 0.599.')
K.quiz('m', 'Steps are mostly fixed with a few branches. Best design?', ['Autonomous agent', 'Workflow with routing', 'No AI', 'Multi agent'], 1, 'Predictable plus a choice.', 'A model picks the branch, code runs it.')
K.quiz('m', 'Open ended and costly mistakes. Best design?', ['Autonomous agent', 'Agent with human approval for risky steps', 'Single call', 'Workflow'], 1, 'Humans guard risk.', 'Pause before payments, deletes and sends.')
K.quiz('m', 'A check catches 80% of errors. Per step success goes from 0.95 to', ['0.96', '0.99', '0.80', '1.0'], 1, 'p + (1 &minus; p)c.', '0.95 + 0.05 &times; 0.8 = 0.99.')
K.quiz('h', 'Why are agents harder to audit than workflows?', ['They are slower', 'Their path is in a long transcript, not a line of code', 'They have no logs', 'They are secret'], 1, 'Explain a decision.', 'Workflows point to code paths.')
K.quiz('h', 'Which is a sensible hybrid?', ['Agent for everything', 'Workflow for known cases, agent only for the unusual ones', 'Two models voting forever', 'No checks'], 1, 'Mix strengths.', 'Cheap and predictable where possible, flexible where needed.')
K.quiz('x', 'Interview: your agent succeeds 55% of the time on 12 step tasks. First fix to try?', ['A bigger model only', 'Add checks between steps and cut steps by moving known parts into a workflow', 'Remove the step limit', 'Raise temperature'], 1, 'Fewer and checked steps.', 'Both raise p<sup>n</sup> directly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Each step is right with chance 0.9. Chance 2 steps both right?', '0.81', 'Multiply.', ['0.9 &times; 0.9.', 'Independent steps multiply.', eq('0.81')], check=0.81)
K.calc('e', 'A workflow needs 3 calls at 0.006 dollars each. Cost?', '0.018', 'Calls times price.', ['3 calls.', '0.006 each.', eq('0.018 dollars')], check=0.018)
K.calc('m', 'p = 0.98 per step, 20 steps. End to end success? Give 3 decimals.', '0.668', 'Power.', ['0.98<sup>20</sup>.', 'ln: 20 &times; ln 0.98 = &minus;0.404.', eq('e<sup>&minus;0.404</sup> &asymp; 0.668')], check=0.668, tol=0.0005)
K.calc('m', 'p = 0.9 and a check catches half of the errors. New per step success?', '0.95', 'p + (1 &minus; p)c.', ['1 &minus; p = 0.1.', '0.1 &times; 0.5 = 0.05.', eq('0.9 + 0.05 = 0.95')], check=0.95)
K.calc('h', 'An agent takes 9 calls of 2.5 seconds, a workflow 3 calls. How many seconds slower is the agent?', '15', 'Difference in calls times time.', ['Agent: 9 &times; 2.5 = 22.5 s.', 'Workflow: 3 &times; 2.5 = 7.5 s.', eq('22.5 &minus; 7.5 = 15 s')], check=15)
K.calc('h', 'You need 90% end to end success over 10 steps. What per step success p is needed? Give 4 decimals.', '0.9895', 'p = 0.9<sup>1/10</sup>.', ['p<sup>10</sup> = 0.9.', 'p = 0.9<sup>0.1</sup> = e<sup>0.1 ln 0.9</sup>.', eq('e<sup>&minus;0.010536</sup> &asymp; 0.9895')], check=0.9895, tol=0.00005)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('choose', 'e', 'Choose a design',
         '<p>Write <code>choose(steps, known, costly)</code>. Return "single call" if steps is 1. Else "workflow" if known is "yes", "routing" if known is "mostly". Else "agent with approval" if costly, otherwise "autonomous agent".</p>',
         '''
def choose(steps, known, costly):
    # your code here
    pass
''', [('choose(1, "no", True)', 'single call'), ('choose(4, "yes", True)', 'workflow'), ('choose(4, "mostly", False)', 'routing'), ('choose(9, "no", True)', 'agent with approval'), ('choose(9, "no", False)', 'autonomous agent')],
         '''
def choose(steps, known, costly):
    if steps == 1:
        return "single call"
    if known == "yes":
        return "workflow"
    if known == "mostly":
        return "routing"
    return "agent with approval" if costly else "autonomous agent"
''', 'Ask the questions in the order of the chapter.', '<p>This is the decision every agent project should write down first.</p>')
K.assign('needed', 'm', 'Per step success you need',
         '<p>Write <code>needed(target, steps)</code> that returns the per step success p with p<sup>steps</sup> = target, rounded to 4 decimals.</p>',
         '''
def needed(target, steps):
    # your code here
    pass
''', [('needed(0.9, 10)', 0.9895), ('needed(0.5, 1)', 0.5), ('needed(0.81, 2)', 0.9), ('needed(1.0, 7)', 1.0)],
         '''
def needed(target, steps):
    return round(target ** (1 / steps), 4)
''', 'Take the steps-th root: raise to the power 1 / steps.', '<p>This tells you how good each step must be before you build a long agent.</p>')

K.must('Simplest first', 'One call, then workflow, then routing, then agent with approval, then autonomous. Anthropic: simple composable patterns win.')
K.must('Four questions', 'More than one step? Steps known in advance? Mostly known? Mistakes costly? Stop at the first design that fits.')
K.must('Reliability', 'P = p<sup>n</sup>. 0.95<sup>10</sup> &asymp; 0.60. With checks catching c: (p + (1 &minus; p)c)<sup>n</sup>. Needed p = target<sup>1/n</sup>.')
K.must('Cost and control', 'Agents take more calls, time and money and leave transcripts, not code paths. Use them where workflows fail.')
K.must('Hybrid', 'Workflow for the known path, agent for the open part, humans for costly actions.')

T = K.topic(
    slug='ag-when', topic='ag-when', step=(1, 'What agents are', 'ag-f1', 'What an agent is, the loop every agent runs, and when to use one.', 'Foundations'),
    title='Workflow or agent: choosing the simplest design', short='Workflow or agent', badge='1.3', minutes=40,
    lead='Why the simplest design usually wins, four questions to choose between one call, a workflow and an agent, the maths of compounding errors, cost and control, in Python and TypeScript.',
    desc='workflow vs agent, simplest solution, Building effective agents, decision, routing, human approval, autonomous agent, reliability, compounding errors, p to the n, checks, gates, cost, latency, audit, hybrid design, TypeScript',
    summary='Choosing between one call, a workflow and an agent, compounding errors, cost and hybrids.',
    keywords=['workflow vs agent', 'reliability', 'compounding errors', 'design choice'],
    recap='<p>Pick the simplest design that works. Long runs multiply risk, so add checks, keep known steps in code and give agents only the open ended part.</p>',
    added='2026-12-07')
