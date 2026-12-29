# Foundations 1.1: what an AI agent is. Checked against Russell and Norvig, Artificial Intelligence: A Modern Approach
# (an agent perceives its environment through sensors and acts on it through actuators), Anthropic "Building effective
# agents" (December 2024: agents are systems where LLMs dynamically direct their own processes and tool usage, workflows
# follow predefined code paths), the SAE J3016 levels of driving automation (0 to 5) used as an everyday comparison,
# and the Linux Foundation press release of 9 December 2025 that formed the Agentic AI Foundation (MCP from Anthropic,
# goose from Block, AGENTS.md from OpenAI).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-intro')
K = Kit()

K.code('parts', r'''
# The six parts of an agent in about 30 lines. The "model" is scripted, so this runs anywhere without a key.
goal = "Book the cheapest train from Pune to Mumbai on Friday"

seats = {"Deccan Express": 420, "Intercity": 375, "Pragati": 390}     # the environment: made up fares
booked = []

def search_trains(day):                    # tool 1: look, change nothing
    return dict(seats)

def book_ticket(train):                     # tool 2: changes the world, so it needs a yes
    booked.append(train)
    return "booked " + train

tools = {"search_trains": search_trains, "book_ticket": book_ticket}

def model(memory):                          # the brain: decides the next step from what it has seen
    if not memory:
        return ("search_trains", {"day": "Friday"})
    fares = memory[-1][2]
    if isinstance(fares, dict):
        cheapest = min(fares, key=fares.get)
        return ("book_ticket", {"train": cheapest})
    return ("final", "Done: " + memory[-1][2])

memory, LIMIT = [], 5                       # the harness: a loop, a step limit and an approval rule
for step in range(1, LIMIT + 1):
    action, arg = model(memory)
    if action == "final":
        print("final answer:", arg)
        break
    if action == "book_ticket":
        print("ask the human: may I book", arg["train"], "? -> yes")
    result = tools[action](**arg)
    memory.append((action, arg, result))
    print("step", step, action, arg, "->", result)
print("world now has bookings:", booked)
''')

K.code('levels', r'''
# How much does the human do, and how much does the AI do? A simple score for five levels of autonomy.
levels = [
    ("0 chat", "answers one message, no tools"),
    ("1 assistant", "uses one tool when asked"),
    ("2 workflow", "follows steps fixed in code"),
    ("3 agent with approval", "plans its own steps, asks before risky ones"),
    ("4 autonomous agent", "plans and acts alone inside strict limits"),
]
for name, what in levels:
    level = int(name[0])
    ai_share = level * 25                    # 0, 25, 50, 75, 100 percent of the decisions
    bar = "#" * (ai_share // 10)
    print(f"{name:24} {bar:10} AI decides {ai_share:3}%  ({what})")
''')

TS_PARTS = r'''
// The same six parts in TypeScript. The types make each part easy to see.
type Action = { tool: string; args: Record<string, string> } | { final: string };
type Tool = (args: Record<string, string>) => string;

const fares: Record<string, number> = { "Deccan Express": 420, Intercity: 375, Pragati: 390 };

const tools: Record<string, Tool> = {
  search_trains: () => JSON.stringify(fares),
  book_ticket: (a) => "booked " + a.train,
};

function model(memory: string[]): Action {
  if (memory.length === 0) return { tool: "search_trains", args: { day: "Friday" } };
  if (memory.length === 1) {
    const all = JSON.parse(memory[0]) as Record<string, number>;
    const cheapest = Object.keys(all).reduce((a, b) => (all[a] <= all[b] ? a : b));
    return { tool: "book_ticket", args: { train: cheapest } };
  }
  return { final: "Done: " + memory[memory.length - 1] };
}

const memory: string[] = [];
for (let step = 1; step <= 5; step++) {
  const act = model(memory);
  if ("final" in act) {
    console.log("final answer:", act.final);
    break;
  }
  const result = tools[act.tool](act.args);
  memory.push(result);
  console.log(`step ${step}: ${act.tool} -> ${result}`);
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What an AI agent is', f'''
<h3>A question and an errand</h3>
<p>It is Thursday evening. You ask your sister, &ldquo;Which trains go to Mumbai tomorrow?&rdquo; She looks at her telephone and says, &ldquo;There are three.&rdquo; That was a question. It took ten seconds, she said something, and then it was over. Whether you now go to Mumbai or not is your own affair.</p>
<p>Now imagine that you say something else to her. &ldquo;Please get me to Mumbai tomorrow, as cheaply as possible, but I have to be there by noon.&rdquo; She nods and begins. She looks up the trains. There are three. The cheapest arrives at two, so that one is out. The second is full. She looks at the third, it has seats left, but it costs 80 rupees more than you had said. She calls you, &ldquo;Is that all right?&rdquo; You say yes. She books it, sees that the payment did not go through, tries again with the other card, and sends you the ticket. An hour later you get a message: &ldquo;Platform changed to 4.&rdquo;</p>
<p>You did not tell her about any of these steps. You did not even know that they would be needed. You named a goal, and she found the way to it by herself, step by step, and at each step she looked at what had come out of the one before.</p>
<p>The first was a question. The second was an errand. This is the entire difference between a chatbot and an AI agent.</p>
<h3>Taking the errand apart</h3>
<p>Look at what your sister needed in order to be able to do this. She had to understand what you wanted. She had to be able to do something, look things up, pay, telephone. She had to see the result of each step. She had to remember what she had already found out, otherwise she would have looked at the full train three times. And she had to know when it was finished, and when she had to ask.</p>
<p>If you take one of these away, it collapses. If she can only talk and has no telephone, she can give you advice, and you have to do it yourself. If she does not look at the results, she books a train that is full. If she does not know when to stop, she is still comparing prices at midnight.</p>
{wwh('An AI agent is a language model that works towards a goal in a loop: it decides a step, uses a tool, looks at the result, and repeats until the goal is met or it must stop.',
     'Many real jobs need several steps whose order is not known in advance, such as booking, researching, fixing code or answering a customer with their real account data. One reply cannot do that.',
     'Give a model a goal, tools and rules. Plain code, called the harness, runs the loop: it sends the conversation to the model, runs the tools it asks for, and returns the results.')}
<h3>What is inside an AI agent</h3>
<p>At the core of today&rsquo;s agents is a large language model, the same kind of model that is behind the chat assistants. A language model reads a text and writes how it could go on. By itself it can do nothing else. It has never booked a train. It cannot see your calendar. It produces text.</p>
<p>An agent puts something round this model. It gives it tools, that is, small programs that it may ask for. It gives it a loop, so that after each step it is asked again, &ldquo;And now?&rdquo; And it gives it a goal. The company Anthropic, which makes the Claude models, describes it like this: an agent is a system in which the model itself directs how it proceeds and which tools it uses.</p>
<p>The word is older than all of this. In the textbook by Russell and Norvig, with which generations of students have learned about artificial intelligence, an agent is anything that perceives its surroundings and acts on them. A thermostat is one already. It feels that it is cold, and switches on the heating. Between a thermostat and your sister there is of course a whole world. But the pattern is the same: look, decide, act, and look again.</p>
{versus('Chatbot, assistant with tools, and agent', ['', 'Chatbot', 'Assistant with a tool', 'Agent'], [
    ['Input', 'One message', 'One request', 'A goal'],
    ['Steps', 'One reply', 'One tool call, then a reply', 'Many, chosen as it goes'],
    ['Who picks the next step', 'Nobody, it just answers', 'Mostly fixed', 'The model, at run time'],
    ['Can change things in the world', 'No', 'A little', 'Yes, through its tools'],
    ['Example', 'Explain photosynthesis', 'What is the weather in Delhi', 'Plan and book a weekend trip within 5,000 rupees']],
    'An agent is not a smarter chatbot. It is a chatbot given a loop, tools and a goal.')}
<h3>The three columns, with one example</h3>
<p>Read the table from the left to the right, and imagine the same person each time, who wants to go away for the weekend.</p>
<p>The chatbot says, &ldquo;In October Goa is beautiful, and it is less crowded than in December.&rdquo; This is helpful, and nothing in the world has changed because of it. The assistant with a tool can look something up when you ask for it: &ldquo;On Saturday it will be 31 degrees in Goa.&rdquo; It took one step, and you decided which one. The agent gets, &ldquo;A weekend for two, no more than 5,000 rupees,&rdquo; and works on it. It looks at trains, then at rooms, notices that both together are too expensive, tries a different place, and comes back with a suggestion.</p>
<p>The most important row is the third: who chooses the next step? With the chatbot nobody does. With the assistant it is mostly you. With the agent it is the model, while the thing is running. From this everything else in this subject follows, the beautiful part and the dangerous part. Somebody who chooses their own steps can find ways that you would never have thought of. They can also choose a wrong one.</p>
{scene('a new office assistant on their first day', '<p>You tell a new assistant “arrange a team lunch for Friday”. Nobody gives them a script. They check the calendar, count who is free, ring two restaurants, compare menus and prices, ask you to approve the booking, then send the invite. Every step depends on what the step before found out. That is exactly the shape of an AI agent’s work.</p>')}
<h3>Where the comparison with a person stops</h3>
<p>It is tempting to imagine an agent as a small person. Be careful with this. Your sister has known you for years. She knows that you get sick on buses, although you did not mention it. She would never buy a ticket for 40,000 rupees only because it was technically the only one left. She would find that odd.</p>
<p>A model does not find anything odd by itself. It knows only what is in its text. If it does not say there that you get sick on buses, it will book the bus. If there is no limit there, there is none. Whatever is obvious to a person has to be written down here, or built into the program around it. A large part of the work with agents consists of writing down obvious things.</p>
''', kw=['AI agent', 'agentic AI', 'goal', 'loop', 'tools', 'Russell and Norvig', 'chatbot vs agent'])

K.lesson('parts', 'The six parts of every agent', f'''
<h3>What belongs to a food stall</h3>
<p>Somebody opens a food stall at the market. What does she need? A goal: by the evening everybody should be fed, and there should be more money in the till than in the morning. A head that decides what comes next. Hands and tools: a pan, a knife, a gas flame. A world in which all this happens, with customers, rain and an empty gas bottle. A few fixed rules that are always true, whatever she happens to feel like: hands are washed after touching money, the flame is off before she goes away, at 22:00 it is over. And a memory: who has already paid, and what is still in the pan.</p>
<p>If you go through any agent in the world, from a script with thirty lines to a system that repairs programs for hours, you find these six things. They only have different names.</p>
<p>The goal is what you want. The model is the head. The tools are the hands. The environment is the market. The harness is the set of fixed rules, and memory is memory.</p>
{viz('agparts')}
<h3>Watch the agent being put together</h3>
<p>In the animation you type in a goal, and the agent is built up piece by piece. Leave the train ticket there at first, and go through the steps slowly.</p>
<p>In the second step the model appears. Read the sentence: on its own it can only write text. In the third come the tools, and here you see that one of them has a remark: book_ticket needs your yes. This is not something that the model decided. Somebody laid it down. In the fourth comes the world, a booking page. And in the fifth comes the harness, with the sentence that it stops after 12 steps.</p>
<p>Now take the suggestion with the failing test. The goal is a different one, and look at what changes: suddenly there are tools for reading and changing files, and the world is a folder with code. The loop has remained the same. Take the third one, with the e-mails. Again different tools, again the same loop. This is an important insight. If you have built one agent, you have basically built all of them. What you change from one job to the next are the tools and the rules.</p>
<h3>What the word harness means</h3>
<p>The word is not a familiar one, so let us stay with it for a moment. A harness is the thing that a horse wears when it pulls a cart. It does not make the horse stronger. It makes sure that the strength goes in the right direction, that the cart comes along, and that somebody can hold on to the reins.</p>
<p>With agents the harness is ordinary program code. It is not artificial intelligence. It sends the text to the model. It reads what comes back. If the model writes, &ldquo;I would like to use search_trains,&rdquo; the harness carries it out. The model itself cannot carry out anything. It can only ask. This is one of the most important sentences in the whole subject: the model asks, the harness acts. Every safety measure in the coming chapters makes use of the fact that there is somebody in between.</p>
{run('parts')}
<h3>Reading what happened</h3>
<p>This small program contains all six parts in about thirty lines. Instead of a real model there is a small function in it that pretends to be one. This has an advantage. It always does the same thing, and it costs nothing.</p>
<p>In the first step the agent wants to search. The answer: Deccan Express 420, Intercity 375, Pragati 390. This result goes into the memory. In the second step the model looks into the memory, finds the smallest number, and wants to book the Intercity. But before this there is a line that comes from the harness: &ldquo;ask the human: may I book Intercity? -> yes&rdquo;. Only then is it booked.</p>
<p>The last line is the one that many people overlook. It says, &ldquo;world now has bookings: [&rsquo;Intercity&rsquo;]&rdquo;. Something in the world is different from before. With a chatbot there is no such line. And because there is one here, you have to think about everything that follows in this subject: about permission, about mistakes, and about what happens if somebody books twice.</p>
{table(['Part', 'What it is', 'In the train example'], [
    ['Goal', 'What you want done, in plain words', 'Cheapest train Pune to Mumbai on Friday'],
    ['Model', 'The language model that picks the next step', 'Decides to search, then to book the cheapest'],
    ['Tools', 'Functions the model may ask to run', 'search_trains, book_ticket'],
    ['Environment', 'The real system the tools act on', 'The booking website and its seats'],
    ['Harness', 'Code that runs the loop, checks and limits', 'Five step limit and a yes before booking'],
    ['Memory', 'What is kept between steps and sessions', 'The list of past steps and results']])}
<p>In the table each part stands once more with the example of the train. Cover the right-hand column with your hand and fill it in for a goal of your own, for example, &ldquo;Water my plants while I am on holiday.&rdquo; If you cannot fill in one of the rows, you have found what is still missing in your plan.</p>
{note('The model never runs a tool itself. It only writes a request such as “please call book_ticket with Intercity”. Your harness decides whether to run it. That is where safety lives.', 'tip')}
''', kw=['agent parts', 'model', 'tools', 'environment', 'harness', 'memory', 'goal'])

K.lesson('autonomy', 'Levels of autonomy', f'''
<h3>Learning to drive</h3>
<p>On your first driving lesson the instructor sits next to you, and you do everything. In a modern car there are helpers. One keeps the distance to the car in front. Another keeps you in the lane. For a few years there have been cars that drive by themselves on certain roads, and you may take your hands off the wheel, but you have to be ready at any moment. And in some cities there are taxis in which nobody sits at the front at all.</p>
<p>For this there is an official scale from 0 to 5, the standard J3016 by the organisation SAE. It does not say, &ldquo;5 is good and 0 is bad.&rdquo; It says who is responsible for what. And this is exactly what you want to know when you sit in such a car: do I have to watch now, or may I read?</p>
<h3>The same scale for AI</h3>
<p>With AI systems you can ask the same question. How many of the decisions does the machine make, and how many do you make?</p>
{run('levels')}
<p>The program draws five levels as bars. The percentages are simple steps of 25 and not a measurement. They are only supposed to show that something is being shifted. At the very bottom somebody answers a question. At the very top something works through the whole night, and in the morning you read what it has done.</p>
{table(['Level', 'What the AI does', 'What the human does', 'Everyday example'], [
    ['0 Chat', 'Answers one message', 'Everything else', 'Asking for a recipe'],
    ['1 Assistant', 'Calls one tool when asked', 'Decides every step', 'What is my bank balance'],
    ['2 Workflow', 'Fills in fixed steps', 'Designs the steps in code', 'Every new invoice is read, checked and filed'],
    ['3 Agent with approval', 'Plans and acts, pauses for a yes', 'Approves risky steps', 'A coding agent that asks before it pushes'],
    ['4 Autonomous agent', 'Plans and acts alone', 'Sets limits and reviews logs', 'A nightly agent that triages new bug reports']])}
<h3>Going up the stairs with one example</h3>
<p>Let us take invoices that arrive by e-mail in a small company, and climb up.</p>
<p>Level 0: you copy the invoice into a chat and ask, &ldquo;What does this say?&rdquo; It explains it to you. You do everything else.</p>
<p>Level 1: you say, &ldquo;Look up whether we have already paid this supplier this month.&rdquo; It looks it up in the system, once, because you asked.</p>
<p>Level 2: your program does the following with each invoice, always the same: read it, check the sum, file it. At one point it calls a model to read the text. The order is fixed. The model has no say in it. This is a workflow.</p>
<p>Level 3: you say, &ldquo;Take care of the incoming invoices.&rdquo; It reads them, notices that one is missing an order number, looks for the order in the e-mails, finds it, and prepares the payment. Then it stops and asks, &ldquo;May I pay 42,000 rupees to Sharma Papers?&rdquo;</p>
<p>Level 4: it does not ask any more. It pays by itself, up to an amount that you have fixed, and writes everything down.</p>
<h3>Higher is not better</h3>
<p>It is tempting to think that you should get to level 4 as quickly as possible. It sounds the most modern. But think about it: which level would you choose for your own money?</p>
{fx('Choose the lowest level that works', 'risk grows with the number of decisions the AI makes alone', 'More autonomy means more steps where an error can slip through. Add it only when it clearly pays.', key=True)}
<p>The rule in the box can be explained with a simple calculation. Suppose that an agent makes a wrong decision in one out of a hundred cases. At level 1 it makes one decision per task, and you are standing next to it. At level 4 it may make 30 per task, with nobody next to it, and 200 tasks per night. That is 6,000 decisions, and 60 of them are wrong. In the morning you have to find them first.</p>
<p>So start at the lowest level that does the job. In most companies that is level 2. If you notice there that the fixed steps do not suffice for certain cases, go up to 3, for these cases. And only when at level 3 you have pressed &ldquo;Yes&rdquo; 500 times without ever having had to say &ldquo;No&rdquo; should you think about 4. Trust is something that is earned. This is true for new colleagues, and it is true here.</p>
''', kw=['autonomy levels', 'SAE J3016', 'human in the loop', 'workflow', 'autonomous agent'])

K.lesson('around', 'Agents around you today', f'''
<h3>The helpers that you already know</h3>
<p>You may have used an agent already without having called it that. It is worth looking around for a moment, since each kind has solved a problem that you will have too.</p>
{table(['Kind of agent', 'What it does', 'Tools it uses', 'What keeps it safe'], [
    ['Coding agent', 'Reads code, edits files, runs tests until they pass', 'read_file, edit_file, run_command', 'A sandbox, tests as the judge, a human reviews the change'],
    ['Research agent', 'Searches and reads many pages, writes a cited report', 'web_search, fetch_page', 'Citations, source checks'],
    ['Support agent', 'Answers customers with their real account data', 'lookup_order, refund (with rules)', 'Business rules in code, hand over to a person'],
    ['Browser or computer use agent', 'Clicks and types on screens like a person', 'screenshot, click, type', 'A separate browser profile, approval for purchases'],
    ['Data agent', 'Writes and runs SQL or Python to answer questions', 'run_sql (read only), run_python', 'Read only access, a sandbox']])}
<h3>Four of them, looked at closely</h3>
<p>A coding agent is given, &ldquo;The login test fails, please repair it.&rdquo; It reads the project, finds the place, changes three lines, runs the tests. Red. It reads the error message, changes something else. Green. What is so good about this? There is a referee. The tests say, without any doubt, whether it has worked. This is the reason why agents became useful in programming first. Wherever something can be checked automatically, an agent can correct itself.</p>
<p>A research agent gets a question and reads for half an hour. 60 pages, some of them good and some nonsense. In the end there is a report. Here there is no referee. Nobody rings a bell if a sentence is wrong. So people take a different way: next to each claim it has to say where it comes from. You can check it, at least for the sentences that matter.</p>
<p>A support agent talks to customers. Somebody writes, &ldquo;My parcel has not arrived, I want my money back.&rdquo; It looks up the order. According to the rules, money is refunded up to 2,000 rupees if the parcel is ten days late. Where are these rules? Not in the head of the model, but in the code of the tool. The tool itself refuses to pay out more, however nicely the customer asks for it. And if things become difficult, the agent passes the conversation on to a person.</p>
<p>An agent that operates a computer looks at pictures of the screen and clicks. It is slow and makes mistakes, but it can use programs for which nobody has ever built an interface. It gets its own browser in which none of your accounts are open. Then it can do no harm there.</p>
<p>In all four, look at the last column of the table. The question is never, &ldquo;How clever is the model?&rdquo; It is always, &ldquo;What happens if it is wrong?&rdquo; Good agents are built from this question.</p>
<h3>From the demonstration to the craft</h3>
<p>In December 2025 something happened that sounds dry and yet says a great deal. The Linux Foundation, which also looks after the operating system Linux, founded the Agentic AI Foundation. Companies that are competitors gave it things that they had built: Anthropic the Model Context Protocol, Block the agent goose, and OpenAI the format AGENTS.md.</p>
<p>When competitors agree on common plugs, a matter is no longer a fashion. It was the same with electricity. At first each city had its own voltage and its own sockets. Only when there was a standard could somebody build a toaster that works everywhere. You will get to know these plugs in the third part of this subject.</p>
{see('genai', 'ga-agent', 'The agent loop in the Generative AI subject', 'A shorter first look at agents. This subject goes much deeper.')}
''', kw=['coding agent', 'research agent', 'support agent', 'computer use', 'Agentic AI Foundation', 'goose', 'AGENTS.md'])

K.lesson('ts', 'The same agent in TypeScript', f'''
<h3>The same recipe in another language</h3>
<p>A recipe for dal remains the same recipe, whether it is written in Hindi or in Spanish. The order, the ingredients and the pitfalls are the same. If you understand it in one language, you will find your way in the other.</p>
<p>Agents are mostly built in two languages, Python and TypeScript. The reason is simple. All the large providers of models offer a finished package for both. In the company that you will work in, you will probably find one of them.</p>
{tsrun('agent_parts', TS_PARTS, {2: 'An Action is either a tool call or a final answer. TypeScript checks every branch.', 5: 'The environment: made up fares.', 7: 'Tools are plain functions keyed by name.', 12: 'The model stand in decides from memory, like a real model would.', 23: 'The harness loop with a step limit of 5.', 25: '"final" in act narrows the type to the final answer.', 29: 'Run the tool and remember the result.'})}
<h3>What the types show</h3>
<p>You do not have to know TypeScript in order to get something out of this program. Look at the line with Action. It says: an action is either a tool call or a final answer, and there is no third possibility. This is a sentence about agents, and it is written into the program in such a way that the computer watches over it. If somebody later on forgets to deal with one of the two cases, the program does not even start.</p>
<p>Then look for the five. It is the step limit. Even in this tiny example there is one. Get used to the idea that an agent without a limit is not an unfinished agent. It is a broken one.</p>
<p>Compare the output with the one of the Python program. The same train, the same price, the same question in between. If two programs in different languages do exactly the same thing, you can be certain that you have understood the idea and have not merely learned a language.</p>
{note('Real SDK code for both languages comes in Foundations 3.1, once your lab is set up. Until then every program uses a scripted model, so it runs anywhere for free.', 'tip')}
''', kw=['TypeScript agent', 'union types', 'Node', 'Code Playground'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>An agent is an AI that keeps working on a goal, step by step, using tools.</p>',
    '<p>An agent has six parts: goal, model, tools, environment, harness and memory. You can build one with a loop.</p>',
    '<p>Pick the right level of autonomy, put approvals and limits in the harness, and measure success on many tasks.</p>',
    '<p>Design agent systems end to end: tool interfaces, context and memory, evaluation suites and security against injected instructions.</p>')}
{grow('Explain an agent with an everyday job.', 'Build the six parts in Python or TypeScript.', 'Choose autonomy and safety rules for a real product.')}
<h3>A second example: the housekeeper</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Let us go through everything once more with a completely different picture, and this time you do the assigning.</p>
<p>A family with two children employs a housekeeper, Mr Alvarez. On the first day the mother says, &ldquo;Please make sure that there is something warm on the table at six.&rdquo; This is the goal. She does not say what, and she does not say how.</p>
<p>Mr Alvarez looks into the fridge. There are eggs, half a cabbage and no rice. He thinks of something. For this he needs rice. He goes shopping with the household purse. In it are 500 rupees. When he comes back, one of the children says that they have been allergic to eggs since last week. So he starts again. At ten to six he notices that the gas is empty. He could now order a new bottle for 1,100 rupees. He is not allowed to spend that much without asking. So he calls. The mother says yes. At twenty past six they eat.</p>
<p>Now find the six parts. The goal: something warm at six. The model: the head of Mr Alvarez. The tools: hands, stove, purse, telephone. The environment: the kitchen, the shop, the children. Memory: that there is no rice, that one child is allergic. And the harness? These are the rules of the house, which he did not invent. No more than 500 rupees. Ask before that. At seven it is over, whether the food is ready or not.</p>
<p>And now three questions. What would have happened if he had not looked at the results? He would have served eggs. What if he had no memory? In the evening he would have asked for the third time whether anybody was allergic. And what if the purse had been open, without a limit? Probably nothing. For 200 days, nothing. On the 201st somebody rings at the door and sells him a very good carpet.</p>
<p>This is why there are limits. They are not there because Mr Alvarez is stupid. They are there because even clever people have one bad day in 200, and because one does not know beforehand which one it will be.</p>
<h3>A wrong belief</h3>
<p>&ldquo;An agent is a chatbot with a better model.&rdquo; If you take the best model in the world and only let it chat, it remains a chatbot. If you take a small, cheap one and give it a loop, two tools and a goal, you have an agent. What makes the difference is what is built around it. This is good news for you. You cannot improve the model. But everything around it is ordinary engineering, and you can learn it.</p>
{lab('Spot the agent', 'Pick three apps you use every day, such as a maps app, a shopping app and a mail app. For each, write down one feature that is a chatbot, one that is a fixed workflow, and one that could be an agent. For the agent, list its goal, tools, environment and one step that should always need your yes.')}
''', kw=['beginner', 'expert', 'learning path'])

K.lesson('recap', 'Chapter summary', f'''
<p>Watch yourself tomorrow while you are doing an errand that you do not do every day, for example sending a parcel to another country. Write down each step, and next to it what you looked at in order to decide on the next one. At the end mark the steps that you could have written down beforehand, and those that you only came across on the way. If nearly all of them were known beforehand, a fixed procedure would have been enough. If you were surprised three times, you were an agent.</p>
{recap([
    '<b>Agent</b>: a model that works towards a goal in a loop, choosing steps and using tools until done or stopped.',
    '<b>Six parts</b>: goal, model, tools, environment, harness and memory. The model only asks, the harness runs.',
    '<b>Autonomy levels</b>: chat, assistant, workflow, agent with approval, autonomous. Pick the lowest that works.',
    '<b>Today</b>: coding, research, support, browser and data agents. The Agentic AI Foundation (December 2025) looks after MCP, goose and AGENTS.md.',
    '<b>Languages</b>: Python and TypeScript have official SDKs from every major model company.'],
    'Foundations 1.2: the agent loop and the harness, step by step.')}
{files('Two tasks: run a scripted agent with an approval rule, and score the autonomy of a design.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What turns a chatbot into an agent?', ['A bigger model', 'A loop, tools and a goal', 'A nicer voice', 'Longer answers'], 1, 'Think of a job, not a question.', 'An agent keeps choosing and taking steps with tools until the goal is met.')
K.quiz('e', 'Which part of an agent actually runs a tool?', ['The model', 'The harness, your own code', 'The user', 'The tool runs itself'], 1, 'The model only writes a request.', 'The harness reads the request, checks it and runs the function.')
K.quiz('e', 'In the train example, what is the environment?', ['The model', 'The booking website and its seats', 'The step limit', 'The goal'], 1, 'The world the tools touch.', 'Tools act on the environment.')
K.quiz('e', 'Which of these is a goal rather than a question?', ['What is 2 + 2', 'Plan and book a weekend trip within 5,000 rupees', 'Who wrote Gitanjali', 'Define gravity'], 1, 'Needs several steps.', 'Booking a trip needs search, comparison and action.')
K.quiz('m', 'Why choose the lowest level of autonomy that works?', ['It looks simpler', 'Each extra decision by the AI is another place an error can slip through', 'Higher levels are illegal', 'Models cannot plan'], 1, 'Risk grows with decisions.', 'Less autonomy means fewer unchecked steps and lower cost.')
K.quiz('m', 'Which step should need a human yes?', ['Searching for trains', 'Paying for a ticket', 'Reading a fare', 'Counting seats'], 1, 'Can it be undone easily?', 'Payments, deletes and sending messages change the world.')
K.quiz('m', 'Where does the classic definition “an agent senses its environment and acts on it” come from?', ['SAE J3016', 'Russell and Norvig’s AI textbook', 'The MCP specification', 'A2A'], 1, 'A famous textbook.', 'Artificial Intelligence: A Modern Approach.')
K.quiz('m', 'Which projects started the Agentic AI Foundation in December 2025?', ['React, Vue, Svelte', 'MCP, goose and AGENTS.md', 'Python, Java, Go', 'Docker, Kubernetes, Helm'], 1, 'Anthropic, Block and OpenAI gave one each.', 'MCP from Anthropic, goose from Block, AGENTS.md from OpenAI.')
K.quiz('h', 'A workflow and an agent both call tools. What is the key difference?', ['Workflows are slower', 'In a workflow your code fixes the steps, in an agent the model picks them at run time', 'Agents never call tools', 'Workflows need no model'], 1, 'Who decides the order?', 'Anthropic’s definition: predefined code paths against model directed steps.')
K.quiz('h', 'Most of an agent engineer’s work goes into', ['Training the model', 'Tools, harness, context and evaluation', 'Choosing colours', 'Writing longer prompts only'], 1, 'The model is usually bought.', 'Reliability comes from tool design, checks, limits and tests.')
K.quiz('x', 'Interview: a manager asks for “an autonomous agent” to approve refunds. What do you propose first?', ['Full autonomy at once', 'A level 2 or 3 design: fixed rules in code for clear cases, the agent drafts, a human approves the rest, then widen autonomy as measured accuracy grows', 'No AI at all', 'A bigger model'], 1, 'Earn autonomy with data.', 'Start low, measure, then raise autonomy where it is proven safe.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent made 6 tool calls and 7 model calls to finish a task. How many calls in total?', '13', 'Add both kinds.', ['Tool calls: 6.', 'Model calls: 7.', eq('6 + 7 = 13 calls')], check=13)
K.calc('e', 'Out of 40 test goals, an agent finished 30. What percent is that?', '75', 'Finished over total, times 100.', ['30 / 40 = 0.75.', 'Times 100.', eq('75%')], check=75)
K.calc('m', 'Level 3 of 4 means the AI makes 75% of decisions. A task has 20 decisions. How many does the human make?', '5', 'The rest are human.', ['AI makes 0.75 &times; 20 = 15.', 'Human makes 20 &minus; 15.', eq('5 decisions')], check=5)
K.calc('m', 'Each model call costs 0.004 dollars and each tool call 0.001 dollars. An agent used 8 model calls and 7 tool calls. Total in dollars?', '0.039', 'Two parts.', ['Model: 8 &times; 0.004 = 0.032.', 'Tools: 7 &times; 0.001 = 0.007.', eq('0.039 dollars')], check=0.039)
K.calc('h', 'Each step is right with chance 0.9. What is the chance that 5 steps are all right? Give 4 decimals.', '0.5905', 'Multiply the chances.', ['0.9<sup>5</sup>.', '0.9 &times; 0.9 = 0.81, &times; 0.9 = 0.729, &times; 0.9 = 0.6561, &times; 0.9.', eq('0.59049, about 0.5905')], check=0.5905, tol=0.00005)
K.calc('h', 'A human approves 1 risky step out of every 10 steps and each approval takes 30 seconds. How many minutes of human time does a 200 step job need?', '10', 'Count approvals first.', ['200 / 10 = 20 approvals.', '20 &times; 30 s = 600 s.', eq('600 s = 10 minutes')], check=10)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('approve', 'e', 'An approval rule in the harness',
         '<p>Write <code>run(plan, risky, approve)</code>. plan is a list of tool names the model wants to run in order. risky is a set of names that need a yes. approve(name) returns True or False. Run each step: a safe step is added to "done". A risky step is added to "done" only if approve(name) is True, otherwise the run stops and "stopped_at" is that name. Return a dict with "done" (list) and "stopped_at" (a name or None).</p>',
         '''
def run(plan, risky, approve):
    # your code here
    pass
''', [('run(["search", "book"], {"book"}, lambda n: True)', {'done': ['search', 'book'], 'stopped_at': None}),
      ('run(["search", "pay", "email"], {"pay", "email"}, lambda n: n != "pay")', {'done': ['search'], 'stopped_at': 'pay'}),
      ('run([], {"x"}, lambda n: False)', {'done': [], 'stopped_at': None})],
         '''
def run(plan, risky, approve):
    done = []
    for name in plan:
        if name in risky and not approve(name):
            return {"done": done, "stopped_at": name}
        done.append(name)
    return {"done": done, "stopped_at": None}
''', 'Loop over the plan and check risky names before you add them.', '<p>This is the core of human in the loop safety in every agent harness.</p>')
K.assign('autonomy', 'm', 'Score a design',
         '<p>Write <code>level(model_picks_steps, uses_tools, needs_approval)</code> that returns the autonomy level 0 to 4 from this chapter: no tools at all gives 0. Tools but the model does not pick steps gives 1 if needs_approval is True (a person drives every call) and 2 otherwise (a workflow). The model picks steps gives 3 if needs_approval is True and 4 otherwise.</p>',
         '''
def level(model_picks_steps, uses_tools, needs_approval):
    # your code here
    pass
''', [('level(False, False, False)', 0), ('level(False, True, True)', 1), ('level(False, True, False)', 2), ('level(True, True, True)', 3), ('level(True, True, False)', 4)],
         '''
def level(model_picks_steps, uses_tools, needs_approval):
    if not uses_tools:
        return 0
    if not model_picks_steps:
        return 1 if needs_approval else 2
    return 3 if needs_approval else 4
''', 'Check tools first, then who picks the steps, then approval.', '<p>Naming the level of a design makes reviews and safety talks much clearer.</p>')

K.must('Agent', 'A model that works towards a goal in a loop, choosing steps and using tools until done or stopped. A chatbot answers once.')
K.must('Six parts', 'Goal, model (brain), tools (hands), environment (world), harness (loop, checks, limits), memory. The model asks, the harness runs.')
K.must('Autonomy', 'Levels 0 chat, 1 assistant, 2 workflow, 3 agent with approval, 4 autonomous. Choose the lowest level that works.')
K.must('Safety lives in the harness', 'Approval for payments, deletes, sends. Step limits. Sandboxed environments. The model can be wrong or tricked.')
K.must('Ecosystem', 'Agentic AI Foundation (Linux Foundation, 9 Dec 2025): MCP (Anthropic), goose (Block), AGENTS.md (OpenAI). Python and TypeScript SDKs everywhere.')

T = K.topic(
    slug='ag-intro', topic='ag-intro', step=(1, 'What agents are', 'ag-f1', 'What an agent is, the loop every agent runs, and when to use one.', 'Foundations'),
    title='What an AI agent is: from chatbot to coworker', short='What an agent is', badge='1.1', minutes=45,
    lead='What makes an AI an agent, the six parts every agent has, levels of autonomy from chat to fully autonomous, the agents you meet today, and the same small agent in Python and TypeScript.',
    desc='AI agent, agentic AI, goal, model, tools, environment, harness, memory, autonomy levels, SAE J3016, human approval, coding agent, research agent, support agent, computer use, Agentic AI Foundation, MCP, goose, AGENTS.md, TypeScript',
    summary='What an agent is, its six parts, autonomy levels and the agents around you, in Python and TypeScript.',
    keywords=['AI agent', 'agent parts', 'autonomy levels', 'harness', 'agentic AI'],
    recap='<p>An agent is a model with a goal, tools and a loop. Your harness runs the tools, asks before risky steps and stops at limits. Pick the lowest autonomy that does the job.</p>',
    added='2026-12-07')
