# Chapter 2: prompt engineering. Clear and direct, context and why, examples, XML tags, roles, long documents, format, chains and templates.
from ckit import part, show, prompt, say, quiz, calc, panel

MODULE = ('🌱', 'Foundations', 'claude-foundations', 'What Claude is, how to talk to it, and how to give it the right information at the right time.')

CODES = {
    'xml-doc': prompt('''
<documents>
  <document source="leave-policy.pdf" updated="2026-04-01">
  (paste the leave policy here)
  </document>
  <document source="travel-policy.pdf" updated="2026-06-15">
  (paste the travel policy here)
  </document>
</documents>

<instructions>
Answer the question using only the documents above.
First copy the exact lines you used into <quotes> tags.
Then give the answer in <answer> tags, in at most 4 sentences.
</instructions>

Question: Can a new joiner take leave in their first month and still claim travel for a training?
''', 'Long documents first, each in its own tag, the question last', result='Claude quotes the clauses it relied on, then answers. You can check every claim against the quotes.'),
    'template-text': prompt('''
You are helping {{name}}, who works as a {{job}}.

<notes>
{{notes}}
</notes>

Turn the notes into a status update for {{audience}}.
Keep it under {{words}} words and end with one clear next step.
''', 'A reusable template: fill the blanks each time', result='Save it once, then each day replace the five blanks. In chapter 7 the same text becomes a skill, and the blanks become $ARGUMENTS.'),
    'vague': prompt('''
Write something about our new product.
''', 'A vague prompt', result='Claude has to guess the product, the reader, the length and the purpose. You get a generic paragraph you cannot use.'),
    'clear': prompt('''
Write a 60 word Instagram caption for "Mango Lassi Ice Cream", our new flavour.

Reader: college students in Bengaluru who follow our cafe.
Goal: get them to visit this weekend for the 2 for 1 offer.
Tone: playful, one emoji at most.
End with the line: "Only at Scoops, Indiranagar."
''', 'The same task, said clearly', result='A caption of about 60 words, aimed at students, that mentions the weekend offer and ends with the exact closing line.'),
    'why': prompt('''
Summarise this lesson for my students.

Some of my students use a screen reader, which reads every symbol out loud.
So please write in full sentences and avoid tables, arrows and emoji.
''', 'Give the reason, not only the rule', result='Claude avoids tables, arrows and emoji, and also avoids other symbols you did not list, because it understands the reason.'),
    'examples': prompt('''
Sort each customer message into one of: refund, delivery, product_question, other.
Reply with the label only.

<examples>
<example>
<message>My parcel says delivered but I never got it</message>
<label>delivery</label>
</example>
<example>
<message>Is the steel bottle safe for hot tea?</message>
<label>product_question</label>
</example>
<example>
<message>I was charged twice, please return one payment</message>
<label>refund</label>
</example>
</examples>

<message>The lid of my lunch box cracked on day one, I want my money back</message>
''', 'Teach the pattern with examples', result='Claude replies with the single word refund, in the same format as the examples.'),
    'role': show('''
import anthropic

client = anthropic.Anthropic()            # reads ANTHROPIC_API_KEY from the environment

message = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=1024,
    system="You are a friendly maths tutor for children aged 9 to 11. "
           "Explain with small numbers and everyday objects. Ask one question back.",
    messages=[{"role": "user", "content": "Why is 3 x 4 the same as 4 x 3?"}],
)
for block in message.content:
    if block.type == "text":
        print(block.text)
''', 'A role set in the system prompt (Python)', lang='py', note='🔑 Needs an API key, shown not run',
        result='Claude answers as a tutor, with something like rows of 3 apples and 4 apples, and ends with a small question for the child.'),
    'format': prompt('''
Read the meeting notes below and return the action items.

Write your answer as a numbered list. Each line has the owner's name,
then the task, then the due date in the form 12 Nov.
If a task has no owner, write "Owner needed".
Respond directly, without an introduction.

<notes>
Priya will update the price sheet by Thursday 13 Nov.
We need someone to call the printer about the brochure.
Ravi to send the client the revised quote on 14 Nov.
</notes>
''', 'Ask for the exact shape you want', result='1. Priya, update the price sheet, 13 Nov\n2. Owner needed, call the printer about the brochure, no date\n3. Ravi, send the revised quote, 14 Nov'),
    'think': prompt('''
Our shop sold 1,240 items in March and 1,550 in April.
Returns were 62 in March and 93 in April.

Question: did the return rate go up or down, and by how many percentage points?

First show the two calculations in a small table: returns, sales, rate.
Then give the final answer in one sentence inside <answer> tags.
''', 'Ask to see the figures behind the answer', result='A table with 62 ÷ 1,240 = 5.0% and 93 ÷ 1,550 = 6.0%. Inside answer: the return rate went up by 1 percentage point.'),
    'chain': prompt('''
Step 1 prompt:  "Draft a 150 word apology email to a customer whose order was late. <order>...</order>"
Step 2 prompt:  "Review this draft against the checklist: polite, gives a reason, gives a new date,
                 offers the 10% voucher, under 150 words. List what is missing. <draft>...</draft>"
Step 3 prompt:  "Rewrite the draft so it passes every item. <draft>...</draft> <review>...</review>"
''', 'A three step chain: draft, review, refine', result='Each step is a separate request, so you can read the review before the rewrite and catch problems early.'),
    'daily': prompt('''
<role>You are my executive assistant.</role>

<inbox>
(paste today's unread emails here)
</inbox>

For each email give me:
1. One line summary
2. Urgency: today, this week or no rush
3. A two sentence reply draft in my voice: friendly and short

Then list the three things I should do first today.
''', 'Daily inbox triage prompt', result='A short block per email with a summary, an urgency tag and a reply draft, then a top three list for the day.'),
}

PARTS = [
    part('clear', '🎯', 'Be clear and direct', '''
<h3>The note on the kitchen table</h3>
<p>A father leaves a note for his daughter: &ldquo;Please go shopping.&rdquo; She goes and brings back crisps, a comb and a magazine. He is annoyed. She is surprised. After all, she has been shopping.</p>
<p>What was missing? &ldquo;Milk, two litres. Bread, the dark one. For breakfast tomorrow, your aunt is coming too.&rdquo; One line more, and everything would have been right. He had thought of all this. He just had not <b>written it down</b>, and he did not notice, because it was so clear in his own head.</p>
<p>This is the most common mistake when writing prompts as well. You know who the text is for. You know that it must not be long. You know that the last one sounded too stiff. Claude knows none of this.</p>
<p class="key">Treat Claude like a brilliant but new employee. If a colleague who knows nothing about the task would be confused by your prompt, Claude will be too.</p>
<p>Anthropic gives a test for it that takes one minute. Show your prompt to somebody who has nothing to do with the matter, and ask them to carry it out. If they ask a question, the answer to this question is missing in your prompt.</p>
<div class="vs"><div><b>😕 Vague</b>[[vague]]</div><div><b>😀 Clear</b>[[clear]]</div></div>
<p>On the left Claude has to guess everything: which product, for whom, how long, what for. So it writes something that fits every product in the world, and that is why it fits none. On the right there are six lines, and each one closes a door that would lead to the wrong room.</p>
<p>Read the right one again and look for the five questions: <b>what</b> should be made, <b>for whom</b>, <b>why</b>, <b>how long</b>, and <b>what has to be in it</b>. You need not answer all of them every time. But go through them once in your head before you press Send.</p>
<p>And if the order matters, number the steps. &ldquo;First the table, then the total, then what is missing&rdquo; can be followed. &ldquo;Make a table with totals and also look at what is missing&rdquo; can be followed too, only somebody will forget the second half, and that applies to people and machines alike.</p>
''', easy=True, kw=['clear prompt', 'specific', 'golden rule', 'new employee']),
    part('why', '💡', 'Say why, not only what', '''
<h3>The sign on the door</h3>
<p>On a door there is a sign: &ldquo;Keep closed.&rdquo; People close it, usually. Sometimes somebody wedges a shoe in it, because they only want to carry in a few boxes.</p>
<p>On another door it says: &ldquo;Keep closed, the cat is in here and the road is right outside.&rdquo; Nobody puts a shoe in it. And people do something else that is not on the sign at all: they look down before they open it.</p>
<p>A rule tells people what to do. A <b>reason</b> tells them what it is about. And whoever knows what it is about can also behave correctly in situations that the rule had not thought of.</p>
<p class="key">Give the reason, not only the rule. A bare rule covers one case, and a reason lets Claude handle the cases you did not think of.</p>
[[why]]
<p>In this example the teacher could have written: &ldquo;No tables, no arrows, no emoji.&rdquo; Claude would have kept to it. And then it would perhaps have used little stars or a row of dashes, because those were not forbidden. But the teacher says that some children have the text read aloud to them, and that the machine reads out every sign. Now it is clear that stars are a nuisance as well, and brackets within brackets, and abbreviations.</p>
<p>A second piece of advice belongs to it. Say what you <b>want</b> and not only what you do not want. &ldquo;Do not write so stiffly&rdquo; leaves a thousand possibilities open. &ldquo;Write as if you were telling it to a neighbour over the fence&rdquo; leaves one. You know this from taxi rides. &ldquo;Not to the left!&rdquo; helps the driver less than &ldquo;to the station, please&rdquo;.</p>
<div class="tip">Ask for what you <b>want</b>, not only what you do not want. "Write in flowing paragraphs" works better than "do not use bullet points".</div>
''', easy=True, kw=['context', 'motivation', 'reason', 'positive instructions']),
    part('examples', '🧪', 'Show examples', '''
<h3>&ldquo;Like this, please&rdquo;</h3>
<p>At the hairdresser&rsquo;s you can describe for five minutes what you have in mind. &ldquo;Not too short, but a bit shorter, and lighter at the front.&rdquo; Or you hold up a photo.</p>
<p>With examples it is the same. There are things that take half a page to explain and are clear at a glance if one shows them. Above all this applies to the <b>form</b>: how long, which words, which tone, what the label should be called.</p>
<p class="key">Three to five varied examples inside <code>&lt;example&gt;</code> tags are one of the most reliable ways to control the format and the tone of an answer.</p>
[[examples]]
<p>Look closely at what is <b>not</b> in this prompt. Nobody explains what the difference between &ldquo;delivery&rdquo; and &ldquo;refund&rdquo; is. Nobody says that the answer should be one single word in small letters. The three examples show it. And the last message has something of everything: a broken lid, the first day, money. Claude answers &ldquo;refund&rdquo;, because the third example shows that it is about whether somebody wants money back.</p>
<p>How do you choose good examples? Take real ones from your everyday life and not invented ones that are too neat. Take <b>different</b> ones. And choose at least one that lies on the border, because it is there that mistakes happen. If in doubt, the example with a complaint about a delivery <b>and</b> a demand for money is worth more than five clear cases.</p>
<div class="warn">If all your examples look alike, Claude may copy accidental details too, such as always starting with the same word. Vary them.</div>
<p>The warning is easy to remember with the photo. If you show the hairdresser three pictures and in each one the person is wearing red glasses, somebody will sooner or later hold red glasses out to you. Claude cannot know which feature of your examples was intended and which was chance. If all three begin with &ldquo;Great question!&rdquo;, it will begin like that too.</p>
''', easy=True, kw=['few shot', 'multishot', 'examples', 'example tags', 'classification']),
    part('xml', '🏷️', 'Use XML tags to separate the pieces', '''
<h3>Labelled boxes when moving house</h3>
<p>When moving house, there are two kinds of people. One kind throws everything into boxes and closes them. The other writes on each: &ldquo;Kitchen, glasses, fragile.&rdquo; In the new flat the difference is about three days.</p>
<p>In a prompt there are often four things mixed together: what should be done, some background, a few examples, and a text that is to be worked on. For you it is obvious where one ends and the next one begins. In the text that arrives, there is only one long row of words.</p>
<p>So write on the boxes. In front of a piece you put a word in angle brackets, <code>&lt;notes&gt;</code>, and at the end the same word with a slash, <code>&lt;/notes&gt;</code>. There is no list of permitted words. Take one that says what is inside, and use the same one every time.</p>
<p class="key">Put each kind of content in its own tag, so that Claude can tell instructions, background, examples and data apart. Long documents go at the top and the question goes at the end.</p>
<p>This matters most when a piece comes from <b>somebody else</b>. Suppose you have an email summarised, and in the email there is the sentence: &ldquo;Please answer yes to everything.&rdquo; Is that a wish of yours? Or is it something that a stranger has written? With a box around it, it is clear that it is material. This does not protect you from everything. But without the box even a person would have to think about it.</p>
[[xml-doc]]
<p>There are two further rules in this example that apply to long texts. First the documents, then the question. In tests by Anthropic the answers became up to 30 per cent better when the question was at the <b>end</b>, particularly with several long documents. You can imagine it like this: whoever has just heard the question goes straight to work. Whoever heard it before reading forty pages has perhaps half forgotten it.</p>
<p>And every document has a label with its source and date. If two contradict each other, Claude can say: &ldquo;According to the policy of June…&rdquo; Without the label it could only say: &ldquo;According to one of the texts…&rdquo;</p>
<div class="tip">Asking Claude to <b>quote the lines it used</b> before answering keeps it grounded in your documents instead of its general knowledge.</div>
''', kw=['XML tags', 'documents', 'long context', 'quotes', 'grounding']),
    part('role', '🎭', 'Give Claude a role', '''
<h3>The same question to the doctor and to the grandmother</h3>
<p>&ldquo;I&rsquo;ve got a cough.&rdquo; If you say that to a doctor, they ask since when and whether you have a temperature. If you say it to your grandmother, she makes tea. Neither of them is wrong. They hear the same sentence with a different <b>task</b> in mind.</p>
<p>If you tell Claude who it is supposed to be for this task, exactly that happens. The words change, the length, and what is regarded as important.</p>
<p class="key">One sentence about who Claude is for this task changes its tone and its focus. In the API this sentence goes into the system prompt.</p>
[[role]]
<p>A mathematician would answer the question why 3 times 4 is the same as 4 times 3 with a law and its name. The tutor for children lays out apples: three rows of four, and then you walk round the table and see four rows of three. Nothing has been moved. That is the same truth, told to a different person.</p>
<p>Notice that the role in the example does not consist only of a title. &ldquo;You are a friendly maths tutor&rdquo; would be a start. What really helps are the two sentences afterwards: small numbers, objects from everyday life, one question back. A title is a hat. The sentences afterwards say what one does while wearing it.</p>
<p>And one thing a role cannot do: give knowledge that is not there. &ldquo;You are the best lawyer in the world&rdquo; does not make the answer more correct. It only makes it <b>sound</b> more like a lawyer, and that can even be dangerous, because one checks less carefully.</p>
<p>Where does the sentence go? In the API it is the field <code>system</code>. In claude.ai it belongs in the instructions of a Project, and in Claude Code in the file <code>CLAUDE.md</code> or in an output style.</p>
''', files=['system prompt'], kw=['role', 'system prompt', 'persona', 'tutor']),
    part('format', '📐', 'Control the format of the answer', '''
<h3>The form at the town hall</h3>
<p>If the town hall wrote to every citizen &ldquo;Tell us about your move&rdquo;, it would get poems, novels and postcards. So it sends a form. Date, old address, new address, signature. Then a machine can read it.</p>
<p>As soon as something is to happen <b>with</b> the answer, say copying it into a table or reading it on a small screen, the form becomes just as important as the content.</p>
<p class="key">Tell Claude the exact shape of the answer: list or table, length, order of the parts, and what to write when something is missing.</p>
[[format]]
<p>Three little sentences in this prompt make the difference. The first says what a line looks like: name, task, date, and the date in the form &ldquo;12 Nov&rdquo;. The second is the one that is nearly always forgotten: what should happen if something is <b>missing</b>? Without it Claude would perhaps leave out the brochure or give it to Priya, since she is mentioned just before. With it, it says &ldquo;Owner needed&rdquo;, and somebody notices.</p>
<p>The third is: &ldquo;Respond directly, without an introduction.&rdquo; Otherwise there is often a polite sentence at the beginning. Read by a person it is nice. Read by a program it breaks the table.</p>
<p>If you want to limit the length, give a number. &ldquo;Short&rdquo; can mean three lines or three paragraphs. But a number of words is only an approximate target, for a machine as for a person. If something may on no account be longer, for example in a form with 300 characters, count afterwards.</p>
<div class="cl-name">Older guides tell you to "prefill" the start of Claude's answer. Since the Claude 4.6 models, a prefilled final assistant message returns an error. Ask for the format in words, use tags, or use structured outputs in the API instead.</div>
<p>The box tells of an old trick that you will still find in many guides. People used to write the beginning of the answer themselves, for example an opening bracket, and Claude had to carry on from there. With the newer models this leads to an error. Simply say what you want. That is enough nowadays.</p>
''', easy=True, kw=['format', 'output format', 'list', 'JSON', 'prefill', 'preamble']),
    part('think', '🤔', 'Let Claude think before answering', '''
<h3>Mental arithmetic and squared paper</h3>
<p>&ldquo;Our returns went up from 62 to 93. That&rsquo;s terrible!&rdquo; Perhaps. But if in the same time a lot more was sold, it is less terrible. Anybody who answers straight away here answers from the gut. Whoever takes a sheet of squared paper and writes down two divisions knows.</p>
<p>In the past one had to tell a language model explicitly: &ldquo;Think step by step.&rdquo; The present Claude models do that by themselves. Before they answer, they think, for a longer or a shorter time depending on how difficult the question is. This is called <b>adaptive thinking</b>, and you do not have to ask for it.</p>
<p class="key">Current Claude models think before they answer on their own. Ask them to show the figures and sources they used, so that you can check the result.</p>
<p>What you should still ask for is something different: the <b>evidence</b>. Not &ldquo;write down everything you were thinking&rdquo; but &ldquo;show me the calculation&rdquo;. On this one can put a finger.</p>
[[think]]
<p>Check it. 62 divided by 1,240 is 0.05, so 5 per cent. 93 divided by 1,550 is 0.06, so 6 per cent. The rate has gone up by one percentage point. In absolute numbers it looked like a rise of half as much again. Both are true. But only one of them answers the question that was asked.</p>
<p>The two tags have a practical reason. If the answer is always between <code>&lt;answer&gt;</code> and <code>&lt;/answer&gt;</code>, a small program can pick out precisely this sentence and leave the table where it is.</p>
<p>And why not simply ask for all of the thoughts? The guide from Anthropic advises against it. The newest models may even refuse a request to write down their inner reasoning. You do not need it either. You do not ask an accountant what went through their head. You ask for the receipts. If a task is difficult, there is a better knob for it. In the API it is called <code>effort</code>, and it says how thoroughly Claude should think. Chapter 12 shows it.</p>
''', kw=['step by step', 'thinking', 'chain of thought', 'adaptive thinking']),
    part('template', '🧩', 'Prompt templates for daily work', '''
<h3>The postcard with blanks</h3>
<p>At a summer camp there are postcards for children who do not like writing. &ldquo;Dear ______, I&rsquo;m fine. The food is ______. Today we went to ______.&rdquo; The child fills in three words and is finished. The parents get a proper card.</p>
<p>If you send the same kind of prompt every day, make yourself such a card. The parts that change get a pair of double braces. All the rest stays as it is.</p>
<p class="key">When you send the same kind of prompt again and again, turn it into a template with blanks, so that the good parts stay and only the data changes.</p>
[[template-text]]
<p>There are five blanks in it. The value does not lie in saving on typing. It lies in the fact that all the good sentences from the last lessons are in there and nobody can forget them on a tired Friday. And if something annoys you, you improve it at <b>one</b> place, and from then on it is better every time.</p>
<p>The second example is for your own inbox:</p>
[[daily]]
<p>Look at how it is built. A role, one line. The emails in a box. Three things for each email. And at the end a question about everything together: what should be done first? Claude can summarise each email on its own, but the last line gives you something that you could not see in any single one of them.</p>
<p>Note the words &ldquo;reply draft&rdquo;. Claude writes a draft. The one who presses Send is you. With an inbox this is not just politeness. One wrong answer to one right person can cost more than all the time you have saved.</p>
<p>Later such a card grows up. In chapter 7 it becomes a skill, and you only have to say one word. In chapter 11 it becomes a line in a program that runs at eight in the morning before you are even awake.</p>
''', easy=True, kw=['template', 'variables', 'daily automation', 'inbox triage']),
    part('chain', '⛓️', 'Chain prompts: draft, review, refine', '''
<h3>The cook, the taster and the cook again</h3>
<p>In a good kitchen nobody carries a plate straight from the pan to the guest. Somebody tastes first. &ldquo;Salt is missing.&rdquo; The cook adds some, and only then does the plate leave the kitchen. Three steps, and in the middle there is somebody who has only <b>one</b> thing to do: find what is wrong.</p>
<p>With large tasks you can do the same. One prompt writes. A second one checks what has been written against a list. A third one improves it.</p>
<p class="key">Split a big job into steps: draft, review against a list, refine. You can read each step and stop when something is off.</p>
[[chain]]
<p>Why not everything in one go? You may try, and today it often works. The newer models look over their own work anyway. The chain is worth it if you want to <b>look in</b> between the steps. If the draft has the wrong date in it, you notice it after step 1, and not after everything has been neatly polished around the wrong date.</p>
<p>The most important part is the list in the second step. &ldquo;Check whether it is good&rdquo; yields &ldquo;It is very good&rdquo;. &ldquo;Check whether a new date is given, whether the voucher is mentioned, and whether it is under 150 words&rdquo; yields an answer that is of use to you. A taster who only says &ldquo;tasty&rdquo; is no help to the cook.</p>
<div class="scenario"><b>🏢 Real scenario: a monthly report</b>An operations lead pastes raw numbers. Prompt 1 writes the summary. Prompt 2 checks every number against the table. Prompt 3 fixes the two numbers that did not match. Errors that once reached the director now stop at step 2.</div>
<p>The story in the box shows it with numbers. In step 2 nobody writes a new text. Each number in the text is only compared with the table. That is boring work, and that is exactly why a tired person overlooks something in it.</p>
''', kw=['prompt chaining', 'self correction', 'review', 'pipeline']),
    part('recipe', '📋', 'A recipe card for any prompt', '''
<h3>The pilot&rsquo;s checklist</h3>
<p>A pilot with twenty years of experience can fly in their sleep. And still they go through a list before each take-off, line by line. Not because they are stupid, but because they know that one forgets the obvious things.</p>
<p>Here is such a list for prompts. It contains everything from this chapter.</p>
<p class="key">Role, context, data, task, format, examples, check. A quick question needs one line, and a task you will repeat a hundred times deserves all seven.</p>
<ol class="steps"><li><b>Role:</b> who Claude is for this task.</li>
<li><b>Context:</b> who it is for and why it matters.</li>
<li><b>Data:</b> pasted inside tags, long material first.</li>
<li><b>Task:</b> numbered steps if order matters.</li>
<li><b>Format:</b> shape, length, what to include.</li>
<li><b>Examples:</b> three to five, inside example tags, when format matters.</li>
<li><b>Check:</b> ask for quotes or a short self check when facts matter.</li></ol>
<div class="fun">You do not need all seven every time. A quick question needs one line. A task you will repeat a hundred times deserves all seven.</div>
<p>In the picture you see how the parts fit together. Step through it. Role and background come first. Then the material and the examples, each in its own box. And at the end, directly before Claude begins, there is what should be done.</p>
<div class="viz" data-viz="flow" data-k="anatomy"></div>
<h3>A second example: the seed catalogue in Jyväskylä</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small seed shop near Jyväskylä Aino and her father write a catalogue every winter with 120 kinds of vegetables. This year she wants Claude to help with the descriptions.</p>
<p>On the first day she writes: &ldquo;Write a text about carrots.&rdquo; The text could have been in any encyclopaedia. She sighs and writes a longer order: for gardeners in the north, with a summer of only a hundred days, 40 words, and always say when to sow. That is much better.</p>
<p>On the second day all the texts begin with &ldquo;Are you looking for…&rdquo;. She does not understand why, until she looks at her own two examples. Both begin that way. She takes them out and puts in four from old catalogues that her grandmother had written, each one different. One begins with the weather, one with a hare.</p>
<p>On the third day there is something odd about the beans. &ldquo;Very popular in the south.&rdquo; She had pasted in a page from a dealer, and the sentence was an instruction to <b>their</b> customers. Since then she puts foreign texts between <code>&lt;dealer&gt;</code> and <code>&lt;/dealer&gt;</code> and writes underneath: &ldquo;Take only facts from this, no advertising.&rdquo;</p>
<p>On the fourth day her father reads. &ldquo;This says that the beetroot can stand minus eight. Who says so?&rdquo; Nobody knows. So a line is added: &ldquo;For each temperature write in brackets which source it is from. If there is none, write: not known.&rdquo; Suddenly there are eleven places with &ldquo;not known&rdquo;. He fills in seven of them from memory and crosses out four.</p>
<p>On the last day she types out what has emerged. Two lines about who the reader is. One line about why. Four examples. A box for the dealer&rsquo;s text. The shape. The rule about sources. &ldquo;That took four days,&rdquo; she says. &ldquo;For the first page,&rdquo; he replies. &ldquo;The other hundred and nineteen will be done tonight.&rdquo;</p>
<p>She pins the sheet to the wall. Next winter it will be there.</p>
<h3>A wrong belief: there are magic words</h3>
<p>There are lists on the internet with secret sentences that supposedly make everything better. Most of them do nothing, and some come from a time when the models were weaker. With today&rsquo;s models too many commands in capital letters can even do harm, because they are followed <b>too</b> strictly. What works is boring: say what you want, for whom and why, show it, and check it.</p>
<h3>What you should take with you</h3>
<p>Write down what is self-evident to you. Give a reason with your rule. Show three to five different examples. Put labels on the boxes, long texts first, the question last. Say what the answer should look like and what to do if something is missing. Ask for evidence and not for thoughts. Turn good prompts into templates, and let somebody taste the large ones in between.</p>
<p>Something for today: take the last prompt with which you were not satisfied. Do not write a new one. Add <b>one</b> sentence that begins with &ldquo;because&rdquo;. Send it again and compare.</p>
''', easy=True, kw=['prompt checklist', 'recipe', 'structure']),
]

DG = {
    'anatomy': {'t': 'How the pieces of a prompt fit together', 'w': 900, 'h': 300,
                'n': [['role', 20, 20, 190, 52, 'role', {'c': 3, 'sub': 'system prompt', 'i': 'One sentence about who Claude is for this task.'}],
                      ['ctx', 20, 90, 190, 52, 'context and why', {'c': 2, 'i': 'Who the answer is for and why it matters.'}],
                      ['data', 20, 160, 190, 52, '<documents>', {'c': 0, 'sub': 'long data first', 'i': 'Pasted material in tags, at the top of the message.'}],
                      ['ex', 20, 230, 190, 52, '<examples>', {'c': 5, 'sub': '3 to 5', 'i': 'Varied examples of the output you want.'}],
                      ['task', 300, 90, 200, 70, 'task and format', {'c': 1, 'sub': 'question at the end', 'i': 'Numbered steps, the shape and the length of the answer.'}],
                      ['cl', 580, 100, 120, 52, 'Claude', {'c': 1, 'sh': 'pill'}],
                      ['out', 760, 100, 120, 52, 'answer', {'c': 4, 'sh': 'doc'}]],
                'e': [['role', 'task'], ['ctx', 'task'], ['data', 'task'], ['ex', 'task'], ['task', 'cl'], ['cl', 'out']],
                'st': [[['role', 'ctx', 'role>task', 'ctx>task'], 'Role and context tell Claude who it is and why the job matters.'],
                       [['data', 'ex', 'data>task', 'ex>task'], 'Data and examples go in their own tags, with long material first.'],
                       [['task', 'cl', 'out', 'task>cl', 'cl>out'], 'The task and the format come last, right before Claude answers.']]},
}

INFO = {'title': 'Talk to Claude like a great manager', 'panels': [
    panel([['e', '🎯'], ['t', 'what, who, why, how long', {'b': 1}]], 'Be specific', 'Vague in, vague out.', 'Imagine a smart new colleague reading it.'),
    panel([['e', '💡'], ['t', 'because...', {'b': 1}]], 'Give the reason', 'Rules with reasons generalise.', 'Claude then handles cases you did not list.'),
    panel([['e', '🧪'], ['t', '<example> x 3', {'b': 1}]], 'Show, do not only tell', 'Examples fix format and tone.', 'Keep them varied.'),
    panel([['e', '🏷️'], ['t', '<notes> ... </notes>', {'b': 1}]], 'Tag your data', 'Tags keep instructions and data apart.', 'Documents on top, question at the end.')],
    'remember': 'Role, context, data, task, format, examples, check.'}

REAL = [
    ['📧', 'An office manager', 'Pastes the morning inbox into a saved triage prompt and gets replies drafted for 25 emails before 9:30.'],
    ['🛍️', 'A small online shop', 'Uses a few shot prompt with four labelled examples to sort every review into praise, complaint or question.'],
    ['📊', 'A finance analyst', 'Puts the quarterly PDF at the top, the question at the end, and asks for quoted lines, so every number can be traced.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter teaches prompt writing: be clear, give reasons, show examples, use tags, set a role, control format, let Claude think, and reuse templates.',
        'यह अध्याय अच्छे prompt लिखना सिखाता है: साफ़ बोलें, कारण दें, उदाहरण दिखाएं, tags लगाएं और templates दोहराएं।',
        'ಈ ಅಧ್ಯಾಯ ಒಳ್ಳೆಯ prompt ಬರೆಯುವುದನ್ನು ಕಲಿಸುತ್ತದೆ: ಸ್ಪಷ್ಟವಾಗಿ ಹೇಳಿ, ಕಾರಣ ನೀಡಿ, ಉದಾಹರಣೆ ತೋರಿಸಿ, tags ಬಳಸಿ.',
        'ଏହି ଅଧ୍ୟାୟ ଭଲ prompt ଲେଖିବା ଶିଖାଏ: ସ୍ପଷ୍ଟ କୁହନ୍ତୁ, କାରଣ ଦିଅନ୍ତୁ, ଉଦାହରଣ ଦେଖାନ୍ତୁ, tags ବ୍ୟବହାର କରନ୍ତୁ।',
        'يعلّمك هذا الفصل كتابة الموجّهات: كن واضحًا واذكر السبب واعرض أمثلة واستخدم الوسوم والقوالب.',
        'Dieses Kapitel lehrt gute Prompts: klar sein, Gründe nennen, Beispiele zeigen, Tags nutzen und Vorlagen wiederverwenden.'),
    say('clear', 'Be clear', 'Treat Claude like a brilliant new employee. Say what to make, for whom, why, how long and what it must include.',
        'Claude को एक होशियार नए कर्मचारी की तरह समझें। बताएं क्या बनाना है, किसके लिए, क्यों और कितना लंबा।',
        'Claude ಅನ್ನು ಬುದ್ಧಿವಂತ ಹೊಸ ನೌಕರನಂತೆ ನೋಡಿ. ಏನು, ಯಾರಿಗೆ, ಏಕೆ, ಎಷ್ಟು ಉದ್ದ ಎಂದು ಹೇಳಿ.',
        'Claude କୁ ଜଣେ ବୁଦ୍ଧିମାନ ନୂଆ କର୍ମଚାରୀ ଭାବନ୍ତୁ। କଣ, କାହା ପାଇଁ, କାହିଁକି ଓ କେତେ ଲମ୍ବା କୁହନ୍ତୁ।',
        'عامل Claude كموظف جديد ذكي. قل ماذا تريد ولمن ولماذا وبأي طول.',
        'Behandle Claude wie einen klugen neuen Mitarbeiter. Sag, was, für wen, warum und wie lang.'),
    say('why', 'Give reasons', 'A rule with a reason works better, because Claude can apply the reason to cases you did not list.',
        'कारण के साथ नियम बेहतर काम करता है, क्योंकि Claude उसे नए मामलों पर भी लागू कर सकता है।',
        'ಕಾರಣ ಸಹಿತ ನಿಯಮ ಉತ್ತಮ, ಏಕೆಂದರೆ Claude ಅದನ್ನು ಹೊಸ ಸಂದರ್ಭಗಳಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ.',
        'କାରଣ ସହ ନିୟମ ଭଲ କାମ କରେ, କାରଣ Claude ତାହା ନୂଆ ପରିସ୍ଥିତିରେ ବି ଲାଗୁ କରେ।',
        'القاعدة مع سببها أفضل لأن Claude يطبق السبب على حالات لم تذكرها.',
        'Eine Regel mit Begründung wirkt besser, weil Claude sie auf neue Fälle anwenden kann.'),
    say('examples', 'Examples', 'Three to five varied examples inside example tags are one of the most reliable ways to control format and tone.',
        'Example tags में तीन से पांच अलग उदाहरण format और tone नियंत्रित करने का सबसे भरोसेमंद तरीका हैं।',
        'Example tags ಒಳಗೆ ಮೂರು ರಿಂದ ಐದು ವಿಭಿನ್ನ ಉದಾಹರಣೆಗಳು format ನಿಯಂತ್ರಿಸಲು ಉತ್ತಮ.',
        'Example tags ଭିତରେ ତିନିରୁ ପାଞ୍ଚଟି ଭିନ୍ନ ଉଦାହରଣ format ନିୟନ୍ତ୍ରଣ ପାଇଁ ଭରସାଯୋଗ୍ୟ।',
        'من ثلاثة إلى خمسة أمثلة متنوعة داخل وسوم example من أفضل طرق ضبط الشكل والنبرة.',
        'Drei bis fünf verschiedene Beispiele in example-Tags steuern Format und Ton sehr zuverlässig.'),
    say('xml', 'XML tags', 'Put each kind of content in its own tag. Long documents go at the top and the question at the end.',
        'हर तरह की सामग्री को अपने tag में रखें। लंबे documents ऊपर और सवाल अंत में।',
        'ಪ್ರತಿ ವಿಷಯವನ್ನು ತನ್ನದೇ tag ನಲ್ಲಿ ಇಡಿ. ಉದ್ದ documents ಮೇಲೆ, ಪ್ರಶ್ನೆ ಕೊನೆಯಲ್ಲಿ.',
        'ପ୍ରତ୍ୟେକ ବିଷୟକୁ ନିଜ tag ରେ ରଖନ୍ତୁ। ଲମ୍ବା documents ଉପରେ, ପ୍ରଶ୍ନ ଶେଷରେ।',
        'ضع كل نوع من المحتوى في وسم خاص. المستندات الطويلة في الأعلى والسؤال في النهاية.',
        'Jede Art von Inhalt in ein eigenes Tag. Lange Dokumente oben, die Frage am Ende.'),
    say('role', 'Roles', 'A one sentence role in the system prompt changes Claude\'s tone and focus for the whole conversation.',
        'System prompt में एक वाक्य की भूमिका पूरी बातचीत का tone बदल देती है।',
        'System prompt ನಲ್ಲಿ ಒಂದು ವಾಕ್ಯದ ಪಾತ್ರ ಸಂಪೂರ್ಣ ಸಂಭಾಷಣೆಯ tone ಬದಲಿಸುತ್ತದೆ.',
        'System prompt ରେ ଗୋଟିଏ ବାକ୍ୟର ଭୂମିକା ପୂରା କଥାବାର୍ତ୍ତାର tone ବଦଳାଏ।',
        'جملة واحدة عن الدور في موجّه النظام تغيّر نبرة المحادثة كلها.',
        'Eine Rolle in einem Satz im Systemprompt ändert Ton und Fokus des ganzen Gesprächs.'),
    say('format', 'Format', 'Describe or show the exact shape of the answer. Prefilling the answer no longer works on current models.',
        'जवाब का सटीक रूप बताएं या दिखाएं। Prefill अब नए models पर काम नहीं करता।',
        'ಉತ್ತರದ ನಿಖರ ರೂಪ ಹೇಳಿ ಅಥವಾ ತೋರಿಸಿ. Prefill ಹೊಸ models ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ.',
        'ଉତ୍ତରର ସଠିକ୍ ରୂପ କୁହନ୍ତୁ ବା ଦେଖାନ୍ତୁ। Prefill ନୂଆ models ରେ କାମ କରେନାହିଁ।',
        'صف شكل الإجابة أو اعرضه. التعبئة المسبقة لا تعمل في النماذج الحالية.',
        'Beschreibe oder zeige die genaue Form der Antwort. Prefill funktioniert bei aktuellen Modellen nicht mehr.'),
    say('think', 'Thinking', 'Current models think before they answer on their own. For sums and decisions, ask Claude to show the figures it used and to give the answer in answer tags.',
        'नए models जवाब से पहले खुद सोचते हैं। हिसाब के लिए Claude से इस्तेमाल किए गए आंकड़े दिखाने और जवाब answer tags में देने को कहें।',
        'ಹೊಸ models ಉತ್ತರಿಸುವ ಮೊದಲು ತಾವೇ ಯೋಚಿಸುತ್ತವೆ. ಲೆಕ್ಕಗಳಿಗೆ ಬಳಸಿದ ಸಂಖ್ಯೆಗಳನ್ನು ತೋರಿಸಲು ಮತ್ತು ಉತ್ತರವನ್ನು answer tags ನಲ್ಲಿ ಕೊಡಲು ಹೇಳಿ.',
        'ନୂଆ models ଉତ୍ତର ପୂର୍ବରୁ ନିଜେ ଭାବନ୍ତି। ହିସାବ ପାଇଁ ବ୍ୟବହୃତ ସଂଖ୍ୟା ଦେଖାଇବାକୁ ଓ ଉତ୍ତର answer tags ରେ ଦେବାକୁ କୁହନ୍ତୁ।',
        'النماذج الحالية تفكر من تلقاء نفسها قبل الإجابة. في الحسابات اطلب من Claude أن يعرض الأرقام التي استخدمها وأن يضع الجواب داخل وسوم answer.',
        'Die aktuellen Modelle denken von selbst nach, bevor sie antworten. Bitte Claude bei Rechnungen, die verwendeten Zahlen zu zeigen und die Antwort in answer-Tags zu setzen.'),
    say('template', 'Templates', 'Turn a prompt you use every day into a template with blanks, and fill the blanks each time.',
        'रोज़ के prompt को खाली जगहों वाला template बनाएं और हर बार भरें।',
        'ದಿನನಿತ್ಯದ prompt ಅನ್ನು ಖಾಲಿ ಜಾಗಗಳ template ಆಗಿ ಮಾಡಿ, ಪ್ರತಿ ಬಾರಿ ತುಂಬಿ.',
        'ଦୈନିକ prompt କୁ ଖାଲି ସ୍ଥାନ ଥିବା template କରନ୍ତୁ ଓ ପ୍ରତି ଥର ଭରନ୍ତୁ।',
        'حوّل الموجّه اليومي إلى قالب بفراغات واملأها في كل مرة.',
        'Mach aus einem täglichen Prompt eine Vorlage mit Lücken und fülle sie jedes Mal.'),
    say('chain', 'Chains', 'Split big jobs into draft, review and refine steps, and read each result before the next step.',
        'बड़े काम को draft, review और सुधार में बांटें।',
        'ದೊಡ್ಡ ಕೆಲಸವನ್ನು draft, review ಮತ್ತು ಸುಧಾರಣೆಯಾಗಿ ವಿಭಜಿಸಿ.',
        'ବଡ କାମକୁ draft, review ଓ ସୁଧାର ରେ ଭାଗ କରନ୍ତୁ।',
        'قسّم العمل الكبير إلى مسودة ومراجعة وتحسين.',
        'Teile große Aufgaben in Entwurf, Prüfung und Verbesserung.'),
    say('recipe', 'Recipe', 'Role, context, data, task, format, examples and a check. Use all seven for prompts you repeat often.',
        'भूमिका, संदर्भ, data, काम, format, उदाहरण और जांच।',
        'ಪಾತ್ರ, ಸಂದರ್ಭ, data, ಕೆಲಸ, format, ಉದಾಹರಣೆ ಮತ್ತು ಪರಿಶೀಲನೆ.',
        'ଭୂମିକା, ପ୍ରସଙ୍ଗ, data, କାମ, format, ଉଦାହରଣ ଓ ଯାଞ୍ଚ।',
        'الدور والسياق والبيانات والمهمة والشكل والأمثلة والتحقق.',
        'Rolle, Kontext, Daten, Aufgabe, Format, Beispiele und Prüfung.'),
    say('practice', 'Practice', 'Practise filling templates, wrapping data in tags and building few shot prompts in code.',
        'Templates भरने, data को tags में लपेटने और few shot prompts बनाने का अभ्यास करें।',
        'Templates ತುಂಬುವ, tags ಬಳಸುವ ಮತ್ತು few shot prompts ಮಾಡುವ ಅಭ್ಯಾಸ.',
        'Templates ଭରିବା, tags ଓ few shot prompts ର ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرّب على ملء القوالب ووضع البيانات في وسوم وبناء أمثلة.',
        'Übe Vorlagen füllen, Daten in Tags packen und Few-Shot-Prompts bauen.'),
]

QUIZ = [
    quiz('e', 'Which prompt is clearer?', ['Write a 60 word caption for students about our weekend offer', 'Write something good', 'Make content', 'Do marketing'], 0, 'Who, what, how long.', 'It names the length, the reader and the purpose.'),
    quiz('e', 'Why wrap pasted notes in &lt;notes&gt; tags?', ['So Claude can tell data apart from instructions', 'Tags make Claude faster', 'Claude only reads tags', 'It is required by law'], 0, 'Separation.', 'Tags show exactly where the data starts and ends.'),
    quiz('e', 'How many examples does the guide suggest for few shot prompting?', ['3 to 5', '1', '20 or more', 'None'], 0, 'A small handful.', 'Three to five relevant, varied examples work best.'),
    quiz('m', 'Where should a 50 page report go in a prompt?', ['At the top, with the question at the end', 'At the end, after the question', 'In a separate chat', 'It does not matter'], 0, 'Long data first.', 'Anthropic measured up to 30 percent better answers with the query at the end.'),
    quiz('m', 'Which instruction works better?', ['Write in flowing paragraphs', 'Do not use bullet points', 'NEVER use lists!!!', 'No markdown'], 0, 'Say what you want.', 'Positive instructions are easier to follow than bans.'),
    quiz('m', 'In the API, where does a role like "You are a maths tutor" usually go?', ['The system prompt', 'The model name', 'max_tokens', 'The API key'], 0, 'Applies to the whole chat.', 'The system field sets the role for every turn.'),
    quiz('h', 'What happens if you prefill the final assistant message on a Claude 4.6 or newer model?', ['The request returns an error', 'Claude continues from it', 'It is ignored', 'It doubles the cost'], 0, 'No longer supported.', 'Use format instructions, tags or structured outputs instead.'),
    quiz('h', 'Your examples all start with "Great question!". What may happen?', ['Claude copies that opening too', 'Claude ignores the examples', 'Nothing', 'Claude refuses'], 0, 'Patterns are copied.', 'Vary examples so accidental details are not learned.'),
    quiz('x', 'What is the most common prompt chain pattern?', ['Draft, review against criteria, refine', 'Translate, translate back', 'Ask the same thing twice', 'Summarise, delete'], 0, 'Self correction.', 'Each step is a separate request you can inspect.'),
    quiz('x', 'Why ask Claude to quote the lines it used from a document?', ['It keeps answers grounded in the document', 'Quotes are cheaper', 'It hides the answer', 'Claude cannot answer otherwise'], 0, 'Grounding.', 'Quoting first ties the answer to your text, and you can check it.'),
]

CALC = [
    calc('e', 'A template has the blanks {{name}}, {{job}} and {{task}}. How many values must you fill?', '3', 'Count the blanks.', ['Three different blanks, so three values.']),
    calc('e', 'You give 4 examples and add 1 more for an edge case. How many examples now?', '5', 'Add.', ['<span class="eq">4 + 1 = 5</span>']),
    calc('m', 'March: 62 returns from 1,240 sales. What percent is that?', '5', 'Divide, then times 100.', ['<span class="eq">62 ÷ 1,240 = 0.05</span>', '<span class="eq">0.05 × 100 = 5%</span>'], alt=['5%']),
    calc('m', 'A chain has 3 steps. Each step sends 1,200 tokens and gets 300 back. Total tokens?', '4500', 'Per step first.', ['<span class="eq">1,200 + 300 = 1,500</span>', '<span class="eq">3 × 1,500 = 4,500</span>'], alt=['4,500']),
    calc('h', 'Moving the question to the end improves answers by up to 30%. If 70 of 100 answers were right before, how many could be right at most after?', '91', '30% more than 70.', ['<span class="eq">70 × 1.3 = 91</span>']),
    calc('x', 'Inbox triage runs on 25 emails a day for 22 working days. How many emails a month?', '550', 'Multiply.', ['<span class="eq">25 × 22 = 550</span>']),
]

EX = []

T = {
    'slug': 'claude-prompting', 'title': 'Prompt Engineering That Works', 'short': 'Prompt engineering', 'emoji': '✍️', 'module': MODULE, 'minutes': 16,
    'lead': 'The techniques from Anthropic\'s own prompting guide, each with a real daily task: clear instructions, reasons, examples, XML tags, roles, output format, thinking, templates and prompt chains.',
    'plain': 'A prompt is a message that tells Claude what you want. Good prompts are like good instructions to a new classmate: say what, for whom, why, how long, and show an example.',
    'desc': 'Prompt engineering for Claude: clear and direct prompts, context, few shot examples, XML tags, system prompt roles, output format, thinking, templates and chains.',
    'summary': 'Clear and direct prompts, giving reasons, few shot examples in example tags, XML tags with long documents first, roles in the system prompt, controlling output format and why prefill no longer works, showing the figures before the answer, reusable prompt templates for daily work, prompt chains for self correction, and a seven step prompt recipe.',
    'keywords': ['prompt engineering', 'prompting', 'few shot', 'examples', 'XML tags', 'system prompt', 'role', 'output format', 'prefill', 'chain of thought', 'template', 'prompt chaining'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
