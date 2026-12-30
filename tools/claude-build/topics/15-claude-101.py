# Chapter 15: Claude 101 from Claude Academy, lesson by lesson, and preparing for the Claude Certified Associate exam.
# Facts come from the official Claude 101 course on Claude Academy (academy.claude.com/courses/claude-101, new version
# of December 2026), the Claude Help Center articles on projects, artifacts, skills, memory, connectors, enterprise
# search, research and Cowork, and published summaries of the Claude Certified Associate Foundations exam guide
# (version 1.1, in force since 7 December 2026). All were read in December 2026.
from ckit import part, prompt, md, say, quiz, calc, panel

MODULE = ('🎓', 'Certification prep', 'claude-cert', 'Claude 101 from Claude Academy lesson by lesson, and how to prepare for the Claude Certified Associate exam.')

DOMAINS = [
    ('Output evaluation and quality control', 20),
    ('Workflow design and integration', 18),
    ('Responsible use, data protection and governance', 17),
    ('Task definition and prompting', 15),
    ('Capability, model and context selection', 15),
    ('Configuration and knowledge management', 15),
]
BARS = '<div class="cl-bars">' + ''.join(
    f'<div class="cl-bar" style="--w:{w / 20 * 100:.0f}%"><span>{name}</span><i></i><b>{w}%</b></div>' for name, w in DOMAINS) + '</div>'

CODES = {
    'vague-specific': prompt('''
Vague:     Write something about our new product.

Specific:  You are writing for busy shop owners in India who sell on WhatsApp.
           Write a 120 word announcement for our new billing app, "QuickBill".
           Mention three things: GST invoices in one tap, works offline, Rs 199 a month.
           Tone: friendly and plain. End with one line telling them how to try it free for 14 days.
''', 'The same request, vague and specific', result='The vague prompt gets a generic paragraph. The specific one says who it is for, what to include, how long, what tone and how to end, so the first draft is close to usable.'),
    'project-instr': md('''
# Project instructions: "Claude 101 study buddy"

You are my study partner for the Claude 101 course and the Claude Certified Associate exam.

- Explain each idea in plain words first, then give one real work example.
- When I say "quiz me", ask 5 multiple choice questions, one at a time.
  Wait for my answer before you show whether it was right and why.
- If you are not sure a fact is current, say so and tell me which Help Center page to check.
- Keep answers under 200 words unless I ask for more.
''', 'Project instructions for your own study project'),
    'research-prompt': prompt('''
Research how small clinics in India are using AI for appointment reminders.
I need: 5 real examples with sources, what each one costs if stated,
and the main privacy rules they had to follow. Put the sources at the end.
''', 'A good Research request', result='With Research on, Claude runs several searches that build on each other, reads the pages, and writes a cited answer. It takes longer than a normal reply and uses more of your plan.'),
}

PARTS = [
    part('about', '🎓', 'What Claude 101 is and how you earn the badge', '''
<h3>The first-aid evening and the ambulance</h3>
<p>In a village hall there is a first-aid course on a Saturday. You practise the recovery position on your neighbour, you put on a bandage that slips, and in the afternoon everybody gets a slip of paper: took part. It is not an examination. But next week, when somebody falls off a ladder, you know what to do.</p>
<p>A paramedic is something else. She has learnt for years and has been examined by people who looked very closely.</p>
<p>Both are good, and nobody confuses them. With Claude there are also two such papers, and they are confused all the time. So let us sort this out first.</p>
<p class="key">Claude 101 is a free course that ends with a completion badge, and the Claude Certified Associate exam is a separate, paid test with a pass mark.</p>
<p><b>Claude 101</b> is the Saturday in the village hall. It is a free course from Anthropic, the makers of Claude, on their learning site Claude Academy. It is made for people who want to use Claude for their everyday work. You do not need to be able to program.</p>
<div class="tw"><table class="jt"><tr><th>Section of the course</th><th>Lessons since 22 December 2026</th><th>Covered on this page in</th></tr>
<tr><td>Collaborate with Claude effectively</td><td>Orientation · 1 What is Claude? · 2 Start your first conversation</td><td>Part 2</td></tr>
<tr><td>Extend Claude's capabilities</td><td>3 Connect Claude to your apps · 4 Create artifacts with Claude · 5 Reach your goals with projects · 6 Do tasks your way with skills</td><td>Part 4 and Part 6</td></tr>
<tr><td>Make Claude part of your work</td><td>7 Getting better results · 8 Use Claude wherever you work · 9 What's next · Course quiz · Completion badge</td><td>Part 2, Part 3 and Part 8</td></tr></table></div>
<p>If you come across a list with thirteen or fourteen lessons somewhere, it is about the older version. On 22 December 2026 the course was made anew, with new videos and nine lessons.</p>
<ol class="steps"><li>Open <code>academy.claude.com/courses/claude-101</code> and click <b>Start course</b>. Sign in with a free Claude account, so that your progress is saved.</li>
<li>Work through the orientation and the nine lessons in order. Try each feature in Claude as you read about it. That is how it sticks.</li>
<li>Take the <b>Course quiz</b> and collect your <b>Completion badge</b>.</li></ol>
<div class="viz" data-viz="flow" data-k="path"></div>
<p>Follow the line at the top from left to right, then down. The badge is the end of the course. The arrow to the exam says &ldquo;next level&rdquo;, because hardly anybody needs that one straight away.</p>
<div class="cl-name">Two different things get called "the certificate". The <b>Claude 101 completion badge</b> is free and you get it by finishing the course and its short quiz. The <b>Claude Certified Associate (Foundations)</b> is a separate paid exam with a pass mark, taken with a proctor. Part 9 covers it. This page prepares you for both.</div>
<p>This page follows the course and goes further than it in some places. Desktop, company search, research and the examples by profession are no longer lessons of their own in the new version. You need them at work all the same, so they have stayed here.</p>
''', easy=True, files=['academy.claude.com/courses/claude-101'], kw=['Claude 101', 'Claude Academy', 'Anthropic Academy', 'completion badge', 'certificate of completion', 'course outline', 'free course']),
    part('meet', '👋', 'Meet Claude and get better results', '''
<h3>Back from the polar station</h3>
<p>A friend of yours has spent a year at a research station in the ice. She is clever, has read half a library, and you are glad that she is back. On the first evening you ask: &ldquo;Where shall we go to eat?&rdquo; She says without hesitating: &ldquo;To Gino&rsquo;s, on the corner.&rdquo; Gino closed in March.</p>
<p>She is not lying. She just does not know that she does not know.</p>
<p class="key">Claude knows a great deal, but only up to a certain day, and it can be wrong while sounding quite sure, so check whatever matters.</p>
<ul><li>It has a <b>knowledge cutoff</b>. It does not know about events after its training unless you give it the facts or turn on web search.</li>
<li>It can be <b>wrong and sound sure</b>. Check names, numbers, dates and quotes before you use them.</li></ul>
<p>Both points follow from what Claude is: a <b>large language model</b>. It has read an enormous amount of text and from that it has learnt how one goes on. It does not look things up in a table of facts, unless you give it something to look things up in.</p>
<p>And how do you ask such a friend? You give her what she lacks. Not &ldquo;Write something about our product&rdquo;, but for whom, how long, and what has to be in it.</p>
[[vague-specific]]
<p>Read both and imagine you had to do it yourself. With the first you would have to come back with five questions. With the second you could start at once.</p>
<div class="tw"><table class="jt"><tr><th>Add this</th><th>Example</th></tr>
<tr><td>Who it is for</td><td>"for busy shop owners who sell on WhatsApp"</td></tr>
<tr><td>The task</td><td>"write a 120 word announcement"</td></tr>
<tr><td>Context and facts</td><td>"three features: GST invoices, offline, Rs 199 a month"</td></tr>
<tr><td>Format and tone</td><td>"friendly and plain, end with one call to action"</td></tr>
<tr><td>An example, if you have one</td><td>"here is last month's announcement we liked"</td></tr></table></div>
<p>If the first draft is not right, do not start again from the beginning. Say what bothers you: &ldquo;Shorter, and put the price at the top.&rdquo; That is how you would do it with a colleague too.</p>
<div class="tip">Chapter 2 of this subject goes much deeper into prompting: examples, XML tags, step by step thinking and prompt chains.</div>
''', easy=True, kw=['what is Claude', 'large language model', 'knowledge cutoff', 'first conversation', 'better results', 'specific prompts', 'feedback']),
    part('desktop', '🖥️', 'Chat, Cowork and Code on your desktop', '''
<h3>Three ways of having a gardener</h3>
<p>You can ask your neighbour over the fence how to cut the roses. She tells you, and you do it yourself. You can also ask her to come on Saturday. She brings her wheelbarrow, you open the gate to the front garden, tell her what is to be done, and go shopping. And if you want a greenhouse, somebody comes who can weld.</p>
<p>The app for the computer has these three ways side by side.</p>
<p class="key">Chat gives you advice, Cowork does a longer job on files that you have opened up for it, and Code is for software.</p>
<div class="tw"><table class="jt"><tr><th>Mode</th><th>Best for</th><th>Example</th></tr>
<tr><td><b>Chat</b></td><td>back and forth questions, drafts, ideas</td><td>"Rewrite this email to sound warmer."</td></tr>
<tr><td><b>Cowork</b></td><td>longer tasks with many steps, on your files</td><td>"Sort the 40 PDFs in my Invoices folder by month and make a summary sheet."</td></tr>
<tr><td><b>Code</b></td><td>software work: reading, changing and testing code</td><td>"Fix the failing login test."</td></tr></table></div>
<p><b>Cowork</b> is the one that most people overlook. In a chat you upload one file, get an answer, upload the next. With Cowork you open a folder and say what the result is supposed to look like. Claude makes a plan, you read it, and then it works.</p>
<ul><li>It is part of the paid plans: Pro, Max, Ultra, Team and Enterprise.</li>
<li>Claude can open local files only in folders you connect, and it must ask you before deleting any file for good.</li>
<li>It has permission modes: <b>Manual</b> asks before actions, <b>Auto</b> checks each action for safety first, and <b>Skip</b> runs without checks. Use Skip only for tasks you fully trust.</li>
<li>Cowork uses more of your plan's usage than chat. Use chat for simple tasks and check <b>Settings</b>, then <b>Usage</b>.</li></ul>
<p>Look at the second point. You open <b>one</b> gate and not the whole property. So create a folder for the job, put copies of the files in it, and open only that one. In the first weeks leave the mode on <b>Manual</b>, where Claude asks before each action. When you have seen ten times that it asks about sensible things, you can loosen it.</p>
<div class="scenario"><b>🏫 Real scenario: a school office</b>Every term the office gets 300 fee receipts as PDFs. In Chat, the clerk asks how to name files. In Cowork, she connects the Receipts folder and asks Claude to rename every file as class, roll number and date, then list any receipt with a missing amount. She reviews the plan, presses go, and checks the list at the end.</div>
<p>The clerk does two things right here that cost her three minutes. She reads the plan before it starts. And she looks through the list at the end.</p>
''', easy=True, kw=['Claude Desktop', 'Chat', 'Cowork', 'Code', 'permission modes', 'usage limits']),
    part('organise', '🗂️', 'Projects, artifacts and skills', '''
<h3>The band in the garage</h3>
<p>A band has a rehearsal room. The amplifiers stay there, on the wall hangs the list for the concert, and anybody who comes in knows at once what it is about. That is a <b>project</b>.</p>
<p>At some point there is a recording. You can hand it to somebody, and that person does not need to know anything about the garage. That is an <b>artifact</b>.</p>
<p>And then there are the sheets of music. They do not say what the band is or what it sounded like yesterday. They say how a certain piece goes, note by note, so that it is the same every time. That is a <b>skill</b>.</p>
<p class="key">A project is the room where the background stays, an artifact is the finished piece you can hand over, and a skill is the way a job is done each time.</p>
<div class="tw"><table class="jt"><tr><th>Feature</th><th>What it is</th><th>Use it when</th></tr>
<tr><td><b>Project</b></td><td>a workspace with its own chats, <b>instructions</b> and <b>knowledge</b> files</td><td>you keep coming back to one topic and do not want to repeat the background</td></tr>
<tr><td><b>Artifact</b></td><td>a standalone piece of work Claude makes: a document, slides, a design, a dashboard or a small tool</td><td>the result is something you would show someone or keep editing</td></tr>
<tr><td><b>Skill</b></td><td>a folder of instructions Claude loads only when a task needs it</td><td>a task has steps that should be done the same way every time</td></tr></table></div>
<ul><li>Every plan can use projects. Free accounts can make up to <b>five</b>.</li>
<li>Instructions say how Claude should behave in every chat of the project. Knowledge holds the files it can look things up in.</li>
<li>On paid plans, when the knowledge grows near the context limit, Claude switches to <b>RAG</b> by itself and can hold up to <b>10 times</b> more content. It then searches the files and reads only the relevant parts.</li>
<li>On Team and Enterprise plans you can share a project with <b>Can view</b> or <b>Can edit</b> access.</li></ul>
<p>The third point needs an explanation. With small projects Claude reads everything that you have put in. If it becomes too much, it goes over to looking things up: it searches for the passages that fit your question. That is called RAG. For you hardly anything changes, except that it is now worth giving files names that say what is in them.</p>
[[project-instr]]
<p>This is a project for learning for this chapter. Note the third line. &ldquo;If you are not sure a fact is current, say so.&rdquo; With it you give the friend from the polar station permission to say &ldquo;I don&rsquo;t know&rdquo;.</p>
<ul><li>Claude makes an artifact when the content is substantial and stands on its own, usually more than 15 lines, and you are likely to edit or reuse it.</li>
<li>Your artifacts are saved in the <b>Artifacts</b> tab of the sidebar. They <b>start private</b> to you until you share them.</li>
<li>Docs export to Word, PDF, Markdown or Google Docs. Decks export to PowerPoint, PDF or Google Slides.</li>
<li>An artifact can call Claude itself and work like a small app. No API key is needed, and each person who uses it spends their own plan's usage.</li></ul>
<ul><li>Anthropic's built in skills for Excel, Word, PowerPoint and PDF files are there for every user, and Claude uses them by itself.</li>
<li>Skills need one switch turned on: <b>Settings</b>, then <b>Capabilities</b>, then <b>Create and edit files</b>. In older layouts it is called <b>Code execution and file creation</b>.</li>
<li>Add your own skill as a ZIP: <b>Plugins</b> in the sidebar, then <b>Add</b>, then <b>Upload plugin</b>. In older layouts it is <b>Customize</b>, then <b>Skills</b>. Chapter 7 has a screenshot for each step.</li></ul>
<p>People often ask which of the three they need. Usually all three, one after the other. Your monthly report has a room with the old reports, a way in which it is done, and at the end there is a finished piece.</p>
''', easy=True, files=['Project instructions', 'Project knowledge', 'Artifacts tab', 'SKILL.md'], kw=['projects', 'project knowledge', 'RAG', 'artifacts', 'skills', 'share project', 'Can view', 'Can edit']),
    part('memory', '🧠', 'Memory, past chats and incognito', '''
<h3>The tailor&rsquo;s card index</h3>
<p>The old tailor has a box of cards. On yours it says: left shoulder a little lower, does not like tight collars, wedding in May. You come in after a year, and he picks up where he left off. You do not have to explain anything.</p>
<p>But you may ask him to take out the card and show it to you. You may say: &ldquo;Cross out the thing with the wedding.&rdquo; And if you are buying a present that nobody is supposed to know about, you ask him not to write anything down at all today.</p>
<p class="key">Claude can keep notes about you between chats, and you can read them, change them, delete them or switch them off.</p>
<div class="tw"><table class="jt"><tr><th>Feature</th><th>What it does</th><th>Where you control it</th></tr>
<tr><td>Memory from chats</td><td>saves useful facts as topics while you chat</td><td><b>Settings</b>, then <b>Your Claude</b> (older layouts: <b>Memory</b>), then <b>Generate memory from chats</b>. Read, edit or delete topics there too.</td></tr>
<tr><td>Search past chats</td><td>lets Claude look up earlier conversations (paid plans)</td><td>the <b>Search and reference chats</b> toggle</td></tr>
<tr><td>Project memory</td><td>each project keeps its own memory, separate from other projects</td><td>turn off <b>Use account memory</b> on a project to keep it fully separate</td></tr>
<tr><td>Incognito chat</td><td>not saved to history or memory</td><td>the ghost icon at the top of a new chat</td></tr></table></div>
<p>The third line is worth remembering. Each project has a card box of its own. What you say in the project &ldquo;Move&rdquo; does not turn up in the project &ldquo;Accounts&rdquo;. If a project is to know nothing at all about the general notes either, switch off <code>Use account memory</code> there.</p>
<p>An incognito chat is the purchase without a card. It is not saved in your history, and Claude does not remember it.</p>
<div class="warn">On Team and Enterprise plans, an owner decides whether memory is available. In organisations with a HIPAA, government or teachers agreement it is switched off at the start. An incognito chat of a company account can still be part of a data export.</div>
<p>A piece of advice for every day: look into the notes about every three months. Something in there will be out of date. You have long since had a new address, and Claude is still helping you to plan the way to work from the old one.</p>
''', easy=True, kw=['memory', 'chat search', 'incognito', 'project memory', 'privacy']),
    part('reach', '🔌', 'Connectors, enterprise search and Research', '''
<h3>The filing cabinet, the porter and the reporter</h3>
<p>There are three ways to get at something that you do not know yourself.</p>
<p>If it is in <b>your own</b> filing cabinet, you hand somebody the key and say: &ldquo;Third drawer.&rdquo; If it is somewhere <b>in the building</b>, you ask the porter, who has been there for twenty years and knows which office has what. And if it is somewhere <b>out in the world</b>, you send a reporter who asks around for two days and comes back with a story, with names and sources.</p>
<p class="key">A connector opens your own apps, enterprise search looks through the company&rsquo;s tools, and Research goes out to the web and comes back with sources.</p>
<ul><li>Claude gets <b>your permissions</b>. If you cannot open a file in the source app, Claude cannot either.</li>
<li>Turn connectors on for a chat with the <b>+</b> button, then <b>Connectors</b>. Add new ones under <b>Customize</b>, then <b>Connectors</b>.</li>
<li>On Team and Enterprise plans an owner enables each connector first, and can set each tool to <b>Always allow</b>, <b>Needs approval</b> or <b>Blocked</b>.</li></ul>
<p>Whichever you take, the first point applies: Claude sees only what you may see yourself. The porter does not open the personnel office for you just because you have asked nicely.</p>
[[research-prompt]]
<p>This is how you send off a reporter. What it is about, how many examples, what should be in them, and where the sources go. &ldquo;Find out something about clinics&rdquo; would bring you twelve pages, and you would have to do the work yourself.</p>
<div class="tw"><table class="jt"><tr><th>You need...</th><th>Use</th></tr>
<tr><td>facts from your own Drive or email</td><td>a connector</td></tr>
<tr><td>one answer from all company tools at once</td><td>enterprise search</td></tr>
<tr><td>a deep, cited answer from the web</td><td>Research</td></tr></table></div>
<p>When the reporter comes back, open three of the sources and read them. If they say what the report claims, your trust grows. If one of them does not, you know that you have to check them all.</p>
''', easy=True, kw=['connectors', 'enterprise search', 'Ask your org', 'Research', 'web search', 'permissions', 'MCP']),
    part('roles', '🧑‍💼', 'Claude in action, role by role', '''
<h3>One pocket knife, seven pockets</h3>
<p>The postwoman uses her pocket knife to cut the string on the parcels. The gardener grafts apple trees with it. The nurse opens packets, and the grandfather cuts slices of sausage. It is the same knife. What it is for is decided by the pocket in which it is.</p>
<p class="key">Every job uses the same few features, so start with the task you do every week and then look for the feature that fits it.</p>
<div class="tw"><table class="jt"><tr><th>Role</th><th>A daily job</th><th>Features</th></tr>
<tr><td>Marketing</td><td>a month of social posts in the brand voice</td><td>project with the brand guide as knowledge, a brand voice skill</td></tr>
<tr><td>Sales</td><td>prepare for a call with a new customer</td><td>Research on the company, CRM connector for past deals</td></tr>
<tr><td>HR</td><td>answer staff questions about leave policy</td><td>project with the policy files, instructions to quote the policy line</td></tr>
<tr><td>Finance</td><td>check 40 supplier invoices</td><td>Cowork on the invoice folder, an invoice skill with a script</td></tr>
<tr><td>Engineering</td><td>fix a bug and add a test</td><td>Claude Code</td></tr>
<tr><td>QA</td><td>test cases from a user story</td><td>a test-cases skill, see Chapter 7</td></tr>
<tr><td>Operations</td><td>a weekly status report from many tools</td><td>connectors plus a report artifact</td></tr></table></div>
<p>Do not only read the line with your own job title. The most useful idea is often in somebody else&rsquo;s. HR has its questions answered from the policy files and has the line quoted. That is just as useful in a school, a housing cooperative or a clinic.</p>
<p>Notice what is the same in all seven. Nobody has &ldquo;everything with Claude&rdquo;. Each of them has one task, with a beginning and an end, and a person who takes a look at the result.</p>
''', easy=True, kw=['use cases by role', 'marketing', 'sales', 'HR', 'finance', 'engineering', 'operations']),
    part('other', '🧭', 'Other ways to work with Claude', '''
<h3>One bus, many stops</h3>
<p>A bus line goes past the school, the hospital and the station. It is always the same bus. You get on where you happen to be standing.</p>
<p>You can also get on to Claude at many places. You do not have to go to the website if you are in the middle of a spreadsheet.</p>
<p class="key">Claude is the same at every stop, so choose the place where your work already is.</p>
<div class="tw"><table class="jt"><tr><th>Where</th><th>What it is for</th></tr>
<tr><td>claude.ai on the web</td><td>chat, projects, artifacts, research</td></tr>
<tr><td>Claude Desktop</td><td>Chat, Cowork and Code, plus local MCP servers</td></tr>
<tr><td>Claude mobile apps</td><td>chat on the go. Research on mobile searches only the web, not your connectors.</td></tr>
<tr><td>Claude Code</td><td>software work in the terminal, an editor, the desktop app or the web</td></tr>
<tr><td>Claude in Slack (Claude Tag)</td><td>mention Claude in a channel or a thread and it answers there</td></tr>
<tr><td>Claude in Chrome</td><td>a side panel in the browser that can also click and fill in forms. Paid plans.</td></tr>
<tr><td>Claude for Excel, PowerPoint, Word and Outlook</td><td>a side panel inside the Microsoft programs</td></tr>
<tr><td>The Claude API</td><td>Claude inside your own app. It is billed separately from Pro, Max, Team and Enterprise plans.</td></tr></table></div>
<p>One line has something to do with money, the one with the API. It is billed separately. If your company has a Team plan and somebody writes a program with the API, then this is a second bill. That surprises many people.</p>
<div class="viz" data-viz="flow" data-k="pick"></div>
<p>In this animation you start on the left with your job and not with the tool. Go through it step by step and stop at the line that sounds like your week. The most common mistake is to do everything in an ordinary chat, because that is where one began.</p>
''', easy=True, kw=['claude.ai', 'Claude Desktop', 'mobile', 'Claude Code', 'API', 'billing', 'which feature']),
    part('exam', '📝', 'The Claude Certified Associate exam (CCAO-F)', '''
<h3>The driving test</h3>
<p>For the driving test you do not need to know how an engine is built. The examiner wants to see whether you look in the mirror before you change lanes. She watches what you <b>do</b>.</p>
<p>The Associate exam works in the same way. Nobody asks you what a transformer is. You read a small scene from an office and choose what you would do.</p>
<p class="key">The exam puts 70 work situations in front of you in 120 minutes, and it checks your judgement about using Claude, not technical knowledge.</p>
<div class="tw"><table class="jt"><tr><th>Item</th><th>Detail from the exam guide (version 1.1, since 7 December 2026)</th></tr>
<tr><td>Questions</td><td>70, each one a work situation. 60 count and 10 are trial questions, which are not marked as such. Each question says how many answers to pick.</td></tr>
<tr><td>Time</td><td>120 minutes</td></tr>
<tr><td>Pass mark</td><td>a scaled score of 720 on a scale of 100 to 1,000</td></tr>
<tr><td>Fee</td><td>USD 99</td></tr>
<tr><td>Where</td><td>proctored through Pearson VUE, online or at a test centre</td></tr>
<tr><td>Language</td><td>English or Japanese</td></tr>
<tr><td>Valid for</td><td>12 months. On time renewal is a free assessment without a proctor.</td></tr>
<tr><td>Retakes</td><td>wait 14 days after the first fail, 30 after the second, 90 after the third. At most four tries in 12 months.</td></tr></table></div>
<p>Three lines need a word of explanation.</p>
<p><b>70 questions, but only 60 count.</b> Ten are being tried out for later exams. You do not find out which. So answer all of them as if they counted.</p>
<p><b>720 of 1,000 is not 72 per cent.</b> It is a point on a scale that begins at 100 and not at 0. How many correct answers are necessary for that is not made public.</p>
<p><b>Twelve months.</b> Claude changes quickly, and so the credential has an expiry date. If you renew it in time, a free, short test is enough. If you miss it, you begin again.</p>
''' + BARS + '''
<p>Look at the longest bar. It is not writing prompts. It is <b>checking</b> what comes out. If you take only one thing from this chapter, take that one.</p>
<div class="warn">Published guides say that registration is open only to people aged 18 or over at organisations in the Claude Partner Network, with a work email from that organisation. Rules can change, so read the certification page of the Partner Academy before you plan your date. The facts in this table come from published summaries of the guide.</div>
''', kw=['Claude Certified Associate', 'CCAO-F', 'exam', 'Pearson VUE', 'domains', 'pass mark', '720']),
    part('domains', '🎯', 'What each exam domain tests, with one tip each', '''
<h3>The subject that counts double</h3>
<p>In many schools there are main subjects that count double in the report. Whoever learns for all of them equally has been diligent and has still not used the time well.</p>
<p>The exam has six areas, and they do not weigh the same.</p>
<p class="key">Three of the six domains, checking output, designing workflows and responsible use, make up 55 per cent of the exam.</p>
<div class="tw"><table class="jt"><tr><th>Domain</th><th>What you must be able to do</th><th>Tip to remember</th></tr>
<tr><td>1. Task definition and prompting (15%)</td><td>write clear prompts, break big tasks into steps with a check in between, find out why a prompt fails</td><td>Who, task, context, format. Then give feedback.</td></tr>
<tr><td>2. Output evaluation and quality control (20%)</td><td>spot mistakes, made up facts, contradictions and bias. Decide if a text is ready, needs another round or needs a person.</td><td>A specific looking citation is still a claim. Check it against the source.</td></tr>
<tr><td>3. Capability, model and context selection (15%)</td><td>pick chat, a project, Research, a skill or an artifact, and pick the model and the effort</td><td>Simple and high volume: a fast, cheaper model. Hard reasoning: a bigger one.</td></tr>
<tr><td>4. Workflow design and integration (18%)</td><td>see where Claude fits in a process, which steps stay with people, and explain its limits to others</td><td>Start with one repeated task, not the whole department.</td></tr>
<tr><td>5. Configuration and knowledge management (15%)</td><td>set up project instructions, knowledge and connectors, keep them current, find the layer that makes the quality drop</td><td>Instructions say how. Knowledge holds facts. Change one thing at a time.</td></tr>
<tr><td>6. Responsible use, data protection and governance (17%)</td><td>follow data rules and company AI policy, know unsuitable uses</td><td>Remove or mask personal data before you upload when policy says so.</td></tr></table></div>
<p>Work it out in questions, since that is easier to grasp than percentages. Of the 60 that count, about 12 are about checking, about 11 about workflows, about 10 about responsible use, and 9 each about the other three.</p>
<p>In November there was still a list with seven areas in circulation, with one of its own for troubleshooting. Since 7 December there are six, and the old seventh area no longer stands on its own. If your learning material still names seven, it is about the older version.</p>
<p>The middle column is worth learning as a set of verbs. Spot, decide, break down, pick, explain, keep current. In each question of the exam one of them is hidden.</p>
''', kw=['exam domains', 'output evaluation', 'hallucination', 'governance', 'model selection', 'Haiku', 'Sonnet', 'Opus']),
    part('scenarios', '🧩', 'Exam style scenarios, worked through', '''
<h3>The fire drill</h3>
<p>Twice a year the bell rings in school and everybody goes down to the yard. Nothing is burning. It is done so that on the day when something is burning nobody has to think about which staircase it was.</p>
<p class="key">For every situation ask in this order: is it safe and allowed, has the answer been checked, and is this the simplest tool that does the job.</p>
<p>Here are three drills. Read the first two sentences of each, look away, and decide for yourself before you read on.</p>
<div class="scenario"><b>📜 Scenario 1: a confident citation</b>Claude summarises a new tax rule and names "Section 12(4)(b)". You are about to send it to your manager. <b>Best move:</b> open the official text and check that section says what Claude claims, before you send. <b>Why:</b> models can produce details that look exact but are wrong. This is Domain 2.</div>
<p>What makes this one so dangerous is how exact it looks. &ldquo;Section 12(4)(b)&rdquo; sounds like somebody who has looked it up. The friend from the polar station also said &ldquo;on the corner&rdquo;.</p>
<div class="scenario"><b>📨 Scenario 2: 2,000 short replies a day</b>A support team needs short, simple reply drafts, fast and cheap. <b>Best move:</b> a smaller, faster model such as Haiku, with a clear template. <b>Why:</b> the task is simple and high volume, so speed and cost matter more than deep reasoning. This is Domain 3.</div>
<p>Here many people reach for the biggest model, to be on the safe side. But a short standard reply does not get any better because somebody thought about it for longer. It only gets slower and more expensive.</p>
<div class="scenario"><b>🔒 Scenario 3: a sheet with customer accounts</b>You want trends from a spreadsheet with customer names and account numbers, and policy forbids uploading that kind of personal data. <b>Best move:</b> remove or mask the names and account numbers first, then upload. <b>Why:</b> Claude needs the patterns, not the identities. This is Domain 6.</div>
<p>The tempting wrong answer in this case is the incognito chat. It is not saved, after all. But the rule says &ldquo;do not upload&rdquo;, and incognito does not change anything about uploading.</p>
<div class="tip">For every scenario ask yourself three things in order: is it safe and allowed, is the answer checked, and is this the simplest tool that does the job.</div>
<p>The order is the secret. Somebody who begins with the third question finds a clever tool for something that they should not have done at all.</p>
''', easy=True, kw=['exam scenarios', 'fact checking', 'model choice', 'personal data', 'responsible use']),
    part('plan', '📅', 'A seven day study plan', '''
<h3>One page a day</h3>
<p>If you want to learn a piece on the piano, you do not play it from beginning to end every day and make a mistake at the same spot each time. You take one page. Slowly, both hands, until it sits. The next day another one, and at the beginning you play yesterday&rsquo;s once more.</p>
<p class="key">Spread it over seven short days and try something out in Claude on each of them, because what you have done yourself stays.</p>
<div class="tw"><table class="jt"><tr><th>Day</th><th>Do this</th><th>Try it in Claude</th></tr>
<tr><td>1</td><td>Claude 101, orientation and lessons 1 and 2. Chapters 1 and 2 here.</td><td>rewrite one vague prompt from your work into a specific one</td></tr>
<tr><td>2</td><td>Lessons 3 and 4, apps and artifacts.</td><td>connect one app and make one artifact</td></tr>
<tr><td>3</td><td>Lesson 5, projects. Make a study project with the instructions above.</td><td>add two files as knowledge and ask questions about them</td></tr>
<tr><td>4</td><td>Lesson 6, skills. Chapter 7 here.</td><td>add one skill of your own</td></tr>
<tr><td>5</td><td>Lessons 7 to 9, the course quiz and the badge.</td><td>write down three uses for your own role</td></tr>
<tr><td>6</td><td>Research and enterprise search, then exam domains, scenarios and the quiz on this page.</td><td>run one Research request and check three of its sources</td></tr>
<tr><td>7</td><td>Read the official exam guide once. Review mistakes.</td><td>redo every quiz question you missed</td></tr></table></div>
<p>The right-hand column is the more important one. If on one day you have time for only one of the two, take that. And use your own work for it, not an invented example. A real prompt from last week teaches you more than ten good ones from a book.</p>
<p>For the badge alone you need the first five days. Six and seven are for people who would like to take the exam.</p>
<div class="fun">Ten minutes of trying a feature teaches more than an hour of reading about it. Keep Claude open in a second window while you study.</div>
''', easy=True, kw=['study plan', 'seven days', 'exam preparation', 'practice']),
    part('cheat', '📌', 'Cheat sheet: numbers and menu paths', '''
<h3>The note in your trouser pocket</h3>
<p>Before you go to the market, you write three words on a note. Eggs, flour, dill. You could have remembered them. But then you would be standing in front of the tomatoes with only two left in your head.</p>
<p class="key">Know a handful of numbers by heart, and for the menus know where to look, because menus move.</p>
<div class="tw"><table class="jt"><tr><th>Remember</th><th>Value</th></tr>
<tr><td>Projects on the Free plan</td><td><span class="eq">5</span></td></tr>
<tr><td>Extra project capacity with RAG (paid)</td><td><span class="eq">up to 10 ×</span></td></tr>
<tr><td>Artifact usually made when content is over</td><td><span class="eq">15 lines</span></td></tr>
<tr><td>Custom connectors on the Free plan</td><td><span class="eq">1</span></td></tr>
<tr><td>Exam: questions, minutes, fee</td><td><span class="eq">70 · 120 · USD 99</span></td></tr>
<tr><td>Exam pass mark</td><td><span class="eq">720 / 1,000</span></td></tr>
<tr><td>Credential valid for</td><td><span class="eq">12 months</span></td></tr></table></div>
<div class="tw"><table class="jt"><tr><th>To do this</th><th>Go here</th></tr>
<tr><td>turn on the switch that skills need</td><td>Settings › Capabilities › Create and edit files</td></tr>
<tr><td>add your own skill</td><td>Plugins › Add › Upload plugin</td></tr>
<tr><td>add a connector</td><td>Customize › Connectors</td></tr>
<tr><td>turn on a connector or Research in a chat</td><td>+ in the message box</td></tr>
<tr><td>see or edit memory</td><td>Settings › Your Claude</td></tr>
<tr><td>check usage</td><td>Settings › Usage</td></tr></table></div>
<p>The numbers will stay for a while. With the menus, be prepared for them to look different. Claude&rsquo;s settings have been rearranged several times in a year. If you do not find something, ask Claude itself, or type the word into the search of the Help Center.</p>
<h3>A second example: the school secretary in Brno</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Hana has been the secretary at a music school in Brno for nineteen years. In January the head teacher says that everybody should now &ldquo;do something with Claude&rdquo;. Hana would rather have a new printer.</p>
<p>Petr, who teaches the double bass, tells her about the course. On Monday she signs in. She does lesson 1 and then sits in front of an empty box. She types: &ldquo;Write a letter to parents.&rdquo; What comes out is a letter to parents, polite, for any school in the world. She closes the lid.</p>
<p>On Tuesday she tries it with her own work. &ldquo;For parents of children between 6 and 10. The spring concert is on 27 March at 5 p.m., in the big hall. The children should be there at half past four, in dark trousers and a white shirt. Not more than 100 words. Friendly, but so that they really come at half past four.&rdquo; It is almost what she would have written, in ten seconds. She changes one sentence.</p>
<p>On Wednesday she makes a project, &ldquo;School office&rdquo;, and puts in the price list, the timetable and the house rules. A mother asks on the telephone how much the trial lesson costs. Hana asks Claude. 250 crowns, it says. She is just about to say it aloud when she remembers what was in lesson 7. She opens the price list. There are two of them in the project, one from last year. She deletes the old one, asks again, and says: &ldquo;300.&rdquo; That evening she writes on a note: &ldquo;Anything with a number: look at the paper.&rdquo;</p>
<p>On Thursday it gets serious. The head teacher wants a list of which children have dropped out, and why. In the file are names, and in one column there are things about divorces and illnesses. Hana makes a copy, deletes the names and this column, and only then does she upload it. Petr says that he would not have thought of that. &ldquo;For nineteen years I&rsquo;ve been deciding who gets to see which folder,&rdquo; she says. &ldquo;That was the easy part.&rdquo;</p>
<p>On Friday she does the quiz and gets her badge. She prints it out, on the old printer, with the stripe down the middle, and hangs it up next to the key cupboard.</p>
<p>She does not take the exam. &ldquo;What for?&rdquo; she asks. In March all the children but one are there at half past four.</p>
<h3>A wrong belief: whoever has the badge can trust the answers</h3>
<p>It is the other way round. Hana learnt in this week to check more, and above all to check in the right places. The badge says that somebody has gone through the course. It says nothing about the next answer on the screen. That one has to be looked at by the person who sends it on.</p>
<h3>What you should take with you</h3>
<p>Claude 101 is free, has nine lessons and ends with a badge. The Associate exam is a separate step that you can take later or never. Give the friend from the polar station what she lacks, and check what matters. Open one gate and not the whole garden. The background stays in the project, the finished piece is an artifact, the way of doing it is a skill. And before each use ask three things: is it allowed, has it been checked, is it the simplest way.</p>
<p>Something for today: take the last mail that you wrote for work. Describe to Claude for whom it was, what had to be in it and how long it should be, and compare the two. Then ask yourself which of the sentences you would have to check.</p>
''', easy=True, kw=['cheat sheet', 'numbers to remember', 'menu paths', 'revision']),
]

DG = {
    'path': {'t': 'From sign in to badge, and the optional exam', 'w': 900, 'h': 250,
             'n': [['reg', 20, 20, 150, 56, 'Sign in, free', {'c': 5, 'sh': 'pill', 'i': 'A free Claude account at academy.claude.com.'}],
                   ['m1', 210, 20, 200, 56, 'Collaborate', {'c': 0, 'sub': 'orientation, lessons 1 and 2'}],
                   ['m2', 450, 20, 200, 56, 'Extend', {'c': 1, 'sub': 'lessons 3 to 6', 'i': 'Apps, artifacts, projects, skills.'}],
                   ['m3', 690, 20, 190, 56, 'Make it part of work', {'c': 2, 'sub': 'lessons 7 to 9'}],
                   ['quiz', 690, 170, 190, 56, 'Course quiz', {'c': 3, 'sub': 'short, after signing in'}],
                   ['cert', 430, 170, 200, 56, 'Completion badge', {'c': 5, 'sh': 'doc', 'i': 'Free. Earned by finishing the course.'}],
                   ['exam', 130, 170, 220, 56, 'CCAO-F exam (optional)', {'c': 2, 'sub': 'proctored, paid', 'i': 'A separate exam with a pass mark of 720 out of 1,000.'}]],
             'e': [['reg', 'm1'], ['m1', 'm2'], ['m2', 'm3'], ['m3', 'quiz'], ['quiz', 'cert'], ['cert', 'exam', {'t': 'next level'}]],
             'st': [[['reg'], 'Sign in with a free Claude account. No paid plan and no coding needed.'],
                    [['m1', 'reg>m1'], 'What Claude is, and your first conversation.'],
                    [['m2', 'm1>m2'], 'Connect your apps, create artifacts, work in projects, save your way of working as a skill.'],
                    [['m3', 'm2>m3'], 'Better results, Claude in the places where you work, and what comes next.'],
                    [['quiz', 'cert', 'm3>quiz', 'quiz>cert'], 'A short quiz, and then the completion badge.'],
                    [['exam', 'cert>exam'], 'Want a scored credential? The CCAO-F exam is a separate, proctored step.']]},
    'pick': {'t': 'Which Claude feature fits the job', 'w': 900, 'h': 330,
             'n': [['job', 20, 137, 160, 56, 'Your job', {'c': 5, 'sh': 'pill'}],
                   ['chat', 300, 4, 250, 44, 'a quick answer or draft', {'c': 0}],
                   ['proj', 300, 58, 250, 44, 'same topic, again and again', {'c': 1}],
                   ['skill', 300, 112, 250, 44, 'same steps every time', {'c': 2}],
                   ['conn', 300, 166, 250, 44, 'facts from your own apps', {'c': 3}],
                   ['res', 300, 220, 250, 44, 'a deep answer from the web', {'c': 4}],
                   ['cow', 300, 274, 250, 44, 'many steps on your files', {'c': 5}],
                   ['a1', 640, 4, 220, 44, 'Chat', {'c': 0, 'sh': 'doc'}],
                   ['a2', 640, 58, 220, 44, 'Project', {'c': 1, 'sh': 'doc'}],
                   ['a3', 640, 112, 220, 44, 'Skill', {'c': 2, 'sh': 'doc'}],
                   ['a4', 640, 166, 220, 44, 'Connector', {'c': 3, 'sh': 'doc'}],
                   ['a5', 640, 220, 220, 44, 'Research', {'c': 4, 'sh': 'doc'}],
                   ['a6', 640, 274, 220, 44, 'Cowork', {'c': 5, 'sh': 'doc'}]],
             'e': [['job', t, {'fs': 'r', 'ts': 'l', 'via': [[240, y + 22]]}] for t, y in (('chat', 4), ('proj', 58), ('skill', 112), ('conn', 166), ('res', 220), ('cow', 274))] + [
                   ['chat', 'a1'], ['proj', 'a2'], ['skill', 'a3'], ['conn', 'a4'], ['res', 'a5'], ['cow', 'a6']],
             'st': [[['job'], 'Start from the job, not the feature.'],
                    [['chat', 'a1', 'job>chat', 'chat>a1'], 'A one off question or draft: a normal chat.'],
                    [['proj', 'a2', 'job>proj', 'proj>a2'], 'You keep returning to one topic: a project with instructions and knowledge.'],
                    [['skill', 'a3', 'job>skill', 'skill>a3'], 'A task with fixed steps: a skill.'],
                    [['conn', 'a4', 'job>conn', 'conn>a4'], 'The facts live in Drive, email or another app: a connector.'],
                    [['res', 'a5', 'job>res', 'res>a5'], 'Many web sources and citations: Research.'],
                    [['cow', 'a6', 'job>cow', 'cow>a6'], 'A long task across many files: Cowork.']]},
}

INFO = {'title': 'Claude 101: from first chat to badge', 'panels': [
    panel([['e', '👋'], ['t', 'be specific', {'b': 1}]], 'Meet Claude', 'Say who, what, how long and what shape.', 'Then give feedback.'),
    panel([['e', '🗂️'], ['t', 'project · artifact · skill', {'b': 1, 'size': 11}]], 'Organise', 'Instructions, results and repeatable steps.', 'Each has one job.'),
    panel([['e', '🔌'], ['t', 'connectors · Research', {'b': 1, 'size': 11}]], 'Reach further', 'Your apps and the web.', 'With your own permissions.'),
    panel([['e', '🎓'], ['t', 'badge ✓', {'b': 1}]], 'Finish', 'Free completion badge at the end.', 'The CCAO-F exam is a separate step.')],
    'remember': 'Free course for the badge. Separate proctored exam for the credential. Check every important answer.'}

REAL = [
    ['🏥', 'A clinic manager', 'Keeps a project with the clinic\'s SOPs as knowledge. New receptionists ask it "how do we book a follow up" and get the clinic\'s own steps, not a generic answer.'],
    ['🎒', 'A college student', 'Makes a study project with the course notes, asks Claude to "quiz me", and uses Research for an assignment, checking three sources by hand before citing them.'],
    ['🏢', 'An operations lead', 'Uses enterprise search to answer "what did we decide about the vendor contract" from Slack, Drive and email in one place, each person seeing only what they are allowed to see.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter walks through Claude 101 from Claude Academy lesson by lesson, shows how to earn its free completion badge, and prepares you for the Claude Certified Associate exam.',
        'यह अध्याय Claude 101 course को पाठ दर पाठ समझाता है, मुफ्त completion badge पाने का तरीका, और Claude Certified Associate exam की तैयारी।',
        'ಈ ಅಧ್ಯಾಯ Claude 101 course ಅನ್ನು ಪಾಠವಾರು ವಿವರಿಸುತ್ತದೆ, ಉಚಿತ completion badge ಮತ್ತು exam ತಯಾರಿ.',
        'ଏହି ଅଧ୍ୟାୟ Claude 101 course କୁ ପାଠ ଅନୁସାରେ ବୁଝାଏ, ମାଗଣା completion badge ଓ exam ପ୍ରସ୍ତୁତି।',
        'يشرح هذا الفصل دورة Claude 101 درسًا درسًا وكيف تحصل على شارة إتمامها المجانية ويجهزك لاختبار Claude Certified Associate.',
        'Dieses Kapitel geht Claude 101 Lektion für Lektion durch, zeigt das kostenlose Abschlussabzeichen und bereitet auf die Prüfung Claude Certified Associate vor.'),
    say('about', 'The course', 'Claude 101 is a free course with an orientation, nine lessons and a short quiz. After the quiz you get a completion badge. The paid exam is a separate step.',
        'Claude 101 मुफ्त course है, नौ पाठ और एक छोटा quiz। पूरा करने पर completion badge मिलता है।',
        'Claude 101 ಉಚಿತ course, ಒಂಬತ್ತು ಪಾಠ, ಒಂದು ಸಣ್ಣ quiz. ಮುಗಿಸಿದರೆ completion badge.',
        'Claude 101 ମାଗଣା course, ନଅ ପାଠ ଓ ଗୋଟିଏ ଛୋଟ quiz। ଶେଷ କଲେ completion badge.',
        'Claude 101 دورة مجانية من تسعة دروس واختبار قصير، وبعدها تحصل على شارة الإتمام.',
        'Claude 101 ist ein kostenloser Kurs mit neun Lektionen und einem kurzen Quiz. Danach gibt es ein Abschlussabzeichen.'),
    say('meet', 'Meet Claude', 'Claude is a large language model with a knowledge cutoff, and it can be wrong. Be specific about who, what, length, tone and format, then give feedback.',
        'Claude एक बड़ा language model है, गलत भी हो सकता है। साफ बताएं: किसके लिए, क्या, कितना लंबा, कैसा।',
        'Claude ದೊಡ್ಡ language model, ತಪ್ಪಾಗಬಹುದು. ಯಾರಿಗೆ, ಏನು, ಎಷ್ಟು ಉದ್ದ ಎಂದು ಸ್ಪಷ್ಟವಾಗಿ ಹೇಳಿ.',
        'Claude ଏକ ବଡ language model, ଭୁଲ ହୋଇପାରେ। କାହା ପାଇଁ, କଣ, କେତେ ଲମ୍ବା ସ୍ପଷ୍ଟ କୁହନ୍ତୁ।',
        'Claude نموذج لغوي كبير له تاريخ توقف للمعرفة وقد يخطئ. كن محددًا ثم أعطِ ملاحظاتك.',
        'Claude ist ein großes Sprachmodell mit Wissensstichtag und kann sich irren. Sei konkret und gib Rückmeldung.'),
    say('desktop', 'Desktop modes', 'The desktop app has Chat for conversations, Cowork for multi step tasks on your files, and Code for software work.',
        'Desktop app में Chat बातचीत के लिए, Cowork files पर लंबे काम के लिए, और Code software के लिए।',
        'Desktop app ನಲ್ಲಿ Chat, Cowork ಮತ್ತು Code ಮೂರು ರೀತಿಗಳು.',
        'Desktop app ରେ Chat, Cowork ଓ Code ତିନି ଉପାୟ।',
        'في تطبيق سطح المكتب: Chat للمحادثة وCowork للمهام الطويلة على ملفاتك وCode للبرمجة.',
        'Die Desktop-App hat Chat, Cowork für mehrstufige Aufgaben mit Dateien und Code für Softwarearbeit.'),
    say('organise', 'Organise', 'Projects hold instructions and knowledge, artifacts are finished pieces of work, and skills are steps Claude loads only when needed.',
        'Projects में instructions और knowledge, artifacts तैयार काम, और skills ज़रूरत पर चलने वाले कदम।',
        'Projects ನಲ್ಲಿ instructions ಮತ್ತು knowledge, artifacts ಮುಗಿದ ಕೆಲಸ, skills ಹಂತಗಳು.',
        'Projects ରେ instructions ଓ knowledge, artifacts ପୂରା କାମ, skills ପାଦ।',
        'المشاريع تحمل التعليمات والمعرفة، والعناصر أعمال مكتملة، والمهارات خطوات تُحمّل عند الحاجة.',
        'Projekte enthalten Anweisungen und Wissen, Artefakte sind fertige Arbeiten, Skills sind Schritte bei Bedarf.'),
    say('memory', 'Memory', 'Claude can save memory from chats and search past chats. You control it in Settings, Your Claude, and incognito chats are never saved.',
        'Claude chats से memory बना सकता है। Settings, Your Claude में नियंत्रण, incognito chat सेव नहीं होती।',
        'Claude memory ಉಳಿಸಬಹುದು. Settings, Your Claude ನಲ್ಲಿ ನಿಯಂತ್ರಣ. incognito ಉಳಿಯುವುದಿಲ್ಲ.',
        'Claude memory ରଖିପାରେ। Settings, Your Claude ରେ ନିୟନ୍ତ୍ରଣ। incognito ସେଭ୍ ହୁଏ ନାହିଁ।',
        'يمكن لـ Claude حفظ ذاكرة من المحادثات، وتتحكم بها من Settings ثم Your Claude، والمحادثة الخفية لا تُحفظ.',
        'Claude kann sich aus Chats erinnern. Steuerung unter Settings, Your Claude. Inkognito-Chats werden nie gespeichert.'),
    say('reach', 'Reach', 'Connectors bring in your apps with your own permissions, enterprise search looks across company tools, and Research builds a cited answer from many web sources.',
        'Connectors आपकी apps जोड़ते हैं, enterprise search कंपनी के tools में खोजता है, Research कई स्रोतों से जवाब देता है।',
        'Connectors ನಿಮ್ಮ apps, enterprise search ಕಂಪನಿ tools, Research ಅನೇಕ ಮೂಲಗಳು.',
        'Connectors ଆପଣଙ୍କ apps, enterprise search କମ୍ପାନୀ tools, Research ଅନେକ ଉତ୍ସ।',
        'الموصلات تربط تطبيقاتك بصلاحياتك، والبحث المؤسسي يبحث في أدوات الشركة، وResearch يبني إجابة موثقة.',
        'Connectors binden deine Apps mit deinen Rechten ein, Enterprise Search sucht in Firmentools, Research liefert belegte Antworten.'),
    say('roles', 'Roles', 'Every team uses the same features in its own way: marketing, sales, HR, finance, engineering, QA and operations.',
        'हर टीम वही features अपने तरीके से इस्तेमाल करती है।',
        'ಪ್ರತಿ ತಂಡ ಅದೇ features ಅನ್ನು ತನ್ನದೇ ರೀತಿಯಲ್ಲಿ ಬಳಸುತ್ತದೆ.',
        'ପ୍ରତି ଦଳ ସେହି features ନିଜ ଢଙ୍ଗରେ ବ୍ୟବହାର କରେ।',
        'كل فريق يستخدم الميزات نفسها بطريقته.',
        'Jedes Team nutzt dieselben Funktionen auf seine Weise.'),
    say('other', 'Other ways', 'Claude is on the web, the desktop app, mobile, Claude Code and the API. The API is billed separately from the plans.',
        'Claude web, desktop, mobile, Claude Code और API पर है। API का बिल अलग है।',
        'Claude web, desktop, mobile, Claude Code, API ನಲ್ಲಿ. API ಬಿಲ್ ಬೇರೆ.',
        'Claude web, desktop, mobile, Claude Code, API ରେ। API ବିଲ୍ ଅଲଗା।',
        'يتوفر Claude على الويب وسطح المكتب والجوال وClaude Code والواجهة البرمجية التي تُحاسب منفصلة.',
        'Claude gibt es im Web, als Desktop-App, mobil, als Claude Code und per API. Die API wird separat abgerechnet.'),
    say('exam', 'The exam', 'The Claude Certified Associate exam has seventy questions, sixty of them scored, in one hundred and twenty minutes. You pass with a scaled score of seven hundred and twenty out of one thousand.',
        'Claude Certified Associate exam में सत्तर प्रश्न, एक सौ बीस मिनट, पास के लिए एक हज़ार में सात सौ बीस।',
        'Exam ನಲ್ಲಿ ಎಪ್ಪತ್ತು ಪ್ರಶ್ನೆ, ನೂರ ಇಪ್ಪತ್ತು ನಿಮಿಷ, ಪಾಸ್ ಏಳುನೂರ ಇಪ್ಪತ್ತು.',
        'Exam ରେ ସତୁରି ପ୍ରଶ୍ନ, ଏକ ଶହ କୋଡିଏ ମିନିଟ୍, ପାସ୍ ସାତ ଶହ କୋଡିଏ।',
        'الاختبار سبعون سؤالًا في مئة وعشرين دقيقة، والنجاح بسبعمئة وعشرين من ألف.',
        'Die Prüfung hat siebzig Fragen in hundertzwanzig Minuten. Bestanden ab siebenhundertzwanzig von tausend.'),
    say('domains', 'Domains', 'The biggest domain is checking Claude\'s output. Others cover workflows, responsible use, prompting, choosing the right feature and model, and configuration.',
        'सबसे बड़ा domain Claude के जवाब जांचना है।',
        'ಅತಿದೊಡ್ಡ domain Claude ಉತ್ತರ ಪರಿಶೀಲನೆ.',
        'ସବୁଠୁ ବଡ domain Claude ଉତ୍ତର ଯାଞ୍ଚ।',
        'أكبر مجال هو تقييم مخرجات Claude.',
        'Der größte Bereich ist die Prüfung der Antworten von Claude.'),
    say('scenarios', 'Scenarios', 'Check a citation against the source, pick a fast model for simple high volume work, and mask personal data before you upload it.',
        'Citation स्रोत से जांचें, सरल काम के लिए तेज़ model, और upload से पहले personal data छुपाएं।',
        'Citation ಪರಿಶೀಲಿಸಿ, ಸರಳ ಕೆಲಸಕ್ಕೆ ವೇಗದ model, personal data ಮರೆಮಾಡಿ.',
        'Citation ଯାଞ୍ଚ, ସରଳ କାମ ପାଇଁ ଦ୍ରୁତ model, personal data ଲୁଚାନ୍ତୁ।',
        'تحقق من الاستشهاد واختر نموذجًا سريعًا للعمل البسيط وأخفِ البيانات الشخصية قبل الرفع.',
        'Prüfe Zitate an der Quelle, nimm ein schnelles Modell für einfache Massenarbeit und maskiere persönliche Daten.'),
    say('plan', 'Study plan', 'Seven days: a few lessons a day with a hands on try each time, the badge on day five, then exam domains and the official guide.',
        'सात दिन: हर दिन कुछ पाठ और अभ्यास, पांचवें दिन badge, फिर exam तैयारी।',
        'ಏಳು ದಿನ: ದಿನಕ್ಕೆ ಕೆಲವು ಪಾಠ, ಐದನೇ ದಿನ badge.',
        'ସାତ ଦିନ: ଦିନକୁ କିଛି ପାଠ, ପଞ୍ଚମ ଦିନ badge.',
        'سبعة أيام: بضعة دروس يوميًا مع تجربة عملية، والشارة في اليوم الخامس ثم التحضير للاختبار.',
        'Sieben Tage: jeden Tag einige Lektionen mit Praxis, am fünften Tag das Abzeichen, dann die Prüfungsbereiche.'),
    say('cheat', 'Cheat sheet', 'Five free projects, up to ten times more project content with RAG, seventy questions, one hundred and twenty minutes, and a pass mark of seven hundred and twenty.',
        'पांच मुफ्त projects, RAG से दस गुना, सत्तर प्रश्न, पास सात सौ बीस।',
        'ಐದು ಉಚಿತ projects, RAG ಹತ್ತು ಪಟ್ಟು, ಎಪ್ಪತ್ತು ಪ್ರಶ್ನೆ, ಪಾಸ್ ಏಳುನೂರ ಇಪ್ಪತ್ತು.',
        'ପାଞ୍ଚ ମାଗଣା projects, RAG ଦଶ ଗୁଣ, ସତୁରି ପ୍ରଶ୍ନ, ପାସ୍ ସାତ ଶହ କୋଡିଏ।',
        'خمسة مشاريع مجانية وعشرة أضعاف مع RAG وسبعون سؤالًا والنجاح بسبعمئة وعشرين.',
        'Fünf kostenlose Projekte, bis zu zehnfach mit RAG, siebzig Fragen, Bestehensgrenze siebenhundertzwanzig.'),
    say('practice', 'Practice', 'Answer the quiz like the real exam: read the whole situation, rule out unsafe answers, then pick the simplest tool that works.',
        'Quiz असली exam की तरह करें: पूरी स्थिति पढ़ें, असुरक्षित जवाब हटाएं।',
        'Quiz ಅನ್ನು ನಿಜ exam ತರ ಮಾಡಿ.',
        'Quiz କୁ ପ୍ରକୃତ exam ପରି କରନ୍ତୁ।',
        'أجب كالاختبار الحقيقي: اقرأ الموقف كله واستبعد الإجابات غير الآمنة.',
        'Beantworte das Quiz wie die echte Prüfung: ganze Situation lesen, unsichere Antworten ausschließen.'),
]

QUIZ = [
    quiz('e', 'How do you earn the Claude 101 completion badge?', ['Finish the free course and its short quiz', 'Pass a 70 question proctored exam', 'Buy a Pro plan', 'Build an app with the API'], 0, 'It belongs to the course.', 'After the nine lessons there is a short course quiz, and then the badge.'),
    quiz('e', 'Claude gives a confident answer about last week\'s news without web search. What should you keep in mind?', ['It has a knowledge cutoff and may be wrong about recent events', 'It always knows today\'s news', 'It is reading your email', 'Nothing, it is never wrong'], 0, 'Training has an end date.', 'Turn on web search or give it the facts, and check them.'),
    quiz('e', 'Which prompt will usually get the better first draft?', ['One that says who it is for, what to include, length, tone and format', 'The shortest possible prompt', 'One in all capital letters', 'One that repeats "please" many times'], 0, 'Be specific.', 'Specific prompts remove guessing.'),
    quiz('e', 'You return to the same topic every week with the same background files. What fits best?', ['A project with instructions and knowledge', 'A new chat each time with everything pasted', 'Research', 'Incognito chat'], 0, 'Background that repeats.', 'Projects keep instructions and files for every chat inside them.'),
    quiz('m', 'You want Claude to sort 40 PDFs in a folder and make a summary sheet. Which desktop mode fits?', ['Cowork', 'Chat only', 'Incognito', 'Enterprise search'], 0, 'Many steps on your files.', 'Cowork handles multi step tasks on folders you connect.'),
    quiz('m', 'What happens on a paid plan when a project\'s knowledge nears the context limit?', ['Claude switches to RAG and can hold up to 10 times more', 'Uploads stop forever', 'The project is deleted', 'Claude reads only the first file'], 0, 'Retrieval.', 'It searches the files and pulls only relevant parts.'),
    quiz('m', 'A colleague cannot open a Drive folder. Can Claude read it through their Drive connector?', ['No, Claude gets the same permissions as the person', 'Yes, connectors see everything', 'Only on Fridays', 'Only in incognito'], 0, 'Inherited permissions.', 'Claude cannot reach what the person cannot reach.'),
    quiz('m', 'Which needs web search turned on first?', ['Research', 'Projects', 'Memory', 'Incognito chat'], 0, 'Many web sources.', 'Turn on web search, then choose Research from the + menu.'),
    quiz('h', 'Claude cites "Section 12(4)(b)" in a summary you must send to your manager. What is the best next step?', ['Check that section in the official text before sending', 'Send it, the citation looks exact', 'Ask Claude if it is sure and send', 'Delete the citation and send'], 0, 'Domain 2.', 'Specific looking details can still be wrong. Verify against the source.'),
    quiz('h', 'Policy forbids uploading customer names and account numbers, but you need trends from that sheet. What do you do?', ['Remove or mask the identifiers, then upload', 'Upload it in incognito', 'Upload it and delete the chat later', 'Email it to yourself first'], 0, 'Domain 6, data protection.', 'Incognito does not change what you are allowed to share. Claude needs the patterns, not the identities.'),
    quiz('h', 'A team needs thousands of short, simple reply drafts a day, fast and cheap. Which model choice fits?', ['A smaller, faster model such as Haiku', 'Always the largest model', 'Research mode', 'No model, write them by hand'], 0, 'Domain 3.', 'Simple, high volume work rewards speed and low cost.'),
    quiz('x', 'Which domain carries the most weight in the CCAO-F exam?', ['Output evaluation and quality control, 20%', 'Task definition and prompting, 15%', 'Workflow design, 18%', 'Configuration, 15%'], 0, 'Checking answers.', 'Knowing when and how to check Claude\'s work matters most.'),
    quiz('x', 'Your CCAO-F credential is 11 months old. What is the cheapest way to keep it?', ['Take the free on time renewal assessment', 'Retake the full exam at full fee', 'Nothing, it never expires', 'Finish Claude 101 again'], 0, 'Valid 12 months.', 'On time renewal is free and has no proctor. A lapsed credential needs a full retake.'),
]

CALC = [
    calc('e', 'The three sections of Claude 101 have 3, 4 and 3 pages, and one page is the orientation. How many numbered lessons are there?', '9', 'Add them, then take the orientation away.', ['<span class="eq">3 + 4 + 3 − 1 = 9</span>']),
    calc('e', 'The exam has 70 questions in 120 minutes. How many seconds is that per question? Round to a whole number.', '103', 'Turn the minutes into seconds, then divide.', ['<span class="eq">120 × 60 ÷ 70 ≈ 102.9</span>', 'About 103 seconds.'], alt=['102.9', '102', '102.86']),
    calc('m', 'Output evaluation is 20% of the 60 questions that count. How many questions is that?', '12', 'Multiply.', ['<span class="eq">60 × 0.20 = 12</span>']),
    calc('m', 'Which three domains together make up more than half the exam? Give their total percent.', '55', 'Take the three biggest.', ['<span class="eq">20 + 18 + 17 = 55</span>', '55% is more than half.'], alt=['55%']),
    calc('h', 'The pass mark is 720 on a scale that runs from 100 to 1,000. How far is 720 along that scale, in percent? Round to a whole number.', '69', 'The scale starts at 100, not 0.', ['<span class="eq">(720 − 100) ÷ (1,000 − 100) = 620 ÷ 900 ≈ 0.689</span>', 'About 69%. A scaled score is not the same as percent correct.'], alt=['68.9', '69%']),
    calc('x', 'You fail twice. How many days must you wait in total before your third attempt?', '44', 'Add the first two waits.', ['<span class="eq">14 + 30 = 44</span>']),
]

EX = []

T = {
    'slug': 'claude-101', 'title': 'Claude 101 and Certification Prep', 'short': 'Claude 101 and certification', 'emoji': '🎓', 'module': MODULE, 'minutes': 30, 'added': '2026-10-22',
    'lead': 'Everything in the free Claude 101 course of Claude Academy, and more: what Claude is, better prompts, Chat, Cowork and Code, projects, artifacts, skills, memory, connectors, enterprise search and Research, use cases by role, how to earn the completion badge, and how to prepare for the proctored Claude Certified Associate exam.',
    'plain': 'Claude 101 is a free class from the makers of Claude. Finish the lessons and a short quiz and you get a badge. If you later want a tougher, scored test, there is a separate exam, and this page gets you ready for both.',
    'desc': 'Claude 101 course from Claude Academy explained lesson by lesson, how to earn the completion badge, and preparation for the Claude Certified Associate Foundations (CCAO-F) exam: domains, weights, scenarios, study plan and quiz.',
    'summary': 'The official Claude 101 outline and how to earn its badge, what Claude is and how to get better results, Chat, Cowork and Code, projects with RAG, artifacts and skills, memory and incognito, connectors, enterprise search and Research, use cases by role, other ways to use Claude, the Claude Certified Associate exam facts and its six domains, worked exam scenarios, a seven day study plan and a cheat sheet.',
    'keywords': ['Claude 101', 'Claude Academy', 'Anthropic Academy', 'completion badge', 'certificate', 'certification', 'Claude Certified Associate', 'CCAO-F', 'exam', 'projects', 'artifacts', 'connectors', 'Research', 'Cowork', 'study plan'],
    'checked': 'Course outline from the official Claude 101 pages on Claude Academy. Feature facts from the Claude Help Center. Exam facts from published summaries of the Claude Certified Associate Foundations exam guide, version 1.1. All checked in December 2026. Plans and menus change, so check the Help Center if a screen looks different.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
