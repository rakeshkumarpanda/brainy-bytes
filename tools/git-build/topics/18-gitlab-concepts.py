# Chapter 8.1: GitLab CI/CD concepts. .gitlab-ci.yml, stages (default .pre, build, test, deploy, .post), jobs and
# script, image and services, default, variables and predefined variables, rules and when, workflow:rules and
# duplicate pipelines, merge request pipelines, needs (up to 50) and DAG pipelines, parallel:matrix (up to 200),
# extends, include, runners (instance, group, project) and executors, pipeline sources. Sources: GitLab docs: CI/CD
# YAML syntax reference, job rules, workflow keyword, merge request pipelines, predefined variables, runners,
# quick start, pipeline architectures. Checked on 2026-11-02 against gitlab-org/gitlab master.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa

K = Kit()

K.lesson('basics', 'One file, stages and jobs', f'''
<h3>The kitchen with four counters</h3>
<p>In the canteen of a large hospital in Winterthur there are four counters behind the wall. At the first the vegetables are washed. At the second they are cut. At the third they are cooked, and at the fourth the food is put on the plates. At each counter several people work side by side. Nobody at the cooking counter begins before the cutting counter is done with everything.</p>
<p>On the wall hangs a single sheet of paper. At the top stand the four counters in their order. Below them stand the tasks, and beside every task stands which counter it belongs to. Anyone new on the team reads this one sheet and knows how the day runs.</p>
<p>GitLab works in just this way. The counters are called stages. The tasks are called jobs. The sheet of paper is called <code>.gitlab-ci.yml</code> and lies at the very top of your repository. The dot at the beginning of the name is part of it.</p>
{file('.gitlab-ci.yml', """stages:
  - build
  - test

default:
  image: python:3.13-slim

variables:
  APP_NAME: calc-app

build-job:
  stage: build
  script:
    - echo "Building $APP_NAME at $CI_COMMIT_SHORT_SHA"

test-job:
  stage: test
  script:
    - python --version
""", {1: 'The order of stages. Without this key GitLab uses .pre, build, test, deploy, .post.', 5: 'default applies settings to every job, here the Docker image each job runs in.', 8: 'Variables for all jobs. Read them as $NAME in scripts.', 11: 'A job. The name is yours, it appears in the pipeline graph.', 14: 'CI_COMMIT_SHORT_SHA is one of many predefined variables GitLab sets in every job.'})}
<p>Compare this with what you know from GitHub. There you had a folder with as many files as you liked, and each was a workflow. Here there is one file. There the order came from <code>needs</code>, and without <code>needs</code> everything ran at once. Here the order comes from the stages, and it applies from the beginning without your having to say anything.</p>
<p>Go through the file once with your finger. <code>stages</code> lists the counters. <code>default</code> says what holds for every job, here the image in which it runs. <code>variables</code> are notes that everybody may read. And everything else at the outermost edge that is not one of the reserved words is a job. You choose its name yourself.</p>
<p>An image is a finished packed system, here a small Linux with Python 3.13. Each job is given a fresh copy of it. That is why you do not need a step here that installs Python. You order a kitchen in which the cooker is already connected.</p>
<p>A small calculation shows what the two orders mean in time. Suppose washing takes 3 minutes, cutting 5 and cooking 10. At each counter two people work, so two tasks per counter. If everything were done one after the other, that would be 6 plus 10 plus 20, which is 36 minutes. With the counters it is 3 plus 5 plus 10, which is 18, since the two at a counter work at the same time. So stages do two things at once: they keep things in order, and they use the hands that are there.</p>
<p>One thing that surprises people coming from GitHub: nowhere does it say that the code should be fetched. At GitHub this needed a line of its own, the checkout. Here the runner does it before your first command, always.</p>
{viz('pipeline', preset='starter', plat='gitlab', mode='stages')}
<p>In the animation the platform is set to GitLab words, and the jobs wait for the whole stage before them. Press Step a few times and watch the columns. Then let one job fail with the selection below it. Everything in the later columns stays standing. It is like at the counters: if the pan is burnt, there is nothing to put on the plates.</p>
{table(['Keyword', 'Where', 'Does'], [
    ['<code>stages</code>', 'top', 'order of stages'],
    ['<code>default</code>', 'top', 'image, before_script, after_script, cache, retry and more for every job'],
    ['<code>variables</code>', 'top or job', 'CI/CD variables'],
    ['<code>workflow</code>', 'top', 'whether the whole pipeline is created'],
    ['<code>include</code>', 'top', 'pull in YAML from other files, projects, templates or components'],
    ['<code>stage</code>, <code>script</code>', 'job', 'where it runs and the shell commands (script is required)'],
    ['<code>image</code>, <code>services</code>', 'job', 'Docker image for the job, and side containers such as a database'],
    ['<code>rules</code>, <code>needs</code>', 'job', 'when the job is added, and which jobs it waits for'],
    ['<code>artifacts</code>, <code>cache</code>', 'job', 'files to keep and pass on, files to reuse between pipelines']])}
{note('script lines run in order, and the job fails at the first command that exits with a non zero code. after_script still runs, but its result does not change the job status.', 'exam')}
<p>The note about <code>after_script</code> is worth a sentence more. It is the cleaning up after work, and it also happens when the cooking has gone wrong. But well cleaned worktops do not make burnt food good again. That is why its result does not count for the colour of the job.</p>
''', kw=['.gitlab-ci.yml', 'stages', 'job', 'script', 'default', 'image', 'services', 'variables', '.pre', '.post', 'before_script', 'after_script'])

K.lesson('rules', 'rules, workflow and pipeline types', f'''
<h3>The doorman with the list</h3>
<p>In front of a club stands a doorman with a list. On it stands from top to bottom: members come in. People on the guest list come in. People in trainers do not come in. Everyone else goes home.</p>
<p>A member arrives in trainers. The doorman begins at the top. &ldquo;Members come in&rdquo; fits. He opens the door and reads no further. The rule about the trainers is right, but it stands below, and he never gets to it.</p>
<p>This is exactly how <code>rules</code> works on a job. GitLab begins at the top, and the first rule that fits decides. What stands below it no longer counts. And if none fits, the job is not in the pipeline at all. It is not skipped and not grey. It is simply not there.</p>
{viz('glrules')}
<p>In the animation you see a job with several rules, and above it you set which visitor arrives: where the pipeline came from, which branch it is, and whether a tag was pushed. Below you see the values that GitLab sets in this case, and which rule wins. Work through the suggestions under the picture in order. The fourth is the most instructive. There is a rule that is meant to keep the job out of the nightly pipeline. It is written correctly, and nevertheless it never comes into effect, because the rule about main further up fits first. It is the member in trainers. Move the line to the top in the text field, and the doorman turns the night away.</p>
<p>A rule can say more than yes or no. With <code>when: manual</code> the job is added, but it waits with a small play button until a human being presses it. That is how the button for the delivery comes about. With <code>when: never</code> the rule says no, and because the first match decides, a <code>never</code> at the top is a good way of keeping one special case out. And without any <code>when</code> the usual applies: the job runs if everything before it has succeeded. In the animation the last suggestion shows the button, with a tag that begins with v and a number.</p>
<p>A pipeline can come about in different ways, and the word for it stands in the variable <code>CI_PIPELINE_SOURCE</code>. These are the most common.</p>
{table(['Pipeline type', 'Started by', 'Useful variables'], [
    ['Branch pipeline', 'a push to a branch', 'CI_COMMIT_BRANCH (not set in merge request or tag pipelines)'],
    ['Tag pipeline', 'pushing a tag', 'CI_COMMIT_TAG'],
    ['Merge request pipeline', 'creating or updating a merge request, when a job has rules for it', 'CI_PIPELINE_SOURCE == "merge_request_event", CI_MERGE_REQUEST_TARGET_BRANCH_NAME'],
    ['Scheduled pipeline', 'Build, Pipeline schedules', 'CI_PIPELINE_SOURCE == "schedule"'],
    ['Manual run', 'Build, Pipelines, New pipeline', 'CI_PIPELINE_SOURCE == "web"']])}
<p>Look at the first row again, for in it lies a trap into which nearly everyone steps once. The variable <code>CI_COMMIT_BRANCH</code> is not set in the pipeline of a merge request. So a rule that asks for the branch never fits there. If a job is missing in a merge request, this is the first place to look.</p>
<h3>The doorman at the main gate</h3>
<p>Up to now the question was whether a single job joins in. There is a second list, further forward, at the gate to the property. It decides whether there is a pipeline at all. This list is called <code>workflow: rules</code>.</p>
<p>Why is it needed? Imagine you push to a branch for which there is already an open merge request. Two things have happened: somebody pushed to a branch, and a merge request was updated. Without a rule at the gate two pipelines can come about, with the same tests on the same code. You wait twice and pay twice, and in the merge request there are two results, and people ask which one counts.</p>
{file('workflow-rules.yml', """workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
""", {1: 'workflow:rules decide whether a pipeline is created at all, before any job rules.', 3: 'Always run for merge requests.', 4: 'A push to a branch that already has an open merge request: skip the branch pipeline, because the merge request pipeline covers it.', 6: 'Every other branch push gets a branch pipeline. Tags match no rule, so tag pushes create no pipeline with this block.'})}
<p>Read the three rules like the doorman. Is it a merge request? Then in. Is it a push to a branch that has an open merge request? Then no, because the other pipeline is already taking care of it. Is it any other branch? Then in. And what about a tag? For it none of the three fits, so there is no pipeline. If you later want to deliver by means of a tag, you have to add a fourth rule. People who forget this set a tag, wait, and wonder why nothing is happening.</p>
<p>There is an easy way to test the doorman without letting anybody in. In the pipeline editor of GitLab, which you will meet in the next chapter, you can have it simulate a pipeline. It then shows which jobs there would be, without starting one. Rules are the part of the file in which people make the most mistakes, and at the same time the part that is easiest to try out.</p>
{note('Add a rule for merge requests to one job without workflow:rules and a single push to a branch with an open merge request can start two pipelines, a branch pipeline and a merge request pipeline. The workflow block above is the documented fix.', 'warn')}
<h3>A second example: the nightly job that ran all day</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a company in Halle that makes software for swimming pools, there is a test that fills 200 imaginary pools with bookings. It takes 40 minutes and is meant to run only at night. Jonas writes the rules for it. First: if the branch is main, join in. Second: if the pipeline came from the schedule, join in.</p>
<p>At first glance that sounds right. The next day everybody is annoyed. The long test runs after every merge into main, seven times on this Tuesday, and each time it blocks the pipeline for 40 minutes.</p>
<p>Jonas had thought of the two lines as a list of conditions that must all be true together. But they are a list of alternatives. The first one was enough. For &ldquo;on main and at night&rdquo; both have to stand in a single line, connected with <code>&amp;&amp;</code>. He deletes the first line, and then only the schedule remains.</p>
<p>He writes a comment above it: &ldquo;First match wins.&rdquo; Three words, and nobody in this team has made the mistake since.</p>
''', kw=['rules', 'if', 'when', 'never', 'on_success', 'manual', 'workflow rules', 'duplicate pipelines', 'merge request pipeline', 'CI_PIPELINE_SOURCE', 'CI_COMMIT_BRANCH', 'CI_OPEN_MERGE_REQUESTS', 'CI_COMMIT_TAG'])

K.lesson('needs', 'needs, parallel, extends and include', f'''
<h3>Whoever has everything may begin</h3>
<p>Back to the canteen. At the cutting counter two people are working. One cuts lettuce and is done after five minutes. The other cuts pumpkins and needs an hour. The salad could be on the plate long ago, but the rule says: only when the whole counter is finished does it go on. So the lettuce waits for the pumpkins, with which it has nothing to do.</p>
<p>A sensible head of the kitchen would say: &ldquo;Whoever has everything they need may begin.&rdquo; This sentence is called <code>needs</code> at GitLab.</p>
{fxs(
    fx('Skip waiting for the stage', '<code>needs: [build]</code>', 'The job starts as soon as build is done, even if other jobs of the build stage still run. needs: [] starts at once. Up to 50 jobs in one needs list.', key=True),
    fx('Run a job many times', '<code>parallel: 3</code> or <code>parallel: matrix:</code>', 'parallel: 3 gives jobs 1/3, 2/3, 3/3 with CI_NODE_INDEX and CI_NODE_TOTAL for test splitting. parallel:matrix sets variables, at most 200 combinations.', key=True),
    fx('Reuse a job template', '<code>.python-job:</code> then <code>extends: .python-job</code>', 'Jobs whose name starts with a dot are hidden and never run, so they work as templates.'),
    fx('Split the file', '<code>include: local:</code>, <code>project:</code>, <code>remote:</code>, <code>template:</code>, <code>component:</code>', 'Share one pipeline definition between many projects.'))}
<p>Of these four building blocks the first is the one you will use first. With <code>needs: [build]</code> a job says: I am only waiting for build, the rest of the counter does not interest me. The stages remain as columns in the picture, but they no longer hold anybody back who has a <code>needs</code>.</p>
<p>The second one, <code>parallel</code>, is for long lists of tests. Three people each do a third of the washing up. For this, every copy has to know which third it is, and that is what the two variables with NODE in their name are for.</p>
<p>The third and the fourth are against copying. A job with a dot at the front is a template. It never runs itself, and others take over its lines with <code>extends</code>. And <code>include</code> fetches whole files from elsewhere, so that twenty projects can share one good pipeline.</p>
{file('reuse-example.yml', """.python-job:
  image: python:3.13-slim
  before_script:
    - pip install -r requirements.txt

unit-tests:
  extends: .python-job
  stage: test
  script:
    - python -m pytest -q tests/unit

e2e:
  extends: .python-job
  stage: test
  needs: [build]
  parallel: 3
  script:
    - python -m pytest -q tests/e2e --shard $CI_NODE_INDEX/$CI_NODE_TOTAL
""", {1: 'A hidden job: the leading dot means GitLab never runs it on its own.', 7: 'Copies image and before_script from the template, then adds its own keys.', 15: 'Starts right after build, without waiting for the rest of the stage.', 16: 'Three copies of the job run in parallel.', 18: 'Each copy picks its share of tests. The --shard option here belongs to a pytest plugin you would add, it is not built into pytest.'})}
<p>Read <code>e2e</code> in this file and count what it consists of. Two lines come from the template, the image and the installation. <code>needs</code> lets it start early. <code>parallel</code> makes three out of it. And only the last line says what it actually does. So a job is often small when the common things are in one place.</p>
{viz('pipeline', preset='slow', plat='gitlab', mode='stages')}
<p>Switch the animation above between stage mode and needs mode: the long docs build no longer holds back the web deployment.</p>
<p>Do it with a clock in mind. In stage mode note at which point <code>deploy-web</code> begins. Then switch the waiting to <code>needs</code> and look again. Nothing has become faster, every job takes as long as before. Only the pointless waiting has disappeared. When pipelines are slow, this is often the cheapest improvement of all, since you do not have to buy anything or rewrite any test.</p>
''', kw=['needs', 'DAG', 'needs empty', 'parallel', 'parallel matrix', 'CI_NODE_INDEX', 'extends', 'hidden job', 'include', 'component', 'template'])

K.lesson('runners', 'Runners, executors and variables', f'''
<h3>Who actually does the cooking</h3>
<p>A recipe does not cook. There must be somebody who reads it and stands at the stove. At GitLab this somebody is a runner, a program that waits on a machine somewhere, asks GitLab again and again for work, takes a job, carries it out, and sends back the result.</p>
<p>On GitLab.com runners are already standing ready, and at the beginning you do not have to do anything. In the free plan there are 400 minutes of computing time a month for this. That sounds like little and is enough for learning many times over: the pipeline of our small project uses a few minutes per run.</p>
{table(['Runner scope', 'Available to'], [['Instance', 'every project on the GitLab instance (GitLab hosted runners on GitLab.com are instance runners)'], ['Group', 'every project in a group'], ['Project', 'one project']])}
<p>These three rows answer the question of who the runner belongs to. A runner of your own makes sense when the job has to reach something that is only accessible from the inside, for example a test device in the cellar or a database that is not on the internet. The runner stands inside, calls outside and fetches the work. Nobody has to open a door from the outside inwards for this.</p>
<p>The second question is how the runner carries out the job. That is called the executor.</p>
{table(['Executor', 'Runs each job', 'Note'], [
    ['Docker', 'in a fresh container from the job image', 'the most common, clean for each job'],
    ['Shell', 'directly on the runner machine', 'simple, but jobs share the machine and its leftovers'],
    ['Kubernetes', 'in a pod in a cluster', 'scales out for many parallel jobs']])}
<p>The difference between the first two rows is the difference between a hotel room and a shared flat. In the hotel the room is freshly made for every guest. In the shared flat yesterday&rsquo;s dishes are still standing around. The shell executor is easy to set up, but a file left behind by one job can make the next one succeed or fail without anybody understanding why. If you have the choice, take the room.</p>
{fxs(
    fx('Project variables', 'Settings, CI/CD, Variables', 'Masked hides the value in job logs. Protected passes it only to pipelines on protected branches and tags.', key=True),
    fx('Predefined variables', '<code>$CI_COMMIT_SHA</code>, <code>$CI_PROJECT_DIR</code>, <code>$CI_JOB_TOKEN</code>, <code>$CI_API_V4_URL</code>', 'Set by GitLab in every job.'),
    fx('Pick a runner', '<code>tags: [linux, docker]</code>', 'A job only runs on runners that have all of its tags.'))}
<p>With the variables there are two ticks that are often confused. Masked means: in the log the word <code>[MASKED]</code> appears in place of the value. Protected means: only pipelines on protected branches and tags get it at all. The first protects against accidental reading. The second protects against somebody setting up a branch and writing a job there that sends the password away. For a key to production you want both.</p>
{devqa('<ul><li>Uses needs to get feedback faster.</li><li>Keeps secrets protected so feature branches cannot read production keys.</li><li>Moves shared setup into a template with extends or include.</li></ul>',
       '<ul><li>Uses parallel to split slow suites across runners.</li><li>Uses scheduled pipelines and rules on CI_PIPELINE_SOURCE for nightly regression.</li><li>Keeps test environments in protected variables and uses services for a test database.</li></ul>',
       'GitLab features each side reaches for')}
<p>One question remains with variables: where do they belong? A name such as <code>APP_NAME</code> stands openly in the file, since it is no secret and everybody may read it. A password never stands there. It is entered in the settings of the project, and the job gets it as a variable when it starts. In the file you then only see its name. If you are unsure, imagine that the file is printed out and hangs beside the coffee machine. Whatever may hang there may be in the file.</p>
<h3>A second example: the job that never began</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marlies in Bolzano pushes her first pipeline. The job shows a grey pause symbol, and nothing happens. After ten minutes she makes a coffee. After forty minutes it is still standing there. Then she reads the small text on the job page: &ldquo;This job is stuck because you don&rsquo;t have any active runners online or available with any of these tags assigned to them: docker-big&rdquo;.</p>
<p>She had copied the file from another project, and in it stood <code>tags: [docker-big]</code>. A tag on a job is a requirement: only a runner that has this label may take me. In the other company there was such a machine. Here there is none, and so the job waits politely, for as long as it takes until GitLab gives up.</p>
<p>She deletes the line, and four seconds later the job is running. What she learned from it: when a job is red, something is wrong with the commands. When it is waiting, the commands do not matter yet, because nobody has read them. So then she looks at the runners.</p>
<p>Mind the word, by the way. These tags have nothing to do with the tags on commits from chapter 3.2. They only have the same name.</p>
{ladder(
    '<p>One YAML file lists stages and jobs, and runners run them. rules decide which jobs appear in each pipeline.</p>',
    '<p>Jobs need script and stage. default, variables, image and services set the environment. rules match top down with when, workflow:rules control whole pipelines and prevent duplicates. needs makes a graph, parallel splits work, extends and include reuse YAML.</p>',
    '<p>Pipeline source, branch, tag and merge request variables drive the rules. Protected and masked variables limit secret exposure. Executors trade isolation against speed.</p>',
    '<p>CI/CD components and the catalog version pipeline building blocks like libraries, with inputs and semantic versions, so many projects can share one tested pipeline definition.</p>')}
<h3>A wrong belief: GitLab and GitHub are two different worlds</h3>
<p>Whoever has learned one sometimes believes they have to begin again with the other. But look at what you recognised in this chapter: a file in the repository, triggers, jobs on fresh machines, files that are handed on, secrets, conditions. The words are different and the default settings too. The thoughts are the same. It is like changing from a car with the indicator on the left to one where it is on the right. On the first day you turn on the windscreen wipers a few times. But you do not have to learn driving again.</p>
<h3>What you should take with you</h3>
<ul><li>One file, <code>.gitlab-ci.yml</code>. Stages set the order, jobs in the same stage run side by side.</li><li>With <code>rules</code> the first match decides. No match means that the job is not there.</li><li><code>workflow: rules</code> stands at the gate and prevents double pipelines.</li><li><code>needs</code> lets a job start as soon as it has what it needs.</li><li>A runner does the work. If a job is waiting, look at runners and tags and not at the commands.</li></ul>
<p>Something for today: write the rules for a job on paper that is to run in every merge request and every night, but not after each push to main. Then type them into the animation and try out the three cases. If you needed only two lines, you have understood it.</p>
''', kw=['runner', 'instance runner', 'group runner', 'project runner', 'executor', 'docker executor', 'shell executor', 'kubernetes', 'tags', 'masked', 'protected variable', 'CI_JOB_TOKEN'])

K.quiz('e', 'What is the name of the GitLab CI/CD file?', ['gitlab.yml', '.gitlab-ci.yml', '.github/workflows/ci.yml', 'pipeline.yml'], 1, 'Dot, gitlab, ci.', 'At the root of the repository.')
K.quiz('e', 'Which key is required in every job?', ['stage', 'script', 'image', 'rules'], 1, 'Commands.', 'stage defaults to test.')
K.quiz('e', 'Without a stages key, what are the stages?', ['only test', '.pre, build, test, deploy, .post', 'lint, test', 'none'], 1, 'Defaults.', 'Jobs without stage go to test.')
K.quiz('m', 'Jobs in the same stage run', ['one after another', 'in parallel', 'only on main', 'only manually'], 1, 'Side by side.', 'If enough runners are free.')
K.quiz('m', 'A job has rules and none matches. What happens?', ['It runs', 'It is not added to the pipeline', 'It fails', 'It waits'], 1, 'No match, no job.', 'Add a final rule if you want a fallback.')
K.quiz('m', 'Which variable is not set in a merge request pipeline?', ['CI_PIPELINE_SOURCE', 'CI_COMMIT_BRANCH', 'CI_COMMIT_SHA', 'CI_PROJECT_DIR'], 1, 'Branch pipelines only.', 'Use CI_MERGE_REQUEST_SOURCE_BRANCH_NAME there.')
K.quiz('m', 'What does needs: [build] change?', ['Nothing', 'The job starts as soon as build finishes, without waiting for its whole stage', 'build runs twice', 'The job skips artifacts'], 1, 'DAG.', 'It also fetches artifacts from build by default.')
K.quiz('h', 'A push to a branch with an open MR starts two pipelines. The documented fix?', ['Delete the MR', 'workflow:rules that skip branch pipelines when CI_OPEN_MERGE_REQUESTS is set', 'Use only/except', 'Remove stages'], 1, 'workflow.', 'The MR pipeline covers the change.')
K.quiz('h', 'What is a job whose name starts with a dot?', ['A failing job', 'A hidden job used as a template with extends', 'A manual job', 'A deploy job'], 1, 'Hidden.', 'It never runs on its own.')
K.quiz('x', 'A protected variable is defined. A pipeline on feature/x (not protected) uses it. Value?', ['The real value', 'Empty, protected variables reach only protected branches and tags', 'Masked stars', 'An error'], 1, 'Protection.', 'This keeps production secrets away from untrusted branches.')

K.calc('e', 'Stages build (1 job) and test (3 jobs). How many jobs in the pipeline?', '4', 'Add.',
       ['build: 1.', 'test: 3.', eq('4 jobs')], check=4)
K.calc('e', 'parallel: 4 on one job. How many job instances run?', '4', 'Copies.',
       ['parallel: N creates N jobs.', 'Named 1/4 to 4/4.', eq('4')], check=4)
K.calc('m', 'parallel:matrix with PROVIDER: [aws, gcp] and STACK: [web, db, cache]. How many jobs?', '6', 'Multiply.',
       ['2 providers.', '3 stacks.', eq('2 × 3 = 6 jobs')], check=6)
K.calc('m', 'Stage build has jobs of 2 and 9 minutes, stage test has a 3 minute job that needs only the 2 minute one. Total with stages only?', '12', 'Wait for the slowest.',
       ['build stage ends at 9.', 'test job runs 9 to 12.', eq('12 minutes')], check=12)
K.calc('m', 'Same jobs, but the test job has needs on the 2 minute job. Total?', '9', 'Longest path.',
       ['test job runs 2 to 5.', 'The 9 minute job ends at 9.', eq('max(5, 9) = 9 minutes')], check=9)
K.calc('h', 'Rules: 1) if MR then on_success, 2) if schedule then never, 3) if branch main then manual. A scheduled pipeline on main. Which rule number decides?', '2', 'First match.',
       ['Rule 1: not an MR.', 'Rule 2: schedule matches, when never.', eq('rule 2 decides, the job is not added')], check=2)

K.must('File and stages', '.gitlab-ci.yml at the root. Default stages .pre, build, test, deploy, .post. Same stage in parallel, next stage after the previous one succeeds. script is required.')
K.must('Rules', 'Top down, first match decides, when never excludes, no match excludes. workflow:rules decide the whole pipeline and stop duplicate branch plus MR pipelines.')
K.must('Pipeline types', 'Branch (CI_COMMIT_BRANCH), tag (CI_COMMIT_TAG), merge request (CI_PIPELINE_SOURCE merge_request_event), schedule, web.')
K.must('Speed and reuse', 'needs (up to 50, needs: [] starts at once), parallel N or matrix (up to 200), hidden .jobs with extends, include for shared YAML.')
K.must('Runners and variables', 'Instance, group, project runners. Docker, shell, Kubernetes executors. tags select runners. Masked and protected variables for secrets.')

T = K.topic(
    slug='gitlab-concepts', topic='gitlab-concepts', step=(8, 'GitLab CI/CD', 'gitlab-ci', 'Write GitLab pipelines from the first line: stages, rules, needs and runners, then the same Dev and QA pipeline built from scratch on GitLab, then artifacts, reports and how to pull a build with the API and glab.', 'Intermediate'),
    title='GitLab CI/CD: stages, rules, needs and runners', short='GitLab concepts', badge='8.1', minutes=55, added='2026-11-02',
    lead='Read and write any .gitlab-ci.yml: stages and jobs, how rules and workflow:rules decide what runs, how to avoid duplicate pipelines, how needs and parallel speed things up, and what runners and executors are.',
    desc='.gitlab-ci.yml structure, stages and default stages, jobs, script, default, image and services, variables and predefined variables, rules and when, workflow:rules and duplicate pipelines, branch, tag, merge request and scheduled pipelines, needs and DAG pipelines, parallel and parallel:matrix, extends and include, runners, executors, tags, masked and protected variables.',
    summary='GitLab pipeline structure, rules and workflow, pipeline types, needs, parallel, extends, include, runners and variables.',
    keywords=['gitlab ci', '.gitlab-ci.yml', 'stages', 'rules', 'workflow rules', 'needs', 'runner', 'executor'],
    recap='<p>One file of stages and jobs, rules that match top down, workflow rules that prevent duplicates, needs and parallel for speed, and runners that execute it all.</p>')
