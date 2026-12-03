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
{talk('Before you cook, you lay out the pan, the stove and the ingredients. Load testing is the same. You need four things. First, the k6 program itself. Second, a code editor to write scripts, such as Visual Studio Code. Third, a terminal, the black window where you type commands. Fourth, something safe to test. In this subject that is Bytes Cafe, a tiny food ordering app that runs on your own computer, so you never send load to a real website by mistake.')}
{setup('your k6 workbench', [
    ('k6:', 'one small program. Install it with your operating system’s package manager, a Windows installer, Docker or a single download.'),
    ('An editor:', 'Visual Studio Code is free and has a k6 extension. Any editor works.'),
    ('A terminal:', 'PowerShell or Windows Terminal on Windows, Terminal on macOS, any shell on Linux.'),
    ('Node.js (only for the practice app):', 'Bytes Cafe is a small Node.js program. k6 itself does not need Node.js.'),
    ('Bytes Cafe:', 'download three files from this page, run npm install, then node cafe.mjs. It listens on http://localhost:3333.')])}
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
{talk('Pick the tab for your computer and follow it from top to bottom. Every command comes from the official Grafana k6 installation guide. When you are done, the command k6 version must print a line that starts with k6 v and a number. If it says command not found, open a new terminal window, because the old one does not know about the program you just installed.')}
{ostabs([('Windows', WIN), ('macOS', MAC), ('Debian or Ubuntu', DEB), ('Fedora or CentOS', RPM), ('Docker', DOCKER), ('Binary', BIN)])}
{steps('If something goes wrong', [
    '<b>k6 is not recognised</b>: open a new terminal. On Windows sign out and in again, or check that the k6 folder is on PATH.',
    '<b>Behind a company proxy</b>: the key download can be blocked. The docs suggest <code>curl -s https://dl.k6.io/key.gpg | gpg --dearmor | sudo tee /usr/share/keyrings/k6-archive-keyring.gpg</code>.',
    '<b>Old Linux</b>: see the Fedora tab for the <code>--nogpgcheck</code> note.',
    '<b>Still stuck</b>: use the Docker tab. It needs nothing but Docker.'])}
''', kw=['install k6 windows', 'install k6 mac', 'install k6 linux', 'winget', 'chocolatey', 'msi', 'brew install k6', 'apt-get install k6', 'dnf install k6', 'k6 binary', 'k6 version'])

K.lesson('docker', 'Running k6 with Docker', f'''
{talk('Docker runs k6 inside a small sealed box called a container. The box cannot see the files on your computer unless you share them, and it cannot see programs on your computer through localhost unless you share the network. Those two facts explain every Docker command below.')}
{viz('k6docker')}
{term('Linux or macOS: send the script on standard input', 'docker run --rm -i grafana/k6 run - <script.js')}
{term('Windows PowerShell: the same idea', 'cat script.js | docker run --rm -i grafana/k6 run -')}
{term('Share the current folder, so scripts can open data files', 'docker run --rm -u $(id -u) -v $PWD:/app -w /app grafana/k6 run script.js')}
{table(['Problem', 'Why', 'Fix'], [
    ['<code>connection refused</code> to localhost:3333', 'Inside the container, localhost means the container itself', 'Linux: add <code>--network host</code>. Docker Desktop on Windows or macOS: use <code>http://host.docker.internal:3333</code> in the script and start the cafe with <code>HOST=0.0.0.0 node cafe.mjs</code>'],
    ['<code>open users.csv: no such file</code>', 'The file is on your computer, not in the container', 'Share the folder with <code>-v</code> and <code>-w</code> as above'],
    ['Results or reports vanish', '<code>--rm</code> deletes the container when it stops', 'Write files into the shared folder']])}
{note('The <code>-</code> after run means read the script from standard input. That only works for a single file. A script that imports other files needs the folder shared with -v.', 'tip')}
''', kw=['k6 docker', 'grafana/k6 image', 'docker run k6', 'host.docker.internal', 'network host', 'volume'])

K.lesson('editor', 'Set up your code editor', f'''
{talk('k6 scripts are JavaScript files, so any editor can open them. With a little set up, your editor can also suggest k6 functions as you type and show their help when you hover, the way a phone keyboard suggests the next word. k6 publishes its type definitions as the npm package @types/k6. Install it once in your test folder and Visual Studio Code or IntelliJ IDEA will understand every k6 module.')}
{term('Terminal, inside your test folder', '''npm init --yes
npm install --save-dev @types/k6''')}
{steps('Visual Studio Code in five steps', [
    'Install Visual Studio Code from code.visualstudio.com.',
    'Open your test folder with File, Open Folder.',
    'Run the two npm commands above in the built in terminal (View, Terminal).',
    'Optional: install the k6 extension from the marketplace (its id is k6.k6) to run scripts from the editor.',
    'Type <code>import http from &#39;k6/http&#39;</code>, then <code>http.</code> and watch the suggestions appear.'])}
{note('Since k6 2.0 the command <code>k6 x mcp</code> starts a k6 MCP server for AI assistants, and <code>k6 x agent</code> sets up editor skills. They are optional helpers, and you should still read and understand every script before you run it.', 'tip')}
''', kw=['intellisense', '@types/k6', 'vs code k6 extension', 'code editor', 'autocomplete', 'k6 x mcp'])

K.lesson('cafe', 'Start the Bytes Cafe practice app', f'''
{talk('Every example in this subject was run for real against Bytes Cafe, a pretend food shop with six cooks in its kitchen. Because it lives on your own computer, you can hit it as hard as you like and nobody else is affected. It has a menu, a login, orders, a slow endpoint, a flaky endpoint that fails every tenth call, a chat over WebSockets and a gRPC service. When too many orders arrive at once, they wait for a free cook, so you will see response times grow under load just like a real server.')}
{setup('Bytes Cafe in four steps', [
    ('Download', '<a href="./files/cafe.mjs" download>cafe.mjs</a>, <a href="./files/cafe.proto" download>cafe.proto</a> and <a href="./files/package.json" download>package.json</a> into one empty folder.'),
    ('Install Node.js', 'version 18 or newer from nodejs.org, if you do not have it.'),
    ('Install the helper packages', 'open a terminal in that folder and run <code>npm install</code>.'),
    ('Start it', 'run <code>node cafe.mjs</code> and leave that terminal open. Open http://localhost:3333 in a browser to see the shop.')])}
{term('Terminal', '''npm install
node cafe.mjs''', 'Bytes Cafe on http://localhost:3333 (gRPC on 3334)')}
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
{k6('hello-cafe', 'Your very first k6 run: is the cafe open?', """
import http from 'k6/http';                                          ## the k6 module for HTTP requests

export const options = { iterations: 1 };                           ## run the default function exactly once

export default function () {
  const res = http.get('http://localhost:3333/api/health');          ## one GET request to the cafe
  console.log(`status ${res.status}, body ${res.body}`);            ## print what came back
}
""", cut='log', expect='status 200')}
{lab('your first run', 'Save this script as hello.js in a new folder, start the cafe in another terminal, then run <code>k6 run hello.js</code>. You should see status 200 and the body with cooks 6. Now stop the cafe with Ctrl+C and run the script again. Read the error k6 prints: connection refused means nothing is listening on that port.')}
''', kw=['Bytes Cafe', 'practice app', 'localhost 3333', 'npm install', 'node cafe.mjs', 'first k6 run', 'api health'])

K.lesson('upgrade', 'Upgrading, versions and old tutorials', f'''
{talk('k6 releases a new minor version every few weeks. Every page here was run with k6 v2.4.0. Version numbers follow the pattern major.minor.patch. A new major version, like 2.0 in May 2026, may remove old features, so very old blog posts and videos can show commands that no longer exist. When something from an old tutorial fails, check whether it was removed in 2.0.')}
{table(['System', 'Upgrade command'], [
    ['Debian or Ubuntu', '<code>sudo apt-get update</code> then <code>sudo apt-get install k6</code>'],
    ['Fedora or CentOS', '<code>sudo dnf upgrade k6</code>'],
    ['macOS', '<code>brew upgrade k6</code>'],
    ['Windows winget', '<code>winget upgrade k6</code>'],
    ['Windows Chocolatey', '<code>choco upgrade k6</code>'],
    ['Windows installer', 'download and run the latest MSI again'],
    ['Docker', '<code>docker pull grafana/k6:latest</code>, or pin a version tag such as <code>grafana/k6:2.4.0</code>']])}
{table(['Old command or option (before 2.0)', 'Use this now'], [
    ['<code>k6 login cloud</code>', '<code>k6 cloud login</code>'],
    ['<code>k6 cloud script.js</code>', '<code>k6 cloud run script.js</code>'],
    ['<code>--no-summary</code>', '<code>--summary-mode=disabled</code>'],
    ['<code>options.ext.loadimpact</code>', '<code>options.cloud</code>'],
    ['<code>externally-controlled</code> executor, <code>k6 pause</code>, <code>k6 scale</code>', 'removed, plan the load with stages or scenarios'],
    ['First Input Delay (FID) in browser tests', 'Interaction to Next Paint (INP)']])}
{note('In a team, pin one k6 version in CI (for example the Docker tag 2.4.0) so a new release never changes your results by surprise. Upgrade on purpose, in its own change.', 'tip')}
''', kw=['upgrade k6', 'k6 2.0 migration', 'removed commands', 'version pinning', 'semantic versioning'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Installing is a one time job, but how you install matters more as tests grow.')}
{ladder(
    '<p>Install k6 with one command and check k6 version.</p>',
    '<p>Run k6 in Docker, share folders and reach localhost services, set up IntelliSense with @types/k6.</p>',
    '<p>Pin versions in CI, keep a team image, run the browser image, and read release notes before upgrading.</p>',
    '<p>Build a custom k6 with extensions, run it on Kubernetes with the k6 Operator, or in Grafana Cloud k6 load zones.</p>')}
{grow('Install and check k6.', 'Use Docker and the editor well.', 'Own the team’s k6 toolchain.')}
{deep('why a single binary is handy', '<p>k6 is one statically linked Go program with no runtime to install. That is why the same file runs on a laptop, a CI runner and a Kubernetes pod, and why the Docker image is small. Extensions change that, because they need a custom build, which the next sections cover.</p>')}
''', kw=['beginner to expert', 'k6 toolchain', 'single binary'])

K.lesson('recap', 'Chapter summary', f'''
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
