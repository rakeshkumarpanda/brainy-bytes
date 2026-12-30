# Foundations 2.2: your home defence lab. Checked against the VirtualBox user manual (chapter 6, virtual
# networking: NAT, bridged, host only and internal networks), the Wazuh quickstart (documentation.wazuh.com,
# version 4.14, all in one install with wazuh-install.sh -a, 4 vCPU, 8 GiB RAM, 50 GB for 1 to 25 agents), the
# Sysmon page on Microsoft Learn (v15.22, sysmon -accepteula -i config.xml), SwiftOnSecurity/sysmon-config and
# olafhartong/sysmon-modular on GitHub, the Suricata install guide (OISF PPA, suricata-update), the zeek/zeek
# Docker image, Security Onion 2.4 hardware requirements (eval 4 cores, 8 GB RAM minimum with 12 GB the bare
# minimum for a VM test, standalone 24 GB RAM, 200 GB, x86-64 only), the OWASP Juice Shop README (docker run
# --rm -p 127.0.0.1:3000:3000 bkimminich/juice-shop), the DVWA README (docker compose up -d, port 4280, default
# login admin and password), and the Microsoft Evaluation Center (Windows 11 Enterprise 90 day and Windows Server
# 180 day evaluations).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show, term
from cykit import talk
from ehkit import risk, teams, setup, detect, lab

chapter('eh-homelab')
K = Kit()

K.code('ram_plan', r'''
# Will my lab fit in my laptop's memory? Leave room for the laptop itself.
LAPTOP_RAM_GB = 16
HOST_NEEDS_GB = 4            # Windows or macOS plus a browser

lab = [
    ("Wazuh server (Ubuntu)", 8),
    ("Windows 11 evaluation with Sysmon", 4),
    ("Ubuntu target with Juice Shop", 2),
]

used = HOST_NEEDS_GB
for name, gb in lab:
    used += gb
    print(f"{name:36s} {gb:2d} GB   running total {used:2d} GB")
free = LAPTOP_RAM_GB - used
print("fits" if free >= 0 else "does not fit", f"(spare: {free} GB)")
print("Tip: run fewer machines at once, or give the Wazuh server the most memory.")
''')

K.code('port_audit', r'''
# Audit "docker ps" style port lists: a practice app should listen on 127.0.0.1 only, never on every interface.
ports = [
    ("juice-shop", "127.0.0.1:3000->3000/tcp"),
    ("dvwa", "0.0.0.0:4280->80/tcp"),
    ("wazuh-dashboard", "0.0.0.0:443->5601/tcp"),
    ("notes-app", "[::]:8080->8080/tcp"),
]

for name, mapping in ports:
    bind = mapping.rsplit(":", 1)[0]
    if bind in ("127.0.0.1", "[::1]"):
        verdict = "ok: only this computer can reach it"
    else:
        verdict = "OPEN to the network: bind it to 127.0.0.1 or firewall it"
    print(f"{name:16s} {mapping:28s} {verdict}")
''')

K.code('snapshot_plan', r'''
# Snapshots let you undo mistakes. Keep a clean one, and prune old working ones.
snapshots = ["clean-install", "sysmon-added", "work-01", "work-02", "work-03", "work-04", "work-05"]
KEEP_WORK = 2

base = [s for s in snapshots if not s.startswith("work-")]
work = [s for s in snapshots if s.startswith("work-")]
keep = base + work[-KEEP_WORK:]
drop = [s for s in snapshots if s not in keep]
print("keep:", keep)
print("delete:", drop)
''')

WAZUH = '''curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
sudo bash ./wazuh-install.sh -a
# at the end it prints the admin password: write it down
# then browse from your laptop to https://<server-ip>'''
SYSMON = '''REM run in an Administrator command prompt, inside the Windows practice VM
cd C:\\Tools\\Sysmon
Sysmon64.exe -accepteula -i sysmonconfig.xml
REM later, to load an updated config
Sysmon64.exe -c sysmonconfig.xml'''
SURICATA = '''sudo add-apt-repository ppa:oisf/suricata-stable
sudo apt update
sudo apt install suricata
sudo suricata-update            # downloads the free rule set
sudo systemctl restart suricata
tail -f /var/log/suricata/fast.log'''
TARGETS = '''# OWASP Juice Shop, reachable only from this computer
docker run --rm -p 127.0.0.1:3000:3000 bkimminich/juice-shop

# DVWA (Damn Vulnerable Web Application)
git clone https://github.com/digininja/DVWA.git
cd DVWA
docker compose up -d            # then open http://localhost:4280'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why every defender needs a lab', f'''
<h3>The model railway of the signal man</h3>
<p>There are people at the railway who have a model railway at home. This seems funny. But on it one can try out what happens if two trains want to enter the same track, without anybody losing an arm. In the real station one is allowed to see such a thing once in a working life, if one is unlucky.</p>
<p>A home lab is this model railway. On your laptop there is a small company: a server, a Windows computer, a network, a place where all the logs come together. You do something, and see what appears at the other end. Then you do it again. Reading about an alert is like reading about swimming.</p>
{wwh('A home lab is a few virtual machines on your own computer: defender tools, machines to protect, and safe training apps, all fenced off from your home network.',
     'You learn far faster by watching real logs and alerts than by reading about them, and you can practise without any legal or safety risk.',
     'Install a virtual machine program, choose safe network settings, add a log server, add a Windows and a Linux machine with monitoring, and run training apps bound to your own computer only.')}
{table(['Lab part', 'What it is', 'Chapter where you use it most'], [
    ['VirtualBox (or UTM, VMware)', 'Runs pretend computers inside your laptop', 'Every chapter'],
    ['Wazuh server', 'A free security platform: collects logs, runs rules, shows alerts', '5.1 SIEM in practice, 5.2 detection engineering'],
    ['Windows VM with Sysmon', 'A detailed record of programs, network connections and changes', '4.3 Windows hardening, 4.5 endpoint monitoring'],
    ['Ubuntu VM', 'A Linux machine to harden and watch', '4.2 Linux hardening'],
    ['Suricata and Zeek', 'Network sensors that watch traffic', '3.2 network detection'],
    ['Juice Shop and DVWA', 'Deliberately weak web apps for defensive practice', 'Section 2, defending web apps']])}
<h3>What you will really learn there</h3>
<p>When somebody logs in incorrectly five times, what does this look like in the log? How long does it take until the alert appears? What does an ordinary Tuesday look like, on which nothing at all is happening? This last question is the most important one, and it can hardly be learned from any book. Whoever does not know what quiet sounds like does not hear when something is wrong.</p>
<p>And you may break things. In a company one touches a server with great care. Here you press a button, &ldquo;back to yesterday&rdquo;, and everything is as it was.</p>
''', kw=['home lab', 'virtual machine', 'VirtualBox', 'Wazuh', 'Sysmon', 'Suricata', 'Zeek', 'Juice Shop', 'DVWA', 'snapshot'])

K.lesson('plan', 'Planning: memory, disk and what to run', f'''
<h3>Four guests and one sofa</h3>
<p>Before inviting guests one counts the places. A laptop has a certain amount of memory, 16 gigabytes for instance. This is the sofa. Each virtual machine takes up as much room as you give it, whether it is doing something or not. And your laptop itself also wants to sit.</p>
{run('ram_plan')}
<h3>Working it out</h3>
<p>The program begins with 4 for the laptop itself. Then the server for the logs, 8, makes 12. The Windows machine, 4, makes 16. The small Ubuntu, 2, makes 18. The sofa has 16. <code>does not fit (spare: -2 GB)</code>.</p>
<p>What happens if one tries it nevertheless? The laptop begins to move things from the memory to the disk and back, and everything becomes very slow, as if somebody constantly had to get up so that somebody else could sit. After ten minutes one gives up and believes that one is not suited to this.</p>
<p>The solution costs nothing. Not all of them at the same time. Today the server with Windows, tomorrow the server with Ubuntu. No lesson needs all of them.</p>
{table(['Machine', 'Memory', 'CPUs', 'Disk', 'Notes'], [
    ['Wazuh all in one (Ubuntu 24.04)', '8 GB', '4', '50 GB', 'Official minimum for 1 to 25 agents'],
    ['Windows 11 Enterprise evaluation', '4 GB', '2', '64 GB', 'Free 90 day evaluation from Microsoft'],
    ['Ubuntu Server target', '2 GB', '1 or 2', '20 GB', 'For Juice Shop, DVWA and Linux hardening'],
    ['Security Onion eval (optional)', '12 GB or more', '4', '200 GB', 'x86-64 only, not for Apple silicon']])}
{fxs(fx('Lab memory check', 'host needs + sum of VM memory &le; laptop memory', 'Leave at least 4 GB for the laptop itself.', key=True))}
{note('On a smaller laptop, use the Python programs and animations in these chapters, and run one virtual machine at a time. The lessons still work.', 'tip')}
<h3>If you have only 8 gigabytes</h3>
<p>Then a large part still works. The training apps in Docker need less than one. Suricata can read a recorded file, and for this no second machine is needed. Many exercises in this subject run directly in the browser. The large server for the logs you can leave out at first, and look at the logs with ordinary tools. This is even instructive. One sees what the big programs actually do for one.</p>
<p>And if somebody has an old computer in the cellar with 16 or 32 gigabytes, then it is perfect for this. It does not have to be fast. It only has to have a large sofa.</p>
''', kw=['RAM', 'memory planning', 'CPU', 'disk', 'Wazuh requirements', 'Security Onion requirements', 'Windows evaluation', 'Ubuntu Server'])

K.lesson('network', 'Fencing it in: safe network settings', f'''
<h3>The sandpit with an edge</h3>
<p>Children may throw sand around in a sandpit as much as they like. The edge is what makes this possible. Without the edge the sand would be in the kitchen after half an hour.</p>
<p>In your lab there are machines that are deliberately weak. They have holes, that is what they are there for. If one of these can be reached from your home network, then it is no longer a practice machine. Then it is a hole, right beside your telephone, your television and your parents&rsquo; laptop.</p>
{viz('ehlabnet')}
<h3>Going through four settings</h3>
<p>In the animation &ldquo;Host only&rdquo; is chosen. Four questions are asked. Can somebody from the internet get to it? No. A telephone in your WiFi? No. Your own laptop? Yes, otherwise you could not work with it. Another machine in the lab? Yes. This is how it should be.</p>
<p>Choose &ldquo;Bridged adapter&rdquo;. Suddenly the telephone can reach it. The program treats the machine as if it were a real device in the living room. For a hardened server this can be all right. For a deliberately weak one it never is.</p>
<p>&ldquo;Internal network&rdquo; is even stricter: only the machines among themselves, not even your laptop. &ldquo;NAT&rdquo; is the opposite of what one needs here, out to the internet yes, in no. It is right for the few minutes in which you install updates.</p>
{steps('Safe lab network rules', ['Deliberately weak machines use “Host only” or “Internal network”, never “Bridged”.',
       'Give a lab machine internet only for a few minutes to install updates, then switch back.',
       'Bind Docker practice apps to 127.0.0.1, for example -p 127.0.0.1:3000:3000.',
       'Check what is listening with docker ps, or ss -tlnp on Linux, after every new install.',
       'Never forward ports on your home router to a lab machine.'])}
<h3>Checking whether the edge is there</h3>
{run('port_audit')}
<p>Look only at the number in front of the colon. 127.0.0.1 means &ldquo;this computer only&rdquo;. It is an address that never leaves the house. <code>juice-shop</code> is fine. 0.0.0.0 means &ldquo;everybody who can reach me&rdquo;. With <code>dvwa</code> this is precisely what one does not want. <code>[::]</code> is the same thing in the newer way of writing addresses, and it is overlooked particularly often.</p>
<p>The difference when starting is one word: <code>-p 127.0.0.1:3000:3000</code> and not <code>-p 3000:3000</code>. Docker takes 0.0.0.0 if you say nothing. And it often does this past the firewall of the computer. So get into the habit of having a look after each new thing. It takes five seconds.</p>
{risk('A deliberately weak app on your home network can be reached by every device on it, including any device that is already infected. Bridged mode or a Docker port bound to 0.0.0.0 turns your practice target into a real hole in your home network.')}
''', kw=['NAT', 'bridged', 'host only', 'internal network', 'port forwarding', '127.0.0.1', '0.0.0.0', 'Docker port binding', 'ss -tlnp', 'isolation'])

K.lesson('wazuh', 'Install the defender’s console: Wazuh', f'''
<h3>The room with the monitors</h3>
<p>In a large department store there is a room in which all the cameras come together. Without this room there would be 60 cameras, and one would have to walk to 60 places.</p>
<p>Wazuh is this room, free of charge and open. On each machine there runs a small program, the agent. It sends what is happening to the server. The server compares it with thousands of rules and shows what is conspicuous. In addition it checks whether the settings are safe, and whether programs with known holes are installed. For learning it is ideal, since one gets in one piece what in large companies consists of five products.</p>
{setup('Wazuh all in one server', [
    ['Create the VM:', 'Ubuntu Server 24.04, 8 GB memory, 4 CPUs, 50 GB disk, network adapter “Host only”. Give it NAT as a second adapter only while installing.'],
    ['Install:', 'run the two commands below as a normal user with sudo rights. It takes 10 to 20 minutes.'],
    ['Log in:', 'from your laptop, browse to https://&lt;server ip&gt; and sign in as admin with the printed password. Accept the self signed certificate warning for this lab only.'],
    ['Add an agent:', 'in the dashboard choose Agents, then Deploy new agent, pick the operating system, type the server address and copy the command it gives you into the practice machine.'],
    ['Check:', 'the new agent should appear as Active within a minute, and its events appear under Threat Hunting.']])}
{show('install Wazuh (Ubuntu 24.04 lab server)', WAZUH, {1: 'Downloads the official install script for version 4.14. Check the quickstart page for the newest version number.', 2: '-a means all in one: indexer, server and dashboard on this one machine.'}, 'bash')}
{note('Change the admin password after the first login, keep the dashboard on the host only network, and take a snapshot once it works.', 'warn')}
<h3>What the two lines do</h3>
<p>The first fetches the installation script. The second starts it, and <code>-a</code> means &ldquo;everything on this one machine&rdquo;. In a company one would distribute it. At the very end a password appears. Copy it out at once. Every year thousands of people look for it afterwards.</p>
<p>You have certainly heard that one should not simply run a script from the internet. This is right, and it is also right here. Open it beforehand, read the first page, see that it comes from the address of the manufacturer. In your lab the damage would be small. But habits do not know in which room they are.</p>
<h3>The first evening</h3>
<p>When the agent is Active, do nothing for a quarter of an hour. Only look at what comes in. Hundreds of lines, and you have not done anything at all. This is the breathing of a computer. Then log in incorrectly three times, and look for it. You will need longer than you think. When you have found it, note down what it was called. This is your first detection.</p>
''', kw=['Wazuh', 'SIEM', 'agent', 'dashboard', 'wazuh-install.sh', 'all in one', 'quickstart', 'self signed certificate', 'deploy new agent'])

K.lesson('sysmon', 'Watch Windows closely: Sysmon', f'''
<h3>The ship&rsquo;s log</h3>
<p>A ship&rsquo;s log says when the ship put to sea, who was on watch, which course was steered, which other ship was met. If something happens later, one opens it. The ordinary log of Windows is a very brief one. &ldquo;Set sail. Returned.&rdquo;</p>
<p>Sysmon writes the detailed one. It is a free tool from Microsoft. Each program that starts, with the entire command and with who started it. Each connection to the outside. Each new file. Each question for an address.</p>
{setup('Sysmon on the Windows practice VM', [
    ['Get Windows:', 'download the free Windows 11 Enterprise evaluation (90 days) from the Microsoft Evaluation Center and install it in a VM with a “Host only” adapter.'],
    ['Get Sysmon:', 'download Sysmon.zip from Microsoft Learn (Sysinternals) and unzip it to <code>C:\\Tools\\Sysmon</code>.'],
    ['Get a config:', 'download sysmonconfig-export.xml from github.com/SwiftOnSecurity/sysmon-config, rename it sysmonconfig.xml and put it next to Sysmon64.exe.'],
    ['Install:', 'open Command Prompt as Administrator and run the commands below.'],
    ['Check:', 'open Event Viewer, then Applications and Services Logs, Microsoft, Windows, Sysmon, Operational. Start Notepad and look for a new Event ID 1.']])}
{show('install Sysmon (Windows, Administrator prompt)', SYSMON, {3: '-accepteula accepts the licence, -i installs the service and driver with your configuration file.', 5: '-c reloads a changed configuration without reinstalling.'}, 'cmd')}
{table(['Sysmon event ID', 'What it records', 'Why defenders care'], [
    ['1', 'Process created, with command line and hash', 'See exactly what ran, and who started it'],
    ['3', 'Network connection', 'Which program talked to which address'],
    ['11', 'File created', 'New files dropped in odd places'],
    ['13', 'Registry value set', 'Programs set to start at every boot'],
    ['22', 'DNS query', 'Which program looked up which domain']])}
<h3>Following one program</h3>
<p>You start Notepad. Event 1: process created, notepad.exe, started by explorer.exe, this is the desktop, so somebody clicked on it. Quite normal.</p>
<p>Now imagine you read: started was a command line, and it was started by Word. Hm. Why should a text program start a command line? Perhaps there is a harmless explanation. Mostly there is none. The interesting thing is that each half on its own would be harmless. Only the sentence &ldquo;who started whom&rdquo; makes it suspicious. The ordinary log of Windows would not have told you.</p>
<p>Without a configuration Sysmon writes too little or far too much. Therefore take one of the two well known ones, and only later start changing things in it. It is like with a recipe. Cook it once as it says, then improve it.</p>
''', kw=['Sysmon', 'Sysinternals', 'event ID 1', 'event ID 3', 'event ID 22', 'SwiftOnSecurity', 'sysmon-modular', 'Event Viewer', 'Windows evaluation', 'command line logging'])

K.lesson('netsensor', 'Watch the network: Suricata and Zeek', f'''
<h3>The bell and the notebook at the gate</h3>
<p>At the gate of a factory there are two people. One has a list of number plates that are being looked for. If one of them comes, she rings the bell. The other one rings nothing. He writes everything down, each car, in, out, when, how long, how heavy. In the evening nobody reads it. Three weeks later somebody asks, &ldquo;Has this white van ever been here before?&rdquo; And he opens his notebook.</p>
<p>Suricata is the first. It compares the traffic in the network with tens of thousands of rules, and raises an alert. Zeek is the second. It writes down each connection, each question for an address, each certificate, in tidy lines.</p>
{setup('Suricata on the Ubuntu lab machine', [
    ['Install:', 'add the official OISF package source and install, using the commands below.'],
    ['Rules:', 'suricata-update downloads the free Emerging Threats Open rule set.'],
    ['Interface:', 'in /etc/suricata/suricata.yaml set the af-packet interface to the lab network card (find its name with ip a).'],
    ['Watch:', 'tail the fast log while you use the training apps, and see which actions produce alerts.']])}
{show('install Suricata (Ubuntu)', SURICATA, {1: 'The OISF stable package source, maintained by the Suricata team.', 4: 'Fetches and enables the free rule set.', 6: 'One line per alert: time, rule, source and destination.'}, 'bash')}
<h3>Why one needs both</h3>
<p>The bell only knows what is on the list. The van that comes for the first time today is not on it. The notebook knows everything but says nothing by itself. Somebody has to ask. In the chapter on network detection you will see how a question to the notebook finds something that no rule knew about.</p>
{term(['$ docker run --rm zeek/zeek zeek --version', 'zeek version 8.x', '# Zeek also ships as packages, see zeek.org, Get Zeek'], 'Try Zeek with Docker')}
<h3>What one sees and what not</h3>
<p>Nearly everything on the web is encrypted today. So the sensor does not see what is in the letter. But it sees the envelope: from whom, to whom, when, how thick, how often. This is a surprising amount. If a computer sends a letter of the same size to the same address every 60 seconds, day and night, then one does not have to read it in order to become curious.</p>
''', kw=['Suricata', 'Zeek', 'IDS', 'network sensor', 'suricata-update', 'Emerging Threats', 'fast.log', 'af-packet', 'Security Onion', 'network logs'])

K.lesson('targets', 'Safe training apps and legal practice sites', f'''
<h3>The driving school car</h3>
<p>A car from a driving school has a second brake pedal and a large sign on the roof. It is built so that somebody can make mistakes with it. Nobody would take an ordinary car from the road and say, &ldquo;It is standing there anyway.&rdquo;</p>
<p>Training apps are these cars. OWASP Juice Shop is a small online shop full of deliberate mistakes. DVWA is older and simpler, with one mistake on each page and a switch with which one can compare the weak version with the safe one. Both run on your computer.</p>
{show('start the training apps (bound to this computer only)', TARGETS, {2: '127.0.0.1 in front of the port means only your own computer can open it.', 7: 'Read the compose file first and make sure the port is bound to 127.0.0.1 before starting.'}, 'bash')}
{table(['Practice place', 'Where it runs', 'Good for defenders because'], [
    ['OWASP Juice Shop', 'Docker on your computer', 'Modern app, rich logs, many guided challenges to observe'],
    ['DVWA', 'Docker on your computer', 'Each flaw on one page with low to impossible levels, so you can compare the weak and the fixed code'],
    ['PortSwigger Web Security Academy', 'PortSwigger’s own servers', 'Free labs with written explanations of each fix'],
    ['Your own small app', 'Your computer', 'Practise secure coding fixes from Section 2']])}
<h3>What a defender does with them</h3>
<p>Most of the instructions on the internet end when a mistake has been found. For you it only begins there. You have the log of the web server open in a second window. You do the exercise that the app guides you through, and look. Which line has appeared? What is different about it from an ordinary one? If you got 10,000 lines tomorrow, by what would you find this one? And then: what would have to be changed in the code so that it does not happen?</p>
<p>With DVWA it is easy to see. Set the switch to &ldquo;low&rdquo; and look at the code. Then to &ldquo;impossible&rdquo; and look again. Often there are only two lines of difference, and these two lines are the entire chapter on this subject.</p>
{lab('Change DVWA’s default login (admin and password) straight away, even in a lab. Keep every training app bound to 127.0.0.1 or on a host only network. Practise only on your own copies and on sites whose rules invite you, such as the PortSwigger Academy labs.')}
''', kw=['OWASP Juice Shop', 'DVWA', 'PortSwigger Web Security Academy', 'Docker', 'docker compose', 'training app', 'legal practice', 'security level'])

K.lesson('hygiene', 'Snapshots, updates and lab hygiene', f'''
<h3>The workshop on Saturday evening</h3>
<p>A joiner sweeps the workshop on Saturday evening. Not because of the looks. On Monday morning he wants to find the chisel straight away.</p>
<p>A lab becomes untidy quickly. After four weeks there are 30 snapshots, the disk is full, and nobody remembers which machine has which password.</p>
{run('snapshot_plan')}
<h3>Which snapshots stay</h3>
<p>A snapshot is a photo of the machine to which one can return. The program keeps two sorts. The ones with a name, <code>clean-install</code> and <code>sysmon-added</code>. These are the fixed points. And the last two of the ones that were made in between. The three older ones go. Each snapshot holds on to everything that has changed since then, and after a few weeks this can be 20 gigabytes each.</p>
{steps('Lab hygiene checklist', ['Snapshot every machine after install and after adding monitoring.',
       'Keep two recent working snapshots, delete the rest.',
       'Update Wazuh, Windows and Ubuntu monthly, with the internet adapter switched on only during updates.',
       'Use lab only passwords, stored in a password manager.',
       'Keep a lab notebook of machines, addresses and changes.',
       'Shut down machines you are not using to save memory.'])}
<h3>The notebook</h3>
<p>The most inconspicuous point on the list is the notebook. &ldquo;14 March. Set up agent on Windows. Did not appear. The reason was the time, the VM was four hours behind.&rdquo; Three lines. In half a year you will have the same problem at work, and you will know where it is written.</p>
<p>This notebook is by the way also the best thing that you can show in an interview. Not the certificate. &ldquo;Here are 60 evenings. This one was the most interesting.&rdquo;</p>
<p>And one thing that is broken again and again: never a real password in the lab, and never real data. The lab is there to be broken. Whatever is in it is broken too.</p>
''', kw=['snapshot', 'updates', 'lab notebook', 'passwords', 'hygiene', 'disk space'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>One virtual machine on a host only network. Training apps bound to 127.0.0.1. Snapshots before changes.</p>',
    '<p>Wazuh server, Windows with Sysmon and an agent, Ubuntu with Suricata, Juice Shop and DVWA, memory planning, port audits.</p>',
    '<p>A copy of a small company: Active Directory, several subnets, Zeek and Suricata on a sensor, the whole lab rebuilt from code with tools such as Vagrant or Terraform.</p>',
    '<p>Detection research labs that replay recorded attack data, test new rules automatically and publish results for others to reuse.</p>')}
{grow('Build one fenced in practice machine.', 'Run a small SIEM lab with agents and read alerts.', 'Automate a company sized lab for testing detections.')}
<h3>What does all of this cost</h3>
<p>Nothing at all to begin with. All the programs named here are free, and Windows can be tried out for 90 days. If the laptop has 8 gigabytes and there is a free slot, then 16 more cost about 40 dollars. An office computer from the second hand shop with 32 gigabytes is available for 150 to 200. It uses perhaps 40 watts. If it runs for three hours on 20 evenings a month, these are 2.4 kilowatt hours. So less than a dollar.</p>
<p>Compare this with renting in the cloud. A machine with 8 gigabytes costs about 50 dollars a month if one forgets to switch it off. And one does forget it. Begin at home.</p>
<p>More expensive than all of this is time. One evening for the server, one for Windows, one for the network. If it takes you a week, then you are of average speed. The error messages on the way are not a waste of time. They are the subject.</p>
<h3>A second example: the avalanche dog school in Andermatt</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Corsin Furger trains dogs that search for people buried in avalanches. He cannot practise in a real avalanche. So behind his house there is a field with snow, about as large as two tennis courts, with a fence around it.</p>
<p>In the first winter there was no fence. He hid his jacket, the dog looked for it, found it and was so pleased that he ran on, over the road, into the village, and dug up the flower bed of the vicarage. &ldquo;He did nothing wrong,&rdquo; said Corsin. &ldquo;I had forgotten the edge.&rdquo; Now there is a fence, and before each practice he walks along it once.</p>
<p>On the field there are four holes with lids. At first he wanted to practise with everything at once: three dogs, two helpers, wind machine, drone. After an hour everybody was shouting and nobody knew which dog had found what. Now there is one dog and one hole. &ldquo;If I only have two hours of light,&rdquo; he says, &ldquo;then I do not want to spend them on sorting things out.&rdquo;</p>
<p>What helped him the most was something dull. On the first afternoon with each new dog nothing is buried. He sits down and watches. How does she walk when there is nothing? Where does she sniff out of boredom? How does she hold her tail? The new helper found this a waste of a day. In February the dog Nira stopped for half a second at a place, with her tail a little higher than otherwise. The helper saw nothing. Corsin began to dig. &ldquo;How did you know that?&rdquo; &ldquo;I know what she looks like when nothing is there.&rdquo;</p>
<p>He has a notebook. Date, wind, temperature, depth, seconds. &ldquo;17 January, minus 12, 80 centimetres, 210 seconds. 18 January, same place, 40 seconds. Remembered it, does not count.&rdquo; Since that day he smooths the field after each practice, so that everything is as it was before. This takes twenty minutes, and nobody likes doing it.</p>
<p>In one year the municipality offered him the real slope above the village for practising. &ldquo;There you would have proper conditions.&rdquo; He declined. Under the slope there are eleven houses. &ldquo;I practise in a place where I may make mistakes,&rdquo; he said. &ldquo;So that I do not make them up there.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;First I need good equipment, then I will begin.&rdquo; People spend weeks comparing servers and never install anything. Begin with what is standing in front of you. One virtual machine, one log, one question. The equipment that you really need will become clear by itself, at the moment at which you run into a wall. And then you will also know why.</p>
''', kw=['beginner', 'expert', 'lab career', 'Vagrant', 'Terraform'])

K.lesson('recap', 'Chapter summary', f'''
<p>Draw your lab on a sheet of paper before you build it. Each machine a box, with its memory in it. Add it up. Does it fit on your sofa? Then draw the edge around it, and check for each line whether it crosses the edge.</p>
<p>And do one thing today, even if you install nothing. Look for the log on your own computer, the Event Viewer on Windows, Console on the Mac, <code>journalctl</code> on Linux. Look at the last ten minutes. How much was going on, although you were only reading?</p>
{recap([
    '<b>Purpose</b>: a private, legal place to see real logs and alerts, break things and undo them.',
    '<b>Plan</b>: host needs + VM memory &le; laptop memory. Wazuh all in one: 4 vCPU, 8 GB, 50 GB. Security Onion needs far more.',
    '<b>Network</b>: weak machines on host only or internal networks, never bridged. Docker apps on 127.0.0.1.',
    '<b>Tools</b>: Wazuh (SIEM and agents), Sysmon (events 1, 3, 11, 13, 22), Suricata (alerts) and Zeek (connection logs).',
    '<b>Targets</b>: Juice Shop, DVWA (change admin and password), PortSwigger Academy labs. Nothing else.',
    '<b>Hygiene</b>: snapshots, updates, lab only passwords, a notebook.'],
    'Section 2: defending web applications against the OWASP Top 10:2025.')}
{files('Two tasks: a lab memory checker and a port binding audit.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which VirtualBox network mode should a deliberately weak practice machine use?', ['Bridged', 'Host only or internal network', 'Any mode', 'Whatever is fastest'], 1, 'Fence it in.', 'Bridged puts it on your home network where every device can reach it.')
K.quiz('e', 'What does binding a Docker app to 127.0.0.1 mean?', ['It is faster', 'Only this computer can reach it', 'It is on the internet', 'It uses IPv6'], 1, 'Loopback.', '127.0.0.1 is the address for “this computer only”.')
K.quiz('e', 'What does Wazuh do in the lab?', ['Plays music', 'Collects logs from agents, runs rules and shows alerts', 'Blocks all traffic', 'Edits videos'], 1, 'A small SIEM.', 'It is a free security platform with a dashboard.')
K.quiz('e', 'Why take a snapshot after installing monitoring?', ['To print it', 'So you can return to a working state in seconds', 'To share it online', 'It is required by law'], 1, 'Undo button.', 'Snapshots let you break things safely.')
K.quiz('m', 'Which Sysmon event ID records a new process with its command line?', ['1', '3', '11', '22'], 0, 'The first one.', 'Event ID 1 is process creation.')
K.quiz('m', 'What is the main difference between Suricata and Zeek?', ['There is none', 'Suricata mainly alerts on rule matches, Zeek writes detailed logs of all traffic', 'Zeek is only for Windows', 'Suricata is a database'], 1, 'Alerts versus records.', 'Both are network sensors with different strengths.')
K.quiz('m', 'A docker ps line shows 0.0.0.0:4280->80/tcp for DVWA. What should you do?', ['Nothing', 'Rebind it to 127.0.0.1 or block it with a firewall', 'Open it on the router', 'Change it to port 80'], 1, 'Every interface.', '0.0.0.0 listens on all networks, so others can reach it.')
K.quiz('m', 'What is the official minimum memory for the Wazuh all in one server with up to 25 agents?', ['1 GB', '4 GB', '8 GB', '64 GB'], 2, 'Quickstart table.', '4 vCPU, 8 GB memory, 50 GB disk.')
K.quiz('m', 'Sysmon does nothing useful until you give it what?', ['A licence key', 'A configuration file that says what to record', 'An internet connection', 'A second screen'], 1, 'What to log.', 'SwiftOnSecurity’s config is a common starting point.')
K.quiz('h', 'A 16 GB laptop needs 4 GB for itself. Wazuh needs 8 GB and Windows needs 4 GB. Can you also run a 2 GB Ubuntu VM at the same time?', ['Yes, with 2 GB spare', 'No, it would need 18 GB', 'Yes, exactly 16 GB', 'Memory does not matter'], 1, 'Add it up.', '4 + 8 + 4 + 2 = 18 GB, more than 16.')
K.quiz('h', 'Why give a lab machine internet only briefly?', ['Internet is slow', 'A weak machine with internet access could be reached or misused, so limit exposure to update time', 'Updates need no internet', 'It saves memory'], 1, 'Least exposure.', 'Switch the NAT adapter on for updates, then off.')
K.quiz('h', 'Why can Security Onion not run on an Apple silicon Mac?', ['It needs Windows', 'It supports x86-64 processors only', 'It is paid', 'It needs a GPU'], 1, 'Processor type.', 'Its documentation lists x86-64 only.')
K.quiz('x', 'In the style of a lab design interview: which combination best fences a three machine lab where VMs must talk to each other but not to your laptop?', ['All bridged', 'Internal network on every VM', 'NAT with port forwarding', 'Host only plus bridged'], 1, 'VM to VM only.', 'An internal network connects only VMs on the same named network.')
K.quiz('x', 'Which practice place runs on its own servers with rules that invite you to practise there?', ['DVWA', 'Juice Shop on your laptop', 'PortSwigger Web Security Academy', 'Your school website'], 2, 'Hosted labs.', 'The others run on your own computer.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Host needs 4 GB, Wazuh 8 GB, Windows 4 GB. Total memory needed?', '16', 'Add them.', ['4 + 8 = 12.', '12 + 4.', eq('16 GB')], check=4 + 8 + 4)
K.calc('e', 'A laptop has 32 GB. Host needs 4 GB. How many 4 GB VMs fit?', '7', '(32 &minus; 4) / 4.', ['Free = 28 GB.', '28 / 4.', eq('7 VMs')], check=(32 - 4) // 4)
K.calc('e', 'Wazuh keeps about 90 days of alerts in 50 GB. Roughly how many GB per day? Round to 2 decimals.', '0.56', '50 / 90.', ['Divide storage by days.', '50 / 90 = 0.5556.', eq('&asymp; 0.56 GB per day')], check=round(50 / 90, 2))
K.calc('m', 'A Windows evaluation lasts 90 days. Started on day 10 of the year, on which day does it end?', '100', '10 + 90.', ['Start day 10.', 'Add 90.', eq('day 100')], check=10 + 90)
K.calc('m', 'Three VMs with disks of 50, 64 and 20 GB, plus 2 snapshots each of about 10% of its disk. Total disk in GB?', '160.8', 'Disks plus 20% extra.', ['Disks: 134 GB.', 'Snapshots: 2 &times; 10% = 20% of 134 = 26.8.', eq('160.8 GB')], check=round(134 * 1.2, 1))
K.calc('m', 'Security Onion standalone needs 24 GB. Your desktop has 32 GB and the host needs 4 GB. How much is left for other VMs?', '4', '32 &minus; 4 &minus; 24.', ['Free after host: 28 GB.', 'Minus 24.', eq('4 GB')], check=32 - 4 - 24)
K.calc('h', 'An audit finds 3 of 8 lab ports bound to 0.0.0.0. What percent are exposed?', '37.5', '3 / 8.', ['3 / 8 = 0.375.', 'Times 100.', eq('37.5%')], check=3 / 8 * 100)
K.calc('h', 'You keep a clean snapshot, a monitoring snapshot and the 2 newest of 9 working snapshots. How many snapshots do you delete?', '7', '9 &minus; 2.', ['Base snapshots are always kept.', 'Of 9 working, keep 2.', eq('delete 7')], check=9 - 2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fits', 'e', 'Will the lab fit?',
         '<p>Write <code>fits(laptop_gb, host_gb, vms)</code> where vms is a list of memory sizes in GB. Return the spare memory (laptop minus host minus all VMs) if it is 0 or more, or <code>None</code> if the lab does not fit.</p>',
         '''
def fits(laptop_gb, host_gb, vms):
    # your code here
    pass
''', [('fits(16, 4, [8, 4])', 0), ('fits(16, 4, [8, 4, 2])', None), ('fits(32, 4, [])', 28)],
         '''
def fits(laptop_gb, host_gb, vms):
    spare = laptop_gb - host_gb - sum(vms)
    return spare if spare >= 0 else None
''', 'Subtract the host and the sum of the list.', '<p>Planning memory first avoids a lab that freezes your laptop when every machine starts.</p>')
K.assign('exposed', 'm', 'A port binding audit',
         '<p>Write <code>exposed(mappings)</code>. Each mapping looks like <code>"127.0.0.1:3000-&gt;3000/tcp"</code>. Return the sorted list of host ports (as ints) whose bind address is not 127.0.0.1 or [::1].</p>',
         '''
def exposed(mappings):
    # your code here
    pass
''', [('exposed(["127.0.0.1:3000->3000/tcp", "0.0.0.0:4280->80/tcp"])', [4280]),
      ('exposed(["[::]:8080->8080/tcp", "[::1]:9000->9000/tcp"])', [8080]), ('exposed([])', [])],
         '''
def exposed(mappings):
    out = []
    for m in mappings:
        left = m.split("->")[0]
        bind, port = left.rsplit(":", 1)
        if bind not in ("127.0.0.1", "[::1]"):
            out.append(int(port))
    return sorted(out)
''', 'Split at "-&gt;", then split the left part at its last colon.', '<p>Running a check like this after every install catches the common mistake of a training app listening on every network.</p>')

K.must('Lab purpose', 'Private virtual machines on your own computer, fenced off. Watch real logs and alerts, break and undo with snapshots. Legal and safe.')
K.must('Sizing', 'host + VMs &le; laptop memory. Wazuh all in one 4 vCPU, 8 GB, 50 GB (1 to 25 agents). Security Onion eval at least 12 GB, standalone 24 GB, x86-64 only.')
K.must('Network', 'Weak machines on host only or internal networks, never bridged. Docker -p 127.0.0.1:PORT:PORT. Check with docker ps or ss -tlnp. No router port forwarding.')
K.must('Defender tools', 'Wazuh (wazuh-install.sh -a, agents from the dashboard). Sysmon (-accepteula -i config, events 1, 3, 11, 13, 22). Suricata (OISF PPA, suricata-update). Zeek logs.')
K.must('Targets', 'Juice Shop (docker run, port 3000), DVWA (docker compose, port 4280, change admin and password), PortSwigger Academy labs. Nothing else.')

T = K.topic(
    slug='eh-homelab', topic='eh-homelab', step=(2, 'Maps and a safe lab', 'eh-f2', 'The frameworks defenders plan with, and a safe lab of your own to practise in.', 'Foundations of defence'),
    title='Your home defence lab: VirtualBox, Wazuh, Sysmon, Suricata and safe training apps', short='Home defence lab', badge='2.2', minutes=90,
    lead='Build a private lab on your own computer: plan memory, fence machines in with safe network settings, install Wazuh, Sysmon and Suricata step by step, and run Juice Shop and DVWA safely for defensive practice.',
    desc='home lab, VirtualBox, NAT, bridged, host only, internal network, Docker, 127.0.0.1, Wazuh, agent, Sysmon, event ID, SwiftOnSecurity, Suricata, Zeek, Security Onion, OWASP Juice Shop, DVWA, PortSwigger Web Security Academy, snapshot, Windows evaluation',
    summary='Planning a lab, safe network modes, installing Wazuh, Sysmon and Suricata, training apps bound to localhost, and lab hygiene.',
    keywords=['home lab', 'VirtualBox', 'Wazuh', 'Sysmon', 'Suricata', 'Zeek', 'Juice Shop', 'DVWA'],
    recap='<p>A fenced in lab with Wazuh, Sysmon and Suricata watching deliberately weak apps that only your own computer can reach is the safest way to learn defence.</p>',
    added='2026-12-02')
