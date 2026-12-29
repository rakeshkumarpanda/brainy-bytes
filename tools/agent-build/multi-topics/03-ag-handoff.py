# Multi agent 1.3: handoffs and agents as tools. Checked against the OpenAI Agents SDK docs and source
# (openai-agents 0.26.2, 1 December 2026: Agent(handoffs=[...]), handoff(agent, input_filter=...), the tool name
# transfer_to_<agent_name>, handoff_description, handoff_filters.remove_all_tools, prompt_with_handoff_instructions,
# Agent.as_tool for the manager pattern, Runner.run and result.last_agent). The listings were built against that
# version while writing. Running them needs an OpenAI API key.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, setup, lab

chapter('ag-handoff')
K = Kit()

K.code('triage', r'''
# A handoff in miniature: the active agent changes, and the conversation moves with it.
AGENTS = {
    "triage":  {"handles": [], "hands_to": ["billing", "tech"]},
    "billing": {"handles": ["charge", "refund", "invoice"], "hands_to": ["triage"]},
    "tech":    {"handles": ["crash", "login", "error"], "hands_to": ["triage"]},
}

def pick(message):
    words = message.lower().split()
    for name, a in AGENTS.items():
        if any(w.strip(".,!?") in a["handles"] for w in words):
            return name
    return None

history = []
active = "triage"
for msg in ["Hi there", "I got a double charge on order 4521", "Also the app shows an error"]:
    history.append(("customer", msg))
    target = pick(msg)
    if target and target != active and target in AGENTS[active]["hands_to"] + AGENTS["triage"]["hands_to"]:
        print(f"{active} -> transfer_to_{target}")
        active = target
    print(f"  {active} answers: {msg[:30]}")
print("history kept:", len(history), "messages")
''')

K.code('filter', r'''
# A history filter: the next agent gets the customer's words, not the last agent's internal tool calls.
history = [
    {"role": "user", "text": "I was charged twice for order 4521"},
    {"role": "tool_call", "text": "lookup_customer(id=88)"},
    {"role": "tool_result", "text": "{name: Asha, plan: gold, notes: ...}"},
    {"role": "assistant", "text": "Let me pass you to billing."},
    {"role": "tool_call", "text": "transfer_to_billing_agent()"},
]

def remove_tools(items):
    return [h for h in items if h["role"] in ("user", "assistant")]

kept = remove_tools(history)
print("before:", len(history), "items | after:", len(kept), "items")
for h in kept:
    print(" ", h["role"], "->", h["text"])
''')

SDK_HANDOFF = '''import asyncio
from agents import Agent, Runner, handoff, function_tool
from agents.extensions import handoff_filters
from agents.extensions.handoff_prompt import prompt_with_handoff_instructions

@function_tool
def find_charges(order_id: str) -> str:
    """List the card charges for an order."""
    return f"order {order_id}: two charges of 2400 rupees on 3 Dec"

billing = Agent(
    name="Billing agent",
    handoff_description="Payments, double charges, refunds and invoices",
    instructions=prompt_with_handoff_instructions("Solve billing problems. Check the charges before you promise anything."),
    tools=[find_charges],
)
tech = Agent(
    name="Tech agent",
    handoff_description="App crashes, login problems and bugs",
    instructions=prompt_with_handoff_instructions("Help with app problems in short, clear steps."),
)
triage = Agent(
    name="Triage agent",
    instructions=prompt_with_handoff_instructions("Find out what the customer needs and hand off to the right specialist."),
    handoffs=[handoff(billing, input_filter=handoff_filters.remove_all_tools), tech],
)

async def main():
    result = await Runner.run(triage, "I was charged twice for my order 4521")
    print(result.last_agent.name)
    print(result.final_output)

if __name__ == "__main__":
    asyncio.run(main())'''

SDK_ASTOOL = '''from agents import Agent, Runner

billing = Agent(name="Billing agent", instructions="Answer billing questions in two short sentences.")
tech = Agent(name="Tech agent", instructions="Answer app questions in two short sentences.")

manager = Agent(
    name="Support manager",
    instructions="Ask the experts what you need, then write one friendly reply yourself.",
    tools=[
        billing.as_tool(tool_name="billing_expert", tool_description="Ask about charges and refunds"),
        tech.as_tool(tool_name="tech_expert", tool_description="Ask about app problems"),
    ],
)

result = Runner.run_sync(manager, "I was charged twice and the app keeps crashing")
print(result.final_output)'''

TS_PINGPONG = r'''
// Guard against handoff ping pong: two agents passing the customer back and forth forever.
type Name = "triage" | "billing" | "tech";
const wants: Record<Name, Name | null> = { triage: "billing", billing: "tech", tech: "billing" };

function route(start: Name, maxHandoffs: number): string[] {
  const log: string[] = [];
  let active: Name = start;
  for (let i = 0; i < maxHandoffs; i++) {
    const next = wants[active];
    if (next === null) return [...log, `${active} answers`];
    log.push(`${active} -> ${next}`);
    active = next;
  }
  return [...log, `stopped after ${maxHandoffs} handoffs: send to a person`];
}

console.log(route("triage", 4).join("\n"));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Passing work between agents', f'''
<h3>Two ways through a hospital</h3>
<p>You have had an itchy rash for days. At the reception desk of the hospital sits Mrs Lund. She listens to you for a minute and says, &ldquo;This is for the skin clinic. Second floor, Dr Amari.&rdquo; You go up. From now on you talk to Dr Amari. Mrs Lund no longer has anything to do with it. She is already listening to the next person.</p>
<p>Dr Amari looks at it and wants a blood test. Does he send you to the laboratory with the words, &ldquo;They will look after you now&rdquo;? No. He takes a sample, sends it down, gets a sheet of paper back, reads it, and explains it to you. You never see the laboratory. For you there is only Dr Amari.</p>
<p>Both times somebody asked somebody else for help. But something different happened to you. In the first case the person you talk to changed. In the second it remained the same.</p>
<p>With agents the first is called a handoff, handing over. The second is called an agent as a tool.</p>
<h3>What it is about</h3>
<p>As soon as you have several agents with different abilities, this question arises with each request: does the other one take over, or do I only ask them? It decides who has the last word, who sees the history, and who is to blame if the answer is wrong.</p>
{wwh('Two ways for agents to share work: a handoff passes control of the conversation, an agent as a tool answers a question and returns.',
     'Specialists with their own instructions and tools work better than one agent that tries to know everything.',
     'Handoffs for support desks with clear specialists. Agents as tools for a manager that combines several experts into one reply.')}
{scene('the hospital front desk', '<p>At a hospital the front desk listens, then sends you to the right department: skin, bones or eyes. You now talk to that doctor, not the desk. That is a handoff. But when your doctor needs an X ray, they do not send you away for good. They ask radiology, get the report back, and explain it to you themselves. That is an agent used as a tool.</p>')}
{viz('aghandoff')}
<h3>The same sentence, two ways</h3>
<p>In the animation somebody writes, &ldquo;I was charged twice for my order 4521.&rdquo; The first agent is called triage. This word comes from medicine and means sorting: who has to go where? In the first setting it hands over. Watch how the conversation moves to the agent for billing, and that this one then answers directly.</p>
<p>Now take the third suggestion. The same sentence, but triage keeps control. It asks the billing agent a question, gets an answer, and writes to the customer itself.</p>
<p>Read the two final answers and ask yourself what the customer notices. With the first they are talking to somebody who knows all about bills and can answer the next question immediately. With the second they are talking to the same person as before, and each question about the bill takes a detour.</p>
<p>Then type in something that belongs to two departments: &ldquo;I was charged twice, and the app crashes as well.&rdquo; See what triage does with it. This is the difficult case, and you will come across it again further down.</p>
''', kw=['handoff', 'agent as tool', 'triage', 'specialist', 'transfer'])

K.lesson('how', 'A handoff is just a tool call', f'''
<h3>A button on the telephone</h3>
<p>On the telephone at the reception there is a row of buttons. &ldquo;Skin clinic.&rdquo; &ldquo;Eyes.&rdquo; &ldquo;X-ray.&rdquo; If Mrs Lund presses one of them, the call is transferred. For her it is a movement of the hand like any other, like picking up a pen.</p>
<p>For a model, too, handing over is nothing special. It is a tool. In its list, next to &ldquo;look up order&rdquo;, there is also &ldquo;transfer_to_billing_agent&rdquo;. There is a description next to it: &ldquo;For questions about bills, double charges and refunds.&rdquo; The model reads this, thinks, and calls it as it would call any other tool. The only thing that is special is what the program then does. It does not carry out a function. It changes who is speaking next.</p>
{run('triage')}
<h3>Following the conversation line by line</h3>
<p>&ldquo;Hi there&rdquo;. Triage answers this itself. There is nothing to be handed over.</p>
<p>Then: &ldquo;I got a double charge on order&rdquo;. Triage calls transfer_to_billing. From now on billing is the active one, and it answers.</p>
<p>The third message: &ldquo;Also the app shows an error&rdquo;. Look at who hands over now. It is billing, and it hands over to tech. Triage does not come into it any more. If you want billing to be able to do this, then this button has to be on its telephone. It is easy to forget this. Then billing would have to try to explain a crash with its knowledge of bills.</p>
<p>And at the end: &ldquo;history kept: 3 messages&rdquo;. All three agents looked at the same conversation. For the customer it was one single one.</p>
{see('agents', 'ag-tools', 'Tool use: designing tools', 'Handoff names and descriptions follow the same rules as any tool.')}
<h3>The description decides</h3>
<p>Since a handoff is a tool, everything from the chapter on tools applies. If it says &ldquo;Billing agent&rdquo;, triage has to guess what counts as billing. Is a voucher a bill? Is a subscription? Write down when, and also when not: &ldquo;Not for questions about where a parcel is. This is delivery.&rdquo; Most wrong transfers are not a mistake of the model. There were two buttons with nearly the same label.</p>
<h3>Writing a label that works</h3>
<p>Let us improve a button together. The first version:</p>
<p>&ldquo;Billing agent.&rdquo;</p>
<p>A message arrives: &ldquo;My voucher does not work.&rdquo; Is this billing? Triage tosses a coin. The second version:</p>
<p>&ldquo;For questions about bills, double charges and refunds.&rdquo;</p>
<p>Better. But the voucher still does not appear. And what about, &ldquo;Cancel my subscription, I am paying too much&rdquo;? The third version:</p>
<p>&ldquo;Use when the customer asks about an amount of money: bills, double charges, refunds, vouchers that are not accepted, the price of a subscription. Do not use for: where is my parcel (delivery), the app shows an error (tech), cancelling a subscription without a question about money (account).&rdquo;</p>
<p>It has become three times as long, and it answers the questions that really come. You can only write it if you have read real messages. Take 50 from the last week, sort them by hand, and pay attention to the ones at which you hesitated yourself. These belong on the label, with an example.</p>
<p>Then test it. 30 messages, of which you know where they belong, and count. If 27 arrive at the right desk, look at the three. Usually it is not three different problems but one.</p>
''', kw=['transfer_to', 'tool call', 'active agent', 'description'])

K.lesson('history', 'What history should move with a handoff', f'''
<h3>&ldquo;Tell me again from the beginning&rdquo;</h3>
<p>You have probably been through this. You call somewhere, explain everything for ten minutes, are transferred, and a new voice says, &ldquo;Good morning, how can I help you?&rdquo; Everything from the beginning.</p>
<p>The opposite also exists. The new voice says, &ldquo;I see that my colleague looked at your account and noticed that you were late with a payment in 2019.&rdquo; You only wanted to know why something was charged twice.</p>
<p>What should be passed on when somebody takes over? Not nothing and not everything.</p>
{run('filter')}
<h3>From five to two</h3>
<p>Before the handover there are five entries in the history. Two of them are what was said: the question of the customer and triage&rsquo;s sentence, &ldquo;Let me pass you to billing.&rdquo; The other three are internal: triage looked up the customer, got a large record back, and pressed the transfer button. After the filter two are left.</p>
<p>There are three reasons for this. First, space. A customer record can have 3,000 tokens, and billing does not need most of it. Second, confidentiality. If the agent for technology does not need to know what somebody has bought, then it should not see it. Third, confusion. If a model sees in the history that tools were called that it does not have itself, it sometimes tries to call them too.</p>
{note('Pass only what the next agent needs. Less context is cheaper, clearer and safer, especially when agents have different permissions.', 'tip')}
<h3>What may be missing</h3>
<p>A filter can also take away too much. If triage found out the number of the order and it was only in a tool result, then it is gone now, and billing asks for it. The customer is annoyed.</p>
<p>A good way out is a slip of paper for the handover. When it hands over, triage writes two sentences: &ldquo;Customer 881, order 4521, charged twice on 3 December, is annoyed, wants the money back and no voucher.&rdquo; In good hospitals this is exactly how it works when the shift changes. Not the whole file and not nothing but the five things that matter now.</p>
<h3>Working out what the filter saves</h3>
<p>Take a conversation in which triage looked something up twice. What was said has 300 tokens. The two customer records have 3,000 each. Altogether 6,300.</p>
<p>If billing takes over with the whole history and then has a conversation of eight rounds, then these 6,300 are sent along with each of the eight calls: 8 × 6,300 = 50,400 tokens just for things that it does not need. With the filter and a slip of 60 words, so about 80 tokens, it is 8 × 380 = 3,040.</p>
<p>This is one sixteenth. And billing now has a clear desk, on which the question lies at the top.</p>
<p>So there is no contradiction between saving and good service here. Whoever hands over a tidy slip does both at the same time.</p>
''', kw=['history filter', 'input_filter', 'remove_all_tools', 'context'])

K.lesson('sdk', 'Handoffs with the OpenAI Agents SDK', f'''
<h3>A ready-made switchboard</h3>
<p>You could build all of this yourself. The program with the active agent had about 30 lines. But there is a package that is built round precisely these two ideas, the OpenAI Agents SDK.</p>
{setup('OpenAI Agents SDK', [
    ['Install', '<code>pip install openai-agents</code> (Python 3.10 or newer). This page was written against version 0.26.2.'],
    ['Key', 'Set <code>OPENAI_API_KEY</code> in your environment. Both listings call a real model.'],
    ['TypeScript', 'The same ideas exist in <code>@openai/agents</code> for Node.']])}
{sdk('support.py', SDK_HANDOFF, {13: 'handoff_description tells the triage model when this agent is the right one.', 14: 'Adds the standard explanation of handoffs to the instructions.', 25: 'handoff() lets you set an input filter: here billing gets no tool call history.', 29: 'Runner.run starts with triage and follows any handoffs.', 30: 'last_agent is whoever finished the conversation.'})}
<h3>Reading the first listing</h3>
<p>There are three agents. Each has a name and instructions. The specialists have in addition a handoff_description, the label on the button. It is not addressed to the specialist but to the one who hands over.</p>
<p>triage has a list handoffs. Everything that is on it becomes a tool. With billing something else is specified: a filter that removes tool calls from the history.</p>
<p>And there is a small preface that is put in front of the instructions. It explains to the model in general terms what a handover is and that it should not make a fuss about it. &ldquo;I am now transferring you to my colleague, the billing agent&rdquo; is something that no customer wants to read three times.</p>
<p>After the run you can ask who was speaking last, with last_agent. This is important if the customer writes again. The next message should go straight to billing and not to triage. Otherwise it begins again from the beginning.</p>
{sdk('manager.py', SDK_ASTOOL, {6: 'The manager keeps control of the conversation.', 10: 'as_tool wraps an agent so it can be called like a function.'})}
<h3>The second one is hardly longer</h3>
<p>Here the specialists are turned into tools with as_tool. The manager has two of them and writes the answer itself. The specialist never sees the customer.</p>
<p>Compare the two and think about the request with the double charge and the crash. With handoffs it goes to billing, then to tech, and the customer gets two answers from two voices. With the manager both are asked, even at the same time, and one answer comes back that has both in it. For questions that touch several areas the manager is better. For long conversations about one subject the handoff is.</p>
''', kw=['OpenAI Agents SDK', 'Agent', 'handoffs', 'handoff_description', 'as_tool', 'Runner'])

K.lesson('loops', 'Stopping handoff loops', f'''
<h3>&ldquo;That is not our department&rdquo;</h3>
<p>You want to register your bicycle. The office on the ground floor says, &ldquo;That is on the second floor.&rdquo; On the second floor: &ldquo;For that you have to go to the ground floor.&rdquo; You go down. They look at you pityingly: &ldquo;Second floor.&rdquo;</p>
<p>Nobody has done anything wrong. Each has a list of what they are responsible for, and your bicycle is on neither of the two. And because nobody has the overall view, nobody notices that you have already been there twice.</p>
<p>With agents exactly the same happens. Billing thinks that it is something technical. Tech thinks that it is about money. They hand it back and forth, and each time it costs a call, and the customer is waiting.</p>
{tsrun('pingpong', TS_PINGPONG, {3: 'Billing wants tech, and tech wants billing: a loop.', 8: 'A hard cap on handoffs.', 10: 'null means this agent answers itself.', 14: 'When the cap is hit, hand to a person.'})}
<h3>At most four</h3>
<p>The program counts the handovers in a conversation. If there are more than four, it is over, and a person gets the case. This is a very crude rule and a very good one. No normal request needs five departments. If it does, a person should look at it anyway.</p>
<p>It is even better to find out where it comes from. Look into the logs at which pairs hand over to each other: billing to tech and back again, 40 times last week. Then read three of these conversations. You will find that a certain kind of question is on neither of the two labels. &ldquo;I cannot see my invoice in the app.&rdquo; Is this billing or technology? Decide on it, and write it on one of the two labels. After that the 40 are gone.</p>
{versus('Handoff', 'Agent as a tool',
    '<ul><li>The specialist talks to the user directly</li><li>Control moves, the first agent is done</li><li>Good for support desks and phone menus</li></ul>',
    '<ul><li>The manager talks to the user</li><li>The specialist answers and returns</li><li>Good for combining several experts into one reply</li></ul>')}
<h3>How to choose</h3>
<p>Ask who should have the last word. If the specialist should really talk to the person, ask questions, stay with them for ten minutes, hand over. If there should be one voice that answers for everything, use the others as tools.</p>
<p>You can mix it as well. Dr Amari was handed the patient, and he uses the laboratory as a tool.</p>
<h3>What the customer sees during a handover</h3>
<p>All of this happens behind the counter. But there is a person standing in front of it, and for them there are only a few things that matter.</p>
<p>They want to know whether something is happening. If a handover takes two seconds, it does not have to be mentioned. If it takes 30, a short sentence is good: &ldquo;I am having a look at your bill.&rdquo; Not, &ldquo;You are being transferred to the billing agent.&rdquo; They do not care what your departments are called.</p>
<p>They want the tone to stay the same. If triage writes, &ldquo;Hi Sam, that is annoying!&rdquo; and billing continues with, &ldquo;Dear customer, with reference to your enquiry,&rdquo; it feels as if somebody else had taken the telephone out of the other person&rsquo;s hand. Give all the agents the same short paragraph about how one talks here.</p>
<p>And they want a way out. At every point in the conversation the sentence, &ldquo;I would like to talk to a person,&rdquo; has to work, with each of the agents and not only with the first. In many systems this button is only on the telephone of triage. Whoever has got as far as tech can no longer get out. Try it on your own system. It takes a minute, and it is the test that customers do first.</p>
''', kw=['loop', 'ping pong', 'max handoffs', 'escalate'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Handoff passes control, agent as tool answers and returns.</p>',
    '<p>A triage agent with two specialists.</p>',
    '<p>History filters, handoff caps, clear descriptions.</p>',
    '<p>Routing accuracy measured and improved from real traffic.</p>')}
{grow('Know the two ways.', 'Build a triage desk.', 'Make routing reliable.')}
<h3>A second example: a travel agency with four desks</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a travel agency four people are working. At the front sits Ines, who greets everybody. Behind her are Karim for flights, Lotte for cruises, and Mr Bianchi, who deals with complaints and insurance.</p>
<p>A couple comes in. &ldquo;We would like to go to the Arctic on a ship.&rdquo; Ines does not ask what kind of cabin. She gets up, goes over with them and says, &ldquo;Lotte, this is Mr and Mrs Haas. Arctic, in June, he gets seasick easily.&rdquo; Then she sits down again. The two stay with Lotte for an hour. This was a handover, with a slip of three facts. She did not say that they had been in a bad mood when they came in, and that they had argued about the parking space. Lotte does not need to know that.</p>
<p>During the conversation Lotte needs a flight to Tromsø. She does not send the couple to Karim. She calls across the room, &ldquo;Karim, Tromsø, the 11th of June, two people, how much?&rdquo; &ldquo;340, in the morning.&rdquo; She writes it down and goes on talking. This was Karim as a tool. If she had sent them over, he would have started from the beginning: &ldquo;Good morning! Where would you like to go?&rdquo; And afterwards they would have had to come back, and Lotte would already have had other people sitting there.</p>
<p>In the afternoon a man comes in. His cruise was cancelled, and he wants to have the money for the flight back. Ines sends him to Lotte: cruise. Lotte listens. &ldquo;The flight? Karim does that.&rdquo; Karim: &ldquo;Cancelled because of the ship? Then it is a matter for insurance, Mr Bianchi.&rdquo; Mr Bianchi: &ldquo;We only pay for the ship. For the flight you have to go to Karim.&rdquo; The man stands in the middle of the room with his coat on.</p>
<p>Ines sees this from the front. She gets up. &ldquo;Mr Bianchi, please keep him with you, whatever it is. I will find out who is responsible for it.&rdquo; This was the third handover, and in this office there is a rule for this since a similar thing happened once: after three desks nobody is sent on any more. Whoever has the person at this moment keeps them.</p>
<p>In the evening they sit together for five minutes. &ldquo;Flight, because the ship was cancelled&rdquo;: on whose sheet does this belong? They write it on Mr Bianchi&rsquo;s. It takes two minutes. Next week the same thing happens to a woman, and she goes to one desk.</p>
<p>Think about what a good handover consisted of here. The right desk, three facts, and the old one lets go. And what consisted of only asking: one precise question, one short answer, and the person did not notice anything.</p>
<h3>A wrong belief</h3>
<p>&ldquo;More specialists make better answers.&rdquo; Each additional specialist is one more button for triage and one more border at which somebody can stand with their coat on. With four departments there are 6 borders, with ten there are 45. Begin with one agent that has all the tools. Only separate a specialist off when it really needs something of its own: other rights, a completely different way of talking, or so many tools that the list becomes confusing.</p>
{lab('Design a help desk', 'Pick a service you know, such as a school office or a railway enquiry counter. Name a triage agent and three specialists. Write a one line handoff description for each. Then write five customer messages and say which agent each should reach. Check if any message could cause a loop.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Remember the last time that you were transferred on the telephone, and write down what the second person knew about you. What was missing? What did they know that they did not need? Now write the slip with at most five facts that the first person should have written.</p>
<p>Then write five messages of your own into the animation, two of them on the border between two areas, and before you press Play decide where they should go. If triage decides differently from you, ask yourself what the label would have to say.</p>
{recap([
    '<b>Handoff</b>: control of the conversation moves to a specialist, which answers directly.',
    '<b>Agent as a tool</b>: a manager asks a specialist and writes the reply itself.',
    '<b>Under the hood</b>: a handoff is a tool named transfer_to_ plus the agent name, chosen by its description.',
    '<b>History</b>: filter what moves. Pass the user’s words, drop internal tool calls.',
    '<b>Safety</b>: cap handoffs per conversation and escalate to a person.'],
    'Multi agent 2.1: agents across companies with A2A.')}
{files('Two tasks: name the handoff tool, and filter the history.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In a handoff', ['The first agent keeps talking', 'The conversation moves to a specialist who answers directly', 'Nothing happens', 'The user is logged out'], 1, 'Control moves.', 'Like a call transfer.')
K.quiz('e', 'With an agent as a tool', ['The specialist talks to the user', 'The manager asks the specialist and writes the reply itself', 'There is no manager', 'Tools are banned'], 1, 'Manager stays.', 'Ask and return.')
K.quiz('e', 'A triage agent’s job is to', ['Solve every problem', 'Understand the request and choose who should help', 'Charge cards', 'Write code'], 1, 'Route.', 'Like a front desk.')
K.quiz('e', 'To a model, a handoff looks like', ['A new user', 'A tool it can call', 'An image', 'A file'], 1, 'Tool.', 'transfer_to_billing_agent.')
K.quiz('m', 'In the OpenAI Agents SDK, which field tells other agents when to hand off here?', ['name', 'handoff_description', 'model', 'output_type'], 1, 'Description.', 'Used to describe the handoff tool.')
K.quiz('m', 'Why filter history on a handoff?', ['To hide the user', 'To pass only what the next agent needs, saving context and avoiding leaks', 'It is required by law', 'To slow down'], 1, 'Less is clearer.', 'Drop internal tool calls.')
K.quiz('m', 'result.last_agent tells you', ['The cheapest agent', 'Which agent finished the conversation', 'The first agent', 'The model name'], 1, 'Last.', 'Useful for logs.')
K.quiz('m', 'Billing hands to tech, tech hands back to billing, again and again. The fix is', ['More agents', 'Cap handoffs and escalate to a person', 'Bigger model', 'Delete billing'], 1, 'Cap.', 'And improve descriptions.')
K.quiz('h', 'A user wants one combined reply about a refund and a crash. Better choice?', ['Handoff to billing only', 'A manager calling both specialists as tools', 'Ignore one problem', 'Two separate chats'], 1, 'Combine.', 'One voice, two experts.')
K.quiz('h', 'Agent.as_tool in the SDK', ['Deletes the agent', 'Wraps an agent so another agent can call it like a function', 'Makes it faster', 'Changes its model'], 1, 'Wrap.', 'Manager pattern.')
K.quiz('x', 'Interview: design multi agent support for a bank app.', ['One agent with every tool', 'A triage agent with clear handoff descriptions to cards, loans and tech specialists, each with only its own tools, history filtered on handoff, a cap on handoffs, escalation to a person, and routing accuracy measured on real chats', 'Let users pick agents', 'Random routing'], 1, 'Specialists plus guards.', 'Least privilege per specialist.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Triage routes 500 chats: 300 to billing, 150 to tech. How many does triage answer itself?', '50', 'Subtract.', ['500 total.', '450 routed.', eq('50')], check=50)
K.calc('e', 'A handoff cap is 3. Chats that hit it go to a person. 12 of 600 chats hit it. Percent?', '2', 'Divide.', ['12 / 600 = 0.02.', '&times; 100.', eq('2%')], check=2, tol=0.01)
K.calc('m', 'Triage history is 9,000 tokens, of which 6,500 are tool calls. Tokens passed after removing tools?', '2500', 'Subtract.', ['9,000 &minus; 6,500.', 'Filtered.', eq('2,500')], check=2500)
K.calc('m', 'Routing is right 92% of the time on 2,000 chats. How many are routed wrong?', '160', 'The rest.', ['8% of 2,000.', 'Wrong.', eq('160')], check=160)
K.calc('h', 'A wrong route adds 3 minutes. Better descriptions cut wrong routes from 160 to 60 a day. Minutes saved a day?', '300', 'Multiply.', ['100 fewer.', '&times; 3.', eq('300')], check=300)
K.calc('h', 'An agent-as-tool call adds 1,200 tokens. A manager calls 2 experts on 40% of 5,000 chats. Extra tokens? (in thousands)', '4800', 'Multiply.', ['2,000 chats.', '&times; 2 &times; 1,200 = 4,800,000.', eq('4,800 thousand')], check=4800)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('handoff_name', 'e', 'Name the handoff tool',
         '<p>Write <code>handoff_name(agent_name)</code>. Return "transfer_to_" plus the agent name in lower case with spaces turned into underscores. For example "Billing agent" gives "transfer_to_billing_agent".</p>',
         '''
def handoff_name(agent_name):
    # your code here
    pass
''', [('handoff_name("Billing agent")', 'transfer_to_billing_agent'), ('handoff_name("Tech")', 'transfer_to_tech'), ('handoff_name("Loans Desk Agent")', 'transfer_to_loans_desk_agent')],
         '''
def handoff_name(agent_name):
    return "transfer_to_" + agent_name.lower().replace(" ", "_")
''', 'lower() then replace().', '<p>This is the same naming the OpenAI Agents SDK uses by default.</p>')
K.assign('keep_chat', 'm', 'Filter the history',
         '<p>Write <code>keep_chat(items)</code>. items is a list of dicts with a "role". Return a new list with only the items whose role is "user" or "assistant", in the same order.</p>',
         '''
def keep_chat(items):
    # your code here
    pass
''', [('keep_chat([{"role": "user"}, {"role": "tool_call"}, {"role": "assistant"}])', [{'role': 'user'}, {'role': 'assistant'}]), ('keep_chat([])', []), ('keep_chat([{"role": "tool_result"}])', [])],
         '''
def keep_chat(items):
    return [i for i in items if i["role"] in ("user", "assistant")]
''', 'A list comprehension with a condition.', '<p>Filtering on handoff keeps the next agent focused and cuts token cost.</p>')

K.must('Handoff', 'Control of the conversation moves to a specialist agent, which answers the user directly. Good for support desks.')
K.must('Agent as a tool', 'A manager calls a specialist like a function and writes the reply itself. Good for combining experts. SDK: agent.as_tool().')
K.must('It is a tool call', 'The model sees a tool named transfer_to_ plus the agent name, with the handoff_description. Clear names and descriptions decide routing.')
K.must('History filters', 'Decide what moves on a handoff. Pass the user’s words, drop internal tool calls (handoff_filters.remove_all_tools).')
K.must('Guards', 'Cap handoffs per conversation, escalate to a person, give each specialist only its own tools, and measure routing accuracy.')

T = K.topic(
    slug='ag-handoff', topic='ag-handoff', step=(1, 'Teams of agents', 'ag-x1', 'When many agents beat one, how a lead agent directs helpers, and how agents pass work to each other.', 'Multi agent systems'),
    title='Handoffs and agents as tools', short='Handoffs', badge='1.3', minutes=40,
    lead='Pass work between agents in two ways: a handoff that moves the conversation to a specialist, and an agent used as a tool by a manager. Build both with the OpenAI Agents SDK, filter history, and stop handoff loops.',
    desc='handoff, agent as tool, triage, specialist, transfer_to, handoff_description, input_filter, remove_all_tools, history filter, OpenAI Agents SDK, Runner, last_agent, as_tool, manager pattern, handoff loop, escalate, TypeScript',
    summary='Pass the conversation to a specialist, or ask one as a tool and reply yourself.',
    keywords=['handoffs', 'agents as tools', 'triage', 'OpenAI Agents SDK'],
    recap='<p>A handoff moves control to a specialist. An agent as a tool answers and returns. Both are tool calls, so names, descriptions, history filters and caps decide how well they work.</p>',
    added='2026-12-08')
