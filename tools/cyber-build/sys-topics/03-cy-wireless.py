# Network and Systems 1.3: wireless security. Checked against IEEE 802.11-1997 (WEP), Borisov, Goldberg and Wagner
# (2001), Fluhrer, Mantin and Shamir (2001), Tews, Weinmann and Pyshkin (2007), IEEE 802.11i (2004, PBKDF2 test
# vector H.4), Viehbock (WPS, 2011), Vanhoef and Piessens (KRACK, 2017), Steube (PMKID, 2018), Vanhoef and Ronen
# (Dragonblood, 2019), Wi-Fi Alliance WPA3 specification, RFC 8110 (OWE) and Antonioli et al. (KNOB, 2019).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-wireless')
K = Kit()

K.code('wep_flaws', r'''
# Why WEP failed: a 24 bit IV repeats quickly, a repeated keystream leaks plaintext, and CRC-32 is not a MAC
import math
import random
import zlib

def rc4(key, n):                         # RC4 keystream, the cipher WEP used
    S = list(range(256))
    j = 0
    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) % 256
        S[i], S[j] = S[j], S[i]
    i = j = 0
    out = []
    for _ in range(n):
        i = (i + 1) % 256
        j = (j + S[i]) % 256
        S[i], S[j] = S[j], S[i]
        out.append(S[(S[i] + S[j]) % 256])
    return bytes(out)

root_key = b"\x13\x37\xc0\xde\x42"      # the shared 40 bit WEP key, the same for every packet

# 1. Birthday paradox: how soon does a random 24 bit IV repeat?
N = 2 ** 24
print("packets for a 50% chance of a repeated IV:", round(math.sqrt(2 * math.log(2) * N)))
rng = random.Random(7)
seen, count = set(), 0
while True:
    iv = rng.randrange(N)
    count += 1
    if iv in seen:
        break
    seen.add(iv)
print("this run saw its first repeat after", count, "packets")

# 2. Same IV means same keystream, and XOR of two ciphertexts is XOR of the two plaintexts
iv = b"\x00\x00\x2a"
ks = rc4(iv + root_key, 32)
p1, p2 = b"GET /bank/login HTTP/1.1  ", b"user=asha&pin=4821&go=yes "
c1 = bytes(a ^ b for a, b in zip(p1, ks))
c2 = bytes(a ^ b for a, b in zip(p2, ks))
leak = bytes(a ^ b for a, b in zip(c1, c2))
print("attacker who guesses p1 recovers p2:", bytes(a ^ b for a, b in zip(leak, p1)))

# 3. CRC-32 is linear: flip bits in the message and fix the checksum without the key
msg = b"pay 0100 to bob"
crc = zlib.crc32(msg)
delta = bytes(a ^ b for a, b in zip(msg, b"pay 9900 to eve"))
fixed_crc = crc ^ zlib.crc32(delta) ^ zlib.crc32(bytes(len(msg)))
print("forged message passes the CRC check:", fixed_crc == zlib.crc32(b"pay 9900 to eve"))
''', long=True)

K.code('wpa2_psk', r'''
# WPA2-Personal: how the pass phrase becomes keys, and why a captured handshake allows offline guessing
import hashlib
import hmac

def pmk(passphrase, ssid):              # 802.11i: PBKDF2-HMAC-SHA1, 4096 rounds, 256 bits
    return hashlib.pbkdf2_hmac("sha1", passphrase.encode(), ssid.encode(), 4096, 32)

print("802.11i test vector, 'password' on SSID 'IEEE':")
print("  ", pmk("password", "IEEE").hex())

def prf(key, label, data, nbytes):      # the 802.11i pseudo random function built on HMAC-SHA1
    out = b""
    i = 0
    while len(out) < nbytes:
        out += hmac.new(key, label + b"\x00" + data + bytes([i]), hashlib.sha1).digest()
        i += 1
    return out[:nbytes]

def ptk(pmk_, ap_mac, sta_mac, anonce, snonce):
    data = min(ap_mac, sta_mac) + max(ap_mac, sta_mac) + min(anonce, snonce) + max(anonce, snonce)
    return prf(pmk_, b"Pairwise key expansion", data, 48)    # KCK 16 + KEK 16 + TK 16 bytes

# A pretend capture of the 4 way handshake (everything here is sent in the clear)
ap, sta = bytes.fromhex("020000000001"), bytes.fromhex("020000000002")
anonce, snonce = hashlib.sha256(b"a").digest(), hashlib.sha256(b"s").digest()
eapol = b"EAPOL message 2 contents"
real = ptk(pmk("sunflower77", "CafeNet"), ap, sta, anonce, snonce)
mic = hmac.new(real[:16], eapol, hashlib.sha1).digest()[:16]   # message 2 carries this MIC

# Offline dictionary attack: no more contact with the network is needed
wordlist = ["password", "12345678", "cafenet123", "sunflower77", "letmein1"]
for guess in wordlist:
    k = ptk(pmk(guess, "CafeNet"), ap, sta, anonce, snonce)
    if hmac.new(k[:16], eapol, hashlib.sha1).digest()[:16] == mic:
        print("pass phrase found offline:", guess)
        break
print("defence: a long random pass phrase, or WPA3-SAE, which removes offline guessing")
''', long=True)

K.code('wps_pin', r'''
# Why WPS PINs fall in hours: the router checks the two halves of the PIN separately (Viehbock, 2011)
def checksum(pin7):                      # the last digit of a WPS PIN is a checksum of the first 7
    accum = 0
    while pin7:
        accum += 3 * (pin7 % 10)
        pin7 //= 10
        accum += pin7 % 10
        pin7 //= 10
    return (10 - accum % 10) % 10

print("PIN 1234567 + checksum ->", f"1234567{checksum(1234567)}")
print("naive guesses for 8 digits:", 10 ** 8)
print("but the 8th digit is a checksum:", 10 ** 7)
print("and the halves are confirmed separately:", 10 ** 4, "+", 10 ** 3, "=", 10 ** 4 + 10 ** 3)
seconds_per_try = 1.5
print(f"at {seconds_per_try} s per try, worst case: {(10 ** 4 + 10 ** 3) * seconds_per_try / 3600:.1f} hours")
print("defence: turn WPS PIN mode off, or use routers that lock out after failures")
''', long=True)

K.code('rogue_ap', r'''
# Spot rogue access points and evil twins in a list of beacons (a pretend Wi-Fi survey)
authorised = {                           # what IT installed: BSSID -> (SSID, security)
    "a0:00:00:00:00:01": ("CorpWiFi", "WPA3-Enterprise"),
    "a0:00:00:00:00:02": ("CorpWiFi", "WPA3-Enterprise"),
    "a0:00:00:00:00:10": ("CorpGuest", "WPA3-SAE"),
}
survey = [                               # (BSSID, SSID, security, signal in dBm)
    ("a0:00:00:00:00:01", "CorpWiFi", "WPA3-Enterprise", -60),
    ("de:ad:be:ef:00:01", "CorpWiFi", "WPA2-PSK", -38),        # same name, stronger, weaker security
    ("a0:00:00:00:00:10", "CorpGuest", "WPA3-SAE", -55),
    ("12:34:56:78:9a:bc", "Printer-Setup", "Open", -70),        # someone plugged in a device AP
    ("a0:00:00:00:00:02", "CorpWiFi", "WPA2-PSK", -58),         # a real AP that was misconfigured
]
our_ssids = {ssid for ssid, sec in authorised.values()}
for bssid, ssid, sec, dbm in survey:
    if bssid in authorised:
        want = authorised[bssid][1]
        verdict = "ok" if sec == want else f"MISCONFIGURED: {sec}, should be {want}"
    elif ssid in our_ssids:
        verdict = "EVIL TWIN: our network name from an unknown radio"
    else:
        verdict = "rogue or neighbour: check where it is"
    print(f"{bssid}  {ssid:14} {sec:16} {dbm:4} dBm -> {verdict}")
''', long=True)

K.lesson('idea', 'Why wireless needs its own security', f'''
<h3>Talking across the courtyard</h3>
<p>Two neighbours have a telephone cable between their flats, from the days when they were children. Whoever wants to listen in has to find the cable and cut it open. One day the cable breaks, and from then on they talk from balcony to balcony. It is more convenient. And eleven other balconies can hear them.</p>
<p>This is the difference between a cable and radio. A cable has a place. Radio waves go through the wall, across the street and into the parked car. You cannot stop them at your own front door. Whoever wants to listen does not have to break in anywhere, and you will not notice.</p>
{wwh('<b>Wireless security</b> protects radio networks: access control (who may join), confidentiality and integrity of frames, and authentication of the network itself.',
     'Radio reaches anyone nearby, so listening and fake access points need no physical access. Weak Wi-Fi has been the first step of large breaches.',
     'Modern Wi-Fi uses WPA3: SAE for home networks, 802.1X with EAP-TLS for enterprises, AES-CCMP or GCMP encryption, and protected management frames.')}
<p>A cable therefore gave you three things for free that you never thought about. Only somebody in the house can join in. Nobody else hears it. And you know that at the other end of the cable there is your own box and not somebody else&rsquo;s. With radio each of these three has to be built with mathematics.</p>
{table(['Generation', 'Year', 'Encryption and integrity', 'Status'], [
    ['WEP', '1997', 'RC4 with 24 bit IV, CRC-32', 'Broken in minutes, never use'],
    ['WPA (TKIP)', '2003', 'RC4 with per packet keys, Michael MIC', 'Deprecated'],
    ['WPA2 (802.11i)', '2004', 'AES-CCMP', 'Still common, PSK allows offline guessing'],
    ['WPA3', '2018', 'AES-CCMP or GCMP, SAE, protected management frames', 'Current, required for Wi-Fi 6 certification'],
    ['Wi-Fi Enhanced Open (OWE)', '2018', 'Unauthenticated Diffie-Hellman for open networks', 'Encrypts café Wi-Fi without a password']])}
<h3>Four attempts</h3>
<p>The table is a story of learning. The first attempt was broken after four years, so thoroughly that it is still used today as a teaching example. The second was a plaster. The third was good and still has one weak spot that depends on the password you choose. The fourth has closed this one too.</p>
<p>It is worth looking at the first in spite of everything. Its mistakes were not stupid. Good engineers made them, and each of these mistakes is still being made in other places.</p>
{safe('Only capture or attack wireless networks you own, in a lab or with written permission. Recording other people’s Wi-Fi traffic or cracking their passwords is illegal in most countries. The programs here use made up handshakes and packets.')}
{src('IEEE 802.11-1997, Borisov, Goldberg and Wagner, Intercepting Mobile Communications (MobiCom 2001), Fluhrer, Mantin and Shamir (SAC 2001), Tews, Weinmann and Pyshkin (2007), IEEE 802.11i-2004, Viehböck, Brute forcing Wi-Fi Protected Setup (2011), Vanhoef and Piessens, KRACK (CCS 2017), Vanhoef and Ronen, Dragonblood (IEEE S&amp;P 2020), RFC 8110, Antonioli, Tippenhauer and Rasmussen, KNOB (USENIX Security 2019), Vanhoef, FragAttacks (2021).')}
''', kw=['wireless security', 'Wi-Fi', 'WEP', 'WPA', 'WPA2', 'WPA3', 'TJX breach', 'OWE', 'Enhanced Open', '802.11'])

K.lesson('wep', 'How WEP broke', f'''
<h3>The two brothers and the thick book</h3>
<p>Two brothers write secret messages to each other. Each has the same thick book. For each letter one of them opens the book at some page and mixes his text with the text on this page, letter by letter. On the outside of the envelope he writes the page number, so that the other one knows where to open it.</p>
<p>This is a good method, with one condition: no page may ever be used twice. The first system for Wi-Fi was built just like this. The page number is called the initialisation vector, IV for short, and it has 24 bits. So the book has 16,777,216 pages.</p>
<p>That sounds like a lot. The question is how long it takes until a page comes up twice, if you open the book at random.</p>
{viz('cywep')}
<h3>Earlier than anyone thinks</h3>
<p>Watch the numbers. After 1000 letters the chance of a double page is 3 percent. After 4823 it is 50. After 10,000 it is 95. Not after millions, but after a few thousand. A busy network sends that many in a few seconds.</p>
<p>You know the reason from the chapter on fingerprints: it is not about whether somebody hits one particular page. It is about whether any two hit the same one, and the number of pairs grows much faster than the number of letters.</p>
<p>Now choose 48 bits. The number of pages has not doubled, it has grown by a factor of 16 million. And the newer systems do not open the book at random any more. They count: page 1, page 2, page 3. As long as nobody starts from the beginning, nothing comes up twice at all.</p>
{fxs(fx('Birthday bound', 'P(repeat) &asymp; 1 &minus; e<sup>&minus;n&sup2;/(2N)</sup>, 50% at n &asymp; &radic;(2N ln 2) &asymp; 1.177&radic;N', 'N = 2<sup>24</sup>: n &asymp; 1.177 &times; 4096 = 4823 packets.', key=True),
     fx('Keystream reuse', 'c<sub>1</sub> &oplus; c<sub>2</sub> = (p<sub>1</sub> &oplus; k) &oplus; (p<sub>2</sub> &oplus; k) = p<sub>1</sub> &oplus; p<sub>2</sub>', 'Knowing or guessing p<sub>1</sub> gives p<sub>2</sub>. The program recovers a PIN this way.', key=True),
     fx('CRC linearity', 'CRC(a &oplus; b) = CRC(a) &oplus; CRC(b) &oplus; CRC(0)', 'So a bit flip &Delta; in the message is fixed by XORing CRC(&Delta;) &oplus; CRC(0) into the checksum. A checksum is not a MAC.', key=True))}
<h3>Two slides on top of each other</h3>
<p>What is so bad about a double page? Imagine two drawings, both printed over with the same confusing pattern on transparent film. On its own neither shows anything. Lay them on top of each other in the right way, and the pattern cancels itself out. What remains is both drawings in one picture. If you know one of them, you see the other.</p>
<p>This is what the second formula says. The two mixtures are combined, the page from the book disappears completely, and what is left is text combined with text. And half of what computers send to each other is known in advance: greetings, headers, the same words again and again.</p>
{run('wep_flaws')}
<h3>Read the output from top to bottom</h3>
<p>Line 1 is the calculation, line 2 is an attempt: this time a page came up twice after 2651 letters. In line 3 there is a user name and a PIN in plain text. The program did not know the key and did not look for it. It only knew what was in one other letter.</p>
<h3>The sum on the till receipt</h3>
<p>Line 4 is a different mistake. &ldquo;Forged message passes the CRC check: True.&rdquo; To see whether something was changed on the way, a check number was sent along. Think of a till receipt with a total at the bottom. If a coffee stain has made a number unreadable, the total helps. But if somebody changes a price on purpose, he changes the total as well. Everybody can add up.</p>
<p>A check number against accidents does not help against a person. For that you need a number that only somebody with the key can calculate. This confusion has not died out. If somebody tells you &ldquo;we have a checksum&rdquo;, ask: against dust, or against people?</p>
{note('Lessons from WEP that apply everywhere: never reuse a nonce with a stream cipher, use a keyed MAC (or an AEAD cipher) for integrity, never put known bytes in front of a key for RC4, and have designs reviewed in public before they ship.', 'exam')}
''', kw=['WEP', 'RC4', 'initialisation vector', 'IV reuse', 'birthday paradox', 'keystream reuse', 'CRC-32', 'linearity', 'FMS attack', 'PTW attack', 'Borisov Goldberg Wagner'])

K.lesson('wpa2', 'WPA2: the four way handshake and offline guessing', f'''
<h3>The puzzle with the solution at the back</h3>
<p>In a puzzle magazine you can check at home whether your solution is right. You turn to the last page. Nobody sees how many attempts you need. If the magazine had no last page and you had to write to the editors with each attempt, you would soon give up.</p>
<p>In the third attempt, WPA2, almost everything is right. Good encryption, a counter that never repeats, a genuine seal. The weak spot is the last page of the magazine.</p>
{viz('cyhandshake')}
<h3>Four messages</h3>
<p>The phone and the router both know the password. Neither wants to say it out loud, after all everybody can hear. So the router says a random number. The phone also says one, and mixes everything together: password, both random numbers, both device addresses. A key comes out of this. With a part of it the phone seals its message. The router mixes the same things, gets the same key and sees that the seal fits. So the other one knows the password. In messages 3 and 4 they confirm it to each other.</p>
<p>It is an elegant proof. The password was never said out loud.</p>
{wwh('<b>WPA2-Personal</b>: PMK = PBKDF2-HMAC-SHA1(pass phrase, SSID, 4096, 256 bits). The four way handshake derives a fresh PTK per session from the PMK, both MACs and two nonces, then installs keys for CCMP.',
     'It gives strong AES encryption and per session keys, and it is still everywhere, so knowing its limits matters.',
     'PTK = PRF(PMK, "Pairwise key expansion", min(MACs) &#8214; max(MACs) &#8214; min(nonces) &#8214; max(nonces)). The first 16 bytes (KCK) make the MIC on handshake messages.')}
<p>But the seal was. Somebody on the street has recorded the two random numbers, the two addresses and the seal. At home he takes a word from a list, mixes it with the same things and compares the seal. Does not fit, next word. The seal is the page at the back with the solution. Nobody sees how many attempts he needs.</p>
{run('wpa2_psk')}
<h3>What the program finds</h3>
<p>The first two lines show that the program does the sums correctly: it is an official test example, and the number is right. Then it finds the pass phrase of an invented network: <code>sunflower77</code>. It is not short, eleven characters, and it even has a number at the end. But it consists of a word and two digits, and lists of guesses consist of exactly such things.</p>
<h3>How long does it take</h3>
<p>The designers built in a brake. For every attempt the sum has to be done 8192 times. A computer that manages a billion of these small sums a second therefore still tries 122,000 words per second.</p>
{fxs(fx('Pass phrase to PMK', 'PMK = PBKDF2(HMAC-SHA1, pass phrase, SSID, 4096, 32 bytes)', '802.11i test vector: "password" on SSID "IEEE" gives f42c6fc5...a12e, which the program reproduces.', key=True),
     fx('Cost of a guess', 'about 2 &times; 4096 = 8192 HMAC-SHA1 per PMK (two output blocks)', 'At 10<sup>9</sup> HMAC per second: about 122000 guesses per second. 8 lowercase letters (26<sup>8</sup>) fall in about 20 days, a 20 character random pass phrase never.', key=True),
     fx('Strength of a random pass phrase', 'bits = L &times; log<sub>2</sub>(alphabet)', '20 characters from 62 letters and digits: 20 &times; 5.95 &asymp; 119 bits.'))}
<p>Do the sum with that. Eight lowercase letters are 26 to the power of 8, about 209 billion possibilities. Divided by 122,000 that is 1.7 million seconds, 20 days. Twenty random characters, letters and digits, have 119 bits. For that all the computers in the world would not be enough. The method is the same both times. Only the password decides.</p>
<p>And one more consolation: the network name is mixed in too. So nobody can calculate a list for all the networks in the world in advance, except for the names that thousands of routers have. If your network is still called the way it was when it came out of the box, change that.</p>
{table(['Attack', 'Year', 'Needs', 'Fix'], [
    ['Offline dictionary on the handshake', '2004 onwards', 'A recorded handshake, a weak pass phrase', 'Long random pass phrase, WPA3-SAE'],
    ['PMKID', '2018', 'Message 1 from the access point only', 'Same as above, disable PMKID caching for PSK'],
    ['WPS PIN brute force', '2011', 'WPS PIN mode on', 'Turn WPS PIN off'],
    ['KRACK (key reinstallation)', '2017', 'Man in the middle position on the channel', 'Patched clients and access points'],
    ['FragAttacks', '2021', 'Nearby attacker, design and implementation flaws in fragmentation', 'Firmware updates']])}
<h3>The mistake in the third message</h3>
<p>In 2017 somebody noticed that a device can be persuaded to accept the third message twice. It then installed the same key once more and started counting again from page 1. There it was again, the page used twice, the mistake from 1997. The mathematics had even been proved correct. The proof had only not asked what happens if somebody does the same step twice. Updates have closed the gap. That is one reason why a phone that no longer gets any updates should not be used for ever.</p>
''', kw=['WPA2', '802.11i', 'CCMP', 'PSK', 'PBKDF2', 'PMK', 'PTK', 'four way handshake', 'ANonce', 'SNonce', 'MIC', 'offline dictionary attack', 'PMKID', 'KRACK', 'FragAttacks'])

K.lesson('wps', 'WPS, WPA3 and enterprise Wi-Fi', f'''
<h3>Warm, warmer, hot</h3>
<p>At children&rsquo;s birthday parties something is hidden, and the others call &ldquo;cold&rdquo;, &ldquo;warm&rdquo;, &ldquo;hot&rdquo;. Without these calls you would search the whole house. With them you have it in two minutes.</p>
<p>Because long passwords are a nuisance, somebody invented a button and a number for routers: eight digits, and the device is connected. Eight digits are 100 million possibilities. At one and a half seconds per attempt that is almost five years. That sounds safe.</p>
{run('wps_pin')}
<h3>From 100 million to 11,000</h3>
<p>First, the last digit is a check digit that anybody can calculate. That leaves 10 million. And then the router calls &ldquo;warm&rdquo;: after the first four digits it already says whether they are right. So you do not have to find seven digits at once. First four, that is 10,000 possibilities, then three, that is 1000. Together 11,000 at most. The lock has turned from five years into 4.6 hours.</p>
<p>This is a pattern you will meet everywhere. A secret that can be checked in pieces is only as strong as the sum of the pieces and not as their product. Never tell anybody that they are half right.</p>
<p>What to do is simple: go to the settings of the router, find WPS and switch it off. The device may still have the button, it just no longer does anything.</p>
<h3>The driver with the sign</h3>
<p>At the airport there is a man with a sign that has your name on it. You go with him. Why? Because your name is on the sign. Anyone can write a sign.</p>
<p>Your phone knows its networks by their name. If it sees the name, it wants to join, and it takes the strongest signal. Whoever puts up a box with the same name closer to you is the man with the sign.</p>
{viz('cyeviltwin')}
<h3>Go through all five settings</h3>
<p>With the open network it works at once. With the password on the wall of the café too, because the man has read the wall as well. With &ldquo;802.1X, certificate check OFF&rdquo; the phone even hands over something from which the password can be calculated at home later.</p>
<p>Now switch the check on. The man would have to show a passport of the company, and he has none. The phone turns round before it has said anything. It is the same passport as in the chapter on certificates, and the same mistake if somebody switches the check off &ldquo;because it did not work otherwise&rdquo;.</p>
{run('rogue_ap')}
<h3>A walk with the list</h3>
<p>The company has a list of its own boxes. The program walks through the building and compares. Look at line 2: the right name, an unknown box, and with −38 the strongest signal of all. The number is negative because it is measured against a large reference value, and closer to zero is louder. A false box has to be loud, otherwise nobody would choose it. This also gives it away.</p>
<p>Line 4 is probably only a printer. Line 5 is one of your own, but set up wrongly. That is the most frequent finding on such a walk: it is not the attacker. It is your own forgotten box.</p>
{fxs(fx('WPS PIN search', '10<sup>4</sup> + 10<sup>3</sup> = 11000 guesses instead of 10<sup>8</sup>', 'The 8th digit is a checksum (10<sup>7</sup>), and the halves are confirmed separately. At 1.5 s per try: about 4.6 hours.', key=True),
     fx('SAE (simplified)', 'PE = hash to curve(password, MACs), each side sends commit s = r + m and E = &minus;m&middot;PE, then K = r&middot;(s<sub>peer</sub>&middot;PE + E<sub>peer</sub>)', 'Fresh r and m every run: the transcript reveals nothing that can test a password guess offline.'))}
<h3>The fourth attempt</h3>
<p>What is different in WPA3? The puzzle no longer has a page at the back. Each time both throw in fresh random secrets that never go out over the air. What can be recorded is worthless for trying out at home. Whoever wants to guess has to go to the router for every single attempt, and it can say after a few: now wait. Your eleven character password with the word in it is still not beautiful. But it is no longer lost in a night.</p>
{table(['Setting', 'Home or small office', 'Enterprise'], [
    ['Mode', 'WPA3-Personal (SAE), or WPA2/WPA3 transition', 'WPA3-Enterprise with 802.1X'],
    ['Authentication', 'Long random pass phrase', 'EAP-TLS certificates, or PEAP with server certificate checks enforced'],
    ['Extras', 'WPS off, firmware updated, admin password changed', 'Protected management frames, rogue AP detection, separate guest network'],
    ['Guest or public', 'Separate guest network', 'OWE (Enhanced Open) or a captive portal plus VPN']])}
{note('Bluetooth has its own history: BlueBorne (2017) allowed takeover of unpatched devices over the air, and KNOB (2019) let an attacker force the encryption key of Bluetooth Classic down to one byte of entropy, only 256 possibilities. Keep devices updated and turn Bluetooth off when not needed.', 'warn')}
''', kw=['WPS', 'WPS PIN', 'Viehbock', 'Reaver', 'WPA3', 'SAE', 'Dragonfly', 'forward secrecy', 'Dragonblood', 'protected management frames', '802.11w', '802.1X', 'EAP-TLS', 'PEAP', 'RADIUS', 'evil twin', 'rogue access point', 'Bluetooth', 'BlueBorne', 'KNOB'])

K.lesson('versus', 'Wi-Fi security options compared', f'''
<h3>Which one where</h3>
<p>You do not need to know everything about all five. You need to know who comes in through the door.</p>
<p>At home there is a handful of people whom you trust. One shared password is fine. In a company people come and go. If they all had the same password, you would have to change it for everyone each time somebody leaves, and nobody does that. So each gets their own key. In a café strangers come. There nobody needs a password, but still nobody should be able to listen.</p>
{versus('Wireless security choices', ['', 'WEP', 'WPA2-Personal', 'WPA3-Personal', 'WPA2/3-Enterprise', 'OWE'], [
    ['Encryption', 'RC4, broken', 'AES-CCMP', 'AES-CCMP or GCMP', 'AES-CCMP or GCMP', 'AES-CCMP'],
    ['Authentication', 'Shared key', 'Shared pass phrase', 'Shared password with SAE', 'Per user via 802.1X', 'None'],
    ['Offline guessing', 'Key recovered outright', 'Yes, from one handshake', 'No', 'Depends on EAP method', 'Not applicable'],
    ['Forward secrecy', 'No', 'No', 'Yes', 'With EAP-TLS and fresh keys', 'Yes'],
    ['Use for', 'Nothing', 'Legacy devices, long pass phrase', 'Homes, small offices', 'Organisations', 'Cafés, airports']],
    'Use WPA3: SAE at home, 802.1X with EAP-TLS and enforced server certificate checks at work, and OWE for open networks.')}
<p>Look at the row &ldquo;Forward secrecy&rdquo;. It answers a question that is easily forgotten: if somebody records everything today and learns the password next year, can he then read today&rsquo;s conversations? With the older kind, yes. With the newer one, no.</p>
''', kw=['comparison', 'WEP', 'WPA2', 'WPA3', 'Enterprise', 'OWE'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Learning to listen to birds</h3>
<p>Somebody who begins hears &ldquo;a bird&rdquo;. Then he hears that there are two different ones. After a year he knows from a single note which one it is, how far away it is and that something has disturbed it. The wood has not changed. With radio it is the same. The air is full of it, and you learn to hear what is in it.</p>
{ladder(
    '<p>Use WPA3 or WPA2 with a long pass phrase, turn off WPS, update your router, and treat public Wi-Fi as untrusted.</p>',
    '<p>WEP’s IV birthday problem, keystream reuse and CRC linearity, the PBKDF2 and four way handshake maths, offline guessing costs, WPS halves and evil twins.</p>',
    '<p>802.1X and EAP-TLS, PMF, KRACK and the gap between proofs and state machines, SAE and PAKEs, GCMP, rogue AP detection with wireless IDS.</p>',
    '<p>Formal analysis of Wi-Fi protocols, Dragonblood style side channels, stack fuzzing, FragAttacks style design flaws, and Bluetooth key negotiation attacks such as KNOB and BIAS.</p>')}
{grow('Choose the right Wi-Fi settings and explain why.',
      'Compute guessing costs and explain each historic attack.',
      'Analyse handshakes and implementations for subtle flaws.')}
<p>A good way to begin is an app that shows the networks in the surroundings, with their name, protection and strength. Walk through your own flat with it. You will see how the numbers get worse behind each wall, and how many of the neighbours&rsquo; networks you know by now.</p>
''', kw=['beginner', 'expert', 'Tamarin', 'fuzzing', 'BIAS'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the guest house in Kilkee</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Orla and Fintan run a guest house on the west coast of Ireland, nine rooms and a view of the bay. The Wi-Fi password is on a card in every room: <code>seaview22</code>. It has been there for seven years. The till, the booking computer and the camera above the bicycle shed all hang on the same network.</p>
<p>Their niece Aoife visits and does the sum on the back of a menu. If somebody parks outside for ten minutes and records one phone logging in, he can try out at home. Good lists have perhaps 100 million words with numbers at the end. At 122,000 attempts a second that is 820 seconds. Less than a quarter of an hour. And he would not even need to, as the card is hanging in the room and appears in the holiday photos on the internet.</p>
<p>Fintan wants a password with special characters. Aoife shakes her head: &ldquo;Then nobody will be able to type it in, and you will have to explain it nine times a day.&rdquo; She rolls dice and takes five words from a list of 7776 words. They have nothing to do with each other: <code>kettle orbit walnut seventy harp</code>. There are 7776 to the power of 5 possibilities, almost 28 billion billion. At the same speed this takes about seven million years.</p>
<p>But the more important step is another one. They set up two networks. On the guest network there are the guests and nothing else, and it changes its password every spring together with the breakfast menu. On the other there are the till, the computer and the camera, with the five words, and this one is not written on any card. They switch the button with the eight digits off.</p>
<p>In the settings Aoife still finds an entry &ldquo;WPA2/WPA3 transition&rdquo;. She leaves it like that. One guest has been coming with the same old tablet for eleven years, and he is part of the house.</p>
<h3>A wrong belief: &ldquo;I have hidden the network name, so nobody can find it&rdquo;</h3>
<p>Many routers have a tick box for this, and it feels like locking up. It is like a house without a number plate. The postman has more trouble, the burglar still sees a house.</p>
<p>Your phone has to find the hidden network too. So it keeps asking, everywhere you go: &ldquo;Is the network called such and such here?&rdquo; It calls out the name that was supposed to be hidden, in the bus and in the café. The same goes for the list of permitted device addresses. These addresses are sent openly with every packet, and anyone can give themselves a different one. Both cost you trouble and stop nobody. Five diced words stop everybody.</p>
<h3>What you should take with you</h3>
<ul><li>Radio has no walls. Whoever wants to listen does not need to break in.</li><li>A page of the book may never be used twice. With 24 bits this happens after about 4800 letters.</li><li>A checksum helps against dust, not against people.</li><li>If a guess can be checked at home, only the length and the randomness of the password count. 8 letters: 20 days. 20 random characters: never.</li><li>A secret that is confirmed in halves is hardly one any more: 10,000 + 1000 instead of 100 million.</li><li>A name is not a proof. Have the passport shown to you.</li></ul>
<p>Something for today: open the settings of your router and look for three things. Is there WPA3 or WPA2 at the top? Is WPS switched off? Is there a guest network to which the television and the light bulbs could move? Then delete the network names on your phone of all those cafés and hotels where you will not be going again. Each of them is a name that a stranger could write on a sign.</p>
{recap([
    '<b>Radio has no walls</b>: wireless security must control access, protect frames and authenticate the network.',
    '<b>WEP</b>: 24 bit IV repeats after about 4823 packets (birthday), keystream reuse leaks p<sub>1</sub> &oplus; p<sub>2</sub>, CRC-32 is linear, FMS and PTW recover the key.',
    '<b>WPA2</b>: AES-CCMP. PMK = PBKDF2(pass phrase, SSID, 4096). Four way handshake gives PTK. A recording allows offline guessing (PMKID too).',
    '<b>Attacks</b>: WPS halves (11000 guesses), KRACK nonce reuse (2017), FragAttacks (2021), evil twins.',
    '<b>WPA3</b>: SAE (Dragonfly) stops offline guessing and gives forward secrecy. PMF required. Dragonblood fixed by constant time code.',
    '<b>Enterprise</b>: 802.1X with EAP-TLS, and always validate the server certificate. OWE for open networks.',
    '<b>Bluetooth</b>: BlueBorne, KNOB (1 byte keys), BIAS. Update and disable when unused.'],
    'Next, Network and Systems 2.1: authentication, from passwords and MFA to passkeys, Kerberos and OAuth.')}
{files('Three tasks: the WPS checksum digit, the IV birthday probability, and finding a WPA2 pass phrase from a PMK with a word list.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which Wi-Fi security should a new home router use?', ['WEP', 'WPA (TKIP)', 'WPA3-Personal, or WPA2 with a long random pass phrase', 'Open with a hidden name'], 2, 'Newest.', 'WEP and TKIP are broken, and hiding the network name does not protect anything.')
K.quiz('e', 'Why is radio harder to protect than a cable?', ['It is slower', 'Anyone nearby can listen and transmit without plugging in', 'It uses more power', 'It has no addresses'], 1, 'No walls.', 'Signals reach car parks and neighbours.')
K.quiz('e', 'What should you do with WPS PIN mode on a router?', ['Leave it on', 'Turn it off', 'Change the PIN daily', 'Share the PIN'], 1, '11000 guesses.', 'The PIN design lets attackers find it in hours.')
K.quiz('e', 'An evil twin is', ['A backup router', 'A fake access point using a real network’s name', 'Two routers on one channel', 'A Bluetooth headset'], 1, 'Same name.', 'Devices join the strongest known name unless the network proves who it is.')
K.quiz('m', 'Why does a repeated WEP IV leak data?', ['The IV is the key', 'Same IV and key give the same RC4 keystream, so XOR of two ciphertexts is XOR of two plaintexts', 'CRC fails', 'Packets get lost'], 1, 'Keystream reuse.', 'Predictable plaintext then reveals the other message.')
K.quiz('m', 'What can an attacker do with a captured WPA2-PSK four way handshake?', ['Nothing', 'Test pass phrase guesses offline until the MIC matches', 'Read traffic immediately', 'Change the SSID'], 1, 'Offline.', 'Everything except the pass phrase is in the clear, so guesses can be checked at home.')
K.quiz('m', 'What is the salt in WPA2’s PBKDF2?', ['A random number', 'The network name (SSID)', 'The MAC address', 'The time'], 1, 'Common names.', 'That is why precomputed tables exist for common SSIDs like "linksys". A unique SSID helps a little, a strong pass phrase helps a lot.')
K.quiz('m', 'What does SAE in WPA3 prevent?', ['Jamming', 'Offline dictionary attacks on a recorded handshake', 'Evil twins on open networks', 'All side channels'], 1, 'PAKE.', 'Fresh secrets mean each guess needs a live attempt.')
K.quiz('m', 'In 802.1X Wi-Fi, what must clients check to stop evil twins?', ['Signal strength', 'The RADIUS server’s certificate and name', 'The channel number', 'The MAC address of the AP'], 1, 'Server identity.', 'Without it, a fake RADIUS server collects login hashes.')
K.quiz('h', 'Why could an attacker fix WEP’s CRC-32 after changing a packet?', ['CRC is secret', 'CRC is linear, so the change to the checksum is computable from the change to the message', 'CRC is encrypted twice', 'RC4 hides it'], 1, 'Linear.', 'CRC(a &oplus; b) = CRC(a) &oplus; CRC(b) &oplus; CRC(0). Integrity needs a keyed MAC.')
K.quiz('h', 'What did KRACK (2017) force a victim to do?', ['Reveal its password', 'Reinstall a key already in use, resetting the packet number so nonces repeat', 'Use WEP', 'Disconnect forever'], 1, 'Reinstallation.', 'Replaying message 3 caused the reset. Nonce reuse breaks CCMP and GCMP guarantees.')
K.quiz('h', 'The WPS PIN has 8 digits. Why are only 11000 guesses needed?', ['PINs are short', 'The last digit is a checksum, and the first 4 and next 3 digits are confirmed separately', 'Routers print the PIN', 'Only even digits are used'], 1, 'Halves.', '10<sup>4</sup> + 10<sup>3</sup> = 11000.')
K.quiz('h', 'What does Wi-Fi Enhanced Open (OWE) give an open café network?', ['Passwords', 'Encryption between each device and the access point using unauthenticated Diffie-Hellman', 'Authentication of the café', 'Free VPN'], 1, 'RFC 8110.', 'Passive listeners are stopped, but an active evil twin is still possible without authentication.')
K.quiz('x', 'In the style of a Berkeley CS 161 question: the four way handshake was proven secure, yet KRACK broke it. Why?', ['The proof was wrong', 'The proof did not model when keys are installed or that message 3 may be retransmitted', 'AES was broken', 'KRACK used quantum computers'], 1, 'Model gap.', 'Proofs cover the model. The state machine in real code had behaviour the model left out.')
K.quiz('x', 'In the style of an IIT Delhi wireless security exam: about how many packets give a 50% chance of a repeated random 24 bit IV?', ['2<sup>24</sup>', 'About 4823', 'About 1000', '2<sup>12</sup> exactly'], 1, '&radic;(2N ln 2).', '1.1774 &times; 2<sup>12</sup> &asymp; 4823.')

K.calc('e', 'How many different 24 bit IVs exist?', '16777216', '2<sup>24</sup>.', ['24 bits.', '2<sup>24</sup> = 16777216.', eq('16777216')], check=2 ** 24)
K.calc('e', 'How many guesses does the WPS halves attack need at most?', '11000', '10<sup>4</sup> + 10<sup>3</sup>.', ['First half: 4 digits.', 'Second half: 3 digits plus the checksum.', eq('11000')], check=10 ** 4 + 10 ** 3)
K.calc('e', '"64 bit WEP" was a 40 bit key plus the IV. How many bits was the IV?', '24', '64 &minus; 40.', ['Only 40 bits were secret.', '64 &minus; 40 = 24.', eq('24 bits')], check=64 - 40)
K.calc('m', 'About how many packets give a 50% chance of a repeated 24 bit IV? Use &radic;(2N ln 2).', '4823', 'N = 2<sup>24</sup>.', ['2N ln 2 = 2 &times; 16777216 &times; 0.693 = 23258000.', '&radic; &asymp; 4823.', eq('about 4823')], check=round((2 * 2 ** 24 * __import__('math').log(2)) ** 0.5))
K.calc('m', 'At 1000 packets per second, how many hours to use every 24 bit IV once? Round to a whole number.', '5', '2<sup>24</sup> / 1000 / 3600.', ['16777 seconds.', '/ 3600 = 4.66.', eq('about 5 hours')], check=round(2 ** 24 / 1000 / 3600))
K.calc('m', 'A PMK costs 8192 HMAC-SHA1 operations. A GPU does 10<sup>9</sup> per second. About how many thousand guesses per second? Round to a whole number.', '122', '10<sup>9</sup> / 8192.', ['10<sup>9</sup> / 8192 = 122070.', 'In thousands.', eq('about 122 thousand')], check=round(1e9 / 8192 / 1000))
K.calc('m', 'At that rate, how many days to try all 8 lowercase letter pass phrases (26<sup>8</sup>)? Round to a whole number.', '20', '26<sup>8</sup> / 122070 / 86400.', ['26<sup>8</sup> = 208827064576.', '/ 122070 = 1710700 s = 19.8 days.', eq('about 20 days')], check=round(26 ** 8 / (1e9 / 8192) / 86400))
K.calc('m', 'WPS halves attack at 1.5 seconds per try: worst case in seconds?', '16500', '11000 &times; 1.5.', ['11000 guesses.', '&times; 1.5 = 16500 s, about 4.6 hours.', eq('16500 s')], check=round(11000 * 1.5))
K.calc('h', 'KNOB forced Bluetooth key entropy down to 1 byte. How many keys must an attacker try?', '256', '2<sup>8</sup>.', ['1 byte = 8 bits.', '2<sup>8</sup> = 256.', eq('256 keys')], check=2 ** 8)
K.calc('h', 'Chance of an IV repeat after 10000 packets with 24 bit IVs, in percent? Round to a whole number.', '95', '1 &minus; e<sup>&minus;n&sup2;/2N</sup>.', ['n&sup2;/2N = 10<sup>8</sup> / 33554432 = 2.98.', '1 &minus; e<sup>&minus;2.98</sup> = 0.949.', eq('about 95%')], check=round(100 * (1 - __import__('math').exp(-1e8 / 2 ** 25))))
K.calc('h', 'A random pass phrase of 20 characters from 62 letters and digits has about how many bits? Round to a whole number.', '119', '20 &times; log<sub>2</sub> 62.', ['log<sub>2</sub> 62 = 5.954.', '&times; 20 = 119.1.', eq('about 119 bits')], check=round(20 * __import__('math').log2(62)))
K.calc('h', 'The CCMP pairwise transient key is KCK + KEK + TK, 16 bytes each. How many bits is it?', '384', '48 bytes.', ['16 &times; 3 = 48 bytes.', '&times; 8 = 384 bits.', eq('384 bits')], check=48 * 8)
K.calc('x', 'The expected number of packets until the first repeated IV is &radic;(&pi;N/2). For N = 2<sup>24</sup>, what is it? Round to a whole number.', '5134', '&radic;(&pi; &times; 2<sup>23</sup>).', ['&pi; &times; 8388608 = 26353589.', '&radic; &asymp; 5134.', eq('about 5134')], check=round((__import__('math').pi * 2 ** 24 / 2) ** 0.5))
K.calc('x', 'CCMP’s 48 bit packet number at 10<sup>6</sup> packets per second: how many years until it wraps? Round to a whole number.', '9', '2<sup>48</sup> / 10<sup>6</sup> / seconds per year.', ['2<sup>48</sup> = 2.81 &times; 10<sup>14</sup>.', '/ 10<sup>6</sup> / 31557600 = 8.9.', eq('about 9 years')], check=round(2 ** 48 / 1e6 / (365.25 * 86400)))

K.assign('wps_checksum', 'e', 'The WPS checksum digit',
         '<p>Write <code>wps_checksum(pin7)</code> for a 7 digit number. Walk from the rightmost digit: add 3 times that digit, then add the next digit once, and repeat. Return (10 &minus; total mod 10) mod 10.</p>',
         '''
def wps_checksum(pin7):
    # your code here
    pass
''', [('wps_checksum(1234567)', 0), ('wps_checksum(1111111)', 5), ('wps_checksum(5551234)', 3)],
         '''
def wps_checksum(pin7):
    accum = 0
    while pin7:
        accum += 3 * (pin7 % 10)
        pin7 //= 10
        accum += pin7 % 10
        pin7 //= 10
    return (10 - accum % 10) % 10
''', 'Use % 10 to take the last digit and //= 10 to drop it, alternating the weights 3 and 1.', '<p>Because this digit is computed, only 10<sup>7</sup> PINs are valid, and the split confirmation cuts the search to 11000.</p>')
K.assign('iv_repeat', 'm', 'Birthday probability for IVs',
         '<p>Write <code>iv_repeat(n, bits)</code> that returns the approximate chance that n random IVs of the given size contain a repeat: 1 &minus; e<sup>&minus;n&sup2;/(2N)</sup> with N = 2<sup>bits</sup>, rounded to 2 decimal places.</p>',
         '''
import math

def iv_repeat(n, bits):
    # your code here
    pass
''', [('iv_repeat(4823, 24)', 0.5), ('iv_repeat(1000, 24)', 0.03), ('iv_repeat(65536, 32)', 0.39)],
         '''
import math

def iv_repeat(n, bits):
    N = 2 ** bits
    return round(1 - math.exp(-n * n / (2 * N)), 2)
''', 'Compute N, then 1 - math.exp(-n * n / (2 * N)), and round.', '<p>For 32 bits, 65536 = &radic;N gives n&sup2;/2N = 1/2, so 1 &minus; e<sup>&minus;0.5</sup> &asymp; 0.39.</p>')
K.assign('find_passphrase', 'h', 'Recover a WPA2 pass phrase from a word list',
         '<p>Write <code>find_passphrase(words, ssid, target_hex)</code>. For each word compute PMK = PBKDF2-HMAC-SHA1(word, ssid, 4096 rounds, 32 bytes) with <code>hashlib.pbkdf2_hmac</code>, and return the first word whose PMK in hex equals <code>target_hex</code>. Return None if no word matches.</p>',
         '''
import hashlib

def find_passphrase(words, ssid, target_hex):
    # your code here
    pass
''', [('find_passphrase(["letmein", "password", "qwerty"], "IEEE", "f42c6fc52df0ebef9ebb4b90b38a5f902e83fe1b135a70e23aed762e9710a12e")', 'password'), ('find_passphrase(["ThisIsAPassword"], "ThisIsASSID", "0dc0d6eb90555ed6419756b9a15ec3e3209b63df707dd508d14581f8982721af")', 'ThisIsAPassword'), ('find_passphrase(["abc"], "IEEE", "00" * 32)', None)],
         '''
import hashlib

def find_passphrase(words, ssid, target_hex):
    for word in words:
        pmk = hashlib.pbkdf2_hmac("sha1", word.encode(), ssid.encode(), 4096, 32)
        if pmk.hex() == target_hex:
            return word
    return None
''', 'hashlib.pbkdf2_hmac("sha1", word.encode(), ssid.encode(), 4096, 32).hex() gives the PMK in hex.', '<p>Both targets are the test vectors from IEEE 802.11i. Real attacks check the handshake MIC instead of the PMK, but the expensive step, PBKDF2 per guess, is the same.</p>')

K.must('Wireless basics', 'Radio has no walls. Jobs: access control, frame protection, network authentication. WEP 1997, WPA 2003, WPA2 2004, WPA3 2018.')
K.must('WEP', '24 bit IV: 50% repeat at &radic;(2N ln 2) &asymp; 4823. c<sub>1</sub> &oplus; c<sub>2</sub> = p<sub>1</sub> &oplus; p<sub>2</sub>. CRC-32 linear. FMS 2001, PTW 2007. TJX breach.')
K.must('WPA2', 'CCMP (AES), 48 bit PN. PMK = PBKDF2-SHA1(pass, SSID, 4096). 4 way handshake: ANonce, SNonce, PTK, MIC. Offline guessing, PMKID 2018.')
K.must('Attacks', 'WPS halves 10<sup>4</sup> + 10<sup>3</sup> = 11000. KRACK 2017 key reinstallation. FragAttacks 2021. Evil twin, deauth (stopped by PMF).')
K.must('WPA3', 'SAE (Dragonfly PAKE): no offline guessing, forward secrecy. PMF required. Dragonblood 2019. OWE for open networks (RFC 8110).')
K.must('Enterprise and BT', '802.1X, RADIUS, EAP-TLS, check the server certificate. Bluetooth: BlueBorne 2017, KNOB 2019 (1 byte keys, 256), BIAS 2020.')

T = K.topic(
    slug='cy-wireless', topic='cy-wireless', step=(1, 'Defending the network', 'cy-s1', 'Network attacks and how to stop them, firewalls, intrusion detection and VPNs, and the security of wireless networks.', 'Intermediate'),
    title='Wireless security: from WEP to WPA3', short='Wireless', badge='1.3', minutes=75,
    lead='Why radio needs its own security and how each generation fared: WEP’s birthday paradox, keystream reuse and linear CRC, WPA2’s PBKDF2 and four way handshake with offline guessing costs worked out, WPS halves, KRACK, WPA3’s SAE, enterprise 802.1X and evil twins, OWE and Bluetooth flaws.',
    desc='wireless security, Wi-Fi security, WEP, RC4, IV reuse, birthday paradox, CRC-32 linearity, FMS attack, PTW attack, WPA, TKIP, WPA2, 802.11i, CCMP, PSK, PBKDF2, PMK, PTK, four way handshake, offline dictionary attack, PMKID, KRACK, FragAttacks, WPS PIN, WPA3, SAE, Dragonfly, Dragonblood, forward secrecy, protected management frames, 802.11w, 802.1X, EAP-TLS, PEAP, RADIUS, evil twin, rogue access point, OWE, Enhanced Open, Bluetooth, BlueBorne, KNOB',
    summary='WEP’s failures, WPA2 handshake and offline guessing, WPS, KRACK, WPA3 SAE, enterprise Wi-Fi, evil twins and Bluetooth.',
    keywords=['WEP', 'WPA2', 'WPA3', 'four way handshake', 'PBKDF2', 'KRACK', 'SAE', 'WPS', 'evil twin', '802.1X'],
    recap='<p>Wi-Fi security moved from a broken design to one that resists offline guessing. Use WPA3, long pass phrases, 802.1X with certificate checks, and keep firmware updated.</p>',
    added='2026-11-15')
