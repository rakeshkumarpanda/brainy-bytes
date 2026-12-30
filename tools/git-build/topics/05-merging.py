# Chapter 2.2: merging. Fast-forward, three way merge and the merge base, --no-ff, --squash, --ff-only, conflicts and
# markers, resolving, abort, conflict styles, the ort strategy (default since Git 2.34), ours and theirs options,
# rerere. Sources: Pro Git 3.2 and 7.8, git-merge, git-merge-base and git-rerere manuals.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('ff', 'Fast-forward or a real merge', f'''
<h3>Two people and one shopping list</h3>
<p>On the kitchen table lies a shopping list. Before going to work, Hana takes a photo of it. On the train she thinks of three more things and writes them down below the photo. In the evening she wants to put both together. There are two possibilities.</p>
<p>If nobody has touched the list on the table in the meantime, it is simple. Her version contains everything that is on the table, plus three things. So she lays her version on the table, and that is it. Nothing had to be compared.</p>
<p>But if her husband has added washing powder at home and crossed out the milk, then neither of the two lists is complete. Now somebody has to compare both with the state of this morning, take over the additions from both and write a new list.</p>
<p><code>git merge</code> does exactly this, and which of the two cases applies Git decides by the shape of the history. The first is called fast-forward, because main merely has to be pushed forward. The second is called a three way merge, and it creates a new commit that has two parents.</p>
{table(['Situation', 'What Git does', 'New commit?'], [
    ['main has not moved since feature started', '<b>Fast-forward</b>: main just slides up to the tip of feature', 'No'],
    ['Both branches have new commits', '<b>Three way merge</b>: compares both tips with their merge base and makes a merge commit with two parents', 'Yes'],
    ['feature is already contained in main', 'Already up to date', 'No']])}
<p>The third row is not an error either. <code>Already up to date</code> only says that there is nothing to do, because everything from the other branch is already here.</p>
<p>An important detail about the direction: you always merge into the branch on which you are standing. So first you go to main, then you say <code>git merge feature</code>. In words: get the work from feature over here to me. The branch feature does not change in the process.</p>
{viz('gitsim', cmds='git switch -c feature\ngit commit -m "step 1"\ngit commit -m "step 2"\ngit switch main\ngit merge feature')}
<p>Play the example and stop before the last step. main points to C0, and feature is two commits further at C2. main has no commit that feature does not also have. Then comes the merge, and Git answers <code>Fast-forward</code>. No new circle appears. Only the sign main slides forward to C2.</p>
<p>Now make a small change to it. Insert the line <code>git commit -m "fix typo"</code> after <code>git switch main</code> and play it again. main now has something of its own, and the two lanes have really separated. The answer is <code>Merge made by the 'ort' strategy</code>, and a circle with two arrows is created. The command was the same both times. The history made the difference.</p>
{fxs(
    fx('Merge a branch into the current one', '<code>git merge &lt;branch&gt;</code>', 'Fast-forwards when it can, otherwise makes a merge commit.', key=True),
    fx('Always make a merge commit', '<code>git merge --no-ff &lt;branch&gt;</code>', 'Keeps the feature visible as its own bubble in history, even when a fast-forward was possible.'),
    fx('Refuse anything but a fast-forward', '<code>git merge --ff-only &lt;branch&gt;</code>', 'Fails instead of making a merge commit. Safe default for updating a branch you do not work on.'),
    fx('Squash', '<code>git merge --squash &lt;branch&gt;</code> then <code>git commit</code>', 'Stages all changes of the branch as one new ordinary commit. The branch itself is not recorded as merged.'),
    fx('Merge base', '<code>git merge-base main feature</code>', 'Prints the best common ancestor that a three way merge uses as its base.', key=True))}
<h3>When you want the bubble, and when not</h3>
<p>With <code>--no-ff</code> you can force a merge commit even though sliding forward would have been enough. Why should one want this. Because after a fast-forward nobody can see any longer that these five commits belonged together. They lie in main one after the other like pearls on a string. With the merge commit it remains visible that this was a common piece of work, and it can also be taken back as one piece.</p>
<p><code>--squash</code> goes in the opposite direction. All commits of the branch become one single commit, and the intermediate steps such as &ldquo;try something&rdquo; and &ldquo;one more try&rdquo; disappear. Main stays easy to read. The price for it is that Git does not record the connection to the branch. You have already met the consequence in the last chapter: Git then considers the branch not merged.</p>
<p><code>--ff-only</code> is the cautious one. It says: slide forward if possible, and otherwise do nothing and tell me. This is a good setting for fetching the current state of a branch on which you do not work yourself. If it fails, you know that something is different from what you believed.</p>
<h3>A second example: the walking guide</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The hiking club of Bohinj publishes a small guide with twelve walks, one text file per walk. Tjaša describes a new walk to a waterfall on her own branch. She makes four commits: the route, the times, two corrections after she has walked it herself. During this week nobody else works on the guide. When she merges, Git says <code>Fast-forward</code>, and main contains her four commits as if she had made them there directly.</p>
<p>A month later she describes another walk. This time Blaž corrects the bus times in all twelve files during the same week, directly on main. When Tjaša merges now, a merge commit is made. She is unsettled. Did she do something wrong, because last month it looked different?</p>
<p>She did everything exactly as before. The only difference is that the world did not stand still in the meantime. She looks at <code>git log --oneline --graph</code> and sees both cases one below the other: at the bottom four commits in a straight line, at the top a small bubble with her commits on one side and that of Blaž on the other. The drawing tells what really happened, and neither of the two forms is better than the other.</p>
<p>The club later agrees on using <code>--no-ff</code> for each new walk. Their reason is a practical one. In spring a walk had to be taken out again because a bridge was closed, and with a merge commit this took one single command instead of four. Teams come to different decisions here, and any of them is fine as long as everyone knows it.</p>
''', kw=['git merge', 'fast-forward', 'three way merge', 'merge commit', '--no-ff', '--ff-only', '--squash', 'merge base', 'merge-base'])

K.lesson('three', 'How a three way merge decides', f'''
<h3>Why two versions are not enough</h3>
<p>Imagine you find two versions of a letter in a drawer. In one it says &ldquo;We meet at seven&rdquo;, in the other &ldquo;We meet at eight&rdquo;. Which is the newer one, and which did somebody change deliberately. You cannot know. Perhaps it used to be seven and somebody changed it to eight. Perhaps it was the other way round. Perhaps it used to be six, and both have changed it.</p>
<p>Now you find a third sheet, the original draft, and there it says &ldquo;seven&rdquo;. Suddenly everything is clear. One person left it at seven, the other changed it to eight. So the change is the eight, and nobody contradicted it.</p>
<p>This is the whole idea of the three way merge. Git does not only compare the two present states. It looks for the last commit that both have in common, and this is called the merge base. With it Git can say for each place who changed something.</p>
{table(['Base', 'Ours', 'Theirs', 'Result'], [
    ['x', 'x', 'x', 'x (nobody changed it)'],
    ['x', 'y', 'x', 'y (only we changed it)'],
    ['x', 'x', 'z', 'z (only they changed it)'],
    ['x', 'y', 'y', 'y (we both made the same change)'],
    ['x', 'y', 'z', '<b>CONFLICT</b>, you decide']])}
<p>The names in the table will follow you through the whole subject. Base is the common beginning. Ours is the branch on which you are standing. Theirs is the one you are bringing in. Read the table row by row and tell yourself each time what a sensible person would do. You will come to the same result as Git, even in the last row, where a sensible person would ask.</p>
{viz('merge3')}
<p>In the animation you see three text fields, for base, ours and theirs, and a choice for the style of the conflict markers. The text is a small settings file with four lines.</p>
<p>At the start ours has changed the colour to green, and theirs has changed it to red and also raised the price to 12. The result is a conflict. But look closely at what lies between the markers. The price is in there too, although only one side changed it. The reason is that the two lines are neighbours. Git does not work with single lines but with connected blocks, and since theirs changed both lines, they form one block. This block clashes with the change on our side.</p>
<p>Now make an experiment of your own. Write an additional line between colour and price in all three fields, for example <code>size: 40</code>, the same everywhere. The two places no longer touch each other. The price is now merged without a question, and only the colour remains as a conflict. This explains a phenomenon that will meet you in everyday work: a conflict sometimes shows lines about which there was no quarrel at all. They only stood next to the quarrel.</p>
<p>Then try the second suggestion below the picture. Both sides choose green. No conflict, because where both want the same there is nothing to decide.</p>
<h3>A second example: three people and one timetable</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Let us go through one file by hand, exactly as Git does it. The timetable of a small ferry line has four entries: 8, 10, 14 and 18 o&rsquo;clock, one per line. That is the base.</p>
<p>On main someone has changed the first departure from 8 to 7, because pupils have to get to school. On the branch summer someone has changed the last departure from 18 to 20, because it stays light longer.</p>
<p>Git takes the first line. Base 8, ours 7, theirs 8. Only we changed it, so 7. Second line, 10 everywhere, so 10. Third line, 14 everywhere, so 14. Fourth line, base 18, ours 18, theirs 20. Only they changed it, so 20. The result is 7, 10, 14, 20, and nobody had to be asked.</p>
<p>Now compare this with what would have happened without the base. Two lists lie in front of you, 7, 10, 14, 18 and 8, 10, 14, 20. At two places they differ, and you do not know who is right at either. You would have to ask twice. The third sheet turned two questions into none.</p>
<p>This is also why it matters how old the common beginning is. If the last common commit is three days old, few lines have changed since then, and collisions are rare. If it is four months old, nearly every line has been touched by somebody, and most rows of the table lead to the last one.</p>
<h3>What Git cannot see</h3>
<p>Git compares text. It does not know what the text means. From this follow two things. Sometimes it asks although the matter is clear to any human being, for example when two people each add a line at the end of the same list. And sometimes it does not ask although something is wrong.</p>
<p>The second is more dangerous. Suppose somebody renames the function <code>price</code> to <code>total_price</code> and changes all places at which it is used. At the same time somebody else writes a new file that calls <code>price</code>. The two never touched the same line, not even the same file. The merge goes through without a murmur. And afterwards the program is broken, because the new file calls something that no longer exists.</p>
{deep('The ort strategy', '<p>Since Git 2.34 the default merge strategy is <b>ort</b> (Ostensibly Recursive\'s Twin), a rewrite of the older recursive strategy that is much faster and handles renames better. When there is more than one best common ancestor (a criss cross history), ort first merges those ancestors into a virtual base. Other strategies: <b>octopus</b> merges more than two branches at once if there are no conflicts, <b>ours</b> records a merge but keeps our tree completely. Do not confuse the ours strategy (-s ours) with the option -X ours, which only picks our side for conflicting hunks.</p>')}
<p>You do not have to remember the names in this box. One of them you will meet, though, because Git prints it after each such merge: <code>Merge made by the 'ort' strategy</code>. That is simply the name of the procedure that was used.</p>
''', kw=['three way merge', 'base ours theirs', 'ort', 'recursive', 'octopus', 'strategy ours', '-X ours', 'criss cross'])

K.lesson('conflicts', 'Resolving a conflict step by step', f'''
<h3>Two clerks and one form</h3>
<p>In an office two clerks receive a copy of the same form. One corrects the phone number to 40, the other to 41. The colleague who has to file the two together could flip a coin. That would be quick and wrong. Instead she puts both slips next to each other, attaches a note and asks.</p>
<p>A conflict in Git is this note. It is not a fault, and nothing is broken. Git has merged everything it could merge and is asking you for the rest. The merge is paused, not failed, even though the word <code>failed</code> appears in the message.</p>
{sh('A conflict and its fix', """git merge feature
git status
# open shop.yml, edit the marked part, delete the markers
git add shop.yml
git commit""", """Auto-merging shop.yml
CONFLICT (content): Merge conflict in shop.yml
Automatic merge failed; fix conflicts and then commit the result.
On branch main
You have unmerged paths.
  (fix conflicts and run "git commit")
  (use "git merge --abort" to abort the merge)
Unmerged paths:
  (use "git add <file>..." to mark resolution)
        both modified:   shop.yml""")}
<p>Let us go through the output. <code>Auto-merging shop.yml</code> says that Git is attempting to merge this file. <code>CONFLICT (content)</code> says that it did not manage it in one place. <code>Automatic merge failed</code> really means: the automatic part is over, now it is your turn. After that comes the output of <code>git status</code>, and here all three ways that you have are written down. Repair and commit, or abort, or mark a file as solved with <code>git add</code>.</p>
<p>Whoever is unsure in the middle of a conflict should type <code>git status</code>. It always says what has already been done and what is still missing.</p>
{sh('What the file looks like', """<<<<<<< HEAD
colour: green
=======
colour: red
>>>>>>> feature""")}
<p>Inside the file Git has marked the place. Between <code>&lt;&lt;&lt;&lt;&lt;&lt;&lt; HEAD</code> and <code>=======</code> stands our version. Between <code>=======</code> and <code>&gt;&gt;&gt;&gt;&gt;&gt;&gt; feature</code> stands the other one. The markers are ordinary text in your file. Git has put them there, and you take them out again.</p>
{steps('Resolve it', ['Read both sides. Above ======= is ours (HEAD), below is theirs (feature).', 'Edit the text to what it should be. It may be one side, the other, or a mix.', 'Delete every marker line. A left over &lt;&lt;&lt;&lt;&lt;&lt;&lt; will break your code.', 'git add the file to mark it resolved, then git commit to finish the merge.', eq('Changed your mind? git merge --abort returns to the state before the merge')])}
<p>The second point deserves emphasis. You do not have to choose between the two. You may write whatever is right. Often this is a third thing that takes both intentions into account. The question to ask yourself is never &ldquo;which version do I take&rdquo; but &ldquo;what did each of the two want to achieve&rdquo;.</p>
{fxs(
    fx('Abort', '<code>git merge --abort</code>', 'Puts everything back as it was before git merge started.', key=True),
    fx('Take one whole side for a file', '<code>git checkout --ours file</code> or <code>--theirs file</code>', 'Then git add file. Useful for generated files such as lock files.'),
    fx('See the base too', '<code>git config merge.conflictStyle diff3</code>', 'Markers then also show the base version between ||||||| and =======. zdiff3 is a tidier variant.'),
    fx('Remember resolutions', '<code>git config rerere.enabled true</code>', 'Reuse recorded resolution: when the same conflict comes back, Git applies your earlier fix.'))}
<p>Of these cards the third is the one that helps most in everyday life. If the base is shown as well, you see not only two answers but also the question from which both started. The next chapter is devoted entirely to conflicts and shows this in detail.</p>
{note('A file with conflict markers still compiles in some languages, for example inside a YAML string or a Markdown file. Search for &lt;&lt;&lt;&lt;&lt;&lt;&lt; before committing, or let a pre-commit check do it.', 'warn')}
{scene('two testers, one config file', '<p>Asha raises a timeout to 30 seconds for slow test machines. Ravi lowers it to 10 to make failures show faster. Both edit the same line, so the merge stops. Git cannot know which is right. The team talks, picks 20, writes it, and commits the merge. Conflicts are a conversation, not an error.</p>')}
<h3>When you lose your way</h3>
<p>Sooner or later everybody sits in front of a file with six conflicts and no longer knows what belongs where. For this moment there is a rule: you can always go back. <code>git merge --abort</code> restores the state from before the merge, and you can start again with a cup of tea, or tomorrow, or together with the person who wrote the other half. Nothing is lost by this, because both branches still exist unchanged. The merge is not a door that falls shut behind you.</p>
<p>One condition belongs to it. Before a merge your folder should be clean, that is, <code>git status</code> should not list any changes. If you have uncommitted work on the table, aborting may not be able to restore it completely. So first commit or put aside, then merge. With this habit a merge is one of the least dangerous things you can do in Git.</p>
<h3>A second example: the hall of the sports club</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A sports club in Szombathely keeps the plan of its hall in a text file. Each line is one hour. Gergő and Piroska both look after it. On Monday the volleyball women ask Gergő for a longer training session. He changes the line for eight o&rsquo;clock on Wednesday from &ldquo;badminton&rdquo; to &ldquo;volleyball&rdquo;. On the same day the badminton group asks Piroska whether it could have more space, and she changes the same line to &ldquo;badminton, both halves&rdquo;.</p>
<p>In the evening Piroska merges and gets a conflict. Between the markers stand volleyball and badminton in both halves. The base says badminton.</p>
<p>She could take her own version. It would be three commands, and the plan would be free of contradictions. On Wednesday two groups would then stand in front of the door. Instead she calls Gergő, and in five minutes they find a solution: volleyball in one half, badminton in the other, and next week the other way round. She writes this into the file, deletes the markers and commits.</p>
<p>Without the note from Git nobody would have noticed on Monday that two promises had been given. If the plan had been a file on a shared drive, the last one to save would have won, and the first would have learned of it on Wednesday at the hall door. The conflict was the earliest possible moment at which two people learned of each other.</p>
''', kw=['merge conflict', 'conflict markers', 'git merge --abort', 'checkout --ours', 'checkout --theirs', 'conflictStyle', 'diff3', 'zdiff3', 'rerere', 'unmerged paths'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the shared story to the syntax tree</h3>
{ladder(
    '<p>Two friends edit copies of the same story. Git compares both copies with the original. If they changed different sentences, Git combines them. If they changed the same sentence differently, Git asks you which to keep.</p>',
    '<p>A merge commit has two parents. A fast-forward only moves the pointer. A three way merge combines base, ours and theirs, and conflicts happen when both sides change overlapping lines differently.</p>',
    '<p>The merge base is a lowest common ancestor in the commit DAG. With several best common ancestors, ort merges them recursively into a virtual base. Rename detection pairs deleted and added files by similarity so changes follow moved files.</p>',
    '<p>Line based three way merge knows nothing about code structure. Research on structured and semistructured merge parses the code into syntax trees to merge more safely, and studies show many textual merges that succeed still introduce semantic conflicts that only tests catch, which is a strong argument for running CI on the merge result.</p>')}
<p>The third box speaks of several best common ancestors. This happens when two branches have been merged into each other crosswise. Then there is not one last common commit but two that are equally close. Git first merges these two with each other and uses the result as the base. In ordinary projects you will never notice this. You only have to know that Git also has an answer to this case.</p>
<p>Rename detection, which is mentioned there too, is quite useful in everyday work. If you rename <code>cart.py</code> to <code>basket.py</code> while someone else repairs a fault in <code>cart.py</code>, the repair ends up in <code>basket.py</code>. Git does not store that you renamed the file. It recognises it by the fact that a file disappeared and a very similar one appeared.</p>
{note('A clean merge is not a correct merge. Two changes can merge without any conflict and still break the program together. That is why CI on pull requests tests the merged code, not only the branch.', 'exam')}
<h3>A wrong belief: no conflict means everything is fine</h3>
<p>This is the most expensive mistake of this chapter, so here it is once more on its own. The message that a merge went through says that no two people wrote on the same place in different ways. It does not say that the result makes sense. Remember the renamed function. Or take a recipe: one person halves all amounts because they cook for two, the other adds a new ingredient in the amount for four. Different lines, no conflict, and the soup is spoiled.</p>
<p>There are two things that help against this. The first is tests that run automatically on the merged state, and you will build these yourself in steps 7 and 8. The second is that people tell each other what they are working on. A tool can compare texts. It cannot compare intentions.</p>
<h3>What you should take with you</h3>
<ul><li>You always merge into the branch on which you are standing.</li><li>If only one side has gone on, main slides forward. If both have, a merge commit with two parents is made.</li><li>The third version, the base, tells Git who changed what.</li><li>A conflict is a question to people, and the answer may be a third text.</li><li>A merge without a conflict is not a proof that the program works. Only tests show that.</li></ul>
<p>Something for today: in an empty folder build the case with the shopping list. Write three lines, commit, make a branch, change line 1 there and line 3 on main, and merge. Then repeat it so that both change line 1. Before each merge say aloud what is going to happen, and then compare.</p>
''', kw=['semantic conflict', 'structured merge', 'merge result testing'])

K.quiz('e', 'When can Git fast-forward?', ['When both branches have new commits', 'When the current branch has not moved since the other branch started', 'Always', 'Never on main'], 1, 'Nothing to combine.', 'main just slides forward to the tip.')
K.quiz('e', 'A merge commit has how many parents?', ['0', '1', '2 or more', 'Exactly 3'], 2, 'Two lines join.', 'Usually 2. An octopus merge has more.')
K.quiz('e', 'Which command cancels a merge with conflicts and restores the earlier state?', ['git merge --stop', 'git merge --abort', 'git reset --soft', 'git revert'], 1, 'Abort.', 'It returns to the state before git merge.')
K.quiz('m', 'In conflict markers, the part above ======= comes from', ['theirs', 'ours (HEAD)', 'the base', 'the remote'], 1, 'HEAD is first.', '<<<<<<< HEAD starts ours.')
K.quiz('m', 'Base x, ours x, theirs z. The merge result is', ['x', 'z', 'conflict', 'both'], 1, 'Only one side changed.', 'Git takes the side that changed.')
K.quiz('m', 'How do you tell Git a conflict is resolved?', ['git resolve', 'git add the file', 'git push', 'git merge --done'], 1, 'Stage it.', 'git add marks it resolved, then git commit.')
K.quiz('m', 'What does --no-ff do?', ['Refuses to merge', 'Makes a merge commit even when a fast-forward was possible', 'Squashes', 'Skips conflicts'], 1, 'No fast-forward.', 'It keeps a visible merge commit.')
K.quiz('h', 'What is the default merge strategy in current Git?', ['recursive', 'ort', 'octopus', 'resolve'], 1, 'Since 2.34.', 'ort replaced recursive as the default in Git 2.34.')
K.quiz('h', 'git merge -s ours other versus git merge -X ours other', ['Same thing', '-s ours ignores all of their changes, -X ours only picks ours for conflicting parts', '-X ours ignores everything', 'Neither exists'], 1, 'Strategy versus option.', 'The strategy keeps our whole tree, the option only settles conflicts.')
K.quiz('x', 'A merge finished with no conflicts but the tests now fail. What is the likely cause?', ['Git bug', 'A semantic conflict: two compatible text changes that break together', 'Line endings', 'The merge base was wrong'], 1, 'Clean text, broken logic.', 'Text merge does not understand code, so CI must test the merge result.')

K.calc('e', 'main has 3 new commits and feature has 4 since they split. How many parents does the merge commit have?', '2', 'Two branches.',
       ['git merge feature on main joins two tips.', 'Commit counts do not matter.', eq('2 parents')], check=2)
K.calc('e', 'main has 0 new commits and feature has 5. git merge feature (default options) creates how many new commits?', '0', 'Fast-forward.',
       ['main has not moved, so a fast-forward is possible.', 'The pointer moves to feature\'s tip.', eq('0 new commits')], check=0)
K.calc('m', 'Same as before but with --no-ff. How many new commits?', '1', 'A merge commit is forced.',
       ['--no-ff refuses to fast-forward.', 'One merge commit is made.', eq('1')], check=1)
K.calc('m', 'A file has 6 parts. Ours changed parts 2 and 5, theirs changed parts 5 and 6, both changed part 5 differently. How many conflicts?', '1', 'Only part 5 overlaps.',
       ['Part 2: ours only, taken.', 'Part 6: theirs only, taken.', eq('Part 5: changed differently on both, 1 conflict')], check=1)
K.calc('h', 'With --squash, feature had 7 commits. After git merge --squash feature and git commit, how many new commits are on main?', '1', 'One ordinary commit.',
       ['Squash stages all changes as one change.', 'git commit records it once.', eq('1 commit, with one parent')], check=1)
K.calc('h', 'C0 to C1 to C2 to C3 is main. feature starts at C1 with C4, C5. What is the merge base? Give the number after C.', '1', 'Newest shared commit.',
       ['Ancestors of C3: C3, C2, C1, C0.', 'Ancestors of C5: C5, C4, C1, C0.', eq('Newest shared: C1')], check=1)

K.must('Fast-forward', 'If the current branch has not moved, merge just moves the pointer. --no-ff forces a merge commit, --ff-only forbids one.')
K.must('Three way merge', 'Base, ours, theirs. One side changed: take it. Same change: take it. Different changes: conflict.')
K.must('Resolve', 'Edit, delete <<<<<<< ======= >>>>>>> markers, git add, git commit. git merge --abort to give up.')
K.must('Strategies', 'ort is the default since Git 2.34. -s ours keeps our tree, -X ours only settles conflicts our way.')
K.must('Clean is not correct', 'A merge without conflicts can still break the program. Test the merged result in CI.')

T = K.topic(
    slug='merging', topic='merging', step=(2, 'Branching and merging', 'git-branch', 'Branches as pointers, fast-forward and three way merges, conflicts, rebase, interactive rebase and cherry-pick.', 'Intermediate'),
    title='Merging and resolving conflicts', short='Merging', badge='2.2', minutes=45, added='2026-11-02',
    lead='Know when Git fast-forwards and when it makes a merge commit, see how a three way merge decides, and resolve conflicts calmly.',
    desc='Fast-forward, three way merge, the merge base, --no-ff, --ff-only and --squash, conflict markers, resolving and aborting, conflict styles, rerere, the ort strategy, ours and theirs, and semantic conflicts.',
    summary='Fast-forward versus three way merge, merge base, squash, conflicts and markers, abort, diff3, rerere and the ort strategy.',
    keywords=['git merge', 'fast-forward', 'merge conflict', 'merge base', 'no-ff', 'squash merge', 'ort', 'rerere'],
    recap='<p>Git fast-forwards when it can, otherwise it merges base, ours and theirs. It only asks you where both sides changed the same lines differently.</p>')
