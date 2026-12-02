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
{talk('WiFi sends your network through the air, past walls and into the car park. Anyone nearby can hear the radio signals, so the protection has to come from encryption and from proving who is who. Over the years researchers have found serious weaknesses and vendors have fixed them. In 2011 a flaw was published in WPS, the push button and PIN setup feature, which made the PIN far easier to work out than intended. In 2017 Mathy Vanhoef disclosed KRACK, a flaw in the WPA2 handshake itself, fixed by software updates. In 2021 he disclosed FragAttacks, design and implementation flaws affecting almost every WiFi device, again fixed by updates. The Wi-Fi Alliance launched WPA3 in 2018 to close the biggest gaps. The lesson for defenders is clear: choose modern settings, turn off risky features, and keep access points and devices updated.')}
{risk('Weak WiFi settings let people nearby join the network, guess a shared password from a recorded connection, set up a fake network with the same name, or knock devices off on purpose, all without touching a cable.')}
{wwh('WiFi defence means choosing strong encryption and authentication, protecting management frames, separating guests, and watching the airwaves.',
     'WiFi reaches outside the building, and one weak network can expose everything connected to it.',
     'Use WPA3 or WPA3-Enterprise with certificates, require frame protection, turn off WPS, isolate guests and devices, update firmware, and detect rogue access points.')}
{viz('ehwifi')}
''', kw=['WiFi', 'wireless security', 'WPS', 'KRACK', 'FragAttacks', 'Mathy Vanhoef', 'WPA2', 'WPA3', 'Wi-Fi Alliance', 'firmware updates'])

K.lesson('modes', 'The security settings, explained simply', f'''
{talk('An open network has no encryption at all, so anyone nearby can read the traffic, which is why public WiFi relies on websites using HTTPS. Wi-Fi Enhanced Open, also called OWE, keeps the no password convenience but gives every device its own encryption. WPA2-Personal uses one shared password for everyone. Anyone who records a device joining can try guesses offline, so a short password is risky, and everyone who knows the password can in principle read others’ traffic. WPA3-Personal replaces that handshake with SAE, which stops offline guessing and gives each session fresh keys. Enterprise modes use 802.1X: each person or device signs in individually, ideally with a certificate using EAP-TLS, checked by a RADIUS server. When someone leaves, you revoke only their access, instead of changing one password for everybody.')}
{run('passphrase')}
{table(['Setting', 'Best for', 'Main caution'], [
    ['Open', 'Nothing sensitive', 'No encryption over the air'],
    ['Enhanced Open (OWE)', 'Public and guest WiFi', 'Encrypted, but cannot prove the network is real'],
    ['WPA2-Personal', 'Older devices only', 'Use a long random password and turn frame protection on'],
    ['WPA3-Personal (SAE)', 'Homes and small offices', 'Avoid mixed WPA2 and WPA3 mode where possible'],
    ['WPA3-Enterprise (802.1X, EAP-TLS)', 'Organisations', 'Needs a RADIUS server and certificate management']])}
{note('Many access points offer a WPA2 and WPA3 transition mode so older devices still connect. It is useful during a move, but older devices then use the weaker method. The 2019 Dragonblood research by Vanhoef and Ronen also showed early SAE implementations needed fixes, so keep firmware updated.', 'warn')}
''', kw=['open network', 'OWE', 'Enhanced Open', 'WPA2-Personal', 'PSK', 'WPA3-Personal', 'SAE', 'forward secrecy', '802.1X', 'EAP-TLS', 'RADIUS', 'transition mode', 'Dragonblood'])

K.lesson('pmf', 'Protected Management Frames and forced disconnects', f'''
{talk('WiFi devices send small control messages called management frames, for example to say goodbye when leaving a network. In older setups these messages were not protected, so anyone could send a fake goodbye and knock devices off the network, which can be used to annoy users or to push them towards a fake access point. The fix is Protected Management Frames, from the IEEE 802.11w standard, which signs these messages. WPA3 requires it, and many WPA2 access points can turn it on as optional or required. Wireless sensors can still count bursts of these frames, which is a useful alert in busy places.')}
{run('deauth')}
''', kw=['Protected Management Frames', 'PMF', '802.11w', 'management frames', 'deauthentication', 'disassociation', 'forced disconnect', 'wireless sensor'])

K.lesson('enterprise', 'Enterprise WiFi: 802.1X, EAP-TLS and certificate checks', f'''
{talk('In an organisation, staff WiFi should use WPA3-Enterprise or at least WPA2-Enterprise with 802.1X. When a device connects, the access point passes its sign in to a RADIUS server, which checks it against the directory. The strongest method is EAP-TLS, where each device has its own certificate, usually installed automatically by device management. One setting is critical and often wrong: every device must check the RADIUS server’s certificate and its exact name. If it does not, a fake access point with the same network name can pretend to be the real one and collect sign in details. The program below checks exported device profiles for exactly that.')}
{run('client_check')}
{show('EAP-TLS in FreeRADIUS', FREERADIUS, {3: 'Use certificates, not passwords.', 7: 'Only accept client certificates issued by our own certificate authority.', 8: 'Refuse old TLS versions.'}, 'text')}
{steps('Enterprise WiFi rollout', ['Set up a RADIUS server, such as FreeRADIUS, Microsoft NPS or a cloud RADIUS service.',
       'Issue device certificates through device management, such as Intune or Jamf.',
       'Push WiFi profiles that require EAP-TLS, check the server certificate and pin the server name.',
       'Require Protected Management Frames.',
       'Put staff, guests and IoT devices on separate VLANs with firewall rules between them.',
       'Send RADIUS and controller logs to the SIEM.'])}
''', kw=['802.1X', 'WPA3-Enterprise', 'EAP-TLS', 'PEAP', 'RADIUS', 'FreeRADIUS', 'NPS', 'server certificate validation', 'device certificates', 'Intune', 'Jamf', 'VLAN'])

K.lesson('home', 'Home and small office checklist', f'''
{talk('Most WiFi in the world is in homes and small shops, often set up once and forgotten. A few settings make a big difference. Change the admin password of the router, and note that since 29 April 2024 the UK’s PSTI regime bans selling connected products with universal default passwords, a sign of how often this caused trouble. Use WPA3 if all your devices support it, otherwise WPA2 with a long random passphrase. Turn off WPS. Put guests and smart devices such as cameras and plugs on a separate guest network. Turn on automatic firmware updates, and replace routers that no longer get updates.')}
{steps('Ten minute router check', ['Sign in to the router and change the admin password to a long unique one.',
       'Set WiFi security to WPA3-Personal, or WPA2/WPA3 if older devices need it.',
       'Use a long random WiFi passphrase, at least 16 characters or several random words.',
       'Turn off WPS.',
       'Turn on the guest network for visitors and smart home devices.',
       'Turn on automatic updates and check the firmware is still supported.',
       'Turn off remote administration from the internet unless you truly need it.'])}
''', kw=['home router', 'admin password', 'PSTI', 'default passwords', 'WPS', 'guest network', 'smart home', 'firmware', 'remote administration'])

K.lesson('setup', 'Setting up a WPA3 lab access point', f'''
{talk('You can build a small WiFi lab with a spare Linux machine and a USB WiFi adapter that supports access point mode, or with a spare router. Keep the lab network separate from your home network, and only test devices you own.')}
{setup('WPA3 lab access point and RADIUS', [
    ['Install tools', '<code>sudo apt install hostapd freeradius</code>'],
    ['Configure WPA3', 'Write <code>/etc/hostapd/hostapd.conf</code> as below with your own long passphrase'],
    ['Start the access point', '<code>sudo systemctl unmask hostapd</code> then <code>sudo systemctl enable --now hostapd</code>, and check <code>journalctl -u hostapd</code>'],
    ['Check from a client', 'On a laptop you own, look at the connection details. It should show WPA3-Personal or SAE'],
    ['Try Enterprise', 'Change hostapd to <code>wpa_key_mgmt=WPA-EAP-SHA256</code> with <code>ieee8021x=1</code>, point it at FreeRADIUS, and set up EAP-TLS with a lab certificate authority'],
    ['Scan your own airspace', 'Use the access point list in your laptop or phone to see which networks and security types are around you']])}
{show('hostapd: WPA3 only with frame protection', HOSTAPD, {7: 'SAE means WPA3-Personal.', 10: 'ieee80211w=2 makes frame protection required.'}, 'text')}
''', kw=['setup', 'hostapd', 'hostapd.conf', 'SAE', 'ieee80211w', 'FreeRADIUS', 'lab access point', 'USB WiFi adapter'])

K.lesson('detect', 'Watching the airwaves', f'''
{talk('Wireless intrusion detection, called WIDS, uses the access points themselves or separate sensors to listen to the air. It learns which access points are approved and raises alerts for unknown radios using your network name, which is the evil twin pattern, for access points plugged into your wired network without permission, and for floods of disconnect frames. Most business WiFi controllers include this. RADIUS logs add another view: many failed sign ins, certificates that were revoked, or devices signing in from unusual places.')}
{run('rogue')}
{detect('WiFi signals', [
    ['Unknown radio broadcasting your network name', 'WIDS, controller rogue reports', 'Locate it, remove it, warn users'],
    ['Unknown access point plugged into your wired network', 'WIDS wired side matching, switch port logs', 'Shut the switch port, find the owner'],
    ['Flood of disconnect frames', 'WIDS', 'Confirm frame protection, locate the source'],
    ['Many RADIUS failures for one account or device', 'RADIUS logs in the SIEM', 'Check the device certificate and the account'],
    ['Devices connecting to staff WiFi without certificates', 'RADIUS logs', 'Fix device profiles, block password based methods']])}
{attck([
    ['Credential Access: adversary in the middle (T1557), for example through a fake access point', 'Prevent: EAP-TLS with server certificate checks. Detect: WIDS rogue alerts.'],
    ['Network Denial of Service (T1498)', 'Prevent: Protected Management Frames. Detect: disconnect frame floods.'],
    ['Valid Accounts (T1078)', 'Prevent: certificates instead of shared passwords. Detect: RADIUS anomalies.']])}
''', kw=['WIDS', 'wireless intrusion detection', 'rogue access point', 'evil twin', 'BSSID', 'RADIUS logs', 'T1557', 'T1498', 'T1078'])

K.lesson('teams', 'Red, Blue and Purple on WiFi', f'''
{teams('With written permission and only on the organisation’s own networks, reviews WiFi settings, checks device profiles for missing certificate validation, and walks the site looking for unapproved access points.',
       'Runs WPA3-Enterprise with EAP-TLS, requires frame protection, isolates guests and IoT, updates firmware, and watches WIDS and RADIUS alerts.',
       'Places an agreed, clearly labelled test access point with a test network name for one hour, and checks the WIDS reports it and the SOC responds.')}
{lab('In your WiFi lab, set up the access point first as WPA2-Personal and then as WPA3-Personal, and compare what your own laptop shows in its connection details each time. Then export or screenshot your laptop’s WiFi profile and check it against the client_check program’s rules.')}
''', kw=['red team', 'blue team', 'purple team', 'lab', 'site survey'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner sets a strong home WiFi password and turns off WPS. A student understands WPA2, WPA3, OWE and Enterprise modes. A professional runs certificate based WiFi and wireless detection. An expert designs wireless security for campuses, factories and hospitals.')}
{ladder(
    '<p>WPA3 or a long WPA2 passphrase, no WPS, guest network, updated router.</p>',
    '<p>SAE, OWE, PMF, 802.1X and EAP-TLS, why server certificate checks matter.</p>',
    '<p>RADIUS and certificate management, WIDS tuning, VLAN design, firmware programmes.</p>',
    '<p>Large scale wireless architecture, regulated environments, wireless security research.</p>')}
{grow('Secure your own router.', 'Explain each WiFi security mode.', 'Run enterprise WiFi with detection.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
