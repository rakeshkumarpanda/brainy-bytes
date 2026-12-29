# Chapter 6.1: CI/CD foundations. Continuous integration, continuous delivery and deployment, pipelines, stages,
# jobs and steps, runners, YAML basics, artifacts versus cache, variables and secrets, environments, build once and
# promote, Dev and QA responsibilities, and three real incidents. Sources: GitHub Actions docs (understanding GitHub
# Actions, store and share data, dependency caching, secure use reference), GitLab CI/CD docs (quick start, jobs,
# job artifacts, caching, runners), the US SEC order on Knight Capital (2013), Codecov security update (April 2021),
# GitHub advisory and CVE-2025-30066 for tj-actions/changed-files (March 2025), YAML 1.1 and 1.2 type rules.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa

K = Kit()

K.lesson('why', 'What CI and CD mean, and why teams need them', f'''
<h3>The restaurant that tastes only in the evening</h3>
<p>In the kitchen of a restaurant eight people cook. One of them makes the sauces, another the vegetables, a third the meat. In the first restaurant they all work on their own the whole day, and in the evening, shortly before the guests arrive, everything is put on the plates together for the first time. The sauce is too salty for the meat. The vegetables have been cut too large for the plates. Now everybody looks for the mistake at the same time, and the guests are already sitting there.</p>
<p>In the second restaurant everyone brings a spoonful to the counter as soon as something is finished, and there a person tastes how it goes with the rest. That happens thirty times a day and takes a minute each time. If something is wrong, only one thing has changed since the last tasting, and it is clear who has to correct what.</p>
<p>The second way is continuous integration, CI for short. Integration means putting the parts together, and continuous means all the time and not only at the end. In software every developer brings small changes into the common branch often, and a server builds the program each time and tests it. The point is not the server. The point is the short time between a mistake and the moment at which it is noticed.</p>
{flow(('Commit and push', 'a developer pushes a branch or opens a pull request'),
      ('Pipeline starts', 'the CI server reads the YAML file in the repository'),
      ('Build and test', 'lint, unit tests, build a package (the artifact)'),
      ('Deploy to test', 'QA and automated tests check the same artifact'),
      ('Release', 'a person approves (delivery) or it goes out by itself (deployment)'))}
<p>This row of steps is called a pipeline. Something goes in at the front, passes one station after another, and only what gets through every station comes out at the back.</p>
<h3>Two words that are nearly the same</h3>
<p>CD can stand for two things, and in conversations this regularly leads to misunderstandings.</p>
<p>Continuous delivery means: after every change there is a finished parcel that could go out. A person decides when. Think of the restaurant with the plate on the counter under the warming lamp. The waiter picks it up when the table is ready.</p>
<p>Continuous deployment goes one step further. If all stations are green, the change goes to the users at once, without anybody pressing a button. The plate travels to the table on its own.</p>
<p>The second is not better than the first. It requires that you trust your tests so much that nobody needs to look at it any more. For a website with good tests this can be right. For the control of an elevator it will not be.</p>
{scene('Knight Capital, 1 August 2012', '<p>Knight Capital deployed new trading code by hand to eight servers. According to the US Securities and Exchange Commission, a technician did not copy the new code to one of the eight. That server still had old, unused code, and a reused flag in the new orders switched the old code on. In about 45 minutes it sent millions of unintended orders, and the firm lost about 460 million US dollars. The SEC order points to the lack of written deployment procedures and of a second person checking. An automated pipeline that deploys the same package to every server, and verifies the result, is the standard defence.</p>')}
<p>The interesting thing about this story is how small the mistake was. Seven of eight servers were right. The person had not done anything wildly wrong. They had done a boring task by hand, and with a boring task done by hand one in eight is forgotten at some point. A pipeline is good at precisely this. It does the same thing eight times and is not bored by the seventh.</p>
{table(['Term', 'GitHub Actions', 'GitLab CI/CD'], [
    ['the config file', '<code>.github/workflows/*.yml</code> (many files allowed)', '<code>.gitlab-ci.yml</code> at the root (one file, can include others)'],
    ['one run', 'workflow run', 'pipeline'],
    ['a unit of work on one machine', 'job', 'job'],
    ['the commands inside a job', 'steps (run or uses)', 'script lines'],
    ['the machine', 'runner (GitHub hosted or self hosted)', 'runner (instance runners on GitLab.com or your own)'],
    ['grouping', 'needs between jobs', 'stages, plus needs to skip waiting']])}
<p>This course shows two platforms, GitHub Actions and GitLab CI/CD. The table is a dictionary between the two. You only have to learn the thoughts once. Afterwards the other platform is like a second language of the same family.</p>
<h3>A second example: the crossword club and the misprint</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Elin and Aksel in Ålesund publish a crossword every week for a small newspaper. The puzzle is a text file from which a program makes the printed page. For two years they made the page on Thursday evening, looked at it, and sent it off. Three times something was wrong: a word with a letter too few, a number twice, a question without an answer. Each time they noticed it on Thursday at half past nine, with the deadline at ten.</p>
<p>They then wrote three small checks. Does every word fit its number of squares? Does every number occur exactly once? Is there an answer to every question? These checks now run every time one of them pushes a change, also on Monday, when the puzzle has only four words.</p>
<p>They do not make fewer mistakes than before. But they learn of them on Monday, two minutes after they were made, when they still remember what they were just doing. Thursday evening has become quiet. That is the whole benefit of CI in one sentence: the same mistakes, but earlier and one at a time.</p>
''', kw=['continuous integration', 'continuous delivery', 'continuous deployment', 'CI/CD', 'pipeline', 'Knight Capital', 'automation', 'workflow run'])

K.lesson('anatomy', 'Inside a pipeline: jobs, stages, runners and YAML', f'''
<h3>A relay in which every runner begins with empty hands</h3>
<p>In a relay race one runner hands over a baton to the next. If the baton is not handed over, the next runner has nothing, no matter how well the first one ran.</p>
<p>A pipeline consists of jobs. Each job is a piece of work such as &ldquo;test&rdquo; or &ldquo;build&rdquo;. The machine on which it runs is called a runner, and for each job there is a fresh one. When the job is finished, the machine is cleared away. That is a good thing, for nothing left over from yesterday can influence today&rsquo;s result. But it also means that the next job begins with empty hands. If it is to get something, this has to be handed over deliberately. How this is done stands in the next lesson.</p>
{viz('pipeline')}
<p>There is a lot to set in this animation, so take it step by step. Leave the sample project selected and play it. <code>lint</code> runs first, a quick check whether the code can be read at all. Then <code>unit-tests</code>, then <code>build</code>, then <code>smoke-tests</code>. Each one waits for the previous one.</p>
<p>Now choose <code>unit-tests</code> under Make this job fail, and play it again. It turns red, and the two after it are skipped. This is not a loss. Why should one pack a parcel whose content is broken? Look at the notes below as well. The report of the tests is uploaded all the same, because this step has been told to run in any case. A report is needed most when something has gone wrong.</p>
<p>At last choose the pipeline Why needs makes pipelines faster. It has two halves that have nothing to do with each other, a website and its handbook. Building the handbook takes six time units. Switch between the two ways of waiting. If each job waits for the whole previous stage, the website is standing around until the handbook is finished. If each one waits only for what it really needs, the website has long been delivered while the handbook is still being built.</p>
<p>The length of a pipeline is therefore not the sum of all jobs. It is the longest chain of jobs that wait for one another.</p>
<h3>The language of the instructions</h3>
<p>Both platforms expect their instructions in a file in the format YAML. It is made to be read by people. It has few signs, and what belongs together is shown by the indentation, as in a shopping list on which milk and butter stand a little further to the right under &ldquo;fridge&rdquo;.</p>
{viz('yamlview')}
<p>In the animation you see on the one side the text and on the other what the machine makes of it. Break it on purpose. Take two spaces away from the line <code>run</code>. Something that belonged to a step suddenly belongs to nothing, and there is an error. Then try a tab, and after that a colon without a space behind it. The last one is treacherous, because it gives no error in some places. It is simply read as an ordinary piece of text.</p>
{note('YAML guesses types. python-version: 3.10 is read as the number 3.1, and the job installs the wrong Python. Always quote versions: python-version: "3.10". Old YAML 1.1 parsers also read a bare no or off as false.', 'warn')}
<p>This trap has cost many people an afternoon. Python 3.10 becomes 3.1, because for a number the zero at the end means nothing. The rule is short: everything that is a version goes in quotation marks.</p>
{table(['YAML', 'Means'], [
    ['<code>image: python:3.13-slim</code>', 'a key with a string value'],
    ['<code>branches: [main, dev]</code>', 'a list written on one line'],
    ['<code>steps:</code> then lines starting with <code>- </code>', 'a list written as lines'],
    ['<code>run: |</code>', 'a block of text: every following indented line is kept, newlines included'],
    ['<code># note</code>', 'a comment']])}
''', kw=['job', 'stage', 'runner', 'needs', 'DAG', 'YAML', 'indentation', 'list', 'map', 'quote versions', 'block scalar'])

K.lesson('data', 'Artifacts, cache, variables and secrets', f'''
<h3>The baton and the cupboard in the changing room</h3>
<p>There are two ways of getting something from one runner to another, and they are confused more often than anything else in this subject.</p>
<p>The artifact is the baton. One job makes something that the next one needs, for example the finished package. It is handed over. If it is missing, the race is over.</p>
<p>The cache is the cupboard in the changing room. In it lie water bottles, so that nobody has to go to the shop each time. If the cupboard is empty, somebody goes to the shop, and it takes a little longer. Nothing else changes.</p>
{table(['', 'Artifact', 'Cache'], [
    ['What for', 'results you need later: a build package, test reports, coverage', 'things you can rebuild but would rather not: downloaded dependencies'],
    ['Who uses it', 'later jobs in the same run, people, other pipelines', 'later runs of the same or another job'],
    ['If it is missing', 'the pipeline is wrong', 'the job is only slower'],
    ['GitHub Actions', 'actions/upload-artifact and download-artifact, kept 90 days by default', 'actions/cache or the cache option of setup actions, 10 GB per repository'],
    ['GitLab CI/CD', 'artifacts: paths and expire_in (30 days on GitLab.com by default)', 'cache: key and paths']])}
<p>From the third row you get a good test question. Ask yourself: what happens if it is not there? If the answer is &ldquo;then it only takes longer&rdquo;, it belongs in the cache. If the answer is &ldquo;then it does not work&rdquo; or &ldquo;then we do not know what was tested&rdquo;, it is an artifact. Whoever puts the finished package into a cache will one day deliver one from last week without noticing.</p>
<h3>How long things are kept</h3>
<p>Neither of the two is made for eternity. A cache that nobody has used for some days is cleared away, and that does not matter, because it can be filled again. An artifact has a date on which it is deleted, and here it is worth thinking for a moment. For a test report two weeks are usually enough. For the package that you have delivered to customers they are not. If somebody reports an error in half a year, you would like to have exactly this file in your hands. Such packages therefore belong in a place that is made for keeping, for example a release page or a package store, and not only among the artifacts of a run.</p>
<h3>What does not belong in the file</h3>
<p>The instruction file lies in the repository, and everyone who can read the repository can read it. So passwords and keys do not belong in it. For these both platforms have a safe place in the settings. In the file stands only the name, for example <code>secrets.DEPLOY_KEY</code>, and the machine puts in the value when it runs.</p>
{fxs(
    fx('Variables', 'GitHub: <code>env:</code> and <code>vars.NAME</code>. GitLab: <code>variables:</code> and project CI/CD variables', 'Plain settings such as a test URL. Visible in logs if printed.'),
    fx('Secrets', 'GitHub: <code>${{ secrets.NAME }}</code>. GitLab: masked and protected CI/CD variables', 'Stored encrypted and hidden in logs. Never write a secret into the YAML file.', key=True),
    fx('Least privilege', 'GitHub: <code>permissions: contents: read</code>. GitLab: protected variables only on protected branches', 'Give each job only the access it needs.', key=True),
    fx('Pin third party actions', '<code>uses: owner/action@&lt;full commit SHA&gt;</code>', 'A tag such as @v4 can be moved to new code. A full commit id cannot.', key=True))}
<p>The third card deserves to be taken seriously from the first day. Give each job only what it needs. If a job only runs tests, it has to read the code, and that is all. If something goes wrong in it, the damage is small, because it had no key to anything.</p>
<p>The fourth card needs a story, and there are even two of them.</p>
{scene('Codecov, 2021', '<p>Codecov offered a Bash script that thousands of CI pipelines downloaded and ran on every build to upload coverage. In January 2021 an attacker changed that script on Codecov\'s server so that it also sent the environment variables of each CI job, which often held tokens and keys, to the attacker. It went unnoticed until April 2021, when a customer compared the script with its published checksum. Lessons: check downloaded scripts against a checksum, give CI jobs as few secrets as possible, and rotate credentials after such a leak.</p>')}
{scene('tj-actions/changed-files, March 2025', '<p>An attacker gained access to the popular GitHub Action tj-actions/changed-files and moved its version tags to a malicious commit that printed the CI runner\'s secrets into the job log (CVE-2025-30066). Public repositories with public logs exposed their secrets. Workflows that pinned the action to a full commit SHA kept running the old, safe code. GitHub\'s own security guidance recommends pinning third party actions to a full length commit SHA.</p>')}
<p>Both have the same pattern. A pipeline fetched something from outside and ran it without looking. What had been harmless yesterday was no longer so today, and nobody had changed anything in their own repository. A tag like <code>@v4</code> is, as you know from chapter 3.2, only a name, and names can be moved. A complete commit id cannot be moved, and since chapter 5.1 you know why.</p>
<p>Because the long ids are unpleasant to read, there has been an additional way on GitHub since October 2026. You keep the readable names in your file, and in a second file, <code>.github/workflows/actions.lock</code>, a tool writes down which commit is meant by each of them. The machine then runs precisely this one, even if somebody moves the name. It is the same thought as with the submodules in chapter 4.3: the exact version is recorded, and a change to it is visible in the history.</p>
<h3>A second example: the tests that suddenly became slow</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Karin Sjöberg works at a small publishing house in Umeå on the program that turns manuscripts into e-books. The pipeline takes eleven minutes, and nine of them are spent downloading the same forty packages each time. She reads that a cache helps and sets one up. The pipeline now takes three minutes.</p>
<p>After two weeks a colleague updates one of the packages, because an error in it has been repaired. Locally everything works. In the pipeline the error is still there. Karin searches for an hour and finds the reason in the key of the cache. She had called it simply <code>packages</code>. The cupboard was full, so nobody went shopping, and the old bottle was still standing in it.</p>
<p>She changes the key. It now contains the fingerprint of the file in which all the packages and versions are listed. If this file changes, the fingerprint changes, the machine finds no cupboard with this label and gets everything fresh. If it stays the same, the old cupboard fits. You know this principle from step 5: a name that follows from the content cannot be out of date.</p>
<p>The second thing she learned was a test for calm nights. Once a week a run starts entirely without a cache. If it fails while the others are green, something in the cupboard is no longer what it should be.</p>
''', kw=['artifact', 'cache', 'variables', 'secrets', 'masked variable', 'protected variable', 'permissions', 'least privilege', 'pin SHA', 'Codecov', 'tj-actions', 'supply chain'])

K.lesson('roles', 'Dev and QA in a pipeline, and build once, promote many', f'''
<h3>The baker and the inspector</h3>
<p>In a large bakery two people look at the same loaf with different questions. The baker wants to know right now whether the dough is a success, because the next batch goes into the oven in ten minutes. The inspector wants to know whether exactly this batch may be sold, and she writes it down, because in three weeks somebody might ask.</p>
<p>Neither can replace the other. If the inspector were to examine every piece of dough thoroughly, nothing would ever be baked. If the baker alone decided, nobody could prove anything in three weeks.</p>
{devqa('<ul><li>Fast feedback on every push: lint and unit tests in a few minutes.</li><li>Builds the artifact once and tags it with the commit id.</li><li>Uses cache to keep the pipeline fast.</li><li>Fixes a red pipeline before starting new work.</li><li>Deploys automatically to a dev environment.</li></ul>',
       '<ul><li>Tests the artifact the pipeline built, never a fresh build from a laptop.</li><li>Runs slower suites: API, end to end, regression, often on a schedule or before release.</li><li>Keeps test reports as artifacts so failures can be shown later.</li><li>Owns the quality gate: which checks must pass before production.</li><li>Tracks flaky tests instead of pressing retry until green.</li></ul>')}
<p>A pipeline serves both, and so it usually has a fast part and a thorough part. The fast one runs with every push and answers within a few minutes. The thorough one runs at night or before a delivery and may take an hour.</p>
<h3>The same loaf, not a similar one</h3>
<p>The inspector examines a loaf. After that a different loaf is delivered, baked according to the same recipe. Is that all right? With bread one would say yes. With software the answer is no, and the reason is worth understanding.</p>
<p>A program is made out of your code and of many ingredients from others. If you build it again two hours later, one of these ingredients may have appeared in a new version. The recipe is the same, the result is not. What the testers released is then not what the users get.</p>
{flow(('Build once', 'one job builds calc-app.zip from commit 7c9e1d0'),
      ('Dev environment', 'deployed automatically, developers check it'),
      ('QA environment', 'the same zip, QA runs regression and end to end tests'),
      ('Staging', 'the same zip with production like settings'),
      ('Production', 'the same zip after approval'))}
<p>So you build once. The package gets the id of the commit as its name, and from then on this one package travels from station to station. What changes is only the surroundings: other addresses, other passwords, other settings. The package itself remains the same down to the last byte.</p>
{note('If each environment rebuilds from source, QA tested a different file from the one users get. Build once, store it as an artifact or in a package registry, and promote that same file.', 'exam')}
<h3>A second example: the ticket machine in Graz</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small company in Graz makes the software for parking ticket machines. For a new version Philipp and his colleague Sanja test for two days on a machine in the workshop, and everything is good. On Monday a technician installs it at eleven car parks. At all eleven the receipt is printed without the date.</p>
<p>On the machine in the workshop the date is there. They compare the version numbers. The same. They compare the code. The same. Only on Tuesday afternoon does Sanja have the idea of comparing the files themselves with <code>sha256sum</code>. Two different fingerprints.</p>
<p>It turned out that a script built the program anew for the delivery. Between Thursday and Monday a new version of the library for printing had appeared, and it expected the date in a different form. Nobody had changed anything, and yet something was different.</p>
<p>They altered two things. The versions of all libraries are now fixed. And the technician no longer gets &ldquo;version 4.2&rdquo; but the file that had been tested, with its fingerprint on the delivery note. Before installing, the machine calculates it and compares. If it does not match, it refuses. It costs three seconds for each machine.</p>
{ladder(
    '<p>CI is a robot that builds and tests every change you push. CD makes sure every good change is ready to ship. Dev uses the pipeline for quick answers, QA uses it to prove a build is ready.</p>',
    '<p>A pipeline is a graph of jobs on fresh runners, written in YAML. Artifacts pass results on, caches speed up dependency downloads, secrets live outside the YAML. Build once and promote the same artifact.</p>',
    '<p>Pipeline time is the longest path through the job graph, so needs and parallel jobs shorten it. Every third party step runs with your secrets, so pin by SHA, restrict permissions and treat CI as production.</p>',
    '<p>DORA research measures delivery with lead time, deployment frequency, change failure rate and time to restore. SLSA defines levels of build integrity, from documented builds to hosted, isolated builds with signed provenance.</p>')}
<h3>A wrong belief: we have a pipeline, so we do CI</h3>
<p>A pipeline is a tool, and CI is a habit. If a team has the finest pipeline and each person works on their own branch for three weeks, then the parts are put together once every three weeks, however green the lights may be. The tasting then takes place in the evening shortly before the guests come. The other way round, a team that merges every day and has five simple tests is much closer to the idea. If you have to decide what to begin with, begin with the small steps.</p>
<h3>What you should take with you</h3>
<ul><li>CI means putting small changes together often and testing them automatically. The gain is the short time until a mistake is noticed.</li><li>With delivery a person presses the button, with deployment nobody does.</li><li>Every job begins on an empty machine. An artifact is handed over deliberately, a cache only saves time.</li><li>Secrets never stand in the file, and foreign building blocks are pinned to an exact commit.</li><li>Build once, and take the same package through all stations.</li></ul>
<p>Something for today: write down the steps that you carry out by hand before you hand in something, for example a report, a programme or a website. Mark those in which you do exactly the same every time. These marked lines are your first pipeline, and in the next step you will learn how to write it down for a machine.</p>
''', kw=['Dev view', 'QA view', 'quality gate', 'flaky tests', 'environments', 'staging', 'build once', 'promote', 'regression', 'DORA', 'SLSA'])

K.quiz('e', 'What does continuous integration mean?', ['Deploying every hour', 'Merging small changes often, with every push built and tested automatically', 'Writing integration tests only', 'Using one branch'], 1, 'Merge often, test always.', 'Problems show up within minutes.')
K.quiz('e', 'Where does GitHub Actions look for workflow files?', ['.gitlab-ci.yml', '.github/workflows/', 'ci/', '.git/hooks'], 1, 'A folder.', 'Any .yml or .yaml file in that folder.')
K.quiz('e', 'What is a runner?', ['A test framework', 'The machine that runs the jobs', 'A Git command', 'A YAML key'], 1, 'Does the work.', 'Hosted by the platform or by you.')
K.quiz('m', 'Continuous delivery versus continuous deployment: the difference is', ['None', 'Deployment releases to production automatically, delivery waits for a person', 'Delivery has no tests', 'Deployment is only for mobile apps'], 1, 'Human button.', 'Both keep every change releasable.')
K.quiz('m', 'You want downloaded pip packages reused between runs. Artifact or cache?', ['Artifact', 'Cache', 'Secret', 'Variable'], 1, 'Rebuildable.', 'A missing cache only costs time.')
K.quiz('m', 'You want QA to test the exact zip that the build job made. Artifact or cache?', ['Artifact', 'Cache', 'Both', 'Neither'], 0, 'Results.', 'Artifacts are the outputs of a run.')
K.quiz('m', 'python-version: 3.10 in YAML installs Python 3.1. Why?', ['A bug in Python', 'YAML reads 3.10 as the number 3.1, so quote it', 'Version 3.10 does not exist', 'The runner is old'], 1, 'Numbers.', 'Write "3.10".')
K.quiz('h', 'Why pin a third party action to a full commit SHA?', ['It is faster', 'Tags can be moved to malicious code, a commit id cannot', 'GitHub requires it', 'It saves cache space'], 1, 'tj-actions.', 'March 2025 showed moved tags leaking secrets.')
K.quiz('h', 'What caused the Knight Capital loss in 2012, according to the SEC?', ['A hacker', 'New code was not deployed to one of eight servers by a manual process, and old code was triggered', 'A database crash', 'A slow network'], 1, 'Manual deploy.', 'Automated, verified deployment is the fix.')
K.quiz('x', 'Why build once and promote the same artifact?', ['To save disk', 'So that the file tested by QA is exactly the file released', 'Because rebuilds are forbidden', 'To skip tests'], 1, 'Same bytes.', 'Rebuilds can pick up different dependencies or code.')

K.calc('e', 'Jobs in a chain: lint 1 min, tests 2 min, build 1 min, smoke 2 min. Total pipeline time?', '6', 'A chain adds up.',
       ['Each job waits for the one before.', '1 + 2 + 1 + 2.', eq('6 minutes')], check=6)
K.calc('e', 'Two independent jobs of 3 and 5 minutes run in parallel. How long does the pipeline take?', '5', 'The longest one.',
       ['They start together.', 'The pipeline ends when the slower one ends.', eq('max(3, 5) = 5 minutes')], check=5)
K.calc('m', 'Stage mode: stage 1 has jobs of 1 and 6 minutes, stage 2 has a 2 minute job that only needs the 1 minute job. Total?', '8', 'Stages wait for everything.',
       ['Stage 1 ends when its slowest job ends: 6.', 'Stage 2 starts at 6.', eq('6 + 2 = 8 minutes')], check=8)
K.calc('m', 'Same jobs but with needs: the 2 minute job needs only the 1 minute job. Total?', '6', 'Longest path.',
       ['The 2 minute job starts at minute 1 and ends at 3.', 'The 6 minute job ends at 6.', eq('max(3, 6) = 6 minutes')], check=6)
K.calc('h', 'A team pushes 40 times a day. Each pipeline takes 12 minutes on 1 runner, and pipelines queue. How many runner hours a day?', '8', 'Minutes to hours.',
       ['40 × 12 = 480 minutes.', '480 / 60.', eq('8 runner hours')], check=8)
K.calc('h', 'Caching cuts dependency install from 3 minutes to 0.5 in a 12 minute pipeline. With 40 runs a day, how many minutes are saved per day?', '100', 'Saving per run times runs.',
       ['Saving per run: 3 - 0.5 = 2.5 minutes.', '40 runs a day.', eq('2.5 × 40 = 100 minutes')], check=100)

K.must('CI and CD', 'CI: merge small changes often, every push built and tested. Continuous delivery: always releasable, a person releases. Continuous deployment: a green pipeline releases by itself.')
K.must('Pipeline parts', 'Pipeline or workflow run, jobs on fresh runners, steps or script lines. Stages wait for the whole previous stage, needs wait only for named jobs. Time = longest path.')
K.must('YAML', 'Spaces not tabs, key: value, - list items, run: | for blocks. Quote versions ("3.10").')
K.must('Artifacts versus cache', 'Artifacts are results to keep and pass on (build packages, reports). Cache is a speed up for dependencies, safe to lose.')
K.must('Secure and promote', 'Secrets outside YAML, least permissions, pin third party actions by SHA (tj-actions 2025, Codecov 2021). Build once, promote the same artifact through dev, QA, staging and production (Knight Capital 2012).')

T = K.topic(
    slug='cicd-basics', topic='cicd-basics', step=(6, 'CI/CD foundations', 'cicd-basics', 'What continuous integration and delivery mean, how pipelines, jobs, runners and YAML fit together, artifacts versus cache, secrets, and how Dev and QA use the same pipeline differently.', 'Intermediate'),
    title='CI/CD foundations: pipelines, runners, artifacts and roles', short='CI/CD basics', badge='6.1', minutes=55, added='2026-11-02',
    lead='Before writing a single workflow file, understand what a pipeline is, why jobs need artifacts to share files, how YAML trips people up, how secrets leak, and what developers and testers each want from CI.',
    desc='continuous integration, delivery and deployment, workflow runs and pipelines, jobs, steps, stages, needs and runners, YAML syntax and type traps, artifacts versus cache, variables and secrets, permissions and SHA pinning, environments, build once and promote, Dev and QA views, and the Knight Capital, Codecov and tj-actions incidents.',
    summary='CI, CD and pipelines, jobs, stages, needs and runners, YAML, artifacts versus cache, secrets, Dev and QA roles.',
    keywords=['continuous integration', 'continuous delivery', 'pipeline', 'runner', 'yaml', 'artifact', 'cache', 'secrets'],
    recap='<p>A pipeline is a graph of jobs on fresh runners described in YAML. Artifacts carry results, caches carry speed, secrets stay out of the file, and the same build moves from Dev to QA to production.</p>')
