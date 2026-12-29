# Chapter 3.1: undoing things. restore, restore --staged, commit --amend, reset --soft, --mixed and --hard, revert,
# the reflog and recovering lost commits, which undo to use when. Sources: Pro Git 2.4 and 7.7 (Reset Demystified),
# git-restore, git-reset, git-revert and git-reflog manuals (reflog entries for unreachable commits expire after
# 30 days and reachable ones after 90 days by default, gc.reflogExpireUnreachable and gc.reflogExpire).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('levels3', 'Undo at each of the three levels', f'''
<h3>The letter that is still on the desk</h3>
<p>You have written a letter to your landlord and are no longer satisfied with it. What you can do depends on where the letter is.</p>
<p>If it is still lying on the desk, you cross out the sentence. If it is already in the envelope but the envelope is open, you take it out again. If the envelope is sealed and lies in your bag, you tear it open and write a new one, and nobody notices. But if it is already in the landlord&rsquo;s letterbox, there is only one way left. You write a second letter: &ldquo;Please disregard what I wrote on Tuesday&rdquo;.</p>
<p>Nobody would break into the letterbox. And nobody would write a second letter because of a sheet that is still lying on the desk. Yet beginners in Git often do one of the two, because they look for &ldquo;the&rdquo; command for undoing. There is none. There are several, and which one is right follows from two questions.</p>
<ul><li>Where is the thing I want to undo? In the file, in the staging area, or already in a commit.</li><li>Does somebody else already have it? That is, has it been pushed.</li></ul>
{table(['What you want to undo', 'Command', 'Safe?'], [
    ['Edits in a file you have not staged', '<code>git restore app.py</code>', 'The edits are gone for good'],
    ['A file you staged by mistake', '<code>git restore --staged app.py</code>', 'Yes, the edits stay in the file'],
    ['The message or content of your last commit (not pushed)', '<code>git commit --amend</code>', 'Yes, rewrites one local commit'],
    ['Your last commits (not pushed)', '<code>git reset &lt;commit&gt;</code>', 'Yes with --soft or --mixed, careful with --hard'],
    ['A commit already pushed and shared', '<code>git revert &lt;commit&gt;</code>', 'Yes, adds a new commit, rewrites nothing'],
    ['Something you reset or deleted by mistake', '<code>git reflog</code> then reset or branch', 'Usually rescues it']])}
<p>Go through the rows with the letter in mind. Row one is the desk, row two the open envelope. Rows three and four are the sealed envelope in your own bag. Row five is the letterbox. And row six is something that does not exist with letters: a diary that lists where every sheet has been.</p>
<h3>The two forms of restore</h3>
{viz('areas', cmds='edit README.md\ngit add README.md\ngit restore --staged README.md\ngit restore README.md')}
<p>The animation shows the first two rows. <code>README.md</code> is edited, and v2 lies in the working tree. Then it is added, and v2 also lies in the staging area. Now comes <code>git restore --staged README.md</code>. Watch the two left columns closely. In the staging area v1 appears again, while in the working tree v2 is still there. Your work has been kept. Only the decision to take it along has been taken back.</p>
<p>The last command, <code>git restore README.md</code> without the addition, is of a different kind. Now v1 stands in the working tree too. Version v2 no longer exists anywhere.</p>
<p>The two commands differ by one word, and one is harmless while the other destroys work. Remember it like this: with <code>--staged</code> you take something out of the envelope, without it you throw something into the fire.</p>
{note('git restore app.py without --staged overwrites your file from the index. Uncommitted edits it removes are not in any commit, so the reflog cannot bring them back.', 'warn')}
<p>So before you type the second form, look at <code>git diff</code>. It shows you exactly what is about to disappear. If there is the slightest doubt, commit it on a trial branch or put it aside with <code>git stash</code>. Both take five seconds.</p>
<h3>A second example: Friday afternoon in the seed shop</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Greta Lindqvist looks after the price list of a seed shop in Kalmar. On Friday afternoon three things go wrong one after the other, and each of them needs a different way out.</p>
<p>First she types a price into the wrong line. She notices it at once. Nothing has been staged or committed, and apart from this line nothing was changed in the file. So <code>git restore prices.txt</code>, and the file is as it was before. It is the crossed out sentence on the desk.</p>
<p>Then she adds all files with <code>git add .</code> and sees in <code>git status</code> that a file with private notes has slipped in. She does not want to delete the notes. She only wants them not to go along. So <code>git restore --staged notes.txt</code>. The envelope was still open.</p>
<p>At last she commits and reads her own message once more: &ldquo;Raise price of dill sede&rdquo;. An embarrassing mistake, but the commit has not yet been sent. So <code>git commit --amend</code>, correct the word, done. Nobody but her will ever know about it.</p>
<p>Ten minutes later she pushes and only then notices that the price of the dill itself is wrong. Now the letter is in the letterbox. She does not touch the old commit. She corrects the price and makes a new commit, &ldquo;Correct price of dill, 4.50 instead of 5.40&rdquo;. For such a small thing not even a revert is necessary. An ordinary correction in public is enough.</p>
<p>Four mistakes, four commands, and she did not have to think about which was the strongest one. Each time she only asked where the thing was at that moment.</p>
''', kw=['undo', 'git restore', 'restore --staged', 'unstage', 'discard changes'])

K.lesson('reset', 'git reset: soft, mixed and hard', f'''
<h3>Turning back the page in the visitors&rsquo; book</h3>
<p>A mountain hut has a visitors&rsquo; book. A thick bookmark lies at the last page that has been written on. The warden turns back two pages and puts the bookmark there. What about the two pages? There are three possibilities. The text on them can remain ready so that it only has to be confirmed. It can lie next to the book as loose notes. Or it can go into the stove.</p>
<p><code>git reset</code> moves the bookmark, that is, the present branch, to another commit. And it asks you, with one of three words, what is to happen to the content.</p>
{table(['Mode', 'Moves the branch', 'Resets the index', 'Resets your files', 'Use it to'], [
    ['--soft', 'yes', 'no', 'no', 'redo the last commits as one: changes stay staged'],
    ['--mixed (default)', 'yes', 'yes', 'no', 'unstage and recommit differently: changes stay in your files'],
    ['--hard', 'yes', 'yes', 'yes', 'throw everything away and match the commit exactly']])}
<p>It is worth reading this table by columns. The bookmark is moved in all three cases. The difference lies in how far the reset reaches: only as far as the bookmark, as far as the staging area, or as far as your files. Soft, mixed and hard are three depths of the same movement.</p>
{viz('areas', cmds='edit app.py\ngit commit -am "one"\nedit app.py\ngit commit -am "two"\ngit reset --soft HEAD~1')}
<p>In the animation two commits are made, &ldquo;one&rdquo; with v2 and &ldquo;two&rdquo; with v3. Then comes <code>git reset --soft HEAD~1</code>. The branch stands at commit one again, but in the staging area and in the folder v3 remains. If you typed <code>git commit</code> now, you would get commit two again, with a new message if you like.</p>
<p>Now change the last line to <code>git reset HEAD~1</code> and play it again. This time v3 remains only in the folder. Then use <code>git reset --hard HEAD~1</code>. Now v2 stands everywhere, and v3 is no longer to be seen. After playing it three times you will not have to look at the table any more.</p>
{fxs(
    fx('Undo the last commit, keep the work staged', '<code>git reset --soft HEAD~1</code>', 'Then git commit again, for example to combine two commits.', key=True),
    fx('Undo the last commit, keep the work unstaged', '<code>git reset HEAD~1</code>', 'Same as --mixed.'),
    fx('Discard all local work', '<code>git reset --hard HEAD</code>', 'Tracked files go back to the last commit. Untracked files stay. Uncommitted edits are lost.', key=True),
    fx('Fix the last commit', '<code>git commit --amend</code>', 'Replaces the last commit with a new one: new message and anything newly staged.'))}
<p>The most frequent case is the first card, and it goes like this. You have committed and notice that it was too early. <code>git reset --soft HEAD~1</code>, then correct, then commit again. For small things there is the last card, <code>--amend</code>, which does it in one step. &ldquo;I forgot a file&rdquo; is solved with <code>git add file</code> and <code>git commit --amend --no-edit</code>.</p>
<p>In both cases a new commit with a new id is made. If you had already pushed the old one, the golden rule from the last step applies: do not do this if others already have it.</p>
{note('git reset --hard with uncommitted changes is the most common way people lose work in Git. Run git status and git stash first if in doubt.', 'warn')}
<h3>A second example: Sunday evening in Bergen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Sigrid Aas looks after the registration page for a running event in Bergen. On Sunday evening she tries out a new layout. After two hours she does not like it. She wants to get back to the state of this morning and types what a website suggested to her: <code>git reset --hard HEAD</code>.</p>
<p>The layout is gone, as she wished. Something else is gone as well. In the afternoon she had entered the starting times that the organisers had given her by phone. They were in the same folder, and she had not committed them either. Git did precisely what the command says: it made all known files equal to the last commit.</p>
<p>What could she have done differently. She could have typed <code>git status</code> before and seen that five files were changed and not three. She could have thrown away only the three files of the layout, with <code>git restore</code> and their names. Or she could have committed the starting times in the afternoon, when they were finished. The last would have been the best. What has been committed survives nearly every mistake. What has not been committed is protected by nobody.</p>
<p>She had to phone on Monday morning. Since then she commits every time something is finished, even if it is only a list of eleven times.</p>
<h3>What a hard reset does not touch</h3>
<p>There is a detail that leads to surprises in both directions. <code>git reset --hard</code> makes the files that Git knows equal to the commit. Files that Git has never been told about stay where they are. So after a hard reset you may still find a few things lying around in the folder. That is not a fault. Git does not delete what it does not know.</p>
<p>It also means that a hard reset is not the same as a freshly cloned folder. If you really want to get rid of the unknown files too, the command for that is <code>git clean</code>, and you will meet it in the next chapter together with a warning.</p>
<h3>Resetting a single file</h3>
<p>If you write a file name behind it, <code>git reset</code> does something different: <code>git reset -- app.py</code> takes the file out of the staging area and does not move the branch. In older guides you find this form everywhere. It does the same as <code>git restore --staged app.py</code>, only the newer name says more clearly what happens. If you come across it, you do not have to be afraid of the word reset in this case.</p>
''', kw=['git reset', 'reset --soft', 'reset --mixed', 'reset --hard', 'HEAD~1', 'commit --amend', 'undo last commit'])

K.lesson('revert', 'git revert: undo in public', f'''
<h3>The correction in the newspaper</h3>
<p>On Tuesday a newspaper prints a wrong date for a concert. On Wednesday it is noticed. Nobody can collect the forty thousand copies that lie on breakfast tables. So on Wednesday a correction appears: &ldquo;The date in yesterday&rsquo;s edition was wrong&rdquo;. Both editions remain in the archive, the mistake and the correction. Anyone who looks it up later understands what happened.</p>
<p><code>git revert</code> is this correction. It looks at what a commit changed and makes a new commit that does exactly the opposite. Lines that were added are taken out. Lines that were removed come back. The old commit remains where it was.</p>
{viz('gitsim', cmds='git commit -m "good"\ngit commit -m "bad"\ngit commit -m "more work"\ngit revert HEAD~1', show='log')}
<p>Four commands run here. &ldquo;good&rdquo;, &ldquo;bad&rdquo;, &ldquo;more work&rdquo;, and then <code>git revert HEAD~1</code>, which means the last but one commit, so &ldquo;bad&rdquo;. Look at the log. No commit has disappeared, and at the top there is a new one with the name <code>Revert "bad"</code>. The commit &ldquo;more work&rdquo; in between is untouched. That is the great difference from reset. A reset can only cut off from the end, like tearing off a strip of paper. A revert takes one single thing out of the middle.</p>
<p>And since only something is added at the end, everyone who already has the branch can simply go on. At the next pull they get one more commit, like any other.</p>
{fxs(fx('Undo a pushed commit', '<code>git revert &lt;commit&gt;</code>', 'Creates "Revert ..." as a new commit. --no-edit keeps the default message.', key=True),
     fx('Undo a merge commit', '<code>git revert -m 1 &lt;merge&gt;</code>', '-m 1 says parent 1 (the main line) is the side to keep.'))}
<p>The second card needs a word. A merge commit has two parents, and Git cannot know which of the two sides should count as &ldquo;before&rdquo;. <code>-m 1</code> says: the first parent, so the branch into which the merge was made. In practice this is nearly always the 1.</p>
{scene('Friday deploy rollback', '<p>A release goes out and checkout payments fail. The team does not reset main, because twenty people have pulled it and CI deployed from it. They run git revert on the bad merge commit, push, and the pipeline deploys the reverted code. On Monday they fix the bug properly and, because the revert is a normal commit, they can even revert the revert to bring the feature back.</p>')}
<p>The last sentence of the story sounds strange, &ldquo;revert the revert&rdquo;, but it is an everyday matter. The feature was good, only one part of it was broken. If you now merged the same branch again, Git would say that everything is already there, because the old commits are indeed in the history. So you take back the taking back, and on top of that comes the repair.</p>
<h3>A second example: the wrong discount</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A bookshop in Coimbra gives its regular customers a discount of ten per cent. On a Wednesday Duarte builds in a new rule for students. On Thursday the shop delivers it, together with four other changes by other people. On Friday the till notices that regular customers suddenly get twenty per cent.</p>
<p>Duarte&rsquo;s first thought is to set the main branch back to Wednesday. That would indeed take away his mistake. It would also take away the four other changes, among them the new opening hours, which are already printed on posters. And all colleagues who have fetched main since then would have commits that the server no longer knows.</p>
<p>So he looks for his own commit with <code>git log --oneline --author=Duarte -n 3</code> and types <code>git revert</code> with its id. Git makes a new commit in which exactly his lines are taken back. In the editor that opens he adds one sentence: &ldquo;Regular customers got 20 % because both rules were added together&rdquo;. Then he pushes, and a quarter of an hour later the till calculates correctly again.</p>
<p>The sentence in the message was worth more than the revert itself. When the rule for students is to come back in the following week, it says there what has to be solved first.</p>
<h3>A wrong belief: revert goes back to an old state</h3>
<p>The word misleads many people. In some other programs revert means &ldquo;make everything as it was then&rdquo;. In Git it means &ldquo;take back what this one commit did&rdquo;. If you revert a commit from last week, then everything that was made since then remains. If later commits built on it, there may be a conflict, and you solve it as you have learned. If you really want to see an old state, <code>git switch --detach</code> is the right way, and if a single file is to look as it did then, <code>git restore --source=&lt;commit&gt; file</code>.</p>
''', kw=['git revert', 'revert merge', 'revert -m 1', 'rollback', 'shared history'])

K.lesson('reflog', 'The reflog: your safety net', f'''
<h3>The till roll in the shop</h3>
<p>The owner of a small shop has deleted a sale from the till by mistake. It no longer appears in the daily report. But inside the machine runs a paper roll on which every key press is printed, also the deleting itself. She tears it off, finds the amount and enters it again.</p>
<p>Git has such a roll, and it is called the reflog. Each time HEAD moves, Git writes a line: from where, to where, and by which command. It does not matter whether a commit, a change of branch, a reset or a rebase was the cause. The log that you know from <code>git log</code> shows the history of the project. The reflog shows the history of your movements in it.</p>
{sh('Rescue after a bad hard reset', """git reset --hard HEAD~2
# oh no, those two commits were needed
git reflog
git reset --hard HEAD@{1}""", """HEAD is now at 51de0f4 Fix typo
51de0f4 HEAD@{0}: reset: moving to HEAD~2
a41f0c2 HEAD@{1}: commit: Add search by price
7c9e1d0 HEAD@{2}: commit: Add search box
51de0f4 HEAD@{3}: commit: Fix typo
HEAD is now at a41f0c2 Add search by price""")}
<p>Let us read this carefully, for it is the most important rescue in the whole course. The first line deletes the last two commits from the branch, and immediately afterwards comes the fright. Then <code>git reflog</code>. The newest movement is at the top. <code>HEAD@{{0}}</code> is the reset just made. <code>HEAD@{{1}}</code> is where HEAD stood before that, at <code>a41f0c2</code>, &ldquo;Add search by price&rdquo;. That is the place you want to go back to. The last command goes there, and both commits are there again.</p>
<p>It works because a reset does not delete commits. It only moves the sign. The commits lie there without a sign, and the reflog still knows their number.</p>
{viz('gitsim', cmds='git commit -m "good"\ngit commit -m "needed"\ngit reset --hard HEAD~1\ngit reset --hard HEAD@{1}', show='both')}
<p>In the animation, the text below the picture shows both the log and the reflog. After the first reset the circle &ldquo;needed&rdquo; has faded, and it is missing in the log. In the reflog it still stands. After the second reset the ring jumps back, and the circle is in full colour again. The reflog has become longer by one line, because even the rescue is a movement.</p>
{deep('How long does the reflog keep things?', '<p>By default reflog entries for commits that are no longer reachable from any branch expire after 30 days (gc.reflogExpireUnreachable) and other entries after 90 days (gc.reflogExpire). git gc then may delete the unreachable commits. Uncommitted work was never in any commit, so it was never in the reflog either. git fsck --lost-found can sometimes find blobs you once staged with git add.</p>')}
<p>Three limits are contained in this box, and they matter. The entries do not last for ever. The reflog exists only on your computer and is not sent along when you push, so it does not help on a new laptop. And it knows only commits. What was never committed, it has never seen.</p>
<h3>A second example: the deleted branch</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mirjam and Tobias write a cookbook for an allergy association in Graz. Tobias tidies up the branches and types <code>git branch -D desserts</code>. Two seconds later he realises that he meant <code>desserts-old</code>. In <code>desserts</code> lay eleven recipes that had not been merged anywhere.</p>
<p>Mirjam looks at the last line in his terminal. When deleting, Git prints it out itself: <code>Deleted branch desserts (was 9c41e7b).</code> In brackets stands the commit at which the sign had hung. She has him type <code>git branch desserts 9c41e7b</code>, and all eleven recipes are back.</p>
<p>If the terminal had already been closed, <code>git reflog</code> would have led to the same number, because Tobias had been standing on this branch the day before. The calm with which Mirjam did this came from one sentence that she had understood: deleting a branch takes away a sign and not the pages.</p>
{ladder(
    '<p>restore is an eraser for your page, reset is moving your bookmark back, revert is writing a new page that says "ignore what page 7 said", and the reflog is a diary of every place your bookmark has been.</p>',
    '<p>reset moves the branch ref and optionally the index and working tree. revert creates an inverse commit. restore copies a file from the index or a commit. The reflog records old values of HEAD and of each branch.</p>',
    '<p>reset with a path (git reset -- file) does not move HEAD: it copies that file\'s entry from a commit into the index, the opposite of git add. Pro Git calls the three trees HEAD, index and working directory, and every undo command is a copy between them.</p>',
    '<p>Version control research treats history as an append mostly log. Systems that forbid rewriting (for example some audit or regulated environments) rely on revert only, while Git allows rewriting locally and leaves policy to the server, where protected branches block force pushes.</p>')}
<h3>What you should take with you</h3>
<ul><li>First ask where the thing is and whether others already have it. The command follows from this.</li><li><code>git restore --staged</code> is harmless, <code>git restore</code> without it destroys changes for good.</li><li><code>git reset</code> moves the branch. Soft keeps everything ready, mixed keeps it in the folder, hard throws it away.</li><li>For commits that have been pushed there is <code>git revert</code>, which adds the opposite.</li><li>The reflog finds nearly every commit again. It does not find what you never committed.</li></ul>
<p>Something for today: in a trial repository make three commits, delete two with <code>git reset --hard HEAD~2</code> and get them back with the help of the reflog. Do it now, when nothing is at stake. On the day when you need it you will be nervous, and then it is good if your hands already know the way.</p>
''', kw=['reflog', 'HEAD@{1}', 'recover lost commit', 'gc.reflogExpire', 'fsck lost-found', 'three trees'])

K.quiz('e', 'You staged a file by mistake. Which command unstages it but keeps your edits?', ['git restore --staged file', 'git restore file', 'git reset --hard', 'git rm file'], 0, 'Staged.', '--staged copies HEAD back into the index only.')
K.quiz('e', 'Which undo is safe on a branch others have pulled?', ['git reset --hard', 'git revert', 'git rebase -i', 'git commit --amend'], 1, 'Adds a commit.', 'revert does not rewrite history.')
K.quiz('e', 'What does git commit --amend do?', ['Adds a new commit', 'Replaces the last commit with a corrected one', 'Deletes the last commit', 'Pushes'], 1, 'Fix the last one.', 'It makes a new commit that replaces the previous tip.')
K.quiz('m', 'git reset --soft HEAD~1 leaves the changes of the undone commit', ['Deleted', 'Staged', 'Unstaged', 'Stashed'], 1, 'Soft touches only HEAD.', 'The index still has them.')
K.quiz('m', 'git reset HEAD~1 (no mode) is the same as', ['--soft', '--mixed', '--hard', '--keep'], 1, 'Default.', 'Mixed resets the index but not your files.')
K.quiz('m', 'After git reset --hard HEAD~2 you want the commits back. Use', ['git revert', 'git reflog then git reset --hard HEAD@{1}', 'git pull', 'They are gone'], 1, 'Diary of HEAD.', 'The reflog remembers where HEAD was.')
K.quiz('m', 'Which of these can the reflog NOT recover?', ['A commit removed by reset --hard', 'Uncommitted edits removed by reset --hard', 'A deleted branch', 'Commits replaced by rebase'], 1, 'Never committed.', 'The reflog only knows commits.')
K.quiz('h', 'You need to revert a merge commit and keep main\'s side. Which flag?', ['-m 1', '-m 2', '--hard', '--no-ff'], 0, 'Mainline parent.', '-m 1 names the first parent as the line to keep.')
K.quiz('h', 'Is the reflog shared when you push?', ['Yes', 'No, it is local to each clone', 'Only for main', 'Only with --mirror'], 1, 'Local diary.', 'Each repository keeps its own reflog.')
K.quiz('x', 'git reset -- app.py (a path, no commit) does what?', ['Moves HEAD back', 'Copies app.py from HEAD into the index, the opposite of git add', 'Deletes app.py', 'Reverts app.py'], 1, 'Path form.', 'With a path, reset only updates the index entry.')

K.calc('e', 'Your branch is at C5. You run git reset --hard HEAD~2. Which commit number is HEAD at?', '3', 'Two back.',
       ['HEAD~1 = C4.', 'HEAD~2 = C3.', eq('HEAD at C3')], check=3)
K.calc('e', 'You revert 3 bad commits one by one. How many new commits appear?', '3', 'One per revert.',
       ['Each git revert makes one inverse commit.', '3 reverts.', eq('3 new commits')], check=3)
K.calc('m', 'Reflog (newest first): HEAD@{0} reset, HEAD@{1} commit C7, HEAD@{2} commit C6. To get back C7, which n do you use in HEAD@{n}?', '1', 'Where HEAD was before the reset.',
       ['HEAD@{0} is now.', 'HEAD@{1} is one move ago, C7.', eq('n = 1')], check=1)
K.calc('m', 'Default expiry: unreachable reflog entries after 30 days, others after 90. You reset away a commit 45 days ago. Is it still in the reflog? Answer 1 for yes, 0 for no.', '0', 'Unreachable since the reset.',
       ['After the reset no branch reaches the commit.', 'Unreachable entries expire after 30 days.', eq('45 > 30, so 0 (likely gone after git gc)')], check=0)
K.calc('h', 'You amend the last commit 3 times. How many commit objects exist for that one change, counting the original?', '4', 'Each amend makes a new one.',
       ['Original: 1.', 'Each amend creates a new commit: 3.', eq('1 + 3 = 4 objects, 3 of them unreachable')], check=4)
K.calc('h', 'Out of soft, mixed and hard, how many reset modes change your working tree files?', '1', 'Only one touches files.',
       ['soft: only HEAD.', 'mixed: HEAD and index.', eq('hard: also files, so 1')], check=1)

K.must('Where is it', 'Unstaged edit: git restore file. Staged: git restore --staged file. Local commit: reset or amend. Shared commit: revert.')
K.must('Reset modes', '--soft moves the branch only. --mixed (default) also resets the index. --hard also resets your files.')
K.must('Revert', 'Makes a new inverse commit. Safe on shared branches. Merge commits need -m 1.')
K.must('Reflog', 'Local diary of HEAD. git reflog, then git reset --hard HEAD@{n} or git branch rescue <id>. Unreachable entries expire after 30 days by default.')
K.must('Danger', 'reset --hard and restore throw away uncommitted edits, which no command can bring back.')

T = K.topic(
    slug='undo', topic='undo', step=(3, 'Undo, stash, tags and ignore rules', 'git-undo', 'Undo safely at every level, rescue lost commits, park work in the stash, mark releases with tags and keep junk out with .gitignore.', 'Intermediate'),
    title='Undoing things: restore, reset, revert and the reflog', short='Undo', badge='3.1', minutes=45, added='2026-11-02',
    lead='Pick the right undo for every situation, understand the three kinds of reset, revert in public, and rescue commits with the reflog.',
    desc='git restore and restore --staged, commit --amend, reset soft, mixed and hard, revert including merge commits, the reflog and its expiry, and the three trees model.',
    summary='restore, amend, the three reset modes, revert, reflog rescue and when each undo is safe.',
    keywords=['git reset', 'git revert', 'git restore', 'reflog', 'amend', 'undo commit', 'reset hard', 'recover'],
    recap='<p>Ask where the change is and whether it is shared. restore for files, reset for local commits, revert for shared ones, and the reflog when something seems lost.</p>')
