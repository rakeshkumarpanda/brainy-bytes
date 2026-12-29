# System administration 4.2: SSH. How an ssh connection works (key exchange, host keys and known_hosts, user
# authentication), ssh-keygen, key types and passphrases, ssh-copy-id and authorized_keys, file modes, ssh-agent,
# ~/.ssh/config, running remote commands, scp, sftp and rsync over ssh, local and remote port forwarding, jump hosts,
# and the server side: sshd_config, sshd -t and -T, PasswordAuthentication, PermitRootLogin, AllowUsers, reloads.
# Sources: ssh(1), ssh_config(5), ssh-keygen(1), ssh-agent(1), ssh-add(1), ssh-copy-id(1), scp(1), sftp(1), rsync(1),
# sshd(8), sshd_config(5), the OpenSSH release notes (9.0 default key exchange sntrup761x25519), RFC 4251 to 4254.
# Real boxes run OpenSSH 9.6 in the build container: sshd inside a network namespace (with its own host name
# through unshare --uts) and the client in another, as the unprivileged user learner. A temporary user deploy plays
# the account on the server, and the last box removes it again.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('how', 'How an ssh login works', f'''
<h3>Two strangers on the telephone</h3>
<p>The telephone rings. A voice says: &ldquo;Good day, this is your bank. Please tell me your number.&rdquo; You would be ill advised to do so. Anybody can say that they are the bank. Before you say anything at all, you want to know two things. Is it really the bank? And can anybody listen in?</p>
<p>And the bank for its part has a question too. Are you really you?</p>
<p><code>ssh</code>, the secure shell, is the way in which you work on a computer that is standing somewhere else. In a data centre, in the cloud, in the cellar. You type here, and it happens there. And before the first command is on its way, exactly these three questions are settled: nobody can listen in, the server proves who it is, and you prove who you are.</p>
{steps('One login, in order', [
    'TCP connection to port 22, then both sides agree on algorithms and run a key exchange. On OpenSSH 9.x the default is a hybrid of sntrup761 and x25519, meant to resist future quantum computers. Everything after this is encrypted.',
    'The server proves its identity with its <b>host key</b>. The client compares it with <code>~/.ssh/known_hosts</code>. On the first visit it shows the fingerprint and asks.',
    'The user proves their identity, best with a <b>key pair</b>: the client signs a challenge with the private key, and the server checks it against the public keys in <code>~/.ssh/authorized_keys</code> of the account. A password is the fallback.',
    'sshd starts a shell or the command you gave, as that user, and pipes its input and output through the encrypted channel.'])}
<p>The first step is worth a closer look, since it is a small miracle. Two who have never met and who can be overheard by everybody agree on a secret, and none of the listeners knows it afterwards. Both contribute a part and keep another one to themselves. On OpenSSH 10, as it is in Ubuntu 26.04, a method called <code>mlkem768x25519-sha256</code> does this. The long name hides two methods at the same time, an old proven one and a new one that is meant to withstand even the quantum computers of the future. Somebody might be recording everything today in order to be able to read it in fifteen years. It should be of no use to them.</p>
{play('lx-ssh')}
<p>In the animation there are two switches. With the first you choose what you know about the server: first visit, already known, or its key has changed. With the second you choose the state of your own key: installed, not installed, or with rights that are too open. Begin with the good case and then make one thing wrong at a time. Look at which side stops, and what the message says. If the server&rsquo;s proof does not match, you break off. If your padlock is not hanging over there, the server refuses. Two quite different messages, and two quite different reasons.</p>
{table(['File', 'Side', 'Holds', 'Mode'], [
    ['<code>~/.ssh/id_ed25519</code>', 'client', 'your private key, never share it', '600'],
    ['<code>~/.ssh/id_ed25519.pub</code>', 'client', 'your public key, safe to share', '644'],
    ['<code>~/.ssh/known_hosts</code>', 'client', 'host keys of servers you trust (names hashed on Ubuntu)', '600 or 644'],
    ['<code>~/.ssh/config</code>', 'client', 'aliases and settings per host', '600'],
    ['<code>~/.ssh/authorized_keys</code>', 'server', 'public keys allowed to log in as this user', '600, folder 700'],
    ['<code>/etc/ssh/sshd_config</code>', 'server', 'settings of sshd', '644'],
    ['<code>/etc/ssh/ssh_host_*_key</code>', 'server', 'the host keys', '600']])}
<p>You do not have to learn this table by heart. But look at the column &ldquo;Side&rdquo;. Many mistakes with ssh come from somebody putting the right thing in the right file on the wrong computer. What is yours stays with you. Only the public key goes to the server, into <code>authorized_keys</code>.</p>
''', kw=['ssh', 'sshd', 'port 22', 'secure shell', 'key exchange', 'host key', 'known_hosts', 'fingerprint', 'public key authentication', 'authorized_keys', 'private key', 'man-in-the-middle', 'sntrup761x25519', 'REMOTE HOST IDENTIFICATION HAS CHANGED'])

K.lesson('keys', 'Key pairs: ssh-keygen, passphrases and ssh-agent', f'''
<h3>The padlock that you may give away</h3>
<p>A password is a secret that you have to tell in order to use it. Every time you type it, the other side gets to hear it.</p>
<p>With a key pair it is different. Imagine you have a workshop that makes open padlocks. As many as you like, all alike, and only you have the key that fits. You give these padlocks away. To the neighbour, to the office, to the sports club. They can hang them on a door. It does not matter who sees them, copies them or steals them, since with a padlock you cannot open anything. You can only lock.</p>
<p>If you now want to go in, you do not send your key there. You show that you can open this lock. The server puts a task that only somebody with the right key can solve, and you send the solution. The key never leaves your computer.</p>
<p>The padlock is the file with <code>.pub</code> at the end, the public key. The key is the one without an ending, the private key.</p>
{cmdtable([
    ('ssh-keygen -t ed25519 -C COMMENT', 'Make a new key pair (Ed25519 is short, fast and the modern default)', 'ssh-keygen -t ed25519 -C "asha@laptop"'),
    ('ssh-keygen -t rsa -b 4096', 'An RSA key, for old servers that lack Ed25519', 'ssh-keygen -t rsa -b 4096'),
    ('ssh-keygen -lf FILE', 'Show the fingerprint of a key', 'ssh-keygen -lf ~/.ssh/id_ed25519.pub'),
    ('ssh-keygen -p -f FILE', 'Add or change the passphrase', 'ssh-keygen -p -f ~/.ssh/id_ed25519'),
    ('eval "$(ssh-agent -s)"', 'Start an agent that holds unlocked keys for this session', 'eval "$(ssh-agent -s)"'),
    ('ssh-add, ssh-add -l', 'Unlock a key into the agent, list loaded keys', 'ssh-add ~/.ssh/id_ed25519')])}
{run('Make a key pair and look at it', """ssh-keygen -t ed25519 -N '' -C 'learner@laptop' -f ~/.ssh/id_ed25519
ls -l ~/.ssh
cut -c1-60 ~/.ssh/id_ed25519.pub
ssh-keygen -lf ~/.ssh/id_ed25519.pub
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
ssh-add -l
eval "$(ssh-agent -k)\"""", note='-N "" sets an empty passphrase so this page can be built without a keyboard. For your own keys, leave -N out and type a passphrase: then a stolen key file is useless without it, and ssh-agent asks for it only once per session. ssh-keygen created ~/.ssh with mode 700 and the private key with mode 600 by itself. The randomart picture is a drawing of the fingerprint, easier for people to compare than a long string.')}
<p>Two files come into being. Look at the rights: 600 for the private one, only you. 644 for the public one, everybody. ssh checks this and refuses a private key that others can read.</p>
<p>The little picture made of characters is for the human eye. It is easier to notice that a picture looks different than that somewhere in 43 characters one is different. The fingerprint above it is the short form of the key.</p>
<p>In the box the passphrase is empty, since nobody is sitting there. With you please do it differently. The passphrase locks the key file itself. If the laptop is stolen, the thief has a file and can do nothing with it. And in order that you do not have to type it thirty times a day, there is the agent. In the morning you unlock the key once and hand it to the agent. It solves the tasks for you until you sign off. It never gives the key out again.</p>
{note('Never copy your private key to a server or into a chat. Give out only the .pub file. Use one key per device, so you can remove a lost laptop’s key from authorized_keys without touching the others.', 'warn')}
''', kw=['ssh-keygen', 'ed25519', 'RSA key', 'key pair', 'passphrase', 'ssh-keygen -lf', 'fingerprint', 'randomart', 'ssh-agent', 'ssh-add', 'id_ed25519.pub', 'key per device'])

K.lesson('login', 'Installing a key and logging in', f'''
<h3>The question that everybody answers with yes</h3>
<p>At the first visit to a new server you are asked: &ldquo;The authenticity of host can&rsquo;t be established. Are you sure you want to continue connecting?&rdquo; Most people type <code>yes</code> without reading it.</p>
<p>This is the moment at which the caller says: &ldquo;This is your bank.&rdquo; The question means: I do not know this server yet. Here is its fingerprint. Does it match the one that you know? If the server is yours, you could compare it. The provider shows it in the console, or you have it displayed there with <code>ssh-keygen -lf</code>. After that ssh notes it in <code>known_hosts</code> and never asks again.</p>
<p>And the day may come on which it does not ask but screams: REMOTE HOST IDENTIFICATION HAS CHANGED. The voice at the other end is a different one from yesterday. In nine cases out of ten the server has been set up afresh, and you know about it. Then you delete the old entry with <code>ssh-keygen -R web1</code>. But if you do not know about it, then do not type anything, and ask somebody.</p>
{run('An ssh server in one namespace, a client in another', """for n in web pc; do ip netns add $n; ip -n $n link set lo up; done
ip link add eth0 netns pc type veth peer name eth0 netns web
ip -n web addr add 10.0.0.80/24 dev eth0
ip -n pc addr add 10.0.0.50/24 dev eth0
ip -n web link set eth0 up
ip -n pc link set eth0 up
useradd -m -s /bin/bash deploy
echo 'deploy:Lab-only-pass-26' | chpasswd
mkdir -p /srv/sshlab
ssh-keygen -q -t ed25519 -N '' -f /srv/sshlab/ssh_host_ed25519_key
printf '%s\\n' 'ListenAddress 10.0.0.80' 'HostKey /srv/sshlab/ssh_host_ed25519_key' 'UsePAM yes' 'KbdInteractiveAuthentication no' 'Subsystem sftp /usr/lib/openssh/sftp-server' 'PidFile /srv/sshlab/sshd.pid' > /srv/sshlab/sshd_config
mkdir -p /run/sshd
ip netns exec web unshare --uts sh -c 'hostname web1 && exec /usr/sbin/sshd -f /srv/sshlab/sshd_config'
ssh-keygen -lf /srv/sshlab/ssh_host_ed25519_key.pub | cut -d' ' -f2
pc() { ip netns exec pc sudo -u learner "$@"; }
pc ssh -o BatchMode=yes deploy@10.0.0.80 true
pc ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes deploy@10.0.0.80 true
pc sshpass -p 'Lab-only-pass-26' ssh-copy-id deploy@10.0.0.80
pc ssh deploy@10.0.0.80 'hostname; whoami; ls -la .ssh'
pc ssh deploy@10.0.0.80 'echo "$SSH_CONNECTION"'""", note='The first try fails with Host key verification failed, because BatchMode cannot ask the question and the host is unknown. accept-new stores an unknown host key without asking but still refuses a changed one. That login has no key on the server yet and BatchMode forbids passwords, so it ends with Permission denied. ssh-copy-id logs in once with the password and appends your public key to ~/.ssh/authorized_keys on the server. sshpass types the password here only because this page is built without a keyboard. Never put a real password on a command line. After that, login works with the key alone. SSH_CONNECTION shows the client address and port and the server address and port. This box leaves the server running for the next lessons.', root=True, keep=True)}
<p>Go through the stages. First attempt: the server is unknown, and since nobody can answer, ssh breaks off. Second: the server is accepted, but now you are unknown. &ldquo;Permission denied (publickey,password)&rdquo;. In the brackets is what the server would accept.</p>
<p>Then <code>ssh-copy-id</code> hangs up your padlock over there. For this it needs the password once, and it is the last time. After that <code>ssh deploy@10.0.0.80</code> works without a question. And you see something practical: behind the address you can write a command straight away. It is run there, the result comes here, and the connection is closed again.</p>
{note('If key login fails, check modes first: on the server, the home folder must not be writable by others, ~/.ssh must be 700 and authorized_keys 600, or sshd logs “Authentication refused: bad ownership or modes”. On the client, a private key readable by others is ignored with “UNPROTECTED PRIVATE KEY FILE”. Then try <code>ssh -v</code>, which prints every step.', 'tip')}
<p>If you keep this note, it will save you hours. The reason for ninety per cent of all &ldquo;it does not take my key&rdquo; is a wrong right on a folder. And the server does not tell you that. It would be careless to explain to a stranger at the door why they are not getting in. It writes it in its own log.</p>
''', kw=['ssh-copy-id', 'authorized_keys', 'first login', 'StrictHostKeyChecking', 'accept-new', 'BatchMode', 'Host key verification failed', 'Permission denied (publickey)', 'remote command', 'SSH_CONNECTION', 'ssh -v', 'bad ownership or modes'])

K.lesson('config', 'Aliases, file copies and rsync over ssh', f'''
<h3>Short dialling</h3>
<p>Nobody dials the number of their mother any more. It says &ldquo;Mum&rdquo; there. For servers there is the same thing: the file <code>~/.ssh/config</code>.</p>
<p>You can also store for each server which key belongs to it, and settings for all of them at once under <code>Host *</code> at the very end. One of them is worth entering right away: <code>ServerAliveInterval 60</code>. It sends a small sign of life every minute, and the connection no longer dies when you go and make tea.</p>
{shape('A host entry in ~/.ssh/config', """Host web1
    HostName 10.0.0.80
    User deploy
    Port 22
    IdentityFile ~/.ssh/id_ed25519""", note='After this, ssh web1 is enough. For each setting, the first value found wins, so put specific Host blocks before a general Host * block at the end.')}
<p>From now on <code>ssh web1</code> is enough. And not only ssh knows this name. <code>scp</code>, <code>rsync</code>, <code>git</code> and many editors read the same file. So this is the place at which half an hour of work pays off for years.</p>
{cmdtable([
    ('scp FILE HOST:PATH', 'Copy a file to a server', 'scp report.pdf web1:/tmp/'),
    ('scp HOST:PATH .', 'Copy a file from a server', 'scp web1:/var/log/syslog .'),
    ('scp -r DIR HOST:', 'Copy a folder', 'scp -r site web1:'),
    ('rsync -av -e ssh SRC/ HOST:DEST/', 'Copy only changes, resume big copies', 'rsync -av --delete site/ web1:/srv/www/'),
    ('sftp HOST', 'Interactive file transfer (ls, get, put)', 'sftp web1'),
    ('ssh HOST CMD < FILE', 'Feed a local file to a remote command', 'ssh web1 "sudo tee /etc/motd" < motd.txt')])}
{run('Use an alias, copy files with scp, sync with rsync', """mkdir -p site
printf '%s\\n' 'Host web1' '    HostName 10.0.0.80' '    User deploy' > .ssh/config
echo '<h1>Shop</h1>' > site/index.html
echo 'body{}' > site/style.css
chown -R learner: .ssh/config site
pc() { ip netns exec pc sudo -u learner "$@"; }
pc ssh web1 hostname
pc scp -q site/index.html web1:
pc ssh web1 ls
pc rsync -a site/ web1:www/
pc ssh web1 'ls www'
echo 'body{color:navy}' > site/style.css
pc rsync -av site/ web1:www/ | grep -v bytes
pc scp -q web1:www/style.css copy.css
cat copy.css""", note='The alias saves typing the address and user every time. scp copies whole files (-q hides its progress bar). rsync compares both sides and sends only files that changed, here just style.css on the second run, which makes it the better tool for repeated copies and big folders. Both use the same ssh login, key and known_hosts. Since OpenSSH 9.0, scp uses the SFTP protocol underneath, so the server needs the Subsystem sftp line that Ubuntu’s sshd_config has. (This box runs in learner’s home folder as root, so chown hands the new files to learner.)', root=True, keep=True, cwd='/home/learner')}
<p><code>scp</code> is <code>cp</code> with a server in front of the colon. If you forget the colon, <code>scp page.html web1</code> makes a copy with the name <code>web1</code> in your own folder, without any complaint. Everybody does this once.</p>
<p><code>rsync</code> first compares both sides and only sends what is different. In the box one of two files has been changed, and only this one goes over the line. With a website of ten thousand pictures this is the difference between two seconds and an hour. And if the line breaks in the middle, you simply start it again, and it goes on where it was.</p>
''', kw=['~/.ssh/config', 'Host alias', 'HostName', 'IdentityFile', 'scp', 'scp -r', 'sftp', 'rsync over ssh', 'rsync -e ssh', 'remote copy', 'file transfer'])

K.lesson('tunnels', 'Port forwarding and jump hosts', f'''
<h3>The letter in the letter</h3>
<p>A database listens on <code>127.0.0.1</code> only. That is right, since nobody from outside should be able to ring. But you want to look into it from your laptop. You could open it to the world for an hour. People do that, and then they forget it.</p>
<p>There is a better way. You are already allowed into the building, by ssh. So put your letter to the database into the letter to ssh. Inside the building the outer envelope is taken off, and the inner letter is carried to the database. For the database it looks as if somebody in the house had written.</p>
<p>This is called port forwarding, or simply a tunnel.</p>
{table(['Option', 'What it does', 'Typical use'], [
    ['<code>-L 9000:127.0.0.1:8080</code>', 'local port 9000 leads to port 8080 as seen from the server', 'reach a database or admin page that listens only on the server’s localhost'],
    ['<code>-R 8080:127.0.0.1:3000</code>', 'port 8080 on the server leads back to port 3000 on your machine', 'show a local development site to someone on the server side'],
    ['<code>-D 1080</code>', 'a SOCKS proxy through the server', 'browse as if you were in the server’s network'],
    ['<code>-J bastion</code>', 'connect through a jump host (ProxyJump)', 'reach private servers behind one public bastion'],
    ['<code>-N -f</code>', 'no remote command, go to the background', 'keep a tunnel open without a shell']])}
<p>The most important one is <code>-L</code>, and its three parts are easily confused. <code>-L 9000:127.0.0.1:8080</code>: open the door 9000 with me. What goes in there comes out over there and goes on to <code>127.0.0.1:8080</code>. And now the sentence at which most people stumble: this <code>127.0.0.1</code> is meant from the point of view of the server. It is not your computer. It is the server that says &ldquo;me&rdquo; to itself.</p>
{run('Reach a service that listens only on the server’s localhost', """mkdir -p /srv/sshlab/admin
echo 'admin page, local only' > /srv/sshlab/admin/index.html
ip netns exec web python3 -m http.server 8080 --bind 127.0.0.1 --directory /srv/sshlab/admin > /dev/null 2>&1 &
sleep 1
pc() { ip netns exec pc sudo -u learner "$@"; }
pc curl -s --max-time 2 http://10.0.0.80:8080/ || echo "direct: no connection"
pc ssh -f -N -o ExitOnForwardFailure=yes -L 9000:127.0.0.1:8080 web1
pc curl -s http://127.0.0.1:9000/
pkill -u learner -f 'ssh -f -N'
kill %1""", note='The admin page listens on 127.0.0.1 of the server only, so a direct connection from outside fails. The tunnel carries connections to port 9000 on the client through ssh, and on the server they are made to 127.0.0.1:8080. ExitOnForwardFailure makes ssh give up if the tunnel cannot be set up, instead of running without it.', root=True, keep=True)}
<p>Directly: no connection. Through the tunnel on your own port 9000: the page. On the server nothing was changed, no door was opened, and when you close the tunnel everything is as before.</p>
{shape('A jump host in ~/.ssh/config', """Host bastion
    HostName bastion.example.com
    User asha

Host db1
    HostName 10.0.5.20
    User asha
    ProxyJump bastion""", note='ssh db1 first logs in to bastion and from there opens the connection to 10.0.5.20. Your private key stays on your laptop the whole time, which is safer than copying keys to the bastion or using agent forwarding (-A).')}
<p>Many companies have only one single computer that can be reached from outside, the bastion. From there one goes on. In former times people signed in there and then once more to the next one, and for this purpose they put their private key on the bastion. A bad idea, since that is where all the strangers are knocking. With <code>ProxyJump</code> your laptop goes through it as through a corridor. Your key never sets foot in it.</p>
''', kw=['port forwarding', 'ssh tunnel', 'ssh -L', 'local forwarding', 'ssh -R', 'remote forwarding', 'ssh -D', 'SOCKS proxy', 'ProxyJump', 'ssh -J', 'jump host', 'bastion', 'ExitOnForwardFailure', 'agent forwarding'])

K.lesson('server', 'Securing sshd', f'''
<h3>The door from the other side</h3>
<p>As soon as a server has an address in the internet, somebody knocks. Not after weeks. Within hours. In the chapter on logs you counted such attempts. They are programs, and they try out passwords, day and night, without getting tired.</p>
<p>You could take a longer password. But the better answer is: there is no more password at this door. If only keys are accepted, there is nothing left to guess.</p>
{table(['sshd_config setting', 'Recommended', 'Why'], [
    ['<code>PasswordAuthentication</code>', '<code>no</code>, once keys work', 'stops password guessing completely'],
    ['<code>PermitRootLogin</code>', '<code>no</code> (Ubuntu default is <code>prohibit-password</code>)', 'log in as yourself and use sudo, which leaves a trail'],
    ['<code>PubkeyAuthentication</code>', '<code>yes</code> (default)', 'key login'],
    ['<code>AllowUsers</code>, <code>AllowGroups</code>', 'only the accounts that need ssh', 'a forgotten account cannot be used'],
    ['<code>MaxAuthTries</code>', '<code>3</code> to <code>6</code>', 'fewer guesses per connection'],
    ['<code>KbdInteractiveAuthentication</code>', '<code>no</code> unless you use one-time codes', 'another password path'],
    ['<code>X11Forwarding</code>', '<code>no</code> on servers', 'not needed without a desktop']])}
<p>The second line needs a word. Why not sign in as root? Firstly every attacker knows that this name exists. With any other they would have to guess two things. Secondly, if five people sign in as root, it says in the log five times &ldquo;root&rdquo;. If each comes under their own name and uses sudo, you know who it was.</p>
{steps('Change sshd settings without locking yourself out', [
    'Make sure key login works and keep one ssh session open the whole time.',
    'Put your changes in a file in <code>/etc/ssh/sshd_config.d/</code>, for example <code>50-hardening.conf</code>. The main file includes that folder near the top, and the first value found for a setting wins.',
    'Test the syntax with <code>sudo sshd -t</code>, and the effective values with <code>sudo sshd -T | grep -i password</code>.',
    'Reload with <code>sudo systemctl reload ssh</code>. Existing sessions stay open.',
    'Open a new session from a second terminal before you close the old one.'])}
<p>The first and the last of these steps belong together, and you should be strict with yourself here. Leave one connection open while you change the locks. An existing connection stays alive even if the new settings are nonsense. Try out from a second window whether you get in. Only when that works do you close the first. Somebody who changes the lock of their front door does not do it from the outside with the door shut.</p>
{run('Test a config, harden it, and watch password login fail', """printf '%s\\n' 'HostKey /srv/sshlab/ssh_host_ed25519_key' 'PasswordAuthenticaton no' > /srv/sshlab/typo.conf
/usr/sbin/sshd -t -f /srv/sshlab/typo.conf
printf '%s\\n' 'PasswordAuthentication no' 'PermitRootLogin no' 'AllowUsers deploy' 'MaxAuthTries 3' >> /srv/sshlab/sshd_config
/usr/sbin/sshd -t -f /srv/sshlab/sshd_config && echo syntax ok
/usr/sbin/sshd -T -f /srv/sshlab/sshd_config | grep -E '^(passwordauthentication|permitrootlogin|allowusers|maxauthtries|pubkeyauthentication) '
kill -HUP "$(cat /srv/sshlab/sshd.pid)"
sleep 1
pc() { ip netns exec pc sudo -u learner "$@"; }
pc ssh -o PubkeyAuthentication=no -o BatchMode=yes deploy@10.0.0.80 true
pc ssh web1 'echo key login still works'
kill "$(cat /srv/sshlab/sshd.pid)"
userdel -r deploy 2>/dev/null
rm -r /srv/sshlab
ip -all netns delete""", note='One letter missing in PasswordAuthentication makes sshd refuse the whole file, which is why you test before you reload. sshd -T prints the settings sshd would really use, in lower case. A HUP signal makes sshd reread its file, which is what systemctl reload ssh does. With passwords off, the server offers only publickey, so a client without a key is turned away at once.', root=True, keep=True)}
<p>At the beginning a letter is missing, <code>Authenticaton</code>. If ssh had been restarted with this file, it would no longer have started. No ssh, no way in, no way of correcting the typing mistake. <code>sshd -t</code> finds it in a tenth of a second. The restart is one that you simply do not do without <code>-t</code> in front of it.</p>
<p>At the end you see the result. With a password: &ldquo;Permission denied (publickey)&rdquo;, and in the bracket there is now only one word. With the key: &ldquo;key login still works&rdquo;.</p>
{note('Password guessing robots try every server on the internet within hours of it going online, as the auth.log in chapter 2.2 showed. Keys only, no root login, a short AllowUsers list and a firewall (chapter 4.3) stop nearly all of it. fail2ban can block addresses that keep failing.', 'tip')}
''', kw=['sshd_config', 'sshd_config.d', 'PasswordAuthentication no', 'PermitRootLogin', 'prohibit-password', 'AllowUsers', 'AllowGroups', 'MaxAuthTries', 'sshd -t', 'sshd -T', 'systemctl reload ssh', 'SIGHUP', 'fail2ban', 'ssh hardening'])

K.lesson('practice', 'Practice: key login to the file server', f'''
<h3>Your turn</h3>
<p>You make a key, hang the padlock on the file server, copy something there, and then switch off passwords on the practice server. Pay attention to the order. First it must work with the key. Only then is the password taken away.</p>
{lab('SSH keys, aliases and a safer sshd', [
    ('Make an Ed25519 key pair at ~/.ssh/id_ed25519 with the comment learner@brainy and an empty passphrase.', 'ssh-keygen -t ed25519 -C "learner@brainy" -N "" -f ~/.ssh/id_ed25519', [{'exists': '~/.ssh/id_ed25519.pub'}]),
    ('Show the fingerprint of your public key.', 'ssh-keygen -lf ~/.ssh/id_ed25519.pub', [{'out': r'^256 SHA256:\S+ learner@brainy \(ED25519\)'}]),
    ('Write ~/.ssh/config with a Host fs whose HostName is files.shop.lab.', 'printf "Host fs\\n    HostName files.shop.lab\\n" > ~/.ssh/config', [{'has': ['~/.ssh/config', 'HostName files.shop.lab']}]),
    ('Install your public key on fs.', 'ssh-copy-id fs', [{'out': r'Number of key\(s\) added: 1'}]),
    ('Run hostname on fs.', 'ssh fs hostname', [{'out': '^files$'}]),
    ('Copy notes.txt from your home folder to your home folder on fs.', 'scp notes.txt fs:', [{'out': '100%'}]),
    ('List your home folder on fs.', 'ssh fs ls', [{'out': 'notes.txt'}]),
    ('In /etc/ssh/sshd_config, turn the line #PasswordAuthentication yes into PasswordAuthentication no.', "sudo sed -i 's/^#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config", [{'has': ['/etc/ssh/sshd_config', '\nPasswordAuthentication no']}]),
    ('Test the sshd configuration.', 'sudo sshd -t', [{'cmd': r'sshd\s+-t'}, {'code': 0}]),
    ('Reload the ssh service.', 'sudo systemctl reload ssh', [{'cmd': r'reload\s+ssh'}, {'code': 0}])])}
''', kw=['ssh lab', 'ssh-keygen practice', 'ssh-copy-id practice', 'scp practice', 'sshd hardening practice'])

K.lesson('levels', 'Remote access from school to research', f'''
<h3>When a hundred people have a hundred keys</h3>
<p>With three servers you put keys into files by hand. With three hundred servers and eighty people nobody knows any more whose key lies where. Someone leaves the company, and their padlock is still hanging on forty doors.</p>
<p>Large companies therefore use certificates. There is an office that everyone trusts. In the morning you prove yourself there and receive a kind of visitor&rsquo;s badge: &ldquo;This is Asha, valid until six this evening.&rdquo; The servers do not know Asha at all. They only know the stamp of the office. In the evening the badge is worthless, and when somebody leaves, they simply do not get a new one any more. Nobody has to run round to forty doors.</p>
{ladder(
    '<p>ssh lets you use another computer’s command line safely over the network. A key pair is like a lock and a key: the public half goes on the server, the private half stays with you.</p>',
    '<p>Use Ed25519 keys with passphrases and ssh-agent, one key per device, aliases in ~/.ssh/config, rsync over ssh for copies, tunnels for private services, and sshd with keys only, no root login and an AllowUsers list. Check host key fingerprints on the first visit.</p>',
    '<p>Teams use SSH certificates (ssh-keygen -s with a certificate authority) so servers trust one CA instead of many authorized_keys files, short-lived certificates from tools such as HashiCorp Vault or step-ca, hardware keys (FIDO2, ed25519-sk), bastion hosts with session recording, and configuration management (Ansible works over ssh) to keep hundreds of servers in step.</p>',
    '<p>Research looks at post-quantum key exchange (OpenSSH made sntrup761x25519 the default in 9.0 and added ML-KEM later), formal analysis of the SSH protocol, and attacks such as Terrapin (2023), which tampered with the handshake sequence numbers and led to the strict key exchange extension. Internet-wide scans study weak and shared host keys.</p>')}
{scene('the laptop that was stolen', '<p>A developer’s laptop was stolen from a car. Because the team used one key per device with a passphrase, the admin removed just that public key from authorized_keys on all servers with a short Ansible run, and nobody else had to change anything. A team that had copied one shared private key to everyone would have had to replace it everywhere at once. The team later moved to short-lived SSH certificates, which expire by themselves after a day.</p>')}
<h3>When the line breaks in the middle of the work</h3>
<p>You start an update on a server that takes half an hour, close the laptop, and the train goes into a tunnel. The connection is gone, and with it the shell, and with the shell the update, halfway through. You know the reason from the chapter on processes: the children receive the signal that the terminal has gone.</p>
<p>The remedy is a room on the server that remains standing when you leave. It is called <code>tmux</code>. You type <code>tmux</code>, work in it, and if the line breaks, everything goes on in there. After signing in again you type <code>tmux attach</code>, and it lies before you just as you left it, with the cursor in the same place. Make a habit of it: whatever takes longer than a minute on a remote computer takes place in tmux.</p>
<h3>A second example: the weather stations in the Pyrenees</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small association of hut keepers in the Pyrenees looks after nine weather stations. In each one there is a tiny Linux computer with a mobile connection. Iñaki looks after them from his kitchen. For years he had used the same password for all nine, and it was also written on a sheet in the club room.</p>
<p>One winter he looks at the log of a station by chance. 14,000 failed attempts, in one week. And one line with <code>Accepted password</code>, from an address that he does not know.</p>
<p>Nothing had been broken. Somebody had put a program there that was sending mails with advertising. The battery of the station had been empty every evening for weeks, and everyone had blamed the cold.</p>
<p>He sets up the station again. Then, at the kitchen table, he makes a key with a passphrase, and copies it with <code>ssh-copy-id</code> to all nine. In his <code>config</code> stand nine short names, <code>hut1</code> to <code>hut9</code>. Then he switches off the password, station by station. On each he leaves a second window open. At <code>hut4</code> this saves him. He had mistyped the name in <code>AllowUsers</code>, and the new window says &ldquo;Permission denied&rdquo;. In the old one he corrects it. To get to <code>hut4</code> it would have been six hours on foot, in the snow.</p>
<p>His colleague Maite gets a key of her own and not a copy of his. When she loses her laptop on a train in spring, he deletes one line on nine computers. It takes four minutes. He himself does not have to change anything.</p>
<h3>A wrong belief: a different port makes it safe</h3>
<p>&ldquo;I put ssh on port 2222, then nobody finds it.&rdquo; It becomes quieter in the log, that is true. The simplest programs only knock at 22. But all 65,535 doors of a computer can be tried out in a few minutes. If you hide the front door behind a bush, it still has to have a good lock. Do first what helps: keys, no root, no passwords. After that you can plant a bush as well if you like the peace and quiet.</p>
<h3>What you should take with you</h3>
<ul><li>Both sides prove themselves: the server with its host key, you with your key pair.</li><li>The <code>.pub</code> may be given to anybody. The other one never leaves your computer.</li><li>One key per device, with a passphrase, and the agent does the typing.</li><li><code>~/.ssh</code> 700, <code>authorized_keys</code> 600. If it does not work, look there first.</li><li><code>-L</code> opens a door with you. The address behind it is meant from the point of view of the server.</li><li>Before every reload <code>sshd -t</code>, and one connection stays open until the new one works.</li></ul>
<p>Something for today: look into your <code>~/.ssh</code> folder. Which keys are lying there, from when, and does each have a passphrase. <code>ssh-keygen -y -f</code> followed by the key file tells you: if it asks for one, it has one. If it does not ask, give it one now with <code>ssh-keygen -p -f</code>. It takes one minute, and you do not have to change anything on any server.</p>
''', kw=['SSH certificates', 'certificate authority', 'ssh-keygen -s', 'short-lived certificates', 'FIDO2', 'ed25519-sk', 'bastion', 'session recording', 'Ansible', 'post-quantum ssh', 'ML-KEM', 'Terrapin attack', 'strict key exchange'])

K.quiz('e', 'Which port does sshd listen on by default?', ['21', '22', '23', '443'], 1, 'Two twos.', '22.')
K.quiz('e', 'Which half of a key pair may you give to a server?', ['The private key', 'The public key (.pub)', 'Both', 'Neither'], 1, 'Public.', 'The private key never leaves your machine.')
K.quiz('e', 'Which command makes a new key pair?', ['ssh-add', 'ssh-keygen', 'ssh-copy-id', 'sshd'], 1, 'Key generator.', 'ssh-keygen -t ed25519.')
K.quiz('e', 'Which command copies a file to a server over ssh?', ['cp', 'scp', 'mv', 'ftp'], 1, 'Secure copy.', 'scp file host:path.')
K.quiz('m', 'Where does the server look for public keys that may log in as deploy?', ['/etc/ssh/keys', '/home/deploy/.ssh/authorized_keys', '/home/deploy/.ssh/known_hosts', '/etc/passwd'], 1, 'Authorized.', 'One key per line.')
K.quiz('m', 'What does ~/.ssh/known_hosts protect you from?', ['Viruses', 'Connecting to a server that pretends to be the one you know', 'Lost passwords', 'Slow networks'], 1, 'Host keys.', 'A changed key stops the login.')
K.quiz('m', 'What mode should a private key file have?', ['644', '600', '755', '777'], 1, 'Owner only.', 'ssh ignores keys others can read.')
K.quiz('m', 'Which command checks sshd_config for errors?', ['sshd -t', 'ssh -t', 'systemctl check ssh', 'sshd --lint'], 0, 'Test.', 'sshd -T prints the effective settings.')
K.quiz('m', 'What does ssh-agent do?', ['Logs every login', 'Holds unlocked keys so you type the passphrase once per session', 'Scans for open ports', 'Copies keys to servers'], 1, 'Agent.', 'Load keys with ssh-add.')
K.quiz('h', 'A service listens only on 127.0.0.1:5432 of a server. How can you reach it from your laptop?', ['It is impossible', 'ssh -L 5432:127.0.0.1:5432 server', 'scp', 'ssh -D 5432'], 1, 'Local forward.', 'Then connect to 127.0.0.1:5432 on the laptop.')
K.quiz('h', 'ssh shows REMOTE HOST IDENTIFICATION HAS CHANGED. What should you do first?', ['Delete known_hosts', 'Check the new fingerprint with the server’s admin before removing the old line', 'Use -o StrictHostKeyChecking=no', 'Reinstall ssh'], 1, 'Verify.', 'Only then ssh-keygen -R host.')
K.quiz('h', 'Why put sshd changes in /etc/ssh/sshd_config.d/ instead of editing the main file?', ['It is faster', 'Package updates keep your file, and the include sits near the top so it wins', 'sshd reads only that folder', 'It disables the main file'], 1, 'First value wins.', 'Updates may replace the main file.')
K.quiz('h', 'Why is ProxyJump safer than copying your key to the bastion?', ['It is faster', 'The private key stays on your laptop', 'It disables passwords', 'It hides your IP'], 1, 'Key stays home.', 'The second connection is tunnelled through the first.')
K.quiz('x', 'Why do teams with many servers move to SSH certificates?', ['They are shorter', 'Servers trust one CA, and certificates can expire by themselves', 'They need no private key', 'They work without sshd'], 1, 'One trust anchor.', 'No authorized_keys sprawl.')

K.calc('e', 'An Ed25519 public key is 256 bits. How many bytes is that?', '32', 'Divide by 8.', ['8 bits are 1 byte.', '256 ÷ 8.', eq('32 bytes')], check=32)
K.calc('e', 'MaxAuthTries is 3. A robot opens 40 connections. How many password guesses can it make at most?', '120', 'Tries per connection.', ['3 guesses per connection.', '40 connections.', eq('3 × 40 = 120')], check=120)
K.calc('m', 'A team of 12 people with 2 devices each uses one key per device. How many public keys does each server need?', '24', 'Keys per person.', ['Each device has its own key.', '12 × 2.', eq('24 keys')], check=24)
K.calc('m', 'An SHA256 fingerprint has 256 bits. In base64, each character holds 6 bits. How many characters does it need, rounded up?', '43', 'Divide and round up.', ['256 ÷ 6 = 42.67.', 'Round up.', eq('43 characters')], check=43)
K.calc('h', 'rsync sends only changed files. A site has 2000 files of 50 KB, and 30 changed. How many KB does the second run send, ignoring overhead?', '1500', 'Only the changed ones.', ['30 files changed.', '30 × 50 KB.', eq('1500 KB')], check=1500)
K.calc('h', 'scp copies 2 GB at 40 MB/s. About how many seconds does it take (1 GB = 1000 MB)?', '50', 'Size over speed.', ['2000 MB.', '2000 ÷ 40.', eq('50 s')], check=50)
K.calc('x', 'A brute force robot tries 10 passwords per second, all day. How many guesses is that in one day?', '864000', 'Seconds in a day.', ['A day has 86400 seconds.', '× 10.', eq('864000 guesses')], check=864000)

K.must('The login', 'Key exchange, then the host key checked against known_hosts, then user authentication with a key from authorized_keys, then the session. A changed host key stops the login.')
K.must('Keys', 'ssh-keygen -t ed25519 -C, a passphrase, ssh-agent and ssh-add. Private key 600, ~/.ssh 700, authorized_keys 600. One key per device.')
K.must('Daily use', 'ssh-copy-id HOST, ssh HOST CMD, aliases in ~/.ssh/config, scp, sftp and rsync over ssh, ssh -v for debugging.')
K.must('Tunnels', '-L local:host:port, -R, -D, -N -f, ProxyJump (-J) through a bastion.')
K.must('sshd', 'PasswordAuthentication no, PermitRootLogin no, AllowUsers, a file in sshd_config.d, sshd -t and -T, systemctl reload ssh, keep a session open.')

T = K.topic(
    slug='ssh', topic='ssh',
    step=(4, 'Networking and security', 'lx-admin-4', 'Configure and troubleshoot networks, log in and copy files securely with SSH, and protect a server with a firewall and sensible hardening.', 'Advanced'),
    title='SSH: keys, remote work, tunnels and a safe sshd', short='SSH', badge='4.2', minutes=60, added='2026-11-23',
    lead='Log in to other machines with ssh and key pairs, understand host keys and known_hosts, copy files with scp and rsync, reach private services through tunnels and jump hosts, and set up sshd so that password guessing gets nowhere.',
    desc='How ssh works, host keys and known_hosts, ssh-keygen with Ed25519, passphrases and ssh-agent, ssh-copy-id and authorized_keys, file modes, ~/.ssh/config aliases, scp, sftp and rsync over ssh, local and remote port forwarding, ProxyJump, sshd_config hardening with sshd -t and -T, all run for real with OpenSSH 9.6 in network namespaces.',
    summary='Key pairs, known hosts, logging in, copying files, tunnels, hardening sshd.',
    keywords=['ssh', 'sshd', 'ssh-keygen', 'ssh-copy-id', 'authorized_keys', 'known_hosts', 'ssh-agent', 'scp', 'sftp', 'rsync', 'ssh tunnel', 'ProxyJump', 'sshd_config'],
    recap='<p>ssh encrypts the connection, checks the server’s host key against known_hosts and logs you in with a key whose public half sits in authorized_keys. ~/.ssh/config holds aliases, scp and rsync copy files, -L and ProxyJump reach private machines, and sshd with keys only, no root login and a tested config keeps robots out.</p>')
