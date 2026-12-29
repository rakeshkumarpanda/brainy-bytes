# Chapter 1.2: the working tree, the staging area (index) and the repository, file states, add, commit, status,
# good commit messages. Sources: Pro Git 1.3 and 2.2, git-status (short format XY codes), git-add, git-commit manuals.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('areas', 'The three areas of a Git project', f'''
<h3>Packing a parcel for a friend</h3>
<p>On the kitchen table lies everything you might send to your friend: a book, a jar of honey, a scarf that still has to be finished, three letters, some wrapping paper. On the chair next to it stands an open box. You put in the book and the honey. The scarf stays on the table because it is not ready. Then you close the box, write on it what is inside, and take it to the shelf by the door, where the closed parcels stand.</p>
<p>There are three places here, and each has its own job. On the table you work, and it may look chaotic. In the open box lies what is supposed to go along this time. You can still take things out and put others in. On the shelf stand closed parcels, each with a label, and nobody opens them again to change something.</p>
<p>Git has exactly these three places. The table is your folder with the files you edit, called the working tree. The open box is the staging area, which Git itself also calls the index. The shelf is the repository, the collection of all commits. If you have understood these three, you have understood most of the messages that Git prints, because nearly all of them say in which of the three places something lies.</p>
{table(['Area', 'Also called', 'What it holds', 'Studio picture'], [
    ['Working tree', 'working directory', 'The files you see and edit in your folder', 'the studio floor'],
    ['Staging area', 'the index', 'The exact snapshot your next commit will save', 'the stage'],
    ['Repository', '.git directory, HEAD', 'Every commit ever made', 'the album']])}
<p>The table uses a second picture, a photo studio. The stage there is the same as the open box here. Choose the picture that suits you better, the thought is the same: between working and recording there is a place where you choose.</p>
{flow(('edit', 'change files in the working tree'), ('git add', 'copy the change to the staging area'), ('git commit', 'save the staging area as a new commit'), ('git push', 'send commits to a remote, covered in step 4'))}
<h3>The surprise with the scarf</h3>
<p>There is one thing about the open box that differs from a real one, and nearly everyone stumbles over it once. When you put a file into the staging area with <code>git add</code>, Git does not take the file. It takes a copy of its present state. The file stays on the table, and you can go on editing it. But the copy in the box does not change along with it.</p>
<p>Suppose you add <code>letter.txt</code> and afterwards notice a spelling mistake. You correct it in the editor and commit. The mistake is in the commit, because in the box lay the copy from before. To send the corrected version, you have to add the file again.</p>
{note('git commit saves what is staged, not what is in your file. If you edit a file after git add, the newer edit is not in the commit until you add it again.', 'warn')}
<h3>Watch the versions travel</h3>
{viz('areas')}
<p>In this animation you type the commands yourself, one per line, and <code>edit</code>, <code>new</code> and <code>delete</code> stand for what you would do in your editor. The four columns are the working tree, the staging area, the local repository and the remote, which is the copy on a server. A file is shown with its version, v1, v2 and so on. An orange box means that the next place on the right does not have this version yet.</p>
<p>Leave the example as it is and press Step. First <code>app.py</code> is edited, so v2 lies in the working tree and the box there is orange. After <code>git add</code> v2 also lies in the staging area. Then the file is edited again, and now there are three different states at once: v3 on the table, v2 in the box, v1 on the shelf. This is the moment that counts. Press Step once more for the commit, and look which version arrives on the shelf. It is v2. The commit took what lay in the box, not what lies on the table.</p>
<p>Two more steps bring v3 into a second commit, and <code>git push</code> then sends both commits to the remote. Below the picture you can read all along what <code>git status --short</code> would say. After that, try the third suggestion under the picture. It shows the way back: <code>git restore --staged</code> takes a file out of the box, and <code>git restore</code> throws away what you did on the table.</p>
<h3>Why the box is worth it</h3>
<p>Beginners often ask why there is this intermediate step at all. The answer is that people do not work as neatly as they would like to. You want to repair a fault, on the way you see a typing error in another file, then a badly chosen name, and in the end you have changed four files for three reasons. Without the staging area all of it would end up in a single commit called &ldquo;various&rdquo;. With it you first put in the two files of the repair and commit, then the typing error, then the name. Three parcels, three labels, and later each can be found, understood or reversed on its own.</p>
''', kw=['working tree', 'staging area', 'index', 'repository', 'HEAD', 'three areas', 'git add', 'git commit'])

K.lesson('states', 'File states and git status', f'''
<h3>The list at the changing room</h3>
<p>A swimming pool keeps a list of the lockers. Some numbers are not on it, because those lockers are not rented to anybody. Of the others the list knows whether they are untouched, whether somebody has changed something, and whether the change has been noted.</p>
<p>For Git each file in your folder is one of these lockers. The first question is always whether Git knows the file. A file it knows is called tracked. A file it has never been told about is called untracked, and Git leaves it alone. This is on purpose. A newly created file might be a note with a password or a trial that nobody should see. Git never takes it along without being asked.</p>
<p>A tracked file can then be in three states. Unmodified means that it is exactly as in the last commit. Modified means that you changed it and have not staged the change. Staged means that the change lies ready for the next commit. And since the staging area holds a copy, a file can be staged and modified at the same time, just like <code>app.py</code> a moment ago.</p>
{table(['State', 'Meaning', 'How it gets there', 'Short code'], [
    ['Untracked', 'New file Git is not watching', 'You create it', '<code>??</code>'],
    ['Unmodified', 'Same as the last commit', 'After a commit or checkout', '(not listed)'],
    ['Modified', 'Changed, not staged', 'You edit a tracked file', '<code> M</code>'],
    ['Staged', 'Change is in the index', 'git add', '<code>M </code> or <code>A </code>'],
    ['Staged and modified again', 'Index has one version, the folder a newer one', 'edit after git add', '<code>MM</code>']])}
<h3>Two letters that say everything</h3>
<p><code>git status</code> in its long form writes whole sentences and names the matching command for each case. That is good for the beginning. After a few weeks you will prefer the short form.</p>
{fxs(
    fx('Short status', '<code>git status -s</code>  →  <code>XY path</code>', 'X compares the index with HEAD (what is staged). Y compares the working tree with the index (what is not staged yet). ?? means untracked.', key=True),
    fx('Long status', '<code>git status</code>', 'Lists staged changes, unstaged changes and untracked files, with the command to undo each.'))}
<p>In the short form two characters stand in front of each file name. The left character describes the box, that is, the difference between the last commit and the staging area. The right character describes the table, that is, the difference between the staging area and your folder. If you remember left as &ldquo;ready&rdquo; and right as &ldquo;still open&rdquo;, you can read each line without the table.</p>
{sh('Read the short status', """git status -s""", """ M README.md
MM app.py
 D old.txt
A  new.py
?? notes.txt""")}
{steps('Read each line', ['README.md has a space then M: changed in the folder, nothing staged.', 'app.py has MM: one change staged, and another change made after that.', 'old.txt has D in the second column: deleted from the folder but not staged.', 'new.py has A: a new file added to the index.', eq('notes.txt has ??: untracked, git add notes.txt to start tracking it')])}
<p>The easiest one to misread is the first, because the space in front of the M is easy to overlook. <code> M</code> with a space means changed and not staged. <code>M </code> with the space behind it means staged. The two differ only by the position of one letter, and the consequence is that the next commit contains the change or does not contain it. Many terminals help with colour: green for the left column, red for the right one.</p>
<h3>A second example: the programme of the village choir</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Matteo Ferrari looks after the website of a choir in a village near Trento. It consists of six files. On Friday evening he wants to publish the programme of the summer concert. He changes <code>programme.html</code>, adds it with <code>git add</code> and is about to commit when his phone rings. It is the conductor. The second song is cancelled.</p>
<p>Matteo opens the file, deletes the line, saves and commits. Then he sends the commit to the server. Twenty minutes later the soprano writes that the cancelled song is still on the page.</p>
<p>He looks at his own file. The song is not there. He reloads the page. The song is there. For a quarter of an hour he suspects the browser, the server and the web host. Only then does he type <code>git status -s</code>, and it says <code> M programme.html</code>. The right column says: there is something on the table that is not in the box. The commit contained the copy from before the phone call.</p>
<p>The command to repair it is short: add again, commit again, send again. The lesson is about the order in which he searched. <code>git status</code> takes no time and changes nothing. If it is the first thing you type when something is puzzling, and the last thing before each commit, then this whole kind of confusion disappears. From then on Matteo typed it before every commit, and in the short form it is only a few characters.</p>
''', kw=['git status', 'status -s', 'untracked', 'modified', 'staged', 'XY codes', 'porcelain'])

K.lesson('commit', 'Adding and committing well', f'''
<h3>The labels in the cellar</h3>
<p>In the cellar stand forty jars of jam. On some of them is written &ldquo;Plum, September, little sugar, from the tree behind the house&rdquo;. On others there is &ldquo;Jam&rdquo;. On a dark winter evening you know at once which kind of label you are thankful for. The person who wrote &ldquo;Jam&rdquo; was not lazy. They knew perfectly well what was inside at that moment. They only forgot that in January they would no longer know.</p>
<p>A commit is such a jar. What belongs in it you decide with <code>git add</code>, and the label is the commit message. Both deserve a little care, and this lesson is about both.</p>
{fxs(
    fx('Stage', '<code>git add &lt;file&gt;</code>, <code>git add .</code>, <code>git add -p</code>', 'git add . stages everything under the current folder. -p asks about each changed piece (hunk) so you can stage part of a file.', key=True),
    fx('Commit', '<code>git commit -m "message"</code>', 'Saves the staging area. Without -m Git opens your editor for a longer message.', key=True),
    fx('Stage tracked files and commit', '<code>git commit -am "message"</code>', '-a stages every change to tracked files first. New untracked files are not included.'),
    fx('Remove and rename', '<code>git rm &lt;file&gt;</code>, <code>git mv &lt;old&gt; &lt;new&gt;</code>', 'Changes the folder and stages the change in one step. git rm --cached keeps the file on disk but stops tracking it.'))}
<p>Four remarks on these cards. <code>git add .</code> is convenient and dangerous, because it takes everything in the present folder, also the file you had forgotten. So look at <code>git status</code> before the commit. The <code>-a</code> of the third card skips the box and takes all changes to known files, but no new files. This is why a commit made with <code>-am</code> often lacks the one new file on which all the others depend. <code>git mv</code> and <code>git rm</code> do in one step what you would otherwise do with two commands. And <code>git rm --cached</code> is the way to make Git forget a file that you would like to keep, for example a local settings file.</p>
{sh('Two clean commits from one messy afternoon', """git status -s
git add src/login.py
git commit -m "Fix crash when the password is empty"
git add -p src/search.py
git commit -m "Add search by price"
git status -s""", """ M src/login.py
 M src/search.py
[main 4e1d2aa] Fix crash when the password is empty
 1 file changed, 2 insertions(+)
[main 9b07c31] Add search by price
 1 file changed, 14 insertions(+)
 M src/search.py""")}
<p>Look at the last line of the output. After both commits <code>src/search.py</code> is still in the list, with the M on the right. That is not a mistake. With <code>git add -p</code> only a part of the changes in this file was chosen. The rest is still unfinished and stays on the table. Two finished things are recorded, and the half finished third is not in the way.</p>
<h3>How big should a commit be</h3>
<p>A useful test is the word &ldquo;and&rdquo;. If you need it in the summary, as in &ldquo;Fix login and rename buttons and update prices&rdquo;, then there are three jars in one. The opposite also exists: twelve commits, each with one corrected letter. The right size is a change that has one reason. It may touch one line or twelve files. If the reason is one, the commit is one.</p>
<p>There is a practical benefit to this. When it later turns out that the new price rule was wrong, Git can take back a single commit. If this commit also contains the login repair, the repair disappears along with it.</p>
<h3>A good commit message</h3>
{table(['Rule', 'Good', 'Bad'], [
    ['Short summary line, about 50 characters', 'Fix crash when the password is empty', 'fixed stuff'],
    ['Imperative mood, as if giving an order', 'Add search by price', 'Added search, adding search'],
    ['Blank line, then the why in the body', 'Users saw a 500 error on empty input...', '(nothing)'],
    ['One logical change per commit', 'One bug fix', 'Bug fix plus renaming plus new feature']])}
<p>The second row, the imperative, puzzles many people. The summary should read like an instruction: add search by price, not added. One explanation helps to remember it. Put the words &ldquo;If you apply this commit, it will&rdquo; in front of your line. &ldquo;If you apply this commit, it will add search by price&rdquo; sounds right. &ldquo;It will added search&rdquo; does not. Git itself writes its automatic messages in the same form, for example <code>Merge branch 'feature'</code>.</p>
<p>The third row is the most valuable. What was changed Git shows by itself, line by line. Why only you know. So the text below the blank line should answer what a reader cannot see in the code: which complaint was the reason, which other solution you tried, and why this one stayed. For a typing error the summary is enough. For a strange looking line it is not.</p>
{note('Conventional Commits is a popular format: feat: add search by price, fix: handle empty password, docs: update README. Tools read it to make changelogs and choose the next version number.', 'tip')}
{scene('the 2 a.m. bug hunt', '<p>A shop site breaks at night. The on call developer runs git log and sees "Fix rounding of discount prices" from yesterday. One command, git show, displays the exact lines. Twenty minutes later the cause is found. With a message like "update" and a commit that touched forty files, the same search takes hours.</p>')}
<h3>A second example: the measuring station on the roof</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Two pupils, Jakub and Alžběta, look after a weather station on the roof of a school in Olomouc. A small program reads the thermometer every ten minutes and writes the value into a table. In May the values are suddenly two degrees too high on every sunny afternoon.</p>
<p>Alžběta searches the history of the program. She finds a commit from March. Its summary says &ldquo;Subtract 2 degrees between 12 and 16 o&rsquo;clock, sensor gets direct sun&rdquo;. And she finds another one from the end of April with the summary &ldquo;cleanup&rdquo;. It touches nine files, and among a lot of moved lines one line has disappeared, the one that subtracts the two degrees. Whoever cleaned up saw a strange number without an explanation and thought it was left over from a test.</p>
<p>Two commits, two labels. With the first she understood within ten seconds what the line was for. With the second she had to read through nine files. And one more thing can be learned here. The explanation stood in the history but not next to the line. If a line looks wrong and is right, a short comment in the program itself is worth it, because not everyone who cleans up asks the history first.</p>
''', kw=['git add -p', 'git commit -m', 'commit -am', 'git rm', 'git mv', 'commit message', 'conventional commits', 'atomic commit'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the desk to the index file</h3>
{ladder(
    '<p>Your folder is your desk. The staging area is a tray where you put the pages you want to send. A commit is putting the tray in an envelope with a note and filing it forever.</p>',
    '<p>The index is a binary file, .git/index, that lists every tracked path with its blob id, mode and file metadata. git add writes blobs and updates the index. git commit turns the index into tree objects and makes a commit that points to the top tree and to its parent.</p>',
    '<p>Because the index caches file size and modification time, git status can skip hashing unchanged files, which keeps it fast on large repositories. During a merge the index can hold up to three versions of a path (stages 1, 2 and 3 for base, ours and theirs), which is how Git tracks a conflict.</p>',
    '<p>Studies of commit history show that tangled commits, which mix unrelated changes, hurt tools that find the commit that caused a bug and tools that predict defects. Research tools try to untangle such commits automatically, which is one reason the habit of small commits matters beyond style.</p>')}
<p>The second and third boxes explain why Git is so quick even in large projects. The staging area is a real file, <code>.git/index</code>. For each known file it holds the name of the stored content and in addition the size and the time of the last change. When you type <code>git status</code>, Git compares size and time first. Only if they differ does it read the file itself. With fifty thousand files of which three were changed, almost everything is skipped.</p>
<p>From this also follows a small fact that surprises many people. The staging area is never empty. After a commit it contains exactly the state of that commit, and &ldquo;nothing staged&rdquo; only means that it does not differ from the last commit.</p>
{deep('git add -p in practice', '<p>Git shows one hunk at a time and asks Stage this hunk [y,n,q,a,d,s,e,?]. y stages it, n skips it, s splits it into smaller hunks, e lets you edit the hunk by hand, q quits. Afterwards git diff --staged shows what is staged and git diff what is left.</p>')}
<h3>Choosing single lines</h3>
<p>The box describes <code>git add -p</code>, and it is worth trying this once at leisure. The p stands for patch. Git goes through your changes piece by piece and asks for each one whether it should go into the box. A piece is called a hunk. You answer with a single letter and Enter. <code>y</code> takes the hunk, <code>n</code> leaves it on the table, and <code>s</code> cuts it into smaller ones if there are unchanged lines in between. With <code>?</code> you get an explanation of all the letters.</p>
<p>There is a second benefit that has nothing to do with sorting. While you answer, you read each of your changes once more. The forgotten test output, the commented out line and the password you had written in for a quick trial all pass before your eyes. Many experienced people use this command for that reason, even when they want to take everything in the end.</p>
<h3>A wrong belief: the staging area is an annoying extra step</h3>
<p>If you work alone and always commit everything, <code>git commit -am</code> is indeed enough, and there is nothing wrong with it on a quiet day. The staging area proves itself on the other days. You are in the middle of a longer change when somebody calls because of a fault. You repair it in one file, add only this one file and commit. The longer change stays on the table, unfinished and untouched. Without the box you would now have to choose between publishing something half finished and putting the repair off.</p>
<h3>What you should take with you</h3>
<ul><li>There are three places: the folder in which you work, the staging area in which you choose, and the repository in which things are recorded.</li><li><code>git add</code> takes a copy of the present state. Whoever edits afterwards has to add again.</li><li>In <code>git status -s</code> the left letter stands for ready and the right one for still open.</li><li>One commit has one reason, and the message says why.</li><li><code>git add -p</code> picks out single pieces and makes you read your own changes.</li></ul>
<p>Something for today: change two different things in one of your files, one at the top and one at the bottom. Turn them into two commits with <code>git add -p</code>, and type <code>git status -s</code> after each step. If you can predict both letters before you press Enter, this chapter has done its job.</p>
''', kw=['index file', 'stages 1 2 3', 'tangled commits', 'git add -p'])

K.quiz('e', 'Which area holds the snapshot your next commit will save?', ['Working tree', 'Staging area (index)', 'Remote', 'The reflog'], 1, 'The stage.', 'git commit turns the staging area into a commit.')
K.quiz('e', 'git status -s shows ?? before a file. What does that mean?', ['Conflict', 'Untracked', 'Deleted', 'Staged'], 1, 'Never added.', '?? means Git has never tracked this file.')
K.quiz('e', 'Which command stages every change under the current folder?', ['git commit .', 'git add .', 'git stage --all-files', 'git push .'], 1, 'Dot means here.', 'git add . stages new, changed and deleted files under the current folder.')
K.quiz('m', 'You add app.py, then edit it again and commit without adding. What is in the commit?', ['The newest edit', 'The version you added', 'Nothing', 'Both versions'], 1, 'Commit saves the index.', 'The second edit stays in the working tree, shown as MM before the commit.')
K.quiz('m', 'What does MM mean in git status -s?', ['Merged twice', 'Staged change plus a newer unstaged change', 'Moved file', 'Merge conflict'], 1, 'Two columns.', 'X = M (index differs from HEAD) and Y = M (folder differs from index).')
K.quiz('m', 'git commit -am "msg" includes', ['All files including new ones', 'Changes to already tracked files only', 'Only staged files', 'Nothing'], 1, '-a and new files.', 'New untracked files still need git add.')
K.quiz('m', 'Which commit message follows the usual advice best?', ['changes', 'Fixed the bug.', 'Fix crash when the password is empty', 'FIX!!!'], 2, 'Imperative, specific.', 'Short, imperative, says what changed.')
K.quiz('h', 'You want to commit only half of the changes in one file. Use', ['git add -p', 'git commit --half', 'git split', 'git add -u'], 0, 'Patch mode.', 'git add -p asks hunk by hunk.')
K.quiz('h', 'git rm --cached secrets.env does what?', ['Deletes the file from disk', 'Stops tracking it but keeps it on disk', 'Encrypts it', 'Removes it from all old commits'], 1, 'Cached means the index.', 'It removes the path from the index only. Old commits still contain it.')
K.quiz('x', 'During a merge conflict, how many versions of one path can the index hold?', ['1', '2', '3', '4'], 2, 'Base, ours, theirs.', 'Stages 1, 2 and 3 hold base, ours and theirs until you resolve and git add.')

K.calc('e', 'git status -s prints 3 lines starting with ??, 2 with space M and 1 with M space. How many files have unstaged changes to tracked files?', '2', 'Second column M.',
       ['?? lines are untracked, not tracked changes.', '" M" means modified, not staged: 2 files.', eq('Answer 2')], check=2)
K.calc('e', 'You change 4 files and run git add on 3 of them, then commit. How many files are in that commit as changed?', '3', 'Only staged files.',
       ['The commit saves the index.', '3 files were staged.', eq('3 files changed in the commit')], check=3)
K.calc('m', 'HEAD has a.py v1, the index has a.py v2, the folder has a.py v2. What are the two status letters? Type them with no space for a blank, answer as the count of letters that are M.', '1', 'X compares index with HEAD, Y folder with index.',
       ['X: index v2 vs HEAD v1, different: M.', 'Y: folder v2 vs index v2, same: blank.', eq('Code "M " has 1 M')], check=1)
K.calc('m', 'A summary line should stay near 50 characters. "Fix rounding of discount prices on the checkout page" has how many characters?', '52', 'Count letters and spaces.',
       ['Count each word plus the spaces between words.', 'Fix(3) rounding(8) of(2) discount(8) prices(6) on(2) the(3) checkout(8) page(4) = 44 letters.', eq('44 letters + 8 spaces = 52 characters')], check=len('Fix rounding of discount prices on the checkout page'))
K.calc('h', 'You stage 2 hunks out of 5 in a file with git add -p and commit. How many hunks still show in git diff?', '3', 'The rest stay unstaged.',
       ['5 hunks changed.', '2 went into the commit.', eq('5 − 2 = 3 hunks left in git diff')], check=3)
K.calc('h', 'A day of work: 1 bug fix, 1 refactor, 1 feature, each touching different files. With one commit per logical change, how many commits?', '3', 'One per logical change.',
       ['Bug fix: 1.', 'Refactor: 1.', eq('Feature: 1, total 3')], check=3)

K.must('Three areas', 'Working tree (your files), staging area or index (next snapshot), repository (all commits). add moves changes to the index, commit saves the index.')
K.must('Status codes', 'git status -s prints XY: X staged (index vs HEAD), Y unstaged (folder vs index). ?? untracked, MM staged and changed again.')
K.must('Commit saves the index', 'Edits made after git add are not in the commit until you add again. commit -a stages tracked files only.')
K.must('Partial staging', 'git add -p stages hunk by hunk so one file can feed two clean commits.')
K.must('Good messages', 'Short imperative summary near 50 characters, blank line, then why. One logical change per commit.')

T = K.topic(
    slug='three-areas', topic='three-areas', step=(1, 'Getting started with Git', 'git-start', 'What version control is, how Git thinks, the three areas of a repository, and how to read history and differences.', 'Beginner'),
    title='The three areas: working tree, staging area and repository', short='Three areas', badge='1.2', minutes=40, added='2026-11-02',
    lead='See how a change travels from your folder to the staging area to a commit, read every git status code, and write commits a teammate can understand.',
    desc='The working tree, the index and the repository, file states, git status long and short format, git add and add -p, git commit and commit -a, git rm and mv, and good commit messages.',
    summary='Working tree, staging area and repository, file states and status codes, add, add -p, commit and good commit messages.',
    keywords=['staging area', 'index', 'working tree', 'git status', 'git add', 'git commit', 'commit message', 'untracked'],
    recap='<p>A change goes from your folder to the index with git add and into history with git commit. git status -s tells you exactly where every file stands.</p>')
