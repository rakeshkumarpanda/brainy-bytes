# Agents 1.2: workflow patterns. Checked against Anthropic's "Building effective agents" (December 2024: the augmented
# LLM, prompt chaining with gates, routing, parallelisation by sectioning and voting, orchestrator and workers,
# evaluator and optimiser, autonomous agents, start simple, and the agent computer interface advice to invest in tool
# design), Anthropic's prompt chaining guide, and the Python SDK documentation for AsyncAnthropic.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-patterns')
K = Kit()

K.code('route', r'''
# Routing: a cheap classifier sends each request to a specialised handler
def classify(msg):                      # in real systems: a small, fast model or a trained classifier
    m = msg.lower()
    if any(w in m for w in ["refund", "charged", "invoice", "payment"]):
        return "billing"
    if any(w in m for w in ["crash", "error", "login", "slow"]):
        return "technical"
    return "general"

HANDLERS = {
    "billing":   lambda m: "billing prompt + payment tools (careful, strong model)",
    "technical": lambda m: "technical prompt + log search tool",
    "general":   lambda m: "general FAQ prompt (cheap, fast model)",
}
for msg in ["I was charged twice", "App crashes at login", "Do you ship to Goa?"]:
    label = classify(msg)
    print(f"{msg:22s} -> {label:9s} -> {HANDLERS[label](msg)}")
''')

K.code('evalopt', r'''
# Evaluator and optimiser: draft, score against a rubric, give feedback, revise, with a round limit
drafts = iter(["Sun is hot.", "The Sun is a hot star.", "The Sun is a star. Its core is about 15 million degrees Celsius."])
def generate(feedback):                 # stand in for a model call that uses the feedback
    return next(drafts)

def evaluate(text):                     # stand in for a judge model with a rubric
    score = 0.3 + 0.2 * ("star" in text) + 0.3 * ("million" in text) + 0.2 * text.startswith("The")
    note = "add a precise fact" if "million" not in text else "good"
    return round(score, 2), note

feedback, BAR = "", 0.9
for rnd in range(1, 5):
    draft = generate(feedback)
    score, feedback = evaluate(draft)
    print(f"round {rnd}: {score:.2f}  {draft!r}  feedback: {feedback}")
    if score >= BAR:
        print("accepted")
        break
else:
    print("round limit reached: return the best draft and flag it")
''')

K.code('orch', r'''
# Orchestrator and workers: a planner splits the job at run time, workers do one piece each
def plan(task):                         # stand in for an orchestrator model call
    files = ["login.py", "cart.py", "report.py"]
    return [f"update the old API call in {f}" for f in files if f != "report.py" or "all" in task]

def worker(subtask):                    # stand in for a worker model call with focused context
    return f"done: {subtask}"

task = "update all files that use the old payment API"
subtasks = plan(task)
print("plan:", subtasks)
results = [worker(s) for s in subtasks]  # often run in parallel
print("synthesis:", "; ".join(results))
''')

PARALLEL = '''import asyncio
import anthropic

client = anthropic.AsyncAnthropic()

async def check(aspect, text):
    reply = await client.messages.create(
        model="claude-haiku-5-5", max_tokens=200, thinking={"type": "disabled"},
        messages=[{"role": "user", "content": f"Check this reply only for {aspect}. "
                   f"Answer PASS or FAIL with one reason.\\n<reply>{text}</reply>"}])
    return aspect, next(b.text for b in reply.content if b.type == "text")

async def main(text):
    results = await asyncio.gather(*(check(a, text) for a in ["facts", "tone", "privacy"]))
    for aspect, verdict in results:
        print(aspect, "->", verdict)

asyncio.run(main("Hi Ravi, your refund of 1,200 rupees was sent today."))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('start', 'Start simple: the augmented LLM', f'''
<h3>Not every shelf needs an architect</h3>
<p>If you want to put up a shelf, you take a drill, two brackets and a board. Nobody engages an architect. Nor do you set up a team that meets on Tuesdays about the shelf. And yet this is what happens when people first hear about agents. For every little thing they build a self-thinking creature with eleven tools.</p>
<p>In December 2024 Anthropic wrote down what they had seen with dozens of teams. The most successful ones did not have the cleverest frameworks. They had simple building blocks, put together sensibly. There are five of them, and with these five you can build nearly everything that a company needs.</p>
<p>All of them stand on the same foundation: a model that can look something up, use a tool and remember something. It is called an augmented LLM. You have built all three in the last chapters.</p>
{wwh('Workflow patterns are standard ways to connect model calls with code: chain, route, run in parallel, delegate to workers, or loop with an evaluator.',
     'They are easier to test, cheaper and more predictable than free agents, and they solve most real tasks.',
     'Pick the pattern that matches the task’s shape, keep each call focused, add code checks between calls, and measure before adding complexity.')}
{viz('gapattern')}
{scene('a restaurant kitchen', '<p>Orders go through fixed stations: one cook chops, one grills, one plates (chaining). Desserts go to the pastry chef (routing). Starters and mains cook at the same time (parallel). The head chef splits a banquet among cooks (orchestrator). The head chef tastes and sends a dish back until it is right (evaluator). Kitchens are fast because the flow is designed.</p>')}
<h3>The five, each in one sentence</h3>
<p>Chaining: one after the other, always in the same order. Routing: look at it first, then send it to the right desk. Parallelisation: several at the same time, then put it together. Orchestrator and workers: one shares the work out, but only once it has seen it. Evaluator and optimiser: one writes, one criticises, until it is good.</p>
<p>In the animation you choose one of them and watch something wander through. Begin with routing: &ldquo;I was charged twice for my order.&rdquo; A small model reads it and says Billing. Only the desk for billing gets it. Then write something about a crash, and it goes another way.</p>
<p>With the first three, your program decides where things go. With the last two, the model has a say. This is the line that you should keep in your head. Left of it you can predict what will happen. Right of it you cannot.</p>
<h3>Why learn patterns at all</h3>
<p>A cook does not know 10,000 recipes. They know how to fry, braise, whisk and bake, and then they can cook something out of what is there. These patterns are the same thing. If somebody describes a task to you, you should think, &ldquo;This is routing with a check at the end.&rdquo; And then half of the work has been done.</p>
''', kw=['augmented LLM', 'workflow patterns', 'Building effective agents', 'composable patterns', 'start simple'])

K.lesson('chain_route', 'Prompt chaining and routing', f'''
<h3>The conveyor belt at the airport</h3>
<p>Your suitcase goes onto the belt. First it is weighed. Then it gets a label. Then it runs through the scanner. If the scanner beeps, it goes to one side, and somebody opens it. The order is the same for each one. That is chaining. The scanner is what is called a gate: a point at which one looks whether it may go on.</p>
<p>Behind that comes a fork. Suitcases for Rome to the left, for Tokyo to the right, bulky things straight on. That is routing.</p>
{run('route')}
<h3>Three messages, three desks</h3>
<p>&ldquo;I was charged twice&rdquo;: billing. There a careful, strong model works, with tools for payments. &ldquo;App crashes at login&rdquo;: technical, with access to the log files. &ldquo;Do you ship to Goa?&rdquo;: general, a small cheap model with the frequently asked questions.</p>
<p>Why not a single large instruction for everything? Because each improvement in one place would break something in another. You write three new sentences about refunds, and all of a sudden the answers about shipping get long and fearful. With three desks you change one, and the other two notice nothing.</p>
<p>And look at the cost. If 70 out of 100 messages are simple and the small model costs a fortieth of the large one, then the bill falls to about a third. 30 large ones remain, plus 70 × 1/40 = 1.75. Altogether 31.75 instead of 100.</p>
{table(['Pattern', 'Use it when', 'Example'], [
    ['Prompt chaining', 'The task splits into fixed steps', 'Outline, check, then write a document'],
    ['Routing', 'Inputs fall into distinct types', 'Billing, technical and general support'],
    ['Routing by difficulty', 'Some inputs are easy, some hard', 'Easy questions to Haiku, hard ones to Opus']])}
<h3>The sorting desk is the weak point</h3>
<p>If a message lands on the wrong desk, then the best desk is of no use. So test the sorting on its own. 100 real messages, and next to each the right drawer. This is simple, since there is precisely one right answer.</p>
<p>And always have a drawer called &ldquo;not clear&rdquo;. Without it something is pushed into one of the others. &ldquo;I was charged twice and then the app crashed&rdquo; belongs in two. Decide what is to happen with such messages before they come.</p>
<h3>Gates cost nothing</h3>
<p>Between two links of a chain you can put an ordinary check. Does the outline have at least three points? Is the text shorter than 200 words? Is there a price in it that is not in the list? For this you need no model, only two lines of code. They are quick, they never have a bad day, and they catch mistakes before three further steps have been built on them.</p>
<h3>A calculation about the length of a chain</h3>
<p>Each link is right in 97 of 100 cases. With three links it is 0.97 × 0.97 × 0.97 = 0.91. With six it is 0.83. So a chain should be as short as possible.</p>
<p>Now put a gate behind the second link that catches half of its mistakes and has it repeated. Then this link is right in about 98.5 cases instead of 97. It does not sound like much. With four such gates in a chain of six you get from 0.83 to about 0.88. Every one of these gates is two lines of code. There is hardly anything in this subject that brings so much for so little.</p>
''', kw=['prompt chaining', 'gates', 'routing', 'classifier', 'model routing', 'specialised prompts'])

K.lesson('parallel', 'Parallelisation: sectioning and voting', f'''
<h3>Three aunts and one wedding dress</h3>
<p>Before the wedding three aunts look at the dress. One looks at the seams. One only at the length. The third asks whether one can dance in it. They stand round the bride at the same time. It takes ten minutes instead of thirty. And each of them sees things that the others overlook, since she looks at nothing but her own matter.</p>
<p>This is the first kind: divide it up. The technical word is sectioning.</p>
<p>The second kind is different. Three doctors look at the same X-ray, each on their own, without knowing what the others say. If one of them sees something, one takes a second look. This is voting.</p>
{api('parallel_checks.py', PARALLEL, {4: 'The async client lets calls run at the same time.', 9: 'Each call checks one aspect only.', 13: 'gather starts all three and waits for all of them.', 17: 'asyncio.run starts the event loop.'})}
<h3>The program</h3>
<p>Three checks for a reply to a customer: are the facts right, is the tone all right, does it give away anything private? Each gets a call of its own with one short question. gather sends off all three and waits until the last one is there.</p>
<p>You could also put all three questions into a single prompt. Try it out. The answer to the third question will be thinner. It is like asking somebody on the way out of the door, &ldquo;Oh, and one more thing...&rdquo;</p>
{fx('Time for parallel calls', 'total time &asymp; the slowest call, not the sum', 'Three checks of 1.0, 1.4 and 0.8 seconds take about 1.4 seconds in parallel, against 3.2 one after another.')}
<h3>How long it takes</h3>
<p>1.0 and 1.4 and 0.8 seconds. One after the other: 3.2. At the same time: 1.4, so as long as the slowest one. With ten checks it would still be as long as the slowest one.</p>
<p>It does not get cheaper, though. You pay for each. You are buying time and not saving money.</p>
<h3>When voting is worth it</h3>
<p>If missing something is bad, and asking too often is harmless. &ldquo;Is there something in this comment that threatens somebody?&rdquo; Three independent looks. If only one of them says yes, a person looks at it. This catches more than a single look.</p>
<p>The other way round for things where a false alarm is bad: only when all three agree. &ldquo;Should this account be blocked?&rdquo; Decide which of the two it is before you write the code. People forget this and simply take the majority, since it sounds fair.</p>
''', kw=['parallelisation', 'sectioning', 'voting', 'asyncio', 'AsyncAnthropic', 'gather', 'latency'])

K.lesson('orch', 'Orchestrator and workers', f'''
<h3>The woman who organises the village fair</h3>
<p>In January nobody knows how many people will be needed for the village fair. Lotte is the one who organises it. She looks at the place. &ldquo;This year there is a stage. So we need electricity. The ground is wet, so boards.&rdquo; Only now does she know what there is to do. She rings people. &ldquo;You take care of the electricity. Two sockets by the stage, one at the sausage stand. By Thursday.&rdquo; On Thursday they all report back to her, and she puts it together.</p>
<p>The difference from the three aunts: there it was settled beforehand that it would be three and what each of them looks at. Lotte decides it only when she sees the meadow. With a different meadow it would have been other jobs, and a different number.</p>
{run('orch')}
<h3>Three files</h3>
<p>The task: &ldquo;Replace the old call everywhere.&rdquo; The leader looks, and finds it in login.py, cart.py and report.py. So three jobs. In another project it would have been forty. Each worker gets one file and one sentence, does it, and reports back. At the end the leader puts together what has been done.</p>
<p>In the program all this is imitated, without a model. You see the skeleton: plan, share out, collect.</p>
<h3>Why the workers should know little</h3>
<p>A worker who is changing cart.py does not need to know what is in report.py. If they do know it, it only distracts them. So each gets a clean desk, with one job and one file.</p>
<p>But there is a catch in it. If the worker for login.py decides to call the new thing &ldquo;sign_in&rdquo;, and the one for cart.py calls it &ldquo;signIn&rdquo;, then nothing fits together. What everybody has to know has to be in every job. Lotte tells each of them, &ldquo;The voltage is 230, and we are all using the blue cables.&rdquo; You will notice what belongs to this by what goes wrong the first time.</p>
{note('Give each worker only what it needs: the subtask, the relevant files and the rules. Small focused contexts make workers faster, cheaper and more accurate than one model holding everything.', 'tip')}
''', kw=['orchestrator', 'workers', 'dynamic subtasks', 'planning', 'delegation', 'focused context'])

K.lesson('evalopt', 'Evaluator and optimiser loops', f'''
<h3>The letter of application and the sister</h3>
<p>You write an application. You think it is good. Your sister reads it. &ldquo;The first sentence says nothing. And you do not mention that you can speak Portuguese.&rdquo; You rewrite it. She reads it again. &ldquo;Better. Now it is too long.&rdquo; After the third time she says, &ldquo;Send it off.&rdquo;</p>
<p>She did not write a single sentence. But she knew what a good application looks like, and she said it in such a way that you could do something with it. &ldquo;Somehow not quite right&rdquo; would not have helped you at all.</p>
{run('evalopt')}
<h3>Three rounds about the Sun</h3>
<p>First draft: &ldquo;Sun is hot.&rdquo; 0.30 points. The remark: add a precise fact. Second draft: &ldquo;The Sun is a hot star.&rdquo; 0.70. The same remark. Third: &ldquo;The Sun is a star. Its core is about 15 million degrees Celsius.&rdquo; 1.00. Accepted.</p>
<p>In the animation you can set how strict it is. With a bar of 0.7 it stops sooner. At 0.9 it takes another round. Every round costs two calls, one for writing and one for judging.</p>
<h3>Two conditions</h3>
<p>It only works if somebody can say what good means. For a poem: difficult. For program code: the test passes or it does not. For a translation: is something missing, is something added, does it sound like a person?</p>
<p>And it only works if the remark really makes the next draft better. Try it out beforehand with your own remarks. If the model gets no further even with these, then it will not with those of another model either.</p>
<h3>The two brakes</h3>
<p>At most three or four rounds. After that it mostly gets different and no longer better. And keep the best one so far, not the last one. It happens that the third draft was the best and the fourth has ruined it. Every author knows this.</p>
{versus('Which pattern', ['', 'Fixed flow', 'Flexible flow'], [
    ['One input type', 'Prompt chaining', 'Evaluator and optimiser'],
    ['Several input types', 'Routing', 'Agent with tools'],
    ['Big task', 'Parallel sectioning', 'Orchestrator and workers']],
    'Choose by the task’s shape. Fixed flows first, flexible flows when needed.')}
<h3>Reading the small table</h3>
<p>Always the same kind of input and a clear sequence: chaining. Several kinds: routing. A large task that can be divided up beforehand: parallel. One that can only be divided up on the spot: orchestrator. One for which there is a good yardstick: evaluator. And if none of this fits, an agent.</p>
<p>They can also be combined. First routing, and in one of the branches a chain, and at the end of it a check with two rounds. Only do not begin with that.</p>
<h3>Who should be the critic</h3>
<p>The same model as the writer can do it, with a different instruction. Mostly it is enough. But it likes its own style, as you know from the chapter on measuring. If you notice that everything is being waved through, take a different model as the critic, or make the yardstick harder: not &ldquo;Is it good?&rdquo; but &ldquo;Name the three weakest places.&rdquo;</p>
<p>A critic that has to name three weak places will find some. A critic that may say &ldquo;good&rdquo; says &ldquo;good&rdquo;. And where a program can be the critic, a test, a calculation, a list of forbidden words, take the program. It is stricter than any model, and it costs nothing.</p>
''', kw=['evaluator', 'optimiser', 'feedback loop', 'rubric', 'revision', 'round limit'])

K.lesson('tools', 'Designing the agent computer interface', f'''
<h3>The door that everybody pushes</h3>
<p>There are doors with a handle for pulling on which there is a sign: &ldquo;Push&rdquo;. Everybody pulls. For years. Then a second sign is put up. Everybody pulls. It is not the people. A door that needs a sign has been built wrongly. If there is a plate instead of a handle, everybody pushes.</p>
<p>With tools for models it is the same. If it uses a tool wrongly again and again, then people write in capital letters into the instructions, &ldquo;NEVER do this!&rdquo; That is the second sign. Change the handle.</p>
<h3>A true example</h3>
<p>When Anthropic built an agent that repairs program code, it often made mistakes with file names. It changed the folder and then no longer knew where it was. &ldquo;../cart.py&rdquo;, from where? They did not write a warning. They changed the tool: it now accepts only complete paths, from the very beginning. After that the mistake was gone. For good.</p>
<p>They wrote that they had spent more time on the tools than on the instructions. Note this proportion. Most people do it the other way round.</p>
{steps('Tool design checklist', [
    'Name and describe each tool as if for a new teammate.',
    'Pick input formats the model writes easily, such as absolute paths and plain text.',
    'Return short, readable results with helpful error messages.',
    'Make mistakes hard: validate inputs, refuse unsafe ones, use enums.',
    'Run many test tasks, read the tool calls, and fix confusing tools.'])}
<h3>Putting yourself in its place</h3>
<p>Try something. Cover up everything apart from the name, the description and the form of your tool. Then take a real task and fill in the form by hand. Where do you hesitate? &ldquo;Is the date with the day first or the month first?&rdquo; &ldquo;Is the customer the name or the number?&rdquo; It hesitates there too. The only difference is that it does not hesitate but simply writes something.</p>
<p>Then take formats that are easy to write. Plain text is easy. A text in which every quotation mark needs a stroke in front of it is hard, for people as well. And if a tool changes something, have it give back what it has done: &ldquo;Changed line 14 from a to b.&rdquo; Then it can see its own mistake.</p>
{lab('Choose the pattern', 'Write down five tasks from your school or work, such as grading essays, sorting emails or planning a trip. For each, decide which pattern fits best and draw its boxes and arrows. Then build the simplest one with a few model calls and code checks.')}
''', kw=['agent computer interface', 'ACI', 'tool design', 'absolute paths', 'testing tools'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Use one good model call when you can. Connect calls with code when one is not enough.</p>',
    '<p>Prompt chaining with gates, routing by type or difficulty, parallel sectioning and voting.</p>',
    '<p>Orchestrator and workers, evaluator loops with limits, combined patterns, per path evaluation and cost tracking.</p>',
    '<p>Hybrid workflow and agent systems, model routing by difficulty, and agent computer interface design tested at scale.</p>')}
{grow('Pick the simplest shape.', 'Build the five patterns.', 'Combine and tune patterns in production.')}
<h3>A second example: the letters to Santa Claus in Himmelpforten</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In December 40,000 letters to Santa Claus arrive at a post office in the north of Germany. For decades volunteers have been answering them. In 2025 the leader, Frau Jansen, is given a computer with a language model and a nephew.</p>
<p>The nephew wants to build an agent. &ldquo;It reads the letter, thinks, and decides for itself!&rdquo; On the first evening it writes a six-page letter to a boy of four about reindeer farming, and orders a pony in the post office&rsquo;s name, in a test system, thank goodness. Frau Jansen puts her glasses on. &ldquo;What do we do with a letter? Always the same.&rdquo; She counts on her fingers. &ldquo;Read it. What is the child called, what does it want, is there anything else in it. Write an answer. Read it through. Envelope.&rdquo; &ldquo;That is a chain,&rdquo; says the nephew, a bit disappointed.</p>
<p>It works from the second evening on. After &ldquo;read it&rdquo; they put in a check: is there a name and an address? If not, then onto the pile with the blue slip.</p>
<p>Then come other letters. One in Polish. One from a class of 26 children. And one in which it says, &ldquo;Please make Papa stop drinking.&rdquo; Frau Jansen reads this one aloud, and it becomes quiet in the room. &ldquo;This one is not for the computer,&rdquo; she says. So there is a sorting desk at the front now. Ordinary wish lists: the small, quick model. School classes: another way, with 26 names. Other languages: a third. And everything that sounds like worry goes into a red folder, straight away, unread by any further machine. She answers these herself, by hand. In that December there are 112.</p>
<p>The finished letters are looked at by three small checks at the same time. Is the name spelt correctly? Has something been promised? For one may not promise a pony. Is it nice? The second check is the strictest. The letter goes out only if it says no.</p>
<p>For the class letter somebody first has to look at how many children there are and what they want. With 26 it is 26 short paragraphs, each one written on its own, and then put together. Another class only has nine.</p>
<p>And then there is the text on the back, the story of the year. Everybody receives the same one, so it must be good. One model writes, a second one criticises. &ldquo;Too long.&rdquo; &ldquo;The elk has a name in the first paragraph and another in the third.&rdquo; After four rounds it is good. After the fifth it was worse. They take the fourth.</p>
<p>The nephew adds up on Christmas Eve. &ldquo;We have used every one of the five patterns. But not a single agent.&rdquo; Frau Jansen stamps the last envelope. &ldquo;Do we need one?&rdquo; &ldquo;No.&rdquo; &ldquo;Well then.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Workflows are for beginners, and agents are for professionals.&rdquo; It is rather the reverse. It is easy to give a model tools and say, &ldquo;Go ahead.&rdquo; It takes experience to see that a task consists of four fixed steps and one fork. The professionals are the ones who take something away again. If somebody shows you their system, do not ask how clever it is. Ask what it does with a letter that nobody had expected.</p>
''', kw=['beginner', 'expert', 'hybrid systems'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take five things that you have done this week: sorted laundry, planned a meal, filled in a form, corrected a text, organised a meeting. For each one decide which of the five patterns it was, and draw it with boxes and arrows on half a sheet of paper.</p>
<p>Then look for the one for which you wanted to draw an arrow back. This is the evaluator. And the one where you could not draw the number of boxes because it depends. This is the orchestrator.</p>
{recap([
    '<b>Start simple</b>: the augmented LLM (one call with retrieval, tools, memory). Add structure only when needed.',
    '<b>Chaining</b>: fixed steps with gates. <b>Routing</b>: classify, then a specialised path or model.',
    '<b>Parallelisation</b>: sectioning or voting. Time is about the slowest call.',
    '<b>Orchestrator and workers</b>: subtasks planned at run time. <b>Evaluator and optimiser</b>: judge, feedback, revise, with a limit.',
    '<b>Tools</b>: design the agent computer interface with as much care as a user interface.'],
    'Agents 1.3: multi agent systems and memory.')}
{files('Two tasks: route messages by keywords and run an evaluator loop with a round limit.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the augmented LLM?', ['A larger model', 'One model call that can use retrieval, tools and memory', 'A GPU', 'A chatbot app'], 1, 'Building block.', 'All patterns are built from it.')
K.quiz('e', 'Routing does what?', ['Runs everything in parallel', 'Classifies the input and sends it to a specialised path', 'Deletes requests', 'Trains a model'], 1, 'Sort first.', 'Each path can be tuned on its own.')
K.quiz('e', 'Which pattern loops between a writer and a judge?', ['Routing', 'Evaluator and optimiser', 'Sectioning', 'Chaining'], 1, 'Feedback loop.', 'Write, judge, revise.')
K.quiz('m', 'Parallel calls of 1.0, 1.4 and 0.8 seconds take about', ['3.2 s', '1.4 s', '0.8 s', '4.2 s'], 1, 'The slowest.', 'They run at the same time.')
K.quiz('m', 'Voting in parallelisation means', ['Users vote', 'The same task runs several times and results are combined', 'Models are trained', 'Only one call'], 1, 'Many tries.', 'Like self consistency.')
K.quiz('m', 'Orchestrator and workers differs from sectioning because', ['It is slower', 'Subtasks are planned by the model at run time', 'It has no workers', 'It never runs in parallel'], 1, 'Dynamic split.', 'The number of subtasks depends on the input.')
K.quiz('m', 'A gate in prompt chaining is', ['A firewall', 'A code check between steps', 'A model', 'A password'], 1, 'Checkpoint.', 'Stops bad output from flowing on.')
K.quiz('h', 'Why route easy questions to a small model?', ['It is required', 'Lower cost and latency without hurting quality on easy cases', 'Small models are smarter', 'To confuse users'], 1, 'Cost.', 'Hard ones still go to a strong model.')
K.quiz('h', 'Anthropic’s SWE-bench agent work found a tool fix of', ['Using emojis', 'Requiring absolute file paths', 'Removing descriptions', 'Larger outputs'], 1, 'Fewer mistakes.', 'Relative paths caused errors.')
K.quiz('h', 'An evaluator loop never reaches the bar. What should happen?', ['Loop forever', 'Stop at the round limit and return the best draft with a flag', 'Delete everything', 'Lower the bar to zero'], 1, 'Limits.', 'Always cap rounds.')
K.quiz('x', 'Interview: a support system handles refunds, bugs and FAQs, and must check every reply for privacy. Design?', ['One huge prompt', 'Routing to three specialised paths, plus a parallel privacy and tone check before sending', 'A free agent with all tools', 'No model'], 1, 'Compose patterns.', 'Route, then check in parallel.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Three parallel checks take 1.0, 1.4 and 0.8 seconds. Time in parallel?', '1.4', 'The slowest.', ['They start together.', 'The last finishes at 1.4.', eq('1.4 seconds')], check=1.4)
K.calc('e', 'The same three checks one after another take how many seconds?', '3.2', 'Add.', ['1.0 + 1.4 = 2.4.', '+ 0.8.', eq('3.2 seconds')], check=3.2)
K.calc('m', 'A router sends 70% of 10,000 questions to a model costing 0.001 dollars per call and 30% to one costing 0.02. Total dollars?', '67', 'Weighted sum.', ['Cheap: 7,000 &times; 0.001 = 7.', 'Strong: 3,000 &times; 0.02 = 60.', eq('67 dollars')], check=67)
K.calc('m', 'Sending all 10,000 to the strong model instead costs how many dollars more?', '133', 'Compare.', ['All strong: 10,000 &times; 0.02 = 200.', 'Routed: 67.', eq('200 &minus; 67 = 133 dollars')], check=133)
K.calc('h', 'An evaluator loop passes on round 1 with chance 0.5, and each later round with chance 0.6 if the last failed. Chance it passes within 3 rounds? Give 2 decimals.', '0.92', 'One minus all fail.', ['All fail: 0.5 &times; 0.4 &times; 0.4 = 0.08.', '1 &minus; 0.08.', eq('0.92')], check=0.92)
K.calc('h', 'Each round costs 2 model calls (write and judge). With an average of 2.2 rounds, how many calls for 500 tasks?', '2200', 'Calls per task times tasks.', ['Per task: 2 &times; 2.2 = 4.4.', 'Times 500.', eq('2,200 calls')], check=2200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('router', 'e', 'A keyword router',
         '<p>Write <code>route(msg, rules, default)</code>. rules is a list of [label, keywords] pairs checked in order. Return the first label whose keywords include a word that appears in msg (case insensitive substring match), otherwise default.</p>',
         '''
def route(msg, rules, default):
    # your code here
    pass
''', [('route("I was CHARGED twice", [["billing", ["charged", "refund"]], ["tech", ["crash"]]], "general")', 'billing'), ('route("App crash", [["billing", ["refund"]], ["tech", ["crash"]]], "general")', 'tech'), ('route("Hello", [["billing", ["refund"]]], "general")', 'general')],
         '''
def route(msg, rules, default):
    m = msg.lower()
    for label, words in rules:
        if any(w.lower() in m for w in words):
            return label
    return default
''', 'Lower case the message once, then check each rule in order.', '<p>A keyword router is a good baseline before using a model to classify.</p>')
K.assign('loop', 'm', 'Evaluator loop with a limit',
         '<p>Write <code>refine(scores, bar, max_rounds)</code>. scores lists the score each successive draft would get. Go through the rounds up to max_rounds. Return [round, score] for the first draft with score at least bar. If none passes within the limit, return [best_round, best_score] for the highest score seen (the earliest on ties) with the word "flag" added as a third item. Return [] if no rounds run.</p>',
         '''
def refine(scores, bar, max_rounds):
    # your code here
    pass
''', [('refine([0.5, 0.7, 0.92], 0.9, 4)', [3, 0.92]), ('refine([0.5, 0.8, 0.6], 0.9, 3)', [2, 0.8, 'flag']), ('refine([0.95], 0.9, 1)', [1, 0.95]), ('refine([0.4, 0.99], 0.9, 1)', [1, 0.4, 'flag']), ('refine([], 0.9, 3)', [])],
         '''
def refine(scores, bar, max_rounds):
    tried = scores[:max_rounds]
    if not tried:
        return []
    for i, s in enumerate(tried, start=1):
        if s >= bar:
            return [i, s]
    best = max(range(len(tried)), key=lambda i: (tried[i], -i))
    return [best + 1, tried[best], "flag"]
''', 'Slice to the round limit, return the first pass, else the best with a flag.', '<p>Every evaluator loop needs this stop rule.</p>')

K.must('Start simple', 'Augmented LLM first (one call with retrieval, tools, memory). Workflows before agents. Anthropic, Building effective agents, 2024.')
K.must('Chain and route', 'Chaining: fixed steps with code gates. Routing: classify then specialised prompt, tools or model (cheap model for easy cases).')
K.must('Parallel', 'Sectioning (independent parts) or voting (same task many times). Time is about the slowest call. AsyncAnthropic plus asyncio.gather.')
K.must('Orchestrate and evaluate', 'Orchestrator plans subtasks at run time, workers get focused context. Evaluator and optimiser: judge, feedback, revise, round limit.')
K.must('Agent computer interface', 'Design tools like a UI: clear names, descriptions, examples, easy formats (absolute paths), validation, test and iterate.')

T = K.topic(
    slug='ga-patterns', topic='ga-patterns', step=(1, 'How agents think and act', 'ga-a1', 'The agent loop, workflow patterns, and multi agent systems with memory.', 'Agents and MCP'),
    title='Workflow patterns: chain, route, parallel, orchestrate, evaluate', short='Workflow patterns', badge='1.2', minutes=50,
    lead='Why to start simple with the augmented LLM, five workflow patterns you can step through, prompt chaining and routing, parallel sectioning and voting, orchestrator and workers, evaluator loops, and designing tools for models.',
    desc='workflow patterns, augmented LLM, prompt chaining, gates, routing, model routing, parallelisation, sectioning, voting, orchestrator, workers, evaluator, optimiser, agent computer interface, tool design, Building effective agents, AsyncAnthropic',
    summary='The augmented LLM and five workflow patterns: chaining, routing, parallelisation, orchestrator and workers, evaluator and optimiser.',
    keywords=['workflow patterns', 'routing', 'orchestrator workers', 'evaluator optimizer', 'prompt chaining'],
    recap='<p>Most tasks need a designed flow of focused model calls, not a free agent. Pick the pattern that matches the task and keep tools easy for the model to use.</p>',
    added='2026-12-02')
