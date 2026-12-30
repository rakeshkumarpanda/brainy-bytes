# Network 2.1: WiFi defence. Checked against Wi-Fi Alliance material on WPA3 (certification launched June 2018,
# SAE for WPA3-Personal, Protected Management Frames required, a 192 bit mode for WPA3-Enterprise) and Wi-Fi
# Enhanced Open (OWE), the requirement that the 6 GHz band (Wi-Fi 6E) uses WPA3 or OWE, IEEE 802.11w (Protected
# Management Frames) and IEEE 802.1X with EAP-TLS and RADIUS, Mathy Vanhoef's research disclosures KRACK (October
# 2017), Dragonblood (2019, with Eyal Ronen) and FragAttacks (May 2021), the WPS PIN design weakness published in
# December 2011, NIST SP 800-153 on securing wireless LANs, the UK Product Security and Telecommunications
# Infrastructure regime (in force 29 April 2024, banning universal default passwords), and the FreeRADIUS and
# hostapd documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-wifi')
K = Kit()

K.code('passphrase', r'''
# How long would it take to try every possible password? (an illustration with a made up guessing speed)
import math

GUESSES_PER_SECOND = 1_000_000          # an assumed speed, just for comparing passwords with each other

def bits(length, alphabet):
    return length * math.log2(alphabet)

for label, length, alphabet in [("8 lower case letters", 8, 26), ("10 letters and digits", 10, 62),
                                ("16 letters and digits", 16, 62), ("5 random dictionary words (7,776 list)", 5, 7776)]:
    b = bits(length, alphabet)
    years = 2 ** b / GUESSES_PER_SECOND / (3600 * 24 * 365)
    print(f"{label:40} {b:5.1f} bits   about {years:.3g} years to try all")
print("WPA3's SAE stops this kind of offline guessing altogether, but a long random password still helps.")
''')

K.code('rogue', r'''
# Rogue and evil twin detection: compare access points heard over the air with the approved list (made up scan)
APPROVED = {  # BSSID (radio address) -> (network name, channel)
    "aa:bb:cc:00:00:01": ("ShopStaff", 1),
    "aa:bb:cc:00:00:02": ("ShopStaff", 6),
    "aa:bb:cc:00:00:03": ("ShopGuest", 11),
}
heard = [("aa:bb:cc:00:00:01", "ShopStaff", 1, "WPA3"), ("aa:bb:cc:00:00:02", "ShopStaff", 6, "WPA3"),
         ("de:ad:00:11:22:33", "ShopStaff", 6, "OPEN"), ("aa:bb:cc:00:00:03", "ShopGuest", 11, "OWE"),
         ("12:34:56:78:9a:bc", "CafeNextDoor", 3, "WPA2")]
our_names = {name for name, _ in APPROVED.values()}
for bssid, ssid, ch, sec in heard:
    if bssid in APPROVED:
        status = "approved"
    elif ssid in our_names:
        status = f"ALERT: unknown radio using our name {ssid!r} ({sec}) - possible evil twin"
    else:
        status = "neighbour, ignore"
    print(f"{bssid}  {ssid:13} ch{ch:<3} {status}")
''')

K.code('client_check', r'''
# Check WiFi client profiles for the settings that stop fake access points (made up exported profiles)
profiles = [
    {"device": "laptop-17", "ssid": "ShopStaff", "eap": "EAP-TLS", "validate_server_cert": True, "server_name": "radius.shop.example", "pmf": "required"},
    {"device": "laptop-22", "ssid": "ShopStaff", "eap": "PEAP-MSCHAPv2", "validate_server_cert": False, "server_name": None, "pmf": "optional"},
    {"device": "phone-05", "ssid": "ShopStaff", "eap": "EAP-TLS", "validate_server_cert": True, "server_name": None, "pmf": "required"},
]
for p in profiles:
    issues = []
    if not p["validate_server_cert"]:
        issues.append("does not check the server certificate")
    if p["validate_server_cert"] and not p["server_name"]:
        issues.append("checks the certificate but not the server name")
    if p["eap"] != "EAP-TLS":
        issues.append(f"uses {p['eap']} (password based), prefer EAP-TLS")
    if p["pmf"] != "required":
        issues.append("frame protection not required")
    print(p["device"], "->", "ok" if not issues else "; ".join(issues))
''')

K.code('deauth', r'''
# Count deauthentication frames per minute from a wireless sensor (made up counts) and flag floods
counts = {"09:00": 2, "09:01": 1, "09:02": 0, "09:03": 340, "09:04": 512, "09:05": 3}
baseline = sorted(counts.values())[len(counts) // 2]     # the median as a simple normal level
for minute, n in counts.items():
    flag = n > max(20, 10 * baseline)
    print(f"{minute}  deauth frames {n:4}", "-> ALERT: possible forced disconnects, check Protected Management Frames" if flag else "")
''')

HOSTAPD = '''# hostapd.conf for a lab access point: WPA3-Personal only, frame protection required
interface=wlan0
ssid=LabWPA3
hw_mode=g
channel=6
wpa=2
wpa_key_mgmt=SAE                 # WPA3-Personal (no WPA2 fallback)
sae_password=use-a-long-random-passphrase-here
rsn_pairwise=CCMP
ieee80211w=2                     # Protected Management Frames: required
sae_require_mfp=1'''

FREERADIUS = '''# FreeRADIUS: the EAP-TLS part of /etc/freeradius/3.0/mods-available/eap (shortened)
eap {
    default_eap_type = tls
    tls-config tls-common {
        private_key_file = ${certdir}/server.key
        certificate_file = ${certdir}/server.pem
        ca_file = ${cadir}/ca.pem            # only client certificates from our own CA are accepted
        tls_min_version = "1.2"
    }
    tls { tls = tls-common }
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why WiFi needs its own defences', f'''
<h3>A conversation on the balcony</h3>
<p>Two people are discussing something important. In the kitchen, with the door closed, only the two of them hear it. Now they go out onto the balcony. The words are the same. But the neighbour on the left hears them, the one below, and somebody who happens to be sitting in a parked car.</p>
<p>A cable is the kitchen. Whoever wants to listen in has to get into the house. Wi-Fi is the balcony. The radio waves go through the wall, across the street and into the car park, and one cannot forbid them to. One can only do two things. Speak in such a way that nobody else understands it. And make sure that the person who answers from the other side is really the one whom one means.</p>
{risk('Weak WiFi settings let people nearby join the network, guess a shared password from a recorded connection, set up a fake network with the same name, or knock devices off on purpose, all without touching a cable.')}
{wwh('WiFi defence means choosing strong encryption and authentication, protecting management frames, separating guests, and watching the airwaves.',
     'WiFi reaches outside the building, and one weak network can expose everything connected to it.',
     'Use WPA3 or WPA3-Enterprise with certificates, require frame protection, turn off WPS, isolate guests and devices, update firmware, and detect rogue access points.')}
<h3>Four discoveries and what they have in common</h3>
<p>In 2011 it came out that the convenient button for connecting, WPS, had a PIN that could be found out much faster than intended. In 2017 the Belgian researcher Mathy Vanhoef found a weak point in the greeting between a device and the router. It was called KRACK and concerned practically everything with an antenna. In 2021 he found some more. And in 2018, in between, came WPA3, the new generation.</p>
<p>In all of these cases the discoverers had informed the manufacturers beforehand, there were updates, and whoever installed them had no worries any more. Whoever has a router from 2014 for which nothing comes any more still has them today.</p>
{viz('ehwifi')}
<h3>Five everyday risks</h3>
<p>Play the animation with &ldquo;WPA2-Personal, short password&rdquo;. It is the setting that is still found most often. It is checked against five risks, and in the end none of them is completely dealt with.</p>
<p>Then choose WPA3-Personal, and after that Enterprise. You see how one line after the other turns green. Note which one comes last. &ldquo;Shared password leaks when someone leaves.&rdquo; No encryption in the world helps against this. As long as everybody has the same password, everybody who has ever had it knows it. This needs a different idea, and it comes in the lesson after next.</p>
''', kw=['WiFi', 'wireless security', 'WPS', 'KRACK', 'FragAttacks', 'Mathy Vanhoef', 'WPA2', 'WPA3', 'Wi-Fi Alliance', 'firmware updates'])

K.lesson('modes', 'The security settings, explained simply', f'''
<h3>Four ways of speaking on the balcony</h3>
<p>One can shout, so that everybody understands. This is the open Wi-Fi in a café. One can agree on a secret language that everybody at the table speaks. One can have a different one with each person. And one can first ask for an identity card before saying a word.</p>
{table(['Setting', 'Best for', 'Main caution'], [
    ['Open', 'Nothing sensitive', 'No encryption over the air'],
    ['Enhanced Open (OWE)', 'Public and guest WiFi', 'Encrypted, but cannot prove the network is real'],
    ['WPA2-Personal', 'Older devices only', 'Use a long random password and turn frame protection on'],
    ['WPA3-Personal (SAE)', 'Homes and small offices', 'Avoid mixed WPA2 and WPA3 mode where possible'],
    ['WPA3-Enterprise (802.1X, EAP-TLS)', 'Organisations', 'Needs a RADIUS server and certificate management']])}
<h3>Open, but wrapped up</h3>
<p>The second line is not well known and very pleasant. With Enhanced Open there is no password, one simply connects as always. But in the background each device makes up its own secret with the router. The neighbour in the café only hears noise. What this does not do is prove that this really is the café&rsquo;s network. For guests it is still the best choice there is.</p>
<h3>The recording</h3>
<p>Why is a short password so bad with WPA2? One would think that somebody has to try it at the router, and that takes ages. But it works differently. If a device joins, there is a short exchange of greetings. Somebody in the car park can record this and take it home. There they try one password after the other against the recording, on their own fast computer, without the router ever learning about it. A million per second, if they like.</p>
{run('passphrase')}
<h3>Counting possibilities</h3>
<p>Eight small letters are 209 thousand million possibilities. This sounds like a great many. With a million attempts per second all of them have been tried after two and a half days. With ten letters and digits it is over 26,000 years, with sixteen more than the age of the universe. And five random words out of a list of 7,776 are at 900,000 years.</p>
{f"26 to the power of 8 is {26**8:,} and at one million a second that takes {26**8/1e6/86400:.1f} days"}
<p>So one single thing decides, and that is the length. Five words are easier to say over the breakfast table to a guest than <code>xK9#qP</code>, and they are far better.</p>
<p>With WPA3 the greeting has been built in a different way. From the recording one can no longer check whether an attempt was right. One would have to ask the router each time, and it becomes slow. This is the most important advance.</p>
{note('Many access points offer a WPA2 and WPA3 transition mode so older devices still connect. It is useful during a move, but older devices then use the weaker method. The 2019 Dragonblood research by Vanhoef and Ronen also showed early SAE implementations needed fixes, so keep firmware updated.', 'warn')}
''', kw=['open network', 'OWE', 'Enhanced Open', 'WPA2-Personal', 'PSK', 'WPA3-Personal', 'SAE', 'forward secrecy', '802.1X', 'EAP-TLS', 'RADIUS', 'transition mode', 'Dragonblood'])

K.lesson('pmf', 'Protected Management Frames and forced disconnects', f'''
<h3>The forged goodbye</h3>
<p>Two people are on the telephone. Suddenly a third voice says, &ldquo;The conversation is over, goodbye.&rdquo; Both hang up. Neither of them had said it. In a normal conversation one would hear that it was a strange voice. With older Wi-Fi one did not. The little messages with which devices say goodbye carried no signature. Anybody could send, &ldquo;Goodbye, yours, the router.&rdquo;</p>
<p>This is annoying in itself. A camera that is always being thrown out does not record anything. And if somebody has put up a second network with the same name next door, then the devices look for a new connection after having been thrown out, and some of them end up there.</p>
<p>The remedy is called Protected Management Frames. The goodbye gets a signature. If it is missing, then the device takes no notice of it.</p>
{run('deauth')}
<h3>Two loud minutes</h3>
<p>At nine o&rsquo;clock there are 2, then 1, then 0. These are ordinary farewells, somebody closes the laptop. Then 340 and 512. In an office with 80 people 512 cannot say goodbye in one minute. After that 3 again.</p>
<p>So somebody tried something for two minutes. If the protection is switched on, then nothing happened, and the alert is only an interesting piece of news. If it is off, then at 9:03 the scanners in the warehouse were dead, and people were wondering about it.</p>
<h3>Required or optional</h3>
<p>In the settings there are usually three positions. Off, optional and required. With optional, devices that can do it use it, and older ones may connect without it. This is a sensible beginning. With required, whoever cannot do it stays outside. With WPA3 it is always required. So whoever switches to WPA3 gets this as a present.</p>
''', kw=['Protected Management Frames', 'PMF', '802.11w', 'management frames', 'deauthentication', 'disassociation', 'forced disconnect', 'wireless sensor'])

K.lesson('enterprise', 'Enterprise WiFi: 802.1X, EAP-TLS and certificate checks', f'''
<h3>One badge per person</h3>
<p>In a small workshop there is one key for everybody, under the mat. In a company with 300 people everybody gets their own badge. If somebody leaves, then this one badge is blocked. Nobody has to change the lock, and the other 299 do not even notice.</p>
<p>In Wi-Fi this is the Enterprise mode. Each device proves itself individually. The router does not decide this itself. It asks a server in the background, &ldquo;Do you know this one?&rdquo; This server is called RADIUS.</p>
<p>And the best badge is not a password but a certificate, a small file that is placed on the device automatically. The colleague never sees it. They open the laptop, and it is connected. This method is called EAP-TLS.</p>
{run('client_check')}
<h3>Who checks whom</h3>
<p>Now comes the point at which most companies make a mistake. The server checks the laptop. But does the laptop check the server too?</p>
<p>Imagine that somebody in a uniform is standing in front of your company and says, &ldquo;New rule, please show me your badge.&rdquo; You show it. You did not ask who he is. This is what <code>laptop-22</code> does. It does not check the certificate of the other side. If somebody opens a network with the name of the company in the car park, it will introduce itself there politely, and since it also uses the older method with a password, it hands something over in the process.</p>
<p><code>phone-05</code> is halfway there. It checks whether the certificate is genuine, but not whether the name on it is right. This is like looking whether a badge is a real one without reading the name. Only <code>laptop-17</code> does everything.</p>
{show('EAP-TLS in FreeRADIUS', FREERADIUS, {3: 'Use certificates, not passwords.', 7: 'Only accept client certificates issued by our own certificate authority.', 8: 'Refuse old TLS versions.'}, 'text')}
{steps('Enterprise WiFi rollout', ['Set up a RADIUS server, such as FreeRADIUS, Microsoft NPS or a cloud RADIUS service.',
       'Issue device certificates through device management, such as Intune or Jamf.',
       'Push WiFi profiles that require EAP-TLS, check the server certificate and pin the server name.',
       'Require Protected Management Frames.',
       'Put staff, guests and IoT devices on separate VLANs with firewall rules between them.',
       'Send RADIUS and controller logs to the SIEM.'])}
<h3>Not by hand</h3>
<p>Nobody should click these settings together on 300 devices. With the first ten one is careful, and from the eleventh on one is not. One creates a profile once, checks it properly, and lets the device management distribute it. And then, once a month, one lets such a small program as this one go over the exported profiles. New devices, old devices, the telephone of the managing director, who got an exception.</p>
''', kw=['802.1X', 'WPA3-Enterprise', 'EAP-TLS', 'PEAP', 'RADIUS', 'FreeRADIUS', 'NPS', 'server certificate validation', 'device certificates', 'Intune', 'Jamf', 'VLAN'])

K.lesson('home', 'Home and small office checklist', f'''
<h3>The box in the hallway</h3>
<p>Somewhere behind the shoe cupboard there is a box with two small lights. A technician set it up in 2017. Since then nobody has touched it, except to switch it off and on again. It is the front door for everything that is in the house.</p>
{steps('Ten minute router check', ['Sign in to the router and change the admin password to a long unique one.',
       'Set WiFi security to WPA3-Personal, or WPA2/WPA3 if older devices need it.',
       'Use a long random WiFi passphrase, at least 16 characters or several random words.',
       'Turn off WPS.',
       'Turn on the guest network for visitors and smart home devices.',
       'Turn on automatic updates and check the firmware is still supported.',
       'Turn off remote administration from the internet unless you truly need it.'])}
<h3>Which of the seven first</h3>
<p>If you have only five minutes, do the first and the fourth. The password for the administration page, as with many older devices it is the same for the whole series and can be read on the internet. In Great Britain it has been forbidden since April 2024 to sell devices with such universal passwords. And switch off WPS. You will not miss it.</p>
<p>If you have a quarter of an hour, then set up the guest network, and put everything into it that has a plug and is called &ldquo;smart&rdquo;. Your lamp needs the internet and not your holiday photos.</p>
<p>And then turn the box over and look for the model. If the manufacturer no longer delivers updates, then a new one for 60 euros is the best expenditure of this year. One replaces the smoke detector after ten years too, although it still blinks.</p>
<h3>The password for visitors</h3>
<p>A tip from everyday life. Print the guest password as a square code and hang it in the hallway. Visitors hold up their telephone and are inside. Nobody asks for the real password any more, and so you can make it as long as you like. You only type it in once per device and never again.</p>
''', kw=['home router', 'admin password', 'PSTI', 'default passwords', 'WPS', 'guest network', 'smart home', 'firmware', 'remote administration'])

K.lesson('setup', 'Setting up a WPA3 lab access point', f'''
<h3>A small transmitter on the desk</h3>
<p>With an old laptop and an adapter that can also send, you can build your own access point. It is worth it, since after that you know what is behind the words in the menu of your router.</p>
{setup('WPA3 lab access point and RADIUS', [
    ['Install tools', '<code>sudo apt install hostapd freeradius</code>'],
    ['Configure WPA3', 'Write <code>/etc/hostapd/hostapd.conf</code> as below with your own long passphrase'],
    ['Start the access point', '<code>sudo systemctl unmask hostapd</code> then <code>sudo systemctl enable --now hostapd</code>, and check <code>journalctl -u hostapd</code>'],
    ['Check from a client', 'On a laptop you own, look at the connection details. It should show WPA3-Personal or SAE'],
    ['Try Enterprise', 'Change hostapd to <code>wpa_key_mgmt=WPA-EAP-SHA256</code> with <code>ieee8021x=1</code>, point it at FreeRADIUS, and set up EAP-TLS with a lab certificate authority'],
    ['Scan your own airspace', 'Use the access point list in your laptop or phone to see which networks and security types are around you']])}
{show('hostapd: WPA3 only with frame protection', HOSTAPD, {7: 'SAE means WPA3-Personal.', 10: 'ieee80211w=2 makes frame protection required.'}, 'text')}
<h3>Two lines to remember</h3>
<p>Line 7 says <code>SAE</code>. This is the technical name for the new greeting of WPA3. So if somewhere in a menu there is SAE, it means the same. Line 10, <code>ieee80211w=2</code>. The 2 stands for &ldquo;required&rdquo;, 1 would be &ldquo;optional&rdquo;, 0 &ldquo;off&rdquo;. From now on you can read a menu that has been translated badly.</p>
<p>Now connect your own laptop and look at the details of the connection. It should say WPA3. Then change the file to WPA2, restart it, and look again. You have not attacked anything. You have only looked at the same door with two different locks.</p>
<p>Stay with your own devices. Trying things out in a neighbour&rsquo;s network is not a prank but a crime, and &ldquo;I only wanted to see&rdquo; does not help.</p>
''', kw=['setup', 'hostapd', 'hostapd.conf', 'SAE', 'ieee80211w', 'FreeRADIUS', 'lab access point', 'USB WiFi adapter'])

K.lesson('detect', 'Watching the airwaves', f'''
<h3>Who is using our name</h3>
<p>If in your street a second bakery opened with the same sign, you would notice. In the air nobody notices. Anybody may give their network any name. So one lets something listen that knows the list of one&rsquo;s own transmitters.</p>
{run('rogue')}
<h3>Five signs in the air</h3>
<p>Four are fine. Two belong to us and are called <code>ShopStaff</code>, one is for guests. <code>CafeNextDoor</code> is the neighbour, and he is allowed to be there.</p>
<p>The third is the problem. The same name, <code>ShopStaff</code>, but an unknown device, and it is open, without any password. Our real network was never open. Somebody is standing there and hoping that a telephone will connect by itself. With <code>laptop-17</code> from the last lesson this would not work.</p>
<p>Do not switch it off by radio! Some systems offer that, by sending forged goodbyes themselves. In many countries this is forbidden, and it can hit the neighbour. One takes a device that shows the signal strength and walks towards it. Usually it is the hotspot of a colleague who had thought it was funny.</p>
{detect('WiFi signals', [
    ['Unknown radio broadcasting your network name', 'WIDS, controller rogue reports', 'Locate it, remove it, warn users'],
    ['Unknown access point plugged into your wired network', 'WIDS wired side matching, switch port logs', 'Shut the switch port, find the owner'],
    ['Flood of disconnect frames', 'WIDS', 'Confirm frame protection, locate the source'],
    ['Many RADIUS failures for one account or device', 'RADIUS logs in the SIEM', 'Check the device certificate and the account'],
    ['Devices connecting to staff WiFi without certificates', 'RADIUS logs', 'Fix device profiles, block password based methods']])}
<h3>The box under the desk</h3>
<p>The second line in the table is less spectacular and more frequent. Reception was bad in the meeting room. So somebody brought along an old router from home and plugged it in. Kindly meant. With this there is now a door from the car park directly into the company network, with the password &ldquo;12345678&rdquo;. So look not only at the air but also at the sockets. A good switch notices if suddenly eleven devices are talking behind one socket at which there should be one.</p>
{attck([
    ['Credential Access: adversary in the middle (T1557), for example through a fake access point', 'Prevent: EAP-TLS with server certificate checks. Detect: WIDS rogue alerts.'],
    ['Network Denial of Service (T1498)', 'Prevent: Protected Management Frames. Detect: disconnect frame floods.'],
    ['Valid Accounts (T1078)', 'Prevent: certificates instead of shared passwords. Detect: RADIUS anomalies.']])}
''', kw=['WIDS', 'wireless intrusion detection', 'rogue access point', 'evil twin', 'BSSID', 'RADIUS logs', 'T1557', 'T1498', 'T1078'])

K.lesson('teams', 'Red, Blue and Purple on WiFi', f'''
<h3>One hour with a labelled box</h3>
{teams('With written permission and only on the organisation’s own networks, reviews WiFi settings, checks device profiles for missing certificate validation, and walks the site looking for unapproved access points.',
       'Runs WPA3-Enterprise with EAP-TLS, requires frame protection, isolates guests and IoT, updates firmware, and watches WIDS and RADIUS alerts.',
       'Places an agreed, clearly labelled test access point with a test network name for one hour, and checks the WIDS reports it and the SOC responds.')}
<p>In the test there is a transmitter with a label on it, &ldquo;Test, security department, telephone 220&rdquo;. It sends a name that is similar to one&rsquo;s own. From 11 to 12 o&rsquo;clock.</p>
<p>Three questions. After how many minutes does the system report it? Does somebody set off? And do they find it? The third takes the longest. In one company it lay on a cupboard in the canteen, and after 50 minutes somebody had still not found it, because the plan with the transmitters was from before the renovation. The meeting room now lies where the store used to be.</p>
<p>Nobody connected to it, by the way. This is the nicest result that one can write in such a report.</p>
{lab('In your WiFi lab, set up the access point first as WPA2-Personal and then as WPA3-Personal, and compare what your own laptop shows in its connection details each time. Then export or screenshot your laptop’s WiFi profile and check it against the client_check program’s rules.')}
''', kw=['red team', 'blue team', 'purple team', 'lab', 'site survey'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>WPA3 or a long WPA2 passphrase, no WPS, guest network, updated router.</p>',
    '<p>SAE, OWE, PMF, 802.1X and EAP-TLS, why server certificate checks matter.</p>',
    '<p>RADIUS and certificate management, WIDS tuning, VLAN design, firmware programmes.</p>',
    '<p>Large scale wireless architecture, regulated environments, wireless security research.</p>')}
{grow('Secure your own router.', 'Explain each WiFi security mode.', 'Run enterprise WiFi with detection.')}
<h3>What changing one password costs</h3>
<p>A company with 120 people uses one shared password. Each year 18 people leave. Actually one would have to change it 18 times. Each time 120 people with two devices each, plus 40 printers and scanners. Five minutes per person, 15 per printer. This makes 20 hours. 18 times a year is 360 hours.</p>
{f"One change: {120*5/60 + 40*15/60:.0f} hours, all changes in a year: {18*(120*5/60 + 40*15/60):.0f} hours"}
<p>Naturally nobody does this. In reality it is never changed, and after five years 90 former colleagues know it. Setting up Enterprise costs perhaps 60 hours once, and after that two clicks per person who leaves. So the safe solution is also the cheap one. This is not always the case. When it is, one should not hesitate.</p>
<h3>A second example: the whistlers of La Gomera</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of La Gomera in the Canaries there are deep gorges. To get from one side to the other one walks for two hours. So for centuries people have been whistling. Silbo is a real language, with it one can say anything, and it carries for several kilometres. Today it is taught in the schools. Candelaria Darias, 70, learned it from her grandfather.</p>
<p>&ldquo;The good thing is that everybody hears you,&rdquo; she says. &ldquo;And the bad thing is that everybody hears you.&rdquo;</p>
<p>If her mother wanted to say that the goat had been sold, then she whistled it, and by evening the whole valley knew the price. For ordinary things nobody minded. For others there were arrangements. Within the family the price of a goat was called &ldquo;the weather&rdquo;. This went well until a cousin married into the next village. Then the next village knew it too.</p>
<p>So her grandfather agreed something of his own with each of his children. With Candelaria it was a small turn at the end. &ldquo;If the turn was missing, then I knew that it was not from him.&rdquo; Once somebody whistled from the ridge, in a good imitation of his manner, &ldquo;Come home at once.&rdquo; She was eleven. There was no turn. She stayed with the goats. It was the boys from Vallehermoso, who had wanted to see her running.</p>
<p>After that he taught her the second thing. &ldquo;Not only I have to prove myself to you. You to me as well.&rdquo; When she whistled, he first asked something back that only she could know. It took four seconds longer.</p>
<p>In summer the tourists come and everybody wants to try it. There is a place for this, a terrace above the restaurant. There they may whistle what they like. &ldquo;Up here nobody listens to orders for goats,&rdquo; says Candelaria. &ldquo;Otherwise I would have no more goats.&rdquo;</p>
<p>And she listens. She knows how each of the 20 or so good whistlers of the island sounds. One morning in March there was one there whom she did not know, and he was using her family&rsquo;s sign. She put on her shoes and walked over there. It was a student from Hamburg with a recording device who was writing a thesis. He had recorded her two years before and wanted to find out whether her dogs would react to it. &ldquo;Did they?&rdquo; somebody asked. &ldquo;One,&rdquo; said Candelaria. &ldquo;He is old. We have been practising with him since then.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I have hidden the name of my network, so nobody can find it.&rdquo; The router then no longer calls out its name. In return your telephone does it. Wherever it goes, it asks, &ldquo;Are you there, HouseMeier?&rdquo; In the tram, in the airport, in the café. So the secret name is now being announced all over town. Leave it visible, and put your effort into the length of the password.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open the list of networks on your telephone and look at what is there around you. How many are there? Which of them have a lock beside them and which do not? Is there a name twice that should only exist once?</p>
<p>Then look at the other list, the one of the networks that your telephone remembers. &ldquo;Hotel Bellavista 2019.&rdquo; &ldquo;Airport_Free.&rdquo; For each of them your device would connect by itself if somebody opened a network with this name today. Delete everything that you no longer need. It takes two minutes, and it is the simplest thing in this entire chapter that you can do today.</p>
{recap([
    '<b>History</b>: WPS PIN flaw 2011, KRACK 2017, Dragonblood 2019, FragAttacks 2021. Updates fixed them.',
    '<b>Modes</b>: open, OWE, WPA2-Personal, WPA3-Personal (SAE), WPA3-Enterprise with 802.1X and EAP-TLS.',
    '<b>PMF</b>: 802.11w protects management frames, required in WPA3, stops forced disconnects.',
    '<b>Enterprise</b>: RADIUS, device certificates, clients must check the server certificate and name.',
    '<b>Home</b>: change admin password, WPA3, long passphrase, no WPS, guest network, automatic updates. UK PSTI 2024.',
    '<b>Detect</b>: WIDS for evil twins and rogue access points, disconnect floods, RADIUS failures.'],
    'Network 2.2: DNS and email defence.')}
{files('Two tasks: a rogue access point checker and a WiFi profile auditor.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does WiFi need encryption?', ['It is faster', 'Anyone nearby can hear the radio signals', 'Routers require it', 'It saves battery'], 1, 'Through walls.', 'The air is shared.')
K.quiz('e', 'Which feature should be turned off on home routers?', ['Encryption', 'WPS', 'Firewall', 'Updates'], 1, 'PIN setup.', 'Its PIN design was shown to be weak in 2011.')
K.quiz('e', 'Which WiFi security is best for most homes today?', ['Open', 'WEP', 'WPA3-Personal', 'No password'], 2, 'Newest personal mode.', 'SAE stops offline guessing.')
K.quiz('e', 'Where should smart cameras and visitors go?', ['The main network', 'A separate guest network', 'The router admin page', 'Nowhere'], 1, 'Separation.', 'Keep them away from your own computers.')
K.quiz('m', 'What does SAE in WPA3-Personal stop?', ['All attacks', 'Offline guessing of the password from a recorded join', 'Slow internet', 'Fake websites'], 1, 'Handshake design.', 'Each guess needs a live exchange.')
K.quiz('m', 'What do Protected Management Frames protect?', ['Photos', 'Control messages such as disconnects', 'The router case', 'DNS'], 1, '802.11w.', 'Required in WPA3.')
K.quiz('m', 'What is Wi-Fi Enhanced Open (OWE)?', ['A password list', 'Encryption for open networks without a password', 'A faster channel', 'A router brand'], 1, 'Open but encrypted.', 'It cannot prove the network is real.')
K.quiz('m', 'Why is EAP-TLS preferred for staff WiFi?', ['It is free', 'Each device uses its own certificate, no shared password', 'It is faster', 'It needs no server'], 1, 'Certificates.', 'Revoke one device without affecting others.')
K.quiz('m', 'What is an evil twin?', ['A backup router', 'A fake access point using the same network name', 'Two cables', 'A mirror port'], 1, 'Same name, wrong radio.', 'WIDS can spot unknown radios using your name.')
K.quiz('h', 'Which client setting stops a fake enterprise access point collecting sign ins?', ['Bigger antenna', 'Checking the RADIUS server certificate and its name', 'Turning off WiFi', 'Using channel 11'], 1, 'Validate the server.', 'Without it a fake server can pretend.')
K.quiz('h', 'Which 2017 disclosure showed a flaw in the WPA2 handshake?', ['Heartbleed', 'KRACK', 'Log4Shell', 'Spectre'], 1, 'Key reinstallation.', 'Software updates fixed it.')
K.quiz('h', 'What risk does WPA2 and WPA3 transition mode carry?', ['None', 'Older devices still use the weaker WPA2 method', 'It disables encryption', 'It blocks phones'], 1, 'Mixed mode.', 'Use it only during a migration.')
K.quiz('x', 'Which frequency band, used by Wi-Fi 6E, requires WPA3 or OWE?', ['2.4 GHz', '5 GHz', '6 GHz', '60 GHz'], 2, 'Newest band.', 'No WPA2-only networks are allowed there.')
K.quiz('x', 'Since 29 April 2024 the UK PSTI regime bans what for connected products?', ['WiFi', 'Universal default passwords', 'Bluetooth', 'Firmware updates'], 1, 'Default passwords.', 'A response to years of compromised devices.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A WiFi passphrase uses 4 random words from a 7,776 word list. How many bits, to 1 decimal place?', '51.7', '4 &times; log2(7,776).', ['log2(7,776) &asymp; 12.925.', '&times; 4 &asymp; 51.70.', eq('&asymp; 51.7 bits')], check=51.7)
K.calc('e', 'An office has 3 access points, each heard on 1 channel. A scan finds 5 radios using the office network name. How many are unknown?', '2', '5 &minus; 3.', ['Approved: 3.', 'Seen: 5.', eq('2 unknown')], check=2)
K.calc('e', 'A guest network allows 50 devices. 38 are connected. What percent is used?', '76', '38 / 50.', ['Used: 38.', '38 / 50 = 0.76.', eq('76%')], check=76)
K.calc('m', 'An 8 character password of lower case letters has how many possibilities? Give it in full.', '208827064576', '26^8.', ['26 choices per character.', '26^8.', eq('208,827,064,576')], check=26 ** 8)
K.calc('m', 'At an assumed 1,000,000 guesses per second, how many hours to try all 26^8 options? Round to whole hours.', '58', '26^8 / 10^6 / 3,600.', ['26^8 &asymp; 2.088 &times; 10^11.', '/ 10^6 = 208,827 seconds.', '/ 3,600 &asymp; 58.0.', eq('&asymp; 58 hours')], check=round(26 ** 8 / 1e6 / 3600))
K.calc('m', 'A WIDS normally sees 2 disconnect frames a minute. An alert fires at 10 times normal, minimum 20. A minute has 340. How many times normal is that?', '170', '340 / 2.', ['Normal: 2.', '340 / 2.', eq('170 times')], check=170)
K.calc('h', 'A 16 character password from 62 symbols. How many bits, to 1 decimal place?', '95.3', '16 &times; log2(62).', ['log2(62) &asymp; 5.954.', '&times; 16 &asymp; 95.27.', eq('&asymp; 95.3 bits')], check=95.3)
K.calc('h', 'An office of 120 staff uses one shared WiFi password. On average 3 people leave each month. How many password changes a year if you change it each time someone leaves?', '36', '3 &times; 12.', ['Leavers a month: 3.', '&times; 12.', eq('36 changes, which is why EAP-TLS is easier')], check=36)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rogue_ap', 'e', 'Rogue access point checker',
         '<p>Write <code>rogues(approved, heard)</code>. approved is a dict from each approved BSSID (radio address) to its SSID (network name). heard is a list of <code>(bssid, ssid)</code> pairs from a scan. Return the sorted list of distinct BSSIDs that are not approved but use one of the SSIDs found in approved.</p>',
         '''
def rogues(approved, heard):
    # approved: dict bssid -> ssid
    # your code here
    pass
''', [('rogues({"a": "Staff"}, [("a", "Staff"), ("b", "Staff"), ("c", "Cafe")])', ['b']),
      ('rogues({}, [("x", "Any")])', []), ('rogues({"a": "Staff", "b": "Guest"}, [("z", "Guest"), ("y", "Staff")])', ['y', 'z'])],
         '''
def rogues(approved, heard):
    names = set(approved.values())
    return sorted({b for b, s in heard if b not in approved and s in names})
''', 'Collect our names from the approved radios, then look for unknown radios using them.', '<p>This is the core of evil twin detection in every WIDS.</p>')
K.assign('profiles', 'm', 'WiFi profile auditor',
         '<p>Write <code>audit(profile)</code>. profile is a dict with keys eap, validate_server_cert, server_name and pmf. Return a sorted list of problem codes: <code>"no_cert_check"</code> if validate_server_cert is False, <code>"no_name"</code> if it is True but server_name is empty or None, <code>"not_tls"</code> if eap is not "EAP-TLS", <code>"pmf"</code> if pmf is not "required".</p>',
         '''
def audit(profile):
    # your code here
    pass
''', [('audit({"eap": "EAP-TLS", "validate_server_cert": True, "server_name": "r.x", "pmf": "required"})', []),
      ('audit({"eap": "PEAP", "validate_server_cert": False, "server_name": None, "pmf": "optional"})', ['no_cert_check', 'not_tls', 'pmf']),
      ('audit({"eap": "EAP-TLS", "validate_server_cert": True, "server_name": "", "pmf": "required"})', ['no_name'])],
         '''
def audit(profile):
    out = []
    if not profile["validate_server_cert"]:
        out.append("no_cert_check")
    elif not profile["server_name"]:
        out.append("no_name")
    if profile["eap"] != "EAP-TLS":
        out.append("not_tls")
    if profile["pmf"] != "required":
        out.append("pmf")
    return sorted(out)
''', 'Check each rule in turn, then sort the codes.', '<p>Run checks like this over every managed device’s profile.</p>')

K.must('History', 'WPS PIN flaw 2011 (turn WPS off), KRACK 2017, Dragonblood 2019, FragAttacks 2021. Updates fixed them, so firmware updates matter.')
K.must('Modes', 'Open (no encryption), OWE (encrypted, no password), WPA2-Personal (shared password, offline guessing risk), WPA3-Personal (SAE), WPA3-Enterprise (802.1X, EAP-TLS).')
K.must('PMF', 'Protected Management Frames (802.11w) stop forged disconnects. Required in WPA3 and for 6 GHz.')
K.must('Enterprise', 'RADIUS, device certificates via MDM, clients must validate the server certificate and name, separate VLANs for staff, guests and IoT.')
K.must('Detect', 'WIDS rogue and evil twin alerts, unknown access points on the wired side, disconnect floods, RADIUS failures in the SIEM.')

T = K.topic(
    slug='eh-wifi', topic='eh-wifi', step=(2, 'Air and messages', 'eh-n2', 'WiFi security, DNS protection and email authentication: defending the networks people use every day.', 'Network, wireless and email defence'),
    title='WiFi defence: WPA3, Enterprise certificates, frame protection and rogue detection', short='WiFi defence', badge='2.1', minutes=75,
    lead='How defenders protect wireless networks: what each WiFi security mode really protects, WPA3 and SAE, Protected Management Frames, Enterprise WiFi with EAP-TLS and certificate checks, a home checklist, a WPA3 lab, and detecting evil twins and floods.',
    desc='WiFi, wireless, WPA2, WPA3, SAE, OWE, Enhanced Open, PSK, Protected Management Frames, 802.11w, 802.1X, EAP-TLS, RADIUS, FreeRADIUS, hostapd, WPS, KRACK, Dragonblood, FragAttacks, evil twin, rogue access point, WIDS, guest network, PSTI, Wi-Fi 6E',
    summary='Why WiFi needs defence, security modes, frame protection, enterprise WiFi, home checklist, lab setup, detection and team roles.',
    keywords=['WiFi', 'WPA3', 'EAP-TLS', 'evil twin', 'WIDS', 'PMF'],
    recap='<p>Use WPA3 or certificate based WPA3-Enterprise, require frame protection, turn off WPS, separate guests and devices, update firmware, and watch for rogue radios.</p>',
    added='2026-12-02')
