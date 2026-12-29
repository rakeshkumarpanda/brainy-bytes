# Chapter 7.3: artifacts and caching on GitHub Actions. upload-artifact and download-artifact inputs and outputs,
# immutability and overwrite, retention, hidden files, permissions loss, archive false, pulling artifacts in the same
# run, from another run, from another repository, with the web page, gh run download and the REST API, actions/cache
# keys, restore-keys, scope and limits, setup-python cache, cache poisoning. Sources: actions/upload-artifact,
# actions/download-artifact and actions/cache READMEs, GitHub docs: store and share data, downloading workflow
# artifacts, dependency caching, REST API for artifacts, limits. Checked on 2026-11-02.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa, changes

K = Kit()

K.lesson('upload', 'Publishing artifacts: upload-artifact', f'''
<h3>The left luggage office at the station</h3>
<p>You arrive in a city at ten in the morning, and your hotel room will be ready at three. So you hand in your suitcase at the station. You get a ticket with a number, and on it stands until when they will keep it. In the afternoon you come back, or you give the ticket to a friend who picks it up for you. If you come too late, the suitcase is gone.</p>
<p>An artifact at GitHub is this suitcase. The machine on which your job runs is cleared away as soon as the job ends, with everything on it. What you want to keep has to be handed in before. You give it a name, and that is the ticket. You say how long it should be kept. And afterwards others can pick it up: another job, a colleague, a different workflow, you yourself on your laptop.</p>
{file('upload-examples.yml', """- name: Publish the build
  id: up
  uses: actions/upload-artifact@v7
  with:
    name: calc-app
    path: |
      dist/calc-app.zip
      !dist/**/*.tmp
    if-no-files-found: error
    retention-days: 30
- run: echo "Artifact ${{ steps.up.outputs.artifact-id }} at ${{ steps.up.outputs.artifact-url }}"
""", {5: 'The name later downloads use. It must be unique within the run.', 6: 'One or more paths, wildcards allowed. A line starting with ! excludes files.', 9: 'error, warn (the default) or ignore when nothing matches.', 10: 'Days to keep it, from 1 up to the repository or organisation limit (90 by default). Without it the repository setting applies, 90 days by default.', 11: 'Outputs: artifact-id for the REST API, artifact-url for people, artifact-digest (SHA-256) to check the content.'})}
<p>Five of these lines are worth a thought each. <code>name</code> is what you ask for later, so choose something that you would still understand in a month. <code>path</code> says what goes in, and with <code>!</code> you take something out again, as in <code>.gitignore</code>. <code>if-no-files-found: error</code> is the insurance against an empty suitcase. <code>retention-days</code> is the date on the ticket. And the last line shows that the step returns something: a number, an address and a fingerprint of the content, with which one can check later whether it is still the same.</p>
<p>One more thing about the order. The upload happens while the job is running, as one of its steps. If an earlier step fails, the upload is skipped like all others, unless it says <code>if: always()</code>. For the parcel this is right, for nobody wants a half finished one. For a report it would be wrong, because the report about the failure is exactly what you want to read. So decide for every upload separately whether it is a product or a piece of evidence.</p>
{table(['Fact', 'Detail'], [
    ['Immutable', 'Since version 4 an artifact cannot be changed after upload. Uploading the same name twice in one run fails, unless you set overwrite: true, which deletes the old one and gives a new id.'],
    ['Zipped', 'By default the files are zipped. archive: false uploads one file as it is.'],
    ['Hidden files', 'Files and folders starting with a dot are skipped unless include-hidden-files: true, so .env files are not leaked by accident.'],
    ['Permissions', 'Zipped artifacts lose file permissions: files become 644, so an executable bit is lost. Put a tar file inside if you need it.'],
    ['Limits', 'At most 500 artifacts per job. Storage counts against the account quota.']])}
<p>The first row of the table surprises people who come from older instructions. An artifact can no longer be changed once it has been handed in. That is intended. If a tester says &ldquo;I tested calc-app from run 812&rdquo;, everyone should be sure that it is still the same today. A suitcase into which somebody could secretly put something would be worthless as evidence.</p>
<p>The third row protects you from an accident. Files with a dot at the front are left out, because among them there is often <code>.env</code> with passwords. If you really need such a file, you have to say so explicitly.</p>
{viz('artlife', plat='gha')}
<p>With the two sliders in the animation you set how long the artifact is to be kept, and on which day somebody wants to fetch it. At the start nothing has been set, which is shown as 0, and the platform&rsquo;s own rule applies: with GitHub 90 days, so on day 40 it is still there. Switch over to GitLab. There it is 30 days by default, and on day 40 the shelf is empty. After that set 14 days and move the second slider to 13, 14 and 15. In this way you see the border on which many people have stood in vain.</p>
{note('A matrix job that uploads with a fixed name fails from the second combination on, because names must be unique. Add the matrix values: name: report-${{ matrix.os }}-${{ matrix.python }}.', 'warn')}
''', kw=['upload-artifact', 'artifact name', 'retention-days', 'if-no-files-found', 'immutable', 'overwrite', 'archive false', 'include-hidden-files', 'artifact-id', 'artifact-url', 'artifact-digest', '500 artifacts'])

K.lesson('pull', 'Pulling artifacts: five ways', f'''
<h3>Five people want the same suitcase</h3>
<p>The traveller fetches it personally. The friend comes with the ticket. The hotel sends a messenger. A taxi driver phones and asks whether it is there. And the station&rsquo;s own staff take it to a different platform. All want the same suitcase, but they come from different places, and so there are different counters.</p>
<p>With artifacts it is the same. Do not first ask which command there is. First ask who needs the file and where this person or this machine is standing.</p>
{table(['Who', 'From where', 'How'], [
    ['A later job', 'the same run', '<code>actions/download-artifact</code> with <code>name</code>, plus <code>needs</code> on the uploading job'],
    ['A job in another workflow', 'another run, same repository', 'download-artifact with <code>github-token</code>, <code>run-id</code> (and <code>repository</code>), or <code>gh run download</code>'],
    ['A person', 'any run', 'the Artifacts section at the bottom of the run summary page'],
    ['A person or script with a terminal', 'any run', '<code>gh run download &lt;run-id&gt; -n calc-app -D dir</code>'],
    ['Any tool', 'any run', 'the REST API: list, then download the zip']])}
{file('download-examples.yml', """# 1. Same run: one artifact into a folder
- uses: actions/download-artifact@v8
  with:
    name: calc-app
    path: dist
# 2. Same run: every report of a matrix, into one folder
- uses: actions/download-artifact@v8
  with:
    pattern: report-*
    merge-multiple: true
    path: reports
# 3. Another run or repository: needs a token with actions read access there
- uses: actions/download-artifact@v8
  with:
    name: calc-app
    github-token: ${{ secrets.GH_PAT }}
    repository: OWNER/calc-app
    run-id: 1234567890
""", {4: 'Without path the files land in the working directory.', 9: 'pattern selects several artifacts by name.', 10: 'merge-multiple puts their files in one folder instead of one folder per artifact.', 16: 'By default download-artifact only sees the current run. A token opens other runs.', 18: 'The run id is the number in the run page URL: /actions/runs/1234567890.'})}
<p>The first form is the everyday one: a later job in the same run. It needs no key, because it belongs to the house. But it needs <code>needs</code> on the job, as you know. Otherwise it stands at the counter before the suitcase has been handed in.</p>
<p>The second form fetches several at once. If a matrix has produced six reports, you do not want to write six steps. The pattern <code>report-*</code> collects all of them, and <code>merge-multiple</code> puts the contents into a common folder.</p>
<p>The third form reaches into another run. For that you need an identity card, a token, and the number of the run. The number is in the address line of your browser when you look at the run.</p>
{sh('From a terminal with the GitHub CLI', """gh run list --workflow ci.yml --branch main --status success --limit 1
gh run download 1234567890 -n calc-app -D downloaded
ls downloaded""", """calc-app.zip""")}
<p>For you as a human being with a terminal, this is the quickest way. The first line shows the last green run on main and with it the number. The second fetches the file into a folder. After one minute you have on your computer what the testers had.</p>
{sh('With the REST API (any language, curl shown)', """# list artifacts named calc-app, newest first
curl -H "Authorization: Bearer $TOKEN" \\
  "https://api.github.com/repos/OWNER/calc-app/actions/artifacts?name=calc-app"
# download one by id: GitHub answers with a redirect to a short lived URL, -L follows it
curl -L -H "Authorization: Bearer $TOKEN" -o calc-app.zip \\
  "https://api.github.com/repos/OWNER/calc-app/actions/artifacts/ARTIFACT_ID/zip"
""")}
<p>The last way is the REST API. You use it when a program that knows nothing of GitHub is to fetch the file, for example a tool that manages test plans. It takes two steps: first ask for the list, then fetch the file by its number. The second answer is a redirection to another address that is valid for only a short time. That is why there is <code>-L</code> in the line, which tells <code>curl</code> to follow it. If you forget it, you get an empty file and wonder.</p>
{devqa('<p>Developers mostly use way 1: build uploads, the next job downloads, all inside one run. They also grab an artifact from a failed pull request run to reproduce a bug locally.</p>',
       '<p>QA uses ways 2 to 5: a scheduled regression workflow pulls the last green build with gh run download, testers download builds from the run page, and test management tools use the REST API to attach reports to test cycles.</p>',
       'Who pulls artifacts and how')}
{note('Artifacts are for files of one run, kept for a limited time. For a release that users install, publish it to GitHub Releases or GitHub Packages, which keep it until you delete it.', 'exam')}
<p>There is one more question that people like to forget: who is allowed to fetch it? In a public repository everybody who is signed in to GitHub can download the artifacts of a run. That is practical for open projects, and it is a reason to look carefully at what goes in. A log with a password, a test database with real addresses, a settings file: all of these have already ended up in parcels, simply because somebody wrote <code>path: .</code> and meant the whole folder. Name the files you want one by one. Then you do not have to think about the rest.</p>
<h3>A second example: the error that only the tester saw</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a company in Pardubice that writes software for dentists, Radka tests the new version on Wednesday. When printing a prescription the program closes. She writes to Michal: &ldquo;Crashes when printing.&rdquo; Michal tries it on his computer. It prints. He writes back: &ldquo;Works for me.&rdquo;</p>
<p>Everybody who has ever worked in software knows this conversation, and it usually takes a whole day. This time Radka adds one line: &ldquo;Build from run 2291&rdquo;. Michal types <code>gh run download 2291 -n praxis-app -D test</code> and starts exactly this file. It crashes. In ten minutes he finds the reason. A font was missing in the parcel, and on his computer it was installed anyway.</p>
<p>The number was all that was needed. It took the question &ldquo;Do we have the same thing in front of us?&rdquo; out of the conversation. Since then a form for reporting errors asks for the number of the run in the first line, before the description.</p>
<p>Think about why Michal&rsquo;s first answer was not wrong. In his folder the program did work. He had looked at the source, and Radka had looked at the parcel. Only the parcel reaches the dentist.</p>
''', kw=['download-artifact', 'pull artifact', 'pattern', 'merge-multiple', 'run-id', 'github-token', 'gh run download', 'REST API', 'artifacts zip', 'GitHub Releases', 'GitHub Packages'])

K.lesson('cache', 'Caching dependencies: actions/cache', f'''
<h3>The spice rack</h3>
<p>Every evening you cook. Before you begin, you could walk to the shop and buy salt, pepper, oil and flour, and throw away the rest after the meal. The food would be just as good. It would only take an hour longer. So there is a rack in the kitchen on which these things stand.</p>
<p>But you would not serve what stands on the rack as a meal. And if the rack is empty, you do not go hungry. You go shopping.</p>
<p>This is a cache. A job fetches packages from the internet, and because they are the same tomorrow, it puts them on the rack at the end. The next run looks there first.</p>
{file('cache-example.yml', """- uses: actions/setup-python@v7
  with:
    python-version: '3.13'
    cache: pip
# the same idea written out by hand with actions/cache
- uses: actions/cache@v6
  id: pipcache
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('requirements.txt') }}
    restore-keys: |
      ${{ runner.os }}-pip-
- run: pip install -r requirements.txt
""", {4: 'The easy way: setup-python builds the key from your requirements file for you.', 9: 'The folder to save and restore.', 10: 'The key changes whenever requirements.txt changes, so a new set of packages gets a new cache.', 11: 'If there is no exact match, take the newest cache whose key starts with this prefix, then pip installs only what is new.', 13: 'Still run the install. With a cache it is fast, without one it is correct.'})}
<p>At the top stands the short form. For the common languages the setup action can do it by itself, and a single line is enough. Below it is the same thing written out, so that you can see what happens.</p>
<p>The most important line is the one with <code>key</code>. It is the label on the rack, and it is put together from three parts: the operating system, the word pip, and the fingerprint of <code>requirements.txt</code>. If the file changes, the fingerprint changes, and the old label no longer fits. You have met this idea twice already, with the objects in step 5 and with Karin&rsquo;s packages in step 6.</p>
<p><code>restore-keys</code> is the second choice. If there is no rack with exactly this label, take the newest one that begins in the same way. It contains 38 of the 40 packages, and the remaining two are fetched. And the last line, the installation, always stays. With a full rack it is quickly finished, with an empty one it takes longer, and in both cases the result is right.</p>
{viz('cachekey')}
<p>In the animation you choose which version of the package list you have, on which system, and on which branch, and with three tick boxes you set which caches already exist. At the start everything fits: an exact hit. Now set the version to 3. There is no exact label any more, so the second choice comes into play, and at the end of the run a new cache is saved. Then change to Windows. Nothing fits at all, since Linux packages are of no use there. And then try the third suggestion under the picture, which shows that a branch may look into the rack of main but not the other way round.</p>
<p>This last rule has a reason. If anyone could put something on the rack of main from any branch, then a stranger could put something there that everybody would cook with afterwards.</p>
{table(['Rule', 'Detail'], [
    ['Scope', 'A run can restore caches from its own branch and from the default branch. A pull request can also use its base branch. Branches do not see each other\'s caches.'],
    ['Save', 'A cache is saved at the end of the job only when the key had no exact hit. An existing key is never overwritten.'],
    ['Limits', '10 GB per repository by default. Entries not used for 7 days are removed, and the oldest go first when the limit is reached.'],
    ['Output', 'cache-hit is true only for an exact key match.'],
    ['Security', 'Workflows from low trust triggers such as fork pull requests get read only access to the default branch cache, to prevent cache poisoning.']])}
{note('Never cache secrets or build outputs that must be correct. Caches can be restored from a partial match, so they may hold stale files. If a job must use exactly these files, it needs an artifact, not a cache.', 'warn')}
''', kw=['actions/cache', 'cache key', 'hashFiles', 'restore-keys', 'cache-hit', 'cache scope', 'default branch cache', '10 GB', '7 days', 'setup-python cache', 'cache poisoning'])

K.lesson('choose', 'Artifact, cache, release or package', f'''
<h3>Fridge, freezer, cellar, shop window</h3>
<p>Milk goes into the fridge, bread for next month into the freezer, wine into the cellar, and the cake you want to sell into the shop window. Nobody would say that one of these places is better than the others. Each one fits a certain purpose and a certain length of time.</p>
{table(['Need', 'Use', 'Kept'], [
    ['Pass the build from build to test jobs', 'artifact', 'retention-days, up to 90 by default'],
    ['Keep test reports, screenshots, logs', 'artifact with if: always()', 'shorter retention is fine'],
    ['Speed up installs', 'cache', 'until unused for 7 days or evicted'],
    ['Ship a version to users', 'GitHub Release asset', 'until deleted'],
    ['Share a library with other projects', 'GitHub Packages or PyPI and similar registries', 'until deleted']])}
<p>If you are unsure, answer two questions. How long does it have to exist? A few hours or weeks: artifact. Until the next run: cache. As long as somebody uses it: release or package. And who fetches it? Your own jobs: artifact or cache. People outside: release. Other programs that use it as a building block: package.</p>
{scene('the expired build', '<p>A common support story: a customer reports a bug in last quarter\'s release, and the team wants the exact binary. The pipeline only uploaded it as an artifact with default retention, so after 90 days it is gone, and a rebuild from the tag pulls newer dependencies and behaves differently. The fix teams adopt is to attach release builds to a GitHub Release or a package registry at tag time, and to record the artifact digest so the file can be verified later.</p>')}
<p>The mistake in this story was made on the day of the delivery, and it was noticed a quarter of a year later. This is typical. Nobody misses a file on the day on which it is deleted. So put the decision where it belongs, namely into the workflow that delivers. If a tag is set, the parcel is attached to a release in the same run. Then nobody has to think of it.</p>
<p>Here is a test that helps in daily work. Imagine that the thing is deleted tonight. If tomorrow morning only one run gets slower, it was a cache. If a tester has to start a run again, it was an artifact. If a customer calls, it should have been a release. The place follows from who would be annoyed.</p>
<h3>A second example: seven thousand reports</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An agency in Gothenburg gets a message at the end of the month that its storage is full. Britta looks at what is in it. There are seven thousand test reports, with screenshots of every page, 40 megabytes each time. They have been uploaded with every push, and nobody ever set how long they should be kept. So they all stay for 90 days.</p>
<p>She asks the team how old a report was that somebody last looked at. The oldest was from the previous Thursday. So five days for pushes on branches, 30 days for main, and for a delivered version the report is attached to the release and stays there. In addition the screenshots are only uploaded if a test fails, with <code>if: failure()</code>, because nobody looks at pictures of pages that work.</p>
<p>The storage shrinks to a fraction. But the actual gain is another one. Before, there were 200 artifacts on the page of a busy day, and nobody found anything. Now there are six. Keeping everything sounds like caution. In practice it is often the opposite, for what cannot be found is as good as lost.</p>
{ladder(
    '<p>An artifact is a file a job keeps for later, a cache is a shortcut that makes the next run faster. You can download artifacts from the web page, the terminal or the API.</p>',
    '<p>upload-artifact needs a unique name and sets retention. download-artifact pulls from the same run, or from other runs with a token and run-id. actions/cache restores by exact key, then by restore-keys prefixes, within branch scope.</p>',
    '<p>Artifacts are immutable and carry a SHA-256 digest. Caches are never overwritten and are evicted after 7 days unused or beyond 10 GB. Fork triggers get read only cache access to stop poisoning.</p>',
    '<p>Artifact attestations sign a statement that a given workflow run built a file with a given digest, which a consumer can verify before deploying. This is the SLSA provenance idea built into the platform.</p>')}
<h3>A wrong belief: an artifact is a backup</h3>
<p>It lies on a server, so it is safe, people think. But an artifact has an expiry date, it depends on the run, and if somebody deletes the run or the repository, it is gone too. For a backup you need a place that does not forget by itself. Treat an artifact like the suitcase at the station. It is in good hands there for an afternoon. Nobody would leave the family photos there.</p>
<p>There is a second belief that belongs here: that a cache makes every run faster. Fetching and unpacking a cache takes time too. If your packages are small and are installed in ten seconds, a cache that needs eight seconds saves almost nothing and gives you one more thing that can go wrong. Measure first. In the log of a run the duration stands beside every step. If the installation takes less than half a minute, leave it as it is, and look for the slow place somewhere else.</p>
<h3>What you should take with you</h3>
<ul><li>An artifact keeps what a job has produced. It gets a name and an expiry date and can no longer be changed afterwards.</li><li>Who fetches it from where decides the way: job, workflow, website, terminal or API.</li><li>The number of the run answers the question whether two people have the same thing in front of them.</li><li>A cache only saves time. The job must also work with an empty one, and its label follows from the package list.</li><li>What customers receive belongs in a release or a package store.</li></ul>
<p>Something for today: open the run from the last chapter, download the artifact <code>calc-app</code> once via the website and once with <code>gh run download</code>, and calculate the fingerprint of both with <code>sha256sum</code>. If they are the same, you have proved something that many teams only believe.</p>
''', kw=['artifact vs cache', 'release', 'package registry', 'retention', 'digest', 'attestation', 'provenance'])

K.quiz('e', 'Which action publishes a build so later jobs can use it?', ['actions/cache', 'actions/upload-artifact', 'actions/checkout', 'actions/setup-python'], 1, 'Upload.', 'download-artifact gets it back.')
K.quiz('e', 'How long are artifacts kept by default?', ['1 day', '7 days', '90 days', 'Forever'], 2, 'About three months.', 'Repository settings or retention-days can shorten it.')
K.quiz('e', 'Where does a person download an artifact on github.com?', ['Settings', 'The Artifacts section of the run summary page', 'Insights', 'Wiki'], 1, 'Run page.', 'Logged in users with read access can download.')
K.quiz('m', 'Two matrix jobs upload with name: report. What happens?', ['Files merge', 'The second upload fails because names must be unique', 'The first is renamed', 'Nothing'], 1, 'Immutable.', 'Add matrix values to the name.')
K.quiz('m', 'What does restore-keys do in actions/cache?', ['Deletes old caches', 'Gives prefixes to try when there is no exact key match', 'Encrypts the cache', 'Sets retention'], 1, 'Fallback.', 'The newest matching entry is restored.')
K.quiz('m', 'A run on feature/x can restore caches saved on', ['Any branch', 'feature/x and the default branch', 'Only main', 'Only feature/x'], 1, 'Scope.', 'Sibling branches are isolated.')
K.quiz('m', 'Which command downloads the calc-app artifact of run 42 from a terminal?', ['git pull 42', 'gh run download 42 -n calc-app', 'gh artifact get calc-app', 'curl 42'], 1, 'gh run.', '-D chooses the folder.')
K.quiz('h', 'download-artifact cannot see an artifact from another workflow run. What is missing?', ['needs', 'github-token and run-id inputs', 'retention-days', 'a cache key'], 1, 'Scope.', 'By default it only sees the current run.')
K.quiz('h', 'You upload an executable script as an artifact and after download it is not executable. Why?', ['A bug', 'Zipped artifacts reset files to 644', 'Windows runner', 'Cache conflict'], 1, 'Permissions.', 'Put it in a tar inside the artifact.')
K.quiz('x', 'Why are fork pull request workflows given read only access to the default branch cache?', ['To save space', 'To stop untrusted code from poisoning a cache that trusted workflows restore', 'Forks are slow', 'Licensing'], 1, 'Poisoning.', 'A poisoned cache could run code in a trusted workflow.')

K.calc('e', 'retention-days is not set and the repository uses the default. How many days is the artifact kept?', '90', 'Default.',
       ['No retention-days: the repository setting applies.', 'The default setting is 90 days.', eq('90 days')], check=90)
K.calc('e', 'A matrix of 3 operating systems uploads one report each. How many artifacts?', '3', 'One per job.',
       ['Each matrix job uploads once.', 'Names include the OS.', eq('3 artifacts')], check=3)
K.calc('m', 'A cache entry was last used on day 10. With the 7 day rule, on which day is it first eligible for removal?', '17', 'Add 7.',
       ['Unused entries go after 7 days.', '10 + 7.', eq('day 17')], check=17)
K.calc('m', 'Each run saves a 400 MB cache with a new key. How many runs until the 10 GB limit forces eviction? Use 1 GB = 1000 MB.', '25', 'Divide.',
       ['10 GB = 10000 MB.', '10000 / 400 = 25.', eq('the 26th save evicts the oldest, 25 fit')], check=25)
K.calc('h', 'pip install takes 90 s without cache and 15 s with an exact hit. 60 runs a week, 80 percent exact hits. Seconds saved per week?', '3600', 'Only hits save time.',
       ['Hits: 0.8 × 60 = 48 runs.', 'Saving per hit: 90 - 15 = 75 s.', eq('48 × 75 = 3600 s, one hour')], check=3600)
K.calc('h', 'Artifacts: build 20 MB kept 30 days, reports 1 MB each from 3 jobs kept 14 days. Daily runs. Roughly how many MB are stored once both have reached steady state?', '642', 'Size times days kept.',
       ['Builds: 20 MB × 30 days = 600 MB.', 'Reports: 3 MB a day × 14 days = 42 MB.', eq('600 + 42 = 642 MB')], check=642)

K.must('upload-artifact', 'name (unique per run), path with ! excludes, if-no-files-found, retention-days (default 90), outputs artifact-id, artifact-url, artifact-digest. Immutable since v4, overwrite: true replaces. Hidden files skipped, permissions reset.')
K.must('Pull artifacts', 'Same run: download-artifact name or pattern plus needs. Other run: github-token, repository, run-id. People: run page. Terminal: gh run download <id> -n name -D dir. API: /repos/{owner}/{repo}/actions/artifacts/{id}/zip.')
K.must('actions/cache', 'key from runner.os and hashFiles, restore-keys prefixes, cache-hit only on exact match, saved only on a miss. Branch scope plus default branch. 10 GB per repo, 7 days unused.')
K.must('Choose', 'Artifact for results of a run, cache for speed, Release or Packages for versions users install.')
K.must('Safety', 'No secrets in caches or artifacts, read only cache for fork triggers, record digests, use attestations for release builds.')

T = K.topic(
    slug='gha-artifacts', topic='gha-artifacts', step=(7, 'GitHub Actions', 'gh-actions', 'Write GitHub Actions workflows from the first line: events, jobs, matrix and contexts, then a complete Dev and QA pipeline built from scratch, then artifacts and caches including how to pull a build from any run.', 'Intermediate'),
    title='GitHub Actions artifacts and caching: publish, pull and speed up', short='Actions artifacts', badge='7.3', minutes=55, added='2026-11-02',
    lead='Publish build outputs as artifacts, pull them back in the same run, from another run, from the web page, the gh CLI or the REST API, and make pipelines faster with caches that are safe to lose.',
    desc='upload-artifact inputs and outputs, immutability, overwrite, retention and hidden files, download-artifact with name, pattern, merge-multiple, github-token and run-id, gh run download, the REST API download, actions/cache keys, hashFiles, restore-keys, scope, limits and cache poisoning, and when to use releases and packages instead.',
    summary='Publishing and pulling artifacts five ways, retention and immutability, caching with keys and restore-keys, and the limits.',
    keywords=['upload-artifact', 'download-artifact', 'gh run download', 'artifact api', 'actions/cache', 'restore-keys', 'retention', 'cache scope'],
    recap='<p>Upload once with a unique name, pull it with download-artifact, gh run download or the API, cache only what is safe to lose, and put releases somewhere permanent.</p>')
