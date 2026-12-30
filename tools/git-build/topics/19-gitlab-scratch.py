# Chapter 8.2: GitLab CI/CD from scratch. Baby steps from an empty GitLab.com project to a green pipeline on every
# commit with the same calc-app project, the .gitlab-ci.yml line by line (it passed the official CI schema and every
# command was run for real), the pipeline editor and its Validate tab, unit test reports, what Dev and QA change and
# why, protected branches with Pipelines must succeed, and a scheduled nightly regression.
# Sources: GitLab docs: CI/CD quick start, pipeline editor, CI/CD YAML reference, job artifacts, unit test reports,
# pipeline schedules, protected branches, auto merge and Pipelines must succeed, workflow keyword.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa, changes, babystep, starter

K = Kit()

DL = '<a href="calc-app-starter.zip" download>calc-app-starter.zip</a>'

K.lesson('setup', 'Baby steps: an empty project to a green pipeline', f'''
<h3>The same cake in a different oven</h3>
<p>You know a cake well. You have baked it ten times. Now you are visiting friends and want to bake it there. The recipe is the same. But the oven has different knobs, the spoons are in a different drawer, and the timer sounds different. In the first half hour you are searching. After that it is simply a cake.</p>
<p>In chapter 7.2 you built a pipeline at GitHub for the little calculator. Now you take exactly the same project to GitLab. The program does not change by a single letter, and neither do the tests. Only one file is new, and it is already in the folder. In this way you can look at the oven in peace, without having to think about the dough.</p>
<p>If you have only one of the two at work, do both once all the same. Whoever has seen a thing in two forms knows what belongs to the thing and what only to the form.</p>
{babystep(1, 'Prepare the project on your computer', f'<p>Download {DL} and unzip it, then run the unit tests once as in chapter 7.2: python -m venv .venv, pip install -r requirements.txt, python -m pytest -q tests/unit. You should see 5 passed.</p>')}
{babystep(2, 'Create a blank project on GitLab', '<p>On gitlab.com select New project, then Create blank project. Name it calc-app and clear the option to initialise the repository with a README, because you will push an existing repository. Select Create project and copy the HTTPS or SSH clone URL.</p>')}
{babystep(3, 'Push the project', sh('First push to GitLab', """git init -b main
git add .
git commit -m "Start calc-app with GitLab CI"
git remote add origin https://gitlab.com/YOUR-NAME/calc-app.git
git push -u origin main""") + '<p>If you already pushed the folder to GitHub in chapter 7.2, add GitLab as a second remote instead: git remote add gitlab URL, then git push -u gitlab main.</p>')}
<p>If you already have the project at GitHub, the second way is interesting. One folder on your computer then has two remotes, <code>origin</code> and <code>gitlab</code>. This is what the word distributed from the first chapter means: no place is the real one by nature. Each has the full history, and you decide where you send what.</p>
{babystep(4, 'Watch the pipeline', '<p>In the project, go to Build, Pipelines. A pipeline started as soon as .gitlab-ci.yml arrived on main. Select it to see four stages, lint, test, build and qa, with one job each. Each job log starts by pulling the python:3.13-slim image, then runs the script lines. All four turn green.</p>')}
<p>It can happen that instead of a green tick there is a message about verifying your account. GitLab asks some new users for a telephone number or a payment card before it lets jobs run on its machines. The reason is that computing time given away was used for creating digital coins.</p>
<p>Open the log of a job. The first lines are not from you. The runner reports who it is, fetches the image <code>python:3.13-slim</code>, and then your code. Only after that come your commands, each with a dollar sign in front. If something is red later, look for the last dollar sign. Everything below it belongs to the command that failed.</p>
<p>Then look at how long each job took, and how much of it was your own work. A test run of half a second often sits in a job of forty seconds. The rest is fetching the image, fetching the code, and installing the packages. This is quite normal, and it explains why many tiny jobs can be slower than a few medium ones. Every job sets up its kitchen again.</p>
{babystep(5, 'See the test report and the artifact', '<p>On the pipeline page, the Tests tab lists the 5 unit tests and 3 smoke tests read from the JUnit reports. Open the build job: on the right side, Job artifacts offers Download and Browse, and the archive holds dist/calc-app.zip.</p>')}
<p>This tab with the tests is something that you had to do without at GitHub. There the report was a file that you download. Here GitLab reads it and turns it into a table: which test, how long, how did it turn out. All it needs is one line in the file, which you will see in the next lesson.</p>
{babystep(6, 'Edit the pipeline safely in the browser', '<p>Go to Build, Pipeline editor. It shows .gitlab-ci.yml with syntax checks as you type. The Validate tab simulates a pipeline for a branch and lists the jobs it would create, and the Visualize tab draws the stages and needs. Use them before every commit to the file.</p>')}
<p>Get used to this editor. The most common mistake in such a file is a wrong indentation by two spaces, and it is hard to see with the naked eye. The editor sees it at once. And the simulation answers the question that people otherwise answer by trial: which jobs would there be if I pushed now.</p>
{babystep(7, 'Break it in a merge request', sh('A broken branch', """git switch -c broken-add
# in app/calc.py change: return a + b   to: return a - b
git commit -am "Break add on purpose"
git push -u origin broken-add""") + '<p>The push output prints a link to create a merge request. Open it. The workflow rules now run a merge request pipeline for this branch, unit-tests fails, build and smoke-tests do not start, and the merge request shows the failed test test_add from the JUnit report without opening the log.</p>')}
<p>Compare the result with that at GitHub. <code>test_add</code> fails for the same reason. But here it stands in the merge request itself, with its name, on the same page as the change. The person who reviews sees at once what is broken, without having opened a log.</p>
{babystep(8, 'Fix it and merge', '<p>Change the line back, commit and push. The merge request pipeline runs again and turns green. Merge it, and a branch pipeline runs on main.</p>')}
{babystep(9, 'Require a green pipeline', '<p>Go to Settings, Merge requests, Merge checks and select Pipelines must succeed. Then Settings, Repository, Protected branches: for main set Allowed to merge to Maintainers (or Developers and Maintainers) and Allowed to push and merge to No one. Now every change reaches main through a merge request with a green pipeline.</p>')}
<p>Note that there are two settings in two different places. The first says: only when it is green. The second says: only via a merge request. One without the other has a hole. If only green is required, somebody with the right to push can go past the merge request altogether. If only the merge request is required, it can be merged when red.</p>
{babystep(10, 'Schedule the nightly regression', '<p>Go to Build, Pipeline schedules, New schedule. Enter a description, the interval pattern 30 2 * * 1-5, a time zone, and main as the target branch, then save. Each night the pipeline source is schedule, so the nightly-regression job is added and runs the full suite on the build of that pipeline.</p>')}
<p>With GitHub you needed a second file for the night. Here a time in the settings and a rule on the job are enough. Notice the field for the time zone. If you enter your own, the clock follows summer time by itself, and the run does not wander by an hour twice a year.</p>
''', kw=['gitlab setup', 'create blank project', 'first pipeline', 'Build Pipelines', 'Pipeline editor', 'Validate', 'Tests tab', 'merge request pipeline', 'Pipelines must succeed', 'pipeline schedule'])

K.lesson('file', 'The .gitlab-ci.yml, line by line', f'''
<h3>Ninety lines that fit into four sentences</h3>
<p>Before you read the file line by line, here is what it says, in four sentences. Make a pipeline for merge requests and for branches, but not twice for the same thing. Check the spelling, test, pack, and check the parcel. Keep the reports always and the parcel for a month. And at night, in addition, run everything against the parcel.</p>
<p>If you keep these four sentences in your head, each line has a place to which it belongs.</p>
{starter('.gitlab-ci.yml', {1: 'workflow:rules decide which pipelines exist at all.', 3: 'Merge request pipelines for every merge request.', 4: 'No branch pipeline when the branch has an open merge request, which prevents duplicate pipelines.', 6: 'Branch pipelines otherwise, including main. Tag pushes create no pipeline.', 8: 'The four stages, in order.', 15: 'Every job runs in this Docker image on the instance runner.', 18: 'pip keeps downloads here, inside the project folder, because GitLab can only cache paths inside the project directory.', 23: 'The cheapest check first.', 27: 'Cache pip downloads. The key changes when requirements.txt changes.', 35: 'python -m pytest so the project folder is on the import path. The JUnit file feeds the Tests tab.', 37: 'Keep the report even when tests fail.', 41: 'reports:junit makes GitLab parse the file and show results in the merge request and the Tests tab.', 42: 'Reports are short lived. Without expire_in the instance default applies.', 48: 'Build the package once.', 50: 'The downloaded archive gets this name, with the short commit id, so files from different pipelines do not get mixed up.', 53: 'Keep the build for 30 days.', 57: 'needs with artifacts: true: start right after build and download its artifacts, here dist/calc-app.zip.', 68: 'PYTHONPATH points at the zip so the smoke tests import the packaged build.', 79: 'This job is added only in scheduled pipelines.', 86: 'The full suite against the build of the same pipeline.'})}
<p>Three places deserve a closer look.</p>
<p>The place of the cache. At the top it says <code>PIP_CACHE_DIR: "$CI_PROJECT_DIR/.cache/pip"</code>. Normally pip puts its downloads somewhere in the home directory. But GitLab can only keep files that lie within the project folder. So the shelf is moved into the room from which things may be taken along. If you leave out this line, nothing fails. The cache simply remains empty, for months, and nobody notices.</p>
<p>You can check whether it works, and you should do so once. Start the pipeline a second time without changing anything, and open the log of <code>unit-tests</code>. Near the top there is a line about restoring the cache, and at the installation it now says that packages are taken from the cache and no longer downloaded. If this line is missing on the second run, the path or the label is wrong.</p>
<p>The report, twice. In <code>unit-tests</code> the file <code>reports/unit.xml</code> appears twice, once under <code>paths</code> and once under <code>reports: junit</code>. That looks like a mistake and is intended. Under <code>reports</code> GitLab reads it and makes the table with the tests from it. Under <code>paths</code> it is put into the archive that you can download. If you leave out one, you lose one of the two.</p>
<p>The nightly job. <code>nightly-regression</code> has a rule: only if the source is the schedule. During the day it does not exist. At night it joins the four others, and it runs in the same pipeline that has just built the parcel. This is a difference from the GitHub version, where the night fetched a parcel from the day. Here one is built fresh at night. Both are fine, as long as you know which one you are testing.</p>
{viz('pipeline', preset='starter', plat='gitlab', mode='stages')}
<p>In the animation, set <code>build</code> as the job that fails. <code>smoke-tests</code> does not start then, because in it stands <code>needs</code> with the name <code>build</code>. And now <code>unit-tests</code>. Here build does not start either, although it has no <code>needs</code> at all. The reason is the stage: the test counter was not finished successfully. So there are two different chains that hold a job back, and in the picture you can see both.</p>
{note('GitLab uploads artifacts of all jobs and passes them on to jobs in later stages automatically. needs and dependencies control which ones a job downloads. dependencies: [] downloads none, which saves time in jobs that do not need files.', 'exam')}
''', kw=['.gitlab-ci.yml line by line', 'workflow rules', 'stages', 'default image', 'PIP_CACHE_DIR', 'cache key files', 'junit report', 'artifacts name', 'expire_in', 'needs artifacts', 'dependencies'])

K.lesson('devqa', 'What Dev and QA change on GitLab, and why', f'''
<h3>Two people pack the same car</h3>
<p>Two siblings go on holiday with one car. One packs so that you can get at everything quickly on the way: drinks at the front, jackets on top. The other packs so that nothing is missing on arrival: a list, everything ticked off, the documents in a folder. Neither packs wrongly. If only the first packed, the passports would be missing. If only the second did, the drinks would be right at the bottom.</p>
<p>This is how developers and testers look at the same file.</p>
{devqa('<p>Goal: quick, cheap feedback on every push and merge request.</p><ul><li>Use needs so jobs start as soon as their inputs exist.</li><li>Set interruptible: true so a new push cancels the old pipeline.</li><li>Cache dependencies with a key on the lock file.</li><li>Move shared setup into a hidden job with extends.</li><li>Use protected variables so branches cannot read deploy keys.</li></ul>',
       '<p>Goal: repeatable evidence about the exact build.</p><ul><li>Download the build artifact with needs, never rebuild.</li><li>Split long suites with parallel and CI_NODE_INDEX.</li><li>Publish JUnit reports so failures show in the merge request.</li><li>Schedule regression with pipeline schedules and rules on CI_PIPELINE_SOURCE.</li><li>Keep release builds with longer expire_in or the Keep button.</li></ul>')}
{changes([
    ['image: python:3.13-slim', 'pin a digest, python:3.13-slim@sha256:...', 'the same image every run, even if the tag is updated', 'Both'],
    ['workflow: rules', 'add - if: $CI_COMMIT_TAG for release pipelines', 'tags currently create no pipeline', 'Dev'],
    ['lint job', 'add a real linter such as ruff, with allow_failure: true at first', 'catch style and bug patterns without blocking the team on day one', 'Dev'],
    ['(no interruptible)', 'default: interruptible: true', 'new pushes cancel outdated pipelines (with the project setting for auto cancel)', 'Dev'],
    ['expire_in: 30 days on build', '1 year for tagged release builds, or publish to the package registry', 'support and QA must reach the released file later', 'QA'],
    ['smoke-tests', 'add api-tests and e2e jobs with needs: [build] and parallel: 3', 'more coverage of the same artifact in less wall time', 'QA'],
    ['nightly-regression rules', 'also allow - if: $CI_PIPELINE_SOURCE == "web" with a SUITE variable', 'testers can start a regression on demand from Build, Pipelines, New pipeline', 'QA'],
    ['artifacts: when: always', 'keep it, and add screenshots or logs to paths', 'failures need evidence the most', 'QA']])}
<p>Three rows of this table contain words that have not yet come up.</p>
<p>A digest is the fingerprint of an image. The name <code>python:3.13-slim</code> is a sign on a shelf, and what stands on the shelf is replaced from time to time. With the fingerprint you order this one exact box. For most teams the name is enough. If the same result has to come out in a year&rsquo;s time, the fingerprint is needed.</p>
<p><code>interruptible: true</code> means: this job may be cancelled if something newer comes. For tests that is good. For a delivery it would be bad, for half a delivery is worse than none. So do not set it for everything without looking.</p>
<p>And <code>allow_failure: true</code> is a yellow light. The job may fail, the pipeline shows a warning, and goes on. This is a good way of introducing a new check. The team sees for two weeks what it would find, puts it in order, and then the line is taken out. The danger is that it is never taken out. Write a date beside it.</p>
<h3>When something does not work</h3>
{table(['You see', 'Cause', 'Fix'], [
    ['No pipeline after the push', 'the file name or location is wrong, YAML is invalid, or workflow rules matched nothing (for example a tag push)', 'open the Pipeline editor, read the error, check the workflow rules'],
    ['This job is stuck because you do not have any active runners', 'no runner matches, often because of tags: on the job', 'remove or fix tags, or enable instance runners under Settings, CI/CD, Runners'],
    ['Two pipelines for one push', 'a job has merge request rules but there is no workflow block', 'add the workflow rules from this chapter'],
    ['ModuleNotFoundError in smoke-tests', 'the artifact did not arrive, so dist/calc-app.zip is missing', 'check needs: build with artifacts: true and that build uploaded the path'],
    ['Cache never restores', 'the cache path is outside the project folder', 'set PIP_CACHE_DIR inside $CI_PROJECT_DIR, as in the sample']])}
<p>Read the third row together with the lesson on rules in the last chapter. And with the fourth, remember the two questions from chapter 7.2: what did the machine lack, and which name is written differently? They fit here just as well, because it is an empty machine here too.</p>
<p>There is one mistake that is not in the table, because GitLab gives no message for it. The pipeline is green, but a job that you expected is not there at all. People look for red, and there is no red. So count the jobs from time to time. If there are four in the file and three in the picture, a rule has sent one home. Then the simulation in the pipeline editor helps, for it tells you in advance which ones would be there.</p>
<h3>A second example: Anneli and the green mountain of warnings</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Espoo there is a small team that builds a program for sauna bookings. When Anneli arrives, the pipeline is green. But beside the tick there is a yellow exclamation mark. She clicks on it. Four jobs have <code>allow_failure: true</code>: the check of the spelling, two groups of tests, and the check for unsafe packages. All four are red. They have been for five months.</p>
<p>She asks around. Each one had been allowed to fail &ldquo;for the moment&rdquo;, because there was a delivery the next day. Nobody had decided to give up the checks. It simply never became the next day on which somebody would have taken the line out.</p>
<p>Anneli does not make a big thing of it. She takes one job per week. For the first it is enough to correct eleven lines. In the second group of tests there are three that check something that has not existed for a year, and they are deleted. In the check of the packages there are two genuine finds, and one of them is serious. After five weeks the exclamation mark is gone, and the four lines too.</p>
<p>She then introduces one rule: <code>allow_failure</code> is only permitted with a comment that names a date. Once a month somebody searches the file for the word. This takes one minute.</p>
<p>A light that is always yellow is not a warning. It is a decoration.</p>
''', kw=['Dev changes', 'QA changes', 'interruptible', 'allow_failure', 'image digest', 'expire_in', 'parallel', 'web pipeline', 'stuck job', 'no runners', 'troubleshooting'])

K.lesson('compare', 'The same pipeline on GitHub and GitLab', f'''
<h3>A dictionary for travellers</h3>
<p>If you speak Spanish and travel to Portugal, you do not need a course for beginners. You need a small dictionary with the words that are different, and a list of the words that look the same but mean something else. This table is that dictionary.</p>
{table(['Idea', 'GitHub Actions (ci.yml)', 'GitLab CI/CD (.gitlab-ci.yml)'], [
    ['When to run', '<code>on: push / pull_request</code> with branch filters', '<code>workflow: rules</code> with pipeline source and branch variables'],
    ['Machine', '<code>runs-on: ubuntu-latest</code>, then setup-python', '<code>image: python:3.13-slim</code> on an instance runner'],
    ['Get the code', '<code>actions/checkout</code> in every job', 'automatic, the runner clones before the script'],
    ['Order', '<code>needs</code> only', '<code>stages</code>, plus <code>needs</code> to skip waiting'],
    ['Keep the build', '<code>actions/upload-artifact</code>', '<code>artifacts: paths</code>'],
    ['Use the build later', '<code>actions/download-artifact</code> + needs', 'automatic for later stages, or <code>needs: artifacts: true</code>'],
    ['Test report in the UI', 'upload the XML, or a reporting action', '<code>artifacts: reports: junit</code>, shown in the MR and Tests tab'],
    ['Cache', '<code>cache: pip</code> in setup-python', '<code>cache: key: files:</code> plus a cache folder inside the project'],
    ['Nightly', 'separate workflow with <code>schedule</code>', 'a pipeline schedule plus a job rule on <code>CI_PIPELINE_SOURCE</code>'],
    ['Merge only when green', 'branch rule: required status checks', 'Merge checks: Pipelines must succeed']])}
<p>Three rows are &ldquo;false friends&rdquo;, words or habits that lead you astray when you change over.</p>
<p>The order. At GitHub jobs run side by side as long as nobody says otherwise. At GitLab they stand behind each other in stages as long as nobody says otherwise. If you translate a file from GitHub and forget the stages, everything ends up in the stage <code>test</code>, and the parcel is tested before it exists.</p>
<p>The code. At GitHub you have to fetch it, at GitLab it is there. In one direction you have a superfluous line, in the other an empty folder.</p>
<p>The artifacts. At GitLab a later job gets everything from the earlier stages without asking. At GitHub it gets nothing without asking. If you come from GitLab and forget the download, the file is missing. If you come from GitHub, you wonder where all these files come from.</p>
<p>Here is a small example of how the same thing looks in both. &ldquo;Keep the report, even if the tests have failed.&rdquo; At GitHub you need a step of its own for this, with <code>uses: actions/upload-artifact</code>, a name, a path, and above it <code>if: always()</code>. At GitLab you write two lines under the job, <code>when: always</code> and the path. In the first case keeping is a deed that somebody carries out. In the second it is a property that the job has. Both forms have something going for them. The deed can be placed anywhere, between two other steps for instance. The property is shorter and is harder to forget.</p>
<p>A tip for translating a pipeline: do not begin with the lines. First write down in plain words what it does, in about five sentences, like at the beginning of the second lesson. Then write these sentences in the new form. Whoever translates line by line also translates the habits that made sense only in the old place.</p>
{ladder(
    '<p>Push a .gitlab-ci.yml and GitLab runs it on its own runners. Use the Pipeline editor to check it first, and make green pipelines a merge rule.</p>',
    '<p>workflow rules pick branch or merge request pipelines, four stages run in order, build keeps calc-app.zip, smoke-tests pulls it with needs, JUnit reports show in merge requests, and a schedule adds the regression job.</p>',
    '<p>Dev tunes speed with needs, interruptible and caches. QA tunes evidence with parallel suites, reports, schedules and retention. Pinning image digests makes runs repeatable.</p>',
    '<p>Large organisations move the shared parts into CI/CD components with versioned inputs, enforce required pipelines through compliance frameworks, and sign build provenance for the artifacts they release.</p>')}
<h3>A second example: moving house with a pipeline</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A choir association in Sankt Gallen moves its ticket shop from GitHub to GitLab, because the new hosting company offers it. Corinne translates the pipeline on a Saturday. In the evening everything is green. On Monday a colleague asks why the browser tests are so fast now, 9 seconds and not 6 minutes.</p>
<p>They look. At GitHub the matrix had three browsers, and the variable was called <code>matrix.browser</code>. Corinne had copied the line of the command, but at GitLab this variable is empty. The test program found no browser with an empty name, reported &ldquo;0 tests&rdquo;, and ended without an error. Zero tests of which none failed is green.</p>
<p>She now sets the variable with <code>parallel: matrix</code>, and in addition she tells the test program that zero tests are an error. When moving house the pictures are not what gets lost. It is the small screws. So after every move compare two numbers with those from before: how many tests ran, and how long they took. If one of them has suddenly become much better, that is a reason to look and not a reason to be glad.</p>
<h3>A wrong belief: you have to choose the right one of the two</h3>
<p>There are long discussions about which is better. For learning, the question does not matter, and in most jobs it was answered long before you came. Look for where the code lies, and take what is there. What you take with you from here to every other system is not the spelling. It is the habit of trying things out at home first, putting the cheap checks at the front, building once, testing the parcel, and keeping the reports.</p>
<h3>What you should take with you</h3>
<ul><li>One file is enough: stages, jobs, rules, artifacts and cache stand together.</li><li>The pipeline editor checks and simulates before anything runs.</li><li>With <code>reports: junit</code> the tests appear in the merge request. List the file under <code>paths</code> too if you want to download it.</li><li>The cache has to lie within the project folder.</li><li>Green must be required, and the direct push must be closed. Only both together make a rule.</li></ul>
<p>Something for today: carry out steps 1 to 5. Then put the two pipelines of the calculator, GitHub and GitLab, beside each other in two windows and find for every job on the left its partner on the right. If you can explain the three false friends without looking, you can work with both.</p>
''', kw=['GitHub vs GitLab', 'comparison', 'checkout automatic', 'stages vs needs', 'junit in merge request'])

K.quiz('e', 'Do you need to install a runner to use GitLab CI/CD on GitLab.com?', ['Yes, always', 'No, GitLab.com provides instance runners', 'Only for Python', 'Only for private projects'], 1, 'Hosted.', 'You can still add your own runners.')
K.quiz('e', 'Where do you see pipelines in a GitLab project?', ['Settings, General', 'Build, Pipelines', 'Plan, Issues', 'Deploy, Releases'], 1, 'Build menu.', 'Pipeline editor and schedules are there too.')
K.quiz('e', 'Which GitLab tool checks .gitlab-ci.yml before you commit?', ['Pipeline editor, Validate tab', 'Wiki', 'Snippets', 'Issue board'], 0, 'Editor.', 'It also visualises stages and needs.')
K.quiz('m', 'In the sample, why is PIP_CACHE_DIR inside $CI_PROJECT_DIR?', ['Speed', 'GitLab can only cache paths inside the project folder', 'pip requires it', 'To hide it'], 1, 'Cache paths.', 'Paths outside are not saved.')
K.quiz('m', 'What does reports: junit add?', ['Faster tests', 'Test results shown in the merge request and the Tests tab', 'A new stage', 'Retries'], 1, 'Visibility.', 'It does not change the job status.')
K.quiz('m', 'Which setting stops merging when the pipeline failed?', ['Protected tags', 'Merge checks: Pipelines must succeed', 'Runner tags', 'Auto DevOps'], 1, 'Merge checks.', 'Under Settings, Merge requests.')
K.quiz('m', 'When is nightly-regression added to a pipeline?', ['Every push', 'Only when the pipeline source is schedule', 'Only for tags', 'Never'], 1, 'Its rule.', 'Pipeline schedules create such pipelines.')
K.quiz('h', 'A job log says it is stuck because there are no active runners. Most likely cause on GitLab.com?', ['Bad Python code', 'The job has tags that no available runner has', 'The cache is full', 'The branch is protected'], 1, 'Tags select runners.', 'Remove or fix the tags.')
K.quiz('h', 'Your .gitlab-ci.yml has the sample workflow rules. You push tag v1.0. What runs?', ['A tag pipeline', 'Nothing, no workflow rule matches a tag push', 'Only build', 'The schedule'], 1, 'First match, or none.', 'Add a rule for $CI_COMMIT_TAG.')
K.quiz('x', 'Why does the artifacts name include $CI_COMMIT_SHORT_SHA?', ['It is required', 'Downloaded archives carry the commit, so builds from different pipelines are not confused', 'For caching', 'For rules'], 1, 'Traceability.', 'The file name tells you exactly which commit it came from.')

K.calc('e', 'The sample pipeline on a push to main. How many jobs run?', '4', 'nightly-regression only on schedules.',
       ['lint, unit-tests, build, smoke-tests.', 'nightly-regression has a schedule rule.', eq('4 jobs')], check=4)
K.calc('e', 'The same file in a scheduled pipeline. How many jobs?', '5', 'Add the nightly job.',
       ['The four normal jobs have no rules, so they run.', 'nightly-regression matches schedule.', eq('5 jobs')], check=5)
K.calc('m', 'Stage times: lint 1, test 2, build 1, qa 2 minutes (in stage mode). Total?', '6', 'Add the stages.',
       ['Each stage waits for the previous one.', '1 + 2 + 1 + 2.', eq('6 minutes')], check=6)
K.calc('m', 'A push to a branch with an open MR, using the sample workflow rules. How many pipelines?', '1', 'workflow rules.',
       ['The branch rule is skipped because CI_OPEN_MERGE_REQUESTS is set.', 'The MR pipeline runs.', eq('1 pipeline')], check=1)
K.calc('h', 'An e2e suite takes 24 minutes. With parallel: 4 and an even split, how long does the e2e stage take?', '6', 'Divide.',
       ['4 jobs run at the same time.', '24 / 4.', eq('6 minutes')], check=6)
K.calc('h', 'Cron 30 2 * * 1-5 in time zone UTC. How many scheduled pipelines in a 31 day month that starts on a Monday?', '23', 'Count weekdays.',
       ['4 full weeks: 20 weekdays.', 'Days 29, 30, 31 are Monday, Tuesday, Wednesday.', eq('20 + 3 = 23')], check=23)

K.must('From scratch', 'Blank project without README, push the repo with .gitlab-ci.yml, watch Build, Pipelines, check the Tests tab and job artifacts, break and fix in a merge request, then Pipelines must succeed and protected main.')
K.must('The sample file', 'workflow rules (MR, skip branch with open MR, branches), stages lint, test, build, qa, image python:3.13-slim, cache key files on requirements.txt, junit reports, build artifact with name and expire_in, smoke-tests with needs artifacts, nightly job on schedule.')
K.must('Tools', 'Pipeline editor (Validate, Visualize), Tests tab, job artifacts Download and Browse, Build, Pipeline schedules.')
K.must('Dev versus QA changes', 'Dev: needs, interruptible, cache, extends, protected variables. QA: test the artifact, parallel suites, JUnit reports, schedules and web runs, longer expiry for releases.')
K.must('Common errors', 'No pipeline (YAML or workflow rules), stuck job (runner tags), duplicate pipelines (no workflow rules), missing artifact (needs), cache path outside the project.')

T = K.topic(
    slug='gitlab-scratch', topic='gitlab-scratch', step=(8, 'GitLab CI/CD', 'gitlab-ci', 'Write GitLab pipelines from the first line: stages, rules, needs and runners, then the same Dev and QA pipeline built from scratch on GitLab, then artifacts, reports and how to pull a build with the API and glab.', 'Intermediate'),
    title='GitLab CI/CD from scratch: a green pipeline on every commit', short='GitLab from scratch', badge='8.2', minutes=65, added='2026-11-02',
    lead='Baby steps from an empty GitLab project to a pipeline that lints, tests, builds, smoke tests and keeps the package on every commit, the file explained line by line, what developers and testers change, and how it compares with GitHub Actions.',
    desc='step by step setup on GitLab.com with the calc-app project, the .gitlab-ci.yml line by line, the pipeline editor, Tests tab and job artifacts, merge request pipelines that fail and recover, Pipelines must succeed and protected branches, pipeline schedules for nightly regression, Dev and QA change tables, common errors and a GitHub to GitLab comparison.',
    summary='A complete GitLab CI/CD setup from an empty project, line by line, with Dev and QA changes and a GitHub comparison.',
    keywords=['gitlab ci setup', '.gitlab-ci.yml', 'pipeline editor', 'merge request pipeline', 'pipelines must succeed', 'pipeline schedule', 'junit report', 'github vs gitlab'],
    recap='<p>Push one .gitlab-ci.yml, validate it in the editor, build once and test the artifact, show JUnit results in merge requests, require green pipelines, and schedule the long suites.</p>')
