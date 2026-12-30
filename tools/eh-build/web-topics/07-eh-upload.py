# Web 2.4: safe file uploads. Checked against the OWASP File Upload Cheat Sheet, CWE-434 (unrestricted upload of a
# file with a dangerous type) and CWE-22 (path traversal), the ImageMagick "ImageTragick" advisory CVE-2016-3714
# (May 2016), Snyk's Zip Slip disclosure (June 2018), the EICAR anti malware test file description, ClamAV
# documentation (clamd, clamdscan, freshclam), MDN pages on Content-Disposition and X-Content-Type-Options, and the
# Python zipfile, pathlib and secrets documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-upload')
K = Kit()

K.code('magic', r'''
# Check what a file really is from its first bytes ("magic numbers"), not from its name
SIGNATURES = {
    b"\xff\xd8\xff": "jpeg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"%PDF-": "pdf",
}
ALLOWED_EXT = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "pdf": "pdf"}

def sniff(data):
    for sig, kind in SIGNATURES.items():
        if data.startswith(sig):
            return kind
    return None

def accept(filename, data):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    want = ALLOWED_EXT.get(ext)
    got = sniff(data)
    if want is None:
        return f"refused: .{ext or 'none'} is not on the allow list"
    if got != want:
        return f"refused: name says {want}, bytes say {got}"
    return "accepted"

uploads = [("photo.JPG", b"\xff\xd8\xff\xe0 rest of a jpeg"), ("cv.pdf", b"%PDF-1.7 ..."),
           ("photo.jpg", b"Hello, this is just text"), ("notes.txt", b"plain text")]
for name, data in uploads:
    print(f"{name:10} -> {accept(name, data)}")
''')

K.code('safe_name', r'''
# Never trust the uploaded file name: drop folder parts and store under a new random name
import secrets
from pathlib import PurePosixPath, PureWindowsPath

def clean_display_name(name):
    base = PureWindowsPath(PurePosixPath(name).name).name   # drop folders written either way
    keep = "".join(ch for ch in base if ch.isalnum() or ch in " ._-")
    return keep.strip(" .")[:100] or "file"

def storage_name(ext):
    return secrets.token_hex(16) + "." + ext                 # the name on disk is never user chosen

for n in ["My Photo.JPG", "../../notes.pdf", "C:\\Users\\a\\cv.pdf", "  .hidden. "]:
    print(f"{n!r:24} -> display {clean_display_name(n)!r:16} stored as {storage_name('bin')}")
''')

K.code('zip_slip', r'''
# Zip Slip defence: check every path inside an archive before extracting (archive built in memory)
import io, zipfile, posixpath

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    z.writestr("report/summary.txt", "ok")
    z.writestr("report/data.csv", "a,b")
    z.writestr("../outside.txt", "a path that climbs out of the folder")

def safe_members(zf, max_files=1000, max_total=50_000_000):
    total = 0
    for i, info in enumerate(zf.infolist()):
        target = posixpath.normpath(posixpath.join("extract", info.filename))
        if not target.startswith("extract/"):
            print("  refused, path leaves the folder:", info.filename); continue
        total += info.file_size
        if i >= max_files or total > max_total:
            print("  refused, archive too big when unpacked"); break
        yield info

with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as zf:
    ok = [m.filename for m in safe_members(zf)]
print("would extract:", ok)
''')

K.code('upload_log', r'''
# Watch upload refusals per account (made up log)
from collections import Counter

log = [  # (account, file_ext, result, reason)
    ("u17", "jpg", "ok", ""), ("u22", "jpg", "refused", "content mismatch"),
    ("u22", "png", "refused", "content mismatch"), ("u22", "php", "refused", "extension"),
    ("u22", "jpg", "refused", "content mismatch"), ("u31", "pdf", "refused", "too large"),
    ("u17", "pdf", "ok", ""), ("u45", "pdf", "refused", "scan: EICAR test file"),
]
refused = Counter(acct for acct, _, result, _ in log if result == "refused")
for acct, n in refused.items():
    reasons = sorted({r for a, _, res, r in log if a == acct and res == "refused"})
    flag = "-> review this account" if n >= 3 else ""
    print(f"{acct}: {n} refused ({', '.join(reasons)}) {flag}")
''')

FLASK = '''# Flask: an upload handler with the main checks
import secrets
from flask import Flask, request, abort

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024     # 10 MB, larger requests get 413
ALLOWED = {"jpg": b"\\xff\\xd8\\xff", "png": b"\\x89PNG", "pdf": b"%PDF-"}

@app.post("/upload")
def upload():
    f = request.files.get("file") or abort(400)
    ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    head = f.stream.read(8); f.stream.seek(0)
    if ext not in ALLOWED or not head.startswith(ALLOWED[ext]):
        abort(415)
    f.save(f"/srv/uploads/{secrets.token_hex(16)}.{ext}")   # outside the web root, random name
    return {"status": "stored"}, 201'''

SERVE_JS = '''// Express: serve stored uploads so they can never run in the site's own pages
app.get("/files/:id", async (req, res) => {
  const file = await db.files.findForUser(req.params.id, req.user.id);  // access check first
  if (!file) return res.sendStatus(404);
  res.set("X-Content-Type-Options", "nosniff");
  res.set("Content-Security-Policy", "default-src 'none'; sandbox");
  res.attachment(file.displayName);          // Content-Disposition: attachment
  res.sendFile(file.storagePath);
});'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why uploads need special care', f'''
<h3>The gift at the birthday party</h3>
<p>At a children&rsquo;s birthday party there is a table for presents. Everybody puts theirs down. The parents know most of the guests, but not all. In a parcel there may be a teddy bear. There may also be a live frog in it, because somebody thought it was funny. On the outside it says &ldquo;Teddy bear&rdquo;. That is what somebody has written on it.</p>
<p>No sensible person leaves all the parcels to the children unopened in the bedroom. One takes them from the guests, looks at what is really inside, and puts away what does not belong in a nursery.</p>
<p>An upload is such a parcel. The name, the statement about what it is, the size, each single byte, all of this has been chosen by somebody else. A server that simply puts it down where it keeps its own things has brought the frog into the bedroom. In the worst case the file is a small program, and the server happens to be set up in such a way that it starts programs which are lying in this folder.</p>
{risk('If a site stores uploads under user chosen names inside its web folder, trusts the claimed file type, or unpacks archives without checking paths, a single file can overwrite other files, fill the disk, carry malware to other users or even run as code on the server.')}
{wwh('A safe upload pipeline treats every part of a file as untrusted and checks it before storing.',
     'Upload features are everywhere, and a weak one can lead to code running on the server, malware spreading to staff, or full disks.',
     'Allow list extensions, check the real content, limit size, rename and store outside the web root, scan, and serve files as downloads.')}
<h3>Two cases that surprised people</h3>
<p>In May 2016 it became known that a very popular program for editing pictures could be tricked by a picture. One uploaded something that called itself a photograph, and the program that was only supposed to make it smaller did something else. It was given the name ImageTragick. The website itself had done nothing wrong. It had only passed the parcel on without looking into it.</p>
<p>In June 2018 came Zip Slip. In an archive each file has a name, and in this name there may also be a path. Thousands of projects unpacked such archives and put each file precisely where its name said. Even if the name said, &ldquo;Two floors up, please, in the boss&rsquo;s office.&rdquo;</p>
{viz('ehupload')}
<h3>A photograph through five checks</h3>
<p>In the animation there is a file called <code>My Photo.JPG</code>, with a real picture and 2 megabytes. It goes through five stations. The name, the content, the size, the place where it is stored, and a scan. In the end it lies there as <code>7f3a9c2e.jpg</code>, in a store outside the website.</p>
<p>Now leave the name and choose a plain text as the content. At the second station it is over. On the outside it says JPG, inside there is something else. Then try the name <code>../../notes.pdf</code> with a real PDF. The two dots mean &ldquo;one floor up&rdquo;. The station simply throws away everything in front of the last part of the name. What remains is <code>notes.pdf</code>, and even this is only a label. In the store the file gets a name of our own.</p>
''', kw=['file upload', 'CWE-434', 'unrestricted upload', 'web root', 'ImageTragick', 'CVE-2016-3714', 'ImageMagick', 'Zip Slip', 'Snyk'])

K.lesson('checks', 'The five checks: name, content, size, storage, scan', f'''
<h3>Five questions at the cloakroom</h3>
<p>At a museum one hands in one&rsquo;s bag. What is in it? Is this true? Is it too big for the locker? Which locker does it go into? And at a few museums it goes through a machine. After that one gets a number, and on the shelf there is only this number and not &ldquo;Bag of Mr Kowalski with the camera&rdquo;.</p>
{run('magic')}
<h3>Looking inside</h3>
<p>Every kind of file begins with a kind of signature. A JPEG always begins with the same three bytes, <code>FF D8 FF</code>. A PDF with <code>%PDF</code>. It is like with fruit. Somebody may stick a label with &ldquo;apple&rdquo; on it, but with a banana you can tell.</p>
<p>Go through the four lines. <code>photo.JPG</code> is accepted, although the ending is written in capitals. The program first makes everything small. <code>cv.pdf</code> is all right. The third one is also called <code>photo.jpg</code>, but inside there is nothing that is known. Refused, and the message says why. And <code>notes.txt</code> is not on the list at all. It is probably an honest text. But if a page needs photos and CVs, then it does not need text files. The list says what is needed and not what is dangerous.</p>
<p>A warning belongs here. The first bytes can be imitated. Somebody can write <code>FF D8 FF</code> in front of anything. So this check sorts out mistakes and simple tricks. It is one of five and not the only one.</p>
{run('safe_name')}
<h3>The name is only a label</h3>
<p>Look at the second line. <code>../../notes.pdf</code> was sent. For display only <code>notes.pdf</code> is left. And it is stored as <code>06e2788eb5e5...bin</code>, 32 random characters and an ending with which no server does anything.</p>
<p>The third line is the Windows version of the same thing, with a backslash. The fourth has spaces and a dot in front, which on some systems makes a file invisible. All four end up equally boring. This is precisely what one wants from a store.</p>
<p>The original name is not lost. It stands in the database, next to the random one. When Mr Kowalski downloads his photo again, it is called <code>My Photo.JPG</code> once more.</p>
{show('a Flask upload handler', FLASK, {6: 'The framework refuses anything bigger than 10 MB.', 13: 'Look at the real first bytes, not the name.', 15: 'Wrong extension or wrong content: 415 Unsupported Media Type.', 16: 'Random name, stored outside the website folder.'}, 'python')}
{note('The Content-Type header sent with an upload is chosen by the browser or the user, so it proves nothing. Never base a decision on it alone.', 'warn')}
''', kw=['allow list', 'extension', 'magic number', 'file signature', 'Content-Type', 'size limit', 'MAX_CONTENT_LENGTH', 'random file name', 'outside web root', 'object storage', 'Flask', 'path traversal', 'CWE-22'])

K.lesson('archives', 'Images, documents and archives', f'''
<h3>The suitcase with a false bottom</h3>
<p>A photograph is a single thing. A zip file is a suitcase with many things in it. And at the customs one has to look at each of them, not only at the suitcase.</p>
{run('zip_slip')}
<h3>Two that may and one that may not</h3>
<p><code>report/summary.txt</code> and <code>report/data.csv</code> are to be unpacked into the target folder. <code>../outside.txt</code> wants to go one floor up. The program calculates for each file where it would end up, and then compares: is this still below our folder? It does not look for two dots. It looks at the result. This is better, since there are many ways of describing a path and only one place at which one arrives.</p>
<p>And note what it does with the third file. It is refused, and it says so. Whoever builds an archive with such a name in it did not do it by mistake. So this belongs in the log.</p>
<h3>The small suitcase with the large contents</h3>
<p>There is a second trick, the zip bomb. A file with nothing but zeros can be compressed enormously. Ten megabytes become ten kilobytes. If one packs such files inside one another, then a small attachment turns into more data than fits on any disk.</p>
<p>Suppose that somebody sends 5 megabytes, and the ratio is 1,000 to 1. Then this is 5 gigabytes after unpacking. With ten uploads at the same time the disk is full, and the app stands still for everybody.</p>
<p>The remedy is to count while unpacking. After 100 megabytes or 1,000 files one stops, no matter what the archive says about itself. In its table of contents there is also a size, but this was written by the sender as well.</p>
{table(['File kind', 'Main risk', 'Defence'], [
    ['Images', 'Bugs in image libraries, huge dimensions, hidden location data', 'Patched libraries, dimension limits, re-encode, strip metadata'],
    ['SVG images', 'SVG is XML and can hold script', 'Treat as a document, not an image. Sanitise or refuse'],
    ['Office documents', 'Macros and links', 'Scan, open in protected view, block macros from the internet by policy'],
    ['PDF', 'Script and links inside', 'Scan, serve as download, render in a sandboxed viewer'],
    ['ZIP and other archives', 'Zip Slip paths, zip bombs', 'Check every path, limit file count and unpacked size']])}
<h3>What a photograph gives away</h3>
<p>In many photographs from a telephone there is the place at which they were taken, precise to a few metres. Somebody sells an old bicycle, takes a photo in the garage, and with it the page publishes where the garage is. If you save each picture anew, then this information is gone. At the same time everything that somebody could have hidden in the file disappears. So you protect the visitors from the sender, and the sender from themselves.</p>
''', kw=['image processing', 're-encode', 'EXIF', 'metadata', 'SVG', 'macros', 'PDF', 'Zip Slip', 'zip bomb', 'decompression bomb', 'archive'])

K.lesson('serve', 'Serving files back safely', f'''
<h3>Handing out the bag again</h3>
<p>The bag was well looked after. Now Mr Kowalski wants it back. Here too things can go wrong. Is it really Mr Kowalski? And does one hand him the bag closed, or does one tip it out in the middle of the foyer?</p>
<p>If a browser gets a file, it likes to be helpful. It has a look at what it might be, and displays it. If a customer has uploaded something that looks like a page, then the browser shows it as a page, under the address of your shop. After that it is part of your shop, with everything from the last chapter but one.</p>
{show('serving uploads in Express', SERVE_JS, {3: 'Access check first: is this the user’s file.', 5: 'Stop the browser from guessing the type.', 6: 'A sandboxed, script free response.', 7: 'Download, do not display inside the site.'}, 'javascript')}
<h3>Four lines that make it boring</h3>
<p>Line 3: does this file belong to this person? This is the chapter on access control once more, and it is forgotten remarkably often with files, since &ldquo;nobody can guess the link anyway&rdquo;. Line 5: do not guess what it is. Line 6: if it is a page after all, then nothing in it may run. Line 7: do not show it, but save it.</p>
<p>With this the browser puts it in the downloads folder, and there it is a file like any other.</p>
{table(['Header or choice', 'Value', 'Why'], [
    ['Separate domain', 'For example usercontent.example', 'Files never share the main site’s cookies'],
    ['Content-Disposition', '<code>attachment; filename="cv.pdf"</code>', 'Browser saves instead of opening'],
    ['X-Content-Type-Options', 'nosniff', 'No type guessing'],
    ['Content-Security-Policy', '<code>default-src &#39;none&#39;; sandbox</code>', 'Nothing in the file can run as the site'],
    ['Access check', 'Owner or allowed role only', 'Stops users reading others’ files']])}
<h3>A house of its own for foreign things</h3>
<p>The first line of the table is the most thorough solution. Large providers keep everything that comes from users under a completely different address. Pictures from users of GitHub, for example, do not come from github.com. If in spite of all the checks something once runs, then it runs in a house in which there is nothing to be had. No cookies, no accounts. The browser separates different addresses strictly from each other, and one can use this for nothing.</p>
<p>For small apps a store in the cloud with its own address does the same thing. There files are only files. There is no program there that could start them.</p>
''', kw=['Content-Disposition', 'attachment', 'nosniff', 'X-Content-Type-Options', 'sandbox', 'separate domain', 'user content domain', 'object storage', 'signed URL', 'access check'])

K.lesson('setup', 'Setting up scanning and limits', f'''
<h3>The quarantine shelf</h3>
<p>In a plant nursery new plants stand apart for two weeks. Nobody thinks that they are ill. But if one of them has aphids, then it is only this shelf and not the entire greenhouse.</p>
{setup('Upload limits and scanning', [
    ['Install ClamAV (Debian or Ubuntu)', '<code>sudo apt install clamav clamav-daemon</code>, then <code>sudo systemctl enable --now clamav-freshclam clamav-daemon</code>'],
    ['Update signatures', '<code>freshclam</code> runs as a service and updates signatures several times a day'],
    ['Scan a file from the app', '<code>clamdscan --fdpass /srv/uploads/quarantine/7f3a9c2e.pdf</code>. Exit code 0 is clean, 1 is a detection'],
    ['Test the scanner safely', 'Use the EICAR test file from eicar.org. It is harmless text that scanners report as a test detection'],
    ['Nginx size limit', '<code>client_max_body_size 10m</code> in the server block'],
    ['Quarantine flow', 'Save to a quarantine folder, scan, then move to final storage only when clean']])}
<h3>How it hangs together</h3>
<p>A new file first goes onto the quarantine shelf. The scanner looks at it. If the answer is 0, then it is moved to the real store. If it is 1, then something was found. Between &ldquo;uploaded&rdquo; and &ldquo;available&rdquo; there is thus a short time in which the person sees, &ldquo;Your file is being checked.&rdquo; Many apps forget this message, and then people upload the same photo four times.</p>
<p>For testing one never takes anything real. For this there is the EICAR file, a harmless line of text that all the manufacturers have agreed to report. It is the test button of the smoke detector. If the scanner does not react to it, then it would not react to anything else either.</p>
{run('upload_log')}
<h3>Reading the log</h3>
<p><code>u22</code> had four files refused, partly because of the content, partly because of the ending. One mistake happens to everybody. Four different kinds one after the other, this is somebody who is trying out what gets through. <code>u31</code> had a file that was too large. This is a person with a new camera. And <code>u45</code> had the EICAR file. Either a colleague was testing, or somebody was testing whether we test.</p>
''', kw=['ClamAV', 'clamdscan', 'freshclam', 'EICAR', 'quarantine', 'client_max_body_size', 'Nginx', 'setup'])

K.lesson('detect', 'Detecting upload problems', f'''
<h3>Four places to listen</h3>
{detect('Where upload abuse shows up', [
    ['Many refused uploads from one account', 'Application logs', 'Review the account, slow it down'],
    ['New files in the website folder', 'File integrity monitoring (Wazuh syscheck, AIDE)', 'Compare with the release, remove, investigate'],
    ['Web server process starts a shell', 'Sysmon event ID 1, EDR', 'Treat as a likely compromise, isolate'],
    ['Antivirus detection on an upload', 'ClamAV logs into the SIEM', 'Quarantine, check other uploads from the same source'],
    ['Very large or very many files', 'Storage metrics', 'Check limits, look for abuse']])}
<p>The second line is the one with the best ratio of effort to benefit. In the folder of the website there are only files that came with the last version. Nothing is ever added there by itself. So one takes the list of the last version and compares it every few minutes. If there is one file more, then the alert is almost certainly right.</p>
<p>It becomes even simpler if the app is not allowed to write in this folder at all. The website runs under an account that may only read there. Then a file that has slipped through cannot be put there in the first place. One setting, and an entire class of attacks has no place to stand on.</p>
<h3>If the scanner finds something</h3>
<p>Somebody uploads an invoice, and the scanner strikes. The first thought is, &ldquo;An attacker!&rdquo; In most cases it is a customer whose computer is infected and who knows nothing about it. So one does two things. One refuses the file and says so in a friendly way. And one looks at what this account has uploaded in the last few weeks, since at that time the scanner perhaps did not yet know the thing. Scan the store again from time to time, with today&rsquo;s knowledge.</p>
{attck([
    ['Persistence: server software component, web shell (T1505.003)', 'Prevent: storage outside the web root, no execute rights. Detect: file integrity monitoring, process alerts.'],
    ['Initial Access: exploit public facing application (T1190)', 'Prevent: patched image and document libraries, the five checks.'],
    ['User Execution: malicious file (T1204.002)', 'Prevent: scanning, protected view. Detect: antivirus and EDR alerts on staff machines.']])}
''', kw=['detection', 'file integrity monitoring', 'Wazuh syscheck', 'AIDE', 'Sysmon', 'EDR', 'web shell', 'T1505.003', 'T1190', 'T1204.002'])

K.lesson('teams', 'Red, Blue and Purple on uploads', f'''
<h3>A renamed text file</h3>
{teams('With written permission and on a test copy, checks every upload feature against each of the five checks and how files are served back, and reports which checks are missing.',
       'Builds the five check pipeline, stores outside the web root, scans with ClamAV, serves with attachment and nosniff, and watches file integrity and process alerts.',
       'Agrees a harmless test such as uploading the EICAR test file and a text file renamed to .jpg, then checks both are refused, logged and alerted as expected.')}
<p>For the test one needs two files. A letter to grandmother with the ending <code>.jpg</code>. And the EICAR file. Neither of them can do anybody any harm.</p>
<p>One runs them through every place at which one can upload something. The profile photo, the attachment to a support enquiry, the import of a table, the logo for the invoice. In most apps the profile photo is in excellent condition. Somebody has put effort into that. The import for the table was built by somebody else in an afternoon, &ldquo;It is only for our business customers.&rdquo; There the letter to grandmother is accepted, and the app then crashes because it is trying to read a table in it.</p>
<p>A crash is a result as well. One does not have to go any further. The entry in the report says, &ldquo;Import: content is not checked, see the photo upload for how it is done.&rdquo;</p>
{lab('In your own DVWA, open the File Upload page at the impossible security level and read its source code. List which of the five checks it performs. Then install ClamAV on your Ubuntu lab machine, save the EICAR test string to a file, and confirm clamdscan reports it.')}
''', kw=['red team', 'blue team', 'purple team', 'DVWA', 'EICAR', 'ClamAV'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Never trust the file name or the claimed type. Allow only the file types you need.</p>',
    '<p>Allow list, magic bytes, size limits, random names, storage outside the web root.</p>',
    '<p>Quarantine and ClamAV scanning, attachment and nosniff, separate user content domain, file integrity and process alerts.</p>',
    '<p>Process files in isolated, short lived sandboxes, rewrite content into safe formats, and design platform wide content isolation.</p>')}
{grow('Spot uploads stored under user names.', 'Build the five check pipeline.', 'Run isolated processing and monitoring at scale.')}
<h3>A calculation about disk space</h3>
<p>A job portal allows 10 megabytes per file. One account may upload as many as it likes. How long does it take until the disk with 500 gigabytes is full? 500,000 divided by 10 are 50,000 files. A script manages two per second. After seven hours the portal stands still, and all of the files were within the limit.</p>
<p>So one needs three numbers and not one. How large may one file be, 10 megabytes. How much may one account have altogether, let us say 100. And how many per hour, perhaps 20. With this one account can occupy at most 100 megabytes, and to fill the disk one would need 5,000 accounts.</p>
<p>Then add up what this costs an honest person. A CV has 300 kilobytes, a photo 3 megabytes. They never notice the limits. This is the sign of a good limit: whoever uses the thing in the way it is intended does not learn that it exists.</p>
<h3>A second example: the lost property office of the Bosphorus ferries</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Istanbul the ferries carry several hundred thousand people a day across the Bosphorus, and they lose everything that one can lose. In an office at the quay in Kadıköy Nermin Şahin takes it in. Umbrellas, a cello, false teeth, once a wedding dress.</p>
<p>In the past things were put on the shelf with whatever was written on them. If a box said &ldquo;books&rdquo;, then it was put with the books. One hot week there was a smell in the section for books. In the box there had been fish.</p>
<p>Since then Nermin opens everything that is closed, on a metal table by the window. &ldquo;What it says on it,&rdquo; she says, &ldquo;is the opinion of the box.&rdquo;</p>
<p>If something fits, it gets a number. Not a name! There was once an elegant bag with a label, &ldquo;Property of the director&rdquo;. A colleague had put it into the director&rsquo;s office. It had stood there for four days until somebody noticed that nobody knew whose it was. Now everything goes into the store at the back, behind the grille, and in the book it says, &ldquo;Number 4471, brown bag, label says property of the director.&rdquo;</p>
<p>Animals, food and things that are ticking do not go to the back. They have a corner of their own, and somebody else comes for that. What is too big does not get in at all. &ldquo;The rowing boat,&rdquo; says Nermin, &ldquo;stayed outside.&rdquo;</p>
<p>When suitcases came in with smaller suitcases inside them, she had at first opened only the outermost one. Then there was one that had eleven, one inside the other, and in the last one there was a bird in good health. Since then it has been the rule that one goes down to the bottom, but after five one stops and calls somebody.</p>
<p>Giving things back is a chapter in itself. Someone comes and says, &ldquo;I have lost a black umbrella.&rdquo; There are 340 of them. &ldquo;What is broken on it?&rdquo; asks Nermin. Whoever owns an umbrella knows this. And she never opens a bag on the counter in front of the queue. She hands it over closed. Once she did open one, because she wanted to be helpful, and what then lay on the counter belonged to nobody&rsquo;s business but the owner&rsquo;s.</p>
<p>In the evenings she looks at the book. A young man had handed in something five times in one week, each time a closed box, each time from a different ferry. Everything in the boxes was harmless, newspaper. &ldquo;He wanted to see where I put them,&rdquo; she thought. She told her colleague at the grille about it. After that he did not come again.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We only allow pictures, so it is safe.&rdquo; On the outside every file is allowed to call itself a picture. And even a real picture is work for a program that may have mistakes. There is also a kind of picture, SVG, which is in truth a text with instructions and can contain a small program. So &ldquo;only pictures&rdquo; is a good first station. After it there are four more.</p>
''', kw=['beginner', 'expert', 'content disarm and reconstruction', 'sandbox processing'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose an app into which you upload something, the health insurance for example, or the school. Think about what it would have to ask. May this be a PDF or only a photo? How large? Who may look at it later? After how long is it deleted? If somewhere it says, &ldquo;maximum 5 MB, JPG or PDF&rdquo;, then you see the first and the third station with your own eyes.</p>
<p>Then change the ending of a file on your own computer from <code>.txt</code> to <code>.jpg</code> and try to open it. The picture program complains. It has looked inside. A program for holiday photos does by itself what many websites forget.</p>
{recap([
    '<b>Risk</b>: CWE-434. A file’s name, type, size and bytes are all user chosen. ImageTragick 2016, Zip Slip 2018.',
    '<b>Five checks</b>: allow listed extension, magic bytes, size limit, random name outside the web root, antivirus scan.',
    '<b>Processing</b>: patched libraries, dimension limits, re-encode images, treat SVG as a document, check archive paths and sizes.',
    '<b>Serving</b>: separate domain, attachment, nosniff, sandbox CSP, access check first.',
    '<b>Setup</b>: ClamAV with freshclam, clamdscan, EICAR for testing, Nginx client_max_body_size, quarantine flow.',
    '<b>Detect</b>: refusals per account, file integrity on the web folder, shells from web servers, AV detections in the SIEM.'],
    'Next step: logins, design and watching, starting with authentication and session defence.')}
{files('Two tasks: a magic byte checker and a Zip Slip path checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which part of an uploaded file can the server trust?', ['The name', 'The claimed type', 'None of it until checked', 'The size the browser reports'], 2, 'All user chosen.', 'Everything must be checked.')
K.quiz('e', 'Where should uploads be stored?', ['In the website folder under their own name', 'Outside the web root under a new random name', 'In the user’s browser', 'In the database password table'], 1, 'Never runnable.', 'Random names outside the web root cannot be run or overwrite files.')
K.quiz('e', 'What are the first bytes of a JPEG file?', ['%PDF', 'FF D8 FF', '89 50 4E 47', 'PK'], 1, 'Magic number.', '%PDF is PDF, 89 50 4E 47 is PNG, PK is ZIP.')
K.quiz('e', 'Which harmless file is used to test antivirus scanners?', ['A real virus', 'The EICAR test file', 'A blank PDF', 'A photo'], 1, 'An agreed test string.', 'Never test with real malware.')
K.quiz('m', 'Why is the Content-Type header of an upload not enough to decide the file type?', ['It is too long', 'It is chosen by the client and can say anything', 'It is encrypted', 'It is always empty'], 1, 'Client controlled.', 'Check the real bytes instead.')
K.quiz('m', 'What does the Zip Slip defence check?', ['Archive passwords', 'That every path inside the archive stays inside the target folder', 'The archive’s colour', 'The archive name length'], 1, 'Paths that climb out.', 'Normalise and compare each path.')
K.quiz('m', 'What does Content-Disposition: attachment do?', ['Encrypts the file', 'Makes the browser save the file instead of opening it in the site', 'Deletes the file', 'Compresses the file'], 1, 'Download.', 'The file never runs as part of the site.')
K.quiz('m', 'Why serve user files from a separate domain?', ['It is faster', 'So the files never share the main site’s cookies and trust', 'It is cheaper', 'Browsers require it'], 1, 'Isolation.', 'Even a bad file cannot act as the main site.')
K.quiz('m', 'Why treat SVG uploads with extra care?', ['They are always large', 'SVG is XML and can contain script', 'They cannot be shown', 'They are encrypted'], 1, 'Images that are documents.', 'Sanitise or refuse SVG.')
K.quiz('h', 'Which CWE describes unrestricted upload of a file with a dangerous type?', ['CWE-79', 'CWE-352', 'CWE-434', 'CWE-89'], 2, 'Four three four.', 'CWE-22 is path traversal, often seen with uploads too.')
K.quiz('h', 'Which signal most strongly suggests an uploaded file has run on the server?', ['A new user signed up', 'The web server process started a shell', 'An image was resized', 'A PDF was downloaded'], 1, 'Process tree.', 'Sysmon event ID 1 or EDR shows it.')
K.quiz('h', 'What did the 2016 ImageTragick flaws show?', ['Passwords were weak', 'Processing an uploaded image with a vulnerable library could be dangerous', 'PDFs were slow', 'ZIP files were safe'], 1, 'Processing risk.', 'Patch image libraries and limit what they may do.')
K.quiz('x', 'In the style of a secure design review: where should antivirus scanning sit in the upload flow?', ['After users have opened the file', 'In a quarantine step before the file is released for use', 'Only once a year', 'In the browser only'], 1, 'Quarantine first.', 'Nothing is used until it is scanned clean.')
K.quiz('x', 'Which MITRE ATT&CK technique covers web shells?', ['T1059', 'T1505.003', 'T1110', 'T1566'], 1, 'Server software component.', 'File integrity monitoring and process alerts detect it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An upload limit is 10 MB. How many bytes is that, using 1 MB = 1,048,576 bytes?', '10485760', '10 &times; 1,048,576.', ['1 MB = 1,048,576 bytes.', '&times; 10.', eq('10,485,760 bytes')], check=10485760)
K.calc('e', 'A day had 400 uploads, 12 refused. What percent were refused?', '3', '12 / 400.', ['Refused: 12.', '12 / 400 = 0.03.', eq('3%')], check=3)
K.calc('e', 'A random storage name uses 16 random bytes. How many random bits?', '128', '16 &times; 8.', ['One byte = 8 bits.', '16 &times; 8.', eq('128 bits')], check=128)
K.calc('m', 'A 1 MB zip unpacks to 4 GB (4,096 MB). What is the compression ratio?', '4096', '4,096 / 1.', ['Unpacked: 4,096 MB.', 'Packed: 1 MB.', eq('4,096 to 1')], check=4096)
K.calc('m', 'An image limit is 8,000 by 8,000 pixels at 4 bytes per pixel. How many MB of memory for the largest image, using 1 MB = 1,000,000 bytes?', '256', '8,000 &times; 8,000 &times; 4.', ['Pixels: 64,000,000.', '&times; 4 bytes = 256,000,000.', eq('256 MB')], check=256)
K.calc('m', 'Users upload 3,000 files a day, average 2 MB each. How many GB per day, using 1 GB = 1,000 MB?', '6', '3,000 &times; 2 / 1,000.', ['MB per day: 6,000.', '/ 1,000.', eq('6 GB')], check=6)
K.calc('h', 'An archive has 5 files of 20 MB, 30 MB, 15 MB, 25 MB and 40 MB when unpacked. Limit is 100 MB total. After which file number is the limit first passed?', '5', 'Running total.', ['20, 50, 65, 90.', '90 + 40 = 130, over 100.', eq('file 5')], check=5)
K.calc('h', 'A scanner detects 98% of known bad files, and 1 in 5,000 uploads is bad. In 1,000,000 uploads, how many bad files are missed?', '4', '1,000,000 / 5,000 &times; 0.02.', ['Bad files: 200.', 'Missed: 2%.', eq('4')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('magic_ok', 'e', 'Magic byte checker',
         '<p>Write <code>matches(filename, data)</code>. Allowed extensions (any case): jpg and jpeg must start with bytes <code>b"\\xff\\xd8\\xff"</code>, png with <code>b"\\x89PNG"</code>, pdf with <code>b"%PDF-"</code>. Return True only if the extension is allowed and data starts with its signature.</p>',
         '''
def matches(filename, data):
    # your code here
    pass
''', [('matches("a.JPG", b"\\xff\\xd8\\xff\\xe0")', True), ('matches("a.jpg", b"hello")', False), ('matches("a.pdf", b"%PDF-1.7")', True), ('matches("a.exe", b"MZ")', False), ('matches("noext", b"%PDF-")', False)],
         '''
SIG = {"jpg": b"\\xff\\xd8\\xff", "jpeg": b"\\xff\\xd8\\xff", "png": b"\\x89PNG", "pdf": b"%PDF-"}

def matches(filename, data):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in SIG and data.startswith(SIG[ext])
''', 'Lower case the extension, look it up, then compare the first bytes.', '<p>This one check stops files that pretend to be something they are not.</p>')
K.assign('slip', 'm', 'Zip Slip path checker',
         '<p>Write <code>safe_paths(names)</code>. names is a list of paths inside an archive. Return the list of names that, after <code>posixpath.normpath(posixpath.join("out", name))</code>, still start with <code>"out/"</code>, in the same order.</p>',
         '''
import posixpath

def safe_paths(names):
    # your code here
    pass
''', [('safe_paths(["a.txt", "../b.txt", "d/e.txt"])', ['a.txt', 'd/e.txt']), ('safe_paths(["d/../../x"])', []), ('safe_paths([])', [])],
         '''
import posixpath

def safe_paths(names):
    keep = []
    for n in names:
        target = posixpath.normpath(posixpath.join("out", n))
        if target.startswith("out/"):
            keep.append(n)
    return keep
''', 'Join, normalise, then check the result is still inside the folder.', '<p>Normalising first matters, because a path can climb out in the middle as well as at the start.</p>')

K.must('Risk', 'CWE-434 dangerous uploads and CWE-22 path traversal. Name, type, size and bytes are all user chosen. ImageTragick CVE-2016-3714, Zip Slip 2018.')
K.must('Five checks', 'Allow listed extension, magic bytes match, size limit, random name outside the web root, antivirus scan in quarantine.')
K.must('Processing', 'Patched libraries, image dimension limits, re-encode images, SVG treated as a document, archive path and size limits.')
K.must('Serving', 'Separate domain or object storage, Content-Disposition attachment, nosniff, sandbox CSP, access check before every download.')
K.must('Detect', 'Refusal bursts per account, file integrity monitoring on web folders, web server spawning shells, ClamAV detections in the SIEM. Test with EICAR.')

T = K.topic(
    slug='eh-upload', topic='eh-upload', step=(2, 'Keeping input as data', 'eh-w2', 'Injection, XSS, CSRF and file uploads: making sure what users send can never act as code.', 'Defending web applications'),
    title='Safe file uploads: allow lists, magic bytes, storage, scanning and serving', short='Safe file uploads', badge='2.4', minutes=70,
    lead='How defenders accept files from strangers safely: the five checks, image, document and archive risks, serving files back with attachment and nosniff, ClamAV scanning with the harmless EICAR test file, and detection.',
    desc='file upload, CWE-434, CWE-22, allow list, extension, magic number, file signature, Content-Type, size limit, random file name, outside web root, ClamAV, clamdscan, freshclam, EICAR, quarantine, Zip Slip, zip bomb, ImageTragick, SVG, Content-Disposition, nosniff, sandbox, web shell, file integrity monitoring',
    summary='Why uploads are risky, the five checks, processing images, documents and archives, serving safely, scanning setup, detection and team roles.',
    keywords=['file upload', 'magic bytes', 'ClamAV', 'Zip Slip', 'Content-Disposition', 'CWE-434'],
    recap='<p>Trust nothing about a file: allow list, check bytes, limit size, rename and store outside the web root, scan in quarantine, and serve as a download from a separate domain.</p>',
    added='2026-12-02')
