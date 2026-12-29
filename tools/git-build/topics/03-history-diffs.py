# Chapter 1.3: reading history and differences. git log options, git show, git diff and its three comparisons, unified
# diff hunks, git blame, naming commits (~, ^, @{n}) and ranges (.., ...). Sources: Pro Git 2.3 and 7.1, gitrevisions(7),
# git-log, git-diff and git-blame manuals.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('log', 'Reading history with git log', f'''
<h3>The logbook on the ferry</h3>
<p>On the bridge of a ferry lies a logbook. Every watch enters what happened: 06:10 cast off, 07:45 fog, speed reduced, 08:30 engine two serviced, signed by the officer on duty. On most days nobody reads it. But when engine two makes a noise in November, somebody leafs back and finds out within a minute when it was last serviced, by whom, and what was noted.</p>
<p><code>git log</code> is the reading of such a logbook. Each entry is a commit. It shows the id, the author, the date and the message. The newest entry is at the top, so that you see first what happened last.</p>
<p>In a real project, though, the logbook has thousands of entries. Typing <code>git log</code> without anything else gives you a very long text through which you scroll with the space bar and which you leave with the <code>q</code> key. This key is worth remembering, because beginners often think that the terminal has got stuck. The art lies in the options that turn the long book into a short answer.</p>
{fxs(
    fx('Compact history', '<code>git log --oneline --graph --decorate --all</code>', 'One line per commit, a text drawing of branches and merges, branch and tag names, every branch not just the current one.', key=True),
    fx('Filter', '<code>git log -n 5</code>, <code>--author=Asha</code>, <code>--since="2 weeks ago"</code>, <code>--grep=login</code>', 'Last 5 commits, by one person, in a time window, or with a word in the message.'),
    fx('What a change touched', '<code>git log -p</code>, <code>git log --stat</code>, <code>git log -- path/file</code>', '-p adds the full diff, --stat lists changed files with counts, and -- path limits history to one file.'),
    fx('Find code', '<code>git log -S "price_limit"</code>', 'The pickaxe: commits that added or removed that text. Great for "when did this function appear?".', key=True),
    fx('One commit in full', '<code>git show &lt;commit&gt;</code>', 'Message plus diff. git show HEAD:app.py prints the file as it was in that commit.'))}
<h3>Four questions, four ways of asking</h3>
<p>It helps to say the question in plain words first and then look for the option.</p>
<ul><li>What has been going on lately? That is the first card, one line per commit with a small drawing of the branches. Many people create a short name for this long command, as you will see in step 4.</li><li>What did a certain person do, or what happened in a certain week? That is the second card. The filters can be combined, for example everything by Asha in the last two weeks that contains the word login.</li><li>What happened to this one file? For that you put the path at the end, after two hyphens. The hyphens tell Git that from here on only file names follow. This avoids confusion if a branch and a file have the same name.</li><li>When did this piece of text appear or disappear? That is <code>-S</code>, and it is the least known and most useful of all. It searches neither the messages nor the present files. It searches for commits in which the number of occurrences of a text changed, so where it was added or removed.</li></ul>
{sh('Typical log output', """git log --oneline --graph -6""", """*   a41f0c2 (HEAD -> main) Merge branch 'feature/search'
|\\
| * 7c9e1d0 (feature/search) Add search by price
| * 33b2a91 Add search box
* | 51de0f4 Fix typo on checkout page
|/
* 0b8e3a7 Add product list""")}
<p>Read this drawing from bottom to top, for that is the direction of time. At the bottom stands <code>0b8e3a7</code>, the common beginning. Then the line splits. On the left a typing error is corrected on main. On the right, on the branch <code>feature/search</code>, two commits are made, first the search box, then the search by price. At the top the asterisk with two lines running into it shows a merge: both ways come together again. The names in brackets are signs that point to a commit, and <code>HEAD</code> is the sign for &ldquo;you are here&rdquo;.</p>
{scene('who broke the price filter?', '<p>A tester finds that the price filter ignores decimals. Instead of reading every file, the developer runs git log -S "round(" -- src/filter.py and gets two commits. git show on the newer one shows a round() call added last Tuesday. Bug found in five minutes.</p>')}
<h3>A second example: the disappearing opening hours</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small museum of clocks in Le Locle has a website made of simple text files, and Noémie Droz looks after it together with two volunteers. In February a visitor complains. The page used to say that the museum is open on the first Sunday of the month. Now it no longer does.</p>
<p>Noémie could look through all the commits since last year, and there are two hundred of them. The words that are missing are &ldquo;first Sunday&rdquo;. So she asks precisely this: <code>git log --oneline -S "first Sunday" -- visit.html</code>. Two lines come back. The older one is from 2024, &ldquo;Add opening on first Sunday&rdquo;. The newer one is from three weeks ago, &ldquo;Rewrite visitor information in simpler language&rdquo;.</p>
<p>With <code>git show</code> and the id of the newer commit she sees the complete change. One of the volunteers had rewritten the entire paragraph, and it had indeed become easier to read. The Sunday had got lost on the way. Nobody had decided to close on Sundays. She puts the sentence back and writes in the message where it had been lost.</p>
<p>Notice why this search worked so quickly. She did not ask &ldquo;who changed the file&rdquo;, because many people had changed it. She asked for the disappearance of a certain text. If you search for a fault, first look for a word that is there now and was not before, or the other way round. Then <code>-S</code> does the rest.</p>
''', kw=['git log', '--oneline', '--graph', '--all', 'git show', 'pickaxe', 'log -S', '--author', '--since', '--stat'])

K.lesson('diff', 'git diff: three comparisons and how to read a hunk', f'''
<h3>Two versions of a rental contract</h3>
<p>You receive a new rental contract, twelve pages long, and the landlord says that only small things have changed. What you want now is not to read twelve pages. You want to put the old one next to the new one and see only what is different. This is what a diff is, short for difference.</p>
<p>What is easy to forget is that a diff always needs two things. The question &ldquo;what has changed&rdquo; makes no sense until you say compared with what. Since Git has three places, the working tree, the staging area and the repository, there are several possible comparisons, and each answers a different question.</p>
{table(['Command', 'Compares', 'Answers'], [
    ['<code>git diff</code>', 'working tree with the index', 'What have I changed but not staged?'],
    ['<code>git diff --staged</code>', 'index with HEAD', 'What will my next commit contain?'],
    ['<code>git diff HEAD</code>', 'working tree with HEAD', 'Everything since the last commit'],
    ['<code>git diff main feature</code>', 'two commits', 'How do these branches differ?'],
    ['<code>git diff main...feature</code>', 'merge base of the two with feature', 'What did feature add since it split off?']])}
<p>The three upper lines belong together. <code>git diff</code> asks what lies on the table and not yet in the box. <code>git diff --staged</code> asks what lies in the box and is not yet in the last parcel. <code>git diff HEAD</code> asks for both together. If you want to know before a commit what will be recorded, the second one is the right one.</p>
{note('git diff with no arguments shows nothing after git add. The changes did not vanish: they moved to the index. Use git diff --staged.', 'warn')}
<p>This is a moment of fright that nearly everyone has once. You have worked for an hour, added everything, type <code>git diff</code> to look at it again, and nothing comes. Nothing is lost. The table and the box are simply equal at that moment, and between equal things there is no difference.</p>
<p>The two lower lines of the table compare branches, and they differ by one dot. With two names next to each other Git compares the two final states directly. With three dots it goes back to the point at which the ways separated and shows only what the second branch has added since then. When you look at a colleague&rsquo;s work, the second is what you want, because otherwise you also see everything that has happened on main in the meantime.</p>
<h3>How to read the output</h3>
{viz('diffviz')}
<p>Two text fields stand at the top of the animation, on the left the old version of a shopping list, on the right the new one. The third control is a slider for the context lines. The new list says brown bread instead of bread, and at the end coffee was added.</p>
<p>Between the columns, thin lines connect what is the same in both. What has no partner on the left is marked in red as removed. What has no partner on the right is marked in green as added. The result below is written exactly as Git writes it.</p>
<p>At a context of 1 the result has two parts. Such a part is called a hunk, and each one begins with a line full of numbers. Take the first, <code>@@ -2,3 +2,3 @@</code>. The minus stands for the old file and the plus for the new one. So: from line 2 of the old file you see three lines, and these correspond to three lines from line 2 of the new file. The second one is <code>@@ -7 +7,2 @@</code>. When there is only one line, the number after the comma is left out. One old line from line 7 has become two new ones.</p>
<p>Now push the slider to 3, which is Git&rsquo;s default. The two hunks become a single one, because their surroundings now touch, and the number line says <code>@@ -1,7 +1,8 @@</code>: seven lines have become eight. Push it to 0, and all unchanged lines disappear. That is short but hard to read, because you no longer see where you are.</p>
{fxs(fx('Hunk header', '<code>@@ -a,b +c,d @@</code>', 'The old file from line a for b lines became the new file from line c for d lines. Lines start with space (context), - (removed) or + (added).', key=True),
     fx('Word level and stats', '<code>git diff --word-diff</code>, <code>git diff --stat</code>', 'Shows changed words inside a line, or only counts per file.'))}
<p>Notice also what happened to the bread. Only one word was added, &ldquo;brown&rdquo;. But Git shows the whole line as removed and a whole line as added. Git compares lines, not words. When you correct a long paragraph that stands on a single line, the diff shows the entire paragraph twice. For such cases there is <code>--word-diff</code>, which marks only the words. And it is the reason why people who write texts with Git like to begin a new line after each sentence.</p>
{deep('How Git finds the differences', '<p>Git compares lines. It finds a longest common subsequence of lines (the default Myers algorithm finds a shortest edit script), keeps those lines as context and marks the rest as removed or added. Options --patience and --histogram give diffs that are easier to read when code blocks move. A changed line is always one deletion plus one addition.</p>')}
<h3>A second example: the salt in the bread</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The baker Iñaki Etxeberria in Gernika keeps the recipes of his shop in text files, one ingredient per line. His son, who has just joined the business, tidies up the sourdough recipe on a Sunday. He sorts the ingredients by weight and rounds two amounts. Before the commit he looks at the diff.</p>
<p>There are nine lines with a minus and nine with a plus. Nearly everything is red and green, although he only wanted to round two amounts. For moving a line looks to Git like a removal in one place and an insertion in another. Among these eighteen lines he overlooks that the salt has become 200 grams instead of 20. His finger had slipped.</p>
<p>His father looks over it and asks for something that many teams demand: first a commit that only sorts, then a second one that only changes amounts. The son takes the change apart. The second diff now has three pairs of lines, and among three pairs the salt cannot be overlooked. The sorting commit is long, but it needs only one question, which is whether it really only sorts. Mixing both makes the reader look for a needle in the hay.</p>
''', kw=['git diff', 'diff --staged', 'diff HEAD', 'hunk', '@@', 'word-diff', 'Myers', 'patience', 'histogram'])

K.lesson('names', 'Naming commits: HEAD, ~, ^ and ranges', f'''
<h3>How you name a house without a number</h3>
<p>There are several ways of telling somebody which house you mean. You can give the exact address. You can say &ldquo;the house with the blue door&rdquo;, if everyone knows it. Or you can say &ldquo;from the church two houses back&rdquo;. All three lead to the same house, and depending on the situation one is more practical than the other.</p>
<p>With commits it is the same. The exact address is the id. It has forty characters, but a unique beginning is enough, usually seven or eight. The blue door is a name, a branch such as <code>main</code> or a tag such as <code>v1.0</code>. And &ldquo;two houses back&rdquo; is written with two small signs that this lesson is about.</p>
<p>The most important fixed point is called HEAD. This is the commit on which you are standing at the moment, usually the newest of your branch. Seen from there you count backwards.</p>
{fxs(
    fx('Ancestors', '<code>X~n</code> = n first parents back. <code>X^n</code> = the n-th parent of X', 'HEAD~1 is the parent, HEAD~2 the grandparent. For a merge commit, X^1 is the branch you were on and X^2 is the branch you merged in.', key=True),
    fx('Two dots', '<code>A..B</code> = reachable from B but not from A', 'git log main..feature lists what feature has that main does not.', key=True),
    fx('Three dots', '<code>A...B</code> = reachable from either but not both', 'With git log --left-right each commit is marked &lt; or &gt; for its side.'),
    fx('Where HEAD was', '<code>HEAD@{n}</code>', 'The n-th previous position of HEAD, from the reflog. HEAD@{1} is where you were before the last move.'))}
<h3>Wave and caret</h3>
<p>The wave <code>~</code> goes back along the line. <code>HEAD~1</code> is the commit before the present one, <code>HEAD~2</code> the one before that. As long as a history has no branches, this is all you need.</p>
<p>The caret <code>^</code> answers a different question. A commit that came about by merging has two predecessors, like a child that has two parents. With the caret you choose which one you mean. <code>HEAD^1</code> is the first parent, which is the branch on which you were standing during the merge. <code>HEAD^2</code> is the second, the branch that was brought in.</p>
<p>One rule of thumb: the wave says how many steps, the caret says which way. And whenever Git walks back with the wave through a merge, it always takes the first parent.</p>
{viz('revsel')}
<p>The graph in the animation has two lanes, main at the top and feature below. Type a name in the field, and the matching commit gets a yellow ring. While you are typing, the answer is hidden, so that you can guess first. Then set the tick at Reveal the answer.</p>
<p>Try <code>main~1</code>. The result is C5, the merge. <code>main~2</code> is C4, &ldquo;fix typo&rdquo;, because the way goes on along the first parent. <code>main~3</code> is C1. The commits C2 and C3 from the lower lane you never reach like this. To get there you write <code>main~1^2</code>: one step back to the merge, then to its second parent. That is C3, &ldquo;style&rdquo;.</p>
<h3>Whole ranges</h3>
<p>Often you do not want to name one commit but several, for example everything that is new since the last release. For this there are the dots. <code>A..B</code> means: everything that can be reached from B, without what can already be reached from A. In the animation <code>v1.0..main</code> gives four commits, C6, C5, C3 and C2. The first two lie on main itself. The other two came in through the merge, and they too are new since v1.0, although they were made on another branch.</p>
<p>Now try <code>main..feature</code>. The result is zero commits. That is correct and very useful: feature has nothing that main does not have yet. So this branch is completely merged and can be deleted without a loss. In daily work this question is asked more often than one would think.</p>
<p>With three dots you get what is on one side only, no matter on which. <code>feature...v1.0</code> gives C4, C3, C2 and C1.</p>
{steps('Work it out: G is a merge with parents E (first) and D (second)', ['G~1 follows the first parent: E.', 'G^2 is the second parent: D.', 'G~3 is G, E, C, B going back three first parents: B.', eq('D..G = commits reachable from G minus those from D = E, G')])}
{note('HEAD~2 and HEAD^^ name the same commit. HEAD^2 is different: it is the second parent of HEAD and only exists if HEAD is a merge commit.', 'exam')}
''', kw=['HEAD', 'HEAD~1', 'HEAD^2', 'tilde', 'caret', 'double dot', 'triple dot', 'revision', 'gitrevisions', 'HEAD@{1}'])

K.lesson('blame', 'Who wrote this line and why', f'''
<h3>The pencil note in the margin</h3>
<p>In an old family cookbook somebody has written &ldquo;not with aluminium!&rdquo; in pencil next to the rhubarb cake. You do not know whether to take it seriously. If you knew the handwriting, you could ask. If it was your grandmother, who baked this cake every May, you would use a different tin.</p>
<p><code>git blame</code> shows the handwriting for each line. In front of every line of a file stands which commit changed it last, who made that commit and when. The name of the command is unfortunate, because it sounds like looking for a culprit. What it is really for is finding out whom or what you can ask about a line.</p>
{sh('Blame a few lines', 'git blame -L 3,5 src/cart.py', """5d2c11e3 (Asha 2026-10-02 10:14:21 +0530 3) def total(items):
9f0aa71c (Ravi 2026-10-20 16:40:02 +0530 4)     s = sum(i.price for i in items)
9f0aa71c (Ravi 2026-10-20 16:40:02 +0530 5)     return round(s, 2)""")}
<p>Three lines are shown here, and in front of each stand the id, the name, the time and the line number. The function itself is by Asha from the second of October. Lines 4 and 5 are by Ravi from the twentieth. If you want to know why the result is rounded, you look at the commit <code>9f0aa71c</code> with <code>git show</code>, and there you find the message and everything else that was changed on that occasion.</p>
{fxs(fx('Line by line authors', '<code>git blame -L 10,20 app.py</code>', 'For each line: the commit, author and date that last changed it. -w ignores whitespace changes, -C finds lines moved from other files.'),
     fx('Ignore big reformat commits', '<code>git blame --ignore-revs-file .git-blame-ignore-revs</code>', 'Skip commits listed in the file, such as a project wide formatting run, so blame shows the real author. GitHub reads this file too.'))}
<p>So there are always two steps. Blame gives you the id, and the commit gives you the reason. Anyone who stops after the first step has a name and nothing else, and a name explains nothing.</p>
<h3>A second example: the odd number in the lift</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a block of flats in Rijeka the caretaker&rsquo;s company uses a small program that decides when the lift is sent down to the ground floor by itself. In it stands <code>wait = 47</code>. Ivana Babić is supposed to simplify the program. Forty seven seconds looks arbitrary, and she would like to make it sixty.</p>
<p><code>git blame</code> says that the line was last changed four months ago by a colleague named Dario, in the commit &ldquo;Format all files&rdquo;. That does not help, because this commit only moved spaces. Dario had touched every line of the project, and the handwriting in front of all lines is now his. Ivana repeats the command with <code>-w</code>, which ignores changes of spaces. Now a different commit appears, three years old: &ldquo;Set waiting time to 47 s, at 60 s the light in the cabin goes out first and residents were frightened&rdquo;.</p>
<p>She leaves the number as it is and adds a comment next to it. Afterwards she writes the id of the formatting commit into the file <code>.git-blame-ignore-revs</code>, so that the next person does not have to search twice.</p>
<p>There are two lessons in this. An odd number is often the result of an experience. And the last person who touched a line is not always the one who can explain it. If the first answer does not help, go one step further back.</p>
<h3>A wrong belief: the history is there for finding the guilty</h3>
{ladder(
    '<p>git log is the diary of the project, git diff shows what changed between two pages of the diary, and git blame tells you who wrote each sentence.</p>',
    '<p>Revisions name commits, ranges name sets of commits. A..B is the set difference of the ancestor sets, A...B the symmetric difference. Most history commands accept both.</p>',
    '<p>Range arithmetic is defined on the commit graph: ^A B, A..B and B --not A are the same set. Merge commits make first parent history special: git log --first-parent shows only the commits made on the branch itself, a clean view of a main branch that receives merges.</p>',
    '<p>Line tracking across renames and moves (blame -C -C) is a hard problem studied as code provenance. Tools like SZZ use blame to find the commits that introduced a bug from the commits that fixed it, a core method in empirical software engineering research.</p>')}
<p>In some teams blame is used to point at somebody. The effect can be predicted. People then write vague messages and make changes under pressure when nobody is looking, and the history becomes worthless for everyone. A line that turns out to be wrong today was usually sensible with the knowledge of that time, and it was often looked at by a second person as well. The useful question is which knowledge was missing then, and how the next person gets it in time.</p>
<h3>What you should take with you</h3>
<ul><li><code>git log</code> answers questions about the past. Say the question in plain words first, then choose the option.</li><li><code>-S</code> finds the commit in which a text appeared or disappeared.</li><li>A diff always compares two things. Without an addition it is the folder and the staging area, with <code>--staged</code> the staging area and the last commit.</li><li>The wave counts steps back, the caret chooses a parent, and <code>A..B</code> is what B has beyond A.</li><li><code>git blame</code> leads to the commit, and the commit leads to the reason.</li></ul>
<p>Something for today: take any project on your computer that is kept in Git, or get a small public one. Choose a line that seems strange to you. Find out with <code>git blame</code> and <code>git show</code> why it is there, and write the reason down in one sentence. If the history does not contain the reason, you now know what your own next message should contain.</p>
''', kw=['git blame', 'blame -L', 'ignore-revs', 'first-parent', 'SZZ'])

K.quiz('e', 'Which command shows one line per commit with branch names and a drawing of merges?', ['git log --oneline --graph --decorate', 'git status -s', 'git show --all', 'git diff --graph'], 0, 'Graph.', 'These options make the compact graph view.')
K.quiz('e', 'You staged all changes. git diff shows nothing. Why?', ['Changes are lost', 'git diff compares the folder with the index, and they are equal now', 'Git is broken', 'You need to push'], 1, 'Where did they go?', 'Use git diff --staged to see staged changes.')
K.quiz('e', 'HEAD means', ['The first commit', 'The commit you are on now', 'The remote', 'The newest tag'], 1, 'Where you are.', 'HEAD usually points to the current branch, which points to a commit.')
K.quiz('m', 'HEAD~2 is', ['The second parent of HEAD', 'The grandparent of HEAD along first parents', 'Two commits ahead', 'The commit two days ago'], 1, 'Tilde walks back.', '~ follows first parents.')
K.quiz('m', 'For a merge commit M, M^2 is', ['The grandparent', 'The tip of the branch that was merged in', 'The merge base', 'M itself'], 1, 'Second parent.', 'The first parent is the branch you were on, the second the one merged in.')
K.quiz('m', 'git log main..feature lists', ['Commits on main not on feature', 'Commits on feature not on main', 'All commits', 'Commits on both'], 1, 'Reachable from the right, not the left.', 'A..B = in B, not in A.')
K.quiz('m', 'In a hunk header @@ -12,4 +12,5 @@, how many lines does the new side have?', ['4', '5', '12', '9'], 1, 'Plus side.', '+12,5: starting at line 12, 5 lines.')
K.quiz('h', 'Which command finds commits that added or removed the text "apply_discount"?', ['git grep apply_discount', 'git log -S apply_discount', 'git blame apply_discount', 'git diff apply_discount'], 1, 'Pickaxe.', 'git grep searches the files now, log -S searches changes over history.')
K.quiz('h', 'git diff main...feature compares feature with', ['main', 'the merge base of main and feature', 'HEAD', 'origin'], 1, 'Three dots in diff.', 'For diff, A...B means merge base of A and B against B.')
K.quiz('x', 'How do you stop blame from pointing every line at a big formatting commit?', ['git blame --quiet', 'List that commit in .git-blame-ignore-revs and use --ignore-revs-file', 'Delete the commit', 'git blame -w only'], 1, 'Ignore revisions.', 'blame skips listed commits and looks past them.')

K.calc('e', 'A hunk header reads @@ -20,6 +20,8 @@ and has 5 context lines. How many lines were added if 1 line was removed?', '3', 'New side = context + added.',
       ['Old side 6 = context 5 + removed 1.', 'New side 8 = context 5 + added.', eq('added = 8 − 5 = 3')], check=3)
K.calc('e', 'A straight history A, B, C, D, E with HEAD at E. Which letter is HEAD~3? Give its position counting A as 1.', '2', 'Walk back three.',
       ['HEAD~1 = D.', 'HEAD~2 = C.', eq('HEAD~3 = B, position 2')], check=2)
K.calc('m', 'History A, B, C on main. feature branches from B and adds X, Y. How many commits does git log main..feature show?', '2', 'In feature, not in main.',
       ['feature reaches A, B, X, Y.', 'main reaches A, B, C.', eq('{A, B, X, Y} − {A, B, C} = {X, Y}: 2 commits')], check=2)
K.calc('m', 'Same history. How many commits does git log main...feature show?', '3', 'Symmetric difference.',
       ['Only in main: C.', 'Only in feature: X, Y.', eq('1 + 2 = 3 commits')], check=3)
K.calc('h', 'G is a merge with parents E and D. E has parent C, D has parent C, C has parent B, B has parent A. How many commits are reachable from G, including G?', '6', 'Count A to G without F.',
       ['Start at G, add E and D.', 'Both lead to C, then B, then A.', eq('G, E, D, C, B, A = 6')], check=6)
K.calc('h', 'git diff --stat says "3 files changed, 27 insertions(+), 9 deletions(-)". What is the net change in line count?', '18', 'Insertions minus deletions.',
       ['27 lines added.', '9 lines removed.', eq('27 − 9 = 18 more lines')], check=18)

K.must('git log', '--oneline --graph --all for the picture. -S text to find when code appeared. -p and --stat for what changed. -- path for one file.')
K.must('Three diffs', 'git diff: folder vs index. git diff --staged: index vs HEAD. git diff HEAD: folder vs HEAD.')
K.must('Hunks', '@@ -a,b +c,d @@: old lines a to a+b-1 became new lines c to c+d-1. A changed line is one - and one +.')
K.must('Naming commits', 'X~n: n first parents back. X^n: n-th parent of a merge. HEAD@{n}: where HEAD was n moves ago.')
K.must('Ranges', 'A..B: in B not in A. A...B: in one but not both (log), or merge base to B (diff).')

T = K.topic(
    slug='history-diffs', topic='history-diffs', step=(1, 'Getting started with Git', 'git-start', 'What version control is, how Git thinks, the three areas of a repository, and how to read history and differences.', 'Beginner'),
    title='Reading history: log, diff, blame and naming commits', short='History and diffs', badge='1.3', minutes=45, added='2026-11-02',
    lead='Search history like a detective, read every part of a diff, and name any commit with ~, ^, .. and ...',
    desc='git log and its filters, git show, the pickaxe, git diff against the index, HEAD and other commits, hunk headers, the diff algorithm, ~ and ^, HEAD@{n}, two dot and three dot ranges, and git blame.',
    summary='git log filters and the pickaxe, the three diffs and hunk headers, ~, ^, reflog names, .. and ... ranges, and git blame.',
    keywords=['git log', 'git diff', 'git show', 'git blame', 'HEAD~1', 'HEAD^2', 'double dot', 'triple dot', 'hunk'],
    recap='<p>git log tells the story, git diff shows exact line changes, and ~, ^, .. and ... let you point at any commit or set of commits.</p>')
