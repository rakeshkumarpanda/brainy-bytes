# Chapter 4.2: team workflows. GitHub flow, Gitflow, trunk based development, forking workflow, pull requests and
# merge requests, code review, merge methods on GitHub and GitLab, branch protection, CODEOWNERS, conventional commits.
# Sources: GitHub docs (about protected branches, about merge methods, about code owners), GitLab docs (protected
# branches, merge methods, auto merge and Pipelines must succeed, Code Owners), nvie.com "A successful Git branching
# model" (2010, with the 2020 note), trunkbaseddevelopment.com, conventionalcommits.org 1.0.0.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file, devqa

K = Kit()

K.lesson('models', 'Four branching workflows', f'''
<h3>Who may write on the blackboard</h3>
<p>In a school office there is one blackboard with the timetable for the whole school. Everyone looks at it, and so everyone has to be able to rely on it. If each of the thirty teachers wiped and wrote whenever they liked, nobody could teach by it. So the school makes an agreement. In a small village school it is enough to say that whoever changes something tells the others. In a large school there is a draft on paper, a person who checks it, and one day a week on which it is transferred to the board.</p>
<p>Neither of the two is better. The village school would suffocate under the procedure of the large one, and the large one would sink into chaos with that of the village school.</p>
<p>A workflow is such an agreement for branches. Git itself prescribes nothing. It only offers branches and merges. The team has to decide which branches live for a long time, where a new piece of work starts, who looks at it and how it gets back to main. If nobody decides, each person has their own habit, and after a few months nobody can say what is in main at the moment.</p>
{viz('flows')}
<p>Choose one of the four in the animation and step through it. Each row is a branch, and time runs to the right. Begin with GitHub flow, for it is the simplest. There are only two rows. A branch leaves main, gets a commit, then a pull request with automatic tests, then corrections after the review, and then it goes back to main and is delivered.</p>
<p>After that choose Gitflow, and look how much more there is. Five rows, and a feature has to travel through develop and a release branch until it arrives in main. In return, main shows only delivered versions, and a hotfix can start from there at any time without anything half finished coming along.</p>
{table(['Workflow', 'Long lived branches', 'Best for', 'Main risk'], [
    ['GitHub flow', 'main only', 'web apps that deploy often', 'needs good CI, because main must always work'],
    ['Gitflow', 'main and develop', 'products with numbered, scheduled releases and several supported versions', 'many branches and slow, painful merges'],
    ['Trunk based', 'main (the trunk)', 'teams with strong automated tests who merge at least daily', 'unfinished work must hide behind feature flags'],
    ['Forking', 'your fork plus the original (upstream)', 'open source, where outsiders cannot push', 'keeping the fork in sync']])}
<h3>Which one suits us</h3>
<p>Three questions lead to the answer more reliably than any discussion of taste.</p>
<p>How often do we deliver? A website can be renewed ten times a day. A program that is installed on machines in a factory perhaps twice a year. The rarer the delivery, the more sense it makes to have a separate place where a version ripens.</p>
<p>How many versions do we have to look after at the same time? If all users always see the newest state, one long lived branch is enough. If one customer has version 3 and another version 5, and both get repairs, then you need a branch for each of them.</p>
<p>How good are our automatic tests? Trunk based work means that everybody brings small pieces into main every day. That is wonderful if a machine finds out within ten minutes that something has broken. Without this machine it is reckless.</p>
{note('Gitflow was published by Vincent Driessen in 2010. In 2020 he added a note to the article saying that for software delivered continuously, such as web apps, a simpler workflow like GitHub flow is usually a better fit. Gitflow still suits software with explicit versions.', 'exam')}
<p>What is worth noticing in this story is that somebody publicly put his own famous proposal in its place ten years later. Many teams had adopted Gitflow because it was well described and looked thorough, not because it suited them.</p>
{sh('Forking workflow: keep your fork in sync', """git remote add upstream https://github.com/ORIGINAL/calc-app.git
git fetch upstream
git switch main
git merge --ff-only upstream/main
git push origin main""")}
<p>The last workflow, with a fork, is meant for projects in which strangers take part. You cannot give everyone in the world the right to write. So everybody works in a copy of their own and asks for their change to be taken over. The five lines keep your copy up to date. The <code>--ff-only</code> in the fourth is a safeguard. It refuses if you have accidentally made a commit on main of your fork, and then you notice it immediately and not weeks later.</p>
<h3>A second example: eleven volunteers and an app</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Aveiro eleven volunteers look after an app that shows where food can be handed in and collected. At the beginning they had read a good guide and set up everything that was in it: main, develop, release branches. After half a year Rui drew on a sheet of paper what a single corrected word had to go through. A branch from develop, a merge into develop, waiting for the next release branch, a merge into main, a merge back into develop. It took nine days until the corrected opening time was visible.</p>
<p>They asked themselves the three questions. Delivery was possible at any time, for it was a website. There was only one version. The automatic tests were few, but there were some.</p>
<p>They deleted develop. From now on there was only main and short branches. The same correction took forty minutes the next time, and most of that was waiting until somebody had looked at it. In return, they had to learn something new: main now always had to work, and so they invested two weekends in better tests. A simpler procedure had not saved them the care. It had moved it to a place where a machine could help.</p>
''', kw=['workflow', 'GitHub flow', 'Gitflow', 'trunk based development', 'feature flags', 'forking workflow', 'upstream', 'develop branch', 'release branch', 'hotfix'])

K.lesson('pr', 'Pull requests and merge requests', f'''
<h3>The second pair of eyes</h3>
<p>In a pharmacy a second person checks each prepared mixture before it goes over the counter. Not because the first one is thought to be careless. Everyone overlooks something at some point, and least of all does one see one&rsquo;s own mistakes. Both sign.</p>
<p>A pull request is this counter. You have prepared something on your branch and now ask: please have a look, and if it is good, take it into main. On GitLab the same thing is called a merge request, and that name describes better what happens. Behind it there is no command of Git. It is a page on the server, on which the change, the discussion and the results of the tests are gathered in one place.</p>
{flow(('Push the branch', 'git push -u origin feature/percent'),
      ('Open the PR or MR', 'title, description, linked issue, reviewers'),
      ('CI runs', 'the pipeline result appears as a status check on the page'),
      ('Review', 'comments on lines, change requests, approvals'),
      ('Fix and push again', 'the PR updates itself and CI runs again'),
      ('Merge', 'with the method the project allows, then delete the branch'))}
<p>The fifth step is the one that surprises beginners pleasantly. You do not have to open anything again. The request belongs to the branch and not to a single commit. When you push again, the page shows the new state, and the tests run once more.</p>
<h3>What makes a good request</h3>
<p>A request that nobody feels like reading is not read carefully. Many teams have the same experience: with two hundred changed lines, reviewers find mistakes. With two thousand they write &ldquo;looks good&rdquo;. So the most important kindness you can show the other person is a small request.</p>
<p>The second is a description that answers three questions. What is different now. Why is it necessary. How can I see that it works. Three sentences are often enough. A picture helps when something visible has changed.</p>
{devqa('<p>Keep the PR small and focused, write what changed and why, link the issue, and make CI green before asking for review. Answer every comment, by changing code or explaining.</p>',
       '<p>Read the description for what to test, pull the branch or download the build artifact from its pipeline, test on a test environment, and add test cases for the edge cases you found. A green pipeline is necessary, not sufficient.</p>',
       'A pull request, seen by Dev and by QA')}
<h3>Three buttons, three histories</h3>
<p>When everything is approved, the page offers you a button, and in the small menu next to it there are several ways. They differ in what main will look like afterwards.</p>
{table(['GitHub merge button', 'GitLab merge method', 'Resulting history'], [
    ['Create a merge commit', 'Merge commit', 'all branch commits plus a merge commit, the same as git merge --no-ff'],
    ['Squash and merge', 'Squash commits option (with the merge commit methods a merge commit is added too)', 'one new commit holding the whole change'],
    ['Rebase and merge', 'Fast-forward merge', 'the branch commits replayed on top, straight line, no merge commit'],
    ['(no equivalent)', 'Merge commit with semi-linear history', 'merge commit, but only allowed when the branch is already rebased on the target']])}
<p>Imagine your branch has five commits, among them &ldquo;try something&rdquo; and &ldquo;fix again&rdquo;. With a merge commit all five arrive in main, plus the bubble that holds them together. With squash only one arrives, with everything in it. With rebase all five arrive, but in a row and without a bubble.</p>
<p>Many teams choose squash, since then main reads like a list of finished works: one line per request. The price is that the small steps are no longer visible there. If the individual commits are carefully made and each has its reason, it is a pity to melt them down. If they are called &ldquo;WIP&rdquo; and &ldquo;WIP 2&rdquo;, nobody will miss them.</p>
{note('Squash and merge makes main easy to read, but the branch commits do not appear on main. If someone keeps working on the old branch afterwards, Git does not know those commits were merged and conflicts follow. Start a fresh branch after a squash merge.', 'warn')}
<p>This warning describes a real everyday trap. After the merge you carry on working on the same branch, because you are just in the flow. In the next request all the old changes suddenly turn up again, and there are conflicts with your own work. Git knows the five old commits and the one new one, and it cannot see that they contain the same thing. Make it a habit: merged means finished. For the next thing there is a new branch.</p>
<h3>A second example: thirty one files and an empty description</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a small insurance office in Kortrijk two people write the page on which customers report a claim. Thibault opens a request. The title is &ldquo;Update form&rdquo;. The description is empty. Thirty one files are changed.</p>
<p>Nele has half an hour before her next appointment. She scrolls through the list and sees renamed files, moved blocks, new texts and somewhere in between a change to the calculation. She does not know where to begin. She writes &ldquo;Looks fine to me&rdquo; and feels bad about it. Two days later the form does not accept any postcodes that begin with a zero.</p>
<p>The next time Thibault makes three requests out of it. The first only renames files and says so. Nele looks through it in two minutes. The second changes the texts and contains a picture of the page before and after. The third changes the check of the postcode, in one file, with four lines, and in the description it says: &ldquo;Postcodes from the neighbouring countries were refused. To try it out, enter 02625.&rdquo;</p>
<p>With the third one Nele has a question at once: what happens with letters, as in the Netherlands? Thibault had not thought of that. It was the same person who read both times, with the same half hour. The difference lay in what had been put in front of her.</p>
<h3>Drafts, and asking early</h3>
<p>Both platforms know a request that is marked as a draft. It says: I am not finished yet, but you may already have a look. This is useful if you are not sure whether the direction is right. It is much easier to hear on the first day that somebody has already built something similar than on the eighth. Automatic tests run on drafts as well, so you also learn early whether something breaks elsewhere.</p>
''', kw=['pull request', 'merge request', 'code review', 'status check', 'squash and merge', 'rebase and merge', 'merge commit', 'fast-forward merge', 'semi-linear history'])

K.lesson('protect', 'Protect main: branch rules and code owners', f'''
<h3>The barrier instead of the sign</h3>
<p>At the entrance to a pedestrian zone there is a sign: no driving before ten o&rsquo;clock. Most people keep to it. But somebody is always in a hurry, and somebody else is there for the first time and has not seen the sign. So at some point the town installs a bollard that goes down at the right time. It is not a sign of mistrust. It takes the decision away from people in a hurry.</p>
<p>&ldquo;We never push to main directly&rdquo; is a sign. It is correct, and one evening it is forgotten. The bollard is called branch protection. The server then refuses every push to main that does not come through an approved request.</p>
{table(['Rule', 'GitHub (Settings, Branches or Rules)', 'GitLab (Settings, Repository, Protected branches)'], [
    ['No direct pushes', 'Require a pull request before merging', 'Allowed to push and merge: No one'],
    ['Reviews', 'Required approvals, require review from Code Owners', 'Approval rules, Require approval from code owners (Premium)'],
    ['Tests must pass', 'Require status checks to pass, pick the CI jobs', 'Settings, Merge requests, Merge checks: Pipelines must succeed'],
    ['No history rewrites', 'Force pushes are blocked by default in a rule', 'Allowed to force push: off'],
    ['No deleting the branch', 'Deletions are blocked by default in a rule', 'A protected branch cannot be deleted with git push, only by a Maintainer in the UI or API'],
    ['Straight history', 'Require linear history', 'Merge method: Fast-forward merge']])}
<p>Do not switch everything on at once. For a team of three, two rules are usually enough to begin with: no direct pushes, and the tests have to be green. The number of required approvals follows when there are enough people who can approve. A rule that demands two approvals in a team of two leads to nothing moving when somebody is on holiday. Then people look for ways around it, and a rule that everybody goes around is worse than none.</p>
<h3>Who has to look at what</h3>
<p>If the pipes in the house are rebuilt, a plumber should have a look and not the painter. In a project the file <code>CODEOWNERS</code> settles this. In it stands which people are responsible for which files, and the server asks them automatically when one of these files is changed.</p>
{file('.github/CODEOWNERS', """# Default owners for everything
*                 @OWNER/maintainers
# Python code
*.py              @OWNER/backend
# The pipelines need a CI owner to approve
/.github/workflows/ @OWNER/ci-team
/.gitlab-ci.yml     @OWNER/ci-team
# Protect this file itself
/.github/CODEOWNERS @OWNER""", {2: 'The first rule matches every file.', 4: 'The last matching pattern wins, so a .py file goes to backend, not maintainers.', 6: 'Changes to pipelines can leak secrets or skip tests, so they get their own reviewers.', 9: 'GitHub recommends owning the CODEOWNERS file itself, otherwise anyone could remove themselves from review.'}, lang='text')}
<p>The rule known from <code>.gitignore</code> applies here again, the last matching line wins. So the general line comes first and the special ones after it. The lines for the pipelines deserve particular attention. Whoever may change the pipeline could switch off the tests, or have passwords printed out. That is why such a change should always be seen by someone who knows about it.</p>
{note('If your branch rule requires a status check called unit-tests, the job name in the workflow must stay unit-tests. Renaming the job makes the required check wait forever. GitHub also advises keeping job names unique across workflows for this reason.', 'warn')}
<p>The error described here looks harmless and is unpleasant. Somebody gives a job a nicer name. From then on every request waits for a check that is never going to come, and there is no red cross but only a yellow dot that does not move. If a request hangs like this, first compare the names.</p>
<h3>When the queue gets long</h3>
<p>In a large team there is one more problem that a protection rule alone does not solve. Two requests are both green. Each was tested against the main of this morning. The first is merged. Now main is different, and the second one was never tested together with the first. You remember the renamed function from chapter 2.2: no conflict, and nevertheless it is broken.</p>
<p>One solution is to demand that every branch is brought up to date before the merge. In a team with forty requests a day this means that everybody waits for everybody. That is why GitHub offers a merge queue and GitLab merge trains. The requests line up like cars at a car wash. The server takes the first one, puts it on main for a trial, puts the second on top of the first, and tests these combinations. If one of them fails, it leaves the queue, and the others move up. For a team of five you will not need this. It is good to know it exists before you invent something of your own.</p>
''', kw=['branch protection', 'protected branch', 'required status checks', 'pipelines must succeed', 'required approvals', 'CODEOWNERS', 'code owners', 'linear history', 'force push', 'rulesets'])

K.lesson('commits', 'Good commit messages and Conventional Commits', f'''
<h3>The note on the fuse box</h3>
<p>When an electrician installs a new fuse, they can write &ldquo;new fuse&rdquo; next to it. Anyone can see that. Or they write &ldquo;Kitchen on its own fuse, because oven and kettle together tripped the old one&rdquo;. Whoever stands in front of it with a torch in five years knows what they may change.</p>
<p>You have already met the good commit message in chapter 1.2. Here it is about the next step. If all messages in a team have the same form, a machine can read them too.</p>
<p>The agreement for this is called Conventional Commits. In front of the summary stands a word that says what kind of change it is. <code>fix</code> for a repair, <code>feat</code> for something new. In brackets you may add which part is concerned. If something changes on which others rely, an exclamation mark is added.</p>
{table(['Message', 'Meaning', 'Semver effect'], [
    ['<code>fix(calc): handle divide by zero</code>', 'a bug fix', 'PATCH'],
    ['<code>feat(calc): add percent()</code>', 'a new feature', 'MINOR'],
    ['<code>feat!: drop Python 3.9</code> or a footer <code>BREAKING CHANGE: ...</code>', 'a breaking change', 'MAJOR'],
    ['<code>docs:</code>, <code>test:</code>, <code>ci:</code>, <code>refactor:</code>, <code>chore:</code>', 'allowed extra types', 'none by default']])}
<p>Do you recognise the third column? These are the three numbers from chapter 3.2. If all commits since the last version are only repairs, the last number goes up. If there is something new among them, the middle one does. If there is an exclamation mark somewhere, the first one goes up. A program can therefore read off the next version number and at the same time write the list of changes for the users. Nobody has to sit there on the day of the release and remember what was done in the past six weeks.</p>
{scene('release notes from history', '<p>Projects such as Angular adopted structured commit messages so that changelogs could be generated from Git history, and that convention grew into the Conventional Commits specification. Release tools read the messages since the last tag, pick the next version and write the release notes, which is why a CI job often checks message format on every pull request.</p>')}
<h3>A second example: the list that nobody wanted to write</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Fatou Diallo and four colleagues in Liège develop a program for bicycle repair shops. Once a month there is a new version, and each time somebody has to write what is new. It takes half a day. Each time something is missing, and a customer finds out by himself that a button has moved.</p>
<p>They agree on the prefixes. For the first two weeks it is annoying, because everyone forgets them. Then they let a small check run at each request that refuses if the first word is not one of the agreed ones. After a month nobody thinks about it any more.</p>
<p>On the day of the next release a program collects all the lines with <code>feat</code> and <code>fix</code>. The list has nineteen entries. Fatou goes through it, deletes three that are of no interest to customers, and phrases four of them more simply. That takes twenty minutes. The machine did the collecting, and the human being did the part that requires knowing who is going to read it.</p>
<p>There was a second effect that nobody had planned. Whoever has to decide whether a change is a <code>fix</code> or a <code>feat</code> sometimes notices that it is both. Then it is better to make two commits.</p>
{ladder(
    '<p>A workflow is the team agreement on how branches are used. Pull requests are where code is checked by people and by CI before it reaches main.</p>',
    '<p>GitHub flow keeps one long lived branch, Gitflow two, trunk based development merges small changes daily. Branch protection turns the rules into server checks: reviews, required status checks, no force pushes.</p>',
    '<p>Merge methods change the shape of main: merge commits keep context, squash gives one commit per PR, rebase or fast forward gives a straight line. Merge queues (GitHub) and merge trains (GitLab) test each change against the result of the ones queued before it.</p>',
    '<p>The DORA research programme links short lived branches, trunk based development and fast feedback from CI to better delivery performance. Supply chain frameworks such as SLSA go further: they ask that releases are built by a hosted CI platform, not on a laptop, and that the build produces signed provenance saying which commit it came from.</p>')}
<p>The fourth box mentions research on what distinguishes teams that deliver often and reliably. One of the results fits everything in this chapter: the branches of such teams are short lived. Small pieces, looked at soon and tested soon, are easier for everyone involved, for the author, for the reader and for the machine.</p>
<h3>A wrong belief: the review is there to find mistakes</h3>
<p>It finds some, and that is good. But most of the plain mistakes are found by tests, faster and without getting tired. What a second person does that no machine can do is something else. They ask: do we need this at all? Does something similar already exist? Will I still understand this in a year? And afterwards there are two people who know the place. When one of them is on holiday, the other can help. Even a request in which nothing is found has therefore served its purpose.</p>
<p>A few habits make the conversation pleasant. Ask instead of ordering: &ldquo;What happens if the list is empty?&rdquo; gets further than &ldquo;Wrong&rdquo;. Say whether something has to be changed or is only a suggestion. And if a thread has gone back and forth four times, phone each other.</p>
<h3>What you should take with you</h3>
<ul><li>Git prescribes no workflow. The right one follows from how often you deliver, how many versions you look after and how good your tests are.</li><li>A pull request is a page on the server that brings together the change, the discussion and the tests.</li><li>Small requests with a clear description are really read.</li><li>Protection rules make a promise into something the server watches over.</li><li>With uniform prefixes a program can work out the version number and the list of changes.</li></ul>
<p>Something for today: look at any open source project that you use, and there at three closed pull requests. For each one ask how many lines it has, whether the description says why, and what the reviewer asked. Then write down the one habit you would like to take over for yourself.</p>
''', kw=['commit message', 'imperative', 'Conventional Commits', 'feat', 'fix', 'BREAKING CHANGE', 'changelog', 'merge queue', 'merge train'])

K.quiz('e', 'In GitHub flow, how many long lived branches are there?', ['One, main', 'Two, main and develop', 'One per developer', 'None'], 0, 'Simple.', 'Short feature branches merge into main through pull requests.')
K.quiz('e', 'What does GitLab call a pull request?', ['Push request', 'Merge request', 'Change list', 'Patch set'], 1, 'Same idea.', 'MR on GitLab, PR on GitHub.')
K.quiz('e', 'Is a pull request a feature of Git itself?', ['Yes, git pull-request', 'No, it is a feature of the hosting server', 'Only in Git 3', 'Only for forks'], 1, 'Server side.', 'git request-pull exists but only prints a summary for email.')
K.quiz('m', 'Which workflow keeps a develop branch next to main?', ['GitHub flow', 'Gitflow', 'Trunk based', 'Forking'], 1, 'Two long lived.', 'develop collects the next release.')
K.quiz('m', 'Trunk based teams merge unfinished features into main. How do users not see them?', ['They do not merge them', 'Feature flags switch the code off', 'They use tags', 'They revert every night'], 1, 'Switches.', 'The code ships dark and is turned on later.')
K.quiz('m', 'Which GitHub merge button turns the whole branch into one commit on main?', ['Create a merge commit', 'Squash and merge', 'Rebase and merge', 'Fast forward'], 1, 'Squash.', 'One commit per pull request.')
K.quiz('m', 'In a CODEOWNERS file, two patterns match a file. Which owners are used?', ['The first match', 'The last match', 'Both', 'None'], 1, 'Like .gitignore.', 'Later patterns take precedence.')
K.quiz('h', 'Where do you require a green pipeline before merging on GitLab?', ['.gitlab-ci.yml', 'Settings, Merge requests, Merge checks, Pipelines must succeed', 'Protected tags', 'Runners page'], 1, 'Merge checks.', 'Combined with protected branches, nothing untested reaches main.')
K.quiz('h', 'Which commit message produces a MAJOR bump under Conventional Commits?', ['fix: typo', 'feat: add export', 'feat!: remove the v1 API', 'docs: update'], 2, 'The bang.', '! after the type, or a BREAKING CHANGE footer.')
K.quiz('x', 'A required status check named unit-tests never reports after you renamed the job to tests. Why?', ['GitHub is down', 'The rule waits for a check called unit-tests, which no job reports any more', 'Branch protection was deleted', 'The cache expired'], 1, 'Names must match.', 'Update the rule or keep the old job name.')

K.calc('e', 'Commits since v1.4.0: fix, docs, fix. What is the next version, written without dots (1.4.1 is 141)?', '141', 'Only fixes.',
       ['fix gives PATCH, docs gives nothing.', 'The highest bump is PATCH.', eq('1.4.0 to 1.4.1, written 141')], check=141)
K.calc('e', 'Commits since v1.4.0: fix, feat, docs. Next version without dots?', '150', 'feat beats fix.',
       ['The highest bump is MINOR from feat.', 'MINOR up, PATCH to 0.', eq('1.5.0, written 150')], check=150)
K.calc('m', 'Commits since v2.3.1: feat, fix, feat!. Next version without dots?', '300', 'The bang wins.',
       ['feat! is a breaking change.', 'MAJOR up, the rest to 0.', eq('3.0.0, written 300')], check=300)
K.calc('m', 'A PR has 7 commits. How many new commits land on main with Squash and merge?', '1', 'Squash.',
       ['Squash combines all changes.', 'It creates one new commit on main.', eq('1 commit')], check=1)
K.calc('m', 'A PR has 7 commits and main has moved. How many new commits land on main with Create a merge commit?', '8', 'Branch plus merge.',
       ['All 7 branch commits become reachable from main.', 'One merge commit joins the lines.', eq('7 + 1 = 8')], check=8)
K.calc('h', 'CODEOWNERS: "* @a", "*.py @b", "/tests/ @c". Who owns tests/test_calc.py? Answer 1 for a, 2 for b, 3 for c.', '3', 'Last match wins.',
       ['* matches: owner a.', '*.py matches: owner b.', eq('/tests/ matches last: owner c, answer 3')], check=3)

K.must('Workflows', 'GitHub flow: main plus short branches. Gitflow: main plus develop, release and hotfix branches. Trunk based: merge small changes daily behind feature flags. Forking: push to your fork, PR upstream.')
K.must('PR and MR', 'Server pages that show the diff, run CI and collect reviews before a merge. Keep them small.')
K.must('Merge methods', 'Merge commit keeps the branch, squash gives one commit, rebase or fast forward gives a straight line.')
K.must('Protect main', 'Require PRs, approvals and passing status checks (GitHub) or Pipelines must succeed (GitLab). Block force pushes and deletes.')
K.must('CODEOWNERS and messages', 'CODEOWNERS: last match wins, owners auto requested. Conventional Commits: fix PATCH, feat MINOR, ! or BREAKING CHANGE MAJOR.')

T = K.topic(
    slug='workflows', topic='workflows', step=(4, 'Remotes and teamwork', 'git-team', 'Share work through GitHub and GitLab: clone, fetch, pull and push, pick a branching workflow, review through pull requests, and use the power tools teams rely on.', 'Intermediate'),
    title='Team workflows, pull requests and branch protection', short='Team workflows', badge='4.2', minutes=50, added='2026-11-02',
    lead='How real teams use branches: GitHub flow, Gitflow, trunk based and forking, how pull requests and merge requests work, which merge button to press, and how to make the server enforce the rules.',
    desc='GitHub flow, Gitflow, trunk based development and feature flags, forking workflow and upstream sync, pull requests and merge requests, code review from the Dev and QA sides, GitHub and GitLab merge methods, branch protection and Pipelines must succeed, CODEOWNERS, commit message style and Conventional Commits.',
    summary='Branching workflows, PRs and MRs, merge methods, branch protection, CODEOWNERS and Conventional Commits.',
    keywords=['github flow', 'gitflow', 'trunk based', 'pull request', 'merge request', 'branch protection', 'codeowners', 'conventional commits'],
    recap='<p>Agree a workflow, send every change through a reviewed pull request, let the server enforce reviews and green pipelines, and write messages that tools can read.</p>')
