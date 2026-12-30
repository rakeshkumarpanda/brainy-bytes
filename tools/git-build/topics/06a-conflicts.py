# Chapter 2.4: merge conflicts end to end. How a conflict arises, what Git writes into the file and the index, and six
# ways out: edit by hand, checkout --ours or --theirs, -X ours or -X theirs, git mergetool, rebase (with the swapped
# labels), and abort. Also conflict styles, rerere, conflicts from cherry-pick and stash pop, modify/delete conflicts
# and the GitHub and GitLab web resolvers. Every terminal output below was produced by Git 2.43.0 on the same three line
# shop.yml, with author Asha and a fixed date so the ids match the animation. Sources: git-merge, git-checkout, git-mergetool, git-rebase, git-rerere and git-ls-files manuals, GitHub
# docs "Resolving a merge conflict on GitHub", GitLab docs "Merge request conflicts".
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('arise', 'How a conflict arises', f'''
<h3>Two notes on the same fridge door</h3>
<p>On the fridge door hangs a note: &ldquo;Dinner at 7, noodles&rdquo;. In the morning Pavla crosses out noodles and writes rice above it, on a copy she takes along to work. At noon Ondřej, who has the original in front of him, crosses out noodles and writes potatoes. In the evening the two notes are to become one again.</p>
<p>Not everything about it is a problem. Both agree on seven o&rsquo;clock, because nobody changed that. Only at one word there are two answers, and both began with the same word. If only one of them had changed something, the result would be clear. If both had written rice, it would be clear as well.</p>
<p>So a conflict needs three ingredients: a common beginning, and two sides, each of which changed the same place, and changed it differently. If one of these is missing, there is none.</p>
<p>This chapter follows one single conflict from beginning to end. It always uses the same tiny file with three lines, so that you can concentrate on what happens and not on what is in it.</p>
{flow(('Base commit B', 'shop.yml has title: Shop, colour: blue, price: 10'),
      ('feature branch', 'Commit F changes colour: blue to colour: red'),
      ('main branch', 'Commit M changes colour: blue to colour: green'),
      ('git merge feature', 'Both sides changed line 2 differently. Git stops and asks you.'))}
{sh('Recreate it yourself in an empty folder', """git init -b main shop && cd shop
printf 'title: Shop\\ncolour: blue\\nprice: 10\\n' > shop.yml
git add shop.yml && git commit -m "Start shop"
git switch -c feature
sed -i 's/blue/red/' shop.yml && git commit -am "Make it red"
git switch main
sed -i 's/blue/green/' shop.yml && git commit -am "Make it green"
git merge feature""", """Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
Automatic merge failed; fix conflicts and then commit the result.""")}
<p>You can really type these lines, and in this chapter it is worth it more than in any other. <code>printf</code> writes the file with three lines. <code>git switch -c feature</code> creates the branch. <code>sed -i</code> replaces a word in the file, and you can just as well do it in your editor. On a Mac the command needs an additional pair of quotation marks, <code>sed -i ''</code>. After the last line you have a real conflict in front of you, on a file with which nothing can go wrong.</p>
{viz('conflictlab')}
<p>In the animation you can do the same without a terminal. Two fields contain the line that is written on main and the one written on feature. A list below them offers six ways of dealing with the conflict. There is a field for your own line and a tick box that also shows the base.</p>
<p>First play the default story to the end. Then write the same colour into both fields. The merge goes through without stopping, for the third ingredient is missing. After that choose each of the six ways once, one after the other, and compare the last step each time.</p>
{table(['Change on main', 'Change on feature', 'Result'], [
    ['line 1 to Store', 'line 3 to 12', 'No conflict, both changes kept, because the unchanged line 2 lies between them'],
    ['line 2 to green', 'line 2 to green', 'No conflict, the same change'],
    ['line 2 to green', 'line 2 to red', '<b>Content conflict</b>'],
    ['line 2 to green', 'line 3 to 12', 'One conflict hunk with both lines, because changes that touch are treated as one block'],
    ['delete the file', 'edit the file', '<b>modify/delete conflict</b>']])}
<p>The first and the fourth row are the most instructive pair. In both, the two sides changed different lines. In the first there is an unchanged line in between, and Git merges by itself. In the fourth the lines are direct neighbours, and Git asks. Git needs at least one line that is the same everywhere to know where one change ends and the next begins. So if you get a conflict and cannot understand why, look at the neighbouring lines.</p>
''', kw=['merge conflict', 'how conflicts arise', 'same lines', 'merge base', 'CONFLICT (content)', 'shop.yml'])

K.lesson('inside', 'What Git writes during a conflict', f'''
<h3>The paused film</h3>
<p>If you press pause during a film, the picture stands still, but the film is not over. The device knows exactly where it is. It waits.</p>
<p>During a conflict Git is on pause in the same way. The merge has been begun and is not finished. In this state there are two places where Git keeps what it knows: your file, with markers for you, and the staging area, with three complete versions for itself.</p>
<p>First the file.</p>
{sh('The working file', """cat shop.yml""", """title: Shop
<<<<<<< HEAD
colour: green
=======
colour: red
>>>>>>> feature
price: 10""")}
{table(['Marker', 'Meaning'], [
    ['<code>&lt;&lt;&lt;&lt;&lt;&lt;&lt; HEAD</code>', 'Start of ours: the branch you are on (main)'],
    ['<code>=======</code>', 'End of ours, start of theirs'],
    ['<code>&gt;&gt;&gt;&gt;&gt;&gt;&gt; feature</code>', 'End of theirs: the branch you are merging in'],
    ['<code>||||||| 9df4fec</code>', 'Only with diff3 or zdiff3: the base version follows, up to ======='],
    ['Lines outside the markers', 'Already merged by Git. title and price were not in dispute.']])}
<p>Notice the last row. The title and the price stand outside the markers and are already right. In a file of a thousand lines you often have to read only ten, because Git has done the rest.</p>
<p>Now the other place. In chapter 1.2 the staging area was the open box in which exactly one version of each file lies. During a conflict there are three in it.</p>
{sh('The index holds three stages of the same path', """git ls-files -s""", """100644 43918cc4350c12c7f3c22c9b100a72aa87392b72 1	shop.yml
100644 ca20d2f7390cdacead2744d74c0495ed4c2734d0 2	shop.yml
100644 a948cd2871dc89abc707644334e43bde560ed543 3	shop.yml""")}
<p>The long rows of characters are the names of the contents. The interesting thing is the single digit behind them. One is the base with blue, two is ours with green, three is theirs with red. In a normal state there would be a zero here and only one line. When you type <code>git add shop.yml</code>, Git replaces the three by a single one with a zero. That is what marking as resolved means. Git does not check whether your solution is good. It does not even check whether the markers are gone. It believes you.</p>
<h3>Let Git show you the question as well</h3>
<p>Two answers without the question are hard to judge. &ldquo;Forty&rdquo;, says one, &ldquo;sixty&rdquo;, says the other. Only when you learn that the question was &ldquo;How fast may one drive here&rdquo; and the previous answer was fifty do you see that one person wanted it slower and the other faster.</p>
{sh('See the base as well, in the markers', """git merge --abort
git config merge.conflictStyle zdiff3
git merge feature
cat shop.yml""", """title: Shop
<<<<<<< HEAD
colour: green
||||||| 9df4fec
colour: blue
=======
colour: red
>>>>>>> feature
price: 10""")}
<p>With the setting <code>zdiff3</code> there is a third section, between <code>|||||||</code> and <code>=======</code>. It contains what was there before both changed it. Here it says blue. Now it is clear that both sides wanted to get away from blue, and nobody wanted to keep it. In real files this section often answers the question at once, for example because you see that one side only corrected a typing error while the other rewrote the sentence. Then you take the new sentence, and the typing error has settled itself.</p>
<p>This setting is worth switching on for all projects. It costs nothing, and after a few days you will not want to be without it.</p>
{fxs(
    fx('Which files are in conflict', '<code>git status</code> or <code>git diff --name-only --diff-filter=U</code>', 'Conflicted files show as both modified, or UU in the short format.', key=True),
    fx('Look at one stage', '<code>git show :1:shop.yml</code>, <code>:2:</code>, <code>:3:</code>', 'Prints the base, ours or theirs version straight from the index.'),
    fx('Combined diff', '<code>git diff</code>', 'During a conflict it shows a combined diff with two columns of + and minus signs, one per side.'))}
''', kw=['conflict markers', 'HEAD', 'ours', 'theirs', 'index stages', 'git ls-files -s', 'stage 1 2 3', 'zdiff3', 'diff3', 'git show :2:'])

K.lesson('ways', 'Six ways to resolve the same conflict', f'''
<h3>Six ways across the same river</h3>
<p>There are several ways to get to the other bank: across the bridge, through the ford, with the ferry, or you turn round and come back tomorrow. None is the right one in general. It depends on what you are carrying.</p>
{table(['Way', 'Commands', 'Result in shop.yml', 'Use it when'], [
    ['1. Edit by hand', 'edit, delete markers, <code>git add</code>, <code>git commit</code>', 'Whatever you write, for example colour: purple', 'Both changes matter, or a mix is right. The usual case.'],
    ['2. Keep ours for a file', '<code>git checkout --ours shop.yml</code>, add, commit', 'colour: green', 'Their version of this file is simply wrong or stale'],
    ['3. Keep theirs for a file', '<code>git checkout --theirs shop.yml</code>, add, commit', 'colour: red', 'Generated files such as package-lock.json, which you then regenerate'],
    ['4. Pick a side for every hunk up front', '<code>git merge -X ours feature</code> or <code>-X theirs</code>', 'green or red, no stop at all', 'You already know one side wins every clash. Non clashing changes are still merged.'],
    ['5. A merge tool', '<code>git mergetool</code>', 'What you save in the MERGED pane', 'Many hunks, or you prefer a side by side view'],
    ['6. Back out', '<code>git merge --abort</code>', 'Back to colour: green, as before the merge', 'You need to ask someone first, or you merged the wrong branch']])}
<p>Read the last column first. It asks about your situation, and the other columns follow from it. In everyday life you will use the first way in nine out of ten cases, and the sixth more often than you think at the beginning.</p>
<p>The first way is the editor. You read both sides, write what is supposed to be there and delete the three marker lines.</p>
{sh('Way 1, by hand', """# open shop.yml, write colour: purple, delete the three marker lines
git add shop.yml
git commit --no-edit""", """[main c279a4c] Merge branch 'feature'""")}
<p>The result here is purple, a colour that stood on neither side. That is allowed, and often it is exactly right. The addition <code>--no-edit</code> accepts the message that Git suggests.</p>
<p>The second and the third way take one side as a whole.</p>
{sh('Way 2 and 3, one whole side', """git checkout --theirs shop.yml
git add shop.yml
git commit --no-edit""", """Updated 1 path from the index
[main 119b0b1] Merge branch 'feature'""")}
<p>Be careful: this applies to the entire file, not only to the marked place. If theirs contained five other good changes and you choose ours, all five are gone, without a message. So these two ways are suitable for files that nobody writes by hand. Examples are lists of exact package versions, which a program generates. There you take one side and afterwards let the program generate the file again.</p>
<p>The fourth way decides before it begins.</p>
{sh('Way 4, decide before merging', """git merge -X ours feature""", """Auto-merging shop.yml
Merge made by the 'ort' strategy.""")}
<p>Here the choice applies only to the places that really clash. Everything else is merged normally. Git does not stop at all, and that is convenient and also the danger: you do not get to see what was decided. Afterwards look at the result with <code>git diff</code>.</p>
<p>The fifth way is a program with windows.</p>
{sh('Way 5, a merge tool', """git mergetool --tool-help
git mergetool --tool=vimdiff""", """'git mergetool --tool=<tool>' may be set to one of the following:
		vimdiff          Use Vim with a custom layout (see `git help mergetool`'s `BACKEND SPECIFIC HINTS` section)
		vimdiff1         Use Vim with a 2 panes layout (LOCAL and REMOTE)
		vimdiff2         Use Vim with a 3 panes layout (LOCAL, MERGED and REMOTE)""", cap='What you will see (shortened)')}
<p>If you use an editor such as VS Code, you already have such a tool. It shows the two sides in different colours and offers buttons. The names on the buttons are a little different from Git&rsquo;s own words. Accept Current means ours, and Accept Incoming means theirs. If you have understood the markers, you will find your way in every one of these programs, because they all show the same three versions.</p>
{note('git checkout --ours and git merge -X ours are different. The first acts on a whole file after the stop. The second acts on each clashing hunk during the merge, and still keeps their changes in every other place. git merge -s ours (a strategy, with a small s) is different again: it throws away all of their changes.', 'warn')}
<p>The sixth way is to turn round. <code>git merge --abort</code> puts everything back as it was. This is not a defeat. If you do not know why the other person made the change, there is no correct solution that you could find on your own.</p>
<p>And if you notice in the middle of it that you have solved a file wrongly, there is a way back for this single file as well.</p>
{sh('Changed your mind about a file you resolved', """git checkout -m shop.yml""", """Recreated 1 merge conflict""")}
<p>The file then contains the markers again, as at the beginning, and your attempt is thrown away.</p>
<h3>A second example: the bus stop with two names</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The transport company of a small town in Slovenia keeps its stops in a file. Vesna renames the stop &ldquo;School&rdquo; to &ldquo;Primary School&rdquo;, because a second school has been built. On another branch Aleš renames the same stop to &ldquo;School Street&rdquo;, because from now on all stops are to be named after streets. The merge stops.</p>
<p>The quick solution would be to take the side of the person who sits closer. Vesna switches on the display of the base and sees &ldquo;School&rdquo;. So both had the same problem, which was that the name was no longer clear, and both solved it. But they solved it according to different rules. The question is therefore not which name is prettier but which rule applies to all stops. That neither of the two can decide.</p>
<p>She aborts the merge and asks the person responsible. The answer comes on the following day: streets, but with the addition of the school in brackets. &ldquo;School Street (Primary School)&rdquo; stands in the file in the end, and it had stood on neither side.</p>
<p>What she did right was a small thing. She did not take the conflict for an obstacle that has to be got out of the way as fast as possible. She read out of it that two people were following different rules, and three more stops would have clashed in the same way in the following weeks.</p>
''', kw=['resolve conflict', 'git checkout --ours', 'git checkout --theirs', '-X ours', '-X theirs', 'git mergetool', 'LOCAL BASE REMOTE MERGED', 'git merge --abort', 'checkout -m', 'Accept Current', 'Accept Incoming'])

K.lesson('rebase', 'Conflicts during a rebase: the labels swap', f'''
<h3>Whose house are we in</h3>
<p>At your home you are the host, and the visitor is the guest. When you are at your friend&rsquo;s, it is the other way round, although you are both still the same persons. Host is whoever&rsquo;s house you are in.</p>
<p>During a merge you are standing on your main branch and bring in the feature. So ours is main and theirs is feature. During a rebase Git first goes to the tip of main and then carries your commits over there one at a time. For this time you are standing in the house of main. That is why main is now called ours, and your own commit comes in as a guest, so it is called theirs.</p>
{sh('Rebase the feature branch', """git switch feature
git rebase main""", """Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
error: could not apply ed28287... Make it red
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: You can instead skip this commit: run "git rebase --skip".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
Could not apply ed28287... Make it red""")}
<p>The message names the commit at which it stopped, <code>ed28287... Make it red</code>, and then lists all the ways out. Read them once at leisure. Each of the three, continue, skip and abort, is a complete command that you can copy.</p>
{sh('The file during the rebase', """cat shop.yml""", """title: Shop
<<<<<<< HEAD
colour: green
=======
colour: red
>>>>>>> ed28287 (Make it red)
price: 10""")}
<p>The file looks as before, with a small difference. Behind the lower marker there is no longer the name of a branch but the id and the message of the commit that is being carried over at the moment. This is a good means of orientation. Below stands always what is being brought in.</p>
{table(['', 'During git merge feature (on main)', 'During git rebase main (on feature)'], [
    ['HEAD and ours', 'main, colour: green', 'main, colour: green (the commit you are replaying onto)'],
    ['theirs', 'feature, colour: red', 'your own commit ed28287, colour: red'],
    ['To keep your feature change', 'git checkout --theirs', '<b>also</b> git checkout --theirs'],
    ['Finish with', 'git add, git commit', 'git add, git rebase --continue'],
    ['Back out with', 'git merge --abort', 'git rebase --abort'],
    ['Drop just this commit', 'not available', 'git rebase --skip']])}
<p>The third row contains the trap. If you want to keep your own version during a rebase, you need <code>--theirs</code>. It sounds wrong and is right. If you are in doubt, do not rely on the words. Look at which section contains your colour.</p>
{sh('Finish the rebase', """git checkout --theirs shop.yml
git add shop.yml
git rebase --continue""", """Updated 1 path from the index
[detached HEAD d696c84] Make it red
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/feature.""")}
<p>Notice that no <code>git commit</code> occurs here. <code>git rebase --continue</code> makes the commit itself. In the output it says <code>detached HEAD</code> for a moment, because during the rebase no branch is moving along. In the last line the sign feature is put on the new place.</p>
{note('A rebase replays commits one by one, so a branch with five commits can stop up to five times, once for each commit that clashes. A merge stops at most once. That is a fair reason to merge long lived branches, or to squash before rebasing.', 'tip')}
''', kw=['rebase conflict', 'git rebase --continue', 'git rebase --skip', 'git rebase --abort', 'ours theirs swapped', 'HEAD during rebase'])

K.lesson('other', 'Other places conflicts appear', f'''
<h3>The same pause elsewhere</h3>
<p>Once you have learned to change a tyre on the bicycle, you can also do it on the pram and on the wheelbarrow. The tools are a little different, the steps are the same. With conflicts it is just like this. They do not occur only when merging but everywhere where Git applies a change to a state for which it was not made.</p>
{sh('cherry-pick', """git cherry-pick feature""", """Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
error: could not apply ed28287... Make it red
hint: After resolving the conflicts, mark them with
hint: "git add/rm <pathspec>", then run
hint: "git cherry-pick --continue".
hint: You can instead skip this commit with "git cherry-pick --skip".
hint: To abort and get back to the state before "git cherry-pick",
hint: run "git cherry-pick --abort".""")}
<p>When copying a single commit, the pause ends with <code>git cherry-pick --continue</code>. The message says so itself.</p>
{sh('stash pop', """git stash pop""", """Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
On branch main
Unmerged paths:
  (use "git restore --staged <file>..." to unstage)
  (use "git add <file>..." to mark resolution)
	both modified:   shop.yml

no changes added to commit (use "git add" and/or "git commit -a")
The stash entry is kept in case you need it again.""")}
<p>When taking out work that had been put aside, it ends in another way, and here there is a small trap. A stash does not make a commit. So there is nothing to continue. Git tells you in the last line that the entry has been kept in case you still need it. When you have solved the file, throw the entry away yourself with <code>git stash drop</code>. If you forget it, it lies in the drawer, and in three weeks you will wonder what it was.</p>
{sh('modify/delete', """git merge feature""", """CONFLICT (modify/delete): old.txt deleted in HEAD and modified in feature.  Version feature of old.txt left in tree.
Automatic merge failed; fix conflicts and then commit the result.""")}
<p>The third case is of a different kind. One side deleted the file, and the other continued to work on it. There are no markers here, since a file that no longer exists has no lines that could be compared. You are asked only one question: should the file live or not. With <code>git add</code> it lives, with <code>git rm</code> it goes. The question behind it is more important. Why was it deleted? Often its content has moved to another file, and then the change from the other side belongs there. Otherwise it is lost without anybody noticing.</p>
{table(['Situation', 'Finish', 'Back out'], [
    ['git merge', 'git add, git commit', 'git merge --abort'],
    ['git rebase', 'git add, git rebase --continue', 'git rebase --abort'],
    ['git cherry-pick', 'git add, git cherry-pick --continue', 'git cherry-pick --abort'],
    ['git revert', 'git add, git revert --continue', 'git revert --abort'],
    ['git stash pop', 'git add (or restore), then git stash drop', 'git checkout -- . then the stash is still there'],
    ['git pull', 'same as merge, or as rebase with pull.rebase true', 'git merge --abort or git rebase --abort']])}
<p>You do not have to learn this table by heart. In each of these states <code>git status</code> says in its first lines what is in progress and which command continues or aborts it.</p>
''', kw=['cherry-pick conflict', 'stash pop conflict', 'modify/delete', 'revert conflict', 'pull conflict', 'git stash drop'])

K.lesson('web', 'Resolving in GitHub and GitLab', f'''
<h3>At the counter instead of in the workshop</h3>
<p>You can hand in small repairs at the counter. A new watch battery is changed while you wait. For the works inside you have to go to the workshop.</p>
<p>GitHub and GitLab have such a counter. When a pull request, which is a request to include a branch in main, cannot be merged, the page says so and offers a button. Then you solve the conflict in the browser, without fetching anything to your computer.</p>
{table(['', 'GitHub pull request', 'GitLab merge request'], [
    ['Where', 'This branch has conflicts that must be resolved, then the Resolve conflicts button', 'Merge blocked: merge conflicts must be resolved, then Resolve conflicts'],
    ['How', 'An editor shows the file with markers. Edit, then Mark as resolved, then Commit merge.', 'Interactive mode with Use ours or Use theirs per hunk, or an inline editor for the whole file'],
    ['What it commits', 'A merge commit that merges the base branch into your head branch', 'A merge commit of the target branch into the source branch'],
    ['When the button is missing', 'Conflicts it cannot show in the browser, for example a deleted or renamed file', 'Conflicts it cannot parse, for example binary files or files that are too large'],
    ['Fallback', 'Resolve locally with the commands on this page, then push', 'Resolve locally, then push']])}
<p>For a single line this is quick and pleasant. Its limit is that you cannot start anything there. You see the text but no program and no tests. So for a change of one word in a text the counter is fine. For a function that has been changed in three places, fetch the branch and do it on your computer.</p>
{note('The web resolver merges main into your branch. If your team requires a linear history or rebased branches, do not use it. Rebase locally instead and push with git push --force-with-lease.', 'warn')}
{scene('Dev and QA on the same config file', '<p>A developer raises the retry count in config.yml from 3 to 5 on a feature branch. A QA engineer lowers it to 2 on main so flaky tests fail faster. The pull request shows This branch has conflicts. The developer opens the file locally with zdiff3, sees the base was 3, talks to QA, and they agree on 3 for CI and 5 for production through an environment variable. One hand edited merge commit later, CI runs on the merged result and the pull request goes green.</p>')}
<p>The story in the box has a result that is worth a second look. In the end neither three nor five nor two was simply entered. The two found out that they were talking about different situations, the automatic test and the real operation. Then the file got two values. The conflict had shown that one setting was being used for two purposes.</p>
''', kw=['GitHub resolve conflicts', 'GitLab resolve conflicts', 'pull request conflicts', 'merge request conflicts', 'Mark as resolved', 'Use ours', 'Use theirs'])

K.lesson('fewer', 'Fewer and easier conflicts', f'''
<h3>The narrow staircase</h3>
<p>In an old house the staircase is so narrow that two people cannot pass each other. If everyone carries a cupboard down once a month, there is a big jam once a month. If everybody goes up and down often and with light bags, they sometimes meet, but then one of them steps aside for a moment.</p>
<p>Conflicts cannot be avoided completely when several people work on the same thing. But you can keep them small, and most of it is a matter of habits and not of commands.</p>
<ul><li>Bring your work together often. Whoever fetches main every day has to solve what happened in one day.</li><li>Do one thing per branch. If you also reformat the whole file while making a repair, you touch every line, and every other change to this file will clash.</li><li>Let a tool take care of the format. If the same program puts spaces and line breaks in order for everybody, there is nothing left to quarrel about.</li><li>Talk to each other. &ldquo;I am rebuilding the login this week&rdquo; prevents more conflicts than any setting.</li></ul>
{fxs(
    fx('Reuse recorded resolutions', '<code>git config --global rerere.enabled true</code>', 'Git records how you solved a conflict and applies the same fix if exactly that conflict returns.', key=True),
    fx('Keep branches short', '<code>git fetch</code> then <code>git rebase origin/main</code> often', 'Small and frequent integration means small conflicts.'),
    fx('Show the base', '<code>git config --global merge.conflictStyle zdiff3</code>', 'You see what both sides started from.'),
    fx('Find leftovers', '<code>git diff --check</code>', 'Reports left over conflict markers before you commit.', key=True))}
<h3>A memory for solutions</h3>
<p>The first card is a gift for everyone who has to solve the same conflict several times. This happens for example when you repeat a rebase. The name <code>rerere</code> is an abbreviation of reuse recorded resolution.</p>
{sh('rerere at work: the second time the same conflict happens', """git config rerere.enabled true
git merge feature
# resolve by hand to colour: purple, git add, git commit
# later the same merge is redone, for example after a reset
git merge feature""", """Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
Recorded preimage for 'shop.yml'
Automatic merge failed; fix conflicts and then commit the result.
Recorded resolution for 'shop.yml'.
Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
Resolved 'shop.yml' using previous resolution.
Automatic merge failed; fix conflicts and then commit the result.""")}
<p>Look at the three lines that are new. <code>Recorded preimage</code> says that Git has noted what the conflict looked like. <code>Recorded resolution</code> says that it has noted your solution. And the second time it says <code>Resolved 'shop.yml' using previous resolution</code>. Below it stands nevertheless that the automatic merge failed, and that is intended. Git has filled in your old answer but wants you to look at it and confirm it with <code>git add</code>. For an answer that was right last week need not be right today.</p>
{steps('A calm routine for any conflict', [
    'Run git status. Read which operation is in progress and which files are unmerged.',
    'For each file, read ours, theirs and, with zdiff3, the base. Ask who made each change and why.',
    'Pick a way: edit by hand, take one side, or use a tool. Delete every marker line.',
    'Run git diff --check, then build and run the tests locally.',
    eq('git add the files, then git commit, or git rebase --continue, or git cherry-pick --continue')])}
{ladder(
    '<p>Two people changed the same sentence of a shared story in two different ways. Git will not guess which one is right, so it shows both and asks you to choose or write a new sentence.</p>',
    '<p>A conflict happens when both sides of a three way merge change overlapping lines differently. Git writes markers into the file and keeps base, ours and theirs as index stages 1, 2 and 3. git add collapses them to stage 0.</p>',
    '<p>The merge is line based. Adjacent edits form one hunk, so changes that touch each other clash even if they are logically separate. During a rebase the replayed commit is theirs. rerere stores a preimage and postimage keyed by the conflict text and replays the fix later.</p>',
    '<p>Research on structured merge parses files into syntax trees to avoid false conflicts, for example two methods added at the same place, and empirical studies of open source projects find that a noticeable share of merges are textual conflicts, while some clean merges still contain semantic conflicts that only tests reveal.</p>')}
<h3>A wrong belief: a conflict means that somebody has made a mistake</h3>
<p>In many teams people apologise for a conflict. There is nothing to apologise for. Two people had the same place in mind on the same day, and this happens more often in a good team than in one in which everybody works alone. What would be a mistake is to clear it away quickly with one of the sides, without asking. The marker lines are the only place in the whole process at which Git tells two people that they should talk to each other.</p>
<h3>What you should take with you</h3>
<ul><li>A conflict needs a common beginning and two different changes at the same place, or at touching lines.</li><li>In the file stand the markers, and in the staging area lie base, ours and theirs with the numbers 1, 2 and 3.</li><li><code>git add</code> means solved, and Git does not check it. <code>git diff --check</code> finds forgotten markers.</li><li>During a rebase main is called ours and your own commit theirs.</li><li>You can always go back with <code>--abort</code>.</li></ul>
<p>Something for today: build the shop from the first lesson and solve the conflict three times, by hand, with <code>--theirs</code> and with a rebase. Go back in between with <code>git reset --hard</code> to the commit before the merge, whose id you have written down beforehand. After the third time the fright has gone, and that is the real purpose of the exercise.</p>
''', kw=['rerere', 'git diff --check', 'conflict routine', 'fewer conflicts', 'zdiff3', 'structured merge'])

K.quiz('e', 'What causes a content conflict?', ['Two branches changing different files', 'Two branches changing the same lines differently', 'Any merge with two parents', 'A push without pull'], 1, 'Same place, different text.', 'Only overlapping, different changes conflict.')
K.quiz('e', 'Both branches change line 2 to exactly colour: green. What happens on merge?', ['Conflict', 'No conflict, the line is colour: green', 'Git keeps both lines', 'The merge is refused'], 1, 'Same change.', 'Identical changes on both sides merge cleanly.')
K.quiz('e', 'During git merge feature on main, what is between <<<<<<< HEAD and =======?', ['theirs', 'ours, the main version', 'the base', 'the stash'], 1, 'HEAD is the current branch.', 'HEAD is main, so it is ours.')
K.quiz('e', 'Which command tells Git a conflicted file is resolved?', ['git resolve', 'git add', 'git fix', 'git merge --done'], 1, 'Stage it.', 'git add replaces the three stages with stage 0.')
K.quiz('m', 'In git ls-files -s during a conflict, stage 3 holds', ['the base', 'ours', 'theirs', 'the resolved file'], 2, '1, 2, 3.', '1 base, 2 ours, 3 theirs.')
K.quiz('m', 'You are rebasing feature onto main and want to keep your feature change for a file. Which command?', ['git checkout --ours', 'git checkout --theirs', 'git merge -X ours', 'git rebase --skip'], 1, 'Labels swap in a rebase.', 'During a rebase your replayed commit is theirs.')
K.quiz('m', 'What does git merge -X theirs feature do?', ['Takes the whole feature tree', 'Resolves each clashing hunk with feature\'s side and still merges everything else', 'Aborts on conflict', 'Rebases'], 1, 'An option, not a strategy.', 'Only clashing hunks follow theirs.')
K.quiz('m', 'After a conflicting git stash pop and resolving the file, what else should you do?', ['git stash pop again', 'git stash drop, because the entry was kept', 'git commit --continue', 'Nothing'], 1, 'Git kept the entry.', 'The stash entry is kept in case you need it again.')
K.quiz('m', 'Which command finishes a rebase after resolving?', ['git commit', 'git rebase --continue', 'git rebase --done', 'git merge --continue'], 1, 'Continue.', 'add, then git rebase --continue.')
K.quiz('h', 'A modify/delete conflict on old.txt. You want to keep the edited file. What do you run before committing?', ['git rm old.txt', 'git add old.txt', 'git checkout --ours old.txt', 'Nothing'], 1, 'Keep means add.', 'git add keeps it, git rm confirms the delete.')
K.quiz('h', 'You resolved shop.yml wrongly but have not committed. How do you get the markers back?', ['git reset --hard', 'git checkout -m shop.yml', 'git stash', 'git rebase --skip'], 1, 'Recreate.', 'It prints Recreated 1 merge conflict.')
K.quiz('h', 'What does merge.conflictStyle zdiff3 add to the markers?', ['Line numbers', 'The base version between ||||||| and =======', 'Author names', 'Nothing'], 1, 'Base.', 'You see what both sides started from.')
K.quiz('x', 'A feature branch with 6 commits is rebased onto main and 3 of them touch the clashing line. Up to how many times can the rebase stop?', ['1', '3', '6', '0'], 1, 'One replay per commit.', 'Each commit that clashes stops the rebase once.')

K.calc('e', 'A file has 10 lines. main changes lines 2 and 8. feature changes lines 5 and 8, and its line 8 differs from main. How many conflict hunks?', '1', 'Only line 8 is changed by both.',
       ['Line 2: only main changed it, taken.', 'Line 5: only feature changed it, taken.', eq('Line 8: changed differently on both sides, so 1 hunk')], check=1)
K.calc('e', 'How many marker lines does Git write for one conflict hunk with the default merge style?', '3', 'Start, middle, end.',
       ['<<<<<<< HEAD starts ours.', '======= separates the sides.', eq('>>>>>>> feature ends it, so 3 marker lines')], check=3)
K.calc('m', 'With zdiff3, how many marker lines does one conflict hunk have?', '4', 'One more for the base.',
       ['The three default markers stay.', '||||||| starts the base section.', eq('3 + 1 = 4')], check=4)
K.calc('m', 'During a conflict on one file, git ls-files -s shows 3 entries for it. How many entries does it show after git add?', '1', 'Stages 1, 2, 3 become 0.',
       ['Base, ours, theirs: 3 entries at stages 1, 2 and 3.', 'git add writes the resolved file at stage 0 and removes the others.', eq('1 entry')], check=1)
K.calc('m', 'A merge stops with 4 conflicted files. You run git checkout --theirs on 2 of them and edit the other 2 by hand. How many files must you git add before git commit works?', '4', 'Every unmerged path.',
       ['checkout --theirs writes the file but does not stage it.', 'Hand edits also need staging.', eq('2 + 2 = 4')], check=4)
K.calc('h', 'A branch with 8 commits is rebased. Commits 2, 5 and 7 clash with main. You resolve commit 2, skip commit 5, and resolve commit 7. How many commits does the rebased branch have?', '7', 'skip drops one.',
       ['8 commits are replayed.', 'git rebase --skip drops commit 5.', eq('8 minus 1 = 7')], check=7)
K.calc('h', 'With rerere on, the same conflict appears 5 times over a week of rebases. How many times do you resolve it by hand?', '1', 'Recorded once.',
       ['The first time Git records preimage and resolution.', 'The next 4 times it reports Resolved using previous resolution.', eq('1 by hand, 4 reused')], check=1)

K.must('Why it happens', 'Both sides of a three way merge changed the same or touching lines differently. The same change on both sides is not a conflict.')
K.must('What Git writes', 'Markers <<<<<<< ours ======= theirs >>>>>>> in the file, and stages 1 base, 2 ours, 3 theirs in the index. git add collapses them to stage 0.')
K.must('Six ways out', 'Edit by hand, checkout --ours or --theirs, merge -X ours or -X theirs, git mergetool, or abort. Then git add and finish.')
K.must('Rebase swaps labels', 'During a rebase HEAD is the branch you rebase onto, and theirs is your own commit. Finish with git rebase --continue.')
K.must('Finish or back out', 'merge, rebase, cherry-pick and revert each have --continue and --abort. After stash pop, drop the entry yourself.')
K.must('Check before committing', 'git diff --check finds leftover markers. Run the tests, because a clean text merge can still be wrong.')

T = K.topic(
    slug='merge-conflicts', topic='conflicts', step=(2, 'Branching and merging', 'git-branch', 'Branches as pointers, fast-forward and three way merges, conflicts, rebase, interactive rebase and cherry-pick.', 'Intermediate'),
    title='Merge conflicts from start to finish', short='Merge conflicts', badge='2.4', minutes=50, added='2026-11-04',
    lead='Watch one conflict appear step by step, see exactly what Git writes, and resolve it six different ways, including during a rebase.',
    desc='How conflicts arise, conflict markers and index stages, zdiff3, resolving by hand, checkout --ours and --theirs, -X ours and -X theirs, mergetool, abort, rebase conflicts with swapped labels, cherry-pick, stash pop and modify/delete conflicts, the GitHub and GitLab web resolvers, and rerere.',
    summary='One end to end conflict animation and six ways to resolve it, with real Git output for every step.',
    keywords=['merge conflict', 'resolve conflict', 'conflict markers', 'checkout --ours', 'checkout --theirs', 'mergetool', 'rebase conflict', 'rerere', 'zdiff3'],
    recap='<p>A conflict is Git asking you to decide where both sides changed the same lines. Read ours, theirs and the base, pick a way out, delete the markers, git add, and finish the operation.</p>')
