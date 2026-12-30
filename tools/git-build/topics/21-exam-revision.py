# Chapter 9.1: exam revision. One place to revise Git and CI/CD by the shape of the question rather than by topic:
# command recall, scenario questions (what do you run), history puzzles, YAML debugging, pipeline design for Dev and QA,
# and the certification style multiple choice of the GitHub Actions and GitLab CI/CD certifications. Every question is
# an original practice question, not a copy of an exam. Every command and every number was checked in earlier chapters.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file

K = Kit()

K.lesson('map', 'How Git and CI/CD are examined', f'''
<h3>The evening before the hike</h3>
<p>Before a long hike experienced people do not go running once more. They lay everything out on the floor: boots, rain jacket, map, water, bread. They look at it, find that the head torch is missing, and pack it. Then they go to bed early.</p>
<p>This chapter is the evening before the hike. Everything that lies on the floor here you already know. The aim is to see at a glance whether something is missing, and to know in which chapter you can fetch it.</p>
<p>So do not read it through like the others. Work with it. At each table cover the right side with your hand, say the answer aloud, and only then look. Saying it aloud matters, because in the head everything sounds finished. Only when you speak do you notice that in the middle of the sentence you do not know how it goes on.</p>
{table(['Setting', 'Typical format', 'What earns the marks', 'Practise in'], [
    ['College lab and semester exams', 'write the command, draw the commit graph, explain a term', 'the exact command and a correct graph', 'Lessons 2 and 3'],
    ['Job interviews (Dev, QA, DevOps)', 'scenarios: what do you run, how do you design the pipeline', 'safe choices for shared history, clear reasons', 'Lessons 3 and 4'],
    ['GitHub Actions and GitLab CI/CD certifications', 'multiple choice on syntax, triggers, artifacts, security', 'knowing defaults and limits exactly', 'Lesson 4 and the quiz'],
    ['Code review at work', 'spot the bug in a workflow file', 'reading YAML carefully', 'Lesson 4']])}
<p>The questions here are practice questions written for this course. They show the form that real ones take, and they are not copied from any exam.</p>
<p>Look at the third column of this table. In every setting something else is being asked for, even if the same words appear. In a written exam the exact command counts. In a conversation it matters hardly at all whether you write <code>--soft</code> or have to look it up, but it matters a great deal whether you ask first: &ldquo;Has anybody else already fetched this commit?&rdquo; Prepare for the form that is waiting for you.</p>
<h3>The twelve ideas asked most often</h3>
<ul><li>Working tree, staging area, repository, and git status codes (chapter 1.2).</li><li>Commits as snapshots, ids as hashes, HEAD~ and HEAD^ (chapters 1.3 and 5.1).</li><li>Branches as pointers, fast forward versus three way merge (chapters 2.1 and 2.2).</li><li>Resolving conflicts and reading conflict markers (chapter 2.2).</li><li>Rebase versus merge and the golden rule (chapter 2.3).</li><li>restore, reset (soft, mixed, hard), revert and reflog (chapter 3.1).</li><li>fetch versus pull, rejected pushes and force-with-lease (chapter 4.1).</li><li>Workflows, pull requests, branch protection (chapter 4.2).</li><li>CI versus CD, jobs, stages, needs, runners, artifacts versus cache (chapter 6.1).</li><li>GitHub Actions triggers, matrix, permissions, artifacts (chapters 7.1 to 7.3).</li><li>GitLab rules, workflow rules, needs, artifacts, job token (chapters 8.1 to 8.3).</li><li>Dev versus QA responsibilities, build once and promote (chapters 6.1, 7.2, 8.2).</li></ul>
<h3>Three thoughts that carry everything else</h3>
<p>If you had to forget everything and could keep three sentences, these would be the ones.</p>
<p>First: a commit never changes, only names move. From this follows why a branch costs nothing, why rebase makes new commits, why <code>reflog</code> can fetch back almost everything, and why you must not move names on which others are standing.</p>
<p>Second: whoever has it already decides what is allowed. As long as something exists only on your computer, you may tidy up as you like. As soon as others have it, you add something new instead of changing the old. With this one sentence you choose correctly between reset and revert, between rebase and merge, and between force and no force.</p>
<p>Third: every machine begins empty. From this follow the checkout, the installation, the artifacts, the cache and nearly every error message in a pipeline.</p>
<p>When you are asked something that you have never read, begin with one of these three sentences and think aloud from there. You will be surprised how often you arrive.</p>
{note('When asked "how do you undo", first say where the mistake is (working tree, staging area, local commit, pushed commit) and whether others have it. The right command follows from those two facts.', 'exam')}
''', kw=['exam', 'revision', 'interview', 'certification', 'most asked'])

K.lesson('recall', 'Command recall in one table', f'''
<h3>The word cards on the fridge</h3>
<p>Whoever learns a language sticks little cards on things: &ldquo;the fridge&rdquo;, &ldquo;the door&rdquo;, &ldquo;the spoon&rdquo;. You do not learn them by reading the list from top to bottom. You learn them by going past and saying the word before you read it.</p>
<p>Use this table in the same way. On the left is what somebody wants. On the right is how it is said.</p>
{table(['Task', 'Command'], [
    ['Start a repository with main', '<code>git init -b main</code>'],
    ['Stage parts of a file', '<code>git add -p</code>'],
    ['See staged changes', '<code>git diff --staged</code>'],
    ['History as a graph', '<code>git log --oneline --graph --all</code>'],
    ['Who changed this line', '<code>git blame -L 10,20 file</code>'],
    ['Create and switch branch', '<code>git switch -c name</code>'],
    ['Merge keeping a merge commit', '<code>git merge --no-ff name</code>'],
    ['Abort a conflicted merge', '<code>git merge --abort</code>'],
    ['Replay branch on main', '<code>git rebase main</code>'],
    ['Clean up last 3 commits', '<code>git rebase -i HEAD~3</code>'],
    ['Copy one commit here', '<code>git cherry-pick -x id</code>'],
    ['Unstage', '<code>git restore --staged file</code>'],
    ['Undo last local commit, keep changes', '<code>git reset --soft HEAD~1</code>'],
    ['Undo a pushed commit', '<code>git revert id</code>'],
    ['Find lost commits', '<code>git reflog</code>'],
    ['Park work', '<code>git stash push -u -m note</code>'],
    ['Release tag', '<code>git tag -a v1.0.0 -m msg</code> and <code>git push origin v1.0.0</code>'],
    ['Publish a branch', '<code>git push -u origin name</code>'],
    ['Safe force push', '<code>git push --force-with-lease</code>'],
    ['Find the bad commit', '<code>git bisect start, bad, good v1.0</code> or <code>bisect run</code>'],
    ['Why is a file ignored', '<code>git check-ignore -v path</code>'],
    ['Object type and content', '<code>git cat-file -t id</code>, <code>-p id</code>'],
    ['Pull an Actions artifact', '<code>gh run download RUN_ID -n name</code>'],
    ['Pull a GitLab artifact', '<code>glab job artifact main build</code> or the jobs/artifacts API']])}
<p>Twenty four lines are too many to learn by heart in one evening, and it is not necessary either. Divide them into three heaps. In the first are those that you already type without thinking. Leave them alone. In the second are those for which you know the word but not the option. These are worth ten minutes. In the third are those that you have never used, and for these it is enough to know that they exist. Nobody expects you to know by heart how to call <code>git bisect run</code>. But whoever says &ldquo;there is a command that searches by halving&rdquo; has given the answer.</p>
<p>And do not only practise from left to right. Take a command, for instance <code>git restore --staged file</code>, and say what it does not do. It does not touch your file, it does not delete a commit, it only takes the file out of the box again. In exams people like to ask about exactly these borders.</p>
<p>Three pairs are mixed up again and again. Say the difference in one sentence each. <code>git restore</code> brings back the content of files, <code>git reset</code> moves the branch. <code>git fetch</code> only fetches, <code>git pull</code> fetches and joins. <code>git diff</code> shows what is not yet in the box, <code>git diff --staged</code> what is already in it.</p>
''', kw=['command recall', 'cheat table', 'undo chooser'])

K.lesson('scenarios', 'Scenario questions with worked answers', f'''
<h3>The fire drill</h3>
<p>In an office there is a fire drill once a year. Everybody goes calmly down the stairs, somebody counts, and after ten minutes everyone is sitting at their desk again. It seems a little silly. But if it does burn one day, nobody has to think about which staircase it is. The feet know.</p>
<p>The following six cases are such drills. All of them will happen to you at some point, some perhaps next month. Read the heading, close your eyes and say what you would do. Then compare step by step.</p>
{steps('1. You committed to main instead of a feature branch, and have not pushed', [
    'The commit exists only locally, so rewriting is safe.',
    '<code>git branch feature/x</code> keeps a pointer to the commit.',
    '<code>git reset --hard HEAD~1</code> moves main back (no uncommitted work to lose, check git status first).',
    '<code>git switch feature/x</code> and continue. Main is clean, the commit lives on the branch.'])}
<p>The core of the first case is the second line. The branch is set as a second name on the commit before main is moved back. That is the climber&rsquo;s second rope. If you do it the other way round, the commit is still there but has no name, and you need the reflog.</p>
{steps('2. A bad commit was pushed to main and teammates have pulled it', [
    'Shared history must not be rewritten.',
    '<code>git revert &lt;id&gt;</code> creates a new commit that undoes it.',
    'Push it through a pull request so CI checks the revert too.',
    'For a merge commit, revert with <code>-m 1</code> to keep the main line.'])}
<p>Here the same mistake has been made, but others have already fetched it. That is why the answer is a completely different one. Say this reason aloud in a conversation. It is worth more than the command.</p>
{steps('3. git push is rejected with fetch first', [
    'Someone pushed commits you do not have, so your push is not a fast forward.',
    '<code>git pull --rebase</code> (or fetch then rebase) puts your commits on top.',
    'Fix conflicts if any, run the tests, then <code>git push</code>.',
    'Never use --force here, it would delete their commits.'])}
<p>The word rejected sounds like a reproach and is a protection. If Git had accepted your push, the other person&rsquo;s commit would have disappeared from the branch. So the message does not say &ldquo;you have done something wrong&rdquo;. It says &ldquo;somebody was here in the meantime, look first&rdquo;. In an exam the last line is the one that brings the marks: why not <code>--force</code>.</p>
{steps('4. The pipeline is green on the branch but red after merge', [
    'Two changes that each passed can break together (a semantic conflict).',
    'Run CI on the merge result: pull_request runs test the merge commit on GitHub, merged results pipelines do it on GitLab.',
    'Merge queues (GitHub) or merge trains (GitLab) test each change on top of the ones queued before it.',
    'Meanwhile revert the merge on main to get green again.'])}
<p>This case is popular in interviews, because it shows whether somebody has understood what a green tick really says. It says: this state was good. It says nothing about the state that arises when two good ones are put together. One person renames a function, another one uses it under the old name in a new place. Git sees no conflict, for the lines lie far apart. Only the tests on the joined version see it.</p>
{steps('5. QA reports the build they tested differs from production', [
    'Each environment rebuilt from source, so the bytes differ.',
    'Build once, upload the artifact, and promote that file through every environment.',
    'Name artifacts with the commit id and record the digest.',
    'Keep release builds in a release or package registry, not only in expiring artifacts.'])}
<p>In the fifth case the usual answer is &ldquo;but it is the same commit&rdquo;. It is, and nevertheless the result is different, because between Monday and Thursday a package in the outside world got a new version. Two cakes made from the same recipe on two days are two cakes. If you want the customer to receive the cake that was tasted, you have to deliver that cake.</p>
{steps('6. A secret was committed and pushed an hour ago', [
    'Rotate the secret immediately: assume it is leaked.',
    'Remove it from the code and add the file to .gitignore.',
    'If required, rewrite history with a tool such as git filter-repo and coordinate a force push, knowing clones may keep it.',
    'Add secret scanning in a pre-commit hook and in CI.'])}
<p>Pay attention to the order in the last case. The first step is not a Git command. Whoever begins with cleaning the history has left the door open for as long as it takes. First change the lock, then clean up.</p>
<h3>Draw while you speak</h3>
<p>In nearly every conversation there is a board or a sheet of paper. Use it. Three circles, two arrows and the word main say more than five sentences, and while you draw you win time for thinking. Draw the commits first, then the names, and then what moves. People make mistakes when they move the circles. In your drawing only ever move the names, and add new circles. If you find yourself rubbing out a circle, something in the thought is not right yet.</p>
<p>Try it with the third case. On top the branch on the server with one commit that you do not have. Below it your own with two. Now fetch, now rebase, now push. After the third arrow the sheet shows why Git refused at first and why it accepts now.</p>
<h3>How a good answer is built</h3>
<p>Compare two answers to the question &ldquo;What do you do if you have committed to the wrong branch?&rdquo;</p>
<p>The first: &ldquo;git reset hard.&rdquo; That is not wrong, but it stops where it gets interesting. The second: &ldquo;First I would look whether I have already pushed. If not, I set a new branch on the commit, move main back by one and carry on working on the new branch. Before the hard reset I look into git status, because uncommitted changes would be lost. If I have already pushed, I would take revert and pull the commit over with cherry-pick.&rdquo;</p>
<p>The second has four parts, and you can apply them to every question. Ask about the situation. Say the way. Name the danger. Give the other case. It takes forty seconds and shows more than ten commands learned by heart.</p>
<h3>A second example: the honest answer</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Trnava Dominik has an interview for a post as a tester. After twenty minutes he is asked how he would remove a large file from the whole history. He has never done this. He feels himself getting warm.</p>
<p>He says: &ldquo;I have not done that myself yet. I know that commits are not changed, so all of them from this file onwards would have to be written anew, and everybody would get new ids. So I would first ask whether it is really necessary, and then arrange a time with everyone. There is a tool for it, I would have to look up its name and read the instructions, and I would try it on a copy first.&rdquo;</p>
<p>The woman opposite nods and writes something down. The tool is called <code>git filter-repo</code>, and she tells him. What she wanted to know was something else: whether he would begin on a Friday evening on the real repository without asking anybody.</p>
<p>You will not know everything. Practise the sentence &ldquo;I have not done that yet, but I would proceed like this&rdquo; too. It is an answer, and often the best one in the whole conversation.</p>
''', kw=['scenario', 'wrong branch', 'pushed bad commit', 'rejected push', 'semantic conflict', 'merge queue', 'build once', 'leaked secret'])

K.lesson('yaml', 'Spot the bug: pipeline files', f'''
<h3>Find the mistake in the picture</h3>
<p>In many newspapers there is a puzzle with two pictures that look the same, and in the right one five details are wrong. If you simply stare, you find two of them. If you go through the picture in strips, from left to right and from top to bottom, you find all five.</p>
<p>It is the same with pipeline files. A mistake is hardly ever in a line that looks strange. It is in a line that is missing. And you can only see missing lines if you go through the file with a list in your hand.</p>
{note('In exams and reviews, read a pipeline file in this order: triggers, checkout or clone, versions, what each job needs from another job, what is kept, and what runs with which permissions.', 'tip')}
<p>Take these questions as strips. Cover the notes below each file, go through it once, and write down what you find.</p>
{file('bug-1.yml', """on:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v7
        with:
          python-version: 3.10
      - run: python -m pytest""", {8: 'Bug: no actions/checkout before this, so the runner has no code to test.', 10: 'Bug: unquoted 3.10 is read as the number 3.1. Write \'3.10\'.', 11: 'Bug: nothing installed pytest. A fresh Python has no pytest, so add pip install -r requirements.txt first.'})}
<p>The second mistake in this file is the nastiest, because everything looks right. <code>3.10</code> without quotation marks is a number for YAML, and the number 3.10 is the same as 3.1. So the machine looks for Python 3.1. With 3.13 this does not happen, and that is why people put it down to anything but the quotation marks. Make a habit of it: version numbers always go in quotation marks.</p>
{file('bug-2.yml', """jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - run: pytest --junitxml=report.xml
      - uses: actions/upload-artifact@v7
        with:
          name: report
          path: report.xml""", {10: 'Bug: no if: always(), so the report is lost exactly when tests fail.', 12: 'Bug: both matrix jobs upload the name report. The second upload fails. Use report-${{ matrix.os }}.'})}
<p>Here both mistakes only show up later. As long as the tests are green, the missing <code>if: always()</code> does not matter. On the day on which you need the report it is not there. So ask with every pipeline: what would I have in my hand if it went wrong right now?</p>
{file('bug-3.gitlab-ci.yml', """stages: [build, test]
build:
  stage: build
  script:
    - make dist
test:
  stage: test
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH
  script:
    - ./run-tests dist/app""", {5: 'Bug: no artifacts: paths, so dist/ is lost when the build job ends and the test job cannot find it.', 8: 'Bug: rules for merge requests and branches with no workflow:rules, so a push to a branch with an open MR creates two pipelines.'})}
<p>In the third file all the commands are right, and yet it cannot work. The first job builds something and gives it to nobody. Its machine is cleared away, with everything on it. If you have the sentence &ldquo;every machine begins empty&rdquo; in your head, you look for the handover between the jobs by yourself.</p>
<h3>Seven days, half an hour each</h3>
<p>If you have a week left, this is a way of dividing it up that does not tire you out.</p>
<ul><li>Day 1: the three thoughts from the first lesson, and drawing. A graph with a branch, a merge and a rebase, by hand on paper.</li><li>Day 2: the word cards, only the second heap.</li><li>Day 3: undoing. All six cases, aloud, with a clock.</li><li>Day 4: working together. Explain to somebody what happens between fetch and push. If nobody is there, tell the wall.</li><li>Day 5: GitHub Actions. Write a small workflow from memory, then compare.</li><li>Day 6: GitLab. The same task there, and the three false friends from chapter 8.2.</li><li>Day 7: only the mistakes of the last six days. Then stop, and go for a walk.</li></ul>
<p>The seventh day is the most important. What you could already do on the first day does not need to be repeated. Half an hour with your own mistakes is worth more than three hours with things that you already know, although the latter feels much better.</p>
<h3>A wrong belief: I have to know all the commands</h3>
<p>There are well over a hundred commands in Git, and people who have worked with it for twenty years look things up every week. What they do not have to look up is the picture: commits as beads on a string, names that point at them, a box between the folder and the history, machines that begin empty. With this picture every manual becomes readable. Without it even the best table does not help.</p>
<p>If you have read this course from the beginning, you have the picture. Check it with a last task. Explain to a person who has nothing to do with computers in three minutes why several people can work on the same thing without overwriting each other&rsquo;s work. Choose an everyday example, not one from this course. If the other person asks a sensible question at the end, you are ready.</p>
''', kw=['spot the bug', 'yaml debugging', 'missing checkout', 'unquoted version', 'artifact name clash', 'missing artifacts', 'duplicate pipelines'])

K.quiz('e', 'Which command shows staged changes?', ['git diff', 'git diff --staged', 'git log -p', 'git status -s'], 1, 'Staged.', 'Plain git diff shows unstaged changes.')
K.quiz('e', 'A branch in Git is', ['a copy of all files', 'a movable pointer to a commit', 'a folder', 'a server'], 1, 'Pointer.', 'Creating one is instant.')
K.quiz('e', 'Which file defines a GitLab pipeline?', ['.gitlab-ci.yml', 'pipeline.json', '.github/workflows/ci.yml', 'Jenkinsfile'], 0, 'Dot file.', 'At the repository root.')
K.quiz('m', 'You want to undo a pushed commit without rewriting history. Command?', ['git reset --hard', 'git revert', 'git commit --amend', 'git rebase -i'], 1, 'New commit.', 'revert adds an inverse commit.')
K.quiz('m', 'git merge feature when main has no new commits since the branch started produces', ['a merge commit', 'a fast forward', 'a conflict', 'a rebase'], 1, 'Straight line.', 'Unless --no-ff is used.')
K.quiz('m', 'Which is NOT a valid reason to use a cache instead of an artifact?', ['Speeding up pip installs', 'Passing the build to the test job', 'Reusing downloaded packages', 'Saving dependency download time'], 1, 'Results need artifacts.', 'Caches may be missing.')
K.quiz('m', 'In GitHub Actions, how do jobs run by default?', ['One after another', 'In parallel unless needs says otherwise', 'Only manually', 'In alphabetical order'], 1, 'Parallel.', 'needs creates order.')
K.quiz('m', 'In GitLab, which variable tells you the pipeline came from a schedule?', ['CI_COMMIT_BRANCH', 'CI_PIPELINE_SOURCE', 'CI_JOB_TOKEN', 'CI_DEFAULT_BRANCH'], 1, 'Source.', 'Its value is schedule.')
K.quiz('h', 'Which pair is correct?', ['reset --soft keeps changes staged, reset --hard discards them', 'reset --soft discards, --hard keeps', 'both keep changes', 'both discard'], 0, 'Soft is gentle.', '--mixed keeps them unstaged.')
K.quiz('h', 'A workflow uses third party actions by tag. What is the documented hardening?', ['Use @main', 'Pin each to a full commit SHA', 'Use @latest', 'Fork every action'], 1, 'Immutable reference.', 'Tags can be moved.')
K.quiz('h', 'QA wants yesterday\'s CI build in a nightly GitHub workflow. Which combination works?', ['actions/cache with the same key', 'permissions actions: read and gh run download with the run id', 'git pull the artifact', 'upload-artifact with overwrite'], 1, 'Other run.', 'Or download-artifact with github-token and run-id.')
K.quiz('x', 'Why is git pull --rebase preferred over git pull for a local feature branch that is not shared?', ['It is faster', 'It keeps your local commits on top of the remote ones with no merge commit noise', 'It cannot conflict', 'It pushes too'], 1, 'Linear history.', 'Safe because those commits are not shared yet.')

K.calc('e', 'Ahead 2, behind 0. After git push, how many commits does origin/main gain?', '2', 'Fast forward.',
       ['Ahead 2 means two commits only you have.', 'Behind 0 means the push is a fast forward.', eq('origin/main gains 2 commits')], check=2)
K.calc('e', 'How many hex digits in a full SHA-1 object id?', '40', '160 bits.',
       ['SHA-1 gives 160 bits.', '4 bits per hex digit.', eq('160 / 4 = 40')], check=40)
K.calc('m', 'git bisect over 64 commits. Worst case number of tests?', '6', 'Powers of two.',
       ['2⁶ = 64.', 'Each test halves the range.', eq('6 tests')], check=6)
K.calc('m', 'Matrix 4 operating systems × 3 versions with 2 excludes. Jobs?', '10', 'Product minus excludes.',
       ['4 × 3 = 12.', 'Minus 2 excluded.', eq('10 jobs')], check=10)
K.calc('m', 'GitLab stage mode: build stage jobs 3 and 8 minutes, test stage one job of 4 minutes. Total?', '12', 'Slowest per stage.',
       ['build stage: 8.', 'test stage: 4.', eq('8 + 4 = 12 minutes')], check=12)
K.calc('h', 'Same, but the test job needs only the 3 minute job. Total?', '8', 'Longest path.',
       ['test runs from 3 to 7.', 'The 8 minute job ends at 8.', eq('max(7, 8) = 8 minutes')], check=8)
K.calc('h', 'Artifact uploaded on day 0 with retention 14 on GitHub. Last whole day it is available?', '13', 'Strictly less than 14.',
       ['Available while day < 0 + 14.', 'Day 14 is excluded.', eq('day 13')], check=13)

T = K.topic(
    slug='exam-revision', topic='exam-revision', kind='revision',
    step=(9, 'Exam revision', 'git-revision', 'Revise Git and CI/CD by question type: command recall, scenarios, YAML bug hunts and certification style multiple choice.', 'All levels'),
    title='Exam revision: commands, scenarios and pipeline bug hunts', short='Exam revision', badge='9.1', minutes=50, added='2026-11-02',
    lead='Practise every question shape you will meet in exams, interviews and certifications: exact commands, what to run in a scenario, how to read a pipeline file for bugs, and quick multiple choice.',
    desc='How Git and CI/CD are examined, the twelve most asked ideas, a command recall table, an undo chooser, six scenario questions with worked answers, three buggy pipeline files explained, a mock quiz and quick numericals.',
    summary='Exam and interview style questions on Git and CI/CD with worked answers, a command table and pipeline bug hunts.',
    keywords=['exam', 'revision', 'interview', 'certification', 'scenarios', 'command table', 'spot the bug', 'mock quiz'],
    recap='')
