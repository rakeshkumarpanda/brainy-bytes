# Chapter 2.3: rebase, interactive rebase, --onto, autosquash, the golden rule, cherry-pick, merge versus rebase.
# Sources: Pro Git 3.6 and 7.6, git-rebase and git-cherry-pick manuals (--update-refs since Git 2.38).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('rebase', 'Rebase: move your work onto a new base', f'''
<h3>The letter that begins with &ldquo;yesterday&rdquo;</h3>
<p>On Monday you write three pages about your garden for a club magazine. They begin with the sentence &ldquo;As you could read on page two&rdquo;. On Wednesday the editor inserts a new article, and page two has become page four. You now have two options. You add a note to the end of the magazine that explains how the two belong together. Or you take your three pages, read the new article, and write your pages out once more so that they fit the new magazine. The reader then never notices that it had once been different.</p>
<p>The note is the merge. Writing the pages out again is the rebase.</p>
<p>In Git terms: you began your branch at a certain commit of main, and this commit is its base. In the meantime main has gone on. <code>git rebase main</code> takes your commits one after the other, puts them aside, goes to the newest commit of main and makes each of them again there. Afterwards it looks as if you had only begun today.</p>
{viz('gitsim', cmds='git switch -c feature\ngit commit -m "add button"\ngit commit -m "style button"\ngit switch main\ngit commit -m "fix typo"\ngit switch feature\ngit rebase main\ngit switch main\ngit merge feature')}
<p>Here the example runs through from beginning to end, and the seventh step is the decisive one. Before it, C1 and C2 hang on feature and C3, &ldquo;fix typo&rdquo;, on main. Then comes <code>git rebase main</code>. Two new circles appear, C1&rsquo; and C2&rsquo;, and they sit behind C3. The old ones fade.</p>
<p>Look at the small stroke behind the numbers. C1&rsquo; is not the commit C1 that has moved. It is a new one with the same content and the same message but with a different parent. And since the parent goes into the calculation of the id, the new commit also has a new id. The old commit is still there for a while, only no branch points to it any longer. All the rules in this chapter follow from this one fact: a rebase copies, it does not move.</p>
<p>In the last step feature is merged into main, and this is now a fast-forward. main only has to slide forward, and the history is a straight line.</p>
{fxs(
    fx('Rebase the current branch', '<code>git rebase &lt;upstream&gt;</code>', 'Replays the commits of HEAD that are not in upstream on top of upstream.', key=True),
    fx('Continue, skip or stop', '<code>git rebase --continue</code>, <code>--skip</code>, <code>--abort</code>', 'After fixing a conflict: git add, then --continue. --abort returns to before the rebase.', key=True),
    fx('Move a range somewhere else', '<code>git rebase --onto &lt;newbase&gt; &lt;oldbase&gt; [&lt;branch&gt;]</code>', 'Takes the commits after oldbase and replays them on newbase.'),
    fx('Update stacked branches too', '<code>git rebase --update-refs</code>', 'Also moves other branches that point at commits being rewritten (Git 2.38 and later).'))}
<h3>When a conflict comes along the way</h3>
<p>Since the commits are made again one at a time, each of them can clash with the new main. Git then stops at this commit. You repair the place, type <code>git add</code> and then <code>git rebase --continue</code>, and it goes on with the next one. Not <code>git commit</code>, because Git makes the commit by itself when it continues.</p>
<p>If it becomes too much, <code>git rebase --abort</code> takes you back to where you were before the start. This works at any time as long as the rebase is still running.</p>
<p>There is a peculiarity here that confuses everyone at first: during a rebase ours and theirs are swapped. This is not an error, and the next chapter explains it.</p>
{note('Rebased commits are copies with new ids, because their parent changed. Anyone who had the old ones now has commits that no longer exist on the branch.', 'warn')}
<h3>A second example: Runa and the travel guide</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Runa Eriksen writes texts for the website of a hostel in Tromsø. On Monday she begins a page about the northern lights on a branch of her own. By Thursday three commits have come together. In the meantime somebody has rebuilt the whole navigation on main, and all pages now need a line at the top that hers does not have.</p>
<p>If she merged main into her branch, a merge commit would be made there, and on the next day, when main has gone on again, another one. After two weeks half of her history would consist of sentences like &ldquo;Merge branch &rsquo;main&rsquo;&rdquo;. Whoever wants to look at her page would have to read around them.</p>
<p>Instead she types <code>git rebase main</code> every morning. Usually it takes a second and prints a single line. On Thursday it stops at her first commit, because the new line stands exactly where her title is. She puts the two in the right order, continues, and the remaining two commits run through. At the end her branch contains three commits, and each of them says something about the northern lights.</p>
<p>The regular rhythm is part of the trick. Each time she only has to deal with what happened on one day.</p>
<h3>Moving a branch from one tree to another</h3>
<p>The third card, <code>--onto</code>, is for a special case that sounds harder than it is. You began a branch <code>photos</code> not from main but from the branch <code>gallery</code>, because you needed something from there. Now it is decided that gallery will not be published. Your photos are supposed to be, though.</p>
<p>You tell Git three things: where to, from where on, and which branch. <code>git rebase --onto main gallery photos</code> reads: take everything that photos has beyond gallery, and place it on main. The commits of gallery stay behind. You can imagine a cutting from a plant. You cut at a certain place and put the upper part into a different pot.</p>
''', kw=['git rebase', 'rebase main', 'replay commits', 'linear history', 'rebase --continue', 'rebase --abort', 'rebase --onto', 'update-refs'])

K.lesson('golden', 'The golden rule, and merge versus rebase', f'''
<h3>The house number that somebody else has written down</h3>
<p>You have moved within the same street, from number 12 to number 20. As long as nobody knew your address, that is your own affair. But if you had given number 12 to thirty friends, then on Saturday thirty people will be standing in front of the wrong door. The move itself is harmless. What does the damage is that others were relying on the old address.</p>
<p>With commits it is exactly like this. After a rebase they have new ids, and the old ones no longer lead to your branch. If nobody but you has these commits, it does not matter. If a colleague has already built on them, their work now hangs on commits that have officially disappeared. When you both bring your work together, everything turns up twice, once with the old and once with the new ids.</p>
<p>From this comes the golden rule: do not rebase commits that others may already have. Your own branch on which only you work, you may tidy up as you like. A branch such as main, which everyone fetches, you never touch in this way.</p>
{table(['', 'Merge', 'Rebase'], [
    ['History', 'True record, with merge commits', 'Clean straight line, rewritten'],
    ['Commit ids', 'Unchanged', 'New ids for replayed commits'],
    ['Safe on shared branches', 'Yes', 'No, only on your own branch'],
    ['Conflicts', 'Solved once, in the merge commit', 'May be solved once per replayed commit'],
    ['Good for', 'Bringing a finished feature into main', 'Updating your feature branch with main before review']])}
<p>In this table the row on conflicts is easily overlooked. With a merge you see everything at once and solve it once. With a rebase you can stop at each commit. If you changed the same line in five commits, and it was changed on main as well, you may have to answer the same question five times. For a long branch with many conflicts a merge is therefore often less work.</p>
{sh('A common, safe habit', """git switch feature/search
git fetch origin
git rebase origin/main
# fix conflicts if any, run the tests
git push --force-with-lease""")}
<p>This is the order many people follow every day before they ask someone to look at their work. <code>git fetch</code> gets the news from the server without changing anything of yours. <code>git rebase origin/main</code> places your commits on top. Then the conflicts and then the tests, because a rebase can break a program just as a merge can. At the end comes a push with an addition, since the branch on the server still has the old commits, and Git would refuse a normal push.</p>
{note('After rebasing a branch you already pushed, a normal push is rejected. Use --force-with-lease, never plain --force, and only on a branch that is yours. Chapter 4.1 explains why.', 'warn')}
{scene('the pull request that went stale', '<p>A reviewer asks Ravi to update his pull request because main moved. He rebases onto origin/main, reruns the tests locally, and force pushes with lease. The pull request shows his three commits neatly on top of the latest main, and the CI checks run again on code that matches what will be merged.</p>')}
<h3>A second example: the double commits of Szeged</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Bence and Lilla both work on the branch <code>ticket-shop</code> of a small theatre in Szeged. Bence has rebased his own branches many times and knows it as a good habit. On Tuesday morning he does it with the shared one. He pushes with force, and for him everything looks tidy.</p>
<p>Lilla had made two commits on the old state on Monday evening. On Tuesday she types <code>git pull</code>. Git compares her state with that of the server and finds that the two have separated far back. It merges them. Afterwards the log shows eleven commits that exist twice, with the same messages and different ids. Two of them clash with their own copies, and Lilla gets conflicts in lines she has never touched.</p>
<p>It took them the morning to clear this up. In the end Lilla created a new branch from the state on the server and brought her two commits over one at a time, with the command that comes in the last lesson of this chapter.</p>
<p>Nobody had typed a wrong command. What was missing was a conversation. A shared branch may be rebased if everyone knows about it beforehand and has nothing open on it. A short message, &ldquo;I am rebasing ticket-shop at noon, please push everything by then&rdquo;, would have been enough. Whoever does not want to arrange this merges instead.</p>
''', kw=['golden rule of rebasing', 'merge vs rebase', 'force-with-lease', 'shared branch', 'rewrite history'])

K.lesson('interactive', 'Interactive rebase: tidy your commits before review', f'''
<h3>Tidying up before the guests arrive</h3>
<p>While cooking, the kitchen looks like a battlefield. Peelings lie next to the sink, a pan was used by mistake, and the first attempt at the sauce is in the bin. Nobody minds. But before the guests come in, you wipe the table. You do not do it to pretend that cooking is always neat. You do it because the guests came to eat and not to inspect the bin.</p>
<p>Your commits look like the kitchen. &ldquo;Add search box&rdquo;, &ldquo;WIP&rdquo;, &ldquo;fix typo in search&rdquo;, &ldquo;really fix it now&rdquo;. That is all right while you are working, since many small commits are a good safety net. But the person who is supposed to look at your work has to read four commits of which two only repair the other two.</p>
<p>With the interactive rebase you wipe the table. <code>git rebase -i HEAD~4</code> opens your editor with a list of the last four commits.</p>
{sh('The todo list Git opens', """pick a1b2c3d Add search box
pick b2c3d4e WIP
pick c3d4e5f fix typo in search
pick d4e5f6a Add search by price""")}
<p>Watch the order. Here the oldest is at the top, the other way round from <code>git log</code>. This is because it is a work list that Git processes from top to bottom. In front of each line stands a word, and this word you change.</p>
{table(['Command', 'Effect'], [
    ['pick', 'keep the commit as it is'],
    ['reword', 'keep the change, edit the message'],
    ['edit', 'stop after this commit so you can amend it or split it'],
    ['squash', 'meld into the previous commit and combine the messages'],
    ['fixup', 'meld into the previous commit and throw this message away'],
    ['drop', 'remove the commit'],
    ['(change the order of lines)', 'reorder the commits']])}
<p>Let us do it for the list above. The commit &ldquo;WIP&rdquo;, which stands for work in progress, belongs to the search box, and so does the corrected typing error. So you write <code>fixup</code> in front of both. The first line and the last one stay at <code>pick</code>. You save, close the editor, and Git builds the history anew. Two commits are left, &ldquo;Add search box&rdquo; and &ldquo;Add search by price&rdquo;, and each one is complete in itself. The person who reads them does not find out that there was a typing error, and they do not miss anything.</p>
<p>The difference between <code>squash</code> and <code>fixup</code> is only the message. With <code>squash</code> you may combine the texts, with <code>fixup</code> the text of the second is thrown away. For &ldquo;WIP&rdquo; there is nothing worth keeping.</p>
{fxs(fx('Prepare a fixup now, squash later', '<code>git commit --fixup=&lt;commit&gt;</code> then <code>git rebase -i --autosquash &lt;base&gt;</code>', 'The fixup! commit is moved next to its target and marked fixup automatically.', key=True))}
<p>This card is for people who notice an error in an earlier commit while they are working. You make the correction immediately and tell Git which commit it belongs to. Later, when tidying up, Git sorts it into the right place by itself. So you do not have to remember anything.</p>
<p>Newer versions of Git also have a command named <code>git history</code>, which offers some of these steps directly, for example combining commits. It is still marked as experimental, so for the time being the interactive rebase remains the tool to learn.</p>
{note('Interactive rebase rewrites history. Use it on commits that only you have, usually right before opening or updating a pull request.', 'tip')}
<h3>A wrong belief: a tidied history is a lie</h3>
<p>Some people have a bad feeling about this. After all, it was different in reality. Think about what the history is for. It is not a diary of your afternoon. It is an explanation for the next person: this was changed, for this reason. A scientist also does not print every failed attempt in the order in which it happened, but writes down what can be followed.</p>
<p>There is one limit, however. If something you tried and gave up is instructive, it belongs in the message. &ldquo;First tried with a cache, that was slower because of the many small requests&rdquo; saves the next person a whole day.</p>
''', kw=['interactive rebase', 'rebase -i', 'pick', 'reword', 'edit', 'squash', 'fixup', 'drop', 'autosquash', 'commit --fixup'])

K.lesson('cherry', 'Cherry-pick: copy one commit', f'''
<h3>One recipe out of the whole book</h3>
<p>Your neighbour has a thick folder with her own recipes. You only want the one for the plum cake. You do not copy the folder, and you do not merge your collection with hers. You copy this one page and put it into your folder.</p>
<p><code>git cherry-pick</code> does this with a commit. It takes the change that this commit made and carries it out once more on your present branch. The result is a new commit with a new id, the same message and the same author.</p>
<p>The most frequent use looks like this. A version 1.0 of your program has been delivered, and for it there is a branch of its own on which only repairs happen. On main the work for 2.0 continues. Then somebody finds a crash and repairs it on main. The customers with version 1.0 also need this repair, but they are not supposed to get the half finished 2.0. So you fetch exactly this one commit.</p>
{viz('gitsim', cmds='git switch -c release/1.0\ngit switch main\ngit commit -m "new feature"\ngit commit -m "fix crash"\ngit switch release/1.0\ngit cherry-pick main\ngit tag v1.0.1')}
<p>In the animation main gets two commits, C1 &ldquo;new feature&rdquo; and C2 &ldquo;fix crash&rdquo;. Then you go to the branch <code>release/1.0</code>, which is still at the beginning, and <code>git cherry-pick main</code> fetches the last commit of main. A new circle appears on the lower lane, C2&rsquo;. The commit C1 did not come along. At the end the sign <code>v1.0.1</code> marks the state that is delivered.</p>
{fxs(fx('Copy commits', '<code>git cherry-pick &lt;commit&gt;...</code>, <code>git cherry-pick A..B</code>', 'Each picked commit becomes a new commit with a new id. -x adds "(cherry picked from commit ...)" to the message.', key=True),
     fx('Undo a commit by adding its opposite', '<code>git revert &lt;commit&gt;</code>', 'Covered in chapter 3.1. Safe on shared branches because nothing is rewritten.'))}
<p>The addition <code>-x</code> is worth it in teams. In half a year somebody will stand in front of two commits with the same text on two branches and wonder which came first. The line in the message answers it.</p>
<h3>A second example: the ski lift on Saturday</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A company in Zakopane writes the ticket software for ski lifts. In December version 5 runs at nine lifts, and in the office they are building version 6 with completely new screens. On a Saturday morning a lift reports that tickets for children under six cannot be printed. Kinga finds the cause in the office within an hour. A comparison says less than instead of less than or equal. She repairs it on main, because that is where she is working.</p>
<p>Now the repair has to get to the lifts. A merge of main into the branch of version 5 would bring all the new screens along. So she types <code>git switch release/5</code> and <code>git cherry-pick -x</code> with the id of her commit. There is a conflict, since the file looks a little different in version 5. She solves it, runs the tests on this branch and delivers.</p>
<p>Two details made it easy. Her repair was a commit of its own and contained nothing else. If she had tidied up the file on the way, all the tidying would have come along to version 5. And she ran the tests again. A change that is right in one place is not automatically right in another.</p>
<h3>When cherry-pick is the wrong tool</h3>
<p>If you notice that you are fetching ten commits from another branch one at a time, stop for a moment. You are then building a merge by hand, only without Git knowing about it. Each copy has an id of its own, and when the branches are brought together later, the same change may stand opposite itself in two forms. For single repairs cherry-pick is made. For a whole branch there is merge.</p>
<h3>When you have fetched the wrong one</h3>
<p>A cherry-pick makes an ordinary commit, so you can take it back like any other. As long as it stops at a conflict, <code>git cherry-pick --abort</code> is enough. If it has already been completed and only you have it, chapter 3.1 shows how to take it off again with <code>git reset</code>. If others already have it, you use <code>git revert</code>, which makes the opposite change as a new commit. In all three cases the original on the other branch stays untouched, for only a copy was ever made.</p>
{ladder(
    '<p>Rebase is like copying your homework neatly onto a fresh page after the teacher changed the first page. Cherry-pick is copying one good paragraph into another notebook.</p>',
    '<p>Rebase and cherry-pick both apply the diff of a commit to a new parent, creating a new commit. Rebase does it for a range and then moves the branch. Rebase skips commits whose change is already upstream.</p>',
    '<p>Git detects already applied changes by patch id, a hash of the diff ignoring line numbers and whitespace. rebase --onto takes three points: new base, old base (exclusive) and branch. Rebase by default drops merge commits, and --rebase-merges recreates them.</p>',
    '<p>Rewriting public history breaks the assumption that a commit id names a stable history. Tools like git range-diff compare two versions of a patch series, which is how mailing list based projects such as Git itself review rebased series.</p>')}
<p>The third box explains why Git often copes with copies after all. It compares not only ids but also the change itself. If a commit makes exactly the same change that is already there, the rebase leaves it out.</p>
<h3>What you should take with you</h3>
<ul><li>A rebase makes your commits again on a new base. They are copies with new ids.</li><li>Only rebase what nobody else has. This is the golden rule.</li><li>With <code>git rebase -i</code> you combine, reorder and rename your commits before others read them.</li><li>After the rebase of a branch you have already published, push with <code>--force-with-lease</code>.</li><li><code>git cherry-pick</code> copies the change of one single commit to where you are.</li></ul>
<p>Something for today: in a trial repository make a first commit and then four more, among them one called &ldquo;WIP&rdquo; and one with a typing error in the message. Tidy up with <code>git rebase -i HEAD~4</code> until two good ones remain. Before that write down the ids, and afterwards look which of them have stayed the same. A commit keeps its id only if nothing was changed in it and nothing below it.</p>
''', kw=['cherry-pick', 'cherry-pick -x', 'backport', 'release branch', 'patch id', 'rebase-merges', 'range-diff'])

K.quiz('e', 'What does git rebase main do on a feature branch?', ['Deletes main', 'Replays feature\'s own commits on top of main', 'Merges feature into main', 'Pushes'], 1, 'Replay.', 'It moves the base of your work to the tip of main.')
K.quiz('e', 'After a rebase, the replayed commits have', ['The same ids', 'New ids', 'No ids', 'The ids of main'], 1, 'Parent changed.', 'A different parent means a different commit object.')
K.quiz('e', 'Which command stops a rebase with conflicts and goes back?', ['git rebase --abort', 'git rebase --stop', 'git reset', 'git merge --abort'], 0, 'Abort.', 'git rebase --abort restores the branch as it was.')
K.quiz('m', 'The golden rule of rebasing says', ['Always rebase main', 'Do not rebase commits others may have based work on', 'Never rebase', 'Rebase only on Fridays'], 1, 'Shared history.', 'Rebase your own unshared commits only.')
K.quiz('m', 'In git rebase -i, fixup does what?', ['Edits a message', 'Melds the commit into the previous one and drops its message', 'Deletes the commit', 'Splits it'], 1, 'Like squash, quieter.', 'squash keeps both messages for editing, fixup discards this one.')
K.quiz('m', 'You fixed a bug on main and need it on release/1.0 without other new features. Use', ['git merge main', 'git cherry-pick <fix commit>', 'git rebase main', 'git push'], 1, 'One commit.', 'Cherry-pick copies only that change.')
K.quiz('m', 'You rebased a branch you had already pushed. Plain git push says rejected. Best next step?', ['git push --force', 'git push --force-with-lease', 'Delete the remote', 'git pull and push'], 1, 'Safer force.', 'The lease fails if someone else pushed in the meantime.')
K.quiz('h', 'Your feature commits B and C sit on top of an old topic branch you no longer want. Which command moves only B and C onto main?', ['git rebase main', 'git rebase --onto main topic feature', 'git cherry-pick main', 'git merge --onto'], 1, 'Three points.', 'Replay commits after topic, up to feature, onto main.')
K.quiz('h', 'How does rebase notice that one of your commits is already in upstream?', ['By message', 'By patch id, a hash of the change', 'By author', 'It does not'], 1, 'Same change.', 'Commits whose patch id already exists upstream are skipped.')
K.quiz('x', 'Which option makes a rebase also move other branch refs that point into the rewritten range?', ['--keep-base', '--update-refs', '--autostash', '--root'], 1, 'Stacked branches.', '--update-refs (Git 2.38) updates them.')

K.calc('e', 'A feature branch has 4 commits. You rebase it onto main with no skipped commits. How many new commit objects are created?', '4', 'One copy per commit.',
       ['Each commit is replayed once.', 'Each replay makes a new object.', eq('4 new commits')], check=4)
K.calc('e', 'git rebase -i HEAD~5 opens how many lines (commits)?', '5', 'HEAD~5 is the base.',
       ['The base is not included.', 'The 5 commits above it are listed.', eq('5')], check=5)
K.calc('m', 'Todo list: pick, fixup, pick, squash, drop, pick. How many commits remain?', '3', 'Count picks.',
       ['pick 1 stays, fixup melds into it.', 'pick 2 stays, squash melds into it.', 'drop removes one.', eq('pick 3 stays: 3 commits')], check=3)
K.calc('m', 'You rebase 6 commits and every replay hits one conflict. How many times do you run git rebase --continue?', '6', 'Once per stop.',
       ['Rebase stops at each conflicting commit.', 'After fixing and git add, you continue.', eq('6 times')], check=6)
K.calc('h', 'Feature has commits X, Y, Z. Y is already in main as a cherry-pick (same patch). After git rebase main, how many commits are replayed?', '2', 'Same patch is skipped.',
       ['X is new, replayed.', 'Y has the same patch id as a main commit, skipped.', eq('Z replayed. Total 2')], check=2)
K.calc('h', 'You cherry-pick a range A..B where B is 4 commits after A. How many commits are copied?', '4', 'A..B excludes A.',
       ['A..B means after A up to B.', 'That is 4 commits.', eq('4')], check=4)

K.must('Rebase', 'Replays your commits on a new base. Copies get new ids. --continue after fixing, --abort to give up.')
K.must('Golden rule', 'Never rebase commits others may have built on. Rebase your own branch, then push --force-with-lease.')
K.must('Merge or rebase', 'Merge keeps true history and is safe on shared branches. Rebase gives a straight line for your own work.')
K.must('Interactive rebase', 'rebase -i: pick, reword, edit, squash, fixup, drop, reorder. commit --fixup plus --autosquash automates it.')
K.must('Cherry-pick', 'Copies one commit as a new commit, for example a fix to a release branch. -x records the source.')

T = K.topic(
    slug='rebase-cherry-pick', topic='rebase', step=(2, 'Branching and merging', 'git-branch', 'Branches as pointers, fast-forward and three way merges, conflicts, rebase, interactive rebase and cherry-pick.', 'Intermediate'),
    title='Rebase, interactive rebase and cherry-pick', short='Rebase and cherry-pick', badge='2.3', minutes=50, added='2026-11-02',
    lead='Move your work onto the latest main, tidy commits before review, copy one fix to a release branch, and know when rewriting history is safe.',
    desc='git rebase and how replay creates new commits, conflicts during rebase, --onto and --update-refs, the golden rule, merge versus rebase, interactive rebase commands, fixup and autosquash, cherry-pick and patch ids.',
    summary='Rebase, the golden rule, merge versus rebase, interactive rebase (pick, squash, fixup, drop) and cherry-pick.',
    keywords=['git rebase', 'interactive rebase', 'squash', 'fixup', 'cherry-pick', 'golden rule', 'merge vs rebase', 'rebase --onto'],
    recap='<p>Rebase replays commits on a new base, giving new ids. Use it on your own branch, never on shared history. Cherry-pick copies single commits.</p>')
