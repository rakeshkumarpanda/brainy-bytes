# Chapter 4.3: power tools. git bisect (manual and run), git worktree, submodules, hooks (client and server,
# core.hooksPath, --no-verify, the pre-commit framework), git grep, sparse checkout, signing commits and tags with SSH or
# GPG, git archive. Sources: Pro Git 7.5, 7.10, 7.11, 8.3, git-bisect, git-worktree, git-submodule, githooks,
# git-sparse-checkout, git-commit -S manuals, actions/checkout README (submodules input). Terminal output was captured
# from real runs with Git 2.43. The xz utils facts come from the public reports on CVE-2024-3094.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file

K = Kit()

K.lesson('bisect', 'git bisect: find the commit that broke it', f'''
<h3>The burnt out fairy light</h3>
<p>A chain of lights with sixteen bulbs hangs on the balcony. It is of the old kind: from the broken bulb onwards everything is dark. If you check from the front, you may need sixteen attempts. A clever person goes to the middle. Is there still current at the eighth bulb? Yes, so the fault is behind it. Then the twelfth. No, so it lies between nine and twelve. Then the tenth. After four checks at most the bulb has been found.</p>
<p>With a history of commits it is the same. In the summer the program worked, today it does not, and in between lie perhaps five hundred commits. Somewhere one of them broke it. Before it all are good, after it all are bad. This is exactly the condition under which you may halve.</p>
<p><code>git bisect</code> does the halving for you. You say which commit is bad and which was still good. Git goes to the one in the middle. You try it out and answer with one word. After that Git goes to the middle of the rest.</p>
{viz('bisect')}
<p>In the animation the first slider sets how many commits there are and the second which one really broke it. Git does not know the second number. Step through the example with 32 commits, of which number 21 is the guilty one. With each test half of the suspects disappears, and after five steps one is left.</p>
<p>Then set the first slider to 64. You have twice as many commits, and just one more test is added. This is the astonishing thing about halving. For a thousand commits ten tests are enough, for a million twenty.</p>
{sh('Bisect by hand', """git bisect start
git bisect bad              # the current commit is broken
git bisect good v1.0        # this tag was fine
# Git checks out a commit in the middle. Test it, then say:
git bisect good             # or: git bisect bad, or: git bisect skip
# repeat until Git prints the first bad commit
git bisect reset            # go back to where you started""")}
<p>Let us go through the lines. <code>start</code> begins the search. <code>bad</code> without anything behind it means the present state. <code>good v1.0</code> names one at which everything was still fine. Now Git takes over and puts a commit from the middle into your folder. You start the program, look, and type <code>good</code> or <code>bad</code>. If a commit cannot be tried out, for example because it does not start at all, you say <code>skip</code>. At the end Git names the first bad commit, and <code>reset</code> takes you back to where you were. The last line is easily forgotten, and then you wonder why you are standing on an old commit.</p>
<h3>Let the computer answer</h3>
<p>If a short script can find out whether everything is in order, you do not even have to sit there.</p>
{sh('Let a script do the testing', """git bisect start HEAD v1.0
git bisect run sh test.sh""", """Bisecting: 7 revisions left to test after this (roughly 3 steps)
[9826dda] change 8
running 'sh' 'test.sh'
Bisecting: 3 revisions left to test after this (roughly 2 steps)
...
f026a7d2dc1f0bcf5a9028611556ac4bb588dea5 is the first bad commit
    change 11
bisect found first bad commit""", 'Real output, shortened: 4 tests for 15 commits')}
<p>Git puts out each commit, starts the script and looks at its exit code. This is a number with which each program tells the system how it went. Zero means everything all right, any other number means a problem.</p>
{table(['Exit code of the script', 'Meaning for bisect run'], [
    ['0', 'good'], ['1 to 127, except 125', 'bad'], ['125', 'cannot test this commit, skip it'], ['above 127', 'stop bisecting']])}
<p>The number 125 is a small stroke of genius. It says: I cannot judge this commit, take one next to it. Without this answer a commit that merely does not start would be taken for the guilty one.</p>
<p>In the output you see fifteen commits, and four tests were enough. The result names the commit, and with <code>git show</code> you see what was changed in it. Often this is only a handful of lines, and the cause catches your eye at once.</p>
{note('Bisect works best when every commit builds and passes tests on its own. Huge commits that mix many changes also make the answer less useful. This is one more reason for small, atomic commits.', 'tip')}
<h3>A second example: the slow search in the library catalogue</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The catalogue of a town library in Jönköping has become slow. In August a search took half a second, in November four. Nobody noticed on which day it happened, because it did not break. It only became slower. Three hundred and forty commits lie in between.</p>
<p>Elsa writes a script of six lines. It starts the catalogue, searches for the word &ldquo;sea&rdquo;, measures the time and ends with 0 if it took less than one second, otherwise with 1. If the catalogue does not start, it ends with 125. Then she types <code>git bisect run</code> and goes to lunch.</p>
<p>When she comes back, the answer is there after nine tests. The commit is called &ldquo;Show number of available copies in result list&rdquo;. For each hit the program now asked the database separately how many copies were there. With ten hits nobody notices. With four hundred you do.</p>
<p>The interesting thing is what Elsa did not have to do. She did not have to have a suspicion. In the meeting before, three people had been sure that the new server was to blame. The halving does not listen to opinions. It only needs a question that can be answered with yes or no, and &ldquo;faster than one second&rdquo; is such a question.</p>
<h3>When the halving goes wrong</h3>
<p>Bisect trusts your answers completely. If you say <code>good</code> once where <code>bad</code> would have been right, it searches in the wrong half, and at the end it names an innocent commit with great certainty. If the result seems impossible, for example a change to a text that cannot have anything to do with it, then take the answer back rather than believe it. <code>git bisect log</code> shows all your answers so far. You can save them in a file, delete the wrong line and play them back with <code>git bisect replay</code>.</p>
<p>The second cause of wrong results is faults that appear only sometimes. If a test fails in one of five runs, a single run says little. In this case the script should repeat the test several times and answer <code>good</code> only when all the runs went well.</p>
<p>The third is that there are two causes. Bisect finds one place at which good turns into bad. If the program was repaired in between and broke again later for another reason, you have to narrow the range in which you search first.</p>
''', kw=['git bisect', 'bisect run', 'binary search', 'first bad commit', 'bisect skip', 'exit code 125', 'regression'])

K.lesson('worktree', 'worktree and submodules', f'''
<h3>Two desks in the same room</h3>
<p>You are in the middle of your tax return. Papers lie all over the desk, sorted into small piles that only you understand. Now your daughter comes with a form that has to be filled in at once. You could clear the desk. You could also use the small table by the window. It stands in the same room, the same filing cabinet is behind you, and the piles stay as they are.</p>
<p><code>git worktree</code> puts up a second table. You get a second folder in which another branch is open. Both folders use the same history, so nothing is copied twice, and a commit you make in one is immediately visible in the other.</p>
{sh('A second folder for a hotfix', """git worktree add ../hotfix -b hotfix v1.0
git worktree list
# when done
git worktree remove ../hotfix""", """Preparing worktree (new branch 'hotfix')
HEAD is now at 45a81bb change 1
/work/calc-app  cac7ede [main]
/work/hotfix    45a81bb [hotfix]""", 'Real output, paths shortened')}
<p>The first line creates the folder <code>../hotfix</code> next to your project, with a new branch that starts at version 1.0. The list shows both folders and on which branch each one stands. When the work is done, you remove the folder, and the commits remain.</p>
{note('A branch can be checked out in only one worktree at a time. All worktrees share the same .git objects, so a commit made in one is visible in the others at once.', 'tip')}
<p>You already know another way out of this situation, the stash. The difference is the time. For ten minutes the stash is quicker. If a long test run is going on in the first folder that needs these files, or if the urgent matter takes two days, the second table is better. Many people who have several AI helpers working on one project at the same time also use it, one folder for each of them, so that they do not get in each other&rsquo;s way.</p>
<h3>A project inside the project</h3>
<p>Now for something different that often gets mixed up with it. Your project needs a library that another team maintains in a repository of its own. You want to have it in your folder, but in one certain version, and you do not want to copy its files into your history.</p>
<p>A submodule does this. Imagine a cookbook in which it says at one place: &ldquo;For the dough see the book of my sister, third edition, page 40&rdquo;. The dough itself is not in it. There is only a reference, and it is an exact one.</p>
{file('.gitmodules', """[submodule "libs/shared"]
	path = libs/shared
	url = https://github.com/OWNER/shared.git""", {2: 'Where the other repository appears in your working tree.', 3: 'Where to clone it from. The exact commit is stored in the parent commit, not here.'}, lang='text')}
<p>In this small file stand only the path and the address. Which commit is meant is stored in the parent project itself, as an entry in the folder. If your sister publishes a fourth edition, nothing changes in your book until you change the reference. This is the advantage, for nobody can break your project overnight. And it is the disadvantage, for repairs do not arrive by themselves either.</p>
{fxs(
    fx('Add and clone', '<code>git submodule add &lt;url&gt; &lt;path&gt;</code>, <code>git clone --recurse-submodules &lt;url&gt;</code>', 'A plain clone leaves submodule folders empty.', key=True),
    fx('After a pull', '<code>git submodule update --init --recursive</code>', 'Checks out the commit each submodule is pinned to.', key=True),
    fx('In CI', '<code>actions/checkout</code> with <code>submodules: recursive</code>, GitLab variable <code>GIT_SUBMODULE_STRATEGY: recursive</code>', 'Both platforms skip submodules unless asked.'))}
<p>The first card names the most frequent stumbling block. Somebody clones the project, and the folder <code>libs/shared</code> is empty. Nothing is broken. A normal clone fetches only the references. With <code>--recurse-submodules</code> the contents come along, and if you forgot it, the command in the second card fetches them afterwards.</p>
{deep('Submodule or something else', '<p>Submodules pin an exact version, which is safe, but every update needs a commit in the parent and every clone needs the extra flag. git subtree copies the other project into a folder as normal files with history, so clones need nothing special. For libraries that have releases, a package manager (pip, npm, Maven) is usually the simplest choice.</p>')}
<p>If you have the choice, take the last sentence of this box seriously. For most languages there is a package manager that does the same more conveniently. Submodules are worth it when the other project is not available as a package, or when you develop both at the same time.</p>
<h3>A second example: two folders in Trondheim</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ingrid works in a team in Trondheim on the software for a chain of bicycle rental stations. On Tuesday she starts a test that runs for ninety minutes and reads the files in her project folder the whole time. After twenty minutes a message arrives. At three stations the price per hour is shown without the decimal point.</p>
<p>If she now changed the branch in her folder, the files would be exchanged under the running test, and it would report nonsense. If she waited, customers would see wrong prices for more than an hour.</p>
<p>She types <code>git worktree add ../price-fix -b fix/price main</code>. After two seconds there is a second folder. She opens it in a second editor window, finds the place, corrects it, commits and pushes. When the request has been merged, she removes the folder with <code>git worktree remove ../price-fix</code>. The test in the first folder has run through in the meantime and has noticed nothing.</p>
<p>In the past she had kept a second complete clone for such cases. That worked too, but after some weeks it was hopelessly out of date, and once she had searched for a commit for half an hour that lay in the other clone. With a worktree there is only one history, and so there is nothing that could be missing.</p>
''', kw=['git worktree', 'worktree add', 'worktree list', 'submodule', '.gitmodules', 'recurse-submodules', 'submodule update', 'GIT_SUBMODULE_STRATEGY', 'subtree'])

K.lesson('hooks', 'Hooks: scripts Git runs for you', f'''
<h3>The buzzer at the shop door</h3>
<p>At the exit of a clothes shop stand two columns. If somebody goes out with a coat that still has the security tag on it, it beeps. In most cases it is not a thief. The person at the till only forgot to remove the tag. The columns have no opinion about anyone. They check one thing, always at the same place and always at the same moment.</p>
<p>A hook is such a column. It is a small script that Git starts by itself at a certain moment, for example shortly before a commit is made. If the script ends with zero, Git goes on. If it ends with another number, Git stops. You have just met this language of numbers with bisect.</p>
{viz('hooks')}
<p>In the animation eight hooks stand in the order in which they run, in the upper row when committing and in the lower one when pushing. With the list you choose which one is to fail. First let all of them pass. Then choose <code>pre-commit</code> and play it. The box turns red, and everything after it is no longer reached. No commit was made. After that choose <code>pre-receive</code>. This time the commit exists, because it was made long before. Only the server refused to accept it.</p>
<p>This is the difference that matters. Some hooks run on your computer and help you. Others run on the server and protect everyone.</p>
{file('.git/hooks/pre-commit', """#!/bin/sh
# Block commits that still contain debug prints
if git diff --cached | grep -q 'print("DEBUG'; then
  echo "Remove DEBUG prints before committing"
  exit 1
fi""", {1: 'A hook is any executable file with the exact hook name. chmod +x is required on macOS and Linux.', 3: 'git diff --cached shows what is about to be committed.', 5: 'A non zero exit code stops the commit.'}, lang='text')}
<p>The script is six lines long and does one thing. It looks at what is about to be committed and searches in it for a certain line that people write in for testing. If it finds one, it says so and ends with 1. The name of the file is important. It has to be called exactly <code>pre-commit</code>, without an ending such as <code>.sh</code>, and on macOS and Linux it has to be made executable.</p>
{sh('The hook in action', """git commit -am "try"
echo $?
git commit -am "try" --no-verify""", """Remove DEBUG prints before committing
1""", 'Real output: --no-verify skips the hook')}
<p>The first attempt is stopped. The <code>1</code> below it is the exit code that Git passes on. The third line shows the back door: with <code>--no-verify</code> the hook is skipped. It exists because sometimes one really has to commit something unfinished, for example before the train arrives.</p>
{table(['Hook', 'Runs', 'Typical use'], [
    ['pre-commit', 'before the commit message is asked for', 'format code, lint, find secrets'],
    ['commit-msg', 'after the message is written', 'check Conventional Commits format'],
    ['pre-push', 'before objects are sent', 'run fast unit tests'],
    ['pre-receive and update', 'on the server, when a push arrives', 'reject pushes that break rules (GitLab server hooks, GitHub uses rulesets instead)'],
    ['post-receive', 'on the server, after the push', 'notify, start deployments']])}
{note('Files in .git/hooks are not committed and not cloned, and anyone can skip them with --no-verify. Use hooks for fast feedback on your laptop, and run the same checks again in CI, which no one can skip.', 'warn')}
<p>From this note follows how checks should be divided. On your computer run what is quick and saves you trouble: the format, a search for forgotten passwords, perhaps the fastest tests. If it takes longer than a few seconds, people begin to skip it. The complete check runs on the server, where nobody can skip it. The same rule stands in both places. In one it is a help, in the other it is binding.</p>
{deep('Sharing hooks with the team', '<p>Commit the scripts to a folder such as .githooks and ask everyone to run git config core.hooksPath .githooks once. Many teams use the pre-commit framework instead: a .pre-commit-config.yaml file lists checks by repository and version, pre-commit install writes the hook, and the same command runs in CI with pre-commit run --all-files.</p>')}
<h3>A second example: the key in the holiday photos</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mateja in Celje programs a small page for the holiday photos of her family. For the map she needs a key from a map service, and for a quick try she writes it directly into the file. The page works, she is pleased, types <code>git commit -am "Add map"</code> and is about to push.</p>
<p>Some weeks earlier she had set up a hook that searches for long rows of characters that look like keys. It reports: &ldquo;Possible secret in map.js, line 12&rdquo;. For a moment she is annoyed. Then she reads line 12.</p>
<p>She moves the key to a file that is listed in <code>.gitignore</code>, and commits again. It took three minutes. If she had pushed, she would have had to replace the key, since deleting it afterwards does not help, as you know from the last step. The hook did not know more than she did. It only looked at a moment when she was thinking about the map.</p>
''', kw=['git hooks', 'pre-commit', 'commit-msg', 'pre-push', 'pre-receive', 'post-receive', 'no-verify', 'core.hooksPath', 'pre-commit framework'])

K.lesson('more', 'grep, sparse checkout, signing and archive', f'''
<h3>The rest of the toolbox</h3>
<p>In a good toolbox there are things you need every day and others that you take out three times a year. The second kind is not worse. You only have to know that they exist, so that you do not try with a kitchen knife what a wrench can do. This lesson shows four of them.</p>
{fxs(
    fx('Search tracked files', '<code>git grep -n "def add"</code>', 'Faster than grep on big repositories and ignores untracked junk. Add a commit or tag to search an old version: git grep -n TODO v1.0.', key=True),
    fx('Work on part of a monorepo', '<code>git sparse-checkout set app tests</code>', 'Only these folders appear in the working tree. git sparse-checkout disable brings everything back.'),
    fx('Sign a commit or tag', '<code>git commit -S</code>, <code>git tag -s v1.0.0</code>', 'Proves who made it. Set commit.gpgsign true to sign every commit.', key=True),
    fx('Export a release', '<code>git archive --format=zip -o calc-app.zip v1.0.0</code>', 'Writes the files of a tag or commit to a zip or tar, without the .git folder.'))}
<p>**Searching with <code>git grep</code>** is the one you will use most often. It searches only files that Git knows and therefore skips all the rubbish that programs produce. And it can search in the past. <code>git grep -n TODO v1.0</code> finds what was still open at version 1.0, without your having to go there.</p>
<p>Sparse checkout is made for very large projects. Imagine a warehouse for forty shops, and you are responsible for the shoe department. You are given a key that shows only this department. The rest exists, but it does not lie in your folder.</p>
<p>Archive makes a parcel out of a certain version, without the history. This is what you give to somebody who only wants to use the program.</p>
<h3>The signature</h3>
<p>The third card needs more explanation. In chapter 1.1 you typed in your name yourself. Nobody checked it. You could have written any other name. The name in a commit is therefore like the sender on an envelope: practical, and proof of nothing.</p>
<p>A signature is the seal. You have a key that consists of two halves. With the secret half you seal the commit. With the public half everybody can check whether the seal is genuine. Only the person who has the secret half can have made it.</p>
{sh('Sign with your SSH key (Git 2.34 or newer)', """git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git commit -m "Signed change"
git log --show-signature -1""")}
<p>The first three lines set it up, and here an SSH key is used that many people already have for GitHub anyway. After that every commit is signed automatically. With the last line you can check it. When you have entered the public half at GitHub or GitLab as a signing key, the word Verified appears there next to your commits.</p>
{scene('the xz utils backdoor, 2024', '<p>In March 2024 Andres Freund noticed that SSH logins on a test system used more CPU than expected, and traced it to a backdoor in xz utils versions 5.6.0 and 5.6.1 (CVE-2024-3094). A maintainer account that had earned trust over about two years had added obfuscated binary test files to the repository, and the release tarballs contained a modified build script that was not in the Git repository at all. Lessons that teams took: build releases from the tagged Git commit inside CI, compare tarballs with the repository, review changes to build and test files carefully and sign tags.</p>')}
<p>This story shows how far a seal reaches and where it ends. A signature says who it was. It does not say whether this person means well. In this case a trusted person had done it, and what was delivered was not the same as what lay in the repository. That is why teams demand several things together: a second person looks at each change, and what is delivered is built by a machine from exactly the commit that everybody can see.</p>
{ladder(
    '<p>bisect finds the bad commit by halving, worktree gives you extra folders, submodules pin another project, and hooks run checks at the right moment.</p>',
    '<p>bisect run uses exit codes (0 good, 125 skip, other 1 to 127 bad). Submodules are stored as a gitlink entry with mode 160000. Client hooks live in .git/hooks or core.hooksPath and can be skipped, server hooks cannot.</p>',
    '<p>Bisect needs about log2(n) tests. Sparse checkout in cone mode matches whole folders, which keeps it fast. Commit signatures are stored inside the commit object in a gpgsig header and cover the tree, parents, author and message.</p>',
    '<p>Software supply chain work (SLSA, Sigstore gitsign, reproducible builds) builds on these tools: signed commits and tags say who wrote the code, CI provenance says how the artifact was built from that exact commit.</p>')}
<h3>A wrong belief: you need all this to be good at Git</h3>
<p>You do not. Many people work well for years with ten commands. The tools in this chapter are answers to certain questions. When did it break? Bisect. How do I work on two things at once? Worktree. How do I stop making the same careless mistake? A hook. If you do not have the question at the moment, you do not need the tool. It is enough if you remember, when the question comes, that somebody has already built the answer.</p>
<h3>What you should take with you</h3>
<ul><li><code>git bisect</code> finds the commit that broke something by halving. A thousand commits need about ten tests.</li><li><code>git worktree</code> opens a second folder with another branch and the same history.</li><li>A submodule is an exact reference to a commit of another repository.</li><li>Hooks on your computer help you, and only checks on the server are binding.</li><li>A signature proves who made a commit. It does not prove that the content is good.</li></ul>
<p>Something for today: write a hook <code>pre-commit</code> for one of your projects that stops you from a mistake you have really made at least twice. It may be tiny. Then make the mistake on purpose and enjoy the message.</p>
''', kw=['git grep', 'sparse-checkout', 'monorepo', 'signed commits', 'commit -S', 'gpg.format ssh', 'Verified', 'git archive', 'xz backdoor', 'supply chain'])

K.quiz('e', 'What does git bisect help you find?', ['A lost branch', 'The first commit that introduced a bug', 'The biggest file', 'Merge conflicts'], 1, 'Binary search.', 'Mark good and bad, Git halves the range each time.')
K.quiz('e', 'Which hook runs before Git creates a commit?', ['post-commit', 'pre-commit', 'pre-push', 'post-receive'], 1, 'Before.', 'It can stop the commit by exiting non zero.')
K.quiz('e', 'Which flag skips the pre-commit and commit-msg hooks?', ['--force', '--no-verify', '--quiet', '--skip'], 1, 'Verify.', 'That is why CI must repeat the checks.')
K.quiz('m', 'About how many tests does bisect need for 1000 commits?', ['1000', '100', 'about 10', '2'], 2, 'Halving.', '2 to the power 10 is 1024.')
K.quiz('m', 'In git bisect run, which exit code means skip this commit?', ['0', '1', '125', '128'], 2, 'Special value.', '125 marks a commit that cannot be tested.')
K.quiz('m', 'You cloned a repository with submodules and their folders are empty. Fix?', ['git pull', 'git submodule update --init --recursive', 'git fetch --all', 'git reset --hard'], 1, 'Init them.', 'Or clone with --recurse-submodules next time.')
K.quiz('m', 'Why are client hooks not enough to enforce rules?', ['They are slow', 'They are not cloned and can be skipped with --no-verify', 'They only run on Windows', 'They need admin rights'], 1, 'Local only.', 'Enforce in CI and branch protection.')
K.quiz('h', 'Can the same branch be checked out in two worktrees at once?', ['Yes', 'No, Git refuses', 'Only with --force on add', 'Only for main'], 1, 'One place each.', 'Git refuses by default because the two folders would fight over the branch.')
K.quiz('h', 'What does the parent repository store for a submodule folder?', ['All its files', 'A commit id (a gitlink), plus the URL in .gitmodules', 'A zip file', 'Nothing'], 1, 'Pointer.', 'The entry has mode 160000 in the tree.')
K.quiz('x', 'Why is a signed commit stronger evidence than the author name?', ['Names are encrypted', 'Anyone can set user.name, but only the key holder can make a valid signature', 'GitHub checks names', 'Signatures hide the code'], 1, 'Proof.', 'Platforms show Verified when the key is registered to the account.')

K.calc('e', 'Bisect over 16 commits (1 good, 16 bad). How many tests does the halving need?', '4', 'log2 of 16.',
       ['Each test halves the range of suspects.', '16, 8, 4, 2, 1.', eq('log2(16) = 4 tests')], check=4)
K.calc('e', 'With 1024 suspect commits, how many tests in the worst case?', '10', '2 to the 10.',
       ['2¹⁰ = 1024.', 'Each test halves the suspects.', eq('10 tests')], check=10)
K.calc('m', 'Good is commit 1, bad is commit 16. The first test picks (1 + 16) // 2. Which commit is that?', '8', 'Integer halving.',
       ['1 + 16 = 17.', '17 // 2 = 8.', eq('test commit 8')], check=8)
K.calc('m', 'Doubling the number of suspect commits adds how many bisect tests?', '1', 'One more halving.',
       ['log2(2n) = log2(n) + 1.', 'So one extra test.', eq('+1 test')], check=1)
K.calc('h', 'bisect run: the script exits 0, 0, 1, 125, 1. How many commits were marked bad?', '2', 'Code 125 is skip.',
       ['0 means good: 2 commits.', '125 means skip: 1 commit.', eq('1 means bad: 2 commits')], check=2)
K.calc('h', 'A repository has 3 submodules and one of them has 2 submodules of its own. With --recurse-submodules, how many repositories are cloned in total, counting the parent?', '6', 'Count every level.',
       ['Parent: 1.', 'First level submodules: 3.', eq('Nested: 2, total 1 + 3 + 2 = 6')], check=6)

K.must('git bisect', 'start, bad, good <tag>, then good or bad or skip until the first bad commit, then reset. bisect run script: 0 good, 125 skip, 1 to 127 bad. About log2(n) tests.')
K.must('worktree', 'git worktree add <path> <branch> gives another folder on another branch, sharing one .git. One branch per worktree.')
K.must('Submodules', 'Pinned commit of another repository. .gitmodules holds the URL. Clone with --recurse-submodules or run submodule update --init --recursive. CI needs submodules: recursive or GIT_SUBMODULE_STRATEGY.')
K.must('Hooks', 'pre-commit, commit-msg, pre-push on the client (skippable with --no-verify, not cloned), pre-receive and post-receive on the server. Share with core.hooksPath or the pre-commit framework, and repeat checks in CI.')
K.must('More tools', 'git grep searches tracked files, sparse-checkout limits folders, commit -S and tag -s sign (SSH or GPG), git archive exports a tag without .git.')

T = K.topic(
    slug='power-tools', topic='power-tools', step=(4, 'Remotes and teamwork', 'git-team', 'Share work through GitHub and GitLab: clone, fetch, pull and push, pick a branching workflow, review through pull requests, and use the power tools teams rely on.', 'Intermediate'),
    title='Power tools: bisect, worktree, submodules, hooks and signing', short='Power tools', badge='4.3', minutes=50, added='2026-11-02',
    lead='Find the commit that broke the build in minutes, work on two branches at once, include other repositories, run checks automatically at commit time and prove who wrote a commit.',
    desc='git bisect by hand and with bisect run and its exit codes, git worktree, submodules and .gitmodules, submodules in GitHub Actions and GitLab CI, client and server hooks, core.hooksPath and the pre-commit framework, git grep, sparse checkout, signing commits and tags with SSH keys, git archive, and the xz utils backdoor.',
    summary='bisect, worktree, submodules, hooks, grep, sparse checkout, signed commits and archive.',
    keywords=['git bisect', 'bisect run', 'git worktree', 'submodule', 'git hooks', 'pre-commit', 'signed commits', 'sparse checkout'],
    recap='<p>bisect halves the suspects, worktree adds folders, submodules pin other repositories, hooks give early feedback that CI must repeat, and signatures prove authorship.</p>')
