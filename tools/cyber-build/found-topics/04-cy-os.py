# Foundations 2.1: operating systems for security. Checked against the Linux man pages chmod(1), umask(2), open(2),
# path_resolution(7), passwd(5) and shadow(5), Microsoft Learn (security identifiers, access control lists and the
# order of ACEs in a DACL, User Account Control, audit events 4624, 4625, 4672, 4688, 4720, 4740 and 1102), the Intel
# 64 and IA-32 Software Developer's Manual vol. 3 (privilege levels) and Silberschatz, Galvin and Gagne, Operating
# System Concepts (10th edition).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-os')
K = Kit()

K.code('octal_perms', r'''
# Turn an octal mode such as 754 into the rwx letters that ls -l shows
def letters(digit):
    out = ""
    out = out + ("r" if digit & 4 else "-")    # read is worth 4
    out = out + ("w" if digit & 2 else "-")    # write is worth 2
    out = out + ("x" if digit & 1 else "-")    # execute is worth 1
    return out

for mode in ["754", "644", "600", "777"]:
    text = ""
    for ch in mode:
        text = text + letters(int(ch))
    print(mode, "->", text)

# And back: rwxr-xr-- to octal
def to_octal(text):
    value = {"r": 4, "w": 2, "x": 1, "-": 0}
    result = ""
    for start in [0, 3, 6]:
        total = 0
        for ch in text[start:start + 3]:
            total = total + value[ch]
        result = result + str(total)
    return result

print("rwxr-xr-- ->", to_octal("rwxr-xr--"))
print("rw-r----- ->", to_octal("rw-r-----"))
''')

K.code('umask_calc', r'''
# New files start from 666 (rw for all) and new folders from 777, then the umask REMOVES bits
def apply_umask(start, umask):
    return start & ~umask          # keep only the bits that the umask does not block

for umask in [0o022, 0o027, 0o077]:
    file_mode = apply_umask(0o666, umask)
    dir_mode = apply_umask(0o777, umask)
    print("umask", format(umask, "03o"), "-> new file", format(file_mode, "03o"), " new folder", format(dir_mode, "03o"))
''')

K.code('access_check', r'''
# How the Linux kernel decides: owner first, then group, then other. Only the FIRST class that matches is used.
def can_access(user, user_groups, owner, group, mode, want):
    bit = {"read": 4, "write": 2, "execute": 1}[want]
    if user == "root":
        if want == "execute":
            return (mode & 0o111) != 0      # root still needs some execute bit to run a file
        return True                         # root skips read and write checks
    if user == owner:
        digit = (mode >> 6) & 7
    elif group in user_groups:
        digit = (mode >> 3) & 7
    else:
        digit = mode & 7
    return (digit & bit) != 0

print(can_access("riya", ["staff"], "riya", "staff", 0o754, "write"))   # owner digit 7: True
print(can_access("amit", ["staff"], "riya", "staff", 0o754, "write"))   # group digit 5: False
print(can_access("amit", ["staff"], "riya", "staff", 0o604, "read"))    # group digit 0: False, even though other may read
print(can_access("root", [], "riya", "staff", 0o600, "read"))           # root: True
''')

K.code('passwd_check', r'''
# Audit a copy of /etc/passwd: every account with user id 0 has full root power
passwd = """root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
riya:x:1000:1000:Riya:/home/riya:/bin/bash
backup:x:0:0:old backup job:/var/backups:/bin/bash
www-data:x:33:33:web server:/var/www:/usr/sbin/nologin"""

for line in passwd.split("\n"):
    name, password, uid, gid, comment, home, shell = line.split(":")
    if uid == "0":
        warning = "  <-- root power" if name != "root" else ""
        print("uid 0:", name + warning)
    if not shell.endswith("nologin") and int(uid) >= 1000:
        print("person who can log in:", name)
''')

K.code('failed_logins', r'''
# Windows writes event 4625 for every failed logon. Many failures for one account in a short time look like guessing.
events = [
    ("09:00:01", 4625, "admin"), ("09:00:02", 4625, "admin"), ("09:00:03", 4625, "admin"),
    ("09:00:04", 4625, "admin"), ("09:00:05", 4625, "admin"), ("09:00:09", 4624, "admin"),
    ("09:10:00", 4625, "riya"), ("09:12:30", 4624, "riya"),
]

failures = {}
for time, event_id, account in events:
    if event_id == 4625:
        failures[account] = failures.get(account, 0) + 1

limit = 5
for account, count in failures.items():
    if count >= limit:
        print(account, "had", count, "failed logons: possible password guessing")
    else:
        print(account, "had", count, "failed logon(s): normal")

# A failure burst followed by a success (4624) is the worst sign: the guess may have worked
for i in range(1, len(events)):
    if events[i][1] == 4624 and events[i - 1][1] == 4625 and failures.get(events[i][2], 0) >= limit:
        print("ALERT: success after many failures for", events[i][2], "at", events[i][0])
''')

K.code('suid_audit', r'''
# Find files with the setuid bit (octal 4000). A setuid program runs with its OWNER's rights.
files_found = [
    ("/usr/bin/passwd", "root", 0o4755),
    ("/usr/bin/sudo", "root", 0o4755),
    ("/home/riya/tool", "riya", 0o0755),
    ("/opt/backup/run.sh", "root", 0o4777),
    ("/usr/bin/ls", "root", 0o0755),
]

expected = ["/usr/bin/passwd", "/usr/bin/sudo"]
for path, owner, mode in files_found:
    if mode & 0o4000:
        risky = ""
        if mode & 0o002:
            risky = " and ANYONE can change it: a user could put their own code here and run it as root"
        elif path not in expected:
            risky = " (unexpected, check why)"
        print("setuid", format(mode, "04o"), owner, path + risky)
''')

K.lesson('idea', 'What an operating system does for security', f'''
<h3>The hotel with one reception</h3>
<p>In a hotel 80 guests live next door to one another who do not know each other. No one can simply walk into somebody else&rsquo;s room. No one can go into the kitchen and turn on the gas. If you want something, a towel, your key, a late breakfast, you go to the reception. There someone looks at who you are and whether you may have it. Then they do it for you.</p>
<p>It would be quicker if everybody could fetch things themselves. It would also be the end of the hotel.</p>
<p>A computer is such a hotel. The guests are the programs. The reception is the kernel, the innermost part of the operating system.</p>
{wwh('An <b>operating system</b> (OS) shares the computer’s CPU, memory, disk and network between many programs and users. Its trusted core, the <b>kernel</b>, enforces who may do what.',
     'Without the OS, any program could read any file, watch any keystroke and crash the machine. The OS keeps users apart, keeps programs apart, and keeps them away from the hardware.',
     'The CPU has at least two modes. Normal programs run in <b>user mode</b> and must ask the kernel, through a <b>system call</b>, to open files, use the network or start programs. The kernel, in <b>kernel mode</b>, checks the request against the user’s identity and the object’s permissions, then does the work or refuses.')}
{src('Linux man pages chmod(1), umask(2), open(2), passwd(5) and shadow(5), Microsoft Learn on SIDs, ACLs, UAC and audit events, and Silberschatz, Operating System Concepts.')}
{viz('cyrings')}
<h3>A program wants to read the passwords</h3>
<p>In the animation the user riya has started a program, and it wants to see the file with the password fingerprints. By itself it cannot get at the disk. The processor refuses to carry out such commands for it. It has to ask, and there is one single way of asking, called a system call.</p>
<p>Then the processor switches over. For a moment the kernel is in charge, the only one with all the keys. It looks: the file belongs to root, the group shadow may read it, riya is neither. &ldquo;Permission denied.&rdquo; And straight away it switches back.</p>
<p>Now choose the case with sudo. The same file, the same question, and the answer is yes, because this time the question is asked in the name of root. And someone wrote it down.</p>
{table(['OS job', 'Security meaning'], [
    ['Process isolation', 'Each program gets its own virtual memory. One program cannot read another’s memory'],
    ['User accounts', 'Every action is done as some user, so permissions and logs have a name attached'],
    ['File permissions', 'The kernel checks read, write and execute rights on every open'],
    ['Privilege levels', 'Only the kernel (ring 0) touches hardware. Programs run in ring 3'],
    ['Logging', 'Logons, failures, new processes and permission changes are recorded'],
    ['Updates', 'The OS vendor ships fixes for its own bugs, which attackers race to use']])}
<h3>Six tasks of one reception</h3>
<p>If you read the table with the hotel in mind, it is nearly complete. Every guest has walls of their own. Everyone has a name. Someone asks at every door. Only the house has the master key. There is a book in which arrivals are written. And somebody mends the lock when it turns out that it can be opened with a hairpin.</p>
{note('The kernel is the most trusted code on the machine. A bug in the kernel gives an attacker everything, which is why kernel updates matter so much and why the kernel is kept as small as practical.', 'tip')}
<h3>What happens if the receptionist can be tricked</h3>
<p>For everything in this chapter there is one assumption: the reception itself is honest and does not make mistakes. If there is a bug in the kernel, then a guest can persuade it to hand over the master key. From then on no wall in the house counts any more. So if an update says &ldquo;kernel&rdquo;, do not wait until the weekend.</p>
''', kw=['operating system', 'kernel', 'user mode', 'kernel mode', 'system call', 'protection rings', 'process isolation', 'Multics', 'Unix'])

K.lesson('users', 'Users, groups and the all powerful administrator', f'''
<h3>The caretaker&rsquo;s bunch of keys</h3>
<p>The caretaker of a school has a ring with 60 keys. He could wear it all day. A sensible caretaker does not. It hangs in the office, and when he needs to get into the boiler room, he takes one key off it, goes there, and hangs it back. If he loses his jacket in the canteen, then only his house key is in it.</p>
<p>On a computer this ring is called root, or Administrator with Windows. And the habit of taking off a single key for a single errand is called sudo.</p>
{table(['Idea', 'Linux and macOS', 'Windows'], [
    ['Identity of a user', 'User ID (UID), a number. root is UID 0', 'Security identifier (SID), for example S-1-5-21-...-1001'],
    ['Super user', 'root (UID 0)', 'Administrator (the built in account has RID 500), SYSTEM for services'],
    ['Account list', '/etc/passwd (readable by everyone, no passwords inside)', 'The SAM database, or Active Directory in a company'],
    ['Password hashes', '/etc/shadow (readable only by root, and the shadow group on Ubuntu)', 'SAM and NTDS.dit on domain controllers'],
    ['Borrow admin power', 'sudo, controlled by /etc/sudoers', 'User Account Control (UAC) consent or credential prompt'],
    ['Groups', '/etc/group, for example sudo, staff, docker', 'Local groups and domain groups, for example Administrators']])}
<h3>Everything happens in somebody&rsquo;s name</h3>
<p>There is no action on a computer without a name on it. When you start a program, it carries your name, and it may do what you may do. No more, but no less either. This has a consequence that many do not think of: if you open a bad attachment, it does not run as &ldquo;the virus&rdquo;. It runs as you. It can see your photos, your emails and your work folder, for you can.</p>
<p>This is why it makes a difference whether you were wearing the whole ring of keys at that moment.</p>
{show('A line of /etc/passwd', 'riya:x:1000:1000:Riya Sharma:/home/riya:/bin/bash', {1: 'Seven fields split by colons: user name, x (the hash lives in /etc/shadow), UID, primary group ID, comment, home folder and login shell.'}, lang='text')}
<h3>A line with seven parts</h3>
<p>This is one account on a Linux computer. Seven pieces with colons in between. The third is the number of the user, here 1000. The computer only looks at this number. The name in front is for people.</p>
<p>And the number 0 is the ring with 60 keys. Whichever account has a 0 there is all-powerful, whatever it may be called.</p>
{run('passwd_check')}
<p>The program goes through a list like that. root has 0, as it should. riya is a normal person who can log in. And then there is one called backup, and it has a 0 too. It sounds so harmless that one would scroll past it.</p>
{scene('the second root account', '<p>During an audit, a security analyst runs a simple check for accounts with UID 0 and finds two: root and a forgotten account named backup. Someone had copied the root line years ago to make a quick backup job. Anyone who guessed its weak password would have full control of the server without ever touching the root password. Checking for UID 0 accounts is one of the first steps after a suspected break in, because attackers like to hide a second root account.</p>')}
<h3>Why the harmless name</h3>
<p>If you hide a key, you do not put a label on it saying &ldquo;stolen key&rdquo;. You call it &ldquo;backup&rdquo; or &ldquo;support&rdquo;. So do not look at names when you check, look at numbers and rights. And ask of each account three questions: who does it belong to, when was it last used, and what would happen if it were switched off?</p>
{note('Being in the docker group on Linux is close to being root, because a user who can start containers can mount the whole disk into one. Treat such groups like admin rights.', 'warn')}
''', kw=['users', 'groups', 'root', 'UID 0', 'Administrator', 'SID', 'etc passwd', 'etc shadow', 'SAM', 'sudo', 'UAC', 'docker group'])

K.lesson('perms', 'Linux permissions and the octal maths of chmod', f'''
<h3>The shared fridge in a student house</h3>
<p>In the fridge of a student house there are three kinds of things. On some it says a name, and only this person may touch them. On some it says &ldquo;floor 2&rdquo;, and everybody on the floor may help themselves. And the milk at the front is for everybody.</p>
<p>Linux makes exactly this distinction with every file. There is an owner, there is a group, and there is everybody else. And for each of the three it says whether they may read, write or run something.</p>
{wwh('A Linux <b>mode</b> has three octal digits for the <b>owner</b>, the <b>group</b> and <b>others</b>. Each digit adds read (4), write (2) and execute (1). An optional fourth digit in front holds setuid (4), setgid (2) and sticky (1).',
     'Permissions are the main way a multi user system keeps people out of each other’s files. Wrong permissions, such as a world writable script run by root, are a classic way attackers gain more power.',
     'On every open the kernel finds the <b>first</b> class that matches you (owner, else group, else other) and uses only that digit. Then it checks the bit you asked for.')}
<h3>Three numbers instead of nine ticks</h3>
<p>Nine ticks would be a nuisance to write. So each right gets a value: reading 4, writing 2, running 1. One adds them up. 7 is everything. 5 is reading and running. 4 is only reading. 0 is nothing.</p>
<p>There is no mix-up, since with 4, 2 and 1 every sum can only come about in one way. These are the windows with the lamps from the maths chapter.</p>
{viz('cychmod')}
<p>The animation takes the number 754. The first digit is for the owner: 7, everything. The second for the group: 5, reading and running. The third for everybody else: 4, only reading. Then somebody from the group asks to write. The 5 contains no 2. &ldquo;Permission denied.&rdquo;</p>
{run('octal_perms')}
{table(['Mode', 'Letters', 'Typical use'], [
    ['600', 'rw-------', 'Private keys (~/.ssh/id_ed25519), password files'],
    ['644', 'rw-r--r--', 'Normal documents and web pages'],
    ['700', 'rwx------', 'A private folder or script'],
    ['755', 'rwxr-xr-x', 'Programs and public folders'],
    ['777', 'rwxrwxrwx', 'Almost always a mistake: anyone can change it'],
    ['1777', 'rwxrwxrwt', '/tmp: everyone may write, but only owners may delete their files (sticky bit)'],
    ['4755', 'rwsr-xr-x', '/usr/bin/passwd: runs as root so users can change their own password (setuid)']])}
<h3>Learn three of them by heart</h3>
<p>600 is your private key, for you alone. 644 is a normal document, everybody may read it, only you may change it. 755 is a program that everybody may start. If you know these three, you will notice anything that is different.</p>
<p>And 777 is a tick at everything for everybody. People write it when something does not work and they are annoyed. Then it works. And from then on everybody can put something of their own in it. If you see 777 somewhere, ask who was annoyed that day.</p>
{run('access_check')}
<h3>The rule that surprises everybody</h3>
<p>Look at the third answer: False. The file has 604. The owner may read and write, the group nothing, everybody else may read. Amit is in the group. He may not read it, although every stranger may.</p>
<p>Linux goes through the three classes in order and stops at the first one that fits. For Amit it is the group. There it says 0, and that is the end of it. It does not look further to see whether he would have been better off as a stranger. At the fridge this would be the flatmate from floor 2 who is not allowed to have the milk that is there for the guests.</p>
{fxs(fx('One octal digit', 'digit = 4r + 2w + 1x', 'r, w and x are 1 when allowed, 0 when not. 6 = 4 + 2 = rw-.', key=True),
     fx('umask', 'new mode = default AND (NOT umask)', 'Default 666 for files and 777 for folders. umask 022 gives files 644 and folders 755. umask 077 gives 600 and 700.', key=True))}
<h3>What new files are born with</h3>
<p>When a new file comes into being, nobody asks which rights it should have. There is a setting for it, the umask. It says what is taken away. 022 takes writing away from everybody but the owner. 077 takes everything away from everybody but the owner.</p>
{run('umask_calc')}
<p>With 022 a file gets 644, with 077 it gets 600. On a server on which several people work, this small number decides whether every new note can be read by everybody. Hardly anybody looks at it.</p>
{term(['$ ls -l report.txt', '-rw-r----- 1 riya staff 2048 Nov 14 10:02 report.txt', '$ chmod 600 report.txt', '$ ls -l report.txt', '-rw------- 1 riya staff 2048 Nov 14 10:02 report.txt', '$ chmod g+r,o-rwx report.txt   # symbolic form: add read for group, remove all for others'], 'chmod on Linux')}
{note('Because only the first matching class counts, mode 604 lets "other" read a file but blocks its own group. Owner and group are not "at least other". This trips up many students.', 'exam')}
''', kw=['permissions', 'chmod', 'octal', 'rwx', 'owner group other', 'umask', 'setuid', 'setgid', 'sticky bit', '777', '644', '600', 'ls -l'])

K.lesson('windows', 'Windows access control lists', f'''
<h3>The guest list at the door</h3>
<p>A different kind of house does not have three classes but a list at each door. &ldquo;The Finance group may come in and rearrange things. The auditors may come in and look. The temporary workers may not come in.&rdquo; It can be as long as you like and be as precise as you like.</p>
<p>Windows does it like this. And you already sense the difficulty: with nine ticks one sees at a glance what applies. With a list of 23 lines nobody does.</p>
{wwh('An <b>access control list</b> (DACL) on a Windows object is an ordered list of <b>access control entries</b> (ACEs). Each ACE allows or denies specific rights to one SID (a user or a group).',
     'Real organisations need fine grained rules: the finance group may edit, auditors may read, contractors may not even list the folder. Nine Unix bits cannot say all that.',
     'Windows walks the ACEs in order until every requested right is granted or one is denied. In the normal (canonical) order, explicit deny comes first, then explicit allow, then inherited deny, then inherited allow. If no ACE grants a right, it is denied.')}
{show('icacls output for a folder (Windows)', '''C:\\Finance BUILTIN\\Administrators:(OI)(CI)(F)
          CORP\\Finance:(OI)(CI)(M)
          CORP\\Auditors:(OI)(CI)(RX)
          CORP\\Contractors:(OI)(CI)(DENY)(RX)''', {1: 'Administrators have Full control (F). (OI)(CI) means the rule is inherited by files (object inherit) and subfolders (container inherit).', 2: 'The Finance group may Modify (M): read, write, delete.', 3: 'Auditors may Read and eXecute (RX) only.', 4: 'Contractors are explicitly denied. Explicit deny is checked before any allow, so a contractor who is also in Finance is still blocked.'}, lang='text')}
<h3>Read it from bottom to top</h3>
<p>The last line is the most interesting. The temporary workers are expressly forbidden. Suppose somebody is a temporary worker and at the same time belongs to the Finance group. Then one line says yes and one says no. Which counts?</p>
{table(['ACE order (canonical)', 'Effect'], [
    ['1. Explicit deny', 'Set on this object. Wins over every allow'],
    ['2. Explicit allow', 'Set on this object. Wins over inherited deny'],
    ['3. Inherited deny', 'Comes from a parent folder'],
    ['4. Inherited allow', 'Comes from a parent folder'],
    ['No matching ACE', 'Access denied (implicit deny)']])}
<h3>The order decides</h3>
<p>The list is read from the top, and whatever fits first decides. At the top are the prohibitions that were written on this very door. Then the permissions on this door. Only then comes what was inherited from the corridor, again first the prohibitions.</p>
<p>So the temporary worker stays outside. And from the same order there follows something that catches out many people: a permission directly on a file beats a prohibition that was only inherited from the folder above. &ldquo;No always wins&rdquo; is not right. The nearer word wins.</p>
{note('An explicit allow on a file beats an inherited deny from its parent folder, because explicit ACEs come first. "Deny always wins" is only true when the deny is at the same level or closer.', 'exam')}
<h3>How such lists become unreadable</h3>
<p>It begins tidily. Then Mrs Schulz needs something in the folder urgently, and somebody adds her personally. She changes department. The line stays. After six years there are 40 names in it, and seven of them have left the company.</p>
<p>The remedy is boring and works: never write people on doors, only groups. And then only ever look after who is in which group. If Mrs Schulz changes, one takes her out of one group, and she disappears from 300 doors at the same time.</p>
{note('Leave the built in Administrator and SYSTEM accounts out of daily work. Use a normal account and let UAC ask for admin rights only when needed, so malware you open by mistake does not start with full power.', 'tip')}
''', kw=['Windows', 'ACL', 'DACL', 'ACE', 'icacls', 'NTFS permissions', 'explicit deny', 'inheritance', 'implicit deny', 'canonical order'])

K.lesson('privesc', 'Processes and privilege escalation', f'''
<h3>From the garden to the safe</h3>
<p>A burglar has come over the garden fence. He is now on the property, but he has nothing. The garden shed is open. In it hangs a ladder. With the ladder he reaches the window that nobody locks, as it is on the first floor. In the study there is a key in the drawer.</p>
<p>He was never strong. He only found four small carelessnesses one after another, and each took him one step higher. In a computer this is called privilege escalation: from a weak account to the ring with 60 keys.</p>
{wwh('<b>Privilege escalation</b> is gaining more rights than you were given. <b>Vertical</b>: a normal user becomes admin. <b>Horizontal</b>: one user reaches another user’s data at the same level.',
     'Most attacks start with low rights (a phished user, a web app account). Escalation turns a small breach into full control, so stopping it limits the damage.',
     'Attackers look for misconfigured permissions, setuid files, services and scheduled tasks that run as admin but can be changed by users, stored passwords, and unpatched kernel bugs. Defenders follow least privilege, patch quickly and audit these places.')}
<h3>Think of it from the point of view of the owner</h3>
<p>For you as somebody who looks after computers, there is good news in this. He needs every step. If the ladder is locked away, the open window is of no use to him. You do not have to be perfect. You have to break the chain in one place, and better in two.</p>
<p>So walk through your own garden and look for ladders.</p>
{run('suid_audit')}
<h3>The program that may do more than whoever starts it</h3>
<p>There are programs which run with the rights of their owner and not of the person who starts them. This is useful. When you change your password, something has to be written into a file that only root may write. So passwd runs as root for a moment. There are very few such programs, and they are looked after carefully.</p>
<p>The program goes through a list. passwd and sudo, 4755, all right. Then /opt/backup/run.sh with 4777. The first 4 says: runs as root. The three sevens say: everybody may change it. Together: anybody may write down what root is to do next. This is not a ladder. This is a lift.</p>
<p>Somebody had set it up in good faith so that everybody can start the backup. An audit like this takes ten seconds. Let it run once a week and compare the list with that of the previous week. You are looking for lines that are new.</p>
{attack([
    ['Finds a world writable script run by root from cron', 'Scripts run by root must be owned by root and not writable by others (mode 700 or 755)'],
    ['Uses a setuid program that can run a shell', 'Keep setuid files to a short known list, audit with find / -perm -4000'],
    ['Changes the program path of a Windows service', 'Service folders and registry keys writable only by admins'],
    ['Reads a password from a config file or shell history', 'Store secrets in a vault, set files to 600'],
    ['Uses a public kernel exploit', 'Patch the kernel quickly, enable automatic security updates'],
    ['Abuses membership of docker or Administrators', 'Least privilege: remove people from powerful groups they do not need']])}
{safe('Practise privilege escalation only on machines you own, such as a virtual machine you set up yourself, or on legal training labs made for this purpose. The program above only reads a made up list.')}
''', kw=['process', 'privilege escalation', 'vertical', 'horizontal', 'setuid audit', 'cron', 'services', 'kernel exploit', 'least privilege'])

K.lesson('logs', 'Where the OS records security events', f'''
<h3>The visitors&rsquo; book on the island</h3>
<p>On a small island there is a hut for walkers with a visitors&rsquo; book. Everybody writes down when they came and when they left. Nobody ever reads it. Then one day somebody does not come home. Suddenly the book is the most important object on the island. And it depends on three things: did everybody write in it? Is the page still there? And is the clock on the wall right?</p>
<p>The records of a computer are this book.</p>
{table(['Event', 'Windows Security log ID', 'Linux place'], [
    ['Successful logon', '4624', '/var/log/auth.log (Ubuntu, Debian) or /var/log/secure (RHEL), and journalctl'],
    ['Failed logon', '4625', 'Same files: "Failed password for ..." lines from sshd'],
    ['Special (admin) rights given at logon', '4672', 'sudo lines in auth.log'],
    ['New process created', '4688', 'auditd EXECVE records, if auditd is set up'],
    ['User account created', '4720', 'useradd lines in auth.log'],
    ['Account locked out', '4740', 'pam_faillock messages'],
    ['Audit log cleared', '1102', 'Missing or truncated log files']])}
<h3>Two numbers for a start</h3>
<p>There are hundreds of kinds of events. Start with two: 4624, somebody has got in. 4625, somebody has not got in. A single 4625 is a person before their first coffee. Five in ten seconds is not a person.</p>
{run('failed_logins')}
<h3>The sixth line</h3>
<p>The program counts. riya: one failure, normal. admin: five. That looks like guessing. And then there is the alarm that matters: a success right after the many failures, at 09:00:09.</p>
<p>This is worth remembering as a pattern. Many failures are noise, there are thousands of those every day on any computer that can be reached from the outside. Many failures and then silence are good news. Many failures and then a success means: get up at once. It was either somebody who finally remembered it, or it was not.</p>
{note('Event 1102 (the security log was cleared) almost never happens in normal work. When it shows up, treat it as a sign that someone is hiding their tracks.', 'exam')}
<h3>Give the book to somebody else</h3>
<p>If the visitors&rsquo; book is in the hut, then whoever has something to hide can tear out the page. So the entry has to be sent across to the mainland at the moment it is written. On a computer the same applies: whoever has taken it over can delete its records. What has already been sent somewhere else, they cannot.</p>
<p>And turn the clock right. If one computer is three minutes fast and the other two slow, then at the end the burglar left before he came.</p>
{note('Logs on the same machine an attacker controls can be deleted. Send copies to a separate log server or SIEM as they are written. Security Operations covers this in depth.', 'tip')}
''', kw=['logs', 'event log', '4624', '4625', '4672', '4688', '4720', '4740', '1102', 'auth.log', 'journalctl', 'brute force detection'])

K.lesson('versus', 'Security models compared', f'''
<h3>Who decides in the house</h3>
<p>There are houses in which everybody decides about their own room. If you leave the door open, that is your business. This is pleasant and works as long as everybody pays attention. There are houses, a bank vault for example, in which it does not matter what you want. There is one rule from above, and not even the manager can wedge the door open.</p>
<p>And there are houses with single cells, in which everybody has their own shower and has to ask before they go out into the corridor. Your phone is one of these.</p>
{versus('How operating systems decide access', ['', 'Unix permissions (DAC)', 'Windows ACLs (DAC)', 'SELinux and AppArmor (MAC)', 'Mobile sandboxes (Android, iOS)'], [
    ['Who decides', 'The file owner', 'The object owner, with inheritance', 'A central policy written by admins', 'The OS and the user, per app permission'],
    ['Detail', 'Nine bits plus special bits', 'Long lists per user or group, allow and deny', 'Labels on every process and file', 'Each app is its own user in its own sandbox'],
    ['Strength', 'Simple, fast, easy to audit', 'Very flexible', 'Even root processes are limited by policy', 'One bad app cannot read other apps’ data'],
    ['Weakness', 'Owner or malware as the owner can give away access', 'Hard to see who really has access', 'Policies are hard to write, often switched off', 'Users click "Allow" without reading']],
    'Discretionary control trusts owners, mandatory control trusts a central policy. Modern systems layer both: Unix bits or ACLs for daily sharing, and SELinux, AppArmor or app sandboxes to contain programs that get taken over.')}
<h3>They do not replace one another</h3>
<p>One does not have to choose one. On a well looked after server the owner decides about his files, and on top of that there is a central rule that says: &ldquo;The web server may only read this folder, whatever happens.&rdquo; If someone takes over the web server, then he has its rights, and these end at the folder. This second rule is laborious to write, and so in many places it is switched off when something does not work. It is the fence around the shed. You only notice what it was worth when somebody is in the shed.</p>
''', kw=['DAC', 'MAC', 'SELinux', 'AppArmor', 'sandbox', 'Android permissions', 'iOS', 'discretionary', 'mandatory', 'comparison'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the front door to the foundations</h3>
<p>You can be interested in a house by checking whether the door is locked. You can read the plan. You can ask what the walls are made of and whether the neighbour can be heard through them. And you can ask whether the ground on which it stands is solid.</p>
<p>In operating systems all four questions are asked, and in 2018 it turned out that the last one had been neglected for 20 years. The processor itself, to save time, had a habit of looking things up in advance, and from this one could guess what was on the other side of the wall.</p>
{ladder(
    '<p>Each person has their own account. Files have rules about who may read or change them. The administrator can do everything, so we use that account only when we must.</p>',
    '<p>Read and set modes in octal, use umask, know that the first matching class decides, audit UID 0 accounts and setuid files, read Windows ACLs in canonical order, and watch events 4624, 4625 and 1102.</p>',
    '<p>The kernel enforces isolation with virtual memory (each process has its own page tables), privilege rings and system call checks. Containers share one kernel and are separated by namespaces, cgroups, capabilities and seccomp filters, so a kernel bug can break out. Virtual machines are separated by a hypervisor and are stronger. Mandatory access control (SELinux type enforcement) limits even root processes.</p>',
    '<p>The seL4 microkernel has a machine checked proof (Klein et al., 2009) that its C code matches its specification, and later proofs of integrity and confidentiality. Spectre and Meltdown (2018) showed that speculative execution in CPUs leaks data across process and kernel boundaries through cache timing, breaking assumptions of the OS model and leading to fixes such as kernel page table isolation.</p>')}
<h3>Containers and virtual machines, without technical terms</h3>
<p>This difference comes up in almost every conversation today. A container is a room with thin walls in the same house: quickly built, cheap, but there is one reception for all of them. If that one can be tricked, all are affected. A virtual machine is a house of its own on the same property, with its own reception. More expensive, but the trick has to work twice.</p>
<p>So with the question &ldquo;Is a container safe enough?&rdquo; ask in return: how well do I know the neighbours?</p>
{grow('Explain users, the administrator and why we avoid using it daily.',
      'Decode chmod modes, apply umask, audit accounts and setuid files, and read Windows ACLs and logon events.',
      'Explain containers versus virtual machines, seccomp and SELinux, formally verified kernels and CPU side channels.')}
''', kw=['beginner', 'expert', 'virtual memory', 'containers', 'namespaces', 'seccomp', 'seL4', 'Spectre', 'Meltdown'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a weekly check is worth</h3>
<p>One example. Three small checks: who has number 0, which programs run as root and can be changed by anybody, and who has logged in after many failures. It takes a morning to write them, and then they run by themselves every night. You read three lines a day, a minute.</p>
<p>Three hours of work at the beginning and four hours of reading a year. If somebody finds the account called backup before you do, then it takes days: reinstalling the server, looking through everything, telling the customers. With 40 hours at 70 euros that is 2,800, and only if nothing was taken.</p>
<h3>A second example: the ferry office of Kotka</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kotka on the south coast of Finland a small shipping company runs boats to the islands. In the office is a Linux server with the timetable and the bookings. Aino Laine had been hired for the bookings. After her predecessor left, she was also the person who &ldquo;knows about the server&rdquo;. She did not.</p>
<p>She did what she does with everything new: she wrote down what is there. A list of all accounts came to 31 lines. She knew six names. She put a number against each: when was it last used? With 19 it said &ldquo;never&rdquo;, these were services. Four people had left. And one was called &ldquo;matkailu&rdquo;, tourism, and had been there that morning at 4:12.</p>
<p>She did not switch it off at once. She asked around. No one knew it. The number in the third field was 0.</p>
<p>The old technician, Pentti, could be reached by telephone. He laughed. &ldquo;Yes, that was me. In the summer of 2017. I had locked myself out.&rdquo; He had set it up so as to be able to get in from his boat. The password was the name of the boat. He had not logged in for years.</p>
<p>So who had it been at 4:12? The records reached back for a week, no further. Every night at 4:12, from the same address, for one minute. Before this, on the first day, 212 failures. Then a success. After that no more failure.</p>
<p>She pulled out the cable. It was the holiday season, and it took a day and a half until the bookings worked again, from a backup of the previous month and with a pile of paper. Nobody could say with certainty what had been read. The company told the 1,900 customers.</p>
<p>Today there is a second computer at the other end of the corridor to which each entry is sent straight away. It can receive but not be operated from the server. Each morning Aino gets an email with three numbers. Mostly it says: &ldquo;0, 0, 0.&rdquo;</p>
<p>Pentti sent a cake. On it was written, in icing, &ldquo;matkailu&rdquo;. She took a photo of it for the training.</p>
<h3>A wrong belief: I need admin rights, otherwise I cannot work</h3>
<p>You hear this sentence in every company, usually from the people who work the hardest. And they are right in a way: once a month there is something that does not work without them.</p>
<p>Once a month. That is one key from the ring, for ten minutes. In between lie 29 days on which they read emails, open attachments and click on links, with 60 keys on their belt.</p>
<p>It is not about whether somebody is trustworthy. Pentti was trustworthy. It is about what lies on the table when somebody else sits down at it.</p>
<p>So do not take the rights away and leave people standing there. Give them a second account for the ten minutes, or a prompt which asks. It has to be quick, or else they will find a way round it, and it will be called something harmless.</p>
<h3>What you should take with you</h3>
<p>There is one reception, and everything goes past it. Wear one key, not 60. The number counts, not the name. 4 and 2 and 1, and the first class that fits decides. Write groups on doors, not people. Break the chain in one place. Many failures and then a success means get up. And send the visitors&rsquo; book to the mainland.</p>
<p>Something for today: look at which accounts there are on your own computer, and which of them are administrators. If you use one every day that is, create a second one for daily work. It takes ten minutes.</p>
{recap([
    'The <b>kernel</b> runs in kernel mode (ring 0). Programs run in user mode (ring 3) and must use <b>system calls</b>, so the kernel checks every request.',
    'Linux identities are UIDs. <b>UID 0 (root)</b> can do almost anything. Windows uses SIDs, Administrator and SYSTEM. Use sudo or UAC instead of logging in as admin.',
    '/etc/passwd lists accounts, /etc/shadow holds the hashes and is readable only by root (and group shadow on Ubuntu).',
    'Mode digits add <b>r = 4, w = 2, x = 1</b> for owner, group and other. 600 private, 644 public read, 755 programs, 777 a mistake.',
    'The kernel uses <b>only the first matching class</b> (owner, else group, else other). Root skips read and write checks.',
    'umask removes bits: new mode = default AND NOT umask. umask 022 gives 644 files and 755 folders. setuid 4000, setgid 2000, sticky 1000.',
    'Windows ACL order: explicit deny, explicit allow, inherited deny, inherited allow, then implicit deny.',
    'Watch 4624 (logon), 4625 (failed logon), 4672, 4688, 4720, 4740 and <b>1102 (log cleared)</b>. Privilege escalation hunts writable root scripts, setuid files, weak services and old kernels.'],
    'Foundations 2.2 explains how computers talk: the OSI and TCP/IP layers, IP addresses and subnet maths, ports, the TCP handshake, DNS and HTTP.')}
{files('Three tasks: an octal digit to rwx letters, the Linux access decision, and counting failed logons per account.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which Linux user ID belongs to root?', ['1', '0', '1000', '65534'], 1, 'The first number.', 'root has UID 0, and any account with UID 0 has root power.')
K.quiz('e', 'In a mode digit, what is write worth?', ['1', '2', '4', '7'], 1, 'r = 4, w = ?, x = 1.', 'Read 4, write 2, execute 1.')
K.quiz('e', 'Which mode should a private SSH key have?', ['777', '755', '600', '644'], 2, 'Only the owner reads and writes.', '600 = rw------- for the owner only.')
K.quiz('e', 'Which Windows event ID records a failed logon?', ['4624', '4625', '4720', '1102'], 1, 'One more than success.', '4625 is a failed logon, 4624 a successful one.')
K.quiz('m', 'What does mode 754 give the group?', ['rwx', 'r-x', 'r--', 'rw-'], 1, 'Middle digit 5 = 4 + 1.', '5 = read + execute = r-x.')
K.quiz('m', 'A program in user mode wants to read a file. It must', ['Read the disk directly', 'Ask the kernel through a system call', 'Switch itself to ring 0', 'Ask another program'], 1, 'The only door.', 'Only the kernel touches hardware, so the program makes a system call.')
K.quiz('m', 'With umask 027, what mode does a new file get (default 666)?', ['640', '750', '644', '600'], 0, '666 AND NOT 027.', 'Owner keeps rw (6), group loses w (4), other loses all (0): 640.')
K.quiz('m', 'What does the sticky bit on /tmp do?', ['Makes files run as root', 'Only a file’s owner can delete it, even though everyone can write in /tmp', 'Hides files', 'Encrypts files'], 1, 'Shared folder rule.', 'Sticky stops users deleting each other’s files in a shared folder.')
K.quiz('m', 'Which Windows event most strongly suggests an attacker hiding tracks?', ['4624', '4688', '1102', '4720'], 2, 'The log itself.', '1102 means the security log was cleared.')
K.quiz('h', 'Mode 604, a group member asks to read. The answer is', ['Allowed, because other may read', 'Denied, because the group digit 0 is used, not the other digit', 'Allowed, because group is above other', 'Depends on the owner'], 1, 'First matching class.', 'The kernel uses the first class that matches (group), and its digit is 0.')
K.quiz('h', 'In a Windows DACL, an inherited deny for Everyone and an explicit allow for Riya on the same file. Can Riya read?', ['No, deny always wins', 'Yes, explicit allow comes before inherited deny', 'Only if she is admin', 'Windows refuses to store that'], 1, 'Canonical order.', 'Explicit ACEs are checked before inherited ones.')
K.quiz('h', 'Why is a root owned setuid file with mode 4777 critical?', ['It is hidden', 'Anyone can replace its code, and it then runs as root', 'It cannot be executed', 'It slows the system'], 1, 'Writable by others and runs as owner.', 'World writable plus setuid root lets any user run their own code as root.')
K.quiz('x', 'In the style of an MIT 6.858 exam: containers share one kernel, while VMs each run their own kernel on a hypervisor. Which statement is right?', ['Containers isolate better than VMs', 'A kernel bug can let a process escape a container, while a VM escape needs a hypervisor bug', 'VMs share memory with the host kernel directly', 'There is no difference'], 1, 'What do they share?', 'A shared kernel is a shared attack surface, so container isolation depends on that kernel being bug free.')
K.quiz('x', 'In the style of a CMU 15-410 question: why does Meltdown break process isolation even with correct page tables?', ['The kernel had a typo', 'Speculative execution reads kernel memory before the permission check finishes and leaks it through cache timing', 'Users had root', 'Page tables were disabled'], 1, 'Hardware side channel.', 'The CPU speculatively loaded protected data, and its trace in the cache could be measured.')

K.calc('e', 'What octal digit means rw- ?', '6', 'r = 4, w = 2.', ['r is on: 4.', 'w is on: 2.', eq('4 + 2 + 0 = 6')], check=4 + 2)
K.calc('e', 'What octal digit means r-x ?', '5', 'r = 4, x = 1.', ['r on: 4.', 'w off: 0, x on: 1.', eq('4 + 0 + 1 = 5')], check=5)
K.calc('e', 'Write rwxr-x--- as a three digit octal mode.', '750', 'Each group of three.', ['rwx = 7.', 'r-x = 5.', eq('--- = 0, so 750')], check='750')
K.calc('m', 'Default file mode 666 with umask 022. What mode does a new file get?', '644', '666 AND NOT 022.', ['Owner 6 minus nothing = 6.', 'Group 6, remove w (2) = 4. Other the same = 4.', eq('644')], check=format(0o666 & ~0o022, 'o'))
K.calc('m', 'Default folder mode 777 with umask 077. What mode does a new folder get?', '700', 'Remove everything for group and other.', ['Owner keeps 7.', 'Group and other lose all bits.', eq('700')], check=format(0o777 & ~0o077, 'o'))
K.calc('m', 'How many different three digit permission modes (without special bits) are there?', '512', 'Each digit has 8 values.', ['Each digit: 0 to 7, so 8 values.', 'Three digits.', eq('8 &times; 8 &times; 8 = 512')], check=8 ** 3)
K.calc('m', 'Mode 4755 as a decimal number (the kernel stores it in binary)?', '2541', 'Octal place values 512, 64, 8, 1.', ['4 &times; 512 = 2048, 7 &times; 64 = 448.', '5 &times; 8 = 40, 5 &times; 1 = 5.', eq('2048 + 448 + 40 + 5 = 2541')], check=0o4755)
K.calc('h', 'A file has mode 640. How many of the nine permission bits are on?', '3', 'Count the 1s.', ['6 = rw- has 2 bits.', '4 = r-- has 1, 0 has 0.', eq('2 + 1 + 0 = 3')], check=bin(0o640).count('1'))
K.calc('h', 'An account had 5 failed logons (4625) at 09:00:01 to 09:00:05, then a success (4624) at 09:00:09. How many seconds from the first failure to the success?', '8', 'Subtract the times.', ['First failure at 09:00:01.', 'Success at 09:00:09.', eq('9 &minus; 1 = 8 seconds')], check=8)
K.calc('h', 'A setuid flag is checked with mode AND 0o4000. What is 0o4755 AND 0o4000 in octal?', '4000', 'Keep only the setuid bit.', ['0o4755 has the 4 in the special digit.', 'AND with 0o4000 keeps only that bit.', eq('result 4000 (not zero, so setuid is set)')], check=format(0o4755 & 0o4000, 'o'))
K.calc('x', 'In the style of an IIT OS course problem: umask u gives new files 640 and new folders 750. Defaults are 666 and 777. What is the umask (3 octal digits)?', '027', 'Find the bits removed from 777.', ['777 &rarr; 750 removes 0 from owner, 2 from group, 7 from other.', 'Check files: 666 AND NOT 027 = 640.', eq('umask = 027')], check='027')

K.assign('rwx', 'e', 'An octal digit to letters',
         '<p>Write <code>rwx(digit)</code> that turns one octal digit (0 to 7) into its three letters, using "-" for a missing right. For example 5 gives "r-x".</p>',
         '''
def rwx(digit):
    # your code here
    pass
''', [('rwx(7)', 'rwx'), ('rwx(5)', 'r-x'), ('rwx(0)', '---'), ('rwx(6)', 'rw-')],
         '''
def rwx(digit):
    out = ""
    if digit & 4:
        out = out + "r"
    else:
        out = out + "-"
    if digit & 2:
        out = out + "w"
    else:
        out = out + "-"
    if digit & 1:
        out = out + "x"
    else:
        out = out + "-"
    return out
''', 'Test each bit with &amp; 4, &amp; 2 and &amp; 1 and add a letter or a dash.', '<p>digit &amp; 4 is not zero exactly when the read bit is on. Testing bits with AND is how the kernel, and every permission tool, reads a mode.</p>')
K.assign('access', 'm', 'The Linux access decision',
         '<p>Write <code>allowed(is_owner, in_group, mode, bit)</code>. mode is a whole number such as 0o754, bit is 4 (read), 2 (write) or 1 (execute). Use the owner digit if is_owner is True, else the group digit if in_group is True, else the other digit. Return True when that digit has the bit.</p>',
         '''
def allowed(is_owner, in_group, mode, bit):
    # your code here
    pass
''', [('allowed(True, True, 0o754, 2)', True), ('allowed(False, True, 0o754, 2)', False), ('allowed(False, True, 0o604, 4)', False), ('allowed(False, False, 0o604, 4)', True)],
         '''
def allowed(is_owner, in_group, mode, bit):
    if is_owner:
        digit = (mode // 64) % 8
    elif in_group:
        digit = (mode // 8) % 8
    else:
        digit = mode % 8
    return (digit & bit) != 0
''', 'The owner digit is (mode // 64) % 8, the group digit (mode // 8) % 8 and the other digit mode % 8. Pick only the first that matches.', '<p>The third test is the trap from the lesson: the group is denied even though others may read, because only the first matching class counts.</p>')
K.assign('fails', 'm', 'Count failed logons per account',
         '<p>Write <code>suspects(events, limit)</code>. events is a list of [event_id, account] pairs. Count the 4625 (failed logon) events per account and return a sorted list of the accounts with at least limit failures.</p>',
         '''
def suspects(events, limit):
    # your code here
    pass
''', [('suspects([[4625, "admin"], [4625, "admin"], [4624, "riya"], [4625, "riya"]], 2)', ['admin']), ('suspects([], 1)', []), ('suspects([[4625, "b"], [4625, "a"], [4625, "b"], [4625, "a"]], 2)', ['a', 'b'])],
         '''
def suspects(events, limit):
    counts = {}
    for event_id, account in events:
        if event_id == 4625:
            counts[account] = counts.get(account, 0) + 1
    found = []
    for account in counts:
        if counts[account] >= limit:
            found.append(account)
    return sorted(found)
''', 'Count only event 4625 in a dict, then keep the accounts whose count reaches the limit, and sort them.', '<p>This is the simplest brute force detection rule, the kind a SIEM runs every minute. Real rules also add a time window, for example 5 failures within 2 minutes.</p>')

K.must('Kernel', 'Programs run in user mode (ring 3), the kernel in kernel mode (ring 0). System calls are the only door, so every request is checked.')
K.must('Accounts', 'Linux UID 0 = root. /etc/passwd lists accounts, /etc/shadow holds hashes. Windows SIDs, Administrator, SYSTEM. Use sudo or UAC.')
K.must('Modes', 'r = 4, w = 2, x = 1 for owner, group, other. 600, 644, 755, never 777. setuid 4000, setgid 2000, sticky 1000.')
K.must('Rules', 'First matching class decides (owner, else group, else other). Root skips r and w checks. new mode = default AND NOT umask.')
K.must('Windows ACLs', 'Order: explicit deny, explicit allow, inherited deny, inherited allow, else implicit deny.')
K.must('Logs', '4624 logon, 4625 failed, 4672 admin rights, 4688 new process, 4720 user created, 4740 lockout, 1102 log cleared.')

T = K.topic(
    slug='cy-os', topic='cy-os', step=(2, 'How computers and networks work', 'cy-f2', 'How operating systems keep users apart, how data moves across networks, and the Python every security person needs.', 'Beginner'),
    title='Operating systems: users, permissions, processes and logs', short='Operating systems', badge='2.1', minutes=60,
    lead='Learn how an operating system protects you: user and kernel mode, system calls, root and Administrator, /etc/passwd and /etc/shadow, Linux permissions with the octal maths of chmod and umask, Windows ACLs, privilege escalation, security logs and the DAC and MAC models.',
    desc='operating system security, kernel, user mode, kernel mode, rings, system calls, users and groups, root UID 0, Administrator, SID, etc passwd, etc shadow, sudo, UAC, Linux permissions, rwx, octal chmod, umask, setuid, setgid, sticky bit, Windows ACL, DACL, ACE order, icacls, privilege escalation, setuid audit, event IDs 4624 4625 4672 4688 4720 4740 1102, auth.log, DAC vs MAC, SELinux, AppArmor, sandboxes, containers vs VMs, seL4, Spectre, Meltdown.',
    summary='user and kernel mode, accounts and root, chmod octal maths and umask, Windows ACLs, privilege escalation and security logs.',
    keywords=['operating system', 'kernel', 'root', 'chmod', 'umask', 'setuid', 'ACL', 'privilege escalation', 'event 4625', 'SELinux'],
    recap='<p>The kernel checks every request. Read modes as 4, 2 and 1, use the first matching class, keep admin rights rare and watch the logs.</p>',
    added='2026-11-14')
