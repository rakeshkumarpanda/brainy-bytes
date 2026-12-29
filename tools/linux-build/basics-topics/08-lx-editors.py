# Foundations 3.2: editing text in the terminal. nano and vim, choosing the default editor, small edits without an
# editor. Sources: GNU nano manual and nano(1) (version 7.2 key list, ^O ^X ^K ^U ^W M-U M-E ^_), vim(1),
# Vim :help (modes, motions, operators, :w :q :q! :wq ZZ, vimtutor), Debian select-editor(1) and
# update-alternatives(1), sudoedit in sudo(8), git-var(1) for GIT_EDITOR, VISUAL and EDITOR order.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable

K = Kit()

K.lesson('nano', 'nano: the friendly editor', f'''
<h3>A pencil in the middle of nowhere</h3>
<p>You are on a walk, far from your desk with the good pens, the ruler and the lamp. You want to correct something on your map. In your jacket pocket there is a stump of pencil. It is not beautiful, and it can do little. But it is there, and it writes.</p>
<p>On a Linux server there is no mouse, no windows and no Word. You are connected to it through a line of text. If something has to be changed in a settings file, you need an editor that manages in this one window. The simplest is called nano. It is the stump of pencil, and it is in almost every jacket.</p>
{sample('What nano looks like', 'nano notes.txt', """  GNU nano 7.2                       notes.txt
Buy milk
Call grandma
Finish the Linux lesson


                             [ Read 3 lines ]
^G Help      ^O Write Out ^W Where Is  ^K Cut       ^T Execute   ^C Location
^X Exit      ^R Read File ^\\ Replace   ^U Paste     ^J Justify   ^/ Go To Line""", note='The two bottom rows are the shortcut list. The exact list changes a little between nano versions.')}
<p>You type, and the text appears. You move with the arrow keys. Backspace deletes. So far nothing is new. Only the menu is unfamiliar, since there are no buttons that can be clicked. It is at the bottom, in two lines, and it is always visible. The little roof <code>^</code> means the Ctrl key. <code>^X Exit</code> therefore means: Ctrl and X together to leave.</p>
{cmdtable([
    ('Ctrl+O, Enter', 'Write out (save) the file, Enter accepts the file name', '^O'),
    ('Ctrl+X', 'Exit. If there are unsaved changes nano asks Y or N first', '^X'),
    ('Ctrl+K', 'Cut the current line', '^K'),
    ('Ctrl+U', 'Paste the lines you cut', '^U'),
    ('Ctrl+W', 'Search for text (Where Is)', '^W'),
    ('Alt+U and Alt+E', 'Undo and redo', 'M-U'),
    ('Ctrl+G', 'Help with every shortcut', '^G'),
    ('nano +12 FILE', 'Open the file with the cursor on line 12', 'nano +12 app.conf')], head=('Keys', 'What it does', 'Shown as'))}
<p>For the beginning three are enough. Ctrl O writes the file to the disk. nano calls this &ldquo;write out&rdquo;, hence the O. Ctrl X leaves. If you have forgotten to save, it asks. Ctrl W searches, because the menu says &ldquo;Where is&rdquo;.</p>
<p>With two others you can move whole lines. Ctrl K cuts out the line in which the cursor is standing. Ctrl U puts it in again elsewhere. If you press Ctrl K three times in a row, you have three lines in your hand.</p>
<p>If nano ever says in the middle of the bottom line &ldquo;File is unwritable&rdquo; or refuses when saving, you have opened a file that does not belong to you. You can type for as long as you like, and it will never get to the disk. So leave with Ctrl X, answer with N, and think about whether you are really supposed to change this file. If so, there is a right way for it, and it comes in the third lesson.</p>
{steps('Edit a file with nano', [
    'Open it: <code>nano notes.txt</code>.',
    'Move with the arrow keys and type your change.',
    'Press Ctrl+O, check the file name at the bottom, press Enter.',
    'Press Ctrl+X to leave.'])}
<p>Two small helpers for settings files. <code>nano +12 app.conf</code> opens the file with the cursor in line 12. Error messages often name a line, &ldquo;syntax error in line 12&rdquo;, and then you are standing directly in front of it. And with Alt and U you undo the last step, with Alt and E you bring it back. On some terminals the Alt key does not arrive. Then press Esc briefly, let it go, and press the letter.</p>
<p>nano has existed since 1999. It arose as a free version of an older editor called Pico. On Ubuntu and many others it is already there. If you ever have to change something quickly on a strange computer and somebody is standing behind you, take nano. Nobody will laugh, and you will get out again.</p>
''', kw=['nano', 'Ctrl+O', 'Ctrl+X', 'write out', 'cut paste line', 'terminal editor', 'Pico'])

K.lesson('vim', 'vim: the editor with modes', f'''
<h3>The typewriter with a lever</h3>
<p>Imagine a typewriter with a lever at the side. If the lever is up, everything is as usual. You press the letter d, and a d is on the paper. If the lever is down, the same keys do something quite different. Now d means &ldquo;delete&rdquo;, w means &ldquo;word&rdquo;, and if you press both one after the other, a word has disappeared.</p>
<p>Anybody who does not know about the lever sits down at it, types their name, and watches in horror as three lines are deleted, one is moved, and at the end the machine beeps. This is just how it is for nearly everybody the first time with vim.</p>
<p>The lever is called a mode. When vim starts, the lever is down. This is the Normal mode, in which keys are commands. With <code>i</code> you move it up, into Insert mode, and then you write. With <code>Esc</code> it goes down again.</p>
{fxs(fx('Normal', 'the starting mode', 'Keys move the cursor and change text. Esc always brings you back here.', key=True),
     fx('Insert', 'typing text', 'Enter with i, a, A, o or O. The bottom line shows -- INSERT --.'),
     fx('Command line', 'starts with :', ':w saves, :q quits, :wq saves and quits, :q! quits without saving.', key=True),
     fx('Visual', 'selecting', 'v selects characters, V whole lines. Then d deletes or y copies the selection.'))}
<p>The reason for this strange idea lies in the past. Bill Joy wrote the forerunner vi in 1976 at the University of California. He was working from home, over a telephone line that transmitted so slowly that you could watch the letters arrive. Each key saved was worth something. In 1991 Bram Moolenaar published an improved version, vi improved, and looked after it for more than thirty years.</p>
{play('lx-vim')}
<p>Work through the animation slowly, and at every step look at the mode first and then at the key. You can type your own keys there too, with <code>&lt;Esc&gt;</code> for the escape key, for example <code>j dd p</code>, which swaps two lines. The same letter has two meanings, depending on which mode it falls into. If you have understood this, you have understood vim. Everything else is vocabulary.</p>
{cmdtable([
    ('h j k l', 'Left, down, up, right (the arrow keys work too)', 'jjj'),
    ('w and b', 'Next word, back one word', 'w'),
    ('0 and $', 'Start and end of the line', '$'),
    ('gg and G', 'First line and last line. 12G goes to line 12', 'G'),
    ('i a A o O', 'Insert before, append after, append at line end, open line below, open line above', 'o'),
    ('x', 'Delete the character under the cursor', 'x'),
    ('dd and yy', 'Delete (cut) a line, yank (copy) a line', 'dd'),
    ('p and P', 'Paste after or before the cursor', 'p'),
    ('u and Ctrl+R', 'Undo and redo', 'u'),
    ('/word, n, N', 'Search forwards, next match, previous match', '/ERROR'),
    (':%s/old/new/g', 'Replace every old with new in the whole file', ':%s/http/https/g'),
    (':w :q :wq :q!', 'Save, quit, save and quit, quit and discard changes', ':wq')], head=('In Normal mode', 'What it does', 'Example'))}
<p>This is a long list, and it would be a mistake to learn it today. Take five things from it, and with these you can survive in vim:</p>
<ul><li><code>i</code> begins writing.</li><li><code>Esc</code> stops writing. If you do not know which mode you are in, press it twice.</li><li><code>:wq</code> saves and leaves.</li><li><code>:q!</code> leaves without saving. This is the emergency exit.</li><li><code>u</code> undoes the last step.</li></ul>
<p>Here is a complete round trip on foot, so that you have done it once in your head. You type <code>vim notes.txt</code>. The lever is down. You press <code>j</code> and go one line lower. You press <code>o</code>, and vim opens a new line below it and moves the lever up at the same time. At the bottom it now says INSERT. You write &ldquo;Buy stamps&rdquo;. You press <code>Esc</code>, and the word INSERT disappears. You type a colon, and the cursor jumps to the bottom line. You write <code>wq</code> and press Enter. The file is saved, and you are back in the shell. Seven steps, and only one of them was writing.</p>
<p>A question on the internet, how to get out of vim, has been read millions of times. Now you know the answer, and you even know why it is so difficult: people were typing words while the lever was down.</p>
{note('Stuck in vim with keys doing strange things? Press Esc two times, then type <code>:q!</code> and Enter to leave without saving. Run <code>vimtutor</code> for a free 30 minute lesson inside vim itself.', 'tip')}
{deep('Why vim keys combine like words', '<p>Most Normal mode commands are an <b>operator</b> followed by a <b>motion</b>. d is delete, c is change, y is yank. w is a word, $ is the end of the line, G is the end of the file. So dw deletes a word, d$ deletes to the end of the line, yG copies everything to the end of the file and cw changes a word. A number repeats: 3dd deletes three lines. Once you know 5 operators and 10 motions you have 50 commands without learning each one.</p>')}
<p>This box shows why some people never want to give it up. vim has a small language with verbs and nouns. <code>d</code> is a verb, delete. <code>w</code> is a noun, word. <code>dw</code> is a sentence. If you learn a new verb, you can immediately combine it with all the nouns that you already know. <code>c</code> is change, so <code>cw</code> changes a word and <code>c$</code> changes everything to the end of the line. After half an hour of practice your fingers speak in sentences.</p>
''', kw=['vim', 'vi', 'Normal mode', 'Insert mode', ':wq', ':q!', 'dd', 'yy', 'how to exit vim', 'vimtutor', 'operator motion'])

K.lesson('choose', 'Choosing an editor and editing without one', f'''
<h3>Which pen lies in the drawer</h3>
<p>In an office a colleague puts a form in front of you and says: &ldquo;Please add something.&rdquo; They do not give you a pen. They assume that you have one of your own.</p>
<p>Some Linux commands behave like this. If you make a commit with Git without a message, or enter something in the timetable for automatic tasks, an editor suddenly opens. Which one it is depends on what you have put into your drawer. The drawer is a variable called <code>EDITOR</code>. If it is empty, you get the one that is usual on this system, and that is how many people have ended up in vim against their will.</p>
{cmdtable([
    ('export EDITOR=nano', 'Use nano from now on in this shell (add it to ~/.bashrc to keep it)', 'export EDITOR=vim'),
    ('select-editor', 'Debian and Ubuntu: pick your editor from a numbered list', 'select-editor'),
    ('sudoedit FILE', 'Edit a root owned file safely: your editor works on a copy, sudo writes it back', 'sudoedit /etc/hosts'),
    ('vim -R FILE or view FILE', 'Open read only, so you cannot change it by accident', 'view /etc/fstab')])}
<p>With <code>export EDITOR=nano</code> you decide for this window. If the line is in your file <code>~/.bashrc</code>, it applies for ever. This is one of the first settings that you should make on a new computer.</p>
<p><code>sudoedit</code> deserves a second glance. You want to change a file that belongs to root. You could type <code>sudo nano /etc/hosts</code>. Then a whole editor runs with all the rights of root, and everything that you do in it, too. <code>sudoedit</code> is more careful. It makes a copy, lets you work on it with your own rights, and only puts the finished result back as root. So only the smallest part is done with the big key.</p>
{note('Never edit /etc/sudoers with a normal editor. Use <code>visudo</code>, which checks the file before saving. A typing mistake in that file can stop sudo working for everyone.', 'warn')}
<p>This note has a serious background. The file <code>/etc/sudoers</code> lays down who may become root. If there is a typing error in it, <code>sudo</code> refuses to work at all, for everybody. And you would need <code>sudo</code> in order to repair the error. <code>visudo</code> checks beforehand and does not let you save anything broken. It is the parachute that opens before you jump.</p>
<p>And what if you only want to look and are afraid of changing something by accident. For this <code>view</code> is good. It is vim in which the pen is locked away. Or you simply take <code>less</code> from the last chapter. As a rule of thumb: only open an editor when you want to change something. For reading there is something better, and nobody has ever broken a settings file with <code>less</code>.</p>
<h3>Often you do not need a pen at all</h3>
<p>If you want to write only one line at the end of a shopping list, you do not have to sit down at the desk. You scribble it on in passing.</p>
{run('Small edits without opening an editor', """echo "Water the plants" >> notes.txt
cat notes.txt
cat > shopping.txt << 'END'
milk
eggs
bread
END
cat shopping.txt
vim -Es -u NONE -c '%s/milk/oat milk/' -c 'wq' shopping.txt
cat shopping.txt""", note='&gt;&gt; adds a line at the end of a file, and cat with a here document writes several lines at once. Both are explained fully in Shell Power Tools. The vim line runs vim with no screen: it replaces milk with oat milk and saves, which is handy in scripts.')}
<p>The first line hangs a sentence onto the end of a file. The two arrows <code>&gt;&gt;</code> mean add. Be careful: with a single arrow <code>&gt;</code> everything that was there before would be gone. The block with <code>cat</code> and <code>END</code> writes several lines at once. And in the last line vim even works without a screen, changes a word and closes itself again. You will find such things in scripts.</p>
<p>All three are explained more precisely in the next part. Here it is enough to see that there is a way without opening anything.</p>
{lab('Edit files the shell way', [
    ('Add the line <code>Water the plants</code> to the end of <code>notes.txt</code>.', 'echo "Water the plants" >> notes.txt', [{'has': ['notes.txt', 'Water the plants']}, {'has': ['notes.txt', 'Buy milk']}]),
    ('Create <code>todo.txt</code> containing the single line <code>learn vim</code>.', 'echo "learn vim" > todo.txt', [{'has': ['todo.txt', 'learn vim']}, {'lines': ['todo.txt', 1]}]),
    ('Write a three line file <code>list.txt</code> (milk, eggs, bread) with cat and a here document.', "cat > list.txt << 'END'\nmilk\neggs\nbread\nEND", [{'lines': ['list.txt', 3]}, {'has': ['list.txt', 'eggs']}]),
    ('Make vim your default editor for this shell.', 'export EDITOR=vim', [{'env': ['EDITOR', 'vim']}]),
    ('Check the result by printing the variable.', 'echo $EDITOR', [{'out': '^vim$'}])])}
<h3>A second example: the change on a Friday</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Trogir a boat hire company has a small server. Its opening hours are in a settings file. On Friday afternoon Josip is supposed to change them from 18 to 20 o&rsquo;clock. He opens the file with an editor, changes the number, saves, and goes home.</p>
<p>On Saturday morning the website is down. He had changed the right number. But when he was scrolling he had touched a key, and in line 3 there was now a stray <code>x</code>. The program did not notice until it was restarted at night.</p>
<p>On Monday he and his colleague agree on three steps, and since then they have been on a note beside the screen. First a copy: <code>cp settings.conf settings.conf.old</code>. Then make the change. And then, before anybody goes home, <code>diff settings.conf.old settings.conf</code>. This comparison shows every line that is different. If it shows one more than you intended, you have found the stray <code>x</code>.</p>
<p>This takes twenty seconds. The editor is not important here. It does not matter whether you write with nano, with vim, or with a fountain pen. What counts is that you look afterwards at what you have changed, and not only at what you meant to change.</p>
''', kw=['EDITOR', 'VISUAL', 'select-editor', 'sudoedit', 'visudo', 'here document', 'append line', 'vim -Es', 'view'])

K.lesson('levels', 'Editors from school to research', f'''
<h3>You are writing on a copy</h3>
<p>It is easy to believe that you are writing directly on the paper while you work in an editor. In fact the editor has read the file, made a copy in memory, and you are scribbling on the copy. Only when you save is it written back.</p>
<p>This explains two everyday things. If you leave without saving, nothing has happened, and in an emergency this is your salvation. And if the connection breaks off, your work would be gone. For this vim has a safety net. While you type, it writes a second file beside it, with the ending <code>.swp</code>. If you open the file again after a crash, it asks whether it should bring back what was lost. If you ever see such a file, somebody was interrupted here, or somebody is working on it at this moment.</p>
{ladder(
    '<p>nano is the easy editor: type, Ctrl+O to save, Ctrl+X to exit. vim has modes: i to type, Esc to stop typing, :wq to save and quit, :q! to quit without saving.</p>',
    '<p>Terminal editors read the file into a buffer, let you change it, and write the buffer back on save. vim is modal and composes operators (d, c, y) with motions (w, $, G, text objects such as iw). Programs pick an editor from VISUAL, then EDITOR, and Debian also offers the sensible-editor command.</p>',
    '<p>Editors draw the screen through terminal escape codes described by the terminfo database (TERM). Safe saving writes a new file and renames it over the old one, or writes in place with a backup, which vim controls with the backupcopy option. vim keeps a swap file (.notes.txt.swp) so a crash or a lost SSH connection does not lose work, and warns when another vim already edits the same file.</p>',
    '<p>Text editors are a research subject in human computer interaction, from studies of modal versus modeless editing (Larry Tesler argued against modes at Xerox PARC in the 1970s) to the data structures that hold the text, such as gap buffers, piece tables and ropes, and to CRDTs that let several people edit the same file at once without a central server.</p>')}
{scene('the lost SSH session', '<p>An admin edits /etc/nginx/nginx.conf in vim over a slow connection and the session drops. On logging back in, vim says a swap file .nginx.conf.swp exists. Pressing R recovers the unsaved changes, and after checking them the admin deletes the swap file. nano saves a similar emergency copy named nginx.conf.save.</p>')}
<p>There is a long quarrel about whether a lever is a good idea at all. Larry Tesler, who helped to develop modern user interfaces at Xerox, was firmly against it. A key should always do the same thing, he said, because otherwise people make mistakes. Those who use vim answer that you make mistakes for a week and are quicker for thirty years. Both are right. On the telephone in your pocket the first view has won. On servers the second is still alive, because there the hands stay on the keyboard anyway.</p>
<h3>A wrong belief: professionals use vim</h3>
<p>Some do. Others use nano, or Emacs, or connect a comfortable editor on their laptop to the server. The choice says nothing about what somebody can do. There is only one good reason for everybody to learn the five commands from the second lesson: one day you will sit in front of a computer on which there is nothing but vi. Rescue systems and very small containers are often like that. Then it is not about taste, but about whether you can change the one line and get out again.</p>
<h3>What you should take with you</h3>
<ul><li>nano: just type, Ctrl O saves, Ctrl X leaves. The menu is at the bottom.</li><li>vim has modes. <code>i</code> for writing, <code>Esc</code> back, <code>:wq</code> with saving, <code>:q!</code> without.</li><li><code>EDITOR</code> decides which editor other programs open for you.</li><li>For files of root use <code>sudoedit</code>, for the rules of sudo only ever <code>visudo</code>.</li><li>Before a change make a copy, afterwards look at the <code>diff</code>.</li></ul>
<p>Something for today: open the same file once with nano and once with vim, add a line each time, save, and leave. If you got stuck in vim, that is no failure. Press <code>Esc</code> twice, type <code>:q!</code>, and try again. After the third time you will never again be afraid of it.</p>
''', kw=['buffer', 'terminfo', 'swap file', 'recovery', 'modal editing', 'piece table', 'rope', 'CRDT'])

K.quiz('e', 'In nano, which keys save the file?', ['Ctrl+S', 'Ctrl+O then Enter', 'Ctrl+X', 'Esc :w'], 1, 'Write Out.', 'Ctrl+O writes out the file, Enter accepts the name.')
K.quiz('e', 'In vim, which key starts typing text before the cursor?', ['i', 'x', 'q', 'd'], 0, 'Insert.', 'i enters Insert mode.')
K.quiz('e', 'How do you quit vim without saving?', [':wq', ':q!', 'Ctrl+X', 'exit'], 1, 'Force quit.', ':q! quits and discards changes.')
K.quiz('e', 'What does ^X mean in the nano shortcut list?', ['The X key twice', 'Ctrl+X', 'Shift+X', 'Alt+X'], 1, 'The hat is Ctrl.', '^ stands for the Ctrl key, M- for Alt.')
K.quiz('m', 'In vim Normal mode, what does dd do?', ['Duplicates a line', 'Deletes (cuts) the current line', 'Moves down', 'Saves'], 1, 'Delete line.', 'dd deletes the line into the register, p pastes it.')
K.quiz('m', 'You typed :wq but the text ":wq" appeared in your file. What happened?', ['vim is broken', 'You were still in Insert mode, press Esc first', 'The file is read only', 'You need sudo'], 1, 'Modes.', 'Commands work only after Esc returns you to Normal mode.')
K.quiz('m', 'Which variable do programs such as crontab -e check to choose your editor?', ['SHELL', 'EDITOR (after VISUAL)', 'TERM', 'PATH'], 1, 'Editor variable.', 'Programs check VISUAL, then EDITOR.')
K.quiz('m', 'Which vim command replaces every "http" with "https" in the whole file?', ['/http/https', ':%s/http/https/g', ':r http https', 'cw https'], 1, 'Substitute on every line.', '% means all lines, s substitute, g every match in a line.')
K.quiz('m', 'What is the safe way to edit /etc/sudoers?', ['nano /etc/sudoers', 'visudo', 'echo >> /etc/sudoers', 'chmod 777 /etc/sudoers'], 1, 'It checks before saving.', 'visudo checks the syntax so a mistake cannot lock you out.')
K.quiz('h', 'What does d$ do in vim?', ['Deletes the whole file', 'Deletes from the cursor to the end of the line', 'Deletes the last line', 'Saves and quits'], 1, 'Operator plus motion.', 'd is delete, $ is the end of the line.')
K.quiz('h', 'vim says a swap file .app.conf.swp exists. What is the most likely cause?', ['The file is a virus', 'An earlier vim session on this file crashed or is still open', 'The disk is full', 'The file is binary'], 1, 'Crash protection.', 'vim keeps a swap file while editing and leaves it behind after a crash.')
K.quiz('h', 'Why do sysadmins learn vi even if they prefer nano?', ['vi is faster to install', 'vi or vim is present on almost every Unix system, even minimal ones', 'nano cannot save', 'vi has a mouse'], 1, 'Always there.', 'vi is part of the POSIX standard, so it is installed on nearly every Unix-like system.')
K.quiz('x', 'In vim, what does 3dw do?', ['Deletes 3 lines', 'Deletes 3 words', 'Moves 3 words', 'Copies 3 words'], 1, 'Count, operator, motion.', 'A count repeats the operator and motion: three words are deleted.')

K.calc('e', 'In vim you press dd on line 4 of a 10 line file. How many lines are left?', '9', 'One line removed.', ['Start: 10 lines.', 'dd removes 1.', eq('10 − 1 = 9')], check=9)
K.calc('e', 'You yank one line with yy and press p three times. How many new lines appear?', '3', 'Each p pastes once.', ['The register holds 1 line.', 'p is pressed 3 times.', eq('1 × 3 = 3 new lines')], check=3)
K.calc('m', 'A file has 120 lines. You are on line 1. What count do you type before G to land on line 87?', '87', 'nG goes to line n.', ['G alone goes to the last line.', 'A number before G names the line.', eq('87G')], check=87)
K.calc('m', 'You run 5dd on line 3 of a 20 line file. How many lines does the file have afterwards?', '15', 'A count repeats dd.', ['5dd deletes lines 3 to 7.', 'Lines removed: 5.', eq('20 − 5 = 15')], check=15)
K.calc('m', 'With 5 operators (d c y > <) and 8 motions (w b e $ 0 G gg }), how many operator plus motion pairs are there?', '40', 'Every operator with every motion.', ['Operators: 5.', 'Motions: 8.', eq('5 × 8 = 40 commands')], check=40)
K.calc('h', 'You save a 2 MB file over SSH at 250 KB per second upload speed for a remote editor that sends the whole file. About how many seconds does each save take?', '8', 'Size over speed, 1 MB = 1000 KB here.', ['Size: 2 MB = 2000 KB.', 'Speed: 250 KB per second.', eq('2000 ÷ 250 = 8 seconds')], check=8)

K.must('nano', 'Type to edit. Ctrl+O and Enter saves, Ctrl+X exits, Ctrl+K cuts a line, Ctrl+U pastes, Ctrl+W searches.')
K.must('vim modes', 'Normal for commands, Insert (i a o) for typing, Esc to go back, : for the command line.')
K.must('vim survival', ':w save, :q quit, :wq save and quit, :q! quit without saving. When lost, Esc Esc then :q!.')
K.must('vim editing', 'x, dd, yy, p, u, /word, :%s/old/new/g. Operators plus motions: dw, d$, cw. Learn with vimtutor.')
K.must('Editor choice', 'Programs use VISUAL then EDITOR. Use visudo for sudoers and sudoedit for root files. &gt;&gt; and here documents edit without an editor.')

T = K.topic(
    slug='editors', topic='editors',
    step=(3, 'Permissions and editing', 'lx-basics-3', 'Who may read, change or run each file, and how to edit text in the terminal with nano and vim.', 'Beginner'),
    title='Editing text: nano and vim', short='nano and vim', badge='3.2', minutes=35, added='2026-11-23',
    lead='Edit files inside the terminal: nano for quick friendly changes, vim for speed once you know its modes, and how to choose your default editor and make small edits without opening one.',
    desc='nano keys (write out, exit, cut, paste, search, undo), vim modes, motions, operators, search and replace, saving and quitting, vimtutor, VISUAL and EDITOR, select-editor, sudoedit, visudo, swap files and recovery.',
    summary='nano, vim modes and keys, :wq and :q!, EDITOR, visudo and sudoedit.',
    keywords=['nano', 'vim', 'vi', 'exit vim', ':wq', 'editor', 'EDITOR variable', 'visudo', 'sudoedit', 'vimtutor'],
    recap='<p>nano for easy edits, vim with Normal and Insert modes, :wq to save and quit, :q! to escape, EDITOR to choose, and visudo for sudoers.</p>')
