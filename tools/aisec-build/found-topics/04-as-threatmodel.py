# Foundations 2.2: threat modelling AI systems. Checked against Adam Shostack's four question frame ("What are we
# working on? What can go wrong? What are we going to do about it? Did we do a good job?"), Microsoft's STRIDE model,
# Microsoft's "Threat Modeling AI/ML Systems and Dependencies" guidance, OWASP Threat Dragon and the Microsoft Threat
# Modeling Tool, Google's Secure AI Framework (SAIF, June 2023), MITRE ATLAS v5.1.0 and the OWASP Top 10 for LLM
# Applications 2025. This chapter is about defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, setup

chapter('as-threatmodel')
K = Kit()

K.code('stride', r'''
# STRIDE for each part of a small RAG chatbot: which threats apply, and one defence for each
STRIDE = {
    "S": ("Spoofing", "strong login for users and services"),
    "T": ("Tampering", "sign documents and model files, check hashes"),
    "R": ("Repudiation", "keep tamper evident logs of prompts and tool calls"),
    "I": ("Information disclosure", "access control on documents, output filters"),
    "D": ("Denial of service", "rate limits and token caps"),
    "E": ("Elevation of privilege", "least privilege tools, human approval"),
}
parts = {
    "user": "S R",
    "document store": "T I",
    "LLM": "T I D",
    "tool: send email": "E R",
}
for part, letters in parts.items():
    print(part)
    for L in letters.split():
        name, fix = STRIDE[L]
        print(f"   {name:24s} -> {fix}")
''')

K.code('boundary', r'''
# Find every data flow that crosses a trust boundary: those are where checks must go
zone = {"user": "internet", "web page": "internet", "app": "company", "LLM API": "vendor", "vector DB": "company"}
flows = [("user", "app"), ("app", "LLM API"), ("web page", "app"), ("app", "vector DB"), ("LLM API", "app")]
for a, b in flows:
    cross = zone[a] != zone[b]
    print(f"{a:9s} -> {b:9s} {'CROSSES ' + zone[a] + ' to ' + zone[b] if cross else 'same zone'}")
print("checks needed:", sum(zone[a] != zone[b] for a, b in flows))
''')

K.code('rank', r'''
# Rank threats with likelihood x impact and say who owns each fix
threats = [
    ("indirect prompt injection from web pages", 4, 4, "app team"),
    ("vector DB returns another tenant's files", 2, 5, "platform team"),
    ("model API key leaked in logs", 2, 4, "security team"),
    ("token flood runs up cost", 3, 3, "platform team"),
]
for name, l, i, owner in sorted(threats, key=lambda t: -t[1] * t[2]):
    print(f"{l * i:3d}  {name:42s} owner: {owner}")
''')

K.lesson('what', 'What a threat model is', f'''
<h3>The evening before the trip</h3>
<p>Tomorrow class 5 goes to the mountains. This evening two teachers sit at the kitchen table with a cup of tea. One asks: where exactly are we going? They draw the route on a sheet of paper. The other asks: what could go wrong? A child gets lost at the station. Somebody is allergic to nuts. It rains. The last bus is full. Then: what do we do about it? Pairs who hold hands, a list of allergies, raincoats, reserved seats. After the trip they sit down once more and ask: did we think of the right things?</p>
{scene('planning a school trip', '<p>Before a school trip, teachers ask: where are we going, what could go wrong (a child gets lost, rain, a food allergy), what will we do (buddy pairs, raincoats, a list of allergies), and afterwards, did it work? That is a threat model.</p>')}
<p>These two teachers have just made a threat model. It needs no special program and no degree. It needs somebody who draws, somebody who asks unpleasant questions, and an hour of peace and quiet.</p>
<p>The four questions became well known through Adam Shostack, who worked on this at Microsoft for many years. What are we working on? What can go wrong? What are we going to do about it? Did we do a good job? Learn them by heart. Everything else in this chapter only helps you to answer them more thoroughly.</p>
{wwh('A threat model is a drawing of a system plus a list of what could go wrong at each part, with the chosen defences.',
     'It finds problems while they are still cheap to fix, and it shows auditors and laws that risks were considered.',
     'Draw the data flows, mark trust boundaries, apply STRIDE and AI specific lists to each part, rank the threats, assign owners, and review after changes.')}
<h3>Why on paper and not afterwards</h3>
<p>Suppose that during the drawing you notice the chatbot can read the documents of all customers. On paper you erase a line and draw it anew. This takes ten seconds. If you notice it after three months of programming, you have to rebuild the data storage, which takes two weeks. If you notice it because a newspaper calls, nobody can say what it will cost.</p>
<p>The mistake is the same in all three cases. Only the moment is different. This is why the threat model belongs at the beginning, and why it is brought out again when something changes. A new tool for the agent, a new source of documents, a new provider: each of these is a reason to spend half an hour with the drawing.</p>
''', kw=['threat model', 'four questions', 'Adam Shostack', 'design review', 'secure by design'])

K.lesson('draw', 'Draw the system: data flows and trust boundaries', f'''
<h3>Boxes, arrows and fences</h3>
<p>Take a sheet of paper. For every thing that does something, you draw a box: the user, your application, the language model, the storage for documents, the tool that sends e-mails. For everything that moves, you draw an arrow, and beside it you write what is moving there. &ldquo;Question.&rdquo; &ldquo;Text of the website.&rdquo; &ldquo;Answer.&rdquo; This is a data flow diagram.</p>
<p>Now comes the most important stroke. Draw a dashed line wherever trust changes. Think of a hospital. In the entrance hall anybody can walk around. Behind the first door only patients and visitors are allowed. In the operating theatre only people who have washed. At every door somebody looks. These doors are called trust boundaries.</p>
<p>In our case there are usually three areas: the internet, where anybody can write anything, your own company, and the provider of the model, which is a different company with rules of its own.</p>
{run('boundary')}
<p>The program goes through five arrows and compares the area at the beginning with that at the end. Four of them cross a boundary. Only the way from the application to the vector database stays within the house. So there are four places at which somebody must check something: what comes in, and also what goes out. The arrow from the application to the provider is often forgotten. There your customer data leave the house.</p>
<h3>The arrow that everybody forgets</h3>
<p>Look at the third line: &ldquo;web page -> app&rdquo;. Nobody typed this text in. The application fetched it itself. This is why it feels like something of its own. But anybody in the world can have written it, and the language model reads it with the same attention as the instructions from you.</p>
{viz('asstride')}
<p>The animation takes exactly this web page and goes through six kinds of threats, which you will get to know in the next lesson. Two of them apply. Tampering, because the page can hide instructions. And information disclosure, because such an instruction can bring the model to give something away. Then choose the e-mail tool from the list. Suddenly different letters light up, since a tool that can act has other dangers than a text that is only read. And look at the vector database too: there it is about who may see which file.</p>
{note('Any text a language model reads is an input. Draw an arrow for every document, web page, email and tool result, not only for what the user types.', 'warn')}
<p>A test for your drawing: ask of every text that ends up in the model, &ldquo;Who could have written this?&rdquo; If the answer is not &ldquo;only we ourselves&rdquo;, a fence belongs there.</p>
''', kw=['data flow diagram', 'trust boundary', 'DFD', 'zones', 'external content', 'indirect input'])

K.lesson('stride', 'STRIDE for AI systems', f'''
<h3>Six ways to spoil a birthday party</h3>
<p>Free thinking is good, but it has gaps. You think of what happened to you last. A checklist forces you to look into the corners as well. Two people at Microsoft made one in 1999 whose first letters form a word: STRIDE.</p>
<p>Imagine a children&rsquo;s birthday party. Somebody comes in who is not invited and says that they are the cousin: spoofing. Somebody swaps the sugar for salt: tampering. Somebody breaks the vase and says &ldquo;It was not me&rdquo;, and nobody saw it: repudiation. Somebody tells the birthday child what is in the presents: information disclosure. Somebody locks themselves in the only toilet: denial of service. A guest suddenly has the key to the parents&rsquo; bedroom: elevation of privilege.</p>
<p>You see that these are six quite different kinds of harm, and each one needs a different remedy. A guest list does not help against salt in the cake.</p>
{table(['Letter', 'Threat', 'AI form', 'Defence'], [
    ['S', 'Spoofing', 'Fake user, fake service, deepfake voice', 'Strong authentication, verify by second channel'],
    ['T', 'Tampering', 'Poisoned data, swapped model file, prompt injection', 'Signatures, hashes, input isolation'],
    ['R', 'Repudiation', 'No record of what the agent did', 'Tamper evident logs of prompts and tool calls'],
    ['I', 'Information disclosure', 'Model leaks training data or other users’ documents', 'Access control, data minimisation, output filters'],
    ['D', 'Denial of service', 'Huge prompts, endless agent loops', 'Rate limits, token caps, step limits'],
    ['E', 'Elevation of privilege', 'Agent misuses a tool after injection', 'Least privilege, allow lists, human approval']])}
<p>The third column translates it into the world of AI. Two rows deserve particular attention.</p>
<p>With tampering there is suddenly something that did not exist before. With ordinary software somebody has to change a file. With a language model it is enough to say something to it. A sentence in a document can change its behaviour, without a single file having been touched.</p>
<p>With elevation of privilege it is about agents. The agent is allowed to delete files, because it needs this for its work. A stranger is not allowed to. But if the stranger brings the agent to delete something for them, then they have borrowed its rights. In English this has an old name, &ldquo;the confused deputy&rdquo;: an official who means well and is used by somebody else.</p>
{run('stride')}
<p>The program goes through four parts of a small chatbot. For the user it finds S and R, for the documents T and I, for the model T, I and D, and for the e-mail tool E and R. You will notice that not every letter fits every part. This is intended. If you write down all six for each part, you have 24 entries, half of which nobody will read. Seven or eight real ones are better.</p>
<h3>A row worked out in full</h3>
<p>Take &ldquo;the model, information disclosure&rdquo; and make a complete sentence from it. Who does what, and what follows? &ldquo;A user asks cleverly and the model names the order of another customer, because the application gives it all orders as reading material.&rdquo; Now the remedy is almost obvious: give it only the orders of the person who is asking. If you cannot turn a threat into such a sentence, then you have not understood it yet, and it does not belong on the list.</p>
''', kw=['STRIDE', 'spoofing', 'tampering', 'repudiation', 'information disclosure', 'denial of service', 'elevation of privilege'])

K.lesson('ai', 'Add AI specific checklists', f'''
<h3>What STRIDE does not see</h3>
<p>STRIDE is more than twenty-five years old. When it was made, there were no language models. If you use only these six letters, then something falls through the net.</p>
<p>Think of a doctor who examines a patient with a very good checklist from 1999. Blood pressure, heart, lungs: all done well. But nobody asks about a new illness that has existed only since 2020. The old list is not wrong. It needs an appendix.</p>
{table(['Part of the drawing', 'Extra AI questions'], [
    ['Training data', 'Where did it come from? Could it be poisoned? Does it contain personal data? Is it balanced?'],
    ['Model file', 'Is it from a trusted source? Is it in a safe format? Is it signed?'],
    ['Prompt and system prompt', 'Could text change the instructions? Are there secrets in it?'],
    ['Retrieved documents', 'Can a user see only what they are allowed to? Could a document carry instructions?'],
    ['Tools', 'What is the worst action? Is there an allow list and approval?'],
    ['Output', 'Is it escaped before use in web pages, SQL or shell? Could it be wrong or unfair?']])}
<p>Go through the table with a real example, a chatbot for a travel agency. Training data: we have none, crossed out. Model file: comes from a big provider, crossed out. Prompt: we wrote the discount code for employees into it, and that is a secret in the wrong place. Retrieved documents: the bot reads reviews of hotels, and anybody can write those. Tools: it can cancel bookings, so what is the worst case? Somebody cancels the holiday of another person. Output: its answer is shown as part of a web page, so it must not be able to contain any code.</p>
<p>That took ten minutes, and we have found four things to do.</p>
<h3>Questions without an attacker</h3>
<p>The last row also asks whether something could be &ldquo;wrong or unfair&rdquo;. At this point many security people say: &ldquo;This is not my department.&rdquo; It should be asked all the same, since the drawing is on the table just now and the right people are in the room.</p>
<p>Could the travel bot invent a rule on cancellations, as with Air Canada? Does it answer in Tamil as well as in English? If a customer has been treated wrongly by it, how do they reach a human being? These questions cost three minutes here. They appear nowhere in STRIDE.</p>
<p>Besides ATLAS and the OWASP lists Google&rsquo;s Secure AI Framework is useful, SAIF for short, from June 2023. It divides the whole into areas such as data, infrastructure, model and application, and names the risks and measures for each. If you are stuck, take one of these maps and let your finger wander over it.</p>
{see('ai-security', 'as-inject', 'Prompt injection defence', 'The next section takes the prompt and document questions much deeper.')}
''', kw=['MITRE ATLAS mapping', 'OWASP LLM', 'SAIF', 'Secure AI Framework', 'responsible AI questions'])

K.lesson('rank', 'Rank, own and track', f'''
<h3>The list on the refrigerator</h3>
<p>After an afternoon you have twenty threats on the wall. Everybody goes home satisfied, and nothing happens. This is the most frequent way in which threat models die.</p>
<p>A list only works like the one on the refrigerator at home. &ldquo;Buy milk&rdquo; is not enough. &ldquo;Ben buys milk on the way home today&rdquo; works. There is a name and a time.</p>
{run('rank')}
<p>The program orders four threats. Check two of them: hidden instructions from web pages, 4 × 4 = 16, the application team. Files of another customer from the vector database, 2 × 5 = 10, the platform team. The third, a flood of tokens, has 9, and the leaked key has 8. Behind each one there stands a team that knows about it.</p>
<p>Look at the difference between places two and three. 10 and 9 are practically the same. Nobody should argue for an hour about which of them comes first. What matters is that 16 is taken care of this week and that 8 is not forgotten.</p>
<h3>Accepting something is allowed</h3>
<p>You will not repair everything. This is all right if somebody says it openly. &ldquo;We accept that somebody can find out the name of our model. Decided by Dev, valid until June.&rdquo; This is a decision. If the same thing is simply never mentioned, then it is an oversight, and later nobody can tell the two apart.</p>
<p>A date belongs to it, since what is small today can be big in a year. As long as the bot only gives out opening hours, a trick is harmless. As soon as it can see bookings, the same trick is an incident.</p>
{setup('OWASP Threat Dragon', [
    ('Download', 'the desktop app for Windows, macOS or Linux from the project’s GitHub releases page, or use the web version.'),
    ('New model', 'choose a STRIDE diagram and add a process box for your app and a store box for the vector database.'),
    ('Boundaries', 'drag a trust boundary between the internet and your app, and another before the model vendor.'),
    ('Threats', 'click each part and add threats with a status, a score and a mitigation.'),
    ('Save', 'the model as JSON in the same repository as the code, so it is reviewed with every change.')])}
<p>You can use Threat Dragon, a free program, or a photograph of the whiteboard. The best tool is the one that you will open again. It is advisable to put the file next to the code. Then the drawing is looked at with every change, and it does not get dusty in a folder that nobody can find.</p>
<h3>Did we do a good job</h3>
<p>The fourth question is the one that is forgotten. Ask it at two moments. Straight afterwards: have we been through every arrow that crosses a fence? And after an incident: was this on our list? If yes, why was it not repaired? If no, what kind of question would have brought us to it? Add this question to your checklist. In this way it becomes better with each year, and it fits your house and no other.</p>
''', kw=['risk ranking', 'owner', 'accepted risk', 'Threat Dragon', 'Microsoft Threat Modeling Tool', 'living threat model'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>What are we building, what can go wrong, what will we do, did it work.</p>',
    '<p>Data flow diagrams, trust boundaries and STRIDE.</p>',
    '<p>ATLAS, OWASP and SAIF mapping, ranking, owners, accepted risks, living models.</p>',
    '<p>Threat modelling programs, patterns for agent platforms, and training other teams.</p>')}
{grow('Ask the four questions.', 'Model one AI app.', 'Run threat modelling at scale.')}
{deep('attack trees', '<p>An attack tree puts the attacker’s goal at the top and the ways to reach it as branches. Defenders use it to find the cheapest branch for an attacker and put a control there. The Cybersecurity subject has a full chapter on risk with attack trees.</p>')}
<h3>A small attack tree by hand</h3>
<p>At the top stands what the attacker wants: &ldquo;Read the orders of other customers.&rdquo; Underneath are the ways. A: get hold of the password of an employee. B: bring the chatbot to say it. C: break into the database.</p>
<p>Write a rough price for each way. A costs perhaps a few forged e-mails and a day. B costs ten minutes and some imagination. C costs weeks and a great deal of knowledge. An attacker takes B. So your first measure belongs there, even if C sounds more frightening. After that you calculate again: if B now takes a week, then A is the cheapest one. In this way you move from one branch to the next, and always work where it matters.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A threat model is for large companies with a security department.&rdquo; In truth it is most useful for small ones. A large company survives a mistake. A small one with a single product may not. And with three people and one drawing on a sheet of paper it is finished in an hour.</p>
''', kw=['beginner', 'expert', 'attack tree'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take an application that you use every day, perhaps the one from your bank. Draw five boxes and the fences. Then find one threat for each letter of STRIDE. You will never see this application with the same eyes again.</p>
{recap([
    '<b>Four questions</b>: what are we working on, what can go wrong, what will we do, did we do a good job.',
    '<b>Draw</b>: data flows and trust boundaries. Any text the model reads is an input.',
    '<b>STRIDE</b>: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege, each with an AI form.',
    '<b>AI lists</b>: ATLAS, OWASP LLM and Agentic, SAIF, plus fairness and misinformation questions.',
    '<b>Rank and own</b>: likelihood times impact, owners, accepted risks, update on change.'],
    'LLM and agent security 1.1: prompt injection defence.')}
{files('Two tasks: find boundary crossings and map STRIDE.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The first threat modelling question is', ['How much does it cost', 'What are we working on', 'Who is to blame', 'Which cloud'], 1, 'Shostack.', 'Then what can go wrong.')
K.quiz('e', 'The T in STRIDE stands for', ['Testing', 'Tampering', 'Tokens', 'Training'], 1, 'Changing things.', 'Poisoned data is an AI form of tampering.')
K.quiz('e', 'A trust boundary is', ['A firewall brand', 'A line between zones you trust differently', 'A model layer', 'A password'], 1, 'Zones.', 'Checks go where flows cross it.')
K.quiz('m', 'Why draw an arrow for a web page the model reads?', ['It looks nice', 'It is outside input that could carry instructions', 'Web pages are always safe', 'For speed'], 1, 'Indirect input.', 'This is how indirect prompt injection gets in.')
K.quiz('m', 'An agent using a powerful tool after injected text is which STRIDE threat?', ['Spoofing', 'Elevation of privilege', 'Repudiation', 'Denial of service'], 1, 'More power than intended.', 'Least privilege and approval defend it.')
K.quiz('m', 'Repudiation is defended by', ['Faster GPUs', 'Tamper evident logs of prompts and tool calls', 'Bigger prompts', 'Removing logs'], 1, 'Proof of who did what.', 'Logs must hide personal data.')
K.quiz('m', 'Google’s Secure AI Framework is called', ['SAFE', 'SAIF', 'STRIDE', 'SOC'], 1, 'June 2023.', 'It maps risks and controls across the AI lifecycle.')
K.quiz('h', 'When should a threat model be updated?', ['Never', 'When the system changes, such as a new tool or data source', 'Only yearly', 'Only after an attack'], 1, 'Living document.', 'Keep it with the code.')
K.quiz('h', 'An accepted risk should be', ['Ignored', 'Written down with who accepted it and why', 'Hidden', 'Deleted'], 1, 'Accountability.', 'Auditors look for this.')
K.quiz('h', 'Which question is a responsible AI addition to a threat model?', ['Which port is open', 'Could this part treat a group unfairly', 'Is TLS on', 'Is the disk full'], 1, 'Not about attackers.', 'Harms without attackers belong too.')
K.quiz('x', 'Interview: threat model an email assistant that reads the inbox and can send mail.', ['Just add a filter', 'Draw user, app, model, inbox and send tool with trust boundaries, apply STRIDE plus OWASP LLM01 and LLM06, find the injection to send path, require approval before sending, limit recipients, log tool calls, rate limit, and rank and own each threat', 'Only test the login', 'Trust the vendor'], 1, 'Emails are outside input.', 'Breaking the path from inbox text to send is the key control.')

K.calc('e', 'A diagram has 5 flows and 3 cross a trust boundary. How many stay in one zone?', '2', 'Subtract.', ['5 flows.', 'Minus 3.', eq('2')], check=2)
K.calc('e', 'STRIDE has how many letters, and so how many threat kinds?', '6', 'Count S T R I D E.', ['S, T, R.', 'I, D, E.', eq('6')], check=6)
K.calc('m', '4 parts each get every STRIDE threat checked. How many checks?', '24', 'Parts times letters.', ['4 parts.', '&times; 6 letters.', eq('24 checks')], check=24)
K.calc('m', 'Threats score 16, 10, 8 and 9. What is the highest minus the lowest?', '8', 'Max minus min.', ['Highest 16.', 'Lowest 8.', eq('8')], check=8)
K.calc('h', 'Fixing a design flaw costs 1 unit at design time but 30 times more after launch. A team finds 7 flaws at design. How many units are saved?', '203', 'Each saves 29.', ['After launch: 7 &times; 30 = 210.', 'At design: 7.', eq('210 - 7 = 203 units')], check=203)
K.calc('h', 'Of 24 STRIDE checks, 18 have a defence. What percent are open? Give 1 decimal.', '25.0', 'Open over total.', ['Open: 6.', '6 / 24 = 0.25.', eq('25.0 percent')], check=25.0)

K.assign('cross', 'e', 'Count trust boundary crossings',
         '<p>Write <code>crossings(zone, flows)</code>. zone maps each part to a zone name and flows is a list of (from, to) pairs. Return how many flows go between different zones.</p>',
         '''
def crossings(zone, flows):
    # your code here
    pass
''', [('crossings({"u": "net", "a": "co"}, [("u", "a"), ("a", "a")])', 1), ('crossings({"x": "z"}, [])', 0), ('crossings({"a": "1", "b": "2", "c": "3"}, [("a", "b"), ("b", "c"), ("c", "a")])', 3)],
         '''
def crossings(zone, flows):
    return sum(1 for a, b in flows if zone[a] != zone[b])
''', 'Compare the zones of both ends.', '<p>Each crossing is a place to put a check.</p>')
K.assign('stridemap', 'm', 'Map words to STRIDE',
         '<p>Write <code>letter(threat)</code>. Return "S" if the text contains "pretend", "T" if "change", "R" if "deny", "I" if "leak", "D" if "flood", "E" if "power". Check in that order on lower case text. Return "?" if none match.</p>',
         '''
def letter(threat):
    # your code here
    pass
''', [('letter("Attacker may LEAK files")', 'I'), ('letter("flood of prompts")', 'D'), ('letter("agent gains power")', 'E'), ('letter("nothing")', '?'), ('letter("pretend to be admin and change data")', 'S')],
         '''
def letter(threat):
    t = threat.lower()
    for word, L in [("pretend", "S"), ("change", "T"), ("deny", "R"), ("leak", "I"), ("flood", "D"), ("power", "E")]:
        if word in t:
            return L
    return "?"
''', 'Loop over pairs in order.', '<p>Tagging threats helps check that every letter was considered.</p>')

K.must('Four questions', 'What are we working on, what can go wrong, what are we going to do about it, did we do a good job (Shostack).')
K.must('Draw', 'Data flow diagram with trust boundaries. Every crossing needs a check. Documents, emails and web pages the model reads are inputs.')
K.must('STRIDE', 'Spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege. Prompt injection is tampering, agent tool misuse is elevation.')
K.must('AI lists', 'Add MITRE ATLAS, OWASP LLM and Agentic, Google SAIF (June 2023), plus fairness and misinformation questions.')
K.must('Rank and own', 'Likelihood times impact, owner and date, accepted risks written down, update on every change. Tools: Threat Dragon, Microsoft Threat Modeling Tool.')

T = K.topic(
    slug='as-threatmodel', topic='as-threatmodel', step=(2, 'Principles and threat models', 'as-f2', 'The values responsible AI rests on, and how to draw what could go wrong.', 'Foundations'),
    title='Threat modelling AI systems: STRIDE, trust boundaries and ATLAS', short='Threat modelling', badge='2.2', minutes=50,
    lead='The four threat modelling questions, data flow diagrams and trust boundaries for AI apps, STRIDE with its AI forms, AI specific lists such as ATLAS, OWASP and SAIF, and how to rank and own threats.',
    desc='threat modelling, AI threat model, STRIDE, data flow diagram, trust boundary, Shostack four questions, MITRE ATLAS, OWASP LLM, SAIF, Threat Dragon, Microsoft Threat Modeling Tool, risk ranking, accepted risk',
    summary='Draw an AI system, mark trust boundaries, apply STRIDE and AI lists, then rank and own threats.',
    keywords=['threat modelling', 'STRIDE', 'trust boundary', 'ATLAS', 'SAIF'],
    recap='<p>Draw the system, remember that anything the model reads is an input, apply STRIDE and the AI lists, and give every important threat an owner.</p>',
    added='2026-12-03')
