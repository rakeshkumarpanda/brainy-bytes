# Security Operations 1.3: digital forensics. Checked against RFC 3227 Guidelines for Evidence Collection and Archiving
# (2002), NIST SP 800-86 Guide to Integrating Forensic Techniques into Incident Response (2006), ISO/IEC 27037:2012, the
# Microsoft FAT and NTFS documentation ($STANDARD_INFORMATION and $FILE_NAME times, FILETIME), Gary Kessler's file
# signature table, the Volatility Foundation documentation, the Plaso (log2timeline) documentation, section 63 of the
# Bharatiya Sakshya Adhiniyam 2023 and the Supreme Court of India in Anvar P.V. v. P.K. Basheer (2014) and Arjun
# Panditrao Khotkar v. Kailash Kushanrao Gorantyal (2020), and public reports on the BTK case (2005).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, safe

chapter('cy-forensics')
K = Kit()

K.code('image_hash', r'''
# Proving a disk image never changed: hash it when it is made, and again every time it is used
import hashlib

# a pretend 4 KB disk image made of repeating text (a real one is a file of many gigabytes)
image = (b"Quarterly report draft. " * 200)[:4096]

def fingerprint(data):
    return hashlib.sha256(data).hexdigest()

at_seizure = fingerprint(image)
print("hash recorded at seizure:", at_seizure[:16], "...")

at_lab = fingerprint(image)
print("hash at the lab:         ", at_lab[:16], "...", "MATCH" if at_lab == at_seizure else "DIFFERENT")

# someone mounts the original without a write blocker and one byte changes
changed = bytearray(image)
changed[100] ^= 1                      # flip a single bit
after_mistake = fingerprint(bytes(changed))
print("hash after one bit flip: ", after_mistake[:16], "...", "MATCH" if after_mistake == at_seizure else "DIFFERENT")

same = sum(1 for a, b in zip(at_seizure, after_mistake) if a == b)
print(f"\nOnly 1 bit of 32768 changed, yet only {same} of 64 hex digits of the hash stayed the same.")
print("This is the avalanche effect, and it is why one hash can stand for a whole disk.")
''')

K.code('file_carve', r'''
# File carving: find files inside raw bytes by their magic numbers (start and end patterns)
SIGNATURES = {
    "jpeg": (bytes.fromhex("FFD8FF"), bytes.fromhex("FFD9")),
    "pdf": (b"%PDF", b"%%EOF"),
    "png": (bytes.fromhex("89504E470D0A1A0A"), b"IEND"),
}

raw = (bytes.fromhex("0013 7A00 41") + bytes.fromhex("FFD8FFE0104A46FFD9") + bytes.fromhex("0000 2E91 0005 0077")
       + b"%PDF-1\n%%EOF" + bytes.fromhex("003C 0000 1100") + bytes.fromhex("89504E470D0A1A0A"))
print(f"{len(raw)} raw bytes from unallocated space\n")

for kind, (head, foot) in SIGNATURES.items():
    start = raw.find(head)
    while start != -1:
        end = raw.find(foot, start + len(head))
        if end == -1:
            print(f"{kind:4}: header at offset {start}, no footer, partial file of {len(raw) - start} bytes")
        else:
            end += len(foot)                          # include the footer
            print(f"{kind:4}: header at offset {start}, footer ends at {end - 1}, carved {end - start} bytes")
        start = raw.find(head, start + 1)
''')

K.code('deleted_file', r'''
# Why deleted files can come back: a tiny FAT style file system.
# Deleting only marks the directory entry (first byte becomes 0xE5) and frees the clusters. The data stays.
CLUSTER = 8                      # bytes per cluster, tiny so we can print it
disk = bytearray(b"." * 64)      # 8 clusters of free space

directory = []                   # each entry: [name, first cluster, size]

def save(name, data, first):
    disk[first * CLUSTER: first * CLUSTER + len(data)] = data
    directory.append([name, first, len(data)])

def delete(name):
    for entry in directory:
        if entry[0] == name:
            entry[0] = "\xe5" + name[1:]           # FAT marks a deleted entry with 0xE5
    print(f"deleted {name}: the directory now shows {[e[0] for e in directory]!r}")

save("PLAN.TXT", b"Meet at gate 4 at 9pm", 1)
save("LIST.TXT", b"milk eggs", 5)
delete("PLAN.TXT")

print("\nThe disk bytes are untouched:")
print(disk.decode())

for name, first, size in directory:
    if name.startswith("\xe5"):
        data = disk[first * CLUSTER: first * CLUSTER + size]
        print(f"\nrecovered ?{name[1:]} from cluster {first}: {data.decode()!r}")
print("\nThe first letter of the name is lost, so tools show it as ? or _. On SSDs, TRIM often wipes the data soon after.")
''')

K.code('timeline', r'''
# A small super timeline: merge events from several sources, sort by time, and spot timestomping.
events = [
    ("2026-11-14 10:03:40", "web log", "GET /uploads/shell.php?cmd=whoami"),
    ("2026-11-14 09:58:11", "file system", "shell.php created in /var/www/uploads"),
    ("2026-11-14 10:31:50", "firewall", "2.1 GB sent to 203.0.113.80:443"),
    ("2026-11-14 09:58:10", "web log", "POST /upload.php from 198.51.100.23"),
    ("2026-11-14 10:20:15", "auth.log", "sudo by www-data FAILED"),
    ("2026-11-14 10:03:41", "EDR", "www-data started /bin/sh"),
]
for when, source, what in sorted(events):        # ISO dates sort correctly as text
    print(f"{when}  {source:11}  {what}")

# NTFS keeps two sets of times per file. Tools that fake dates usually change only $STANDARD_INFORMATION.
files = [
    # name, $STANDARD_INFORMATION created, $FILE_NAME created
    ("report.docx", "2026-11-02 09:15:22.4817", "2026-11-02 09:15:22.4817"),
    ("backup.php", "2019-03-01 00:00:00.0000", "2026-11-14 10:06:02.1934"),
]
print()
for name, si, fn in files:
    reasons = []
    if si < fn:
        reasons.append("$SI created is earlier than $FN created")
    if si.endswith(".0000"):
        reasons.append("fraction of a second is exactly zero")
    print(f"{name:12} {'SUSPICIOUS: ' + ' and '.join(reasons) if reasons else 'looks normal'}")
''')

K.code('hidden_process', r'''
# Memory forensics in miniature: list walking versus scanning.
# Windows keeps running processes in a linked list. Rootkits unlink themselves (DKOM) so the list skips them.
# Scanning all of memory for the process structure's signature still finds them, as Volatility's psscan does.
memory = {
    0x1000: {"tag": "Proc", "pid": 4, "name": "System", "next": 0x2000},
    0x2000: {"tag": "Proc", "pid": 612, "name": "lsass.exe", "next": 0x3000},
    0x3000: {"tag": "Proc", "pid": 1880, "name": "explorer.exe", "next": 0x5000},
    0x4000: {"tag": "Proc", "pid": 6666, "name": "svch0st.exe", "next": 0x5000},   # unlinked: nobody points here
    0x5000: {"tag": "Proc", "pid": 2210, "name": "chrome.exe", "next": None},
    0x6000: {"tag": "Data", "text": "random heap bytes"},
}

def walk_list(head):
    found, addr = [], head
    while addr is not None:
        proc = memory[addr]
        found.append((proc["pid"], proc["name"]))
        addr = proc["next"]
    return found

def scan_memory():
    return [(m["pid"], m["name"]) for addr, m in sorted(memory.items()) if m["tag"] == "Proc"]

listed = walk_list(0x1000)
scanned = scan_memory()
print("pslist (walk the list):", [n for _, n in listed])
print("psscan (scan memory):  ", [n for _, n in scanned])
hidden = set(scanned) - set(listed)
print("\nIn the scan but not in the list:", hidden)
print("A process named svch0st.exe (zero, not o) hiding from the list is a strong sign of a rootkit.")
''')

K.code('volatility_order', r'''
# Plan a collection in the order of volatility from RFC 3227: most fragile first
ORDER = {
    "registers and cache": 1,
    "routing table, ARP cache, process table, kernel statistics, memory": 2,
    "temporary file systems": 3,
    "disk": 4,
    "remote logging and monitoring data": 5,
    "physical configuration and network topology": 6,
    "archival media (backups)": 7,
}
found_on_scene = ["disk", "archival media (backups)", "routing table, ARP cache, process table, kernel statistics, memory",
                  "remote logging and monitoring data", "temporary file systems"]

plan = sorted(found_on_scene, key=lambda item: ORDER[item])
for step, item in enumerate(plan, start=1):
    print(f"{step}. collect {item}")
print("\nWrite down the time, the tool and its version, and the hash of everything you collect.")
''')

K.lesson('idea', 'What digital forensics is: evidence that holds up', f'''
<h3>Flour on the doormat</h3>
<p>A bakery opens at six, and the till is empty. The baker does not know who it was. But on the dark doormat by the back door there is flour, in the shape of half a shoe. So somebody was standing in the bakehouse and then walked out. On the window handle there is no flour. So he did not come in through the window. And the cat, which is never allowed into the shop, is sitting in the shop.</p>
<p>Nobody planned to leave these traces. They come into being by themselves because you cannot be anywhere without touching something. The French criminologist Edmond Locard taught exactly this at the beginning of the twentieth century: every contact leaves a trace. You take something with you, and you leave something behind.</p>
<p>Computers are bakehouses full of flour. Whoever logs in leaves a line. Whoever opens a file leaves a time. Whoever starts a program leaves its name in three different places. Finding these traces, securing them, understanding them and explaining them to others is called digital forensics.</p>
{wwh('<b>Digital forensics</b> is the careful collection and study of digital evidence so that the findings can be trusted and repeated by others.',
     'After an incident, people need facts: how the attacker got in, what they touched, what was taken, and who did it. Courts and regulators accept only evidence that was handled properly.',
     'Collect in the order of volatility, make exact copies through write blockers, prove them unchanged with hashes, analyse the copies with tested tools, build a timeline, and write a clear report.')}
<h3>A church in a Word file</h3>
<p>For about thirty years the police in Kansas had been looking for a man who had killed ten people. In 2005 he sent them a floppy disk. On it was a harmless Word document. But a document carries more with it than the text. In its hidden details were the name of a church and the first name Dennis. The church had a website, and on it a Dennis Rader was named as the head of the parish council. A few days later he was arrested.</p>
<p>He had typed his message carefully. He had not known that the file writes along as well. Such details about a file, who, when, with which program, are called metadata.</p>
<p>Most cases are far quieter. Somebody leaves the company, and a week later the competitor has the price list. An invoice has been changed. After a ransomware attack the insurer wants to know which data really went out. The question is always the same: what happened, and how can we show it to somebody who does not believe us?</p>
<h3>Four steps</h3>
{steps('The forensic process (NIST SP 800-86)', [
    'Collection: identify the sources of evidence and collect them without changing them, most fragile first.',
    'Examination: process the data, for example recover deleted files and pull out logs and time stamps.',
    'Analysis: connect the findings into a story that answers the questions asked.',
    'Reporting: write what was done, what was found and how sure we are, so a non expert can follow it.'])}
<p>The last half sentence in step 4 is the hardest. &ldquo;So a non expert can follow it.&rdquo; A judge does not know what a hash is. Whoever cannot explain it to him has found nothing.</p>
<p>One rule stands above all four: do not change the original. If the baker&rsquo;s wife sweeps up before anybody has looked, there was no shoe. On a computer you sweep up simply by switching it on.</p>
{safe('Only examine devices and data you own or have written permission to examine. The programs here use small made up byte strings. For practice images, use the free test images published by NIST’s Computer Forensic Reference Data Sets.')}
{src('RFC 3227 Guidelines for Evidence Collection and Archiving (Brezinski and Killalea, 2002), NIST SP 800-86 (2006), ISO/IEC 27037:2012, Volatility Foundation documentation, Plaso documentation, Microsoft FAT and NTFS specifications, Bharatiya Sakshya Adhiniyam 2023 section 63, Supreme Court of India judgments in Anvar P.V. v. P.K. Basheer (2014) and Arjun Panditrao Khotkar (2020), FBI and press reports on the BTK case (2005).')}
''', kw=['digital forensics', 'Locard exchange principle', 'evidence', 'BTK case', 'metadata', 'NIST SP 800-86', 'ISO 27037', 'RFC 3227', 'repeatability'])

K.lesson('collect', 'Collecting evidence: order of volatility, write blockers and hashes', f'''
<h3>The snowman and the stone</h3>
<p>In front of the house there are a snowman, a bucket with fish and a stone. You want to photograph all three, and the sun is coming out. You begin with the snowman. Nobody has to have studied for that.</p>
<p>Traces on a computer melt at different speeds too. What is in the registers of the processor is gone in a billionth of a second. The working memory lives as long as there is power. A temporary file is there until the next cleaning. The hard disk can last for years. A backup in the safe lasts even longer. In 2002 an internet document, RFC 3227, wrote down the order: the most fragile first. This is called the order of volatility.</p>
{viz('cyvolatility')}
<p>Play the careful one. While the machine is still running, he starts a program that writes the whole working memory to an external disk. That catches the registers along with it, the running programs, the open connections, and possibly the key of an encrypted hard disk. Then come the temporary files, then the hard disk, then the logs in the SIEM, and right at the end the backups. They can wait. They are the stone.</p>
<p>Then choose the one who first pulls the power plug. It is a single movement of the hand, and the snowman is a puddle.</p>
{run('volatility_order')}
<p>The program prints the same list as a plan with five points and adds a sentence that people like to forget: write down the time, the tool with its version, and the hash of everything you collect.</p>
<h3>A photo of every page, not a summary</h3>
<p>For a hard disk you do not copy the files. You copy every bit, including the empty places, because the deleted things are in the empty places. The result is one big file, the image.</p>
<p>While doing this the original must not change. That is harder than it sounds. If you connect a disk to an ordinary computer, this computer writes something onto it unasked: when it was last connected, a small folder for previews. That is why there is a small box between the two, a write blocker. It lets reading through and holds back every write command, like a museum pane through which you can see but not touch.</p>
{fxs(fx('Imaging time', 't = size / speed', '500 GB at 200 MB per second: 2500 seconds &asymp; 41.7 minutes. Verifying reads it again, so double it.', key=True),
     fx('Chance of a random SHA-256 match', 'P &asymp; n<sup>2</sup> / 2<sup>257</sup> for n items', 'Even for 2<sup>32</sup> files, P &asymp; 2<sup>&minus;193</sup>. A matching hash means the same data.', key=True))}
<p>500 gigabytes at 200 megabytes per second take 2,500 seconds, a good 40 minutes. Then you read everything a second time to check, so plan an hour and a half for one laptop. For the ten laptops of an accounts department, somebody will be sitting there until the next day.</p>
<h3>How do you prove that nothing was changed?</h3>
<p>You calculate a hash from the whole image, a fingerprint of 64 characters. Whoever puts in the same data gets the same characters. This number goes onto the form with the date and the signature. If anybody ever has doubts, they calculate again.</p>
{run('image_hash')}
<p>At the seizure <code>cffff6eba3595266</code>, in the laboratory <code>cffff6eba3595266</code>, <code>MATCH</code>. Then the program flips a single bit, one of 32,768. Now it says <code>e292f98f58e909c1</code>, <code>DIFFERENT</code>. Of the 64 characters only 4 are still the same in the same place, and that by pure chance: with 16 possible characters you would expect 64 / 16 = 4 hits by guessing alone. So the new fingerprint has nothing in common with the old one. You do not see that a little has been changed. You see that something has been changed.</p>
{note('Photograph the scene and the screen before touching anything, and note what is running. If the disk is encrypted and the machine is unlocked, capture memory and a logical copy of the files before it locks.', 'warn')}
''', kw=['order of volatility', 'RFC 3227', 'memory capture', 'WinPmem', 'LiME', 'pull the plug', 'write blocker', 'disk image', 'bit for bit copy', 'SHA-256', 'MD5', 'hash verification'])

K.lesson('disk', 'Disk forensics: deleted files, slack space and carving', f'''
<h3>The label comes off, the jam stays</h3>
<p>In a cellar there are jars of jam, and on the wall hangs a list: shelf 1 cherry, shelf 2 plum. The cherry jam is to go. The lazy way: you cross out &ldquo;cherry&rdquo; on the list and write &ldquo;shelf 1 is free&rdquo;. The jar is still there. It stays there until somebody needs the space and puts something else in its place.</p>
<p>Computers are lazy in the same way, and with good reason. Overwriting a large film would take a minute. Crossing out one line in the list takes no time at all.</p>
{run('deleted_file')}
<p>The program has built a tiny disk with 64 places. <code>PLAN.TXT</code> is deleted. In the list there is now <code>åLAN.TXT</code>. The old FAT file system replaces the first letter with a special byte, which means &ldquo;free&rdquo;. And below it you see the disk itself: <code>Meet at gate 4 at 9pm</code> is there, letter for letter. The program reads it back. Only the first letter of the name is lost, so it says <code>?LAN.TXT</code>.</p>
<p>On modern SSDs this often no longer works. The operating system tells the drive with a command called TRIM which places are free, and the drive really clears them, in the background, often within minutes. There the jar is taken away after all.</p>
<h3>The rest at the end of the box</h3>
<p>Shelves have fixed compartments. If a compartment is 4,096 bytes and a file has 10,000, it needs three of them, and in the last one there is space left over. In this rest there may still be something of what stood there before. It is called slack space.</p>
{fxs(fx('Slack space', 'slack = clusters &times; cluster size &minus; file size', '10000 bytes in 4096 byte clusters: 3 &times; 4096 &minus; 10000 = 2288 bytes.', key=True),
     fx('False header hits', 'expected = positions / 2<sup>8k</sup> for a k byte magic number', 'A 4 byte pattern in 1 TB of random data appears about 233 times by chance, so carvers also check structure.', key=True))}
<p>3 × 4,096 is 12,288, minus 10,000 leaves 2,288 bytes. That is about a page of text. Enough for half a letter.</p>
<h3>Finding things without a list</h3>
<p>Sometimes the list itself is gone, because the disk was formatted. Then you go along the shelves with a torch and look at the jars themselves. A jar of cherries looks like a jar of cherries, even without a label.</p>
<p>Files have such an appearance too. Almost every type begins with the same bytes. A JPEG photo begins with <code>FF D8 FF</code>, a PDF with <code>%PDF</code>. These are called magic numbers.</p>
{table(['File type', 'Header (hex)', 'Footer', 'Note'], [
    ['JPEG', 'FF D8 FF', 'FF D9', 'Photos from almost every camera and phone'],
    ['PNG', '89 50 4E 47 0D 0A 1A 0A', 'IEND chunk', 'Screenshots and web images'],
    ['PDF', '25 50 44 46 (%PDF)', '%%EOF', 'May have several %%EOF after edits'],
    ['ZIP, DOCX, XLSX', '50 4B 03 04 (PK)', 'End of central directory', 'Office files are ZIP files inside'],
    ['Windows program', '4D 5A (MZ)', 'None fixed', 'Executables and DLLs']])}
{viz('cycarve')}
<p>You see 48 bytes without names and without folders. At place 5 the program recognises the beginning of a photo and reads on until its end. 9 bytes, one photo. At place 22 a PDF begins, 12 bytes, whole. At place 40 a PNG image begins, but the end is missing. A new file was written over it. The program saves what is there and marks it as a piece. This is called carving.</p>
{run('file_carve')}
<p>The output says the same in three rows, the last with <code>no footer, partial file of 8 bytes</code>.</p>
<p>The second card above explains why carvers do not trust the first bytes alone. A pattern of four bytes appears by pure chance about 233 times on a one terabyte disk full of random data. Whoever believes every match has 233 &ldquo;photos&rdquo; that are not photos.</p>
''', kw=['deleted file recovery', 'FAT', '0xE5', 'cluster', 'slack space', 'unallocated space', 'file carving', 'magic number', 'file signature', 'PhotoRec', 'Foremost', 'Scalpel', 'TRIM', 'SSD', 'full disk encryption'])

K.lesson('time', 'Time stamps and timelines', f'''
<h3>The clock that is five minutes slow</h3>
<p>Three people tell of the same evening. The neighbour heard the door at five to ten. The taxi driver was there at ten on the dot. The camera at the petrol station shows a man at 9:52. If you just put the three times in a row, it makes no sense. Then somebody finds out that the clock in the petrol station is five minutes slow, and all at once there is a story.</p>
<p>Every trace on a computer comes with a time. The whole art is in putting them in one row without being taken in by the clocks.</p>
<h3>What times there are</h3>
<p>A file has several: when its contents were last modified, when it was last opened, when it was created. Together they are often called MAC times. Some count from different starting points. Unix systems count seconds since 1 January 1970. Windows counts steps of 100 nanoseconds since 1 January 1601.</p>
{fxs(fx('Windows FILETIME to Unix time', 'unix = FILETIME / 10<sup>7</sup> &minus; 11644473600', '132539328000000000 / 10<sup>7</sup> &minus; 11644473600 = 1609459200, which is 1 January 2021 00:00 UTC.', key=True),
     fx('Indian time to UTC', 'UTC = IST &minus; 5 h 30 min', '10:00 IST is 04:30 UTC.', key=True))}
<p>The first card is a conversion: divide by ten million, and you have seconds. Subtract 11,644,473,600, and you have shifted the start by 369 years. The second looks childishly simple, 10:00 in India is 04:30 in UTC. But it is the mistake that happens most often. One system writes local time, one writes UTC, nobody says so, and suddenly the thief has left five and a half hours before he came.</p>
<h3>One evening from five logs</h3>
{viz('cytimeline')}
<p>Put the events in one after another. 09:58:10, somebody uploads a &ldquo;profile photo&rdquo;. One second later there is a <code>shell.php</code> in the folder for photos. A photo that is a program. At 10:03:40 somebody calls it up with a command. At 10:03:41 the web server&rsquo;s user starts a command line, which it never does otherwise. At 10:06 a second file appears. At 10:20:15 an attempt to become administrator fails. At 10:31:50 2.1 gigabytes leave the house.</p>
{run('timeline')}
<p>The program had received the events in a muddle from the web log, the file system, the EDR, the login log and the firewall, and sorted them. None of the five had the story. The web log knows nothing of the 2.1 gigabytes, and the firewall knows nothing of the photo.</p>
<h3>The file that claims to be old</h3>
<p>Below there is a short check of two files. <code>backup.php</code> says it was created on 1 March 2019. It lies among a lot of files from 2019 and does not stand out. Setting a false date like this is called timestomping.</p>
<p>But NTFS, the file system of Windows, keeps the time twice. One can be set by any program. The second is written by the system itself, and it says 14 November 2026, 10:06. In addition the false time has exactly zero fractions of a second. A real file is created at some crooked moment, <code>22.4817</code>. Only a human picks midnight on the dot.</p>
<p>It is like a forged letter from the year 1920 with a postcode that was introduced in 1941. The lie is not discovered because somebody looks into the past. It is discovered because two things that ought to belong together do not fit together.</p>
{note('Clocks drift and can be set wrong on purpose. Compare each device’s clock with a trusted time when you collect it, and record the difference so you can correct its time stamps.')}
''', kw=['time stamps', 'MAC times', 'NTFS', '$STANDARD_INFORMATION', '$FILE_NAME', 'timestomping', 'FILETIME', 'Unix time', 'UTC', 'IST', 'super timeline', 'Plaso', 'log2timeline'])

K.lesson('memory', 'Memory and artefact forensics', f'''
<h3>The guest who is not on the list</h3>
<p>In a hotel there is a guest list. Whoever wants to know who is in the house reads the list. One guest has bribed the porter. His name has been cut out, and the names above and below have been moved together so neatly that you see no gap. According to the list he does not exist.</p>
<p>The chambermaid does not know the list. She goes from room to room and knocks. In room 412 somebody says &ldquo;come in&rdquo;.</p>
<p>Malware can do exactly that. Windows keeps its running programs in a chain, each one points to the next. A rootkit takes itself out of the chain: the one before it now points to the one after it. The Task Manager follows the chain and does not see it. But the program has to be somewhere in the memory, otherwise it could not run.</p>
{run('hidden_process')}
<p>The first line follows the chain and finds four programs. The second goes through the whole memory from room to room and finds five. In the second there is a <code>svch0st.exe</code> with the number 6666. Look closely at the name. There is a zero where an o should be. The real Windows program is called <code>svchost.exe</code>. It is hiding, and it is wearing a false moustache.</p>
{deep('Why scanning beats walking', '<p>Walking a list trusts every pointer in it, so one changed pointer hides an entry. Scanning trusts nothing: it checks every position for the expected pattern, such as the tag and the shape of a process structure. Scanning also finds processes that have exited but whose memory has not yet been reused. The cost is speed and some false hits, so examiners compare both views and look at the differences.</p>')}
<p>The free tool for this is called Volatility. It reads a copy of the working memory and can list programs, connections, typed commands and sometimes keys. This is becoming more and more important, because a good part of today&rsquo;s malware never writes a file to the disk at all. Whoever only copies the disk in such a case is searching an empty room thoroughly.</p>
<h3>The small habits of an operating system</h3>
<p>An operating system wants to be quick and convenient, and for this it remembers a great deal. Which program was started how often, so that it opens faster next time. Which folder was open last, so that the window is in the same place. None of this was made for investigators. But it is flour.</p>
{table(['Artefact', 'System', 'What it shows'], [
    ['Prefetch files', 'Windows', 'Programs run, how many times, last run times'],
    ['Registry Run keys, services', 'Windows', 'Programs set to start automatically (persistence)'],
    ['Event logs 4624, 4688, 7045', 'Windows', 'Logons, new processes, new services'],
    ['bash_history, auth.log, cron', 'Linux', 'Commands typed, logins and sudo, scheduled jobs'],
    ['Browser history and downloads', 'Any', 'Sites visited, files downloaded'],
    ['Cloud audit logs', 'AWS, Azure, Google Cloud', 'Who changed what, from where']])}
<p>An example with the first row. Somebody says: &ldquo;I have never used that program.&rdquo; In the Prefetch folder it says: started 14 times, last time on Tuesday at 23:12. That does not prove who sat at the keyboard. It does prove that the sentence is not true for this computer.</p>
''', kw=['memory forensics', 'RAM', 'fileless malware', 'Volatility', 'pslist', 'psscan', 'DKOM', 'rootkit', 'Prefetch', 'registry Run keys', 'Amcache', 'ShimCache', 'bash_history', 'cloud forensics'])

K.lesson('custody', 'Chain of custody, reports and the law', f'''
<h3>The jar with the pickled herring</h3>
<p>At a village festival there is a prize for the best pickled herring. The jars are handed in on Friday and judged on Sunday. In between they are in the cellar of the parish hall. On Sunday Mrs. Olsen says that somebody has put sugar in her jar. Can you rule that out? If nobody knows who had the key on Saturday, you cannot. Perhaps nothing happened at all. But the prize is worth nothing.</p>
<p>Next year there is a sheet on the cellar door. Name, time, reason, signature. And on every lid is a strip of paper with a signature across the edge.</p>
<p>This is a chain of custody. For every moment between finding and the court somebody has to be able to say who had it.</p>
{viz('cycustody')}
<p>Follow the laptop, item 44. Officer Priya seizes it on 14 November at 10:15, makes an image and writes down the hash. A courier brings it in a sealed bag, at 13:00, with the number of the seal on the form. In the laboratory Ravi checks the seal at 16:40, calculates the hash again, and it matches. He works on a copy, the original goes into the safe. In court the number matches once more.</p>
<p>Then choose the other case. The analyst opens the original without a write blocker. He has no bad intentions, he only wants to have a quick look. The operating system writes a few bytes, the hash is a different one, and from this moment on nobody can say any more what he changed and what was there before.</p>
{table(['Rule', 'Why it matters'], [
    ['Never work on the original', 'Any change gives the other side a reason to doubt everything'],
    ['Hash at collection and at every use', 'Proves the copy is exactly the original'],
    ['Record every hand over', 'No gaps in who held the evidence'],
    ['Use tested tools and note versions', 'Another expert can repeat the work'],
    ['Separate facts from opinions in the report', 'The reader knows what is proven and what is judged']])}
<h3>What the law wants to see</h3>
<p>Every country has rules on when a file counts as evidence. In India an electronic record needs a certificate that says how it came about and that the device was working properly. The Supreme Court confirmed this in 2014 in the case of Anvar and in 2020 in the case of Arjun Panditrao Khotkar. Since 1 July 2024 this is in section 63 of the new evidence act, the Bharatiya Sakshya Adhiniyam. Before that it was section 65B.</p>
<h3>The report</h3>
<p>At the end there is no program but a text. A good one keeps two things apart. &ldquo;At 22:10 a USB stick was connected, and at 22:14 a file with the name prices.xlsx was opened from drive E.&rdquo; That is a fact, another expert can check it. &ldquo;It is likely that the file was copied onto the stick.&rdquo; That is a conclusion, and it is allowed as long as it says that it is one, and why.</p>
<p>And it says what was not found. Whoever only writes down what fits his suspicion is no longer an examiner but a party to the case.</p>
''', kw=['chain of custody', 'evidence form', 'hash verification', 'section 65B', 'Bharatiya Sakshya Adhiniyam', 'section 63', 'Anvar v Basheer', 'expert report', 'admissibility'])

K.lesson('versus', 'Kinds of forensics compared', f'''
<h3>Where do you look first?</h3>
<p>If somebody has been in the garden, you look for footprints in the flower bed. For the length of the visit you look at the melted snow. For the question of who it was you ask the neighbour with the dog. Every trace answers only its own question.</p>
{versus('Where the evidence lives', ['', 'Disk', 'Memory', 'Network', 'Mobile', 'Cloud'], [
    ['Best for', 'Files, deleted data, history', 'Running and fileless malware, keys', 'What crossed the wire, data theft', 'Messages, location, apps', 'Changes to accounts and services'],
    ['Main tools', 'FTK Imager, Autopsy, Sleuth Kit', 'Volatility, WinPmem, LiME', 'Wireshark, Zeek, full packet capture', 'Cellebrite, adb backups', 'CloudTrail, Azure and Google audit logs'],
    ['Lasts', 'Until overwritten', 'Until power off', 'Only if captured at the time', 'Varies, often encrypted', 'As long as logs are kept'],
    ['Hard part', 'Encryption, SSD TRIM', 'Must capture live', 'Encryption (TLS), volume', 'Locked devices, encryption', 'No access to provider hardware']],
    'Capture memory first on a live machine, image the disk, pull the logs from the SIEM and the cloud, and join it all on one timeline.')}
<p>Read the row &ldquo;Lasts&rdquo; first, because it decides what you do in the first hour. Memory: until the power goes. Network: only if somebody was recording at the time, afterwards it is too late for ever. Cloud: as long as the logs are kept, and in some services that is 90 days unless you have set something else. So with a cloud account it is the first thing you check: what was switched on, and for how long.</p>
<p>Then the last row. On a disk it is the encryption, on a phone the lock, in the cloud the fact that nobody will hand you the provider&rsquo;s hard disk. There you only get what the provider writes down for you.</p>
<p>A real case almost always needs two or three columns. The memory of the laptop shows the program, the network log shows where it sent things, and the cloud log shows what somebody did afterwards with the stolen password.</p>
''', kw=['comparison', 'disk forensics', 'memory forensics', 'network forensics', 'mobile forensics', 'cloud forensics', 'Autopsy', 'Sleuth Kit', 'FTK Imager', 'Zeek'])

K.lesson('levels', 'From beginner to expert', f'''
<p>An experienced mushroom picker sees more in a wood than a walker. It is not that he has better eyes. He knows where to look, and above all he knows what does not belong there.</p>
{ladder(
    '<p>Every action on a computer leaves a small trace. Detectives collect those traces carefully, never change them, and write down who looked after them.</p>',
    '<p>Order of volatility, write blockers, SHA-256 verification, FAT deletion and slack space, carving by magic numbers, MAC times and timestomping, FILETIME, memory lists versus scans, chain of custody.</p>',
    '<p>Live response and memory capture, Autopsy and Volatility analysis, super timelines with Plaso, mobile and cloud acquisition, expert reports and courtroom testimony under section 63 of the Bharatiya Sakshya Adhiniyam.</p>',
    '<p>New artefacts in each OS release, anti forensics and its detection, forensics of encrypted and TRIM enabled storage, memory analysis of virtual machines and containers, and the statistics of evidence strength.</p>')}
{grow('Explain why evidence must be handled carefully and never changed.',
      'Hash, carve and build timelines from raw data.',
      'Run a full investigation and defend the report.')}
<p>To practise you need nobody&rsquo;s computer. The American standards body NIST publishes finished practice images, with a story and with questions. The free program Autopsy opens them. Take one evening, and at the end write half a page for somebody who does not know what a hash is. The half page is harder than the evening.</p>
''', kw=['beginner', 'expert', 'anti forensics', 'expert witness'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the photo archive in Luang Prabang</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Luang Prabang in Laos, a small foundation collects old photographs of the town. Somphone, who runs it, comes in on a Monday, and the folder with the scans of the river festivals is empty. 1,100 pictures, three years of work. On Friday they were there. On Saturday a volunteer had been in the house, Kham, eighteen years old. Two people have already said his name.</p>
<p>Somphone wants to look for the pictures on the computer straight away. His niece Vieng, who works with computers in Vientiane, says on the telephone: &ldquo;Is it on? Then please do not touch anything. Do not save anything. Pull out the network cable and sit down next to it.&rdquo;</p>
<p>She comes in the evening. First she takes a photo of the screen. Then she compares the clock with her phone: the computer is 4 minutes fast. She writes that down. She lets a program copy the memory, switches the machine off and takes out the disk. It is an old one with turning platters, no SSD. &ldquo;That is lucky,&rdquo; she says. With a small box in between she makes an image. That takes two hours. The disk goes into an envelope, Somphone signs across the flap, and she does too.</p>
<p>She works only on the copy. The list of files says that the folder was emptied on Saturday at 14:37. By the user of the front desk, on which everyone works. Somphone looks at the floor. Kham was there at 14:37.</p>
<p>&ldquo;Wait,&rdquo; says Vieng. 14:37, minus 4 minutes. In the list of started programs, something begins at 14:31: a program for tidying up, with a cheerful name. It had been installed on Thursday. It was set to delete &ldquo;duplicate files&rdquo; by itself every Saturday. The scans of the festivals had been numbered in the same way in two folders, and it had thought one lot was superfluous. And then it had thought the same of the other one.</p>
<p>On Thursday, Kham was not in the house. On Thursday somebody else had been at the front desk because the computer was so slow. It was Somphone himself.</p>
<p>For a while nobody says anything.</p>
<p>Then Vieng starts a program that goes through the empty places and looks for the beginnings of photos. It runs all night. In the morning there are 1,046 pictures. 54 are missing or have only an upper half. The names are gone, all of them are now called f00001 and so on. Kham comes at ten and offers to give them their names again. He knows most of the boats.</p>
<p>Somphone tells everybody in the house what had happened, in one sentence, with his own name in it. In the report that Vieng writes for the foundation there is a line at the end: not found, any sign that a person deleted the pictures on purpose.</p>
<h3>A wrong belief: &ldquo;What is deleted is gone&rdquo;</h3>
<p>People believe it in both directions, and both are expensive. One sells his old laptop, has &ldquo;deleted everything&rdquo;, and the buyer finds his tax return. The other loses the wedding photos from the camera card, thinks it is all over, and goes on taking pictures. With every new picture he puts another jar on the shelf.</p>
<p>The truth lies in the middle. Deleted usually means: free to be overwritten. On a camera card or an old disk that can be a long time. On an SSD often only minutes. So if you want to give something away, encrypt it beforehand or have it properly erased. And if you want something back, stop at once and write nothing more.</p>
<h3>What you should take with you</h3>
<ul><li>Every contact leaves a trace, in both directions.</li><li>The snowman first: memory, then disk, then logs, then backups.</li><li>Work on the copy. The hash proves that it is one.</li><li>One time alone can lie. Two that do not fit together tell the truth.</li><li>Whoever only reads the list does not find the one who has cut himself out of it.</li><li>An unbroken row of signatures is worth as much as the find.</li><li>Also write down what you did not find.</li></ul>
<p>Something for today: take a photo with your phone and look at its details. Time, place, camera, sometimes to within a few metres. Then ask yourself which pictures with these details you have sent to whom. That is the church in the Word file.</p>
{recap([
    '<b>Forensics</b>: collect, examine, analyse, report (NIST SP 800-86). Locard: every contact leaves a trace. BTK caught by document metadata in 2005.',
    '<b>Collection</b>: RFC 3227 order of volatility, capture memory before the disk, write blockers, bit for bit images, SHA-256 at every step.',
    '<b>Disk</b>: deleting only marks space free (FAT 0xE5). Slack = clusters &times; size &minus; file size. Carving by magic numbers (FF D8 FF, %PDF, PK). TRIM and encryption make it harder.',
    '<b>Time</b>: MAC times, NTFS $SI versus $FN shows timestomping, FILETIME / 10<sup>7</sup> &minus; 11644473600 = Unix time, always UTC. Plaso super timelines.',
    '<b>Memory</b>: fileless malware lives only in RAM. Volatility pslist walks the list, psscan scans memory and finds DKOM hidden processes. Windows and Linux artefacts.',
    '<b>Custody and law</b>: unbroken signed record with hash checks. India: certificate under section 63 of the Bharatiya Sakshya Adhiniyam 2023 (formerly 65B). Clear, repeatable reports.'],
    'Security Operations 2.1: threat intelligence, learning about attackers before they arrive.')}
{files('Three tasks: order evidence by volatility, find magic numbers in raw bytes, and carve JPEG files.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a write blocker do?', ['Speeds up copying', 'Lets a computer read a disk but never write to it', 'Encrypts the disk', 'Deletes old files'], 1, 'Read only.', 'Even plugging a disk in normally can change bytes.')
K.quiz('e', 'When you delete a file on a FAT disk, what usually happens to its data?', ['It is erased at once', 'It stays on disk until something overwrites it', 'It moves to the cloud', 'It is encrypted'], 1, 'Marked free.', 'Only the directory entry is marked with 0xE5.')
K.quiz('e', 'Why is a disk image hashed with SHA-256?', ['To compress it', 'To prove later that the copy has not changed by a single bit', 'To hide it', 'To make it smaller'], 1, 'Fingerprint.', 'Any change gives a completely different hash.')
K.quiz('e', 'Which should be collected first from a running computer?', ['Backups', 'The disk', 'Memory', 'Printed documents'], 2, 'Most fragile first.', 'RAM is lost when power goes.')
K.quiz('m', 'What does file carving rely on?', ['File names', 'Magic numbers at the start and end of each file type', 'The recycle bin', 'Passwords'], 1, 'Signatures.', 'FF D8 FF starts a JPEG, for example.')
K.quiz('m', 'A file’s $STANDARD_INFORMATION created time is 2019 but its $FILE_NAME created time is today. What does that suggest?', ['A normal copy', 'Timestomping: someone faked the date', 'A broken disk', 'Daylight saving'], 1, 'Two clocks disagree.', '$SI is easy to change, $FN is not.')
K.quiz('m', 'Why can Volatility’s psscan find a process that pslist misses?', ['It is faster', 'It scans all memory for process structures instead of trusting the linked list', 'It reads the disk', 'It asks the user'], 1, 'Scan, do not walk.', 'Rootkits unlink themselves from the list (DKOM).')
K.quiz('m', 'Why does SSD TRIM make deleted file recovery harder?', ['It encrypts data', 'The drive learns which blocks are free and often wipes them soon after', 'It renames files', 'It slows the disk'], 1, 'Background wiping.', 'On hard disks, freed data can sit for years.')
K.quiz('m', 'In India, what law now governs electronic evidence certificates (formerly section 65B)?', ['IT Act section 43', 'Section 63 of the Bharatiya Sakshya Adhiniyam 2023', 'GDPR', 'Copyright Act'], 1, 'New evidence law.', 'In force from 1 July 2024.')
K.quiz('h', 'A 10000 byte file uses 4096 byte clusters. How much slack space is in its last cluster?', ['96 bytes', '2288 bytes', '4096 bytes', '0 bytes'], 1, '3 clusters.', '3 &times; 4096 &minus; 10000 = 2288.')
K.quiz('h', 'What is a strong reason not to pull the plug on a live, unlocked, encrypted laptop?', ['It may break', 'The disk key in memory is lost and the disk becomes unreadable', 'It voids warranty', 'It changes the hash of backups'], 1, 'Keys in RAM.', 'Capture memory and a logical copy first.')
K.quiz('h', 'Why do modern labs prefer SHA-256 to MD5 for evidence hashes?', ['MD5 is slower', 'MD5 collisions can be made on purpose, so two different files could share a hash', 'SHA-256 is shorter', 'Courts ban MD5'], 1, 'Collisions.', 'SHA-256 has no known practical collision.')
K.quiz('h', 'What does FILETIME 116444736000000000 convert to in Unix time?', ['1970', '0', '1601', '116444736'], 1, 'The offset itself.', '116444736000000000 / 10<sup>7</sup> = 11644473600, minus 11644473600 = 0, which is 1 January 1970.')
K.quiz('x', 'In the style of a CMU forensics exam: a carver searches 1 TB of random bytes for a 4 byte header. About how many false hits?', ['0', 'About 233', 'About 1 million', 'Exactly 1'], 1, '10<sup>12</sup> / 2<sup>32</sup>.', 'That is why carvers validate structure after the header.')
K.quiz('x', 'In the style of an IIT Kanpur forensics question: the generic work to find any collision in an n bit hash is about', ['2<sup>n</sup>', '2<sup>n/2</sup>', 'n<sup>2</sup>', '2n'], 1, 'Birthday bound.', 'For MD5 (128 bits) that is 2<sup>64</sup>, and real attacks are far cheaper than that.')

K.calc('e', 'Image a 500 GB disk at 200 MB per second. Minutes needed? Round to 2 decimals.', '41.67', 'Size over speed.', ['500 GB = 500000 MB.', '500000 / 200 = 2500 seconds.', eq('2500 / 60 &asymp; 41.67 minutes')], check=round(500000 / 200 / 60, 2))
K.calc('e', 'How many hex characters are in a SHA-256 hash?', '64', '4 bits per hex digit.', ['SHA-256 gives 256 bits.', 'Each hex digit holds 4 bits.', eq('256 / 4 = 64')], check=64)
K.calc('e', 'FAT marks deleted entries with byte 0xE5. What is that in decimal?', '229', '14 &times; 16 + 5.', ['E = 14.', '14 &times; 16 = 224.', eq('224 + 5 = 229')], check=229)
K.calc('m', 'A JPEG header starts at offset 5 and its footer ends at offset 13. How many bytes is the carved file?', '9', 'Inclusive count.', ['End minus start = 8.', 'Both ends are included.', eq('13 &minus; 5 + 1 = 9 bytes')], check=9)
K.calc('m', 'A 10000 byte file on 4096 byte clusters. Slack space in bytes?', '2288', 'Round up the clusters.', ['10000 / 4096 = 2.44, so 3 clusters.', '3 &times; 4096 = 12288.', eq('12288 &minus; 10000 = 2288')], check=2288)
K.calc('m', 'Convert FILETIME 132539328000000000 to Unix seconds.', '1609459200', 'Divide, then subtract.', ['132539328000000000 / 10<sup>7</sup> = 13253932800.', 'Subtract 11644473600.', eq('1609459200 (1 January 2021 UTC)')], check=1609459200)
K.calc('m', 'An event happened at 10:00 IST. What is the UTC time, as decimal hours?', '4.5', 'Subtract 5.5.', ['IST = UTC + 5:30.', '10:00 &minus; 5:30 = 04:30.', eq('4.5')], check=4.5)
K.calc('m', 'pslist shows 41 processes. psscan shows 43, one of which exited normally. How many are hidden?', '1', 'Compare views.', ['43 &minus; 41 = 2 extra in the scan.', 'One of them simply exited.', eq('1 hidden process')], check=1)
K.calc('h', 'Image and then verify a 2 TB disk at 250 MB per second (two full reads). Hours? Round to 2 decimals.', '4.44', 'Two passes.', ['2 TB = 2000000 MB, one read = 8000 seconds.', 'Two reads = 16000 seconds.', eq('16000 / 3600 &asymp; 4.44 hours')], check=round(2 * 2e6 / 250 / 3600, 2))
K.calc('h', 'Expected chance matches of a 4 byte header in 10<sup>12</sup> random byte positions? Round to 2 decimals.', '232.83', 'positions / 2<sup>32</sup>.', ['A given 4 bytes match with p = 2<sup>&minus;32</sup>.', '10<sup>12</sup> &times; 2<sup>&minus;32</sup>.', eq('&asymp; 232.83')], check=round(1e12 / 2 ** 32, 2))
K.calc('h', 'Birthday bound: with n = 2<sup>32</sup> files and a 256 bit hash, P &asymp; n<sup>2</sup> / 2<sup>257</sup>. What is log<sub>2</sub> P?', '-193', 'Add and subtract exponents.', ['n<sup>2</sup> = 2<sup>64</sup>.', '2<sup>64</sup> / 2<sup>257</sup> = 2<sup>64 &minus; 257</sup>.', eq('log<sub>2</sub> P = &minus;193')], check=-193)
K.calc('h', 'A disk has 8 clusters of 8 bytes. A deleted file starts at cluster 1 with size 21. Which byte offset does it end at (last byte)?', '28', 'Start offset plus size minus 1.', ['Start offset = 1 &times; 8 = 8.', 'It covers 21 bytes.', eq('8 + 21 &minus; 1 = 28')], check=28)
K.calc('x', 'Generic collision work for MD5 is 2<sup>n/2</sup> with n = 128. What is the exponent?', '64', 'Half the bits.', ['Birthday bound for n bits: 2<sup>n/2</sup>.', 'n = 128.', eq('2<sup>64</sup>')], check=64)
K.calc('x', 'One bit of a 4096 byte image is flipped. What fraction of the bits changed? Give it as 1 in how many?', '32768', 'Bits in the image.', ['4096 bytes &times; 8 = 32768 bits.', 'One bit changed.', eq('1 in 32768, yet the hash changes completely')], check=32768)

K.assign('order_volatility', 'e', 'Order evidence by volatility',
         '<p>Write <code>order_volatility(items)</code>. Use this ranking, most fragile first: "memory" 1, "temp files" 2, "disk" 3, "remote logs" 4, "backups" 5. Return the items sorted by rank.</p>',
         '''
def order_volatility(items):
    # your code here
    pass
''', [('order_volatility(["disk", "memory"])', ['memory', 'disk']), ('order_volatility(["backups", "remote logs", "temp files", "disk", "memory"])', ['memory', 'temp files', 'disk', 'remote logs', 'backups']), ('order_volatility([])', [])],
         '''
def order_volatility(items):
    rank = {"memory": 1, "temp files": 2, "disk": 3, "remote logs": 4, "backups": 5}
    return sorted(items, key=lambda item: rank[item])
''', 'A dictionary of ranks and sorted with a key.', '<p>The full RFC 3227 list has more levels, but the idea is the same: what vanishes soonest is collected first.</p>')
K.assign('find_magic', 'm', 'Find magic numbers in raw bytes',
         '<p>Write <code>find_magic(data)</code> that returns a list of <code>(offset, kind)</code> for every place where a header starts, sorted by offset. Headers: "jpeg" is bytes FF D8 FF, "png" is 89 50 4E 47, "pdf" is b"%PDF", "zip" is b"PK" followed by bytes 03 04.</p>',
         '''
def find_magic(data):
    # your code here
    pass
''', [('find_magic(bytes.fromhex("00FFD8FF00"))', [(1, 'jpeg')]), ('find_magic(b"xx%PDF-1.7 PK\\x03\\x04")', [(2, 'pdf'), (11, 'zip')]), ('find_magic(bytes.fromhex("89504E47") + bytes.fromhex("FFD8FF"))', [(0, 'png'), (4, 'jpeg')]), ('find_magic(b"nothing here")', [])],
         '''
def find_magic(data):
    headers = {
        "jpeg": bytes.fromhex("FFD8FF"),
        "png": bytes.fromhex("89504E47"),
        "pdf": b"%PDF",
        "zip": b"PK\\x03\\x04",
    }
    found = []
    for kind, head in headers.items():
        start = data.find(head)
        while start != -1:
            found.append((start, kind))
            start = data.find(head, start + 1)
    return sorted(found)
''', 'Use bytes.find in a loop for each header, starting one past the last hit, then sort.', '<p>Real tools also check what follows the header, such as a valid JPEG segment marker, to cut false hits.</p>')
K.assign('carve_jpegs', 'h', 'Carve JPEG files',
         '<p>Write <code>carve_jpegs(data)</code> that returns a list of carved files, each written as an upper case hex string with <code>.hex().upper()</code>. Each file starts at a JPEG header FF D8 FF and ends at the first FF D9 after it, both included. A header with no footer after it is skipped. After a carve, keep searching after the footer.</p>',
         '''
def carve_jpegs(data):
    # your code here
    pass
''', [('carve_jpegs(bytes.fromhex("00FFD8FFE011FFD900"))', ["FFD8FFE011FFD9"]), ('carve_jpegs(bytes.fromhex("FFD8FF01FFD9AAFFD8FF02FFD9"))', ["FFD8FF01FFD9", "FFD8FF02FFD9"]), ('carve_jpegs(bytes.fromhex("FFD8FF0102"))', []), ('carve_jpegs(b"")', [])],
         '''
def carve_jpegs(data):
    head = bytes.fromhex("FFD8FF")
    foot = bytes.fromhex("FFD9")
    results = []
    start = data.find(head)
    while start != -1:
        end = data.find(foot, start + len(head))
        if end == -1:
            break
        results.append(data[start:end + len(foot)].hex().upper())
        start = data.find(head, end + len(foot))
    return results
''', 'Find a header, then the first footer after it, slice, and search again after the footer.', '<p>Real JPEGs can hold a small preview JPEG inside them, with its own header and footer, so good carvers parse the segments instead of stopping at the first FF D9.</p>')

K.must('Forensics', 'Collect, examine, analyse, report (NIST SP 800-86). Locard: every contact leaves a trace. Never touch the original, work on verified copies, record every step, be repeatable. BTK 2005 metadata.')
K.must('Collection', 'RFC 3227 order: registers, memory, temp, disk, remote logs, physical, archives. Capture RAM live (WinPmem, LiME). Write blocker, bit for bit image, SHA-256 (MD5 and SHA-1 have collisions).')
K.must('Disk', 'Delete marks space free (FAT 0xE5). Slack = clusters &times; size &minus; file size. Carving: FF D8 FF / FF D9, %PDF / %%EOF, 89 50 4E 47, PK 03 04. False hits = N / 2<sup>8k</sup>. TRIM, encryption.')
K.must('Time', 'MAC times. NTFS $SI (easy to change) versus $FN, timestomping. Unix = FILETIME / 10<sup>7</sup> &minus; 11644473600. UTC = IST &minus; 5:30. Plaso super timeline.')
K.must('Memory', 'Fileless malware. Volatility: pslist walks the list, psscan scans and finds DKOM hidden processes. Artefacts: Prefetch, Run keys, 4688, 7045, bash_history, auth.log, cloud audit logs.')
K.must('Custody', 'Signed record of every hand over, hash re-checked. India: certificate under BSA 2023 section 63 (was Evidence Act 65B, Anvar v Basheer 2014). Reports separate facts from opinions.')

T = K.topic(
    slug='cy-forensics', topic='cy-forensics', step=(1, 'Detect, respond and investigate', 'cy-o1', 'How defenders watch logs and raise alerts, handle an incident step by step, and collect digital evidence that holds up.', 'Intermediate'),
    title='Digital forensics: collecting and reading evidence', short='Digital forensics', badge='1.3', minutes=75,
    lead='How investigators find out what really happened, in a way others can trust: the order of volatility, write blockers and hash verification, recovering deleted files and carving by magic numbers, time stamps and timestomping, memory forensics that finds hidden processes, and the chain of custody and Indian evidence law.',
    desc='digital forensics, Locard, NIST SP 800-86, RFC 3227, order of volatility, memory capture, write blocker, disk image, SHA-256, hash verification, deleted file recovery, FAT 0xE5, slack space, unallocated space, file carving, magic numbers, PhotoRec, TRIM, MAC times, NTFS, timestomping, FILETIME, Unix time, super timeline, Plaso, memory forensics, Volatility, pslist, psscan, DKOM, rootkit, Prefetch, chain of custody, section 65B, Bharatiya Sakshya Adhiniyam, section 63, expert report',
    summary='Order of volatility, imaging and hashes, deleted files and carving, timelines and timestomping, memory forensics, chain of custody.',
    keywords=['forensics', 'order of volatility', 'write blocker', 'hash', 'file carving', 'timestomping', 'timeline', 'Volatility', 'chain of custody', 'section 63'],
    recap='<p>Collect the most fragile evidence first, copy without changing, prove it with hashes, let raw bytes and time stamps tell the story, and keep a record that anyone can check.</p>',
    added='2026-11-15')
