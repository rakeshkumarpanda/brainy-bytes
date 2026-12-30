# Chapter 8.3: GitLab artifacts and caching. artifacts paths, exclude, untracked, name, when, expire_in, access,
# reports (junit), the Keep button and kept latest artifacts, passing artifacts between jobs (stages, dependencies,
# needs artifacts), pulling artifacts from the UI, the job artifacts API by ref and by job id, report file types,
# merge request refs, glab job artifact, CI_JOB_TOKEN and the allowlist, needs:project, cache keys and policy,
# the package registry for releases. Sources: GitLab docs: job artifacts, CI/CD YAML reference (artifacts, cache,
# needs, dependencies), job artifacts API, CI/CD job token, caching, GitLab.com settings, glab job artifact help.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa, changes

K = Kit()

K.lesson('keep', 'Keeping files: the artifacts keyword', f'''
<h3>The lost property office with rules</h3>
<p>In the tram depot of a big city there is an office for lost property. On the counter hangs a sheet with rules. Umbrellas are kept for four weeks. Whoever picks something up shows an identity card. Keys are kept in a drawer of their own, because they are entered in a different book. And on Fridays the shelves are cleared.</p>
<p>What a job produces at GitLab goes to an office like this. The machine is wiped after the job. What was handed in at the counter before that remains, for a certain time, and for certain people. The counter has a name of its own in the file, <code>artifacts</code>, and under it stand the rules.</p>
<p>There is a difference from GitHub which makes life easier. There, handing in was a step of its own that you had to carry out. Here it is a property of the job. You write down once what is to be kept, and the runner sees to it at the end by itself.</p>
{file('artifacts-examples.yml', """build:
  stage: build
  script:
    - mkdir -p dist
    - python -m zipfile -c dist/calc-app.zip app
  artifacts:
    name: "calc-app-$CI_COMMIT_SHORT_SHA"
    paths:
      - dist/
    exclude:
      - dist/**/*.tmp
    expire_in: 30 days
    when: on_success
    access: developer

unit-tests:
  stage: test
  script:
    - python -m pytest -q tests/unit --junitxml=reports/unit.xml
  artifacts:
    when: always
    reports:
      junit: reports/unit.xml
""", {7: 'Name of the downloaded archive. Variables are allowed.', 8: 'Files and folders to keep, relative to the project folder. Paths outside it are not allowed.', 10: 'Leave out matching files.', 12: 'How long to keep. Without it the instance default applies, 30 days on GitLab.com. Examples: 1 week, 3 mos, never.', 13: 'on_success (default), on_failure or always.', 14: 'Who may download: all, developer, maintainer or none.', 21: 'always keeps the report when tests fail, which is when you need it.', 23: 'GitLab parses the file and shows results in the merge request and the Tests tab. Reports are stored separately from the archive.'})}
<p>Read the lines as answers to questions. What is it called? <code>name</code>. What goes in? <code>paths</code>. What not? <code>exclude</code>. For how long? <code>expire_in</code>. When at all, only on success or always? <code>when</code>. And who may fetch it? <code>access</code>.</p>
<p>The most important of these is <code>when</code>, for its default setting is a trap. If nothing is there, it says <code>on_success</code>, so files are only kept if the job succeeded. For the parcel this is right. For a test report it is the wrong way round, because it is lost precisely when a test fails. So at reports it says <code>when: always</code>.</p>
{viz('artlife', plat='gitlab')}
<p>The animation is set to GitLab here. Leave the first slider at 0, which means that no time has been set, and move the second one, the day on which somebody comes to fetch it. On GitLab.com the limit lies at 30 days. After that set a time of your own and look for the border again.</p>
{table(['Rule', 'Detail'], [
    ['Latest kept', 'Artifacts from the most recently completed pipeline and the most recent successful pipeline on each branch or tag are kept regardless of expire_in, until a newer pipeline replaces them (a project setting can turn this off).'],
    ['Keep button', 'On a job page, Keep stops one job\'s artifacts from expiring.'],
    ['Size', 'GitLab.com limits a job\'s artifacts to 1 GB.'],
    ['untracked: true', 'adds every file Git does not track, handy for build folders, risky for secrets.']])}
<p>Notice what <code>exclude</code> is doing in the file above. <code>paths</code> takes the whole folder <code>dist</code>, and <code>exclude</code> takes the temporary files out of it again. You could also list the finished files one by one. Which of the two is better depends on what happens when somebody adds something new. With a whole folder the new file comes along by itself, wanted or not. With a list it is missing until somebody thinks of it. For things that go to customers, take the list. For test reports, take the folder.</p>
<p>The first row of the table contains a kindness that many people do not know about. The files of the latest pipeline of a branch are kept, even if their time has long run out, and so are those of the latest successful one. The office does not throw away the last umbrella. Only when a newer one arrives does the old one go. For a small project where nothing happens for months, this means that the last good build is still there.</p>
<p>But do not rely on it for deliveries. Somebody only has to push a tiny change, and the version that the customer has is no longer the latest one.</p>
{note('reports such as junit are not inside the downloadable archive. To keep the XML as a file too, also list it under paths, as the sample project does.', 'warn')}
''', kw=['artifacts', 'artifacts paths', 'exclude', 'artifacts name', 'expire_in', 'when always', 'access', 'reports junit', 'keep artifacts', 'latest artifacts kept', '1 GB'])

K.lesson('between', 'Passing artifacts between jobs', f'''
<h3>The tray that wanders along the counter</h3>
<p>In the canteen from the last chapter a tray travels from counter to counter. The first puts vegetables on it, the second takes them off, cuts them and puts them back. Nobody runs through the kitchen looking for them. What was produced further forward is simply there further back.</p>
<p>GitLab does it like this by itself. A job gets the artifacts of all jobs from earlier stages before its first command, unpacked in the project folder, at the same place where they were produced. If <code>build</code> has kept the file <code>dist/calc-app.zip</code>, then in a later job it lies at <code>dist/calc-app.zip</code>. You do not have to write a single line for this.</p>
<p>It is convenient. And with a large project it becomes a burden. If fifteen jobs have kept something, the sixteenth fetches fifteen parcels, although it needs only one. That can take longer than its real work.</p>
{table(['Setting on the job', 'Downloads'], [
    ['nothing', 'artifacts of all jobs in earlier stages'],
    ['<code>dependencies: [build]</code>', 'only build\'s artifacts (build must be in an earlier stage)'],
    ['<code>dependencies: []</code>', 'nothing, the job starts faster'],
    ['<code>needs: [build]</code>', 'only build\'s artifacts, and the job starts as soon as build is done'],
    ['<code>needs: [{job: build, artifacts: false}]</code>', 'waits for build but downloads nothing'],
    ['<code>needs: project: OWNER/other, job: build, ref: main, artifacts: true</code>', 'artifacts of the latest successful build job on main of another project, up to five such jobs (Premium and Ultimate)']])}
<p>There are two words for narrowing it down, and people like to mix them up. <code>dependencies</code> only says which files I want. It changes nothing about the time at which the job starts. <code>needs</code> says whom I am waiting for, and with this also which files come along. If you use <code>needs</code>, you usually no longer need <code>dependencies</code>.</p>
<p>A small test for understanding: a job in the third stage has <code>dependencies: []</code>. When does it begin? As before, when the second stage is finished. It merely arrives with empty hands. And a job with <code>needs: []</code>? It begins at once, right at the start, regardless of which stage it is written in.</p>
{devqa('<p>The build job uploads one archive, and later jobs in the same pipeline pick it up automatically or through needs. Developers rarely think about it until a job cannot find a file.</p>',
       '<p>QA jobs use needs: [build] so the tests always run against the build of the same pipeline. A separate QA project can pull the latest green build of the app project with needs:project or with the API and the job token.</p>',
       'Artifacts inside the pipeline')}
<p>There is a mistake here that everybody makes once. You add <code>needs: [build]</code> to a job so that it starts earlier, and suddenly it fails because a file from a completely different job is missing. Before, it had received everything from the earlier stages, and it had silently been using this file. With <code>needs</code> it now gets only what comes from <code>build</code>. The remedy is simple: put the second job into the list as well. And actually the message is a good one. For the first time the file says honestly what this job really depends on.</p>
<h3>A second example: the parcel that was far too heavy</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Aalborg a company builds a program for harbour cranes. The pipeline takes 50 minutes, and everybody says: &ldquo;That is the tests.&rdquo; Signe wants to know exactly and writes down the times from the logs. The tests take 14 minutes. In the remaining time jobs are downloading and unpacking.</p>
<p>The cause is a single line in the first job. There it says <code>untracked: true</code>, so everything is kept that Git does not know. This included the folder with all the installed packages and a folder with old test videos. Altogether almost one gigabyte. And because every later job gets everything from the earlier ones, nine jobs download it nine times.</p>
<p>She changes three things. In the first job there is now a path instead of <code>untracked</code>, and only the finished program is handed in, 60 megabytes. The packages go into the cache, where they belong. And the job that only checks the spelling gets <code>dependencies: []</code>, as it does not need anything.</p>
<p>Afterwards the pipeline takes 19 minutes. Not one test has been touched. When something is slow, it is seldom enough to know that. You have to look at which part is slow, and in GitLab this is on the page of every job, line by line.</p>
''', kw=['dependencies', 'dependencies empty', 'needs artifacts', 'needs project', 'cross project artifacts', 'earlier stages'])

K.lesson('pull', 'Pulling artifacts: UI, API, glab and job token', f'''
<h3>Five doors to the same shelf</h3>
<p>There are several ways into the office for lost property. The person who lost something comes to the counter. An insurance company writes a letter. The colleague from the other depot has a service card. All get the same umbrella, but each has to identify themselves differently.</p>
<p>We begin with the door for people, since you need it most often and it needs no knowledge at all.</p>
{table(['From', 'Where to click'], [
    ['A pipelines list', 'Download artifacts, then pick the job'],
    ['A jobs list', 'Download artifacts next to the job'],
    ['A job page', 'Download or Browse in the Job artifacts panel'],
    ['A merge request', 'Artifacts on the Overview page, for the latest pipeline'],
    ['Build, Artifacts', 'every artifact in the project, with Download and Browse']])}
<p>For a tester the fourth row is the nicest. In a merge request the parcel of the latest pipeline can be downloaded directly. So a change can be tried out before it is merged, by somebody who has never opened a terminal.</p>
{sh('REST API: latest successful build on main, by job name', """curl --location --header "PRIVATE-TOKEN: $TOKEN" \\
  --output calc-app.zip \\
  "https://gitlab.com/api/v4/projects/PROJECT_ID/jobs/artifacts/main/download?job=build"
# one file out of the archive
curl --location --header "PRIVATE-TOKEN: $TOKEN" --output calc-app-only.zip \\
  "https://gitlab.com/api/v4/projects/PROJECT_ID/jobs/artifacts/main/raw/dist/calc-app.zip?job=build"
""")}
<p>This is the door for scripts, and the address is easy to read if you go through it piece by piece. Project number, then <code>jobs/artifacts</code>, then the branch <code>main</code>, then <code>download</code>, and at the end the name of the job. Translated: give me what the job <code>build</code> last kept on main when its pipeline was successful. So you do not need the number of a run. The address remains the same, every day, and always leads to the latest good version.</p>
<p>The second command fetches a single file from the archive. That saves you unpacking, and with large archives it saves a lot of time.</p>
<p><code>--location</code> is there for the same reason as <code>-L</code> at GitHub. The answer is often: &ldquo;It is over there.&rdquo; Without this word <code>curl</code> stays where it is.</p>
{sh('REST API: a report file from a specific job', """curl --location --header "PRIVATE-TOKEN: $TOKEN" --output unit.xml.gz \\
  "https://gitlab.com/api/v4/projects/PROJECT_ID/jobs/JOB_ID/artifacts?file_type=junit"
""")}
<p>Reports are the keys in the drawer of their own. They are not in the archive, so you ask for them separately, with the number of the job and the kind of report. The result is compressed, therefore it has <code>.gz</code> at the end.</p>
{sh('The GitLab CLI', """glab auth login
glab job artifact main build
glab job artifact main build --path downloaded/""")}
<p>Look at the difference between the two addresses once more, since it decides what your script is good for. The first one names a branch and a job, and it always gives you the newest good one. That is right for a nightly test. The second one names a number, and it always gives you the same one. That is right when an error has to be reproduced. If you use the first where you need the second, then on Thursday you test something different from what was reported on Tuesday, and you do not notice.</p>
<p>The program <code>glab</code> is the shortest way for you at the terminal. Sign in once, and after that one line is enough.</p>
<p>And now the most interesting door, the one for the service card. A different project wants the parcel, for instance a project that belongs to the testers and contains only their long tests.</p>
{file('qa-project/.gitlab-ci.yml', """pull-latest-build:
  stage: test
  script:
    - apt-get update && apt-get install -y curl unzip
    - >
      curl --location --fail --header "JOB-TOKEN: $CI_JOB_TOKEN"
      --output build.zip
      "$CI_API_V4_URL/projects/$APP_PROJECT_ID/jobs/artifacts/main/download?job=build"
    - unzip build.zip
    - ls dist/
""", {4: 'The slim Python image has no curl or unzip, so install them.', 6: 'CI_JOB_TOKEN is created for each job and expires when the job ends. It can call the artifact download endpoints.', 8: 'CI_API_V4_URL is the API root of this GitLab instance. APP_PROJECT_ID is a variable you set to the app project\'s id.'})}
<p>Every job at GitLab is given a card when it starts, <code>CI_JOB_TOKEN</code>. It is valid only as long as the job is running. Nobody has to create a password, store it, or change it once a year. For an attacker who finds it in a log tomorrow it is worthless.</p>
<p>But the card alone is not enough. The project that has the parcel must have written the other one on its list: &ldquo;Jobs from this project may come in.&rdquo; This list is called the allowlist. So both sides have to agree, the one that asks and the one that is asked.</p>
<p>One remark about the plans: GitLab&rsquo;s documentation lists the use of the job token as a parameter for fetching artifacts between projects under the paid plans, Premium and Ultimate. If this door stays closed to you in the free plan, take the door from before with a personal access token that may only read, and put it into the settings as a masked and protected variable.</p>
{table(['Rule', 'Detail'], [
    ['ref_name', 'a branch or tag name. For merge request pipelines use refs/merge-requests/IID/head, the variable CI_MERGE_REQUEST_REF_PATH holds it.'],
    ['Reports', 'not in the archive. Use the job id endpoint with file_type=junit, or list the file under paths.'],
    ['Job token', 'the other project must add the calling project to its CI/CD job token allowlist (Settings, CI/CD, Job token permissions).'],
    ['--location', 'GitLab.com may redirect through a CDN, so curl must follow redirects.']])}
<p>If the request is refused although everything looks right, it is nearly always this list. GitLab then often answers with 404, &ldquo;not found&rdquo;, and not with &ldquo;forbidden&rdquo;. That is intended. A stranger should not even learn that the thing exists. So with a 404 think of permissions too, and not only of a typing error.</p>
{note('The finished release belongs in the package registry or a release asset, not in a job artifact that may expire. For example, publish a Python wheel to the project\'s PyPI registry in a tag pipeline with the CI_JOB_TOKEN.', 'exam')}
''', kw=['download artifacts', 'browse artifacts', 'job artifacts API', 'jobs/artifacts/main/download', 'file_type junit', 'glab job artifact', 'CI_JOB_TOKEN', 'JOB-TOKEN header', 'allowlist', 'CI_API_V4_URL', 'merge request ref', 'package registry'])

K.lesson('cache', 'Caching on GitLab', f'''
<h3>The pantry is not the shipping department</h3>
<p>At a jam factory there are two rooms with jars. In the pantry stand sugar and lemons, so that nobody has to go shopping each morning. In the shipping department stand the finished jars with labels. Both rooms have shelves, both contain things that will be used later. Yet nobody would send a customer something from the pantry.</p>
<p>At GitLab the pantry is called <code>cache</code> and the shipping department <code>artifacts</code>. You already know the difference from GitHub. Here you see how it is written down.</p>
{file('cache-examples.yml', """variables:
  PIP_CACHE_DIR: "$CI_PROJECT_DIR/.cache/pip"

unit-tests:
  cache:
    key:
      files:
        - requirements.txt
      prefix: $CI_JOB_NAME
    paths:
      - .cache/pip
    policy: pull-push
""", {2: 'Make pip write its downloads inside the project folder, because only paths there can be cached.', 7: 'The key is computed from the content of these files, by default up to two files.', 9: 'An optional prefix keeps separate caches per job.', 11: 'What to save and restore.', 12: 'pull-push (default) restores and saves. pull only restores, push only saves. Many jobs use pull to save upload time.'})}
<p>The key is the label on the shelf. <code>files</code> with <code>requirements.txt</code> means: as long as this file does not change, take the same shelf. If somebody adds a package, a new shelf is begun. The <code>prefix</code> puts the name of the job in front of it, so that two jobs with different needs do not get in each other&rsquo;s way.</p>
<p>The policy is worth thinking about when you have many jobs. <code>pull-push</code> fetches at the beginning and puts back at the end. If ten jobs use the same shelf, it is enough if one of them puts something back. The others get <code>pull</code>. That saves nine uploads with every run, for nothing but one word.</p>
{viz('cachekey')}
<p>The animation shows the idea of the key, and it is the same as at GitHub. The version of the package list decides whether there is an exact hit. Change it to 3 and look at what happens at the end of the run.</p>
{table(['', 'Artifacts', 'Cache'], [
    ['Meant for', 'results to pass on and keep', 'dependencies to reuse'],
    ['Shared between', 'jobs of the pipeline, people, API, other projects', 'runs of jobs on the same runner or shared cache storage'],
    ['Guaranteed', 'yes, until expiry', 'no, it is a best effort speed up'],
    ['Keyword', '<code>artifacts:</code>', '<code>cache:</code>']])}
<p>The third row is the core. An artifact is guaranteed until its time runs out. If a later job needs it and it is missing, that is an error, and GitLab says so. With a cache nobody promises anything. It may lie on a different runner, may have been cleared away, may be old. A job that fails with an empty cache is therefore wrongly built, even if it is green today.</p>
<h3>A second example: green on weekdays, red on Mondays</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ruse a small team is puzzled by its pipeline. From Tuesday to Friday it is green. On Mondays the first run is nearly always red, with the message that the file <code>dist/app.tar</code> is missing. Somebody presses the button for running it again, and then it works. This goes on for weeks. They call it the Monday illness.</p>
<p>Rositsa looks at the file. The job <code>build</code> puts <code>dist/</code> into the cache, not into the artifacts. The next job takes it from there. As long as both run on the same runner one after the other, that goes well. At the weekend the shelves of the runners are cleared. On Monday morning two jobs start on two fresh machines, and on the second there is nothing. On the second attempt both happen to land on the same one.</p>
<p>She moves two lines from <code>cache:</code> to <code>artifacts:</code>. The Monday illness is cured.</p>
<p>What makes this story typical is not the mistake, which anyone could make. It is the weeks in which everyone pressed the button. A failure that disappears by itself when you repeat it has not been explained. It has only been postponed until next Monday.</p>
{ladder(
    '<p>Artifacts keep the results of a job so others can use them, caches make the next run faster. You can download artifacts from many places in GitLab or with a script.</p>',
    '<p>artifacts: paths, name, when, expire_in, reports. Later stages fetch earlier artifacts, needs and dependencies narrow it. Pull with the UI, the API by ref and job name, glab job artifact, or CI_JOB_TOKEN from another project on the allowlist.</p>',
    '<p>The latest successful artifacts per ref are kept beyond expire_in. Reports live outside the archive and need file_type. Cache keys from files and per job prefixes keep caches correct, policies limit uploads.</p>',
    '<p>Fine grained job token permissions and signed build provenance make cross project artifact flows auditable, which matters when a QA or release project consumes builds from many application projects.</p>')}
<h3>A wrong belief: a longer time is always safer</h3>
<p>"Set it to <code>never</code>, then nothing can go wrong.&ldquo; It can. The storage becomes full, and it costs money. Old parcels contain old packages with known holes, and somebody will install one by mistake. And there may be real data in reports that you are not allowed to keep for ever. The better question is: what will somebody want to do with this in three months? If there is an answer, such as &rdquo;find the error at a customer", then the file belongs into a release, with a name and a version. If there is none, 14 days are enough.</p>
<h3>What you should take with you</h3>
<ul><li><code>artifacts</code> is a property of the job: what, for how long, when, and for whom.</li><li>At reports write <code>when: always</code>, otherwise they are missing when you need them.</li><li>Later stages get everything by themselves. <code>dependencies</code> limits the files, <code>needs</code> also changes the start.</li><li>The address with branch and job name always leads to the latest good build. Other projects come with the job token and must be on the list.</li><li>The cache is a pantry. What others rely on belongs in the artifacts.</li></ul>
<p>Something for today: download the parcel of your calculator in two ways, by a click in the pipeline and with the first <code>curl</code> line from the lesson on pulling. Then answer in one sentence each: why did the click need no key, and what would have happened with <code>curl</code> without one if the project is private? You will find a hint in the paragraph about the answer 404.</p>
''', kw=['cache', 'cache key files', 'prefix', 'cache policy', 'pull-push', 'pull', 'PIP_CACHE_DIR', 'artifacts vs cache'])

K.quiz('e', 'Which keyword keeps files from a GitLab job?', ['cache', 'artifacts', 'keep', 'store'], 1, 'Results.', 'artifacts: paths lists them.')
K.quiz('e', 'How long are artifacts kept on GitLab.com when expire_in is not set?', ['1 day', '30 days', '90 days', 'Forever'], 1, 'Instance default.', 'Self managed instances can choose another default.')
K.quiz('e', 'Where in the project UI do you see every artifact?', ['Settings, General', 'Build, Artifacts', 'Plan, Wiki', 'Code, Tags'], 1, 'Build menu.', 'Download and Browse are there.')
K.quiz('m', 'Without needs or dependencies, which artifacts does a job download?', ['None', 'All artifacts from jobs in earlier stages', 'Only from the same stage', 'Only from main'], 1, 'Default.', 'Use dependencies: [] to download nothing.')
K.quiz('m', 'Which API call downloads the latest successful build job artifacts on main?', ['GET /projects/:id/pipelines', 'GET /projects/:id/jobs/artifacts/main/download?job=build', 'GET /projects/:id/repository/archive', 'POST /projects/:id/artifacts'], 1, 'jobs/artifacts.', 'Add --location to curl on GitLab.com.')
K.quiz('m', 'Why does downloading the junit report with the ref and job name endpoint give 404?', ['Wrong token', 'Reports are not in the archive, use the job id endpoint with file_type=junit', 'Reports expire at once', 'JUnit is not supported'], 1, 'Separate storage.', 'Or add the file to paths.')
K.quiz('m', 'Which glab command downloads the artifacts of job build on main?', ['glab ci get build', 'glab job artifact main build', 'glab pull build', 'glab artifact main'], 1, 'job artifact.', '--path chooses the folder.')
K.quiz('h', 'A QA project uses CI_JOB_TOKEN to download from the app project and gets 403 or 404. What is missing?', ['A runner', 'The QA project must be on the app project\'s job token allowlist', 'expire_in', 'A tag'], 1, 'Allowlist.', 'Settings, CI/CD, Job token permissions on the app project.')
K.quiz('h', 'What does cache policy: pull do?', ['Saves only', 'Restores the cache but does not upload it at the end', 'Disables cache', 'Pulls artifacts'], 1, 'Read only.', 'Saves time in jobs that do not change dependencies.')
K.quiz('x', 'Your build artifact has expire_in: 1 week, but the build from the last green pipeline on main from a month ago can still be downloaded. Why?', ['A bug', 'GitLab keeps artifacts of the latest successful pipeline on each ref regardless of expire_in', 'Someone pressed Keep', 'Caching'], 1, 'Latest kept.', 'They go once a newer pipeline succeeds on that ref.')

K.calc('e', 'expire_in: 2 weeks. How many days is that?', '14', 'Weeks to days.',
       ['1 week = 7 days.', '2 × 7.', eq('14 days')], check=14)
K.calc('e', 'A job sets dependencies: []. How many artifact archives does it download?', '0', 'Empty list.',
       ['dependencies lists the jobs to fetch from.', 'The list is empty.', eq('0 archives')], check=0)
K.calc('m', 'Stages: build (2 jobs with artifacts), test (3 jobs with artifacts), report. The report job sets nothing. How many archives does it download?', '5', 'All earlier stages.',
       ['Earlier stages: build and test.', '2 + 3 jobs with artifacts.', eq('5 archives')], check=5)
K.calc('m', 'Same pipeline, the report job sets needs to the 3 test jobs. How many archives?', '3', 'Only what needs names.',
       ['needs limits downloads to the listed jobs.', '3 test jobs.', eq('3 archives')], check=3)
K.calc('h', 'Each pipeline keeps a 200 MB build for 30 days, 10 pipelines a day. Steady state storage in GB (1 GB = 1000 MB)?', '60', 'Size × count × days.',
       ['Per day: 10 × 200 = 2000 MB.', 'Kept 30 days: 2000 × 30 = 60000 MB.', eq('60 GB')], check=60)
K.calc('h', 'Same, but you shorten expire_in to 7 days. How many GB are saved?', '46', 'Difference in days.',
       ['New storage: 2000 MB × 7 = 14000 MB = 14 GB.', 'Old storage: 60 GB.', eq('60 - 14 = 46 GB saved')], check=46)

K.must('artifacts keyword', 'paths, exclude, name, when (on_success, on_failure, always), expire_in (GitLab.com default 30 days), access, reports: junit. Latest successful artifacts per ref are kept beyond expire_in. Keep button. 1 GB on GitLab.com.')
K.must('Between jobs', 'Earlier stages by default, dependencies: [list] or [] to narrow, needs: [job] to start early and fetch, needs:project for other projects (Premium).')
K.must('Pull artifacts', 'UI: pipelines, jobs, job page, MR, Build Artifacts. API: /projects/:id/jobs/artifacts/:ref/download?job=name, /jobs/:job_id/artifacts?file_type=junit. CLI: glab job artifact <ref> <job>. CI_JOB_TOKEN with JOB-TOKEN header plus allowlist.')
K.must('Cache', 'cache key files (up to two), prefix, paths inside the project, policy pull-push, pull or push. Best effort only.')
K.must('Releases', 'Artifacts expire. Releases go to the package registry or release assets.')

T = K.topic(
    slug='gitlab-artifacts', topic='gitlab-artifacts', step=(8, 'GitLab CI/CD', 'gitlab-ci', 'Write GitLab pipelines from the first line: stages, rules, needs and runners, then the same Dev and QA pipeline built from scratch on GitLab, then artifacts, reports and how to pull a build with the API and glab.', 'Intermediate'),
    title='GitLab artifacts and caching: keep, pass on and pull builds', short='GitLab artifacts', badge='8.3', minutes=55, added='2026-11-02',
    lead='Keep build outputs and test reports, pass them between jobs, and pull them back from the UI, the REST API, the glab CLI or another project\'s pipeline with the job token, then speed things up with caches.',
    desc='artifacts paths, exclude, name, when, expire_in, access and reports, kept latest artifacts and the Keep button, default artifact passing, dependencies and needs, needs:project, downloading from the UI, the job artifacts API by ref and by job id, report file types, merge request refs, glab job artifact, CI_JOB_TOKEN and the allowlist, cache keys, prefixes and policies, and the package registry.',
    summary='GitLab artifacts and reports, passing them between jobs, pulling with UI, API, glab and job token, and caching.',
    keywords=['gitlab artifacts', 'expire_in', 'reports junit', 'dependencies', 'job artifacts api', 'glab', 'ci_job_token', 'gitlab cache'],
    recap='<p>Keep results with artifacts, narrow what jobs fetch with needs and dependencies, pull builds with the UI, API, glab or the job token, and cache only what is safe to lose.</p>')
