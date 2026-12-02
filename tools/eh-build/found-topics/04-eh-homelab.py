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
{talk('Reading about logs and alerts is useful, but defenders really learn by seeing them happen. A home lab is a small, private copy of a company network running inside your own laptop. In it you can install the same defender tools that real security teams use, run safe training apps that are deliberately weak, and watch exactly what appears in the logs when something unusual happens. Because everything is yours and fenced off from the rest of the world, it is legal and safe. You can also break things and undo them in a second with snapshots. Most professional defenders built a lab like this when they were learning, and many still keep one to test new rules before using them at work.')}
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
''', kw=['home lab', 'virtual machine', 'VirtualBox', 'Wazuh', 'Sysmon', 'Suricata', 'Zeek', 'Juice Shop', 'DVWA', 'snapshot'])

K.lesson('plan', 'Planning: memory, disk and what to run', f'''
{talk('The biggest limit for a home lab is memory. Each virtual machine needs its own share, and your laptop needs some for itself. The Wazuh documentation says its all in one server needs 4 virtual CPUs and 8 gigabytes of memory for up to 25 monitored machines. A Windows practice machine runs comfortably with 4 gigabytes, and a small Ubuntu server with 2. On a 16 gigabyte laptop that is already tight, so most learners run only the machines they need for today’s lesson. Security Onion, a complete free network monitoring platform, needs much more, at least 12 gigabytes even for a quick test, and its documentation lists 24 gigabytes for a standalone install, so it suits a desktop with lots of memory or a spare old PC.')}
{run('ram_plan')}
{table(['Machine', 'Memory', 'CPUs', 'Disk', 'Notes'], [
    ['Wazuh all in one (Ubuntu 24.04)', '8 GB', '4', '50 GB', 'Official minimum for 1 to 25 agents'],
    ['Windows 11 Enterprise evaluation', '4 GB', '2', '64 GB', 'Free 90 day evaluation from Microsoft'],
    ['Ubuntu Server target', '2 GB', '1 or 2', '20 GB', 'For Juice Shop, DVWA and Linux hardening'],
    ['Security Onion eval (optional)', '12 GB or more', '4', '200 GB', 'x86-64 only, not for Apple silicon']])}
{fxs(fx('Lab memory check', 'host needs + sum of VM memory &le; laptop memory', 'Leave at least 4 GB for the laptop itself.', key=True))}
{note('On a smaller laptop, use the Python programs and animations in these chapters, and run one virtual machine at a time. The lessons still work.', 'tip')}
''', kw=['RAM', 'memory planning', 'CPU', 'disk', 'Wazuh requirements', 'Security Onion requirements', 'Windows evaluation', 'Ubuntu Server'])

K.lesson('network', 'Fencing it in: safe network settings', f'''
{talk('The most important setting in your lab is the network. VirtualBox offers several modes. NAT hides the virtual machine behind your laptop, so it can reach the internet but nothing can reach it unless you add port forwarding. Bridged puts the virtual machine straight onto your home network as if it were another real device, so every phone and smart TV on your WiFi can reach it. Host only creates a private network between your laptop and its virtual machines, with no internet. Internal network connects only virtual machines to each other. A deliberately weak practice machine must use host only or internal, never bridged. The same idea applies to Docker. When you start a practice app, bind it to 127 dot 0 dot 0 dot 1, the address that means “this computer only”, so nothing else on your network can reach it.')}
{viz('ehlabnet')}
{run('port_audit')}
{steps('Safe lab network rules', ['Deliberately weak machines use “Host only” or “Internal network”, never “Bridged”.',
       'Give a lab machine internet only for a few minutes to install updates, then switch back.',
       'Bind Docker practice apps to 127.0.0.1, for example -p 127.0.0.1:3000:3000.',
       'Check what is listening with docker ps, or ss -tlnp on Linux, after every new install.',
       'Never forward ports on your home router to a lab machine.'])}
{risk('A deliberately weak app on your home network can be reached by every device on it, including any device that is already infected. Bridged mode or a Docker port bound to 0.0.0.0 turns your practice target into a real hole in your home network.')}
''', kw=['NAT', 'bridged', 'host only', 'internal network', 'port forwarding', '127.0.0.1', '0.0.0.0', 'Docker port binding', 'ss -tlnp', 'isolation'])

K.lesson('wazuh', 'Install the defender’s console: Wazuh', f'''
{talk('Wazuh is a free and open source security platform. Its server collects logs from small programs called agents that you install on each machine, checks them against thousands of built in rules, and shows alerts on a web dashboard. It also checks configurations against hardening benchmarks and lists known vulnerabilities in installed software. That makes it a complete small SIEM for learning. The quickstart installs everything on one Ubuntu machine with a single script. At the end the script prints an admin password, so copy it somewhere safe. Then you add agents from the dashboard, which writes the exact install command for each operating system for you.')}
{setup('Wazuh all in one server', [
    ['Create the VM:', 'Ubuntu Server 24.04, 8 GB memory, 4 CPUs, 50 GB disk, network adapter “Host only”. Give it NAT as a second adapter only while installing.'],
    ['Install:', 'run the two commands below as a normal user with sudo rights. It takes 10 to 20 minutes.'],
    ['Log in:', 'from your laptop, browse to https://&lt;server ip&gt; and sign in as admin with the printed password. Accept the self signed certificate warning for this lab only.'],
    ['Add an agent:', 'in the dashboard choose Agents, then Deploy new agent, pick the operating system, type the server address and copy the command it gives you into the practice machine.'],
    ['Check:', 'the new agent should appear as Active within a minute, and its events appear under Threat Hunting.']])}
{show('install Wazuh (Ubuntu 24.04 lab server)', WAZUH, {1: 'Downloads the official install script for version 4.14. Check the quickstart page for the newest version number.', 2: '-a means all in one: indexer, server and dashboard on this one machine.'}, 'bash')}
{note('Change the admin password after the first login, keep the dashboard on the host only network, and take a snapshot once it works.', 'warn')}
''', kw=['Wazuh', 'SIEM', 'agent', 'dashboard', 'wazuh-install.sh', 'all in one', 'quickstart', 'self signed certificate', 'deploy new agent'])

K.lesson('sysmon', 'Watch Windows closely: Sysmon', f'''
{talk('Windows keeps logs, but by default they miss many details defenders need. Sysmon, short for System Monitor, is a free Microsoft tool from the Sysinternals team that adds them. It records every program that starts with its full command line and a hash of the file, every network connection with the program that made it, new files, registry changes, DNS queries and more, each as a numbered event. Sysmon does nothing until you give it a configuration that says what to record. Two well known free configurations are SwiftOnSecurity’s sysmon config, which is a good starting point, and Olaf Hartong’s sysmon modular. Once installed, the Wazuh agent on the same machine can send Sysmon events to your Wazuh server.')}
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
''', kw=['Sysmon', 'Sysinternals', 'event ID 1', 'event ID 3', 'event ID 22', 'SwiftOnSecurity', 'sysmon-modular', 'Event Viewer', 'Windows evaluation', 'command line logging'])

K.lesson('netsensor', 'Watch the network: Suricata and Zeek', f'''
{talk('Logs from machines tell you what happened on each computer. Network sensors tell you what travelled between them. Suricata is a free intrusion detection system: it compares traffic with tens of thousands of rules and writes an alert when something matches, such as a known harmful download or a connection to a known bad address. Zeek is different. It does not mainly alert. It writes tidy logs of every connection, every DNS lookup, every web request and every certificate it sees, which are perfect for hunting later. In a lab, run Suricata on the Ubuntu machine and watch its fast log while you browse the training apps. Chapter 3.2 builds on this. If you have a powerful desktop, Security Onion bundles Suricata, Zeek and a full dashboard in one install.')}
{setup('Suricata on the Ubuntu lab machine', [
    ['Install:', 'add the official OISF package source and install, using the commands below.'],
    ['Rules:', 'suricata-update downloads the free Emerging Threats Open rule set.'],
    ['Interface:', 'in /etc/suricata/suricata.yaml set the af-packet interface to the lab network card (find its name with ip a).'],
    ['Watch:', 'tail the fast log while you use the training apps, and see which actions produce alerts.']])}
{show('install Suricata (Ubuntu)', SURICATA, {1: 'The OISF stable package source, maintained by the Suricata team.', 4: 'Fetches and enables the free rule set.', 6: 'One line per alert: time, rule, source and destination.'}, 'bash')}
{term(['$ docker run --rm zeek/zeek zeek --version', 'zeek version 8.x', '# Zeek also ships as packages, see zeek.org, Get Zeek'], 'Try Zeek with Docker')}
''', kw=['Suricata', 'Zeek', 'IDS', 'network sensor', 'suricata-update', 'Emerging Threats', 'fast.log', 'af-packet', 'Security Onion', 'network logs'])

K.lesson('targets', 'Safe training apps and legal practice sites', f'''
{talk('To see what an attack looks like in the logs, defenders need something that gets attacked. Training apps are built for exactly this. OWASP Juice Shop is a modern online shop full of deliberate flaws, maintained by the OWASP foundation. DVWA, the Damn Vulnerable Web Application, is an older and simpler PHP app with each flaw on its own page and a security level switch. Both run in Docker on your own computer. In this subject you use them as a defender. You switch on logging, watch the web server log and the Suricata alerts while you follow the app’s own guided exercises, and then build the fix in code or configuration. Online, the PortSwigger Web Security Academy offers free interactive labs on its own servers, with rules that invite you to practise there. Never practise against any other site.')}
{show('start the training apps (bound to this computer only)', TARGETS, {2: '127.0.0.1 in front of the port means only your own computer can open it.', 7: 'Read the compose file first and make sure the port is bound to 127.0.0.1 before starting.'}, 'bash')}
{table(['Practice place', 'Where it runs', 'Good for defenders because'], [
    ['OWASP Juice Shop', 'Docker on your computer', 'Modern app, rich logs, many guided challenges to observe'],
    ['DVWA', 'Docker on your computer', 'Each flaw on one page with low to impossible levels, so you can compare the weak and the fixed code'],
    ['PortSwigger Web Security Academy', 'PortSwigger’s own servers', 'Free labs with written explanations of each fix'],
    ['Your own small app', 'Your computer', 'Practise secure coding fixes from Section 2']])}
{lab('Change DVWA’s default login (admin and password) straight away, even in a lab. Keep every training app bound to 127.0.0.1 or on a host only network. Practise only on your own copies and on sites whose rules invite you, such as the PortSwigger Academy labs.')}
''', kw=['OWASP Juice Shop', 'DVWA', 'PortSwigger Web Security Academy', 'Docker', 'docker compose', 'training app', 'legal practice', 'security level'])

K.lesson('hygiene', 'Snapshots, updates and lab hygiene', f'''
{talk('A lab only stays useful if it stays tidy. Take a snapshot of each machine right after a clean install and again after adding monitoring, so you can always go back. Keep a few working snapshots and delete older ones, because they use disk space. Update the defender machines regularly, but keep the deliberately weak training apps exactly as they are, isolated. Write a short lab notebook: which machines exist, their addresses, passwords for the lab only, and what you changed. Never reuse a real password in a lab, and never copy real data from work or school into it.')}
{run('snapshot_plan')}
{steps('Lab hygiene checklist', ['Snapshot every machine after install and after adding monitoring.',
       'Keep two recent working snapshots, delete the rest.',
       'Update Wazuh, Windows and Ubuntu monthly, with the internet adapter switched on only during updates.',
       'Use lab only passwords, stored in a password manager.',
       'Keep a lab notebook of machines, addresses and changes.',
       'Shut down machines you are not using to save memory.'])}
''', kw=['snapshot', 'updates', 'lab notebook', 'passwords', 'hygiene', 'disk space'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs one practice machine on a host only network. A student runs a Wazuh server with a Windows Sysmon agent and a training app, and reads the alerts. A professional builds a small company copy with a domain controller, network sensors and automation that rebuilds the lab from code. An expert uses lab environments to test new detection rules and share them with the community.')}
{ladder(
    '<p>One virtual machine on a host only network. Training apps bound to 127.0.0.1. Snapshots before changes.</p>',
    '<p>Wazuh server, Windows with Sysmon and an agent, Ubuntu with Suricata, Juice Shop and DVWA, memory planning, port audits.</p>',
    '<p>A copy of a small company: Active Directory, several subnets, Zeek and Suricata on a sensor, the whole lab rebuilt from code with tools such as Vagrant or Terraform.</p>',
    '<p>Detection research labs that replay recorded attack data, test new rules automatically and publish results for others to reuse.</p>')}
{grow('Build one fenced in practice machine.', 'Run a small SIEM lab with agents and read alerts.', 'Automate a company sized lab for testing detections.')}
''', kw=['beginner', 'expert', 'lab career', 'Vagrant', 'Terraform'])

K.lesson('recap', 'Chapter summary', f'''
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
