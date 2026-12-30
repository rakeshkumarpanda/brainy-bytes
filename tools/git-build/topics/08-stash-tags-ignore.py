# Chapter 3.2: stash, clean, tags (lightweight and annotated, semantic versioning), .gitignore rules, git check-ignore,
# .gitattributes for line endings, binary files and Git LFS. Sources: Pro Git 2.6, 7.3, 8.2, gitignore(5),
# gitattributes(5), git-stash, git-clean, git-tag manuals, semver.org 2.0.0.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file

K = Kit()

K.lesson('stash', 'git stash: put work aside for a moment', f'''
<h3>The jigsaw puzzle on the dining table</h3>
<p>On the dining table lies a half finished jigsaw puzzle. The doorbell rings. Guests, and in ten minutes everyone wants to eat. You do not want to destroy the puzzle, and finishing it is out of the question. So you carefully slide everything onto a large board, the pieces as they lie, and push it under the sofa. The table is free. After the meal you pull the board out again and carry on at the same place.</p>
<p><code>git stash</code> is this board. It takes all your uncommitted changes, stores them and puts your folder back into the state of the last commit. Afterwards you can switch branches, repair something urgent, commit. With <code>git stash pop</code> you get everything back.</p>
{viz('areas', cmds='edit app.py\ngit stash\nedit README.md\ngit commit -am "urgent fix"\ngit stash pop')}
<p>Here you see exactly this. <code>app.py</code> is edited, v2 lies in the working tree. After <code>git stash</code> v1 stands there again, and below the columns appears the note <code>stash: 1 entry</code>. Now the urgent thing is done in a different file, <code>README.md</code>, and committed. Then comes <code>git stash pop</code>. The note disappears, and v2 of <code>app.py</code> is back in the folder, still uncommitted, as it was before.</p>
{fxs(
    fx('Save and clean', '<code>git stash</code> or <code>git stash push -m "note"</code>', 'Saves staged and unstaged changes to tracked files. -u also saves untracked files.', key=True),
    fx('Bring back', '<code>git stash pop</code>, <code>git stash apply</code>', 'pop applies the newest stash and drops it. apply keeps it on the stack.', key=True),
    fx('Look and tidy', '<code>git stash list</code>, <code>git stash show -p stash@{1}</code>, <code>git stash drop</code>', 'stash@{0} is the newest.'),
    fx('Turn a stash into a branch', '<code>git stash branch &lt;name&gt;</code>', 'Creates a branch at the commit where you stashed and applies the stash there, avoiding conflicts.'))}
<p>Several boards can lie under the sofa, one on top of the other. The newest is always on top and is called <code>stash@{{0}}</code>. When you put a new one on it, the old one becomes <code>stash@{{1}}</code>. The numbers therefore shift, and this is the reason why it is worth giving each one a note with <code>push -m</code>. &ldquo;WIP on main&rdquo; says nothing any more after a week.</p>
<p>One detail in the first card causes trouble regularly. Without an addition Git stores only changes to files it already knows. A completely new file stays where it is. If it is supposed to go along, you need <code>-u</code>, for untracked.</p>
<h3>Pop or apply</h3>
<p><code>pop</code> takes the board out and throws it away. <code>apply</code> takes a copy, and the board stays under the sofa. The second is useful if you want to try the same change on two branches. And if there is a conflict with <code>pop</code>, Git keeps the entry as a precaution, as you saw in the last chapter.</p>
{note('A stash is easy to forget. If it holds real work, a work in progress commit on a branch is often safer and shows up in git log.', 'tip')}
<p>A good rule of thumb: a stash is for today. If you know that you will only carry on the day after tomorrow, make a commit on your branch and call it &ldquo;WIP&rdquo;. You see it in the log, you can push it, and it lies on the server when your laptop breaks down. A stash lies only on your computer, and nobody reminds you of it.</p>
{deep('git clean', '<p>git clean removes untracked files. Always run git clean -n first, a dry run that lists what would go. -d also removes untracked folders, -x also removes ignored files such as build output. -f is required to actually delete. Files removed by clean were never in Git, so nothing can restore them.</p>')}
<p><code>git clean</code> stands in this chapter because it belongs to tidying up, but it is of a very different kind. Everything else in this chapter puts things aside. This one deletes, and it deletes files that Git has never seen. So nothing can bring them back, neither the reflog nor anything else. The dry run with <code>-n</code> is not a suggestion for beginners. Experienced people do it too, every time.</p>
<h3>A second example: the call at half past four</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Henrik Dahl works on the booking page of a small climbing hall in Drammen. He is in the middle of rebuilding the calendar. Three files are open, nothing works at the moment, and that is quite normal in the middle of a rebuilding. At half past four the hall calls. On the page stands a wrong phone number, and since midday people have been calling a dentist.</p>
<p>Henrik types <code>git stash push -u -m "calendar, half way"</code>. The <code>-u</code> is there because one of the three files is new. Then <code>git status</code> says that everything is clean. He goes to main, creates a branch <code>fix/phone</code>, corrects the number, commits, and has it published. That takes six minutes.</p>
<p>Then he goes back to his branch and types <code>git stash pop</code>. The three files are there again exactly as he left them, even the half written line in the middle.</p>
<p>Now imagine the same without the stash. He could have committed the broken state, with the danger that it goes along by accident. He could have undone his changes by hand and tried to remember them later. Or he could have asked the dentist to be patient until tomorrow. The stash is a small command, and it takes the fear out of being interrupted.</p>
<p>What Henrik did not do is let the board lie under the sofa. He took it out the same hour. When he looked at <code>git stash list</code> some months later while tidying up, he found two entries from the spring, both named &ldquo;WIP on main&rdquo;. He opened them with <code>git stash show -p</code>, could make nothing of them and deleted them. That is how most forgotten stashes end.</p>
''', kw=['git stash', 'stash pop', 'stash apply', 'stash list', 'stash -u', 'stash branch', 'git clean', 'clean -n'])

K.lesson('tags', 'Tags and version numbers', f'''
<h3>The brass plate on the wall</h3>
<p>At the harbour in Greifswald, as in many towns by the water, there are marks on house walls that say how high the water stood in a certain year. The water itself rises and falls every day. The mark does not move. That is precisely its use. If it moved along with the water, it would say nothing.</p>
<p>A branch is like the water level. It moves with every commit. A tag is the mark. It is a name for one single commit, and it stays there for ever. Teams put a tag on every state they deliver. If a customer reports a fault in version 1.4.2 half a year later, you can go to exactly that state with one command.</p>
{table(['Kind', 'Command', 'Stores', 'Use for'], [
    ['Lightweight', '<code>git tag v1.0.0</code>', 'Only a ref pointing at the commit', 'private or temporary marks'],
    ['Annotated', '<code>git tag -a v1.0.0 -m "Release 1.0.0"</code>', 'A tag object with tagger, date, message (and optional signature)', 'releases']])}
<p>Git knows two kinds. The lightweight one is only a name. The annotated one is an entry of its own that records who set it, when, and with what text. For something that you hand over to others, take the annotated one. It is as with a certificate: without a signature and a date it is only a piece of paper.</p>
{fxs(
    fx('Push tags', '<code>git push origin v1.0.0</code>, <code>git push --tags</code>', 'git push alone does not send tags. --follow-tags sends annotated tags that point at pushed commits.', key=True),
    fx('List and inspect', '<code>git tag -l "v1.*"</code>, <code>git show v1.0.0</code>, <code>git describe</code>', 'git describe names HEAD by the nearest tag, for example v1.0.0-3-g7c9e1d0 (3 commits after the tag).'),
    fx('Semantic versioning', 'MAJOR.MINOR.PATCH', 'MAJOR for breaking changes, MINOR for new backwards compatible features, PATCH for backwards compatible bug fixes.', key=True))}
<p>The first card hides a small trap that nearly everybody falls into. <code>git push</code> sends commits but no tags. You set the tag, push, and colleagues do not see it. You have to send it on its own. This is intended, because many people set tags as private notes, and these are not supposed to go out by accident.</p>
<h3>What the three numbers promise</h3>
<p>In <code>2.4.1</code> each of the three numbers has a meaning, and this agreement is called semantic versioning. Think of a plug.</p>
<p>The last number goes up when something was repaired. The plug fits as before, only the loose contact is gone. The middle one goes up when something new was added and everything old still works. There is now a second socket next to it. The first goes up when something changes on which others rely. The plug has a new shape, and whoever uses the old one has to rebuild.</p>
<p>So the numbers are a message to the people who use your work. From 2.4.1 to 2.4.2 they can update without thinking. From 2.x to 3.0 they should first read what is different. If somebody hides a breaking change behind a small number, they are not being modest. They are breaking a promise.</p>
{note('Moving a tag that others have fetched is like changing a published book\'s edition number. Do not do it. Make a new tag instead.', 'warn')}
<h3>A second example: the printing plates of the timetable</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Klagenfurt a small office produces the printed timetables for several bus companies. Anja Pichler sets a tag for every edition that goes to the printers, <code>summer-2026</code>, <code>winter-2026</code>. In November a passenger calls. In her timetable it says that the last bus leaves at 22:40, but it left at 22:10.</p>
<p>On main the time has long been different, because the work on the next edition has begun. So the question is not what the file says today. The question is what was printed in the summer. Anja types <code>git show summer-2026:line7.txt</code> and has the line in front of her. It said 22:40. The passenger was right, and the mistake was on the side of the bus company, which had changed the time without notice.</p>
<p>Without the tag she would have had to search for the commit that had been current on the day of printing. That works, but it means guessing. Between two commits on the same day there may be exactly the one difference that matters.</p>
''', kw=['git tag', 'annotated tag', 'lightweight tag', 'push tags', 'follow-tags', 'git describe', 'semantic versioning', 'semver'])

K.lesson('ignore', '.gitignore: keep junk out', f'''
<h3>What does not go into the removal van</h3>
<p>When moving house, the removal people pack everything that stands around. So you put a note on the things that should stay: the rubbish bags, the neighbour&rsquo;s ladder, and the folder with the bank documents that you will carry yourself. Without a note everything is taken along, for the removal people cannot know.</p>
<p><code>git add .</code> is such a removal firm. In a project there is a lot lying around that does not belong in the history. There are files that the program produces itself and that can be produced again at any time. There are packages from others that can be downloaded. There are logs. And there are secrets such as passwords. The file <code>.gitignore</code> is the collection of notes. Git reads it and leaves out what is listed there.</p>
{file('.gitignore', """# Python
__pycache__/
*.pyc
.venv/
# build output and test reports
dist/
reports/
# logs, but keep one example
*.log
!example.log
# secrets: only the file in the top folder
/.env""", {2: 'A trailing slash matches folders only, at any depth.', 3: 'A star matches any characters except a slash.', 10: 'A leading ! re-includes a file an earlier rule ignored. The last matching rule wins.', 12: 'A leading slash anchors the rule to the folder that holds this .gitignore.'}, lang='text')}
<p>Read the file with the notes next to it. Three signs carry nearly all of the meaning. A slash at the end means a folder. A slash at the beginning means only here, not deeper. An asterisk stands for any characters. In addition there is the exclamation mark, which makes an exception.</p>
<p>And one sentence decides in case of doubt: the last matching line wins. That is why the exception <code>!example.log</code> stands below <code>*.log</code> and not above it. The other way round it would have no effect.</p>
{viz('ignore')}
<p>This animation is a tester. In the first field stand the rules, in the second a list of paths, and for each path you see whether it is ignored and which line decided. Go through the suggestions one after the other. The third one shows the trap in which most people get caught: the folder <code>logs/</code> is ignored, and <code>!logs/keep.log</code> is supposed to bring one file back. It does not work.</p>
<p>The reason can be explained with the removal van. If the whole room is locked, nobody goes in, and the exception that hangs inside on a box is never read. The fourth suggestion shows the solution. You do not lock the room but only the boxes in it, with <code>logs/*</code>. Then Git goes in, and the exception is seen.</p>
{table(['Pattern', 'Matches'], [
    ['<code>*.log</code>', 'any .log file in any folder'],
    ['<code>/todo.txt</code>', 'only todo.txt next to the .gitignore'],
    ['<code>build/</code>', 'any folder called build, and everything inside'],
    ['<code>docs/**/*.pdf</code>', 'PDFs anywhere under docs'],
    ['<code>!keep.log</code>', 'brings keep.log back, unless its parent folder is ignored']])}
{fxs(fx('Why is this file ignored?', '<code>git check-ignore -v &lt;path&gt;</code>', 'Prints the .gitignore file, line number and pattern that matched.', key=True),
     fx('Already committed by mistake', '<code>git rm --cached &lt;file&gt;</code> then commit', '.gitignore only affects untracked files. A tracked file stays tracked until you remove it from the index.', key=True))}
<h3>Why a file still turns up</h3>
<p>The second card answers the most frequent question on this subject. "I have put the file in <code>.gitignore</code>, but Git still shows it." The reason is always the same. The file had already been committed before. The rules apply only to files that Git does not know yet. What is already in the van is not unloaded by a note on the door. You have to take it out yourself, with <code>git rm --cached</code>. The file stays on your disk, only Git forgets it.</p>
{note('If a secret was ever committed and pushed, removing it in a new commit is not enough: it is still in history. Treat it as leaked and rotate the password or key at once.', 'warn')}
<p>This warning is the most important one in the chapter. Think of the letterbox from the last chapter. A password that has been pushed has been read, and you have to assume this even if it was only there for a minute. There are programs that search public repositories for such things all day long. Deleting it does not help, because the old commit remains and others may have copied it. The only thing that helps is to make the password worthless by setting a new one.</p>
{deep('Other ignore files', '<p>.git/info/exclude works like .gitignore but is never shared. core.excludesFile (often ~/.config/git/ignore) holds personal patterns for every repository, a good place for .DS_Store or editor folders. Order of precedence: patterns on the command line, .gitignore files from the folder of the path up to the top, .git/info/exclude, then core.excludesFile.</p>')}
<p>The first sentence of this box is good for team peace. The <code>.gitignore</code> is for things that everybody has in this project. What only your own editor or your own system leaves behind belongs in your personal file. Otherwise the list grows with the habits of every person who has ever taken part.</p>
<h3>A second example: the folder that grew and grew</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A school in Pécs has a small robot club, and its programs lie in a common repository. After a year cloning takes four minutes. Bálint, who is fifteen, wants to know why. The programs together have perhaps two thousand lines.</p>
<p>He looks at which files are in the history and finds a folder called <code>build</code>. Each time somebody starts the robot program, the machine translates it and puts the result there, nine megabytes. Nobody had written the folder on the list, and so with every <code>git add .</code> it was taken along. In a year that made two hundred commits with it. Each contained a slightly different version of something the computer can produce in twelve seconds.</p>
<p>He writes <code>build/</code> into <code>.gitignore</code> and types <code>git rm -r --cached build</code>. From then on nothing more is added. The old weight, however, remains in the history, since the past commits still contain it. Taking it out of there would mean writing the whole history anew, and for a club in which twelve pupils have copies, that is not worth the effort.</p>
<p>So the best moment for the list is the first day. GitHub offers ready made lists for many languages when you create a repository, and with these you have the usual files covered before the first of them comes about.</p>
''', kw=['.gitignore', 'ignore pattern', 'negation', 'check-ignore', 'rm --cached', 'info/exclude', 'excludesFile', 'secrets'])

K.lesson('attrs', '.gitattributes, line endings and big files', f'''
<h3>Two ways of ending a line</h3>
<p>On old typewriters you needed two movements at the end of a line. The carriage went back to the left, and the paper moved up one line. When computers took this over, Windows kept both movements as two invisible characters, called CR and LF. Linux and macOS made do with one, LF.</p>
<p>You see nothing of this in the editor. Git does see it. If a colleague on Windows opens a file and their editor writes other line ends, then for Git every line is different. The diff shows eight hundred changed lines, though only one word was corrected. Nobody can check such a diff, and the smallest merge turns into a large conflict.</p>
{file('.gitattributes', """* text=auto
*.sh text eol=lf
*.bat text eol=crlf
*.png binary
*.psd filter=lfs diff=lfs merge=lfs -text""", {1: 'Let Git detect text files and store them with LF inside the repository.', 2: 'Shell scripts must keep LF even on Windows, or bash fails.', 4: 'binary means no line ending changes and no text diff.', 5: 'Written by git lfs track "*.psd": the content goes to Git LFS storage, the repository keeps a small pointer.'}, lang='text')}
<p>The file <code>.gitattributes</code> settles this for everyone. The first line is the most important one and often sufficient: text is stored with LF in the repository, no matter which system it comes from. The following lines are exceptions for files that need a certain form. A shell script with Windows line ends does not run on Linux, and the error message is puzzling, because it complains about something invisible.</p>
<p>The file is committed, and this is the advantage over a personal setting. A setting holds only for the person who made it. This rule comes along with every clone.</p>
<h3>A second example: three words and nine hundred lines</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A theatre group in Verona writes its plays in text files. Chiara works on a Mac, Lorenzo on Windows. Lorenzo corrects three words in the second act and pushes. Chiara wants to see which words. The diff shows nine hundred lines in red and the same nine hundred in green. She reads two pages and gives up.</p>
<p>She puts a <code>.gitattributes</code> with the single line <code>* text=auto</code> into the project and then types <code>git add --renormalize .</code>. This command goes once through all files and stores them with uniform line ends. It makes one large commit that contains nothing else, and she writes into the message that it only concerns the line ends. From then on Lorenzo&rsquo;s next correction shows exactly what it is, one line in red and one in green.</p>
<p>She did it on an evening on which nobody else had anything open. That was wise, because this one commit touches every line, and a branch that was running alongside would have clashed with it everywhere.</p>
<h3>Pictures, films and other heavy things</h3>
<p>The last line in the example is about big files. Remember that each clone contains the complete history. If a design file of 200 megabytes is changed ten times, every new colleague downloads up to two gigabytes on the first day, though they only need the newest version. Git also cannot compare such files in a sensible way.</p>
<p>Git LFS, short for large file storage, solves this with a cloakroom ticket. In the repository lies only a small text file with a number. The file itself lies in a separate store and is fetched when you need it, and only in the version you need.</p>
<p>A rule for this decision: text belongs in Git. Large files that are not text and that change often belong in LFS. And what a program can produce again belongs in neither of the two.</p>
{ladder(
    '<p>stash is a drawer for unfinished work, tags are name labels on finished versions, and .gitignore is a list of things that should never go in the box.</p>',
    '<p>A stash is stored as commits under refs/stash. Annotated tags are tag objects, lightweight tags are plain refs. .gitignore patterns follow the rules in gitignore(5), last match wins, and a file cannot be re-included if a parent folder is excluded.</p>',
    '<p>Line ending normalisation happens in the clean and smudge steps between the working tree and the index. Git LFS uses the same filter mechanism: clean replaces large content with a pointer file, smudge downloads it on checkout.</p>',
    '<p>Signed tags (git tag -s) and signed commits, now also with SSH keys, are part of software supply chain security. Projects such as Sigstore and reproducible builds aim to prove that a released artifact really came from a given tagged commit.</p>')}
<h3>A wrong belief: git stash and .gitignore are both for hiding things</h3>
<p>Both make something disappear from <code>git status</code>, and so they get mixed up. A stash takes away changes that you want back. An ignore rule leaves files that you never want to record. If you use the first for things like local settings, you lose them at the next tidying up. If you use the second for a half finished file, you forget that it exists, and at some point you wonder why the program runs on your computer and on no other.</p>
<h3>What you should take with you</h3>
<ul><li><code>git stash</code> puts unfinished work aside for a short time. For longer breaks a commit is better.</li><li>A tag is a name that stays with one commit. Tags have to be pushed on their own.</li><li>The three version numbers say: breaking, new, repaired.</li><li>In <code>.gitignore</code> the last matching line wins, and it only works for files that Git does not know yet.</li><li>A password that has been pushed has to be replaced, not deleted.</li></ul>
<p>Something for today: look at the list that <code>git status --ignored</code> prints in one of your projects. For each entry ask yourself whether it could be produced again. If there is one that could not, it is lying in the wrong place, and neither Git nor anybody else will ever bring it back.</p>
''', kw=['.gitattributes', 'line endings', 'CRLF', 'LF', 'text=auto', 'binary', 'Git LFS', 'signed tags'])

K.quiz('e', 'Which command saves your uncommitted changes and cleans the working tree?', ['git save', 'git stash', 'git clean', 'git reset'], 1, 'Drawer.', 'git stash puts changes on a stack.')
K.quiz('e', 'What is the difference between git stash pop and git stash apply?', ['None', 'pop also removes the stash from the list', 'apply removes it', 'pop only shows it'], 1, 'Pop takes it off.', 'apply keeps it for later use too.')
K.quiz('e', 'A tag is', ['A branch that moves', 'A fixed name for one commit', 'A remote', 'A commit message'], 1, 'Never moves.', 'Tags mark releases.')
K.quiz('m', 'Does git push send your tags?', ['Yes, always', 'No, use git push origin <tag> or --tags', 'Only annotated', 'Only on main'], 1, 'Separate.', 'Tags are pushed explicitly or with --follow-tags.')
K.quiz('m', 'You add secrets.env to .gitignore but git status still shows it modified. Why?', ['Bad pattern', 'It is already tracked, ignore rules only affect untracked files', 'Cache problem', 'Wrong folder'], 1, 'Tracked already.', 'git rm --cached secrets.env, then commit.')
K.quiz('m', 'Which pattern ignores a file named .env only in the top folder?', ['.env', '/.env', '**/.env', '.env/'], 1, 'Anchor.', 'A leading slash anchors the rule.')
K.quiz('m', 'Version 2.3.1 gets a backwards compatible new feature. The next version is', ['2.3.2', '2.4.0', '3.0.0', '2.4.1'], 1, 'MINOR.', 'MINOR goes up and PATCH resets to 0.')
K.quiz('h', 'logs/ is ignored and a later line says !logs/keep.log. Is logs/keep.log tracked?', ['Yes', 'No, a file cannot be re-included when its parent folder is excluded', 'Only on Windows', 'Only with -f'], 1, 'Parent trap.', 'Use logs/* then !logs/keep.log instead.')
K.quiz('h', 'Which command tells you which rule ignores a path?', ['git status --ignored', 'git check-ignore -v path', 'git ls-files', 'git log --ignored'], 1, '-v for verbose.', 'It prints the source file, line and pattern.')
K.quiz('x', 'A password was committed and pushed last week. What must happen first?', ['Delete the file in a new commit', 'Rotate (change) the password, because it is in history and may be copied', 'Add it to .gitignore', 'Force push'], 1, 'Assume leaked.', 'Rewriting history helps later, but clones and caches may already have it.')

K.calc('e', 'Starting at 1.4.2: a fix, then a feature, then a fix. What is the patch number?', '1', 'Feature resets patch.',
       ['fix: 1.4.3.', 'feature: 1.5.0.', eq('fix: 1.5.1, patch = 1')], check=1)
K.calc('e', 'You run git stash three times without popping. Which number n is the oldest, in stash@{n}?', '2', 'Newest is 0.',
       ['stash@{0} is the latest.', 'Three stashes: 0, 1, 2.', eq('Oldest is stash@{2}')], check=2)
K.calc('m', 'From 2.7.3 a breaking change ships. Write the new version as a number by removing the dots (for example 1.2.3 is 123).', '300', 'MAJOR up, others zero.',
       ['Breaking change: MAJOR goes from 2 to 3.', 'MINOR and PATCH reset to 0.', eq('3.0.0, written 300')], check=300)
K.calc('m', 'git describe prints v2.1.0-5-g3f2a9c1. How many commits is HEAD past the tag?', '5', 'The middle number.',
       ['Format: tag, count, g plus short id.', 'Count = 5.', eq('5 commits after v2.1.0')], check=5)
K.calc('h', 'Rules: *.log, !keep.log. Paths: a.log, keep.log, x/keep.log, b.txt. How many are ignored?', '1', 'keep.log is re-included at any depth.',
       ['a.log matches *.log: ignored.', 'keep.log and x/keep.log match !keep.log last: tracked.', eq('b.txt matches nothing: so 1 ignored')], check=1)
K.calc('h', 'Rules: build/ then !build/keep.txt. Paths: build/a.o, build/keep.txt. How many are ignored?', '2', 'Parent folder trap.',
       ['build/ ignores the folder.', 'A file inside an ignored folder cannot be re-included.', eq('Both ignored: 2')], check=2)

K.must('Stash', 'git stash (-u for untracked), stash list, pop (apply and drop), apply (keep), stash branch. A WIP commit is often safer.')
K.must('Tags', 'Lightweight = plain ref, annotated (-a -m) = tag object for releases. Push with git push origin <tag> or --tags. Never move a shared tag.')
K.must('Semver', 'MAJOR.MINOR.PATCH: breaking, feature, fix. Lower parts reset to 0.')
K.must('.gitignore', 'Last match wins, ! re-includes, leading / anchors, trailing / means folder, no re-include inside an ignored folder. check-ignore -v explains.')
K.must('Tracked stays tracked', 'Ignore rules do not untrack files: git rm --cached. A committed secret is leaked: rotate it.')

T = K.topic(
    slug='stash-tags-ignore', topic='stash-tags-ignore', step=(3, 'Undo, stash, tags and ignore rules', 'git-undo', 'Undo safely at every level, rescue lost commits, park work in the stash, mark releases with tags and keep junk out with .gitignore.', 'Intermediate'),
    title='Stash, tags, .gitignore and .gitattributes', short='Stash, tags, ignore', badge='3.2', minutes=45, added='2026-11-02',
    lead='Park unfinished work, mark releases with version tags, keep build output and secrets out of the repository, and stop line ending noise.',
    desc='git stash push, pop, apply and branch, git clean, lightweight and annotated tags, pushing tags, git describe, semantic versioning, .gitignore patterns and precedence, check-ignore, rm --cached, .gitattributes, line endings and Git LFS.',
    summary='Stash, clean, tags and semantic versions, .gitignore patterns and traps, line endings and Git LFS.',
    keywords=['git stash', 'git tag', 'semver', 'gitignore', 'check-ignore', 'gitattributes', 'line endings', 'git lfs'],
    recap='<p>Stash parks work, tags mark releases, .gitignore keeps untracked junk out, and .gitattributes keeps line endings and big files sane.</p>')
