# Getting started 3.1: install k6 on Windows, macOS, Linux, Docker or as a binary, set up the editor and start the Bytes
# Cafe practice app. Facts from the Grafana k6 documentation (grafana/k6-docs, docs/sources/k6/next/set-up/install-k6,
# configure-your-code-editor, get-started/running-k6), checked December 2026. The k6 version line was printed by the
# k6 v2.4.0 binary used to build these pages.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, term, conf, ostabs, setup, lab

K = Kit()

K.lesson('need', 'What you need before you start', f'''
<h3>Laying everything out before you cook</h3>
<p>Somebody wants to bake a cake. He opens the cookery book, reads the first line, runs to the cupboard for the flour, reads the second, looks for the scales, cannot find them, borrows some from the neighbour, comes back, and in the meantime the butter has melted. In the end he says that baking is difficult. It was not the baking. It was the running about.</p>
<p>A good cook does it differently. First she puts everything on the table: flour, eggs, butter, scales, bowl. This takes three minutes. After that she only has to follow the recipe.</p>
<p>This chapter is the laying out. At the end of it you will have four things on your table, and in all the other chapters you will only have to cook. Nothing in it is difficult, although some of the lines look strange. Do one thing after another, and check after each that it has worked.</p>
<h3>What the four things are for</h3>
<p>The first is k6 itself. It is one single file, a program that reads your test and carries it out. There is no window and no icon. You call it by typing its name.</p>
<p>The second is an editor, in which you write your tests. It is a text program such as you know from writing letters, with one difference: it does not make anything pretty by itself, it does not turn quotation marks round, and it colours the words so that you find mistakes more quickly. Please do not use Word. It changes characters without asking, and k6 will then not understand your script.</p>
<p>The third is a terminal. If you have never used one, do not be afraid of the black window. In an ordinary program you point at what you want. In the terminal you say it. You type a line, press Enter, and the computer answers with a line. It is a chat with your computer.</p>
<p>And the fourth is something that you may test. This is more important than it sounds, and that is why it has a paragraph of its own.</p>
{setup('your k6 workbench', [
    ('k6:', 'one small program. Install it with your operating system’s package manager, a Windows installer, Docker or a single download.'),
    ('An editor:', 'Visual Studio Code is free and has a k6 extension. Any editor works.'),
    ('A terminal:', 'PowerShell or Windows Terminal on Windows, Terminal on macOS, any shell on Linux.'),
    ('Node.js (only for the practice app):', 'Bytes Cafe is a small Node.js program. k6 itself does not need Node.js.'),
    ('Bytes Cafe:', 'download three files from this page, run npm install, then node cafe.mjs. It listens on http://localhost:3333.')])}
<h3>Why you never simply take a real website</h3>
<p>Beginners like to try out their first test on a large, well-known page. &ldquo;They can take it.&rdquo; Please do not. If you let 200 virtual users loose on somebody else&rsquo;s page, then from the point of view of the owner this looks exactly like an attack. It is as if you practised picking locks on your neighbour&rsquo;s front door. Even if you do not mean any harm, the neighbour has every right to call the police. In most countries it is a crime to disturb other people&rsquo;s systems on purpose, and many providers block your connection automatically.</p>
<p>So the rule is simple, and it holds for your entire life with this tool: only test what belongs to you, or that for which somebody has given you written permission.</p>
<p>This is why this subject brings its own shop along. It is called Bytes Cafe, it runs on your own computer, and you may do anything with it that you like. If it falls over, you start it again, and nobody has been harmed.</p>
{note('Never point a load test at a website you do not own or have written permission to test. To the owner, a load test looks exactly like an attack, and in many countries it can break the law.', 'warn')}
''', kw=['install k6', 'prerequisites', 'what you need', 'practice app', 'permission to test'])

WIN = f'''
<p>There are three ways on Windows. Pick one.</p>
{term('PowerShell: Windows Package Manager (winget)', 'winget install k6 --source winget')}
{term('PowerShell as Administrator: Chocolatey (a community package)', 'choco install k6')}
<p>Or download the official installer <code>https://dl.k6.io/msi/k6-latest-amd64.msi</code>, double click it and follow the wizard. Then <b>close and open a new terminal</b>, so it sees the new PATH, and check:</p>
{term('PowerShell', 'k6 version', 'k6 v2.4.0 (go1.x, windows/amd64)')}
'''
MAC = f'''
<p>Use Homebrew. If you do not have it yet, install it from brew.sh first.</p>
{term('Terminal', 'brew install k6' + chr(10) + 'k6 version', 'k6 v2.4.0 (go1.x, darwin/arm64)')}
<p>On an older Intel Mac the end of the line says <code>darwin/amd64</code>. Both work the same.</p>
'''
DEB = f'''
<p>Add the k6 package signing key and the k6 package source, then install. Each line is one command.</p>
{term('Terminal (Debian or Ubuntu)', '''curl -fsSL https://dl.k6.io/key.gpg | sudo gpg --dearmor -o /usr/share/keyrings/k6-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6
k6 version''', 'k6 v2.4.0 (go1.26.11, linux/amd64)')}
<p>If <code>gpg</code> is missing, run <code>sudo apt-get update &amp;&amp; sudo apt-get install -y ca-certificates gnupg2</code> first.</p>
'''
RPM = f'''
{term('Terminal (Fedora, CentOS, RHEL, use yum on older versions)', '''sudo dnf install https://dl.k6.io/rpm/repo.rpm
sudo dnf install k6
k6 version''')}
<p>Amazon Linux 2 and CentOS before version 8 cannot check the newer key format. The k6 docs say to use <code>sudo yum install --nogpgcheck k6</code> there.</p>
'''
DOCKER = f'''
<p>No install at all, only Docker. The official image is <code>grafana/k6</code>.</p>
{term('Any terminal', '''docker pull grafana/k6
docker run --rm grafana/k6 version''', 'k6 v2.4.0 (go1.x, linux/amd64)')}
<p>For browser tests there is a bigger image with Chromium inside: <code>grafana/k6:master-with-browser</code> (version tags such as <code>2.4.0-with-browser</code> also exist).</p>
'''
BIN = f'''
<p>The GitHub releases page of grafana/k6 has a ready made archive for every system. Download the one for your computer, unzip it and put the <code>k6</code> (or <code>k6.exe</code>) file in a folder that is on your PATH, for example <code>/usr/local/bin</code> on Linux and macOS.</p>
{term('Terminal (Linux, after unzipping)', '''sudo mv k6 /usr/local/bin/
k6 version''')}
<p>This is the best choice on servers without a package manager and inside CI runners.</p>
'''

K.lesson('install', 'Install k6 on your computer', f'''
<h3>Six doors into the same house</h3>
<p>There are many kinds of computers, and so there are several ways to install k6. They all lead to the same program. It is like a house with six doors. You only need to go through one, and you take the one in front of which you are standing.</p>
<p>On the tabs below you find Windows, macOS, two families of Linux, Docker and the bare file. Choose yours and ignore the others completely.</p>
<h3>What a package manager is</h3>
<p>In most of the tabs a word comes up that you should know: package manager. Think of a pharmacy. You could mix a medicine at home yourself or buy it from a stranger in the street. Or you go to the pharmacy, say the name, and get the right one in the right packaging, checked, and later they will also tell you if there is a newer one.</p>
<p>A package manager is this pharmacy for programs. On Windows it is called winget, on the Mac Homebrew, on Debian and Ubuntu apt, on Fedora dnf. You say, &ldquo;Install k6,&rdquo; and it fetches the right file for your computer, puts it in the right place, and remembers that it is there. Later one command is enough to renew it or to remove it without leaving anything behind.</p>
{ostabs([('Windows', WIN), ('macOS', MAC), ('Debian or Ubuntu', DEB), ('Fedora or CentOS', RPM), ('Docker', DOCKER), ('Binary', BIN)])}
<h3>What the strange lines on Linux do</h3>
<p>If you use Debian or Ubuntu, you saw five lines there, and the first two look like a cat walking over the keyboard. They do something sensible.</p>
<p>The first fetches a key. The makers of k6 sign every package with a kind of seal. With the key your computer can check whether the seal is genuine, so that nobody can slip you a forged version on the way. The second line adds a new shelf to the pharmacy: &ldquo;From now on you will also find packages at this address, and trust them if they bear this seal.&rdquo; The third says, &ldquo;Go and have a look at what is on the shelves.&rdquo; Only the fourth installs. And the fifth asks whether it has worked.</p>
<p>The word &ldquo;sudo&rdquo; in front of some of them means &ldquo;as the administrator&rdquo;. The computer asks for your password because something is being changed for all users. When you type it, nothing appears on the screen, not even dots. This is intended. Type it blindly and press Enter.</p>
<h3>The moment of truth</h3>
<p>At the end you type k6 version. An answer should come such as &ldquo;k6 v2.4.0&rdquo; with a few details in brackets. The number may be higher in your case. If a line like this comes, you are finished, and you can be a little proud.</p>
<p>If instead of it &ldquo;command not found&rdquo; or &ldquo;not recognised&rdquo; comes, then k6 is most probably there, and your terminal does not know it yet. When a terminal is opened, it learns a list of folders in which it looks for programs. This list is called PATH. If you install something new while it is open, it does not notice. So close the window, open a new one, and ask again. In nine cases out of ten this was all.</p>
{steps('If something goes wrong', [
    '<b>k6 is not recognised</b>: open a new terminal. On Windows sign out and in again, or check that the k6 folder is on PATH.',
    '<b>Behind a company proxy</b>: the key download can be blocked. The docs suggest <code>curl -s https://dl.k6.io/key.gpg | gpg --dearmor | sudo tee /usr/share/keyrings/k6-archive-keyring.gpg</code>.',
    '<b>Old Linux</b>: see the Fedora tab for the <code>--nogpgcheck</code> note.',
    '<b>Still stuck</b>: use the Docker tab. It needs nothing but Docker.'])}
<h3>If nothing helps</h3>
<p>Go through the four points one after the other and do not try everything at the same time. If you change three things at once and it works, you do not know why, and next time you will be in the same place again. And if you are at a computer of your company, ask somebody before you spend two hours on it. Company networks often block downloads, and the colleague at the next desk has probably had the same trouble before.</p>
''', kw=['install k6 windows', 'install k6 mac', 'install k6 linux', 'winget', 'chocolatey', 'msi', 'brew install k6', 'apt-get install k6', 'dnf install k6', 'k6 binary', 'k6 version'])

K.lesson('docker', 'Running k6 with Docker', f'''
<h3>The ship&rsquo;s container</h3>
<p>In the past a ship was loaded with sacks, barrels, crates and loose timber. In each harbour other people had to work out how to lift it. Then somebody invented the metal box in which everything fits, always the same size. Now no crane is interested in what is inside. It lifts the box, and it works in Shanghai just as it does in Rotterdam.</p>
<p>Docker does this with programs. k6 is in such a box, together with everything that it needs. You do not install anything. You say, &ldquo;Fetch the box and let it run.&rdquo; It runs in the same way on Windows, on the Mac and on Linux. When it is finished, the box is thrown away, and your computer is as clean as before. This is pleasant if you only want to try something out, and it is very useful on servers where nobody is allowed to install anything.</p>
<p>But a box has walls. Nearly all difficulties with Docker come from the fact that people forget the walls. There are two of them that matter here.</p>
<h3>The first wall: it does not see your files</h3>
<p>Your script lies on your desk. The box stands next to it, and it cannot look out. If you say &ldquo;run script.js&rdquo;, it looks inside itself, and there is nothing there.</p>
<p>There are two solutions. You can push the script in through a slot. This is what the first command does. The <code>&lt;</code> sends the content of the file in, and the lonely minus sign at the end tells k6, &ldquo;Read from the slot.&rdquo;</p>
{term('Linux or macOS: send the script on standard input', 'docker run --rm -i grafana/k6 run - <script.js')}
<p>On Windows in PowerShell the character <code>&lt;</code> does not exist in this form, so it is written the other way round. First the file is read, and then it is handed on with the vertical line.</p>
{term('Windows PowerShell: the same idea', 'cat script.js | docker run --rm -i grafana/k6 run -')}
<p>Or you open a door in the wall. With -v you say, &ldquo;My folder here is to be visible in there, under the name /app.&rdquo; This is better as soon as your script needs further files, for example a list with users. With -w you say in which folder the work is to begin.</p>
{term('Share the current folder, so scripts can open data files', 'docker run --rm -u $(id -u) -v $PWD:/app -w /app grafana/k6 run script.js')}
<p>The part with -u in the last command looks mysterious. It says as whom the program in the box is working, namely as you. Without it, a report that k6 writes might belong to somebody else afterwards, and you would not be allowed to delete it.</p>
<h3>The second wall: it has its own &ldquo;localhost&rdquo;</h3>
<p>This is where almost everybody gets stuck once. &ldquo;localhost&rdquo; is not an address like others. It means &ldquo;here, where I am&rdquo;. If you say, &ldquo;Put it here,&rdquo; then &ldquo;here&rdquo; is where you are standing. If I say it, it is somewhere else.</p>
<p>The shop is running on your computer, on localhost, door number 3333. In the box k6 says, &ldquo;Go to localhost, door 3333.&rdquo; But in the box &ldquo;localhost&rdquo; is the box. There is no shop in there. So the answer is &ldquo;connection refused&rdquo;: nobody is standing behind this door.</p>
{viz('k6docker')}
<h3>Play through the solutions</h3>
<p>The animation begins with exactly this case, and the request fails at the second step. Now take the second suggestion. On Linux you can say --network host. This means, &ldquo;Do not build a wall for the network at all. Share mine.&rdquo; Now &ldquo;here&rdquo; is the same for both, and the request arrives.</p>
<p>On Windows and on the Mac this does not work so easily, because Docker runs in a small computer inside the computer there. For this Docker has invented a special name: host.docker.internal. It means &ldquo;the computer on which my box is standing&rdquo;. So you write this name into the script. And there is one more thing to do on the other side. Usually the shop only opens the door for visitors from the same house. With HOST=0.0.0.0 you tell it to open for everybody. The third suggestion shows both together.</p>
<p>Change just one of the three settings back each time and watch at which step it fails. After five minutes you have understood something at which even experienced people sometimes sit for an evening.</p>
{table(['Problem', 'Why', 'Fix'], [
    ['<code>connection refused</code> to localhost:3333', 'Inside the container, localhost means the container itself', 'Linux: add <code>--network host</code>. Docker Desktop on Windows or macOS: use <code>http://host.docker.internal:3333</code> in the script and start the cafe with <code>HOST=0.0.0.0 node cafe.mjs</code>'],
    ['<code>open users.csv: no such file</code>', 'The file is on your computer, not in the container', 'Share the folder with <code>-v</code> and <code>-w</code> as above'],
    ['Results or reports vanish', '<code>--rm</code> deletes the container when it stops', 'Write files into the shared folder']])}
<h3>Box or real installation</h3>
<p>If you are learning, install k6 properly. It saves you both walls, and every example in this subject works as it is written. Take Docker if you are not allowed to install anything, or later, when your tests are to run on a server automatically. There the box is the best choice, since everybody gets exactly the same version.</p>
{note('The <code>-</code> after run means read the script from standard input. That only works for a single file. A script that imports other files needs the folder shared with -v.', 'tip')}
''', kw=['k6 docker', 'grafana/k6 image', 'docker run k6', 'host.docker.internal', 'network host', 'volume'])

K.lesson('editor', 'Set up your code editor', f'''
<h3>A telephone that finishes your words</h3>
<p>When you type a message on the telephone, it suggests the next word. You type &ldquo;tom&rdquo;, and it offers &ldquo;tomorrow&rdquo;. This is not only quicker. You also make fewer mistakes, since you do not have to know how the word is spelled.</p>
<p>A code editor can do the same for programs. You type &ldquo;http.&rdquo; and a list opens: get, post, put, del, batch. You no longer have to know what everything is called. You hold the mouse over a word, and an explanation appears. And if you mistype something, a red wavy line appears under it before you have even started the test.</p>
<p>But for this the editor has to know k6. It knows JavaScript, but it has never heard of &ldquo;k6/http&rdquo;. You have to give it a dictionary. The makers of k6 have written one. It is called @types/k6.</p>
{term('Terminal, inside your test folder', '''npm init --yes
npm install --save-dev @types/k6''')}
<h3>What the two lines do</h3>
<p>npm is the pharmacy for JavaScript, a package manager like the ones in the lesson before. It comes with Node.js. The first line says, &ldquo;In this folder there is a project.&rdquo; It creates a small file in which it is noted what the project needs. The --yes answers all the questions with yes. The second fetches the dictionary and puts it into a folder called node_modules.</p>
<p>One thing confuses many people. You are installing something with npm for k6, although it was said earlier that k6 does not know any npm packages. Both are true. The dictionary is not for k6. It is only for your editor. If you delete the folder, all your tests go on running, only the suggestions are gone.</p>
{steps('Visual Studio Code in five steps', [
    'Install Visual Studio Code from code.visualstudio.com.',
    'Open your test folder with File, Open Folder.',
    'Run the two npm commands above in the built in terminal (View, Terminal).',
    'Optional: install the k6 extension from the marketplace (its id is k6.k6) to run scripts from the editor.',
    'Type <code>import http from &#39;k6/http&#39;</code>, then <code>http.</code> and watch the suggestions appear.'])}
<h3>The small test at the end</h3>
<p>The fifth point is your check. Type the line with import, then on a new line http and a dot. If a list with suggestions opens, it is working. If it does not, you probably have a single file open and not the folder. The editor looks for the dictionary in the folder that is open. So choose &ldquo;Open Folder&rdquo;, not &ldquo;Open File&rdquo;.</p>
{note('Since k6 2.0 the command <code>k6 x mcp</code> starts a k6 MCP server for AI assistants, and <code>k6 x agent</code> sets up editor skills. They are optional helpers, and you should still read and understand every script before you run it.', 'tip')}
''', kw=['intellisense', '@types/k6', 'vs code k6 extension', 'code editor', 'autocomplete', 'k6 x mcp'])

K.lesson('cafe', 'Start the Bytes Cafe practice app', f'''
<h3>A practice kitchen</h3>
<p>Somebody who is learning to be a cook does not begin in a full restaurant. There is a practice kitchen. The stove is real, the knives are real, the food is real. Only there is nobody sitting outside who is hungry and waiting. If something burns, you open the window and begin again.</p>
<p>Bytes Cafe is this practice kitchen. It is a small food shop that runs on your own computer. It has a menu with six dishes, a login, orders, even a chat. And it was built so that it behaves like a real server under load. There are six cooks in the kitchen. If more orders come than six cooks can manage, the orders wait. You have already seen this in the animation of the first section. Now you can do it for real.</p>
<p>It also has a few deliberate defects. One address is slow, as slow as you want. One fails with every tenth call. This is worth its weight in gold for learning, because in a perfect shop you would never see what an error looks like.</p>
{setup('Bytes Cafe in four steps', [
    ('Download', '<a href="./files/cafe.mjs" download>cafe.mjs</a>, <a href="./files/cafe.proto" download>cafe.proto</a> and <a href="./files/package.json" download>package.json</a> into one empty folder.'),
    ('Install Node.js', 'version 18 or newer from nodejs.org, if you do not have it.'),
    ('Install the helper packages', 'open a terminal in that folder and run <code>npm install</code>.'),
    ('Start it', 'run <code>node cafe.mjs</code> and leave that terminal open. Open http://localhost:3333 in a browser to see the shop.')])}
<h3>Step by step to the open door</h3>
<p>Make a new, empty folder, &ldquo;cafe&rdquo; for example. Put the three files into it. The first is the shop itself. The second describes a special language that you will only need in a later chapter. The third is a shopping list on which it says which additional packages the shop needs.</p>
<p>Then open a terminal in this folder. &ldquo;In this folder&rdquo; is important. A terminal is always standing somewhere, and the commands only look there. On Windows you can click into the address line of the folder and type &ldquo;cmd&rdquo;. On the Mac you type &ldquo;cd&rdquo; with a space and drag the folder into the window.</p>
{term('Terminal', '''npm install
node cafe.mjs''', 'Bytes Cafe on http://localhost:3333 (gRPC on 3334)')}
<p>npm install reads the shopping list and fetches everything. This only has to be done once. node cafe.mjs opens the shop. After this the terminal seems to hang: there is no new line, and you cannot type anything. It is not hanging. It is working. The shop stays open for as long as this window is open. So leave it alone and open a second window for k6. If you close the first one, the shop is closed. This is the most frequent reason for &ldquo;connection refused&rdquo; on the first day.</p>
<p>Now type http://localhost:3333 into your browser. If you see the shop, everything is right.</p>
{table(['Address', 'What it does'], [
    ['<code>GET /api/menu</code>', 'The six dishes as JSON, add <code>?veg=true</code> for vegetarian only'],
    ['<code>GET /api/menu/2</code>', 'One dish, 404 if the id does not exist'],
    ['<code>POST /api/login</code>', 'JSON body with username and password (asha, ravi, meera, john or fatima, all with pass123), returns a token'],
    ['<code>POST /api/orders</code>', 'Needs the header Authorization: Bearer token, body with itemId and qty, returns 201'],
    ['<code>GET /api/slow?ms=800</code>', 'Answers after the number of milliseconds you ask for (up to 5000)'],
    ['<code>GET /api/flaky</code>', 'Every tenth call fails with 503'],
    ['<code>GET /api/health</code>', 'Shows cooks, busy and queued'],
    ['<code>/login</code> and <code>/account</code>', 'An HTML form with a hidden csrf token and a session cookie'],
    ['<code>ws://localhost:3333/ws/chat</code>', 'A chat room over WebSockets'],
    ['<code>localhost:3334</code>', 'gRPC service cafe.Kitchen with GetItem and PlaceOrder']])}
<h3>A look at the menu of addresses</h3>
<p>You do not have to learn the table by heart. Come back to it when you need something. But look at two lines now. /api/slow?ms=800 answers after 800 milliseconds, and you may change the number. With this you can practise what a slow page does to your numbers. And /api/health is the best address to begin with. It only asks, &ldquo;Are you there, and how much is going on in the kitchen?&rdquo;</p>
<p>This is exactly what your very first k6 program does.</p>
{k6('hello-cafe', 'Your very first k6 run: is the cafe open?', """
import http from 'k6/http';                                          ## the k6 module for HTTP requests

export const options = { iterations: 1 };                           ## run the default function exactly once

export default function () {
  const res = http.get('http://localhost:3333/api/health');          ## one GET request to the cafe
  console.log(`status ${res.status}, body ${res.body}`);            ## print what came back
}
""", cut='log', expect='status 200')}
<h3>The first answer</h3>
<p>iterations: 1 means one single round. No crowd, no load. One visitor puts their head round the door and asks whether it is open. Always begin like this with something new, even in ten years&rsquo; time.</p>
<p>In the output you see one line. At the front is the time, then &ldquo;level=info&rdquo;, that is an ordinary message and no error. Then &ldquo;status 200&rdquo;. In the language of the web 200 means &ldquo;all is well&rdquo;. And then what the shop said: status up, cooks 6, busy 0, queued 0. So it is open, there are six cooks, none has anything to do, and nobody is waiting.</p>
<p>The small backslashes in front of the quotation marks are not a mistake. The whole message is standing inside quotation marks, and so that the inner ones are not confused with the outer ones, they are marked.</p>
{lab('your first run', 'Save this script as hello.js in a new folder, start the cafe in another terminal, then run <code>k6 run hello.js</code>. You should see status 200 and the body with cooks 6. Now stop the cafe with Ctrl+C and run the script again. Read the error k6 prints: connection refused means nothing is listening on that port.')}
<h3>Why you should provoke the error</h3>
<p>Please really do the second part of this exercise, stop the shop and start the test once more. Most people skip it. &ldquo;Why should I break something on purpose?&rdquo; Because you will see this error again, in three weeks, at an inconvenient moment. If you have already seen it calmly once, you will know at once, &ldquo;Aha, nobody is standing behind the door.&rdquo; Whoever sees it for the first time under pressure looks for the mistake in the script for an hour.</p>
''', kw=['Bytes Cafe', 'practice app', 'localhost 3333', 'npm install', 'node cafe.mjs', 'first k6 run', 'api health'])

K.lesson('upgrade', 'Upgrading, versions and old tutorials', f'''
<h3>The recipe from the attic</h3>
<p>You find your great-aunt&rsquo;s cookery book in the attic. It says, &ldquo;Bake at moderate heat.&rdquo; Your oven has numbers. It says, &ldquo;One cup of lard.&rdquo; Which cup, and who has lard in the house? The recipe is not wrong. It was written for a different kitchen.</p>
<p>On the internet you find very many such recipes for k6. The tool has existed since 2017, and nobody removes old instructions. When version 2.0 came in May 2026, a few old commands were thrown out. If you copy one of them, k6 says that it does not know it. Beginners then think that they have done something wrong.</p>
<h3>What the number means</h3>
<p>A version has three numbers, for example 2.4.0. Read them from the right to the left. If the last one changes, only mistakes were repaired. You can install it without thinking. If the middle one changes, there is something new, and everything old continues to work. In k6 this happens every few weeks. If the first one changes, old things may have been removed. Then take half an hour, read what has gone, and let all your tests run once with it before you rely on them.</p>
{table(['System', 'Upgrade command'], [
    ['Debian or Ubuntu', '<code>sudo apt-get update</code> then <code>sudo apt-get install k6</code>'],
    ['Fedora or CentOS', '<code>sudo dnf upgrade k6</code>'],
    ['macOS', '<code>brew upgrade k6</code>'],
    ['Windows winget', '<code>winget upgrade k6</code>'],
    ['Windows Chocolatey', '<code>choco upgrade k6</code>'],
    ['Windows installer', 'download and run the latest MSI again'],
    ['Docker', '<code>docker pull grafana/k6:latest</code>, or pin a version tag such as <code>grafana/k6:2.4.0</code>']])}
<p>Look up the line for your own computer and do an upgrade every few months. Not every day, that only makes you nervous. If you work in a team, agree on one version. Otherwise the test is green with you and red with your colleague, and you both look in the wrong place.</p>
<p>With Docker there is one more piece of advice. The word &ldquo;latest&rdquo; always fetches the newest. This sounds practical, and on a server it is a trap. One morning a different version is running there without anybody having changed anything. So write the number down, as in grafana/k6:2.4.0, and raise it on purpose.</p>
{table(['Old command or option (before 2.0)', 'Use this now'], [
    ['<code>k6 login cloud</code>', '<code>k6 cloud login</code>'],
    ['<code>k6 cloud script.js</code>', '<code>k6 cloud run script.js</code>'],
    ['<code>--no-summary</code>', '<code>--summary-mode=disabled</code>'],
    ['<code>options.ext.loadimpact</code>', '<code>options.cloud</code>'],
    ['<code>externally-controlled</code> executor, <code>k6 pause</code>, <code>k6 scale</code>', 'removed, plan the load with stages or scenarios'],
    ['First Input Delay (FID) in browser tests', 'Interaction to Next Paint (INP)']])}
<h3>How to use this list</h3>
<p>Keep this second table in mind as a place to look things up. If you copy a line from the internet and k6 complains, look here first. On the left is the old, on the right the new. In most cases only a word has moved.</p>
<p>For some things there is no replacement. With &ldquo;externally-controlled&rdquo; one was able to add users during a running test, as if with a volume knob. This has gone. Today you decide beforehand how the load is to develop. It is less exciting, and better all the same, since a test that somebody has steered by hand can never be repeated exactly.</p>
{note('In a team, pin one k6 version in CI (for example the Docker tag 2.4.0) so a new release never changes your results by surprise. Upgrade on purpose, in its own change.', 'tip')}
''', kw=['upgrade k6', 'k6 2.0 migration', 'removed commands', 'version pinning', 'semantic versioning'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Install k6 with one command and check k6 version.</p>',
    '<p>Run k6 in Docker, share folders and reach localhost services, set up IntelliSense with @types/k6.</p>',
    '<p>Pin versions in CI, keep a team image, run the browser image, and read release notes before upgrading.</p>',
    '<p>Build a custom k6 with extensions, run it on Kubernetes with the k6 Operator, or in Grafana Cloud k6 load zones.</p>')}
{grow('Install and check k6.', 'Use Docker and the editor well.', 'Own the team’s k6 toolchain.')}
{deep('why a single binary is handy', '<p>k6 is one statically linked Go program with no runtime to install. That is why the same file runs on a laptop, a CI runner and a Kubernetes pod, and why the Docker image is small. Extensions change that, because they need a custom build, which the next sections cover.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I have to understand everything in this chapter before I go on.&rdquo; No. You need two things: k6 version has to give an answer, and the shop has to open in the browser. If you have both, go on. The walls of the box, the seal, the PATH, all of this becomes clear by itself as soon as you need it for the first time. Nobody understands a kitchen by reading the instructions for the stove.</p>
''', kw=['beginner to expert', 'k6 toolchain', 'single binary'])

K.lesson('recap', 'Chapter summary', f'''
<p>Check your table now, one thing after another. Open a terminal and type k6 version. Open the shop in one window and leave it alone. In a second one run the small script for the first visit. Then stop the shop and run it again, and read the error aloud.</p>
<p>And for those who like a riddle, set the animation to Docker Desktop with the address host.docker.internal but leave the shop at &ldquo;127.0.0.1 only&rdquo;. Before you press Play, say what will happen, and why. If you say, &ldquo;The box finds the house, but nobody opens the door,&rdquo; then you have got it.</p>
{recap([
    '<b>Windows</b>: winget install k6 --source winget, choco install k6 or the MSI.',
    '<b>macOS</b>: brew install k6. <b>Debian or Ubuntu</b>: add the dl.k6.io key and source, then apt-get install k6. <b>Fedora</b>: dnf install the repo.rpm, then k6.',
    '<b>Docker</b>: grafana/k6, send the script with run -, share folders with -v, use --network host or host.docker.internal for local apps.',
    '<b>Editor</b>: npm install --save-dev @types/k6 gives autocomplete.',
    '<b>Practice</b>: Bytes Cafe on localhost:3333, started with node cafe.mjs.'],
    'Getting started 3.2: write and run your first real load test and read its summary.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which command checks that k6 is installed?', ['k6 check', 'k6 version', 'k6 status', 'k6 --install'], 1, 'Prints the version.', 'It prints k6 v and the number.')
K.quiz('e', 'On macOS the usual install command is', ['apt-get install k6', 'brew install k6', 'choco install k6', 'pip install k6'], 1, 'Homebrew.', 'brew upgrade k6 updates it.')
K.quiz('e', 'Why does this subject use the Bytes Cafe app on your own computer?', ['It is faster than the internet', 'Load testing a site you do not own can look like an attack and harm others', 'k6 only works offline', 'It is required by k6'], 1, 'Permission.', 'Always test what you own or are allowed to test.')
K.quiz('m', 'Which official Docker image runs k6?', ['k6io/k6', 'grafana/k6', 'apache/k6', 'loadimpact/k6pro'], 1, 'The company that owns k6.', 'There is also a with-browser image.')
K.quiz('m', 'In docker run --rm -i grafana/k6 run - &lt;script.js, what does the - mean?', ['Run nothing', 'Read the script from standard input', 'Use the default script', 'Quiet mode'], 1, 'Input stream.', 'Works for single file scripts.')
K.quiz('m', 'Inside a Docker container, localhost:3333 points to', ['Your computer', 'The container itself', 'The internet', 'The Docker registry'], 1, 'Sealed box.', 'Use --network host or host.docker.internal.')
K.quiz('m', 'Which npm package gives editors k6 autocomplete?', ['k6', '@types/k6', 'k6-intellisense', '@grafana/k6-cli'], 1, 'Type definitions.', 'Install it as a dev dependency.')
K.quiz('h', 'You installed k6 but the terminal says k6 is not recognised. What do you try first?', ['Reinstall Windows', 'Open a new terminal so it reads the updated PATH', 'Use Python', 'Delete the MSI'], 1, 'Old window, old PATH.', 'Then check the PATH entry.')
K.quiz('h', 'Which command replaced k6 login cloud in k6 2.0?', ['k6 cloud login', 'k6 auth', 'k6 login', 'k6 cloud auth'], 0, 'Under cloud.', 'Old login was removed.')
K.quiz('h', 'Why pin a k6 version tag in CI?', ['It is required', 'So a new release cannot change results by surprise', 'Tags run faster', 'Latest is not allowed'], 1, 'Repeatable runs.', 'Upgrade on purpose.')
K.quiz('x', 'Interview: a k6 script in Docker cannot open users.csv. Why, and how do you fix it?', ['k6 cannot read CSV', 'The file is not inside the container. Share the folder with -v and set the working directory with -w.', 'Use JSON instead', 'Run as root'], 1, 'Sealed box.', 'Same idea for writing reports.')

K.calc('e', 'The Debian install uses four commands. You type each in 15 seconds. How many seconds in total?', '60', 'Multiply.', ['4 commands.', '15 s each.', eq('4 × 15 = 60 s')], check=60)
K.calc('e', 'Bytes Cafe runs on port 3333 and gRPC on the next port. Which port is gRPC?', '3334', 'Add one.', ['3333 + 1.', '= 3334.', eq('3334')], check=3334)
K.calc('m', 'On Docker Hub the grafana/k6:2.4.0 image for amd64 is about 36 MB compressed and 2.4.0-with-browser about 367 MB. How many times bigger is the browser image? Give 1 decimal.', '10.2', 'Divide.', ['367 ÷ 36.', '= 10.19.', eq('about 10.2 times')], check=367 / 36, tol=0.05)
K.calc('m', '/api/flaky fails every tenth call. In 250 calls, how many fail?', '25', 'Divide by 10.', ['One in ten fails.', '250 ÷ 10.', eq('25 failures')], check=25)
K.calc('h', 'k6 2.0 came in May 2026 and v2.4.0 in November 2026. Four minor releases in how many months, and how many months per release on average? Give the months per release.', '1.5', 'Months, then divide.', ['May to November is 6 months.', '4 releases (2.1 to 2.4).', eq('6 ÷ 4 = 1.5 months')], check=1.5)
K.calc('h', 'A team of 8 testers each loses 20 minutes a week fixing different k6 versions. Pinning one version saves that. How many hours a month (4 weeks) are saved? Give 2 decimals.', '10.67', 'Minutes per week, then per month, then hours.', ['8 × 20 = 160 min a week.', '160 × 4 = 640 min.', eq('640 ÷ 60 ≈ 10.67 h')], check=640 / 60, tol=0.01)

K.must('Install commands', 'winget install k6 --source winget, choco install k6, brew install k6, apt-get install k6 after adding the dl.k6.io source, dnf install k6.')
K.must('Check it', 'k6 version prints k6 v2.4.0 and the Go version and platform.')
K.must('Docker', 'docker run --rm -i grafana/k6 run - &lt;script.js. Share folders with -v and -w. Inside the container localhost is the container.')
K.must('Editor', 'npm install --save-dev @types/k6 for autocomplete in VS Code or IntelliJ.')
K.must('Safety', 'Only load test systems you own or have written permission to test. Practise on Bytes Cafe.')

T = K.topic(
    slug='k6-install', topic='k6-install', step=(3, 'Install and first run', 'k6-s3', 'Install k6, run your first test and learn the test lifecycle.', 'Beginner'),
    title='Install k6 on Windows, macOS, Linux and Docker', short='Install k6', badge='3.1', minutes=40,
    lead='Install k6 with winget, Chocolatey, the MSI, Homebrew, apt, dnf, Docker or a single binary, set up your editor, and start the Bytes Cafe practice app for every example in this subject.',
    desc='install k6, k6 windows, k6 mac, k6 linux, k6 docker, k6 binary, @types/k6, VS Code, Bytes Cafe practice app, upgrade k6',
    summary='Install k6 on every system, use it in Docker, set up the editor and start the practice app.',
    keywords=['install k6', 'k6 docker', 'k6 windows', 'k6 linux', '@types/k6'],
    recap='<p>Install k6 with your system’s package manager or Docker, check it with k6 version, and practise only on apps you own, such as Bytes Cafe.</p>',
    added='2026-12-03')
