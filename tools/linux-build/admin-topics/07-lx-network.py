# System administration 4.1: networking. IPv4 addresses, CIDR prefixes and subnet masks, private ranges, MAC addresses
# and ARP, the default gateway, DNS and /etc/hosts, ports and sockets, TCP and UDP. The ip command (addr, link, route,
# neigh, route get), ping, traceroute and tracepath, ss, curl, nc, dig, host, getent hosts, resolvectl, tcpdump,
# netplan and NetworkManager (nmcli), hostnamectl. Sources: ip(8), ip-address(8), ip-route(8), ip-neighbour(8),
# ip-netns(8), ping(8), traceroute(8), ss(8), curl(1), nc(1) (OpenBSD netcat), dig(1), resolv.conf(5), hosts(5),
# nsswitch.conf(5), systemd-resolved(8), resolvectl(1), tcpdump(8), netplan(5) and the netplan documentation,
# nmcli(1), RFC 1918 (private addresses), RFC 4632 (CIDR), RFC 5737 (documentation addresses), RFC 9293 (TCP).
# Every real run box builds its own small network out of Linux network namespaces and veth cables in the build
# container, so the output is real and shows nothing of the build host. dnsmasq plays the DNS server.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, eq
from lxkit import run, sample, lab, play, talk, cmdtable, shape

K = Kit()

K.lesson('basics', 'Addresses, subnets, gateways, names and ports', f'''
<h3>A letter to a street that you do not know</h3>
<p>You want to send a card to a friend in another town. You need three things. The address, so that it arrives at the right house. A post office, since you do not carry it there yourself, you only take it to the corner. And on the envelope the name, so that in a house with many flats it reaches the right person.</p>
<p>If your friend lives in the house next door, you need no post office. You walk over and put it in the letter box yourself. This difference, neighbour or not a neighbour, is the first decision that a computer has to make with everything that it sends. You will meet it again at every step of this chapter.</p>
<p>The address is the IP address, for example <code>192.168.1.50</code>. The post office at the corner is the default gateway, the router that takes everything that is not for the neighbourhood. The name on the envelope is the port, a number that says which program is meant. Port 443 is the web server, port 22 is ssh.</p>
{table(['Idea', 'Example', 'What it does'], [
    ['IPv4 address with prefix', '<code>192.168.1.50/24</code>', 'the machine’s number on the network. /24 says the first 24 bits name the network, so 192.168.1.0 to 192.168.1.255 are neighbours'],
    ['Subnet mask', '<code>255.255.255.0</code>', 'the old way to write /24'],
    ['MAC address', '<code>52:54:00:12:34:56</code>', 'the hardware address of the network card, used on the local network only'],
    ['Default gateway', '<code>192.168.1.1</code>', 'the router that gets every packet for addresses outside the subnet'],
    ['DNS server', '<code>127.0.0.53</code> (systemd-resolved), which asks <code>192.168.1.1</code>', 'turns names such as www.shop.lab into addresses'],
    ['Port', '<code>22</code> ssh, <code>80</code> http, <code>443</code> https, <code>53</code> dns', 'picks the program on the target machine'],
    ['TCP and UDP', 'TCP for web and ssh, UDP for DNS and video calls', 'TCP sets up a connection and resends lost data. UDP sends single messages']])}
<p>One entry needs a sentence of its own: the <code>/24</code> behind the address. It tells you how large the neighbourhood is. An IP address consists of 32 bits, 4 numbers with 8 each. <code>/24</code> says: the first 24, that is the first three numbers, are the name of the street. The last is the house number. So <code>192.168.1.50</code> and <code>192.168.1.200</code> live in the same street and may shout across to each other. <code>192.168.2.7</code> lives in a different one, and there the post office is needed.</p>
{table(['Private range (RFC 1918)', 'Prefix', 'Typical use'], [
    ['10.0.0.0 to 10.255.255.255', '10.0.0.0/8', 'company and cloud networks'],
    ['172.16.0.0 to 172.31.255.255', '172.16.0.0/12', 'Docker’s default bridge uses 172.17.0.0/16'],
    ['192.168.0.0 to 192.168.255.255', '192.168.0.0/16', 'home routers'],
    ['127.0.0.0/8', 'loopback', 'the machine itself, <code>localhost</code>']])}
<p>These ranges belong to everybody. In your home there is probably a <code>192.168.</code> address, and in your neighbours&rsquo; home exactly the same one. That does not matter, since they are like the room numbers in hotels. Room 12 exists in thousands of them. Outside, only the address of the hotel counts.</p>
{play('lx-packet')}
<p>In the animation you choose where the request is to go. Take the ssh port on <code>files.shop.lab</code> first, which is a neighbour. The packet goes there directly. Then take <code>www.shop.lab</code>, which lives far away. This one is given to the gateway, and pay attention to what is on the envelope then: the IP address remains that of the destination, but the MAC address is that of the router. It is like a card in a taxi. The recipient stands on the card, but it is put into the hands of the driver. After that try the three choices that fail: a closed port, a name with a typing mistake, and a computer without a default route. Each one stops at a different place, and with a different message.</p>
{sample('The network settings of the practice server', """ip -br addr
ip route
cat /etc/resolv.conf""", out=["""lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s3           UP             192.168.1.50/24 fe80::5054:ff:fe12:3456/64""", """default via 192.168.1.1 dev enp0s3 proto static
192.168.1.0/24 dev enp0s3 proto kernel scope link src 192.168.1.50""", """# This is /run/systemd/resolve/stub-resolv.conf managed by man:systemd-resolved(8).
# Do not edit.

nameserver 127.0.0.53
options edns0 trust-ad
search ."""], note='enp0s3 is the network card. Modern names describe where the card sits (en for Ethernet, p0s3 for PCI bus 0, slot 3), so they stay the same across reboots. The route for 192.168.1.0/24 is added by the kernel when the address is set. The default route sends everything else to the router. The addresses 198.51.100.0/24 and 203.0.113.0/24 used for shop.lab in this course are reserved for documentation (RFC 5737), so they never clash with real servers.')}
<p>Three commands, and you know nearly everything about the network of a computer. Who am I? <code>ip -br addr</code>: 192.168.1.50, neighbourhood /24, and the card is UP. Where do I go with the rest? <code>ip route</code>: <code>default via 192.168.1.1</code>. Whom do I ask for names? <code>resolv.conf</code>. With these three answers you can find the cause of four faults out of five.</p>
''', kw=['IP address', 'IPv4', 'CIDR', 'prefix length', 'subnet', 'subnet mask', 'MAC address', 'default gateway', 'router', 'DNS', 'port', 'TCP', 'UDP', 'RFC 1918', 'private addresses', 'loopback', 'localhost', 'interface name', 'enp0s3'])

K.lesson('ip', 'The ip command: interfaces, addresses and routes', f'''
<h3>Laying a cable yourself</h3>
<p>In older instructions you will find <code>ifconfig</code> and <code>route</code>. These tools are old and are no longer installed on many systems. Today there is one for everything, <code>ip</code>, and it always asks first what it is about: <code>addr</code> for addresses, <code>link</code> for cards, <code>route</code> for ways, <code>neigh</code> for neighbours.</p>
{cmdtable([
    ('ip -br addr, ip addr show DEV', 'Addresses of all interfaces, short or long', 'ip -br addr'),
    ('ip -br link', 'Interfaces with state and MAC address', 'ip -br link'),
    ('ip route, ip route get ADDR', 'The routing table, and the route one address would take', 'ip route get 1.1.1.1'),
    ('ip neigh', 'The neighbour (ARP) table: IP to MAC on the local network', 'ip neigh'),
    ('ip addr add ADDR/PREFIX dev DEV', 'Add an address until the next reboot', 'sudo ip addr add 192.168.1.60/24 dev enp0s3'),
    ('ip link set DEV up, down', 'Switch an interface on or off', 'sudo ip link set enp0s3 down'),
    ('ip route add NET via GW', 'Add a route, for example a default route', 'sudo ip route add default via 192.168.1.1'),
    ('ping -c N HOST', 'Send N echo requests and measure the round trip', 'ping -c 3 192.168.1.1')])}
<p>What you change with <code>ip</code> is valid immediately and is gone after the next start. This is a nice quality. If you try something out and lock yourself out, a restart helps. If it is to stay, there is a file for it, and that comes in the lesson on settings further down.</p>
{run('Two machines and a cable, built from network namespaces', """ip netns add pc
ip netns add web
ip link add eth0 netns pc type veth peer name eth0 netns web
pc() { ip netns exec pc "$@"; }
pc ip -br link
pc ip addr add 192.168.50.10/24 dev eth0
pc ip link set eth0 up
ip -n web addr add 192.168.50.20/24 dev eth0
ip -n web link set eth0 up
pc ip -br addr
pc ip route
pc ping -c 2 192.168.50.20
pc ip neigh
pc ping -c 1 -W 1 10.9.9.9
ip -all netns delete""", note='A network namespace is a separate network stack inside one Linux kernel, the same feature that gives every container its own network. A veth pair is a virtual cable. ip netns exec runs a command inside a namespace, and the little function pc saves typing. Before ip link set up the interface is DOWN and has no address, and eth0@if2 means the other end of the cable is interface number 2 in the other namespace. Setting the address also adds the route for 192.168.50.0/24, so the other side can be reached directly, and ARP fills the neighbour table with its MAC address. There is no default route, so 10.9.9.9 is unreachable.', root=True)}
<p>Here something is happening that is really quite wonderful. Two computers are being created that do not exist, and a cable between them, all inside one single Linux. This is called a network namespace. Each container has one of these. For us it is above all a practice room in which nothing can break.</p>
<p>Let us read it in order. The cable is plugged in, but both ends say <code>DOWN</code>. A cable alone is not enough. It has to be switched on. Then each side gets an address, and after that there is, without anybody having typed it, a route: &ldquo;192.168.50.0/24, directly by this cable&rdquo;. The kernel has worked it out from the /24. It has understood who the neighbours are.</p>
<p>Then <code>ping</code>. &ldquo;Are you there?&rdquo; &ldquo;Yes.&rdquo; 0.03 milliseconds. And afterwards in <code>ip neigh</code> there is the MAC address of the neighbour. Before the first word the computer had called into the street: who is 192.168.50.20 here? The answer it has written down.</p>
<p>The last attempt goes to 10.9.9.9 and fails instantly: &ldquo;Network is unreachable&rdquo;. Notice how quickly. Nothing was sent at all. The computer looked in its list, found no route, and there was no post office either. So it already knew at home that nothing would come of it.</p>
{note('Changes made with ip addr, ip link and ip route are lost at the next reboot. That is useful for tests, and the permanent settings go into netplan or NetworkManager (lesson 7). On a remote server, never take down the interface you are connected through.', 'warn')}
''', kw=['ip command', 'ip addr', 'ip -br addr', 'ip link', 'ip route', 'ip route get', 'ip neigh', 'ARP', 'neighbour table', 'ip addr add', 'ip link set up', 'ping', 'network namespace', 'ip netns', 'veth'])

K.lesson('routing', 'Routing between networks', f'''
<h3>The crossroads</h3>
<p>A router is a computer that stands in two streets at the same time. It has two network cards, and what comes in by one it passes on by the other. Any Linux can do this. The box at your home is most likely one.</p>
{run('A router between a home network and a server network', """for n in pc router srv; do ip netns add $n; done
ip link add eth0 netns pc type veth peer name lan netns router
ip link add eth0 netns srv type veth peer name dmz netns router
ip -n pc addr add 192.168.1.50/24 dev eth0
ip -n router addr add 192.168.1.1/24 dev lan
ip -n router addr add 10.0.0.1/24 dev dmz
ip -n srv addr add 10.0.0.80/24 dev eth0
for x in "pc eth0" "router lan" "router dmz" "srv eth0"; do set -- $x; ip -n $1 link set $2 up; done
ip netns exec pc ping -c 1 -W 1 10.0.0.80
ip -n pc route add default via 192.168.1.1
ip -n srv route add default via 10.0.0.1
ip netns exec router sysctl -w net.ipv4.ip_forward=1
ip netns exec pc ping -c 2 10.0.0.80
ip netns exec pc ip route get 10.0.0.80
ip netns exec pc traceroute -n -q 1 -w 1 10.0.0.80
ip -all netns delete""", note='Without a default route the first ping fails at once with Network is unreachable, because pc has no route for 10.0.0.0/24. After the default routes, the router must also be allowed to forward: net.ipv4.ip_forward is 0 by default, so a normal Linux machine never passes packets on. The ttl of 63 shows that one router took one off the starting value of 64. traceroute lists every hop on the way.', root=True)}
<p>Three machines: <code>pc</code> in one street, <code>srv</code> in the other, <code>router</code> in between with one foot in each. At first the ping fails, for the reason that you already know.</p>
<p>Then come three things, and each one is needed. The pc learns: my post office is 192.168.1.1. The server learns the same with its own. And that is the thing that is forgotten most often: the way back. A letter arrives, the recipient wants to reply and does not know where the post office is. Then the sender thinks the letter never arrived. If a ping disappears without a sound, think of the way back.</p>
<p>Third: <code>ip_forward=1</code>. Out of the box Linux does not pass on letters that belong to somebody else. That is sensible, since not every computer with two cards is supposed to be a crossroads.</p>
<p>Then it works. A detail in the answer gives the router away: <code>ttl=63</code>. A packet leaves with 64, and every router on the way takes one off. With 63 there was exactly one in between. If the number gets to 0, the packet is thrown away. Otherwise, in the event of a mistake in the routes, it would go round in circles for ever. <code>traceroute</code> makes use of exactly this. It sends packets with 1, 2, 3 and so on, and from the places at which they die it can tell which way they take.</p>
{table(['ping says', 'Meaning', 'Look at'], [
    ['<code>Network is unreachable</code>', 'no route at all, often no default route', '<code>ip route</code>'],
    ['<code>Destination Host Unreachable</code>', 'the target is in the local subnet but nobody answers ARP', 'is it on, cable, address, <code>ip neigh</code>'],
    ['no replies, 100% packet loss', 'packets leave but nothing comes back', 'the gateway, a firewall dropping ICMP, the route back'],
    ['<code>Name or service not known</code>', 'the name does not exist in DNS or /etc/hosts', 'spelling, <code>dig NAME</code>'],
    ['<code>Temporary failure in name resolution</code>', 'no DNS server could be asked', '<code>resolvectl status</code>, network up']])}
<p>Read this table as if you were listening to a patient. The different error messages are not different ways of saying &ldquo;does not work&rdquo;. Each one is a location. &ldquo;Unreachable&rdquo; and immediately: it is with you. &ldquo;Host unreachable&rdquo; after three seconds: in your street, the other one is not answering. Nothing at all, for minutes: somewhere out there, or the way back is missing.</p>
''', kw=['routing', 'default route', 'routing table', 'longest prefix match', 'router', 'ip_forward', 'sysctl net.ipv4.ip_forward', 'traceroute', 'tracepath', 'TTL', 'Network is unreachable', 'Destination Host Unreachable'])

K.lesson('dns', 'Names: /etc/hosts, DNS and systemd-resolved', f'''
<h3>The telephone directory of the world</h3>
<p>People remember names, and machines need numbers. In between there has to be somebody who looks it up. That is DNS.</p>
<p>Nobody has the entire book. If your computer asks for <code>www.shop.lab</code>, it asks its DNS server, usually the router or one from the provider. If that one does not know, it asks the root: who is responsible for <code>lab</code>? Then there: who for <code>shop.lab</code>? And there somebody knows. The answer is written down and kept for a while. How long is on the answer itself. That is the TTL, and it is the reason why, after a change, some people already see the new server and others still see the old one for hours.</p>
<p>But before DNS there is a small book of your own: <code>/etc/hosts</code>. It is asked first. If you want to try something out, you can write there that a name leads somewhere else, for this one computer only. And if you then forget it, you will search for a very long time a year later.</p>
{cmdtable([
    ('getent hosts NAME', 'Resolve the way programs do (hosts file and DNS)', 'getent hosts www.shop.lab'),
    ('dig NAME, dig +short NAME', 'Ask DNS directly, with full details or only the answer', 'dig +short MX shop.lab'),
    ('dig @SERVER NAME', 'Ask one particular DNS server', 'dig @1.1.1.1 example.org'),
    ('host NAME', 'A short summary of A and MX records', 'host shop.lab'),
    ('resolvectl status, resolvectl query NAME', 'DNS servers per interface, and a query through resolved', 'resolvectl status enp0s3'),
    ('/etc/hosts', 'Fixed names for this machine only', '192.168.1.20  files')])}
<p>Remember the difference between <code>getent</code> and <code>dig</code>. <code>dig</code> asks DNS and nothing else. <code>getent hosts</code> asks in the way in which programs ask, thus first the small book and then DNS. If the browser gets a different answer from <code>dig</code>, then this is where the reason lies.</p>
{table(['Record', 'Holds', 'Example'], [
    ['A, AAAA', 'IPv4 and IPv6 address', 'www.shop.lab. A 198.51.100.80'],
    ['CNAME', 'another name to look up instead', 'shop.lab. CNAME www.shop.lab.'],
    ['MX', 'mail server with a priority', 'shop.lab. MX 10 mail.shop.lab.'],
    ['NS', 'the servers responsible for a zone', 'shop.lab. NS ns1.shop.lab.'],
    ['TXT', 'free text, used by SPF, DKIM and domain checks', 'shop.lab. TXT "v=spf1 mx -all"'],
    ['PTR', 'reverse lookup: address to name', '80.100.51.198.in-addr.arpa. PTR www.shop.lab.']])}
{run('A small DNS server, and a client that uses it', """ip netns add router
ip netns add pc
ip link add eth0 netns pc type veth peer name lan netns router
ip -n router addr add 192.168.1.1/24 dev lan
ip -n pc addr add 192.168.1.50/24 dev eth0
ip -n router link set lan up
ip -n pc link set eth0 up
ip -n router link set lo up
ip netns exec router dnsmasq --no-resolv --no-hosts --listen-address=192.168.1.1 --bind-interfaces --local=/shop.lab/ --address=/www.shop.lab/198.51.100.80 --mx-host=shop.lab,mail.shop.lab,10 --host-record=mail.shop.lab,198.51.100.25 --pid-file=/run/dnsmasq-lab.pid
mkdir -p /etc/netns/pc
echo 'nameserver 192.168.1.1' > /etc/netns/pc/resolv.conf
ip netns exec pc dig +short www.shop.lab
ip netns exec pc dig +short MX shop.lab
ip netns exec pc dig wwww.shop.lab | grep -E 'status|SERVER'
ip netns exec pc getent hosts mail.shop.lab
echo '192.168.1.20 files.shop.lab files' >> /etc/netns/pc/hosts
ip netns exec pc getent hosts files
ip netns exec pc dig +short files.shop.lab
kill "$(cat /run/dnsmasq-lab.pid)"
rm -r /etc/netns/pc
ip -all netns delete""", note='dnsmasq is a small DNS server, here answering for the made-up zone shop.lab only. ip netns exec mounts /etc/netns/pc/resolv.conf and /etc/netns/pc/hosts over the real files for the commands it runs, which lets the pc have its own name settings. A misspelt name gets NXDOMAIN, which means the name does not exist. getent finds files through /etc/hosts, while dig asks DNS only and gets no answer for it. That difference explains many puzzles of the kind “ping works but dig says nothing”.', root=True)}
<p>Look at the end of the box. <code>getent hosts files</code> finds the name. <code>dig files.shop.lab</code> finds nothing. Nobody is broken. It is only in the small book, and <code>dig</code> does not read it.</p>
<p>And in the middle the mistyped <code>wwww</code>. <code>NXDOMAIN</code> means: I have asked, and this name does not exist. That is an answer. &ldquo;Temporary failure in name resolution&rdquo; on the other hand means: I have not reached anybody whom I could have asked. In the first case look at your spelling. In the second look at your network.</p>
''', kw=['DNS', 'name resolution', '/etc/hosts', 'nsswitch.conf', 'systemd-resolved', '127.0.0.53', 'resolvectl', 'resolv.conf', 'dig', 'dig +short', 'host', 'getent hosts', 'A record', 'AAAA', 'CNAME', 'MX record', 'TXT record', 'PTR reverse lookup', 'NXDOMAIN', 'dnsmasq'])

K.lesson('ports', 'Ports and sockets: ss, curl and nc', f'''
<h3>The doorbells</h3>
<p>Your packet has found the house. Now there are 65,535 doorbells there. Behind each one a program can be sitting and waiting. If it is waiting, the port is said to be open, or listening.</p>
{cmdtable([
    ('ss -tlnp', 'TCP sockets that listen, numeric, with the program (needs sudo for other users’ programs)', 'sudo ss -tlnp'),
    ('ss -tulpn', 'TCP and UDP', 'sudo ss -tulpn'),
    ('ss -tn state established', 'Open connections', 'ss -tn state established'),
    ('curl -I URL', 'Only the HTTP status and headers', 'curl -I http://localhost'),
    ('curl -v URL', 'Show the connection and the full request and answer', 'curl -v https://example.org'),
    ('curl -o FILE URL', 'Save the body to a file', 'curl -o page.html http://localhost'),
    ('nc -zv HOST PORT', 'Is the port open', 'nc -zv files.shop.lab 22')])}
{run('A web server in one namespace, a client in another', """ip netns add srv
ip netns add pc
ip link add eth0 netns pc type veth peer name eth0 netns srv
ip -n srv addr add 10.0.0.80/24 dev eth0
ip -n pc addr add 10.0.0.50/24 dev eth0
ip -n srv link set eth0 up
ip -n pc link set eth0 up
mkdir -p /srv/lab-www
echo '<h1>It works</h1>' > /srv/lab-www/index.html
ip netns exec srv python3 -m http.server 80 --bind 10.0.0.80 --directory /srv/lab-www > /dev/null 2>&1 &
sleep 1
ip netns exec srv ss -tlnp | sed -E 's/pid=[0-9]+/pid=N/'
ip netns exec pc curl -sI http://10.0.0.80/ | head -1
ip netns exec pc curl -s http://10.0.0.80/
ip netns exec pc nc -zv -w 1 10.0.0.80 80
ip netns exec pc nc -zv -w 1 10.0.0.80 22
kill %1
rm -r /srv/lab-www
ip -all netns delete""", note='Python’s http.server is enough to play the web server. ss shows it listening on 10.0.0.80 port 80 (the process ID is replaced by N here, because it changes on every run). The Send-Q of a listening socket is its backlog, the queue of connections waiting to be accepted. Port 22 is closed, so the connection is refused at once.', root=True)}
<p><code>ss -tlnp</code> is the look at the panel with the doorbells from the inside. <code>t</code> for TCP, <code>l</code> for listening, <code>n</code> for numbers instead of names, <code>p</code> for the program. You should be able to type this in your sleep.</p>
<p>At the bottom come two attempts from the outside, and they show an important difference. Port 80: <code>succeeded</code>. Port 22: <code>Connection refused</code>, and immediately. Refused is good news. It means: the letter has arrived, the house is there, the way there and the way back work. Only nobody lives behind this doorbell. So start the program, or it is listening somewhere else.</p>
<p>If on the other hand nothing comes at all for a long time and then <code>timed out</code>, then somebody has thrown the letter away without a word. That is usually a firewall.</p>
{sample('Sockets of the practice server', """sudo ss -tlnp""", out="""State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
LISTEN 0      4096      127.0.0.54:53        0.0.0.0:*    users:(("systemd-resolve",pid=388,fd=17))
LISTEN 0      4096   127.0.0.53%lo:53        0.0.0.0:*    users:(("systemd-resolve",pid=388,fd=15))
LISTEN 0      4096         0.0.0.0:22        0.0.0.0:*    users:(("sshd",pid=412,fd=3))
LISTEN 0      4096            [::]:22           [::]:*    users:(("sshd",pid=412,fd=4))
LISTEN 0      511          0.0.0.0:80        0.0.0.0:*    users:(("nginx",pid=905,fd=6))
LISTEN 0      511             [::]:80           [::]:*    users:(("nginx",pid=905,fd=7))""", note='0.0.0.0 means every IPv4 address of the machine, and [::] every IPv6 address, so ssh and nginx can be reached from outside. systemd-resolved listens only on loopback addresses, so only this machine can use it. A service that should be private, such as a database, should listen on 127.0.0.1.')}
<p>On this list you do not look at the program first but at the column Local Address. <code>0.0.0.0:80</code> means: on every card, for everybody. <code>127.0.0.53:53</code> means: only for this computer itself. How often does somebody install a database, and it runs, and from the next computer one gets &ldquo;refused&rdquo;. It is listening on 127.0.0.1 and waiting politely for somebody to call from inside the house.</p>
<p>The other way round it is worse. If a database is listening on <code>0.0.0.0</code> that was only meant for you, the whole world can ring. So go through this list on every server once and ask with every line: should this really be so?</p>
''', kw=['port', 'socket', 'listening socket', 'ss', 'ss -tlnp', 'ss -tulpn', 'netstat', '0.0.0.0', 'bind address', 'curl', 'curl -I', 'curl -v', 'nc -zv', 'netcat', 'Connection refused', 'backlog'])

K.lesson('trouble', 'Troubleshooting step by step, and tcpdump', f'''
<h3>From bottom to top</h3>
<p>If something does not work in the network, many people begin to change things at random. Restart the router. A different DNS server. Turn off the firewall. In the end it works, and nobody knows why, and tomorrow it is broken again.</p>
<p>There is an order that always works. It begins at the bottom, at the cable, and at each step asks a question that can be answered with yes or no. The first no is your place.</p>
{steps('When “the network does not work”, test from the bottom up', [
    'Is the interface up with an address? <code>ip -br addr</code>',
    'Can you reach the gateway? <code>ip route</code>, then <code>ping -c 3 192.168.1.1</code>',
    'Can you reach an outside address without DNS? <code>ping -c 3 1.1.1.1</code>',
    'Does DNS work? <code>dig +short example.org</code> and <code>resolvectl status</code>',
    'Is the port open on the server? <code>nc -zv HOST PORT</code>, and on the server <code>sudo ss -tlnp</code>',
    'Does the application answer? <code>curl -v http://HOST/</code>, then the service’s logs with <code>journalctl -u NAME</code>',
    'Still unclear: watch the packets with <code>sudo tcpdump -n -i DEV port PORT</code>'])}
<p>Observe that names come late. Many people begin with <code>ping google.com</code>, and if that fails, they do not know anything. It could be the cable, the router or DNS. <code>ping</code> to an address first and only then to a name, and the case has been cut in half.</p>
{run('Watching a TCP handshake with tcpdump', """cd "$(mktemp -d)"
ip netns add srv
ip netns add pc
ip link add eth0 netns pc type veth peer name eth0 netns srv
ip -n srv addr add 10.0.0.80/24 dev eth0
ip -n pc addr add 10.0.0.50/24 dev eth0
ip -n srv link set eth0 up
ip -n pc link set eth0 up
ip netns exec srv python3 -m http.server 80 --bind 10.0.0.80 > /dev/null 2>&1 &
sleep 1
ip netns exec srv timeout 3 tcpdump -n -i eth0 -c 4 'tcp port 80' 2>/dev/null | awk '{print $3, $4, $5, $6, $7}' > dump.txt &
sleep 1
ip netns exec pc curl -s -o /dev/null -w '%{http_code}\\n' http://10.0.0.80/
wait %2
cat dump.txt | sed -E 's/\\.[0-9]{4,5} /.CLIENT /; s/\\.[0-9]{4,5}:/.CLIENT:/'
kill %1
ip -all netns delete""", note='The first three packets are the handshake: Flags [S] is SYN, [S.] is SYN-ACK and [.] is ACK. The fourth, [P.], pushes the HTTP request. The client port is random, so it is replaced by CLIENT here. tcpdump needs root, and -n keeps it from looking up names. Save a capture with -w file.pcap to open it later in Wireshark.', root=True)}
<p>If all else fails, look at the packets themselves. <code>tcpdump</code> stands at the card and reads along. What you see here is the beginning of every connection in the world. <code>[S]</code>: can you hear me? <code>[S.]</code>: yes, I hear you, can you hear me too? <code>[.]</code>: yes. Only then is the first sentence spoken.</p>
<p>Three patterns are worth knowing. Only <code>[S]</code>, again and again, without an answer: your letters are swallowed somewhere. <code>[S]</code> and then <code>[R]</code>: refused, nobody is there. And if you see nothing at all on the server, then the packet has never arrived, and it is pointless to go on searching on the server.</p>
''', kw=['network troubleshooting', 'bottom-up troubleshooting', 'tcpdump', 'packet capture', 'pcap', 'Wireshark', 'three-way handshake', 'SYN', 'SYN-ACK', 'ACK', 'TCP flags', 'curl -v'])

K.lesson('config', 'Permanent settings: netplan and NetworkManager', f'''
<h3>Writing it down so that it stays</h3>
<p>Everything that you have done with <code>ip</code> disappears at the next start. The permanent settings are in a file, and which one it is depends unfortunately on the distribution. Ubuntu Server uses netplan, small YAML files in <code>/etc/netplan</code>. Desktops and the Red Hat family use NetworkManager with the command <code>nmcli</code>.</p>
{sample('The netplan file of the practice server', """sudo cat /etc/netplan/01-netcfg.yaml""", out="""network:
  version: 2
  ethernets:
    enp0s3:
      addresses:
        - 192.168.1.50/24
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [192.168.1.1]""", note='A static address, a default route and a DNS server. For DHCP, replace the three settings with dhcp4: true. YAML needs spaces, never tabs, and the indentation is part of the meaning. The file should be readable by root only, mode 600, because it can hold Wi-Fi passwords.')}
<p>You recognise all of it. The address with its /24. The post office. The telephone directory. These are the three questions from the first lesson, only this time as answers.</p>
<p>In YAML the indentation is part of the meaning. If <code>routes</code> is moved two spaces to the left, it belongs to somebody else. And tabs are forbidden. If netplan complains, the reason is almost always one of these two.</p>
{cmdtable([
    ('sudo netplan try', 'Apply, and roll back after 120 seconds unless you press Enter', 'sudo netplan try'),
    ('sudo netplan apply', 'Apply the files now', 'sudo netplan apply'),
    ('netplan get, netplan status', 'Show the merged settings and the live state', 'sudo netplan status'),
    ('nmcli device status', 'NetworkManager: devices and their connections', 'nmcli device status'),
    ('nmcli connection modify NAME ipv4.addresses ...', 'Change a stored connection', 'sudo nmcli con mod "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.1.50/24 ipv4.gateway 192.168.1.1'),
    ('nmcli connection up NAME', 'Activate it', 'sudo nmcli con up "Wired connection 1"'),
    ('hostnamectl set-hostname NAME', 'Set the machine’s name', 'sudo hostnamectl set-hostname web1')])}
<p>The most important word here is <code>try</code>. Imagine you are sitting at home and changing the address of a server in a data centre, over the network. A typing mistake, and the server is alive and healthy but nobody can reach it. You would have cut through the rope on which you are hanging.</p>
<p><code>netplan try</code> puts the change into effect and then asks: do you still see me? If you do not press Enter within two minutes, because you cannot any more, it takes everything back. Never use <code>apply</code> on a machine that you cannot reach on foot.</p>
{note('On a server you reach over ssh, always use netplan try instead of apply. If the new settings cut you off, you cannot press Enter, and netplan puts the old settings back after two minutes.', 'tip')}
''', kw=['netplan', '/etc/netplan', 'netplan try', 'netplan apply', 'YAML', 'dhcp4', 'static IP', 'systemd-networkd', 'NetworkManager', 'nmcli', 'nmcli connection', 'hostnamectl', 'set-hostname'])

K.lesson('practice', 'Practice: diagnose the network of the practice server', f'''
<h3>Your turn</h3>
<p>The users say: the website is down, and some names are not found. Those are possibly two different faults. Go from the bottom to the top and write down yes or no at every step.</p>
{lab('Network checks from the bottom up', [
    ('Show all interfaces and their addresses in the short form.', 'ip -br addr', [{'out': r'enp0s3\s+UP\s+192\.168\.1\.50/24'}]),
    ('Show the routing table.', 'ip route', [{'out': 'default via 192.168.1.1'}]),
    ('Ping the gateway 192.168.1.1 three times.', 'ping -c 3 192.168.1.1', [{'out': '3 received'}]),
    ('Find the address of www.shop.lab with dig, showing only the answer.', 'dig +short www.shop.lab', [{'out': r'^198\.51\.100\.80$'}]),
    ('Ask which route the kernel would use for 198.51.100.80.', 'ip route get 198.51.100.80', [{'out': 'via 192.168.1.1 dev enp0s3'}]),
    ('List the listening TCP sockets with their programs.', 'sudo ss -tlnp', [{'out': 'nginx'}]),
    ('Stop nginx, then check http://localhost with curl -I to see the failure.', 'sudo systemctl stop nginx; curl -I http://localhost', [{'out': 'Failed to connect to localhost port 80'}]),
    ('Start nginx again and check that curl -I shows status 200.', 'sudo systemctl start nginx && curl -I http://localhost', [{'out': 'HTTP/1.1 200 OK'}]),
    ('Add the name files for 192.168.1.20 to /etc/hosts.', 'echo "192.168.1.20 files" | sudo tee -a /etc/hosts', [{'has': ['/etc/hosts', '192.168.1.20 files']}]),
    ('Ping files once by its new name.', 'ping -c 1 files', [{'out': '1 received'}]),
    ('Test whether port 22 is open on files.', 'nc -zv files 22', [{'out': 'succeeded'}])])}
''', kw=['network lab', 'ip practice', 'ping practice', 'dig practice', 'ss practice', 'curl practice', 'hosts file practice'])

K.lesson('levels', 'Networking from school to research', f'''
<h3>The address space that ran out</h3>
<p>An IPv4 address has 32 bits. That makes about 4.3 billion. In 1981 this seemed like an endless number. Today there are more telephones than that. That is the reason for the trick with the private addresses: behind one public address a whole family hides, or a whole company, and the router keeps a list of who asked what. This is called NAT.</p>
<p>The proper solution is IPv6 with 128 bits. That is a number with 39 digits, and nobody has to save on them any more. You have already seen such addresses, they contain colons, <code>fe80::5054:ff:fe12:3456</code>. Nearly every Linux has one, usually both kinds side by side. Remember one practical consequence. If you set up a firewall and think only of IPv4, the back door stands open.</p>
{ladder(
    '<p>Every device has an address, a router connects your home to the internet, and DNS turns names into addresses. ping tells you whether another machine answers.</p>',
    '<p>Read and set addresses, routes and DNS with ip, netplan and resolvectl, find listening services with ss, test ports with nc and curl, and troubleshoot from the bottom up. Bind private services to 127.0.0.1, and know the common ports.</p>',
    '<p>Network namespaces, veth pairs and bridges are how Docker and Kubernetes give each container its own network, with NAT through nftables. VLANs, bonding, WireGuard tunnels, IPv6 with SLAAC, load balancers and reverse proxies such as nginx or HAProxy build real data centre and cloud networks (VPCs, subnets, security groups, route tables).</p>',
    '<p>Research and large operators work on software-defined networking (OpenFlow, P4), fast packet processing with eBPF and XDP inside the kernel, new congestion control (BBR), QUIC and HTTP/3 over UDP, and measuring the internet at scale. Studies of big outages often trace them to BGP route leaks or DNS failures, which is why both are watched so closely.</p>')}
{scene('the site that worked by address but not by name', '<p>After a move to a new office network, a team could reach their test server with <code>curl http://10.20.0.15</code> but not with its name. <code>getent hosts test.internal</code> returned nothing while ping by address worked, so routing and the server were fine. <code>resolvectl status</code> showed the laptops still used the old office DNS server, which the new network blocked. Updating the DNS server in netplan, and running <code>netplan try</code>, fixed it in a minute because the layers were checked in order.</p>')}
<h3>A second example: the scales at the cheese market</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the region of Gruyères there is a small cooperative of cheesemakers. In the hall there are electronic scales with a network connection. Every weight goes to a Linux computer in the office. One Tuesday nothing arrives any more. The scales say &ldquo;no server&rdquo;.</p>
<p>Mathilde takes a sheet of paper and begins at the bottom. The office computer: <code>ip -br addr</code>, card UP, address <code>192.168.1.20/24</code>. Yes. The router: <code>ping 192.168.1.1</code>. Yes. The scales: <code>ping 192.168.1.90</code>. &ldquo;Destination Host Unreachable&rdquo;. No.</p>
<p>Here is the place, and it lies between the office and the scales, not in the program. The scales are switched on, and their light is on. She goes there and looks at their small display. Address: <code>192.168.0.90</code>. A zero instead of a one.</p>
<p>On Monday the electrician had replaced a fuse. After the power cut the scales had asked for an address and got one, from a little box that somebody had plugged in under the stairs at Christmas in order to have better reception on the telephone. It also hands out addresses, but from a different street. Since then the scales have been living in the wrong street. They call the office, and the office does not hear them.</p>
<p>The box is unplugged, the scales are given a fixed address. The whole thing took twenty minutes. The colleague had already been on the telephone to the manufacturer of the scales since eight, and he had advised a new circuit board.</p>
<h3>A wrong belief: if ping does not answer, the machine is dead</h3>
<p><code>ping</code> uses a kind of letter of its own, ICMP, and many firewalls throw it away on purpose. The machine is alive, the website is running, only it does not answer this one question. The other way round, a computer can answer every ping while the web server on it crashed hours ago. So ping is a good first question, but only one. If you want to know whether the web server works, ask the web server: <code>curl -I</code>.</p>
<h3>What you should take with you</h3>
<ul><li>Three questions: my address, my gateway, my DNS server. <code>ip -br addr</code>, <code>ip route</code>, <code>resolvectl status</code>.</li><li><code>/24</code> says who is a neighbour. Everything else goes to the gateway.</li><li>Refused means: arrived, nobody there. Timeout means: swallowed.</li><li><code>dig</code> asks DNS. <code>getent hosts</code> asks as programs do.</li><li><code>ss -tlnp</code>, and look at whether it says 0.0.0.0 or 127.0.0.1.</li><li>Search from the bottom to the top. Change remote machines with <code>netplan try</code>.</li></ul>
<p>Something for today: answer the three questions for the computer at which you are sitting, on paper. Then <code>ping</code> the gateway, then <code>ping 1.1.1.1</code>, then <code>ping example.org</code>. You have now checked three layers in one minute. The next time somebody at home calls out &ldquo;the internet is broken&rdquo;, you will know which of the three it is.</p>
''', kw=['container networking', 'bridge', 'NAT', 'VLAN', 'bonding', 'WireGuard', 'IPv6', 'SLAAC', 'reverse proxy', 'load balancer', 'VPC', 'security group', 'SDN', 'eBPF', 'XDP', 'BBR', 'QUIC', 'HTTP/3', 'BGP'])

K.quiz('e', 'Which command shows the IP addresses of a Linux machine?', ['ifconfig only', 'ip addr', 'route', 'ping'], 1, 'The ip tool.', 'ip addr, or ip -br addr for short.')
K.quiz('e', 'What does a default gateway do?', ['Stores names', 'Receives every packet for addresses outside the subnet', 'Gives out passwords', 'Blocks attacks'], 1, 'The router.', 'It forwards traffic to other networks.')
K.quiz('e', 'What does DNS do?', ['Encrypts traffic', 'Turns names into IP addresses', 'Assigns MAC addresses', 'Speeds up disks'], 1, 'Names.', 'Domain Name System.')
K.quiz('e', 'Which port does ssh use by default?', ['21', '22', '80', '443'], 1, 'Two twos.', '22.')
K.quiz('m', 'How many addresses does a /24 network hold?', ['24', '254', '256', '1024'], 2, '32 − 24 = 8 bits.', '2⁸ = 256, of which 254 are usable for hosts.')
K.quiz('m', 'ping says Network is unreachable. What is missing first of all?', ['DNS', 'A route, often the default route', 'The web server', 'A MAC address'], 1, 'No path.', 'Check ip route.')
K.quiz('m', 'Which file is checked before DNS on most Linux systems?', ['/etc/resolv.conf', '/etc/hosts', '/etc/hostname', '/etc/networks'], 1, 'Fixed names.', 'The order is set in /etc/nsswitch.conf.')
K.quiz('m', 'Which command lists listening TCP ports with their programs?', ['ss -tlnp', 'ip route', 'dig', 'ping -l'], 0, 'Socket statistics.', 'Use sudo to see all programs.')
K.quiz('m', 'A database listens on 0.0.0.0:5432 but should be local only. What should it listen on?', ['0.0.0.0', '127.0.0.1', '192.168.1.255', '::'], 1, 'Loopback.', 'Then only this machine can connect.')
K.quiz('h', 'dig finds no answer for a name, but getent hosts and ping work. Why?', ['DNS is down', 'The name is in /etc/hosts, which dig does not read', 'ping uses a cache', 'getent is broken'], 1, 'Different paths.', 'dig asks DNS only.')
K.quiz('h', 'A Linux router has both interfaces up, yet nothing passes between the networks. Which setting is likely off?', ['net.ipv4.ip_forward', 'vm.swappiness', 'kernel.hostname', 'net.ipv4.tcp_syncookies'], 0, 'Forwarding.', 'It is 0 by default.')
K.quiz('h', 'nc to a port answers Connection refused at once. What does that tell you?', ['A firewall dropped the packet', 'The host answered, but no program listens on that port', 'DNS failed', 'The cable is broken'], 1, 'A reset came back.', 'A silent drop would time out instead.')
K.quiz('h', 'Why use netplan try instead of netplan apply over ssh?', ['It is faster', 'It rolls back by itself if you lose the connection and cannot confirm', 'apply needs a reboot', 'try checks spelling only'], 1, 'Safety net.', 'The old settings return after 120 seconds.')
K.quiz('x', 'Which route wins for 10.1.2.3 when the table has 10.0.0.0/8, 10.1.0.0/16 and default?', ['default', '10.0.0.0/8', '10.1.0.0/16', 'the first one listed'], 2, 'Most specific.', 'The longest matching prefix wins.')

K.calc('e', 'A /24 network: how many host addresses are usable, leaving out the network and broadcast addresses?', '254', 'Two to the eight, minus two.', ['32 − 24 = 8 host bits.', '2⁸ = 256.', eq('256 − 2 = 254')], check=254)
K.calc('e', 'ping replies took 11.3, 11.6 and 11.9 ms. What is the average in ms?', '11.6', 'Add and divide.', ['11.3 + 11.6 + 11.9 = 34.8.', 'Divide by 3.', eq('11.6 ms')], check=11.6)
K.calc('m', 'How many usable host addresses does a /26 network have?', '62', 'Six host bits.', ['32 − 26 = 6.', '2⁶ = 64.', eq('64 − 2 = 62')], check=62)
K.calc('m', 'Write the subnet mask of a /20 as the value of its third byte.', '240', 'Bits 17 to 20 are on.', ['A /20 has 16 bits in the first two bytes.', 'The third byte has 4 bits on: 11110000.', eq('128 + 64 + 32 + 16 = 240')], check=240)
K.calc('h', 'A packet starts with TTL 64 and arrives with TTL 61. How many routers did it pass?', '3', 'Each router subtracts one.', ['64 − 61.', 'Every hop lowers the TTL by 1.', eq('3 routers')], check=3)
K.calc('h', 'A 10 MB file goes over a 100 Mbit/s link. About how many seconds does it take at full speed (1 byte = 8 bits)?', '0.8', 'Bytes to bits.', ['10 MB = 80 Mbit.', '80 ÷ 100.', eq('0.8 s')], check=0.8)
K.calc('x', 'How many /24 networks fit into 10.0.0.0/16?', '256', 'Difference of prefixes.', ['24 − 16 = 8 extra bits.', 'Each bit doubles the count.', eq('2⁸ = 256')], check=256)

K.must('Basics', 'Address with prefix (192.168.1.50/24), default gateway, DNS server, ports (22, 53, 80, 443), TCP and UDP. Private ranges 10/8, 172.16/12, 192.168/16.')
K.must('ip', 'ip -br addr, ip -br link, ip route, ip route get, ip neigh. ip addr add, ip link set up, ip route add default via GW last only until reboot.')
K.must('Names', '/etc/hosts first, then DNS through systemd-resolved at 127.0.0.53. getent hosts resolves like programs, dig asks DNS only. A, AAAA, CNAME, MX, NS, TXT, PTR.')
K.must('Sockets', 'sudo ss -tlnp shows listeners and programs. 0.0.0.0 is every address, 127.0.0.1 is local only. curl -I and -v, nc -zv HOST PORT.')
K.must('Method', 'Bottom up: interface, gateway, outside address, DNS, port, application, then tcpdump. Permanent settings in netplan (netplan try) or nmcli.')

T = K.topic(
    slug='networking', topic='networking',
    step=(4, 'Networking and security', 'lx-admin-4', 'Configure and troubleshoot networks, log in and copy files securely with SSH, and protect a server with a firewall and sensible hardening.', 'Advanced'),
    title='Networking: addresses, routes, DNS and sockets', short='Networking', badge='4.1', minutes=65, added='2026-11-23',
    lead='Read and change addresses and routes with ip, understand how a router and DNS move a request from a name to a server, find listening services with ss, test them with curl and nc, troubleshoot from the bottom up, and keep settings with netplan.',
    desc='IPv4 addresses, prefixes and masks, private ranges, MAC addresses and ARP, default gateways, DNS and /etc/hosts, ports, TCP and UDP. ip addr, link, route and neigh, ping and traceroute, routing and ip_forward, systemd-resolved, dig and getent, ss, curl and nc, tcpdump, netplan and nmcli, all run for real in network namespaces.',
    summary='Addresses and subnets, the ip command, routing, DNS, sockets, troubleshooting, netplan.',
    keywords=['ip', 'ip addr', 'ip route', 'ping', 'traceroute', 'DNS', 'dig', '/etc/hosts', 'ss', 'curl', 'nc', 'tcpdump', 'netplan', 'nmcli'],
    recap='<p>Each machine needs an address with a prefix, a default gateway, a DNS server and services listening on ports. ip shows and changes them until reboot, netplan or nmcli keep them. Names go through /etc/hosts and then DNS. ss shows listeners, curl and nc test them, and problems are found layer by layer from the interface up to the application, with tcpdump as the last resort.</p>')
