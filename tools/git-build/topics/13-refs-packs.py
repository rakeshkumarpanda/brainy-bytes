# Chapter 5.2: refs, HEAD, the index, plumbing commands, packfiles and deltas, git gc, fsck, dangling objects and the
# reftable format. Sources: Pro Git 10.1, 10.3, 10.4, 10.7, gitrepository-layout, git-update-index, git-write-tree,
# git-commit-tree, git-update-ref, git-pack-refs, git-gc, git-fsck, git-maintenance manuals, Git 3.0 breaking changes.
# Every output below comes from real runs with Git 2.43.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file

K = Kit()

K.lesson('refs', 'Refs and HEAD are small text files', f'''
<h3>The nicknames in the address book</h3>
<p>Hardly anybody knows their friends&rsquo; phone numbers by heart. In the phone it says &ldquo;Mum&rdquo;, and behind this name stands a number. If Mum gets a new number, you change the entry, and from then on you reach her under the same name at a different number. The name is stable, what lies behind it may change.</p>
<p>In the last chapter you saw that every object has a name with forty characters. Nobody wants to type these. So Git keeps an address book. An entry in it is called a ref, short for reference. <code>main</code> is such an entry. <code>v1.0</code> as well. Behind the name stands the id of a commit, and nothing else.</p>
<p>The entries are sorted into three drawers. In <code>refs/heads</code> lie your branches, in <code>refs/tags</code> the tags, and in <code>refs/remotes</code> the photos of the servers. If you write <code>main</code>, Git looks through the drawers and finds <code>refs/heads/main</code>.</p>
<p>One entry is of a special kind. HEAD normally contains no number but the name of another entry. It is as if under &ldquo;Favourite&rdquo; in the phone it said &ldquo;see Mum&rdquo;. If you call the favourite, the phone looks up Mum first and then her number. Such an entry is called a symbolic ref.</p>
{table(['File in .git', 'Holds', 'Changed by'], [
    ['<code>HEAD</code>', '<code>ref: refs/heads/main</code> (or an id when detached)', 'git switch, git checkout'],
    ['<code>refs/heads/main</code>', 'the id of the newest commit on main', 'commit, merge, reset, pull'],
    ['<code>refs/tags/v1.0</code>', 'a commit id or a tag object id', 'git tag'],
    ['<code>refs/remotes/origin/main</code>', 'the last fetched id of main on origin', 'fetch, pull, push'],
    ['<code>packed-refs</code>', 'many refs in one file, after git pack-refs or git gc', 'gc, pack-refs'],
    ['<code>logs/HEAD</code>, <code>logs/refs/...</code>', 'the reflog: every old value of each ref', 'every ref update']])}
<p>With this table many things from earlier chapters find their place. When you commit, the content of a single small file changes, <code>refs/heads/main</code>. When you switch, only HEAD changes. When you fetch, the files under <code>refs/remotes</code> change, and that is why your work remains untouched by it. In the last row you see where the reflog lives. It writes down every change of an entry, line by line.</p>
{sh('Look at the files', """cat .git/HEAD
git symbolic-ref HEAD
cat .git/packed-refs""", """ref: refs/heads/main
refs/heads/main
# pack-refs with: peeled fully-peeled sorted
6132f575896694519968125e6f41dce6232775ac refs/heads/main
3a2a89b76035cd6b23b6d47ca2ded45631cc8ff3 refs/tags/v1.0
^aa1cc961b5f90c399a85465ec3ca67ad215a0b47""", 'Real output after git gc. The ^ line is the commit the annotated tag points to.')}
<p>The first command shows the file HEAD as it is. The second asks Git for the same thing, and this is the better way, since it also works if Git stores the entries differently one day. The third shows the file <code>packed-refs</code>. When there are many entries, Git writes them into a common list instead of keeping thousands of tiny files. The line with the <code>^</code> belongs to the tag above it. There the tag object has one id, and the commit to which it points has another, and Git notes both so that it does not have to look it up each time.</p>
{note('Never edit ref files with a text editor. Use git update-ref, which writes safely, checks the old value if you ask and records the change in the reflog.', 'warn')}
{deep('reftable', '<p>Thousands of loose ref files are slow on some file systems and cannot be updated atomically as a group. The reftable format, added in Git 2.45 with git init --ref-format=reftable, stores all refs in a few sorted binary files. The plans for Git 3.0 make it the default. Commands do not change, which is one more reason to use git update-ref rather than touching files.</p>')}
<p>If you do not find a file <code>refs/heads/main</code> in your own repository, nothing is wrong. Then your entries are either in <code>packed-refs</code> or already in the newer format. The commands from this course work in all three cases, and this is the reason for asking commands rather than files.</p>
<h3>A second example: two branches with the same name</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Kasia in Olsztyn and Piet in Delft work on the same project. Kasia has a Linux computer, Piet a Mac. Kasia creates two branches, <code>Login</code> and <code>login</code>. The first is an old trial, and she has forgotten that it exists. For Linux these are two different names, and so there are two small files in the drawer.</p>
<p>Piet fetches the news. On his Mac the disk makes no difference between capital and small letters. The second entry overwrites the first, and from then on Git tells him at every fetch that the branch has moved, although nobody has done anything. Two times it jumps to and fro between the same two commits.</p>
<p>This looks like witchcraft as long as you imagine a branch as something large and mysterious. When you know that it is a file with a name, the explanation is two lines long. The two of them delete the old trial on the server, Piet clears up with <code>git fetch --prune</code>, and there is peace.</p>
<p>The newer storage format from the box above no longer has this problem, because it does not make files out of names. Until it is in use everywhere, the simplest rule helps: write branch names in small letters only.</p>
''', kw=['refs', 'refs/heads', 'refs/tags', 'refs/remotes', 'HEAD', 'symbolic ref', 'packed-refs', 'update-ref', 'reflog files', 'reftable'])

K.lesson('plumbing', 'add and commit done by hand', f'''
<h3>Behind the wall of the bathroom</h3>
<p>In the bathroom there is a basin with a tap. You turn it, and water comes. Behind the wall run pipes, valves and seals that you never see. A plumber knows them. Most people do not have to, but whoever has seen it once understands why the water sometimes gurgles.</p>
<p>Git calls its commands exactly like this. The friendly ones that you type every day are the porcelain, the basin. The small ones from which they are made are the plumbing, the pipes. Each pipe does a single thing. In this lesson you make a commit only out of pipes, without <code>git add</code> and without <code>git commit</code>. Afterwards there is nothing left about a commit that you do not know.</p>
{viz('plumbing')}
<p>Go through the seven steps in the animation with Step and watch which box fills. With the tick box you can have it shown what lies in each one. At first the text exists only in your folder. Then it is stored as a blob, then it is noted in the index, then a tree is made from the index, then a commit, and at the very end a name is put on it.</p>
{sh('Make a commit with plumbing only', """echo hello > hello.txt
git hash-object -w hello.txt
git update-index --add hello.txt
git ls-files --stage
git write-tree
echo "First commit" | git commit-tree aaa96ce
git update-ref refs/heads/main 0f2f6da
git log --oneline""", """ce013625030ba8dba906f756967f9e9ca394464a
100644 ce013625030ba8dba906f756967f9e9ca394464a 0	hello.txt
aaa96ced2d9a1c8e72c56b253a0e2fe78393feb7
0f2f6da1b1026e7464d4051044863d17b1aaf7e6
0f2f6da First commit""", 'Real output, with the same author and date as chapter 5.1, so the ids match')}
<p>Here is the same in the terminal. <code>hash-object -w</code> stores the content and gives its name, <code>ce013625…</code>, the old acquaintance from the last chapter. At this moment the content is in the store but nobody knows what the file is called.</p>
<p><code>update-index --add</code> enters it in the staging area, now with its file name. <code>ls-files --stage</code> shows the entry. These two together are what <code>git add</code> does.</p>
<p><code>write-tree</code> makes a tree out of the staging area and prints its name. <code>commit-tree</code> makes a commit out of it, with the message that comes from <code>echo</code>. It exists now, but no name leads to it. If you stopped here, <code>git log</code> would find nothing. Only the last line, <code>update-ref</code>, enters the id under <code>refs/heads/main</code>. After that the log shows the commit, as if it had always been there.</p>
{table(['Porcelain', 'Plumbing steps'], [
    ['<code>git add f</code>', 'hash-object -w f, then update-index --add f'],
    ['<code>git commit -m m</code>', 'write-tree, commit-tree &lt;tree&gt; -p HEAD -m m, update-ref refs/heads/&lt;branch&gt; &lt;new id&gt;'],
    ['<code>git branch b</code>', 'update-ref refs/heads/b HEAD'],
    ['<code>git switch b</code>', 'read-tree and checkout-index for the files, symbolic-ref HEAD refs/heads/b']])}
<p>Look at the order in the second row, because it contains a wise decision. The name is changed last. If the power goes out before that, a few objects lie around that nobody knows, and main still points to the old commit, which is complete. There is no moment at which main points to something half finished. That is why a Git repository survives a crash so well.</p>
{note('Plumbing output is stable and meant for scripts. Porcelain output such as git status can change between versions, so scripts should use plumbing or the --porcelain options.', 'exam')}
<p>If you ever write a script that reads the output of Git, this last note will save you trouble. The friendly messages are for people and may be phrased differently in the next version. For scripts there are forms that are guaranteed to stay as they are, for example <code>git status --porcelain</code>. The name is a little unfortunate here, for it means: in a form that other people&rsquo;s porcelain can build on.</p>
<h3>A second example: the message that came too late</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Luka in Zadar has written a small program that shows on a screen in the office whether everything has been committed. It calls <code>git status</code> and looks for the sentence &ldquo;nothing to commit, working tree clean&rdquo;. For two years it works.</p>
<p>Then a new colleague joins whose computer is set to Croatian. Git answers in Croatian there, the sentence does not occur, and the screen shows red all day although everything is in order. On another computer the sentence changes by one word after an update.</p>
<p>Luka changes a single line. The program now calls <code>git status --porcelain</code> and checks whether the output is empty. If nothing comes, everything is committed. This form is the same in every language and in every version. He had not done anything unusual before. He had read the display on the basin when he should have looked at the pipe.</p>
<h3>What happens when two people commit at once</h3>
<p>Two programs can work in the same repository at the same moment, for example you in the terminal and your editor in the background. Both want to change the entry main. To make sure that they do not get in each other&rsquo;s way, Git first creates a small file with the ending <code>.lock</code>. Whoever has it may write. The other one has to wait or gives up with a message.</p>
<p>If a program is killed at exactly this moment, the lock file is left behind. The next command then reports that a file such as <code>index.lock</code> exists and that another Git process seems to be running. First look whether that is true, for example whether your editor is still busy. If really nothing is running any more, you may delete this one file. It contains nothing of your work. It is only the sign &ldquo;occupied&rdquo; on a door behind which nobody is standing any longer.</p>
''', kw=['porcelain', 'plumbing', 'update-index', 'write-tree', 'commit-tree', 'update-ref', 'ls-files --stage', 'index file', 'stage number', 'read-tree'])

K.lesson('packs', 'Packfiles, deltas and garbage collection', f'''
<h3>The duvets in the cupboard</h3>
<p>A duvet takes up half a cupboard. In a vacuum bag, from which the air has been sucked out, it is as flat as a book. For daily use that would be a nuisance, because you would have to unpack it every evening. For the summer it is just right.</p>
<p>Git does the same. If something new comes in, it stores it quickly as a single small file. This is called a loose object. After a few weeks there are thousands of them. Then Git clears up and puts them all together into one single packfile.</p>
<p>It does not only save the gaps in between. If you change one line in a text of three thousand lines, there are two blobs that are nearly equal. In the pack one of them is stored completely, and of the other only the instructions how to make it out of the first: take the first 1,200 lines, then this new one, then the rest. Such an instruction is called a delta.</p>
<p>This does not contradict the snapshots from chapter 1.1. Git still thinks in complete pictures, and when you ask for an old state, you get it complete. Only for storing does it save space, in the cellar, where you do not see it.</p>
{sh('Before and after git gc', """git count-objects -v
git gc
git count-objects -v
ls .git/objects/pack""", """count: 16
size: 64
count: 0
size: 0
in-pack: 16
packs: 1
pack-e477b897487a7cae224bc4db7d3d282d6086dc65.idx
pack-e477b897487a7cae224bc4db7d3d282d6086dc65.pack
pack-e477b897487a7cae224bc4db7d3d282d6086dc65.rev""", 'Real output, shortened: 16 loose objects became one pack')}
<p>Before the clearing up there are 16 loose objects with a size of 64 kilobytes. Afterwards zero, and all 16 are in one pack. In the folder lie three files that belong together. The one with the ending <code>pack</code> contains the objects. The one with <code>idx</code> is the index, with which Git finds an object without searching through everything. The one with <code>rev</code> helps to look up in the other direction.</p>
{fxs(
    fx('Pack and clean', '<code>git gc</code>', 'Packs loose objects and refs, and removes unreachable objects older than the grace period (two weeks by default, gc.pruneExpire).', key=True),
    fx('Check the database', '<code>git fsck</code>', 'Verifies every object and reports dangling objects that nothing points to.', key=True),
    fx('Count', '<code>git count-objects -vH</code>', 'Loose and packed objects and their sizes.'),
    fx('Background upkeep', '<code>git maintenance start</code>', 'Schedules prefetch, commit-graph and repacking in the background for big repositories.'))}
<p>You will rarely type these commands. Git tidies up by itself when enough has accumulated, and sometimes you then see a line saying that it is optimising the repository in the background. <code>git fsck</code> is worth knowing if a disk has had errors. It calculates the fingerprint for each object anew and reports everything that does not fit.</p>
<h3>Why the clearing up can wait</h3>
<p>You might ask why Git does not put everything into packs from the beginning. The answer is the same as with the duvet. Making a good pack takes time. Git has to find out which objects are similar to each other, try out what can be written as a difference, and compress the whole thing. A commit, on the other hand, should be finished in the blink of an eye. So the work is divided. When you are waiting, Git writes quickly and wastes some space. When nobody is waiting, it tidies up thoroughly.</p>
<p>You will find this division in many programs. A shop assistant puts the takings into the drawer during the day and counts them in the evening. A database writes a change into a log first and sorts it in later. Fast first and tidy afterwards is a sensible rule wherever somebody is standing at the counter.</p>
<h3>What nobody needs any longer</h3>
{sh('A dangling object and its fate', """echo bye > b.txt
git hash-object -w b.txt
git fsck
git gc --prune=now
git fsck""", """b023018cabc396e7692c70bbf5784a93d3f738ab
dangling blob b023018cabc396e7692c70bbf5784a93d3f738ab""", 'Real output: after gc --prune=now the blob is gone and fsck is silent')}
<p>In this example a content is stored to which nothing points, neither a tree nor the staging area. <code>git fsck</code> calls it a dangling blob, one that hangs in the air. Such objects arise all the time in everyday life, for example when you add a file and then change it once more before the commit.</p>
<p>Git does not throw them away at once. It waits two weeks, for it could be that another command is just about to use them. With <code>--prune=now</code> you skip this waiting time.</p>
{note('Commits you can still see in the reflog are reachable from it, so gc keeps them until the reflog entry expires (90 days by default, 30 for entries that are not reachable from the branch). That is the safety net from chapter 3.1. --prune=now on a repository you care about removes that net for loose objects nothing points to.', 'warn')}
<p>So there are three safety nets one above the other. As long as a name points to it, a commit stays for ever. If the name is gone, the reflog holds it for some weeks more. And when that has run out as well, it is granted a period of grace. That is why it is so hard to really lose something that has been committed.</p>
''', kw=['loose object', 'packfile', 'delta', 'git gc', 'gc.pruneExpire', 'git fsck', 'dangling', 'count-objects', 'git maintenance', 'idx', 'repack'])

K.lesson('layout', 'The whole .git folder', f'''
<h3>A tour through the engine room</h3>
<p>On a ship passengers rarely get to see the engine room. If there is a guided tour, they come out again reassured. There are fewer machines than they thought, and each one has a clear task. You now know every device in the folder <code>.git</code>, so here is the complete list.</p>
{table(['Path', 'What it is'], [
    ['<code>HEAD</code>', 'the current branch'], ['<code>config</code>', 'local settings, remotes, branch upstreams'],
    ['<code>index</code>', 'the staging area'], ['<code>objects/</code>', 'loose objects in xx/ folders, packs in pack/'],
    ['<code>refs/</code>, <code>packed-refs</code>', 'branches, tags, remote-tracking branches, stash'],
    ['<code>logs/</code>', 'reflogs'], ['<code>hooks/</code>', 'sample and real hook scripts'],
    ['<code>info/exclude</code>', 'personal ignore rules'], ['<code>MERGE_HEAD</code>, <code>ORIG_HEAD</code>, <code>FETCH_HEAD</code>', 'temporary refs during a merge, after a reset or rebase, and after a fetch']])}
<p>Go through it and say to yourself what each entry is for. HEAD says where you are standing. <code>config</code> is the room rule from chapter 1.1. <code>index</code> is the open box from chapter 1.2. In <code>objects</code> lie all contents, trees and commits. In <code>refs</code> lie the names. In <code>logs</code> is the till roll from chapter 3.1. In <code>hooks</code> stand the columns from chapter 4.3. The entries in the last row appear only for a while. If you see <code>MERGE_HEAD</code>, a merge has been begun and not yet finished, and this is precisely how <code>git status</code> knows it.</p>
<p>You are allowed to look at everything there. You should not change anything by hand, except <code>config</code>, and there too the command <code>git config</code> is safer.</p>
{scene('CI clones and the .git folder', '<p>CI runners clone the repository for every job. With actions/checkout the default is fetch-depth: 1, a shallow clone of one commit, which is fast but has no history. A job that runs git describe, counts commits for a version number, or diffs against main then fails with a confusing error. The fix is fetch-depth: 0 for the full history, or fetching just the refs you need. GitLab sets the clone depth with the GIT_DEPTH variable for the same reason.</p>')}
<p>This is a frequent puzzle in the next steps of this course. A test machine reports that a tag cannot be found, although everyone can see it. The machine has not received a complete copy but only the last page. Think of this lesson when you meet it.</p>
<h3>A second example: the folder of four gigabytes</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A folk dance group in Zakopane has its website in Git. The folder with the pages is 90 megabytes in size, but <code>.git</code> is 4 gigabytes. Halina, who has taken over the site, is afraid that something is broken.</p>
<p>She types <code>git count-objects -vH</code>. Loose objects: hardly any. In packs: 4.1 gigabytes. So it is not disorder, because the clearing up has already been done. The contents really are there. She lets Git list the largest objects and finds eleven versions of a film from the anniversary, each with about 350 megabytes. Somebody had cut the film anew again and again and committed it each time. In the present state of the project there is only one, and even this has not been linked for years.</p>
<p>Why did the deltas not help? Films are already compressed. Even if only the first second is changed, the file looks completely different inside, and there is nothing that Git could take over from the previous version. With texts eleven versions would hardly have taken up more space than one.</p>
<p>She deletes nothing at first. She talks with the three others who have copies, and in the end they decide to begin a new repository with the present state and to put the old one on a disk in the cupboard. For the next film there is Git LFS, which you know from chapter 3.2.</p>
{ladder(
    '<p>Branches and HEAD are tiny files with ids or names in them. The index is the list for the next commit. Git packs many objects into one file to save space and throws away what nothing points to.</p>',
    '<p>Refs live in refs/ or packed-refs, HEAD is a symbolic ref. Porcelain is built on plumbing: hash-object, update-index, write-tree, commit-tree, update-ref. gc packs, fsck checks, unreachable objects are pruned after the grace period.</p>',
    '<p>Packs hold objects as zlib data or deltas against a base, with an .idx for lookup and a .rev for reverse lookup. Delta choice uses heuristics on type, name and size, not history order, so a delta can point backward in time.</p>',
    '<p>Large hosts add commit-graph files, multi-pack indexes, bitmaps and reftable to answer reachability questions quickly. Research on Git storage studies delta selection and how partial clone and protocol version 2 reduce what a client downloads.</p>')}
<h3>A wrong belief: git gc deletes my old versions</h3>
<p>The word garbage collection frightens some people. They fear that Git could take an old version for rubbish. Rubbish is only what can no longer be reached from any name, neither from a branch nor from a tag nor from the reflog. A commit from ten years ago that belongs to main can be reached, and therefore it stays, however long nobody has looked at it. Age is not a criterion. Whether somebody still holds on to it is.</p>
<h3>What you should take with you</h3>
<ul><li>Branches, tags and HEAD are entries in an address book. Behind each stands an id or another name.</li><li>A commit is made in small steps: store the content, note it in the index, make the tree, make the commit, move the name.</li><li>The name is moved last, and so a repository never points to something half finished.</li><li>Git first stores loose objects and later puts them into packs, in which similar contents share space.</li><li>What can be reached from a name is never deleted.</li></ul>
<p>Something for today: make a commit only with plumbing, in an empty folder, with the lines from the second lesson. Take the ids that appear on your screen, and not those from the page. Then type <code>git log</code>. The moment at which your handmade commit appears there is the best conclusion for this step.</p>
''', kw=['.git folder', 'config', 'MERGE_HEAD', 'ORIG_HEAD', 'FETCH_HEAD', 'fetch-depth', 'GIT_DEPTH', 'commit-graph', 'bitmap'])

K.quiz('e', 'What does the file .git/HEAD usually contain?', ['A commit id', 'ref: refs/heads/main', 'The whole history', 'The remote URL'], 1, 'A pointer to a branch.', 'It holds an id only when HEAD is detached.')
K.quiz('e', 'Where do branches live as refs?', ['refs/tags', 'refs/heads', 'objects/', 'hooks/'], 1, 'Heads.', 'Tags in refs/tags, fetched branches in refs/remotes.')
K.quiz('e', 'What does git gc mainly do?', ['Deletes branches', 'Packs loose objects and removes unreachable old ones', 'Pushes to the server', 'Fixes conflicts'], 1, 'Garbage collect.', 'It also packs refs.')
K.quiz('m', 'Which plumbing command turns the index into a tree object?', ['git commit-tree', 'git write-tree', 'git update-index', 'git read-tree'], 1, 'Write the tree.', 'commit-tree then wraps the tree in a commit.')
K.quiz('m', 'In git ls-files --stage, what does stage 2 mean during a conflict?', ['The base version', 'Our version', 'Their version', 'Resolved'], 1, '1 base, 2 ours, 3 theirs.', 'Stage 0 is a normal entry.')
K.quiz('m', 'What is a dangling object?', ['A corrupt object', 'An object that no ref, reflog or other object points to', 'A big file', 'A submodule'], 1, 'Unreachable.', 'git fsck lists them, gc removes them after the grace period.')
K.quiz('m', 'Why should scripts use plumbing instead of parsing git status?', ['Plumbing is faster', 'Plumbing output is stable, porcelain output may change', 'Porcelain needs admin rights', 'No reason'], 1, 'Contracts.', 'Or use --porcelain options made for scripts.')
K.quiz('h', 'A CI job runs git describe and fails with no names found. The checkout used fetch-depth 1. Why?', ['Tags are broken', 'The shallow clone has no tags and no history to describe from', 'gc removed them', 'The runner is offline'], 1, 'Shallow.', 'Use fetch-depth: 0 or fetch tags.')
K.quiz('h', 'In a packfile, what is a delta?', ['A compressed tar', 'Instructions to rebuild an object from a base object plus new bytes', 'A signature', 'A ref'], 1, 'Copy and insert.', 'Similar objects store only differences.')
K.quiz('x', 'What do the plans for Git 3.0 say about refs?', ['Refs are removed', 'reftable becomes the default ref storage', 'HEAD is renamed', 'Tags become branches'], 1, 'New format.', 'Added in Git 2.45 as an option.')

K.calc('e', 'git count-objects shows count: 16 before gc and in-pack: 16 after. How many loose objects remain after gc?', '0', 'All packed.',
       ['gc moved every reachable object into the pack.', 'Loose count drops to zero.', eq('count: 0')], check=0)
K.calc('e', 'Plumbing for one commit: hash-object, update-index, write-tree, commit-tree, update-ref. How many commands?', '5', 'Count them.',
       ['hash-object and update-index do the add.', 'write-tree and commit-tree make the objects.', eq('update-ref moves the branch: 5 commands')], check=5)
K.calc('m', 'A merge conflict on one file. How many index entries does that path have?', '3', 'Stages 1 to 3.',
       ['Stage 1: base.', 'Stage 2: ours.', eq('Stage 3: theirs, so 3 entries')], check=3)
K.calc('m', 'A file of 30 bytes gets 40 bytes appended. Roughly how many bytes does the delta store, counting 2 bytes for the copy instruction?', '42', 'Copy plus new text.',
       ['Copy the first 30 bytes from the base: 2 bytes of instruction.', 'Insert the 40 new bytes.', eq('2 + 40 = 42 bytes, instead of 70')], check=42)
K.calc('h', 'A file of 70 bytes stored as a 42 byte delta. What percent of the full size is saved? Round to a whole number.', '40', '(70 minus 42) over 70.',
       ['Saved bytes: 70 - 42 = 28.', '28 / 70 = 0.4.', eq('40 percent')], check=40)
K.calc('h', 'An unreachable commit was made today. gc.pruneExpire is the default two weeks and the reflog still lists it. With no option, on which day from now does gc first delete it? Use reflog expiry of 30 days for unreachable entries.', '30', 'Both nets must expire.',
       ['The reflog keeps unreachable entries 30 days.', 'After that the object is unreachable and must also be older than 2 weeks, which it is.', eq('first removable on day 30')], check=30)

K.must('Refs', 'Names for ids: refs/heads (branches), refs/tags, refs/remotes, packed-refs. HEAD is a symbolic ref to a branch. Change refs with update-ref, never by hand. reftable comes in Git 2.45 and is planned as default in 3.0.')
K.must('Plumbing behind add and commit', 'hash-object -w, update-index --add, write-tree, commit-tree, update-ref. Porcelain is for people, plumbing is stable for scripts.')
K.must('Index stages', '0 normal, 1 base, 2 ours, 3 theirs during a conflict. git ls-files --stage shows them.')
K.must('Packs and gc', 'Loose objects are packed by gc, similar objects stored as deltas. gc prunes unreachable objects after two weeks, reflog entries keep commits alive for 30 or 90 days. fsck checks and lists dangling objects.')
K.must('CI clones', 'actions/checkout fetches one commit by default (fetch-depth: 1). Use fetch-depth: 0 when a job needs tags or history. GitLab uses GIT_DEPTH.')

T = K.topic(
    slug='refs-packs', topic='refs-packs', step=(5, 'Git internals', 'git-internals', 'Open the .git folder: the four object types, how ids are computed, refs, the index, packfiles and garbage collection, and the plumbing commands that porcelain is built on.', 'Advanced'),
    title='Refs, the index, plumbing and packfiles', short='Refs and packs', badge='5.2', minutes=50, added='2026-11-02',
    lead='Branches and HEAD are tiny text files, the index is a list for the next commit, and packfiles keep the database small. Make a commit with plumbing commands only and watch git gc clean up.',
    desc='refs/heads, refs/tags, refs/remotes, HEAD as a symbolic ref, packed-refs and reftable, porcelain and plumbing, hash-object, update-index, write-tree, commit-tree and update-ref, index stages, loose objects, packfiles and deltas, git gc and prune expiry, fsck and dangling objects, the .git folder layout and shallow clones in CI.',
    summary='Refs and HEAD, plumbing behind add and commit, index stages, packfiles, deltas, gc and fsck.',
    keywords=['refs', 'symbolic ref', 'packed-refs', 'plumbing', 'write-tree', 'commit-tree', 'packfile', 'git gc'],
    recap='<p>Refs name commits, the index lists the next tree, plumbing builds every commit, and gc packs and prunes the object database.</p>')
