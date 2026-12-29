# Chapter 7.2: GitHub Actions from scratch. Baby steps from an empty GitHub repository to a green CI run on every
# commit, using the sample calc-app project (tools/git-build/starter). Its workflows passed actionlint and every command
# in them was run for real. Covers the CI workflow line by line, what Dev and QA each change and why, branch
# protection with required checks, the QA regression workflow, and the errors beginners hit first.
# Sources: GitHub docs quickstart for Actions, workflow syntax, downloading workflow artifacts, about protected
# branches, actions/checkout, setup-python, upload-artifact and download-artifact READMEs, gh run download manual.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa, changes, babystep, starter

K = Kit()

DL = '<a href="calc-app-starter.zip" download>calc-app-starter.zip</a>'

K.lesson('setup', 'Baby steps: from nothing to a green build', f'''
<h3>The first loaf of bread</h3>
<p>You can read ten books about baking bread. After that you know a lot and still have no bread. Then one Saturday you bake your first loaf, with a simple recipe, exactly according to the instructions. It turns out a little lopsided. But from that day on you understand what the books meant by &ldquo;until the dough no longer sticks&rdquo;.</p>
<p>This chapter is the simple recipe. In ten small steps you build a real pipeline that runs on real machines and belongs to you. Do not only read it. Take an hour, open the terminal beside this page, and tick each step when it is done. The two chapters before this one will then change from words into things you have seen.</p>
<p>The project is deliberately tiny, a calculator with a handful of functions. The program is not what matters here. What matters is the path from your folder to a tested parcel.</p>
{babystep(1, 'Install the tools', '<p>You need Git (git --version should print 2.28 or newer, for init -b), Python 3.12 or newer and a free GitHub account. Optional: the GitHub CLI gh, for downloading artifacts from the terminal.</p>')}
{babystep(2, 'Get the sample project', f'<p>Download {DL} and unzip it. It holds a tiny calculator, its tests and both pipeline files. You can also type the files yourself from the next lessons.</p>' + sh('What you should have', """cd calc-app
find . -type f | sort""", """./.github/workflows/ci.yml
./.github/workflows/qa-regression.yml
./.gitignore
./.gitlab-ci.yml
./README.md
./app/__init__.py
./app/calc.py
./requirements.txt
./tests/smoke/test_smoke.py
./tests/unit/test_calc.py"""))}
<p>Take a minute to look at the list of files. There are five kinds of things in it. The program is in <code>app</code>. The tests lie in <code>tests</code>, divided into <code>unit</code>, which look at single functions, and <code>smoke</code>, which check the finished parcel. The packages that are needed stand in <code>requirements.txt</code>. And in two places there are instructions for machines: <code>.github/workflows</code> for GitHub, <code>.gitlab-ci.yml</code> for GitLab. The second one GitHub ignores, and you will use it in chapter 8.2.</p>
{babystep(3, 'Prove it works on your computer first', '<p>A pipeline only repeats what works locally. If it fails here, it fails there.</p>' + sh('Run the unit tests locally', """python -m venv .venv
. .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -m pytest -q tests/unit""", """.....                                                                    [100%]
5 passed in 0.02s""", 'Real output'))}
<p>This step is often skipped, and that takes its revenge. If the tests do not run on your own computer, they will not run on somebody else&rsquo;s either, and there it is harder to find out why. The rule is simple: first at home, then in the pipeline. The folder <code>.venv</code> keeps the packages of this project apart from everything else on your computer, and in <code>.gitignore</code> it is already listed.</p>
{babystep(4, 'Create an empty repository on GitHub', '<p>On github.com press New repository. Name it calc-app, choose Public or Private, and do not add a README, .gitignore or license, because the project already has them. Press Create repository and copy the URL it shows.</p>')}
<p>The empty repository is important. If GitHub creates a README for you, then there is already a commit there that you do not have. Your first push would be refused, with <code>fetch first</code>. You know this from chapter 4.1, and now you can avoid it.</p>
{babystep(5, 'Make the first commit and push', sh('Turn the folder into a repository and push', """git init -b main
git add .
git commit -m "Start calc-app with CI"
git remote add origin https://github.com/YOUR-NAME/calc-app.git
git push -u origin main""", """branch 'main' set up to track 'origin/main'.""", 'The last line'))}
{babystep(6, 'Watch the pipeline run', '<p>Open the repository, then the Actions tab. A run of CI has started because you pushed to main. Click it. You see four jobs joined by lines: lint, then unit-tests, then build, then smoke-tests. Each turns green in about a minute. The commit on the Code tab now shows a green check mark.</p>')}
<p>This is the moment for which you did all this. Somewhere in a data centre a machine has just been started that has never seen your project. It fetched your code, installed Python, ran your tests, and vanished again. You have not explained anything to anybody. Everything it needed was in the repository.</p>
<p>Click on the individual jobs and open a few steps. You will recognise the lines, because they are the same commands you typed yourself two steps ago.</p>
{babystep(7, 'Download the build artifact', '<p>On the run page scroll to the Artifacts section. You will see calc-app, unit-report and smoke-report. Click calc-app to download a zip that contains calc-app.zip, the exact file that the smoke tests used.</p>' + sh('Or with the GitHub CLI', """gh run list --workflow ci.yml --limit 3
gh run download RUN_ID -n calc-app -D downloaded"""))}
<p>It may confuse you that there is a zip in a zip. The inner one is made by your build job, the outer one by GitHub for the download. So you unpack twice.</p>
{babystep(8, 'Break it on purpose, on a branch', '<p>A pipeline you have never seen fail is a pipeline you do not trust.</p>' + sh('Change add() so it subtracts', """git switch -c broken-add
# in app/calc.py change: return a + b   to: return a - b
git commit -am "Break add on purpose"
git push -u origin broken-add""") + '<p>Open a pull request from broken-add to main. CI runs because of the pull_request trigger, unit-tests turns red and build and smoke-tests are skipped because they need it. Open the failed step to read the same message you would see locally:</p>' + sh('From the unit-tests log', 'python -m pytest -q tests/unit --junitxml=reports/unit.xml', """FAILED tests/unit/test_calc.py::test_add - assert -1 == 5
1 failed, 4 passed""", 'Real pytest output'))}
<p>This is the most valuable step of all ten. A smoke detector that has never beeped may be good, or its battery may be empty, and from below the two look the same. That is why you hold a match under it once. Only when you have seen red do you know that green means something.</p>
<p>Look at the message calmly. <code>assert -1 == 5</code> says: the test expected five, because two plus three is five. What came out was minus one, because two minus three is minus one. A good test tells you with this one line where to look.</p>
{babystep(9, 'Fix it and see green again', sh('Fix and push to the same branch', """# change it back to: return a + b
git commit -am "Fix add"
git push""") + '<p>The pull request updates and CI runs again. When it is green, merge it. The push to main runs CI once more on the merged code.</p>')}
<p>The way back to green is worth a look too. You did not repair anything on GitHub. You corrected a line on your computer, made a commit, and pushed. The pull request noticed by itself that its branch had moved on, and started everything again. The red run is still in the list below it. It is allowed to stay there. It shows that the check has done its work.</p>
{babystep(10, 'Make the green build a rule', '<p>In the repository open Settings, then Branches (or Rules, Rulesets), and add a rule for main: require a pull request before merging and require status checks to pass, choosing unit-tests and smoke-tests. From now on nobody can merge a red change into main.</p>')}
<p>With the last step a friendly custom becomes a rule. Up to now the pipeline has only said that something is broken. From now on nobody can merge as long as it says so. You read in chapter 4.2 about the sign and the bollard. You have just installed the bollard.</p>
''', kw=['setup from scratch', 'first workflow', 'baby steps', 'Actions tab', 'green build', 'push trigger', 'artifacts section', 'gh run download', 'required status checks'])

K.lesson('ci', 'The CI workflow, line by line', f'''
<h3>The recipe with notes in the margin</h3>
<p>In some cookbooks there are handwritten notes in the margin: &ldquo;not longer, otherwise it gets dry&rdquo;. These notes are more valuable than the recipe, because the recipe says what to do and the note says why.</p>
<p>Here is the whole file that you have just seen working, with notes in the margin. It is about ninety lines long and looks like a lot. But it consists of four jobs that are built in the same way, and if you have understood one, you have understood three quarters of the rest.</p>
{starter('.github/workflows/ci.yml', {3: 'Three triggers: pushes to main, pull requests into main, and a manual Run workflow button.', 10: 'The GITHUB_TOKEN of this run may only read the code. Nothing here needs more.', 14: 'One run per branch or PR. A new push cancels the older, now useless, run.', 21: 'Every job starts on a fresh machine with no files, so every job checks out the code.', 24: 'Quoted so that YAML keeps it a string.', 26: 'compileall fails on any syntax error, the cheapest possible check, so it goes first.', 29: 'unit-tests starts only when lint is green.', 36: 'setup-python caches pip downloads, keyed on requirements.txt.', 39: 'python -m pytest puts the project folder on the import path. --junitxml writes a machine readable report.', 41: 'always() keeps the report even when tests fail, which is exactly when you need it.', 46: 'Reports are small and only useful for a while, so 14 days.', 59: 'Build the package once. Every later test uses this exact file.', 63: 'The artifact name other jobs and workflows use to find it.', 65: 'Fail the job if the zip was not made, instead of uploading nothing with a warning.', 69: 'smoke-tests waits for build, so the artifact exists.', 79: 'Pull the artifact made earlier in this run into dist/.', 84: 'PYTHONPATH points at the zip, so the tests import the packaged app, not the source folder.'})}
<p>Read it in four passes, not from the first to the last line.</p>
<p>First pass, only the top. When does it run? On a push to main, for a pull request to main, and at the press of a button. What may it do? Read. What happens if a new push comes while it is running? The old run is cancelled.</p>
<p>**Second pass, only the names of the jobs and the word <code>needs</code>.** <code>lint</code> needs nothing. <code>unit-tests</code> needs lint, <code>build</code> needs unit-tests, <code>smoke-tests</code> needs build. So it is a chain, and the cheapest check stands at the front. If somebody has forgotten a bracket, this is known after a few seconds, and the expensive jobs do not even start.</p>
<p>**Third pass, only the lines with <code>upload</code> and <code>download</code>.** There are three uploads and one download. Two reports and the parcel are uploaded. The parcel is downloaded by the last job. With this you have found the baton from chapter 6.1.</p>
<p>Fourth pass, the small unusual things. <code>if: always()</code> stands at the reports, for you need a report precisely when something has failed. <code>if-no-files-found: error</code> stands at the parcel. Without this line an empty upload would only give a warning, and the run would be green although there is nothing in it.</p>
<p>And then there is the line that makes the last job valuable: <code>PYTHONPATH=dist/calc-app.zip</code>. It tells Python to look for the program in the parcel and not in the folder next to it. In the tests there is even a check for this: the file name of the loaded program has to contain <code>calc-app.zip</code>. In this way it is certain that the thing being tested is the thing that will be delivered.</p>
{viz('pipeline', preset='starter', plat='gha')}
<p>In the animation the same file is set up as a picture. Let <code>build</code> fail once. The unit tests are green, and the smoke tests are skipped, since without a parcel there is nothing to test. Then let <code>smoke-tests</code> fail. Everything before it is green. That is the case in which the program is right but the parcel is not, for instance because a file was forgotten when packing. Without this fourth job you would learn it from a customer.</p>
{table(['Job', 'Needs', 'Makes', 'Fails when'], [
    ['lint', 'nothing', 'nothing', 'a .py file has a syntax error'],
    ['unit-tests', 'lint', 'unit-report (14 days)', 'a unit test fails'],
    ['build', 'unit-tests', 'calc-app (30 days)', 'the zip cannot be made'],
    ['smoke-tests', 'build', 'smoke-report (14 days)', 'the packaged app is broken or not the packaged one']])}
''', kw=['ci.yml', 'line by line', 'checkout', 'setup-python cache', 'junitxml', 'if always', 'upload-artifact', 'download-artifact', 'retention-days', 'if-no-files-found', 'PYTHONPATH'])

K.lesson('devqa', 'What Dev and QA change, and why', f'''
<h3>The same car, two drivers</h3>
<p>A family shares a car. After every change of driver somebody pushes the seat forwards or backwards and turns the mirror. Nobody thinks that the other one had set it wrongly. They have different legs.</p>
<p>The file from the last lesson is a good car with a medium setting. Developers and testers adjust it differently, because they have different questions. The first want an answer in three minutes. The second want proof that still exists in three months.</p>
{devqa('<p>Goal: the fastest trustworthy answer to "did I break something?".</p><ul><li>Keep lint and unit tests under a few minutes.</li><li>Run on every push to every branch so feedback comes before the pull request.</li><li>Use caches for dependencies.</li><li>Cancel outdated runs.</li><li>Build once and publish the artifact for others.</li></ul>',
       '<p>Goal: evidence that this exact build works, kept long enough to show later.</p><ul><li>Test the artifact, never a rebuild.</li><li>Run long suites on a schedule or on demand, not on every push.</li><li>Use fail-fast: false so one failure does not hide others.</li><li>Keep reports with if: always() and longer retention.</li><li>Make suites selectable with workflow_dispatch inputs.</li></ul>')}
{changes([
    ['branches: [main] under push', 'remove the filter, or add \'feature/**\'', 'feedback on every branch push, before a PR exists', 'Dev'],
    ['python-version: \'3.13\'', 'a matrix of \'3.12\', \'3.13\'', 'prove the code works on every version you support', 'Dev'],
    ['cache: pip', 'keep it, and pin versions in requirements.txt', 'stable cache key, faster installs, same packages every run', 'Dev'],
    ['retention-days: 30 on calc-app', 'longer for release builds, up to 90 (or the repository limit)', 'QA and support must reach the build that was released', 'QA'],
    ['retention-days: 14 on reports', '30 or more for regression reports', 'auditors and later bug reports need the evidence', 'QA'],
    ['smoke-tests job', 'add api-tests and e2e jobs that also need build, with strategy.fail-fast: false', 'more coverage of the same artifact, all failures visible at once', 'QA'],
    ['on: (no schedule)', 'a separate qa-regression.yml with schedule and workflow_dispatch', 'slow suites should not block every developer push', 'QA'],
    ['permissions: contents: read', 'add only what a new job needs, for example actions: read to download from other runs', 'least privilege limits damage from a compromised step', 'Both'],
    ['uses: actions/checkout@v7', 'pin to a full commit SHA in security sensitive repositories', 'a moved tag cannot change what runs (tj-actions, 2025)', 'Both']])}
<p>Do not read this table as a list of things to do. Read it as a menu. For each line there is a reason in the third column, and only if you have this reason do you need the change. A project with two people that runs on a single Python version does not need a matrix. A team that delivers to customers needs a longer storage time from the first day.</p>
<p>Two of the lines often lead to a debate, and both sides are right. Should the pipeline run on every push to every branch? The developers say yes, because then they know early. The person who pays the bill says no, because every run costs minutes. A good middle way is to run the quick jobs always and the slow ones only for a pull request.</p>
{note('Change one thing at a time and push it on a branch with a pull request. The pull request runs the workflow file from the branch, so you see the result before main is affected.', 'tip')}
<h3>A second example: the slow suite of the parcel service</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small parcel service in Bilbao has forty tests that take two minutes, and three hundred that open a real browser and need fifty minutes. At the beginning all of them ran with every push. After two weeks Amaia noticed that her colleagues had begun to push only once a day, in the evening before going home. They did not want to wait.</p>
<p>With this the pipeline had achieved the opposite of what it was there for. The small steps had become large ones again, because of the waiting time.</p>
<p>She divided it up. With each push the forty quick ones run, and in addition the ten browser tests for ordering and paying, because a mistake there would be the most expensive. That is six minutes altogether. All three hundred run at night against the last green parcel, and the result is there in the morning at half past seven.</p>
<p>For two days there was resistance: &ldquo;What if something breaks during the day and we only find out the next morning?&rdquo; That does happen, about once a month. But before, people had been pushing once a day, and so they had found out just as late, only for everything and not just for the rare cases.</p>
''', kw=['Dev changes', 'QA changes', 'retention', 'matrix', 'fail-fast false', 'schedule', 'workflow_dispatch inputs', 'least privilege', 'pin SHA'])

K.lesson('qa', 'The QA regression workflow and common errors', f'''
<h3>The night watchman with the test list</h3>
<p>In a museum the guards look after the visitors during the day. At night one person goes through all the rooms with a list and checks every window, every lamp, every thermometer. During the day there would be no time for this. The round takes two hours, and nobody waits for it.</p>
<p>The second workflow in the project is this round. It does not run on a push. It has an alarm clock and a button. And it does something that you have not seen before: it does not build anything itself. It fetches the parcel that the other workflow has already built.</p>
{starter('.github/workflows/qa-regression.yml', {5: '02:30 UTC, Monday to Friday.', 6: 'The Run workflow button, with an optional input.', 15: 'actions: read lets gh read runs and artifacts of other workflow runs in this repository.', 21: 'The gh CLI is installed on GitHub hosted runners and reads its token from GH_TOKEN.', 32: 'The input arrives through an environment variable, never pasted into the script, so a strange value cannot become a command.', 35: 'The newest successful CI run on main, as a run id.', 38: 'Save the id as a step output for the next step.', 40: 'Download one named artifact from that other run into dist/.', 42: 'The whole suite, unit and smoke, against the packaged build.'})}
<p>The heart of it are the two steps in the middle. The first one finds out which parcel is to be tested. If you typed in a number at the button, it takes that. If not, it asks GitHub for the newest green run on main. The number it finds is handed on to the next step via <code>GITHUB_OUTPUT</code>. The next step fetches the parcel of precisely this run.</p>
<p>Notice how the typed number arrives in the script: via <code>env</code>, as in the last chapter. Even though only people with access can press this button, the rule is kept. A habit that you apply only sometimes is not one.</p>
<p>The last step runs <code>tests</code> as a whole, with <code>if: always()</code> on the report. In the morning there is either a green tick or a report that says what is wrong. And because it is known from which run the parcel came, everybody can fetch exactly the same one and try it out.</p>
<h3>When something does not work</h3>
<p>In the first weeks you will meet a handful of messages again and again. Here they are with their causes.</p>
{table(['You see', 'Cause', 'Fix'], [
    ['No run starts after a push', 'the file is not in .github/workflows/, the YAML is invalid, or the branch filter does not match', 'check the path, open the file on GitHub (it shows YAML errors), check on: push: branches'],
    ['No such file or directory: requirements.txt', 'no actions/checkout step in that job', 'add uses: actions/checkout as the first step of every job'],
    ['ModuleNotFoundError: No module named \'app\'', 'pytest started without the project on the import path', 'run python -m pytest, or set PYTHONPATH'],
    ['download-artifact cannot find calc-app', 'the name differs from the upload, or the job lacks needs: build', 'use the same name and add needs'],
    ['gh run download fails with HTTP 403 or 404', 'the workflow token lacks actions: read, or the artifact expired', 'add the permission, check the retention period'],
    ['A required check stays at Expected and never reports', 'the rule names a job that no longer exists', 'rename the check in the rule or keep the job id']])}
<p>If you look at the causes together, you see that nearly all of them come from two sources. Either the machine is empty and nobody gave it the thing: the code, the package, the artifact. Or a name is not exactly the same in two places: the folder, the artifact, the check. When you are puzzled, ask these two questions first. What did the machine lack? Which name is written differently somewhere else?</p>
<p>And read the log from the bottom to the top. At the very bottom it usually only says that something failed. A few lines above that stands the first real message, and it is nearly always clearer than what follows from it.</p>
<p>Here is how such a search looks in practice. The last job is red, and at the very bottom stands <code>ModuleNotFoundError: No module named 'app'</code>. First question: what did the machine lack? The program. Where should it have come from? From the parcel in the folder <code>dist</code>. So look one step higher, at the download. It says that the artifact was fetched and lies in the folder <code>calc-app</code>. And there is the second question, the one about the names: the download put it into <code>calc-app</code>, but the test command looks in <code>dist</code>. One line, <code>path: dist</code>, was missing. This took three minutes. Without the two questions people often begin to change the program, which was in order the whole time.</p>
<h3>A second example: green for the wrong reason</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mirela in Cluj has set up a pipeline for the program with which a cinema manages its seats. For four weeks everything is green. Then two people buy the same seat. There is a test for exactly this case, and Mirela wrote it herself.</p>
<p>She looks into the log of the last run. It says <code>5 passed</code>. But she has written nineteen tests. The file with the tests for the seats is called <code>seats_test_new.py</code>, and the program for testing looks only for names that begin with <code>test_</code> or end with <code>_test.py</code>. It had never been carried out. Nobody had noticed, because nothing was red.</p>
<p>She renames the file, and one of the fourteen new tests immediately fails. The error had been there for three weeks.</p>
<p>Since then she does two things. When she writes a new test, she first makes it fail once on purpose, so that she knows it is running at all. And from time to time she looks at the number, not only at the colour. A pipeline tells you only whether what it checked was in order. It does not tell you what it did not check.</p>
{ladder(
    '<p>Put the YAML file in .github/workflows/, push, and GitHub runs your tests on every commit. Break it once on purpose so you know what red looks like.</p>',
    '<p>The CI workflow chains lint, unit-tests, build and smoke-tests with needs, builds one artifact and tests it. Branch protection turns the green checks into a merge rule. QA pulls the same artifact into a scheduled workflow.</p>',
    '<p>Each choice trades speed against evidence: triggers, caches and cancel-in-progress make Dev feedback fast, while retention, fail-fast: false and separate scheduled suites give QA durable results.</p>',
    '<p>Mature setups add reusable workflows shared across repositories, artifact attestations that sign which workflow built which file, and test impact analysis that runs only the tests a change can affect.</p>')}
<h3>A wrong belief: once it is set up, it runs by itself</h3>
<p>A pipeline is like a garden. It needs little, but regularly. The versions of the actions become outdated, a test that sometimes fails is annoying, the run slowly gets longer. If nobody looks after it, the team begins to press the button for running it again, and at some point nobody believes the red any more. Agree on a person or a fixed day in the month. Half an hour is enough, and one question: is there anything red that we have got used to?</p>
<h3>What you should take with you</h3>
<ul><li>First make it work on your own computer, then in the pipeline.</li><li>See the pipeline fail once, so that you can trust its green.</li><li>Put the cheapest checks at the front. Keep the reports even when something fails.</li><li>Test the parcel that will be delivered, and not the folder it came from.</li><li>With puzzling errors ask: what did the empty machine lack, and which name does not match.</li></ul>
<p>Something for today: if you have not done the ten steps yet, do the first six. If you have done them, add an eleventh: write a sixth test of your own for a case that is still missing, for example adding two negative numbers, let it fail once, and then make it green. After that the pipeline is no longer from this course. It is yours.</p>
''', kw=['qa-regression.yml', 'schedule', 'workflow_dispatch', 'actions read', 'GH_TOKEN', 'gh run list', 'GITHUB_OUTPUT', 'junit report', 'troubleshooting', 'ModuleNotFoundError'])

K.quiz('e', 'What makes the pipeline start after git push to main?', ['You press a button', 'on: push: branches: [main] in a file under .github/workflows/', 'The README', 'A webhook you must write'], 1, 'The trigger.', 'GitHub reads the workflow files in the pushed commit.')
K.quiz('e', 'Why run the tests on your own computer before pushing the workflow?', ['It is required by GitHub', 'If it fails locally, it fails in CI too, and local is faster to debug', 'To create the artifact', 'To get a token'], 1, 'Local first.', 'A pipeline only repeats commands that work.')
K.quiz('e', 'Where do you download an artifact in the GitHub web page?', ['Settings', 'The Artifacts section of the workflow run page', 'The Code tab', 'Releases only'], 1, 'Run page.', 'Or use gh run download.')
K.quiz('m', 'Why does every job in ci.yml start with actions/checkout?', ['Style', 'Each job runs on a fresh machine with no files', 'To save cache', 'To log in'], 1, 'Fresh runner.', 'Jobs share nothing unless you pass artifacts.')
K.quiz('m', 'Why does the report upload use if: always()?', ['To run faster', 'So the report is kept even when tests fail', 'To skip it on main', 'It is required'], 1, 'Failures need evidence.', 'Without it the step is skipped after a failure.')
K.quiz('m', 'unit-tests fails. What happens to build and smoke-tests?', ['They run anyway', 'They are skipped because they need unit-tests', 'They fail too', 'They retry'], 1, 'needs chain.', 'A job runs only when the jobs it needs succeeded, unless its if says otherwise.')
K.quiz('m', 'Which change is mainly a QA change?', ['Adding cache: pip', 'Cancel in progress', 'Longer retention for regression reports', 'Running lint first'], 2, 'Evidence.', 'QA needs results to stay available.')
K.quiz('h', 'Why does the smoke test set PYTHONPATH=dist/calc-app.zip?', ['Speed', 'So it imports the packaged build, proving the artifact itself works', 'Because the source folder is missing', 'To skip unit tests'], 1, 'Test the artifact.', 'test_smoke checks that app.__file__ comes from the zip.')
K.quiz('h', 'Why does qa-regression.yml pass inputs.ci_run_id through env as RUN_ID?', ['Shorter', 'So a crafted input cannot be injected into the shell script', 'gh needs it', 'Inputs cannot be used in run'], 1, 'Data, not code.', 'Same rule as PR titles.')
K.quiz('x', 'QA wants to test the build of CI run 123 from yesterday. Which permission must the QA workflow have?', ['contents: write', 'actions: read', 'packages: write', 'pull-requests: write'], 1, 'Read runs and artifacts.', 'Artifacts belong to Actions.')

K.calc('e', 'The CI chain runs lint 1, unit-tests 2, build 1, smoke-tests 2 minutes. How many minutes until the artifact exists?', '4', 'Up to build.',
       ['lint ends at 1.', 'unit-tests ends at 3.', eq('build ends at 4')], check=4)
K.calc('e', 'unit-tests fails at minute 3. How many of the four jobs ran?', '2', 'Skipped jobs do not run.',
       ['lint ran and passed.', 'unit-tests ran and failed.', eq('build and smoke-tests were skipped: 2 ran')], check=2)
K.calc('m', 'calc-app has retention-days: 30. The run finished on 3 November. On which day of December does the artifact expire?', '3', 'November has 30 days.',
       ['3 November plus 27 days is 30 November.', 'Three more days reach 30 days in total.', eq('3 December')], check=3)
K.calc('m', 'You add a matrix of 2 Python versions to unit-tests only. How many unit-tests jobs run per push?', '2', 'One per value.',
       ['matrix python: [3.12, 3.13].', 'One job per value.', eq('2 jobs')], check=2)
K.calc('h', 'Without cancel-in-progress, a developer pushes 5 times in 10 minutes and each 6 minute run finishes. With it, only the last run finishes and each cancelled run had used 2 minutes. Runner minutes saved?', '16', 'Compare totals.',
       ['Without: 5 × 6 = 30 minutes.', 'With: 4 × 2 + 6 = 14 minutes.', eq('30 - 14 = 16 minutes saved')], check=16)
K.calc('h', 'The regression workflow runs Monday to Friday. How many scheduled runs in 4 weeks?', '20', 'Five a week.',
       ['Cron day of week 1-5.', '5 runs per week.', eq('5 × 4 = 20 runs')], check=20)

K.must('From scratch', 'Test locally, create an empty repo, commit the project with .github/workflows/ci.yml, push to main, watch the Actions tab, download the artifact, break it on a branch, fix it, then require the checks on main.')
K.must('ci.yml', 'push and pull_request on main plus workflow_dispatch, permissions contents: read, concurrency per ref. lint, unit-tests, build, smoke-tests chained by needs. Checkout in every job.')
K.must('Artifacts in the flow', 'build uploads calc-app once (if-no-files-found: error), smoke-tests downloads it with download-artifact in the same run, reports kept with if: always().')
K.must('Dev versus QA changes', 'Dev: triggers, matrix, cache, cancel-in-progress. QA: test the artifact, separate scheduled suites, fail-fast false, longer retention, inputs.')
K.must('QA regression', 'schedule plus workflow_dispatch input, actions: read, GH_TOKEN, gh run list for the last green run, gh run download -n calc-app, inputs passed through env.')

T = K.topic(
    slug='gha-scratch', topic='gha-scratch', step=(7, 'GitHub Actions', 'gh-actions', 'Write GitHub Actions workflows from the first line: events, jobs, matrix and contexts, then a complete Dev and QA pipeline built from scratch, then artifacts and caches including how to pull a build from any run.', 'Intermediate'),
    title='GitHub Actions from scratch: a green build on every commit', short='Actions from scratch', badge='7.2', minutes=70, added='2026-11-02',
    lead='Baby steps from an empty repository to a pipeline that lints, tests, builds, smoke tests and keeps the package on every commit, then what developers and testers each change, and a QA regression workflow that pulls the build from CI.',
    desc='step by step setup with the downloadable calc-app project, the CI workflow line by line, needs, cache, JUnit reports, upload and download of the build artifact, breaking and fixing a build through a pull request, required status checks, Dev and QA change tables, the scheduled QA regression workflow with gh run download, and the most common errors.',
    summary='A complete GitHub Actions setup from an empty repository, explained line by line, with Dev and QA changes and a QA regression workflow.',
    keywords=['github actions setup', 'ci.yml', 'green build', 'upload-artifact', 'download-artifact', 'qa regression', 'gh run download', 'branch protection'],
    recap='<p>One YAML file and one push give a pipeline. Test locally first, build once, test the artifact, require the checks on main, and let QA pull the same build on its own schedule.</p>')
