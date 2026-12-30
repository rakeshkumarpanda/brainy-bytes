# Chapter 1.1: what version control is, why Git exists, how Git thinks (snapshots, distributed), installing and
# configuring it. Sources: Pro Git chapter 1 (git-scm.com/book), git-config and git-init manual pages, the Git 3.0
# breaking changes document (Documentation/BreakingChanges.adoc in git/git).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow

K = Kit()

K.lesson('why', 'Why version control exists', f'''
<h3>The drawer with nine wedding speeches</h3>
<p>Imke has to give a speech at her brother&rsquo;s wedding. She writes it on the computer and saves it as <code>speech.docx</code>. On the second evening she wants to try a completely different beginning, but the old one was not bad either. So she saves a copy as <code>speech_new.docx</code>. Then comes <code>speech_new2.docx</code>, then <code>speech_final.docx</code>, and on the night before the wedding <code>speech_final_REALLY.docx</code>. The next morning she looks for the sentence about the canoe trip, which everybody laughed at when she read it aloud. It is in one of nine files. She no longer knows in which.</p>
<p>Nothing is broken here. Every single version still exists. What is missing is something else: nobody wrote down which copy came from which, what changed between them, and why. The file names were supposed to say that, and file names are far too short for it.</p>
<p>Version control is a tool that takes over exactly this work. You keep one single folder, with one single file called <code>speech.docx</code>. Each time you have reached a state worth keeping, you tell the tool to record it, and you add a short note such as &ldquo;New beginning with the canoe trip&rdquo;. The tool stores that state together with your name, the date and the note. Later you can look at every earlier state, compare two of them, or bring one back. The folder always looks tidy, and the past is still all there.</p>
<p>Three words appear on every page from here on. The recorded states together are called the history. One recorded state is called a commit. And the folder, together with its history, is called a repository, often shortened to repo.</p>
{table(['Problem without version control', 'What version control gives you'], [
    ['Many copies with confusing names', 'One folder, a clean history of saved snapshots'],
    ['No idea what changed', 'An exact list of changed lines between any two versions'],
    ['A mistake ruins the only copy', 'Go back to any earlier version'],
    ['Two people overwrite each other', 'Separate branches that are merged with checks'],
    ['Nobody knows why a line exists', 'Every change carries an author, a date and a message']])}
<p>Read the table with Imke in mind. The first row is her nine files. The second row is her search for the canoe sentence. With version control she would ask the tool in which commit the word canoe was removed, and get an answer within a second.</p>
<h3>When several people write at once</h3>
<p>So far Imke was alone. Now imagine that her sister and two cousins write with her. They send the file around by email. On Tuesday the sister corrects the first page and sends it to everyone. On the same Tuesday a cousin adds a joke on the third page and also sends it to everyone. Now there are two newest versions, and neither contains everything. Whoever continues with one of them silently throws the work of the other away.</p>
<p>This is the second problem that version control solves, and in software it is the bigger one. In a team of twenty people, everyone changes files at the same time, all day long. Nobody can wait until it is their turn. Git lets every person work on a copy of their own and then brings the results together. This is called merging. If the sister changed page one and the cousin page three, Git joins both by itself, because the changes do not touch. If both changed the same line, Git stops, shows both versions and asks a human. It never decides silently whose work counts.</p>
{scene('Google Docs version history', '<p>If you have opened File, Version history in Google Docs, you have used a simple version control system. Git does the same for whole folders of code, with much more control: you decide when a version is saved, you write the note, and you can keep several lines of work going at once.</p>')}
<p>There is one difference from the history in such an online document that you should keep in mind. The document saves on its own, every few seconds, also in the middle of a half finished sentence. Git saves nothing on its own. You decide when a state is worth keeping. That sounds like more work, and it is a little more work. In return, each point of the history has a meaning, because a person chose it and described it.</p>
<h3>A second example: the plan of the allotment gardeners</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>This gardening club is on the edge of Oulu in Finland. The club has forty plots, and Aino Heikkilä and Petter Lund look after the planting plan. It is a plain text file with one line per plot. In April a new member asks why plot seventeen may not be used for potatoes. The line says &ldquo;17: no potatoes until 2028&rdquo;. Nobody remembers the reason. Somebody suggests deleting the line, because it looks like an old mistake.</p>
<p>Petter has kept the file in Git for three years. He asks Git who last changed this line. The answer names a commit from September two years ago, by Aino, with the note &ldquo;Plot 17: potato blight found, rest the soil for three years&rdquo;. Now the line is no longer puzzling. If they had deleted it, someone would have planted potatoes in infected soil.</p>
<p>Look at what helped here. It was not the ability to go back. Nobody wanted the old plan. What helped was the reason, attached to the exact line it belongs to, two years after everybody had forgotten it. In software this is the everyday use of version control. A strange looking line in a program is very often a repaired fault, and the note in the history is the only place where that is written down.</p>
<h3>A wrong belief: version control is a kind of backup</h3>
<p>Many people first meet Git as &ldquo;the thing that saves my code so it does not get lost&rdquo;. That is only partly right. If the history lies only on your laptop and the laptop falls into a lake, then the history falls in with it. Git protects you against your own mistakes on this computer. Against the lake only a second copy in another place helps, and you will learn how to make one with <code>git push</code> in step 4.</p>
<p>The other direction is also important. An ordinary backup knows that a file was different last Monday. It does not know who changed it, what else belonged to that change, and why. A backup answers the question &ldquo;can I have it back&rdquo;. Version control also answers &ldquo;what happened here&rdquo;.</p>
''', kw=['version control', 'VCS', 'history', 'why git', 'final_v2'])

K.lesson('history', 'Where Git came from and how it is different', f'''
<h3>Three ways of keeping a cookbook</h3>
<p>A village wants to collect its recipes. In the first year old Mr Tamm does it alone, in a notebook in his kitchen. The book is always complete, but nobody else can work on it, and when his kitchen floods the recipes are gone.</p>
<p>In the second year the village puts one big book in the town hall. Now everyone can write in it. They walk there, borrow the current page, change it and hand it back. But on Sundays the town hall is closed, and then nobody can write, and nobody can even look up how the soup was made last year.</p>
<p>In the third year each family gets a complete copy of the book, with every page and every correction ever made. A family writes at home, at any hour. From time to time the families meet and copy the new pages from each other. If the town hall burns down, any family can hand over its copy, and nothing is missing.</p>
<p>These are the three generations of version control. The first kind works on one computer. The second kind is called centralised: one server holds the history, and everyone else holds only the newest files. The third kind is called distributed: everyone holds everything. Git belongs to the third kind.</p>
{table(['Kind', 'Examples', 'Where the history lives', 'Weak spot'], [
    ['Local', 'RCS', 'One computer', 'No teamwork, one disk failure loses everything'],
    ['Centralised', 'CVS, Subversion (SVN), Perforce', 'One central server', 'Server down means nobody can commit or read history'],
    ['Distributed', 'Git, Mercurial', 'Every clone has the full history', 'More ideas to learn at the start']])}
<h3>Switch the server off yourself</h3>
{viz('vcs')}
<p>At the top of the picture you see the server, below it Asha, Ravi and Meera. There are two controls. The first chooses the model, centralised or distributed. The second is a tick box called The server is down.</p>
<p>First choose the centralised model and leave the server running. The three people hold the latest files only, and all three can commit. Now tick the box. The connecting lines turn red and dashed, and under each name it says that this person can neither commit nor look at the log. Three people have stopped working because of one machine.</p>
<p>Now switch to the distributed model and leave the server broken. The lines are still red, because nobody can send or fetch anything at the moment. But under each name it still says that the person can commit and see the log. The work continues, and what was made in the meantime is sent later. That is the whole difference, and it explains why Git feels so fast. Almost every command reads from your own disk and does not have to ask anyone.</p>
<h3>Why Git was written</h3>
<p>Git comes from a very practical emergency. The Linux kernel, the core of the Linux operating system, is written by thousands of people all over the world. For some years the team used a commercial tool called BitKeeper, which it was allowed to use free of charge. In 2005 this permission ended. Linus Torvalds, who had started Linux, looked at what else existed, found nothing that was fast enough, and began to write his own tool in April 2005.</p>
<p>He had clear goals. It had to be fast. The design had to be simple. Thousands of parallel lines of development had to be possible. It had to be fully distributed. And it had to cope with a project as large as the kernel. Nearly everything that seems unusual about Git follows from these five wishes. Today Git is by far the most widely used version control system, and services such as GitHub, GitLab and Bitbucket are built around it.</p>
<h3>Photographs, not lists of corrections</h3>
<p>This is the idea that makes everything later in the course easier. Many older tools store a file once and after that only the list of corrections: line 4 was changed, line 9 was added. To see the state of last May, the tool has to apply all corrections one after another.</p>
<p>Git thinks in snapshots. When you commit, Git records how all files of the project look at this moment, just as if it had photographed the whole room and not only the chair that was moved. To see the state of last May, Git takes out one photograph and is done.</p>
<p>The obvious worry is the space. A project with ten thousand files and a hundred commits would then need a million files. That does not happen, because Git stores each content only once. If a file did not change between two commits, the second photograph simply points to the content that is already there. Ten thousand files, one of them changed, means one new content and otherwise only pointers. How this works in detail is the subject of step 5.</p>
{deep('Three promises Git keeps', '<p><b>Almost everything is local.</b> Your clone has the whole history, so log, diff and commit read your own disk and are fast, even on a plane.</p><p><b>Git has integrity.</b> Everything is identified by a checksum (a SHA-1 hash today) of its content. You cannot change a file, a folder or an old commit without Git noticing, because the name would change.</p><p><b>Git generally only adds data.</b> Almost every action adds to the database. Once something is committed it is very hard to lose, especially if you push it somewhere else too.</p>')}
<p>The second of the three promises deserves a closer look. Git gives every content a name that is calculated from the content itself. This calculation is called a hash. It turns any amount of data into a short row of characters, and the smallest change in the data gives a completely different row. So nobody can quietly replace an old commit. Its name would no longer fit, and Git would notice.</p>
''', kw=['history of git', 'Linus Torvalds', 'BitKeeper', 'centralised', 'distributed', 'Subversion', 'snapshots', 'integrity', 'SHA-1'])

K.lesson('setup', 'Install Git and tell it who you are', f'''
<h3>The name on the envelope</h3>
<p>If you send a letter without a sender, it may well arrive, but the reader does not know whom to answer. Git takes this seriously. Each commit carries the name and the email address of its author, and as long as Git does not know them, it normally refuses to commit. That is why there are two steps before the first real work: install Git, then tell it who you are.</p>
{table(['System', 'How to install'], [
    ['Windows', 'Download Git for Windows from git-scm.com. It includes Git Bash, a terminal where every command on these pages works.'],
    ['macOS', 'Run <code>git --version</code>. If Git is missing, macOS offers to install the Xcode command line tools. Homebrew users can run <code>brew install git</code>.'],
    ['Linux (Debian, Ubuntu)', '<code>sudo apt install git</code>'],
    ['Linux (Fedora)', '<code>sudo dnf install git</code>']])}
<p>After installing, open a terminal, which is the window in which you type commands. On Windows this is the program Git Bash that comes with the installation. Then ask Git for its version.</p>
{sh('Check that Git works', 'git --version', 'git version 2.43.0')}
<p>If a version number comes back, everything is fine, and the number does not have to be the same as here. Many systems deliver a Git that is a few versions old, and for this course that makes no difference. In December 2026 the newest version is 2.98. If you see <code>command not found</code> instead, close the terminal and open a new one, because the old window does not yet know the new program.</p>
<h3>Four lines you type only once</h3>
{sh('First time setup', """git config --global user.name "Asha Rao"
git config --global user.email "asha@example.com"
git config --global init.defaultBranch main
git config --global core.editor "code --wait"
# check what Git will use, and from which file
git config --list --show-origin""")}
<p>The first two lines store your name and your email address. The third says what the first branch of new projects is called, and a branch is a line of work, which you will meet in step 2. The fourth says which editor Git opens when it wants a longer text from you. The example chooses Visual Studio Code, and <code>--wait</code> tells the editor to let Git wait until you close the window. The last line shows all settings and, in front of each one, the file it comes from.</p>
<p>The word <code>--global</code> means: for all projects of my user account. Think carefully about the email address, because it will be readable in every commit you publish. GitHub and GitLab both offer you a substitute address for this purpose, which hides your real one. You find it in the email settings of your account there.</p>
{fxs(
    fx('Set a value for your user', '<code>git config --global &lt;key&gt; "&lt;value&gt;"</code>', 'Stored in ~/.gitconfig. Use --local (the default inside a repository) to set it for one repository only.', key=True),
    fx('Which value wins', 'system &lt; global &lt; local', 'Git reads /etc/gitconfig, then ~/.gitconfig, then .git/config. A later file overrides an earlier one, so the most specific setting wins.', key=True),
    fx('Get help', '<code>git help &lt;command&gt;</code> or <code>git &lt;command&gt; -h</code>', 'The first opens the full manual page, the second prints a short list of options in the terminal.'))}
<h3>House rules, flat rules, room rules</h3>
<p>The second card needs a story. An apartment house has a rule for everybody: shoes off in the stairwell. In your flat a different rule holds: shoes are allowed in the hall. And in the children&rsquo;s room there is a third: no shoes at all because of the carpet. Somebody who stands in the children&rsquo;s room follows the rule of the room, because it is the closest one. If the room had no rule, the rule of the flat would hold, and if that did not exist either, the rule of the house.</p>
<p>Git&rsquo;s settings work in the same way. The system level holds for all users of the computer, the global level for you, and the local level for one single project. The closest one wins.</p>
{viz('configlv')}
<p>In this animation there are three input fields, one for each level, and all three ask for an email address. At the start the system field is empty, the global field contains a private address and the local field a work address. The green frame marks the winner, which is the local one. Below it you read what <code>git config user.email</code> would answer. Now empty the local field. The green frame jumps to the global one. Empty that one too, and the answer is red: Git does not know who you are and would refuse to commit. Then write something in the system field only, and you see that even the weakest level is enough when nobody else says anything.</p>
{note('init.defaultBranch decides the name of the first branch in new repositories. Git 2.28 added this setting. If it is not set, current Git still uses master and prints a hint, and the Git project has said that new repositories will use main by default in Git 3.0.', 'tip')}
<p>Git 3.0 has no fixed release date yet. The notes for version 2.98 already call it one of the last steps before 3.0. If you set the name yourself, as in the third line above, the change does not affect you.</p>
{note('Using a work laptop for personal projects? Set your personal email globally and your work email with git config user.email inside each work repository. The local value wins there.', 'tip')}
<p>The second tip is the children&rsquo;s room in practice. Without it, your private address sooner or later ends up in the history of your company, or the other way round, and since a commit cannot be changed quietly, it stays there.</p>
''', kw=['install git', 'git --version', 'git config', 'user.name', 'user.email', 'init.defaultBranch', 'core.editor', '--show-origin', 'system global local'])

K.lesson('first', 'Your first repository in two minutes', f'''
<h3>The first page of a new diary</h3>
<p>A new diary is only an ordinary notebook until you write the date on the first page. With Git this moment is one short command. You take an ordinary folder, type <code>git init</code>, and from now on Git watches this folder.</p>
<p>Nothing about your files changes. Git only creates a hidden folder called <code>.git</code> inside it. All of the history lives there, every commit, every note, every setting of this project. This has two consequences that are good to know early. If you delete <code>.git</code>, your files stay, but the past is gone. And if you copy the whole folder, including <code>.git</code>, you have copied the complete history as well.</p>
{sh('Make a repository and the first commit', """mkdir shop && cd shop
git init
echo "# Shop" > README.md
git status
git add README.md
git commit -m "Add README"
git log --oneline""", """Initialized empty Git repository in /home/asha/shop/.git/
On branch main
No commits yet
Untracked files:
  (use "git add <file>..." to include in what will be committed)
        README.md
[main (root-commit) 1a2b3c4] Add README
 1 file changed, 1 insertion(+)
 create mode 100644 README.md
1a2b3c4 (HEAD -> main) Add README""")}
<p>Let us go through it line by line. <code>mkdir shop</code> creates the folder, and <code>cd shop</code> goes into it. <code>git init</code> answers that an empty repository was created. The <code>echo</code> line writes a file with a single heading.</p>
<p>Then <code>git status</code> tells you how things stand, and this is the command you will use most often. It says three things. You are on the branch main. There are no commits yet. And there is one untracked file, that is, a file Git can see but does not look after yet. In brackets Git even tells you which command helps.</p>
<p><code>git add README.md</code> selects the file for the next commit. This command prints nothing, and with Git silence is good news. <code>git commit</code> then records the state, with the note after <code>-m</code>. The answer names the branch, says <code>root-commit</code> because it is the first of all, gives a short id and counts the changes: one file, one inserted line. The number <code>100644</code> is the type of the file and means an ordinary file. Finally <code>git log --oneline</code> shows the history, which so far consists of a single line. <code>HEAD -&gt; main</code> in it means: you are standing here, on the branch main.</p>
{flow(('git init', 'creates the .git folder, an empty history'), ('edit files', 'your normal work in any editor'), ('git add', 'choose which changes go in the next snapshot'), ('git commit', 'save the snapshot with a message'), ('git log', 'read the history'))}
<p>These five steps repeat themselves for the rest of your working life with Git, and the middle three many times a day. Edit, select, record.</p>
<p>The id <code>1a2b3c4</code> will be a different one on your computer, and also a different one when you do the exercise a second time. It is calculated from the content, the name, the time and a few more details. Another minute gives another id.</p>
{note('Running git init in the wrong folder, for example your whole home folder, makes Git track everything. If that happens, delete the new .git folder in that place. Your files are not touched.', 'warn')}
<p>How does one end up in the wrong folder. Usually by opening a new terminal, which starts in your home folder, and typing <code>git init</code> before <code>cd</code>. You notice it because <code>git status</code> suddenly lists your music, your photos and your downloads. So get used to checking with <code>pwd</code>, which prints the current folder, before you type <code>git init</code>.</p>
{steps('What you can do with these five commands', [
    'Save versions of any text project: code, notes, a book, configuration files.',
    'See exactly what changed with git diff before you commit.',
    'Go back to an older version when you break something.',
    eq('Together with git push, keep a backup of the whole history on GitHub or GitLab')])}
<h3>A second example: the rules of the board game evening</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Here is a small club in Leiden, eleven people who meet every second Thursday to play. They have house rules, and they argue about them. Joost van Dijk writes them into a file called <code>rules.txt</code>, sixteen lines long, and creates a repository around it.</p>
<p>In October they decide that a game may last three hours at most. Joost changes the line, types <code>git add rules.txt</code> and then <code>git commit -m "Limit games to three hours, decided 8 October"</code>. In November they reduce it to two and a half hours. In January someone claims that there had never been a limit of three hours, it had always been two and a half.</p>
<p>Joost types <code>git log --oneline</code> and reads the lines aloud. There are only seven. The third from the bottom settles the matter, including the date. What impressed the others was not the program. It was that the sentence &ldquo;decided 8 October&rdquo; was there, and it was there because Joost had written it when it was still fresh. Git stored it. The usefulness came from the ten seconds in which a person wrote a proper note.</p>
<p>So the exercise needs no programming. Any text file that changes from time to time will do, and with a text file that is important to you, you learn faster than with an invented one.</p>
''', kw=['git init', 'repository', '.git folder', 'first commit', 'git add', 'git commit', 'git log'])

K.lesson('levels', 'From intuition to research', f'''
<h3>The same thing at four depths</h3>
<p>The four boxes below explain Git four times, from a picture for children up to the open questions of research. Read as far as it is comfortable, and come back to the rest after step 5. By then the words in the lower boxes will be familiar.</p>
{ladder(
    '<p>Git is a time machine for a folder. Every time you press save in Git, called a commit, it takes a photo of all your files and writes a note on the back. You can flip back through the photos whenever you like, and friends can work on their own copies and later put the work together.</p>',
    '<p>Git is a distributed version control system. A repository holds a directed acyclic graph of commits, each one a full snapshot of the project tree identified by a cryptographic hash. Clones are complete, so most work is offline, and collaboration means exchanging commits between repositories.</p>',
    '<p>Git is a content addressable object store (blobs, trees, commits, annotated tags) plus a set of references. Storage is deduplicated by hash and packed with delta compression. Merges are three way, based on the merge base of the commit graph. Integrity follows from hashing: a commit id fixes its whole history, a Merkle tree structure.</p>',
    '<p>Open questions and current work include the move from SHA-1 to SHA-256 object names with interoperability between the two, the reftable format for references in very large repositories, partial clone and sparse checkout for monorepos, and merge algorithms. Research on mining software repositories uses Git histories to study how developers work and where bugs come from.</p>')}
<p>A few words of the third box in plain language. Deduplicated means that the same content is stored only once. Delta compression means that similar contents are later packed together to save space, and this is only a matter of storage, the snapshots remain. And a Merkle tree is a structure in which each name is calculated from the names below it, so that a change at the very bottom changes the name at the very top.</p>
{scene('the Linux kernel', '<p>The kernel has well over a million commits from thousands of people. No central server decides anything. Maintainers pull from each other\'s repositories, and Linus pulls from his lieutenants. That is the distributed model working at the largest scale.</p>')}
<h3>A wrong belief: Git and GitHub are the same</h3>
{note('Git and GitHub are not the same thing. Git is the tool on your computer. GitHub, GitLab and Bitbucket are websites that host Git repositories and add pull requests, issues and CI/CD pipelines.', 'exam')}
<p>The confusion is understandable, because many people meet both on the same day. Compare it with email. Email is a way of sending messages, and there are many providers for it. If one provider closes, email does not disappear. Git is the way of keeping history, and GitHub is one provider at which you can deposit a repository. You can use Git for years without having an account anywhere, as Joost does with his rules. And a team can move from GitHub to GitLab and take the complete history along, because it is part of each clone.</p>
<p>What does not move by itself are the things that the website added: discussions, tasks, review comments. They do not belong to Git and are not in the <code>.git</code> folder. This is worth knowing before a team writes all of its reasons into the website and none into its commits.</p>
<h3>What you should take with you</h3>
<ul><li>Version control keeps one folder and remembers its past, with author, date and reason.</li><li>Git takes snapshots of the whole project and stores each content only once.</li><li>Each clone contains the full history, so nearly everything works without a network.</li><li>Settings are read from system to global to local, and the closest one wins.</li><li><code>git status</code> tells you where you stand, and usually also what you can do next.</li></ul>
<p>Something for today: take a text you are really working on, a packing list, a recipe or a letter. Create a folder for it, type <code>git init</code>, and make three commits on three different days, each with a note that says why. Then read <code>git log</code> and check whether you would still understand the notes in a year.</p>
''', kw=['git vs github', 'DAG', 'content addressable', 'Merkle tree', 'SHA-256', 'reftable'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does a version control system mainly do?', ['Compiles code', 'Remembers every saved version of your files with who, when and why', 'Hosts websites', 'Finds bugs automatically'], 1, 'Think of a time machine for a folder.', 'It records history and lets you compare and restore versions.')
K.quiz('e', 'Who wrote the first version of Git, and when?', ['Bill Gates, 1995', 'Linus Torvalds, 2005', 'GitHub, 2008', 'Junio Hamano, 1999'], 1, 'The Linux kernel needed it.', 'Linus Torvalds wrote Git in 2005 after the kernel lost its free BitKeeper licence. Junio Hamano has maintained it since.')
K.quiz('e', 'Git and GitHub are', ['The same thing', 'A tool on your computer, and a website that hosts Git repositories', 'Two names for one website', 'A language and a library'], 1, 'One runs locally.', 'Git works without any website. GitHub hosts repositories and adds pull requests and Actions.')
K.quiz('e', 'Where does Git keep the history of a repository?', ['In the cloud only', 'In the hidden .git folder inside the project', 'In the Windows registry', 'In every file'], 1, 'Hidden folder.', 'Deleting .git deletes the history but leaves your files.')
K.quiz('m', 'In a centralised system the server goes down. What can a developer still do?', ['Commit and see history', 'Only edit files, no commits or history', 'Everything as usual', 'Push to a backup'], 1, 'History lives on the server.', 'With a central server, commits and log need the server. In Git they work offline.')
K.quiz('m', 'How does Git store a new version when only one of ten files changed?', ['It stores all ten files again', 'It stores the changed file and points to the nine it already has', 'It stores only a diff of every file', 'It stores nothing until push'], 1, 'Snapshots with reuse.', 'Each commit is a snapshot, but unchanged files are references to existing objects.')
K.quiz('m', 'Which config level wins when the same key is set in all three?', ['system', 'global', 'local', 'The first one read'], 2, 'Most specific wins.', 'Git reads system, global, local in order and the last value read wins.')
K.quiz('m', 'Which command shows every setting and the file it came from?', ['git config --list --show-origin', 'git status --all', 'git show config', 'git log --config'], 0, 'Show origin.', 'It prints file:path followed by key=value for each setting.')
K.quiz('h', 'Why can you not quietly change an old commit\'s content in Git?', ['Old commits are read only files', 'Everything is named by a hash of its content, so any change gives a new id', 'GitHub blocks it', 'Commits are encrypted'], 1, 'Integrity.', 'Changing content changes the hash, and every later commit refers to the old hash.')
K.quiz('h', 'What does init.defaultBranch control?', ['The branch you push to', 'The name of the first branch in newly created repositories', 'The branch CI builds', 'The branch git pull uses'], 1, 'Only for git init.', 'It sets the initial branch name. Existing repositories are not changed.')
K.quiz('x', 'Which change does the Git project list for Git 3.0 about new repositories?', ['Branches are removed', 'SHA-256 object names and main as the default branch name', 'No more merges', 'History is stored in the cloud'], 1, 'Read BreakingChanges.', 'The breaking changes document plans SHA-256 as the default hash and main as the default branch name for new repositories.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A team saves a full copy of a 2 MB folder for each of 15 versions instead of using Git. How many MB do the copies use?', '30', 'Copies times size.',
       ['Each copy is the full folder: 2 MB.', 'There are 15 copies.', eq('15 × 2 = 30 MB')], check=30)
K.calc('e', 'Git checks system, global and local config. A key is set only in system and global. Which level wins? Answer 1 for system, 2 for global, 3 for local.', '2', 'Last one read wins.',
       ['Order: system (1), global (2), local (3).', 'Local is not set, so it is skipped.', eq('global wins, answer 2')], check=2)
K.calc('m', 'A project has 10 files. Each commit changes exactly one file. After 5 commits (including the first, which adds all 10), how many file versions (blobs) does Git store, if every change creates new content?', '14', 'First commit stores 10, each later commit adds one.',
       ['Commit 1 stores all 10 files: 10 blobs.', 'Commits 2 to 5 each add one changed file: 4 blobs.', eq('10 + 4 = 14 blobs, not 50')], check=14)
K.calc('m', 'A SHA-1 id is 40 hex digits. How many bits is that?', '160', 'Each hex digit is 4 bits.',
       ['One hex digit holds 4 bits.', '40 digits.', eq('40 × 4 = 160 bits')], check=160)
K.calc('m', 'A SHA-256 id has 256 bits. How many hex digits does it take to write it?', '64', 'Divide by 4.',
       ['Each hex digit is 4 bits.', '256 bits in total.', eq('256 ÷ 4 = 64 digits')], check=64)
K.calc('h', 'Git shows a 7 digit short id by default. How many different values can 7 hex digits take? Give the exact number.', '268435456', '16 to the power 7.',
       ['Each hex digit has 16 values.', 'Seven digits.', eq('16⁷ = 2²⁸ = 268,435,456')], check=16 ** 7)
K.calc('h', 'With a centralised system, a team of 6 cannot commit while the server is down for 3 hours. How many developer hours of committing are blocked? (With Git the answer would be 0.)', '18', 'People times hours.',
       ['6 developers.', '3 hours each.', eq('6 × 3 = 18 developer hours')], check=18)

# ---------------------------------------------------------------- assignments

K.must('Version control', 'Records every version of your files with author, time and message, so you can compare, restore and work in parallel.')
K.must('Distributed', 'Every Git clone has the full history. Commit, log and diff work offline. Centralised tools need the server.')
K.must('Snapshots', 'A commit is a snapshot of the whole project. Unchanged files are reused, not stored again.')
K.must('Config levels', 'system, global (~/.gitconfig), local (.git/config). Later wins. Set user.name, user.email and init.defaultBranch first.')
K.must('Git is not GitHub', 'Git is the tool. GitHub, GitLab and Bitbucket host repositories and add pull requests, reviews and CI/CD.')

T = K.topic(
    slug='what-is-git', topic='what-is-git', step=(1, 'Getting started with Git', 'git-start', 'What version control is, how Git thinks, the three areas of a repository, and how to read history and differences.', 'Beginner'),
    title='What Git is and how to set it up', short='What Git is', badge='1.1', minutes=35, added='2026-11-02',
    lead='Understand why version control exists, how Git differs from older tools, and set Git up on your computer with your name, email and default branch.',
    desc='Version control explained simply, local, centralised and distributed systems, the story of Git, snapshots instead of differences, installing Git, git config levels and your first repository.',
    summary='Why version control exists, centralised versus distributed, snapshots, installing Git, git config levels and a first repository.',
    keywords=['what is git', 'version control', 'distributed', 'centralised', 'snapshots', 'git config', 'install git', 'git init'],
    recap='<p>Git keeps the full history of a folder as snapshots on your own computer. Set your name, email and default branch once with git config, then git init, add and commit.</p>')
