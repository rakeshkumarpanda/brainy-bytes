# Chapter 5.1: the object database. blob, tree, commit and annotated tag objects, the header plus content hash,
# zlib storage in .git/objects, git hash-object and cat-file, tree entry modes, the Merkle structure, SHA-1, the 2017
# SHAttered collision, SHA-1DC, and the SHA-256 object format. Sources: Pro Git 10.2, git-hash-object, git-cat-file,
# gitformat-signature, hash-function-transition docs, shattered.io, Git 3.0 breaking changes (Documentation/
# BreakingChanges.adoc). Every id and every output below was produced by real runs with Git 2.43.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file

K = Kit()

K.lesson('kinds', 'Four kinds of objects', f'''
<h3>The cloakroom with the fingerprints</h3>
<p>Imagine a warehouse with a strange rule. Nobody writes names on the things that are handed in. Instead a machine looks at each thing and prints out a number that follows from the thing itself. The same thing always gives the same number, whoever hands it in and whenever. On the shelf stand only things and numbers.</p>
<p>This has a pleasant consequence. If somebody hands in a thing that is already there, the machine prints out a number that has long been taken, and the attendant says: we have that already. Nothing is stored twice.</p>
<p>This is how Git works inside. Below all the commands you have learned so far lies a simple store. What is in it is called an object, and each object has a name that is calculated from its content. There are only four kinds, and with these four Git builds everything.</p>
{table(['Object', 'Holds', 'Points to'], [
    ['<b>blob</b>', 'the bytes of one file, with no name and no permissions', 'nothing'],
    ['<b>tree</b>', 'one folder: a list of names, each with a mode and an object id', 'blobs and other trees'],
    ['<b>commit</b>', 'one tree id, parent ids, author, committer, dates and the message', 'one tree and zero or more parent commits'],
    ['<b>tag</b> (annotated)', 'object id, type, tag name, tagger, date and message', 'usually a commit']])}
<p>Let us take a small project with one folder and two files. A blob is the content of a file, nothing but the content. A tree is a folder, that is, a list in which it says: under the name <code>README.md</code> you find the blob with this number. A commit is a slip of paper that says: the project looked like this tree, the commit before it was that one, it was made by this person at this time, and this is why. The fourth, the tag, is a seal on a commit.</p>
<p>It is astonishing at first that the name of a file does not lie with the file but in the folder. Think of a block of flats. The name of a tenant stands on the letterbox at the entrance and not on the person. If somebody renames the letterbox, the person behind it stays the same.</p>
{viz('objgraph')}
<p>In the animation you can count along. With the slider you choose the number of commits, and with the tick box you decide whether the second one changes <code>README.md</code>. At the start there are two commits and, as the notepad says, seven different objects. Let us count them: two commits, two trees, two versions of the README, and one <code>app.py</code>. The last one exists only once, although both commits contain it. Both trees point to the same blob, <code>b80e3222ab26</code>.</p>
<p>Now remove the tick. The second commit has changed nothing. Look at the numbers of the trees: they are the same. The same content gives the same name, and so there is nothing new to store except the commit itself. This is the answer to the worry from chapter 1.1 that snapshots need a lot of space.</p>
{sh('Look inside a commit with plumbing', """git cat-file -p HEAD
git cat-file -p HEAD^{tree}""", """tree aaa96ced2d9a1c8e72c56b253a0e2fe78393feb7
author Asha Rao <asha@example.com> 1793593800 +0530
committer Asha Rao <asha@example.com> 1793593800 +0530

First commit
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	hello.txt""", 'Real output')}
<p>With <code>git cat-file -p</code> you can look at any object. The p stands for pretty, in a readable form. The first command shows a commit, and there is nothing in it that you do not know: the tree, the author, the message. This was the first commit, so the line <code>parent</code> is missing. The long number after the email address is the time in seconds since the first of January 1970. The second command shows the tree that belongs to it, with one single file.</p>
{table(['Mode in a tree', 'Means'], [
    ['<code>100644</code>', 'normal file'], ['<code>100755</code>', 'executable file'], ['<code>120000</code>', 'symbolic link'],
    ['<code>040000</code>', 'a subfolder (another tree)'], ['<code>160000</code>', 'a submodule commit (gitlink)']])}
<p>The numbers in the first column of a tree say what kind of entry it is. You have already seen <code>100644</code> in your very first commit. There you had to take it on trust. Now you know where it is stored.</p>
{note('A blob has no file name. The name lives in the tree. That is why renaming a file creates a new tree but reuses the same blob, and why Git detects renames by comparing contents.', 'tip')}
<h3>A second example: the renamed folder</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ferenc in Debrecen keeps the scanned minutes of his allotment association in Git, four hundred files, 300 megabytes. For the new year he would like to rename the folder <code>minutes</code> to <code>archive</code>. A friend warns him: &ldquo;Then everything is stored again, and your repository doubles in size.&rdquo;</p>
<p>Ferenc tries it on a copy. He types <code>git mv minutes archive</code>, commits and measures the size of the <code>.git</code> folder before and after. It has grown by a few hundred bytes.</p>
<p>With the four kinds this can be explained in two sentences. The contents of the four hundred files have not changed, so all four hundred blobs exist already. The list of the folder has not changed either, since the same names stand in it, so even this tree exists. What is new is only the topmost tree, in which it now says <code>archive</code> instead of <code>minutes</code>, and the commit. Two new objects for four hundred renamed files.</p>
<p>His friend was thinking of a system that stores files under their path. Git stores contents under their fingerprint. The two sound similar, but for questions about space and speed they give opposite answers.</p>
''', kw=['git objects', 'blob', 'tree', 'commit object', 'tag object', 'cat-file', 'file mode', '100644', '100755', '160000', 'gitlink'])

K.lesson('hash', 'How an object gets its name', f'''
<h3>How a content gets a name</h3>
<p>A kitchen scale shows a number for every thing you put on it. The number follows from the thing. Two apples can weigh the same by chance, though. So for a name the weight is not good enough. What is needed is a number for which such a coincidence practically never happens, and which becomes completely different as soon as the slightest thing changes.</p>
<p>Such a calculation is called a hash function. Any amount of data goes in, a single letter or a whole film. Out comes a row of characters that always has the same length. With Git these are forty characters from 0 to 9 and a to f. The way back does not exist. From the row of characters nobody can calculate the content.</p>
<p>Before Git calculates, it puts a short label in front of the content: the kind of object, a space, the size and a zero byte as a separator. This label makes sure that a file and a commit with accidentally the same text never get the same name.</p>
{viz('hashobj')}
<p>In the animation the content is <code>hello</code> with a line break, and the result begins with <code>ce013625</code>. Now do three small things. Delete the line break. A single invisible character is gone, and nothing about the name reminds you of the old one. Put it back, and the old name is there again, precisely the same. Then switch the second list to SHA-256. The principle is the same, only the name has 64 characters.</p>
{sh('The same id three ways', """echo hello > hello.txt
git hash-object hello.txt
printf 'blob 6\\0hello\\n' | sha1sum
git add hello.txt && find .git/objects -type f""", """ce013625030ba8dba906f756967f9e9ca394464a
ce013625030ba8dba906f756967f9e9ca394464a  -
.git/objects/ce/013625030ba8dba906f756967f9e9ca394464a""", 'Real output: every computer in the world gets this id for hello')}
<p>Here the same name is calculated in three ways, and this takes away the last bit of magic. The first line asks Git. The second line does without Git altogether. It writes the label and the content by hand and gives both to the ordinary program <code>sha1sum</code>. The same number comes out. The third stores the file, and in the folder <code>.git/objects</code> there is now a file with exactly this name. The first two characters became a folder, so that no folder contains too many files.</p>
<p>If you type this on your computer, you get the same number. That is worth stopping for. Somebody in Peru and somebody in Japan, who know nothing of each other, get the same name for the same content. That is why two repositories can exchange objects without agreeing on anything beforehand.</p>
{fxs(
    fx('Hash without storing', '<code>git hash-object &lt;file&gt;</code>', 'Add -w to also write the object into .git/objects.', key=True),
    fx('Read any object', '<code>git cat-file -t &lt;id&gt;</code>, <code>-s</code>, <code>-p</code>', '-t prints the type, -s the size, -p the content in readable form.', key=True),
    fx('Where it is stored', '<code>.git/objects/ce/013625...</code>', 'First 2 hex digits are the folder, the other 38 the file name. The file is zlib compressed.'),
    fx('Short ids', '<code>git rev-parse --short HEAD</code>', 'Any unique prefix works, usually 7 or more digits.'))}
{note('The id depends only on the content, never on the file name, date or computer. Ten copies of the same file in a repository are stored once.', 'exam')}
<h3>A second example: the photo that was already there</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tomáš looks after the website of a zoo near Ostrava. A colleague gives him a USB stick with two hundred photos of the new elephant house. &ldquo;Some of them are perhaps already on the page&rdquo;, she says. The files on the stick are called <code>IMG_4711.jpg</code> and so on. On the website they have proper names such as <code>elephant-pool.jpg</code>. Comparing two hundred pictures by eye would take the whole morning.</p>
<p>Tomáš has understood that a name follows from the content. So he lets Git calculate the fingerprint for each file on the stick with <code>git hash-object</code>. Then he asks for the list of all blobs in the project with <code>git ls-files -s</code>, in which the fingerprint and the file name stand next to each other. Thirty eight fingerprints appear in both lists. These photos are already there, whatever they are called.</p>
<p>One photo surprises him. It looks exactly like one on the page but has a different fingerprint. When he looks closely, he finds that the one on the page had been made a little brighter. For the eye it is the same picture, for the calculation it is a different content. A fingerprint knows no &ldquo;nearly the same&rdquo;. That is a strength when you want to know whether something is unchanged, and a weakness when you are looking for something similar.</p>
<h3>What Git leaves out and why</h3>
<p>A blob contains only the content, as you have seen. The date at which you last saved the file is not in it, nor who the owner is. This is no accident. If the time were part of it, the same file would have a different fingerprint with everyone, and storing it once would no longer work.</p>
<p>It has a consequence that puzzles some people. After a fresh clone all files bear the time of the cloning, not that of their last change. If you want to know when a file was really changed, do not ask the file system but the history: <code>git log -1 -- file</code>.</p>
''', kw=['hash-object', 'object id', 'SHA-1', 'header', 'zlib', '.git/objects', 'content addressable', 'short id', 'rev-parse', 'deduplication'])

K.lesson('merkle', 'Why history cannot be changed quietly', f'''
<h3>The chain of sealed envelopes</h3>
<p>A village chronicle is kept in a peculiar way. Every year the chronicler writes a page, puts it into an envelope and seals it. On the next page he first of all copies the pattern of last year&rsquo;s seal, and only then does he begin with the new events. So the page of 2026 contains the seal of 2025, and in 2025 stands that of 2024.</p>
<p>Now somebody would like to change something in the page of 1998. For that he has to open the envelope and seal it again, and the new seal looks different. But the old one is copied on the page of 1999. So he has to rewrite 1999 too, which changes its seal, and with it 2000, and so on up to today. And if the teacher has written down this year&rsquo;s seal in her diary, everything was in vain.</p>
<p>Exactly so are the commits connected. Every commit contains the name of its predecessor and the name of its tree. The tree contains the names of the files. Every name follows from the content. So the name of the newest commit depends on everything that came before it.</p>
{steps('One byte changes everything above it', [
    'You change hello.txt from "hello" to "hallo". The blob id changes.',
    'The tree lists that blob, so the tree content changes and the tree id changes.',
    'The commit lists that tree, so the commit id changes.',
    'Every later commit lists its parent id, so every later commit id changes too.',
    'Anyone comparing the newest commit id with their own copy sees at once that history was changed. This is why rebase and amend always create new ids.'])}
<p>Now the golden rule from chapter 2.3 can be explained completely. Why does a commit get a new id during a rebase, even though not a single line in it has changed? Because the predecessor is a different one, and the name of the predecessor stands in the commit. And why do all the following ones change too? Because of the envelopes. Git could not do it differently, even if it wanted to.</p>
<p>There is a practical use as well. If you and a colleague have the same id for main, you do not have to compare a single file. Forty characters prove that everything is the same, the whole history included.</p>
{scene('SHAttered, 2017', '<p>In February 2017 researchers from CWI Amsterdam and Google published two different PDF files with the same SHA-1 hash, the first practical SHA-1 collision. Git reacted the same year: since Git 2.13 it uses a hardened SHA-1 implementation (SHA-1DC) that detects the known collision attack and refuses such objects. Git 2.29 added an experimental SHA-256 object format, and the plans for Git 3.0 make SHA-256 the default for new repositories.</p>')}
<p>The story in the box concerns the hash function itself. The whole safety rests on nobody being able to find two different contents with the same name. In 2017 this was managed for SHA-1, with enormous effort and with specially prepared files. Git recognises such prepared files and refuses them. But since the function has been weakened, the project is moving step by step to the longer one, SHA-256.</p>
{sh('A SHA-256 repository', """git init --object-format=sha256 demo
cd demo && echo hello > hello.txt
git hash-object hello.txt""", """2cf8d83d9ee29543b34a87727421fdecb7e3f3a183d337639025de576db9ebb4""", 'Real output: 64 hex digits')}
{note('SHA-1 and SHA-256 repositories cannot simply push to each other yet, and some hosting services do not accept SHA-256 repositories. Check your server before you switch.', 'warn')}
<p>For you this means: do not change anything at the moment, unless you have a particular reason. A new repository with SHA-256 is quickly created, and just as quickly you will find that the place to which you want to push it does not accept it. When Git 3.0 makes it the default for new repositories, the services will have adapted.</p>
''', kw=['Merkle tree', 'integrity', 'tamper evident', 'SHAttered', 'collision', 'SHA-1DC', 'SHA-256', 'object-format', 'Git 3.0'])

K.lesson('tagobj', 'Annotated tags as objects, and the full picture', f'''
<h3>The certificate and the sticky note</h3>
<p>There are two ways of remembering a page in a book. You can stick a coloured note on it. Or you can write a certificate: &ldquo;I, Anna Berger, confirm on the third of May that this page is the final version&rdquo;, with a signature and a seal. The note is enough for yourself. The certificate can be shown to others.</p>
<p>You know the two kinds of tags from chapter 3.2. Now you can see what the difference consists of inside. A lightweight tag is only a name that points directly to a commit. An annotated tag is an object of its own, the fourth kind.</p>
{sh('An annotated tag is its own object', """git tag -a v1.0 -m "Release 1.0"
git cat-file -t v1.0
git cat-file -p v1.0""", """tag
object aa1cc961b5f90c399a85465ec3ca67ad215a0b47
type commit
tag v1.0
tagger Asha Rao <asha@example.com> 1793593800 +0530

Release 1.0""", 'Real output')}
<p><code>git cat-file -t</code> asks for the kind, and the answer is <code>tag</code>. If the tag were lightweight, it would say <code>commit</code> here, because Git would go straight through to the commit. The third command shows the content. In the first line stands which object is meant, then its kind, the name, the person, the time and the message. It looks almost like a commit, and it is stored in the same way, under a name that follows from its content.</p>
<h3>The complete picture</h3>
<p>With this you know everything there is. The names you see every day, <code>main</code>, <code>v1.0</code>, <code>HEAD</code>, point to objects. A tag object points to a commit. A commit points to its tree and to its predecessors. A tree points to further trees and to blobs. A blob points to nothing. All arrows go in one direction, from the new to the old and from the large to the small.</p>
<p>Every command from the previous eleven chapters can be described in this picture. A commit adds a few objects and moves a name. A branch adds a name. A merge makes a commit with two arrows. A reset moves a name. A rebase makes new commits and moves a name. Nothing is ever changed that already exists.</p>
{ladder(
    '<p>Git keeps every version of every file as an object, named by a fingerprint of its content. Folders are lists of names and fingerprints, and a commit is a note that points at a folder and at the commit before it.</p>',
    '<p>Four object types: blob, tree, commit, tag. Ids are SHA-1 of the type, the size, a zero byte and the content. Objects are zlib compressed in .git/objects/xx/ and are immutable. Identical content is stored once.</p>',
    '<p>The commit graph is a Merkle DAG, so one id authenticates the whole history below it. A signature on a commit or tag signs exactly that content, so it covers every file through the tree id.</p>',
    '<p>The hash function transition keeps a translation table between SHA-1 and SHA-256 ids so that repositories can interoperate during the change. Research on version control as content addressed storage influenced systems such as IPFS and Nix.</p>')}
<h3>A second example: did anybody touch it</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An engineering office in Maribor calculated the roof of a sports hall in 2023. In 2026 there is a dispute. The builder claims that the office has changed the calculation afterwards. The files lie in Git, and the office could of course say that it had changed nothing. But anyone could say that.</p>
<p>Nataša Kovač remembers that a list was sent along with the drawings in 2023. On it stands, very small at the bottom, &ldquo;State of calculation: 7f3c0a91…&rdquo;, with all forty characters. The office had always printed the id of the commit on its documents, without giving it much thought.</p>
<p>She fetches this commit, and the expert calculates the name anew from the files. It is right to the last character. So the files are the same as on the day of printing, for with the slightest change another name would come out, and the old one had been lying in the builder&rsquo;s own folder for three years. The office could not have falsified that afterwards.</p>
<p>What convinced here was not the program. It was that the fingerprint had been handed over to somebody else in good time. A chain of envelopes helps only if somebody outside knows the last seal.</p>
<h3>A wrong belief: the id is a running number</h3>
<p>Many people take the ids for random numbers or for a kind of counter. From this comes the idea that one could &ldquo;move&rdquo; a commit and keep its number, or that Git had a list somewhere in which numbers are assigned. There is no such list, and nobody assigns anything. The id is a property of the content, like the weight of a stone. If you want the same id, you need the same content, including time, author and predecessor. If something differs, then it is a different commit. That is all there is to the secret.</p>
<h3>What you should take with you</h3>
<ul><li>Git knows four kinds of objects: blob, tree, commit and tag.</li><li>The name of an object is the fingerprint of its content. The same content is stored only once.</li><li>File names stand in the tree, not in the blob, and so renaming costs next to nothing.</li><li>Every commit contains the name of its predecessor. So the newest id vouches for the whole history.</li><li>Objects are never changed. New ones come along, and names are moved.</li></ul>
<p>Something for today: in a trial repository type <code>git cat-file -p HEAD</code>, copy the id of the tree and look at this too, then take the id of a file from it and look at that. With three commands you have climbed down from the commit to the text. If you want to be sure that there is no magic in it, calculate the id of a small file yourself with <code>sha1sum</code>, as in the second lesson.</p>
''', kw=['annotated tag object', 'lightweight tag', 'tagger', 'immutable objects', 'Merkle DAG'])

K.quiz('e', 'Which object stores the content of a file?', ['tree', 'blob', 'commit', 'tag'], 1, 'Binary large object.', 'A blob has only bytes, no name.')
K.quiz('e', 'Where is the file name stored?', ['In the blob', 'In the tree that lists the blob', 'In the commit message', 'In .gitignore'], 1, 'Folders hold names.', 'Each tree entry has mode, type, id and name.')
K.quiz('e', 'How many hex digits does a SHA-1 object id have?', ['20', '32', '40', '64'], 2, '160 bits.', '160 bits / 4 bits per hex digit = 40. SHA-256 ids have 64.')
K.quiz('m', 'Two files in different folders have exactly the same content. How many blobs are stored?', ['Two', 'One', 'None', 'Depends on the names'], 1, 'Content address.', 'Same content gives the same id, stored once.')
K.quiz('m', 'Which command prints the type of an object?', ['git cat-file -p', 'git cat-file -t', 'git show --type', 'git ls-files'], 1, 't for type.', '-s prints the size, -p the content.')
K.quiz('m', 'What does a commit object NOT contain?', ['A tree id', 'Parent ids', 'The full content of every file', 'The author'], 2, 'Pointers only.', 'Files are reached through the tree.')
K.quiz('m', 'Which tree mode marks an executable file?', ['100644', '100755', '040000', '120000'], 1, 'Like chmod 755.', '120000 is a symlink, 040000 a subtree.')
K.quiz('h', 'You change one byte in a file from three commits ago and rewrite history. How many of those commit ids change?', ['Only the old commit', 'The old commit and every later commit', 'None', 'Only the newest'], 1, 'Chain of ids.', 'Each commit holds its parent id.')
K.quiz('h', 'What did Git do after the 2017 SHAttered collision?', ['Nothing', 'Switched to MD5', 'Adopted a collision detecting SHA-1 (SHA-1DC) and started the move to SHA-256', 'Removed hashes'], 2, 'Two steps.', 'SHA-1DC in 2.13, SHA-256 format later.')
K.quiz('x', 'A file holds hi and a newline. What exactly is hashed to get its blob id?', ['Only the content', 'blob 3, a zero byte, then the content', 'The file name', 'The content plus the date'], 1, 'Header first.', 'type, space, decimal size, NUL, content.')

K.calc('e', 'A SHA-1 id is stored as .git/objects/ce/0136... How many characters long is the file name inside the ce folder?', '38', '40 minus the folder.',
       ['The id has 40 hex digits.', 'The first 2 name the folder.', eq('40 - 2 = 38')], check=38)
K.calc('e', 'What is the size field in the header of a blob holding "hello" plus a newline?', '6', 'Count bytes.',
       ['h e l l o is 5 bytes.', 'The newline is 1 byte.', eq('5 + 1 = 6, header "blob 6"')], check=6)
K.calc('m', 'How many bits does a SHA-256 id have, and how many hex digits? Give the number of hex digits.', '64', '4 bits per hex digit.',
       ['SHA-256 produces 256 bits.', 'Each hex digit carries 4 bits.', eq('256 / 4 = 64 digits')], check=64)
K.calc('m', 'Total length in bytes of what Git hashes for a blob with content hello plus a newline: "blob 6", a zero byte, then the content.', '13', 'Header plus NUL plus content.',
       ['"blob 6" is 6 bytes.', 'The zero byte is 1.', eq('6 + 1 + 6 = 13 bytes')], check=13)
K.calc('h', 'A repository has 3 commits. Each commit has 1 tree with 2 files. Commit 2 changed one file, commit 3 changed nothing but the message. How many distinct blobs exist?', '3', 'Unchanged files reuse blobs.',
       ['Commit 1: 2 new blobs.', 'Commit 2: 1 changed file gives 1 new blob.', eq('Commit 3: 0 new, total 3 blobs')], check=3)
K.calc('h', 'Same repository: how many distinct tree objects exist?', '2', 'Same content, same tree.',
       ['Commit 1 has tree T1.', 'Commit 2 changed a file, so tree T2.', eq('Commit 3 reuses T2: 2 trees')], check=2)

K.must('Four objects', 'blob (content), tree (names, modes, ids), commit (tree, parents, author, committer, message), annotated tag (object, type, name, tagger, message).')
K.must('Object id', 'SHA-1 of the type, a space, the size, a zero byte and the content. 40 hex digits (SHA-256: 64). Stored zlib compressed at .git/objects/xx/rest.')
K.must('Plumbing to inspect', 'git hash-object [-w], git cat-file -t, -s, -p, git rev-parse. Tree modes: 100644 file, 100755 executable, 120000 symlink, 040000 tree, 160000 submodule.')
K.must('Merkle chain', 'Commit ids depend on every file and every parent, so changing history changes every later id. Identical content is stored once.')
K.must('SHA-1 and SHA-256', 'SHAttered 2017, SHA-1DC since Git 2.13, --object-format=sha256 since 2.29, planned default in Git 3.0.')

T = K.topic(
    slug='objects', topic='objects', step=(5, 'Git internals', 'git-internals', 'Open the .git folder: the four object types, how ids are computed, refs, the index, packfiles and garbage collection, and the plumbing commands that porcelain is built on.', 'Advanced'),
    title='Inside .git: blobs, trees, commits and tags', short='Git objects', badge='5.1', minutes=50, added='2026-11-02',
    lead='Every Git command is built on a tiny database of four object types, each named by a hash of its content. Learn to compute an id yourself and see why history cannot be changed without everyone noticing.',
    desc='blob, tree, commit and annotated tag objects, the type and size header, SHA-1 ids, zlib storage in .git/objects, git hash-object and cat-file, tree modes, deduplication, the Merkle structure, the SHAttered collision, SHA-1DC and the SHA-256 object format.',
    summary='The four object types, how ids are computed and stored, tree modes, Merkle integrity and the move to SHA-256.',
    keywords=['blob', 'tree', 'commit object', 'hash-object', 'cat-file', 'object id', 'merkle', 'sha-256'],
    recap='<p>Git is a content addressed store of blobs, trees, commits and tags. An id is the hash of a header plus content, so one commit id vouches for all the history below it.</p>')
