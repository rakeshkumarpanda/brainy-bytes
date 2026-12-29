# Chapter 2.1: branches and HEAD. A branch is a movable pointer (a file holding a commit id), HEAD is a pointer to the
# current branch, git branch, switch and checkout, detached HEAD, naming, listing and deleting. Sources: Pro Git 3.1 and
# 3.2, git-branch, git-switch and git-checkout manuals (switch and restore were added in Git 2.23).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('what', 'A branch is just a movable label', f'''
<h3>The bookmark that walks along</h3>
<p>Lubomír is writing a detective novel. The first eight chapters are finished. For the ninth he has two ideas. Either the gardener is the murderer, or the sister. He would like to try both without spoiling what is already there. So he takes two bookmarks. On one he writes &ldquo;gardener&rdquo;, on the other &ldquo;sister&rdquo;. Both he puts at the end of chapter eight. When he feels like the gardener, he goes on writing there, and the bookmark moves to the last page he has written. The other one stays at chapter eight and waits. Weeks later he will decide.</p>
<p>What matters is what he did not do. He did not copy the eight chapters. They exist once, and both stories begin with them.</p>
<p>A branch in Git is such a bookmark. The chain of commits is the book. The branch is a name that points to one commit, the last page of this version of the story. When you make a commit, the branch you are holding moves on to it by itself.</p>
<p>Physically a branch is nearly nothing. Git writes the id of a commit into a small file in the folder <code>.git/refs/heads</code>, forty characters and a line break, 41 bytes. That is why a branch is created instantly, no matter whether the project has ten files or a million. In some older tools a branch was a copy of the whole project, which took minutes, and people thought twice before making one. With Git you do not need to think about it.</p>
<h3>Which bookmark are you holding</h3>
<p>If there are several bookmarks in the book, one more piece of information is needed: which one is moving when you write now. In Git this is called HEAD. HEAD normally points to a branch, and the branch points to a commit. So there are two arrows one behind the other. The sentence <code>HEAD -&gt; main</code>, which you saw in the log, means exactly this: at the moment you are holding the bookmark main.</p>
{fxs(
    fx('Create', '<code>git branch &lt;name&gt; [&lt;start&gt;]</code>', 'Makes a new pointer at HEAD, or at start. You stay where you are.'),
    fx('Switch', '<code>git switch &lt;name&gt;</code>', 'Moves HEAD to that branch and updates your files to its snapshot.', key=True),
    fx('Create and switch', '<code>git switch -c &lt;name&gt;</code>', 'The same as the older git checkout -b &lt;name&gt;.', key=True),
    fx('See branches', '<code>git branch -vv</code>, <code>git branch -a</code>', '-vv shows the tip commit and the upstream of each branch, -a adds remote tracking branches.'))}
<p>Pay attention to the difference between the first card and the third. <code>git branch feature</code> creates the bookmark but leaves you holding the old one. The next commit therefore ends up on the old branch, and this is one of the most frequent small mishaps. <code>git switch -c feature</code> creates it and takes it into your hand.</p>
{viz('gitsim')}
<p>This is the most important picture of the whole subject, and you will meet it again in several chapters. Each circle is a commit, and the arrows point to the parent, that is, backwards. The coloured signs are the branches, and a yellow ring shows where HEAD is. In the field above you can write commands of your own, one per line, and with Step you go through them one at a time.</p>
<p>Go through the example slowly. After <code>git commit -m "add login page"</code> the sign main moves to C1. After <code>git switch -c feature</code> two signs hang on the same circle, and nothing else has happened. Then come two commits, and only feature moves, to C2 and C3. main stays behind at C1, because nobody is holding it. With <code>git switch main</code> the yellow ring jumps back. The next commit, C4, has C1 as its parent, and only now does the picture split into two lanes. The branching did not come about through the command that created the branch. It came about because work was done on both sides.</p>
<p>The last step brings the two lanes together again. That is the subject of the next chapter.</p>
{note('Only the branch HEAD points to moves when you commit. Other branches stay exactly where they are. That is the whole trick behind parallel work.', 'tip')}
<h3>A second example: the menu for the anniversary</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a restaurant in Kaunas, Rūta Kazlauskienė keeps the menu as a text file in Git, and the printing shop gets its data from there. In June the restaurant celebrates its twentieth birthday, with a special menu for one weekend. The preparations begin in April. But the normal menu also keeps changing, since the asparagus season ends and the strawberries become more expensive.</p>
<p>In the first year Rūta had solved this with two files, <code>menu.txt</code> and <code>menu_anniversary.txt</code>. The trouble was that every new price had to be entered twice, and at the party the coffee was cheaper on one table than on the next.</p>
<p>This time she creates a branch called <code>anniversary</code>. There she adds the three festive courses and changes the title. On main the daily business goes on. Two days before the party she fetches the current state of main into her branch, which takes one command. The new prices are there, the festive courses as well, and nothing was typed twice.</p>
<p>The point of the example is that the two states had a common origin that Git knows. Two files with similar names have none. Nobody, including the computer, can tell which differences between them are intended and which were simply forgotten.</p>
''', kw=['branch', 'pointer', 'refs/heads', 'HEAD', 'git branch', 'git switch', 'switch -c', 'checkout -b', 'branch -vv'])

K.lesson('switch', 'switch, checkout and what happens to your files', f'''
<h3>Changing the stage set</h3>
<p>In a theatre the forest from the second act stands on the stage. For the third act the stage hands clear it away and set up the living room. The stage is the same, but what stands on it is different. Everything that belongs to the forest waits behind the stage and will come back in exactly the same way for the fifth act.</p>
<p>Your folder is this stage. When you switch to another branch, Git replaces the files in it with those of the other branch. Files that exist only over there appear. Files that do not exist over there disappear. Beginners are sometimes frightened by this: &ldquo;My new page is gone!&rdquo; It is standing behind the stage, on the other branch, and comes back as soon as you switch back.</p>
{table(['Job', 'Newer command', 'Older command'], [
    ['Go to a branch', '<code>git switch feature</code>', '<code>git checkout feature</code>'],
    ['Create a branch and go to it', '<code>git switch -c feature</code>', '<code>git checkout -b feature</code>'],
    ['Go back to the previous branch', '<code>git switch -</code>', '<code>git checkout -</code>'],
    ['Look at an old commit', '<code>git switch --detach a1b2c3d</code>', '<code>git checkout a1b2c3d</code>'],
    ['Throw away edits in a file', '<code>git restore app.py</code>', '<code>git checkout -- app.py</code>']])}
<p>For many years there was only the right column. The command <code>git checkout</code> had two very different jobs, changing the branch and throwing away changes in a file. A typing error could turn one into the other. Since version 2.23 from 2019 there are two separate commands. <code>switch</code> only changes branches and <code>restore</code> only brings files back. The old one still works, and you will read it in many guides. Use the new ones, because then each command says what it does.</p>
<p>The third row is a small joy in everyday life. <code>git switch -</code> takes you back to the branch on which you were before, like the button on a remote control that jumps to the previous channel.</p>
<h3>What happens to unfinished work</h3>
<p>Now comes a case that occurs every day. You have changed a file but not committed it, and you want to switch. Git then checks whether the file looks the same on both branches.</p>
<p>If it is the same on both, your change simply travels along. It lies on the table, and the table stays the same when the set is changed. This is convenient, because you often notice only after the first few lines that you wanted to make a new branch for this. You type <code>git switch -c new-name</code> and have lost nothing.</p>
<p>If the file is different on the two branches, Git would have to overwrite your change. It refuses.</p>
{sh('Git protects uncommitted work', 'git switch main', """error: Your local changes to the following files would be overwritten by checkout:
        app.py
Please commit your changes or stash them before you switch branches.
Aborting""")}
<p>Read this message as a protection. It names the file, and it names the two ways out. Either you commit what you have, or you put it aside with <code>git stash</code>, which chapter 3.2 describes. Nothing has happened yet. You are still on the old branch, and the change is still there.</p>
{note('Commit or stash (chapter 3.2) before switching when Git complains. Never fix it with a hard reset unless you really want to lose the edits.', 'warn')}
<h3>A wrong belief: each branch has its own folder</h3>
<p>Many people imagine branches as folders lying next to each other. From this follow wrong expectations, for example that an uncommitted change &ldquo;belongs to the branch feature&rdquo; because it was made there. It belongs to no branch. Only the commit gives it a place. Until then it lies on the table, and the table is the same for all branches.</p>
<p>You can test this in half a minute. Change a file, do not commit, switch to a new branch with <code>git switch -c trial</code> and look at <code>git status</code>. The change is still there. It came with you.</p>
<p>If you really want to have two branches open at the same time, in two folders, there is a command of its own for that, <code>git worktree</code>. It is explained in chapter 4.3.</p>
''', kw=['git switch', 'git checkout', 'git restore', 'switch -', 'Git 2.23', 'would be overwritten'])

K.lesson('detached', 'Detached HEAD, without fear', f'''
<h3>Reading an old page without a bookmark</h3>
<p>You take an old photo album from the shelf and leaf back to the summer in which the house was built. You are only looking, and there is no bookmark at this place. If somebody now gives you a new photo and you put it in here loosely, it will be difficult to find again later. No name leads to it.</p>
<p>So far HEAD has always pointed to a branch. But you can also go directly to a certain commit, for example to see how the program behaved in March. Then HEAD points to the commit itself, with no branch in between. Git calls this detached HEAD, and since this sounds like an accident, many people are startled. It is not a fault. It is the state &ldquo;I am looking at an old place&rdquo;.</p>
{sh('Detached HEAD, then save the work', """git switch --detach v1.0
# try something, commit it
git commit -am "experiment"
# keep it: give it a branch name
git switch -c experiment""", """HEAD is now at 3f2a9c1 Release 1.0
[detached HEAD 8d1e004] experiment
Switched to a new branch 'experiment'""")}
<p>The first line goes to version 1.0. Git answers with the id and the summary of this commit, and usually it adds a longer explanation. In this state you can look around, start the program, measure something. You can even commit. This is what happens in the third line, and in the answer you now read <code>detached HEAD</code> where a branch name would normally stand.</p>
<p>This commit exists, but no bookmark points to it. If you went back to main now, it would be reachable only with its id. The last line prevents this. <code>git switch -c experiment</code> puts a new bookmark exactly here, and with that it is an ordinary branch.</p>
{steps('Typical reasons to be detached', ['Testing an old release to see if a bug was already there.', 'git bisect checks out commits for you in this state.', 'CI systems often check out the exact commit, so jobs run with a detached HEAD.', eq('Fix: git switch -c name keeps the commits, git switch main leaves them behind')])}
{note('If you already left the detached commits, run git reflog, find the id, and run git branch rescue &lt;id&gt;.', 'tip')}
<p>The reflog mentioned here is a diary that Git keeps for you alone. It records where HEAD was, also when no branch was involved. Chapter 3.1 goes into it in detail. For now it is enough to know that commits do not disappear at once. By default Git keeps those that can no longer be reached for thirty days in this diary, and only after that may they be cleaned up.</p>
<h3>A second example: since when has the clock been wrong</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ewa Nowicka maintains the software for the departure boards at a small bus station in Zakopane. In November the clock on the board is one hour fast. Is this a new fault, or did it already exist in the summer, when nobody noticed it because of the holidays.</p>
<p>She has marked each delivered version with a tag. So she types <code>git switch --detach v3.2</code>, starts the program with a winter date and sees that the clock is right. She goes to <code>v3.3</code>. The clock is wrong. So it happened between these two versions, and now she only has to look at fourteen commits instead of three hundred.</p>
<p>During the whole search she changed nothing and created no branch. She went to two old places, looked, and went back with <code>git switch main</code>. This is precisely what the state is made for. Whoever is afraid of it copies the project into a second folder for each such question and after a while no longer knows which folder is the right one.</p>
''', kw=['detached HEAD', 'checkout commit', 'switch --detach', 'rescue commit', 'reflog'])

K.lesson('manage', 'Naming, renaming and deleting branches', f'''
<h3>Signs on the storage boxes</h3>
<p>In the cellar of a block of flats stand forty boxes. On some of them it says &ldquo;Christmas decorations, Weber&rdquo;. On others &ldquo;stuff&rdquo;, &ldquo;new&rdquo;, &ldquo;test 2&rdquo;. The caretaker would like to clear out and does not dare, because nobody knows what may be thrown away. The problem is not that there are many boxes. The problem is the signs.</p>
<p>It is just the same with branches. They cost nothing, so there are soon many of them. A good name says what the work is about, and if possible also where it belongs.</p>
{table(['Naming habit', 'Example'], [['type and short description', 'feature/search-by-price, fix/login-crash'], ['ticket number', 'feature/SHOP-142-search'], ['no spaces, lowercase, dashes', 'release/2.4']])}
<p>The slash in the names is an ordinary character, but many tools display such branches in groups, like folders. A ticket number has the advantage that you can go from the branch to the task and back without searching. How the names look exactly does not matter much. What matters is that everyone in the team does it in the same way.</p>
{fxs(
    fx('Rename', '<code>git branch -m &lt;old&gt; &lt;new&gt;</code>', 'With one name it renames the current branch.'),
    fx('Delete safely', '<code>git branch -d &lt;name&gt;</code>', 'Refuses if the branch has commits not merged into the current branch or its upstream.', key=True),
    fx('Force delete', '<code>git branch -D &lt;name&gt;</code>', 'Deletes even unmerged work. The commits survive in the reflog for a while.'),
    fx('Merged or not', '<code>git branch --merged</code>, <code>--no-merged</code>', 'Lists branches whose tips are (or are not) contained in HEAD. Good for clean up.'))}
<h3>Clearing up without fear</h3>
<p>If a branch has been merged, its sign is no longer needed. Many people hesitate to delete it, because they think that the work would be deleted along with it. Remember the bookmark. If you take it out of the book, the pages stay. The commits are now part of main, and there they remain.</p>
<p>The small <code>-d</code> is careful. It checks whether the commits can be reached from elsewhere, and refuses if they cannot. So you can type it without a thought. The capital <code>-D</code> does not ask. Before you use it, look at <code>git branch --no-merged</code>, which lists the branches that still contain something of their own.</p>
<p>There is one trap here that confuses many people. If a team combines all commits of a branch into a single new one when merging, which is called squash, then the original commits are not in main. Git therefore says that the branch is not merged, although its content has long arrived. In this case <code>-D</code> is correct, but only after you have made sure that the content is really there.</p>
{ladder(
    '<p>A branch is a sticky note with a name on one page of the history. Making one is free. You can have as many as you like and throw them away when the work is merged.</p>',
    '<p>A branch is a ref under refs/heads. HEAD is a symbolic ref, usually "ref: refs/heads/main". Committing creates a commit whose parent is the old tip and updates the ref HEAD points to.</p>',
    '<p>Refs may be loose files or lines in .git/packed-refs. Updates are atomic: Git writes a lock file and renames it. Branch names are restricted by git check-ref-format (no spaces, no .., no ~ ^ : ? * [).</p>',
    '<p>The reftable backend stores refs in a binary sorted table, which scales to millions of refs and fixes problems such as two names that differ only in case on case insensitive file systems. The Git project plans to make it the default for new repositories in Git 3.0.</p>')}
{scene('the long lived branch', '<p>A team keeps a branch called new-design open for four months. When they finally merge, hundreds of files conflict. Short branches that merge within days avoid this, which is why most teams aim for small pull requests.</p>')}
<h3>The branch main is nothing special</h3>
<p>It is easy to believe that main is the trunk and all others are only twigs. For Git this is not so. main is a bookmark like every other. You could rename it, and in many older projects it is called <code>master</code>. That it is the most important branch is an agreement among people. They have decided that what lies there works and may be delivered.</p>
<p>Because it is only an agreement, it has to be protected. Services such as GitHub and GitLab can be set so that nobody commits to main directly, and that every change arrives there through a branch that somebody has looked at. For your own small projects a habit is enough: before you begin something new, create a branch. If the attempt succeeds, you merge it. If it fails, you delete the branch, and main never knew about it.</p>
<p>This last point is the real gain, and it is easily overlooked. A cheap branch changes how you think. You try something out because trying costs nothing. Lubomír wrote the gardener version only because the other one was safe.</p>
<h3>How long may a branch live</h3>
<p>The story in the box happens in many teams, and it does not happen out of laziness. It begins with the wish to merge only when everything is finished. But while you work, the others work as well. Each day the two states drift a little further apart. After two days the difference is easy to survey. After four months it is a project of its own.</p>
<p>So cut the work into pieces that are finished within a few days, even if the visitor does not see anything of them yet. A new page can be merged long before the link to it exists. How teams organise this is the subject of chapter 4.2.</p>
<h3>What you should take with you</h3>
<ul><li>A branch is a name that points to one commit. Creating one copies nothing.</li><li>HEAD says which branch you are holding, and only this branch moves when you commit.</li><li>When you switch, the files in your folder change. Uncommitted changes come along or stop the switch.</li><li>Detached HEAD is the normal state for looking at an old version. If you want to keep something you made there, give it a branch.</li><li>Names that say something and short lives keep branches harmless.</li></ul>
<p>Something for today: type <code>cat .git/HEAD</code> in one of your repositories, then <code>git switch -c trial</code>, then the same <code>cat</code> once more. You will see with your own eyes that switching changes one single line in one small file, and after that the word branch has lost its weight. If your folder has a file <code>.git/refs/heads/trial</code>, look into it as well. Then go back with <code>git switch -</code> and remove the trial with <code>git branch -d trial</code>.</p>
''', kw=['branch -d', 'branch -D', 'branch -m', 'merged', 'no-merged', 'branch naming', 'symbolic ref', 'packed-refs', 'reftable'])

K.quiz('e', 'What is a Git branch?', ['A copy of all files', 'A movable pointer to a commit', 'A remote server', 'A folder'], 1, 'Tiny file.', 'It is a ref holding one commit id.')
K.quiz('e', 'Which command creates a branch and switches to it?', ['git branch -s x', 'git switch -c x', 'git commit -b x', 'git new x'], 1, '-c for create.', 'git checkout -b x does the same.')
K.quiz('e', 'When you commit, which branch moves?', ['All branches', 'The branch HEAD points to', 'main always', 'None'], 1, 'Current branch.', 'Other branches stay where they are.')
K.quiz('m', 'You check out a tag directly. What state are you in?', ['Merging', 'Detached HEAD', 'Rebasing', 'Bare'], 1, 'HEAD points at a commit.', 'HEAD points to a commit, not a branch.')
K.quiz('m', 'git branch -d feature fails with "not fully merged". Why?', ['The name is wrong', 'feature has commits not contained in the current branch', 'feature is checked out elsewhere', 'You need -m'], 1, 'Safety check.', '-d protects unmerged work. Merge it or use -D if you are sure.')
K.quiz('m', 'Which command returns to the previous branch?', ['git switch -', 'git switch ..', 'git back', 'git branch -p'], 0, 'Like cd -.', 'git switch - and git checkout - both work.')
K.quiz('m', 'Git refuses to switch because local changes would be overwritten. The safest fix is', ['git reset --hard', 'Commit or stash the changes first', 'Delete .git', 'git switch -f'], 1, 'Keep the work.', 'Committing or stashing keeps your edits.')
K.quiz('h', 'What does .git/HEAD usually contain?', ['A commit id', 'ref: refs/heads/main', 'The remote URL', 'The last message'], 1, 'Symbolic ref.', 'In detached HEAD it contains a commit id instead.')
K.quiz('h', 'You made commits in detached HEAD and switched away. How do you get them back?', ['They are gone', 'Find the id in git reflog and create a branch at it', 'git pull', 'git revert'], 1, 'Reflog.', 'git branch rescue <id> brings them back while the reflog still has them.')
K.quiz('x', 'Which branch name is invalid?', ['feature/login', 'fix-12', 'release..2', 'hotfix_3'], 2, 'check-ref-format.', 'Two dots in a row are not allowed in ref names.')

K.calc('e', 'A branch ref file holds a 40 character SHA-1 id and a newline. How many bytes is it?', '41', '40 plus 1.',
       ['40 hex characters, one byte each.', 'One newline byte.', eq('40 + 1 = 41 bytes')], check=41)
K.calc('e', 'main is at C2. You run git switch -c feature and commit twice, then switch to main and commit once. How many commits are on feature but not on main?', '2', 'Count feature only commits.',
       ['feature: C3, C4 after C2.', 'main: C5 after C2.', eq('feature only: C3, C4 = 2')], check=2)
K.calc('m', 'Same story. How many commits are reachable from main if the history started with C0?', '4', 'C0, C1, C2, C5.',
       ['C0, C1, C2 are shared.', 'C5 is on main.', eq('4 commits')], check=4)
K.calc('m', 'A team of 8 each keeps 3 feature branches plus main and develop. How many branch refs are in the shared repository if everyone pushes theirs?', '26', 'Per person times count, plus 2.',
       ['8 × 3 = 24 feature branches.', 'Plus main and develop.', eq('24 + 2 = 26')], check=26)
K.calc('h', 'In detached HEAD you make 3 commits, then switch to main. How many of those commits does git branch --contains on any branch list? Answer the number of the 3 that still belong to a branch.', '0', 'No branch was created.',
       ['The commits were made with HEAD pointing to a commit, not a branch.', 'Switching away left them with no ref.', eq('0, only the reflog knows them')], check=0)
K.calc('h', 'git branch --merged lists 7 branches including main (the current one). How many can you delete with git branch -d without force?', '6', 'All except the current branch.',
       ['Every merged branch passes the -d check.', 'You cannot delete the branch you are on.', eq('7 − 1 = 6')], check=6)

K.must('Branch', 'A branch is a ref, a 41 byte file with a commit id. Creating one copies nothing. Commits move only the branch HEAD points to.')
K.must('switch', 'git switch name, git switch -c name, git switch - (previous). checkout does the same in older guides.')
K.must('Detached HEAD', 'HEAD points at a commit. Commits made there need git switch -c name, or they are left for the reflog only.')
K.must('Delete', 'git branch -d refuses unmerged work. -D forces. --merged and --no-merged help clean up.')
K.must('Protect work', 'Git refuses to switch if uncommitted edits would be overwritten. Commit or stash first.')

T = K.topic(
    slug='branches', topic='branches', step=(2, 'Branching and merging', 'git-branch', 'Branches as pointers, fast-forward and three way merges, conflicts, rebase, interactive rebase and cherry-pick.', 'Intermediate'),
    title='Branches and HEAD', short='Branches', badge='2.1', minutes=40, added='2026-11-02',
    lead='Learn that a branch is only a label on a commit, move between branches safely, and stop fearing detached HEAD.',
    desc='What a branch is, HEAD, git branch, switch and checkout, what happens to your files, detached HEAD and how to rescue commits, renaming and deleting branches, naming habits and ref internals.',
    summary='Branches as pointers, HEAD, switch and checkout, detached HEAD and rescue, renaming and deleting branches.',
    keywords=['branch', 'HEAD', 'git switch', 'git checkout', 'detached HEAD', 'git branch -d', 'branch naming'],
    recap='<p>A branch is a movable label. HEAD says which label you hold. Commits move that label only.</p>')
