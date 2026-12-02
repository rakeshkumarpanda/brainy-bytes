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
{talk('Letting people upload files is normal: profile photos, CVs, invoices, support screenshots. But an uploaded file is a whole bundle of things a stranger chose: its name, its claimed type, its size and every byte inside. If a server stores a file inside its own website folder under the name the user chose, and the server is set up to run certain file types as programs, a file can turn into code on that server. This weakness is CWE-434, unrestricted upload of a file with a dangerous type. Uploads also feed other programs. In May 2016 a group of flaws in ImageMagick, a very popular image library, nicknamed ImageTragick, CVE-2016-3714, showed that simply processing an uploaded picture could be dangerous. In June 2018 Snyk described Zip Slip, where archive file names that climb out of the target folder let extraction overwrite files across thousands of projects. Each of these has a clear, well known defence.')}
{risk('If a site stores uploads under user chosen names inside its web folder, trusts the claimed file type, or unpacks archives without checking paths, a single file can overwrite other files, fill the disk, carry malware to other users or even run as code on the server.')}
{wwh('A safe upload pipeline treats every part of a file as untrusted and checks it before storing.',
     'Upload features are everywhere, and a weak one can lead to code running on the server, malware spreading to staff, or full disks.',
     'Allow list extensions, check the real content, limit size, rename and store outside the web root, scan, and serve files as downloads.')}
{viz('ehupload')}
''', kw=['file upload', 'CWE-434', 'unrestricted upload', 'web root', 'ImageTragick', 'CVE-2016-3714', 'ImageMagick', 'Zip Slip', 'Snyk'])

K.lesson('checks', 'The five checks: name, content, size, storage, scan', f'''
{talk('The OWASP File Upload Cheat Sheet lists the core checks, and they fit in a simple pipeline. First the name: take only the final part, so folder names are thrown away, and check the extension against a short allow list of what the feature really needs. Second the content: read the first few bytes, called the magic number, and check they match the extension. A JPEG always starts with the bytes FF D8 FF, and a PDF with the letters %PDF. Third the size: set a limit in the web server and in the app, so huge files are refused early. Fourth storage: give the file a new random name and keep it outside the website folder, or better in separate object storage, so it can never be run. Fifth scanning: pass files to an antivirus engine before anyone else opens them.')}
{run('magic')}
{run('safe_name')}
{show('a Flask upload handler', FLASK, {6: 'The framework refuses anything bigger than 10 MB.', 13: 'Look at the real first bytes, not the name.', 15: 'Wrong extension or wrong content: 415 Unsupported Media Type.', 16: 'Random name, stored outside the website folder.'}, 'python')}
{note('The Content-Type header sent with an upload is chosen by the browser or the user, so it proves nothing. Never base a decision on it alone.', 'warn')}
''', kw=['allow list', 'extension', 'magic number', 'file signature', 'Content-Type', 'size limit', 'MAX_CONTENT_LENGTH', 'random file name', 'outside web root', 'object storage', 'Flask', 'path traversal', 'CWE-22'])

K.lesson('archives', 'Images, documents and archives', f'''
{talk('Some files are processed after upload, and processing is where many problems hide. Images are often resized. Run image processing with a well patched library, limit image dimensions so a tiny file cannot unpack into a gigantic picture, and consider re-encoding every image, which also drops hidden data such as location tags. Documents such as Office files and PDFs can carry macros or links, so scan them and open them only in protected viewers. Archives need two extra checks. Every path inside must stay inside the target folder, which is the Zip Slip defence, and the total unpacked size and number of files must have limits, which stops zip bombs, small archives that unpack into enormous amounts of data.')}
{run('zip_slip')}
{table(['File kind', 'Main risk', 'Defence'], [
    ['Images', 'Bugs in image libraries, huge dimensions, hidden location data', 'Patched libraries, dimension limits, re-encode, strip metadata'],
    ['SVG images', 'SVG is XML and can hold script', 'Treat as a document, not an image. Sanitise or refuse'],
    ['Office documents', 'Macros and links', 'Scan, open in protected view, block macros from the internet by policy'],
    ['PDF', 'Script and links inside', 'Scan, serve as download, render in a sandboxed viewer'],
    ['ZIP and other archives', 'Zip Slip paths, zip bombs', 'Check every path, limit file count and unpacked size']])}
''', kw=['image processing', 're-encode', 'EXIF', 'metadata', 'SVG', 'macros', 'PDF', 'Zip Slip', 'zip bomb', 'decompression bomb', 'archive'])

K.lesson('serve', 'Serving files back safely', f'''
{talk('Storing safely is half the job. When a file is shown or downloaded again, the browser must never treat it as part of your site’s pages. Serve user files from a separate domain or from object storage, so they do not share your main site’s cookies. Send Content-Disposition: attachment for anything that is not meant to be displayed inline, so the browser saves it instead of opening it. Send X-Content-Type-Options: nosniff so the browser trusts your declared type instead of guessing. A restrictive CSP with the sandbox directive on file responses adds one more layer. And always check access first: a user should only be able to download their own files, which is the access control lesson from chapter 1.1 again.')}
{show('serving uploads in Express', SERVE_JS, {3: 'Access check first: is this the user’s file.', 5: 'Stop the browser from guessing the type.', 6: 'A sandboxed, script free response.', 7: 'Download, do not display inside the site.'}, 'javascript')}
{table(['Header or choice', 'Value', 'Why'], [
    ['Separate domain', 'For example usercontent.example', 'Files never share the main site’s cookies'],
    ['Content-Disposition', '<code>attachment; filename="cv.pdf"</code>', 'Browser saves instead of opening'],
    ['X-Content-Type-Options', 'nosniff', 'No type guessing'],
    ['Content-Security-Policy', '<code>default-src &#39;none&#39;; sandbox</code>', 'Nothing in the file can run as the site'],
    ['Access check', 'Owner or allowed role only', 'Stops users reading others’ files']])}
''', kw=['Content-Disposition', 'attachment', 'nosniff', 'X-Content-Type-Options', 'sandbox', 'separate domain', 'user content domain', 'object storage', 'signed URL', 'access check'])

K.lesson('setup', 'Setting up scanning and limits', f'''
{talk('Here are concrete settings for a typical Linux server. ClamAV is a free, open source antivirus engine that many upload pipelines use. Test it with the EICAR test file, a harmless text string that every antivirus product agrees to detect, made exactly for testing. Never test scanners with real malware.')}
{setup('Upload limits and scanning', [
    ['Install ClamAV (Debian or Ubuntu)', '<code>sudo apt install clamav clamav-daemon</code>, then <code>sudo systemctl enable --now clamav-freshclam clamav-daemon</code>'],
    ['Update signatures', '<code>freshclam</code> runs as a service and updates signatures several times a day'],
    ['Scan a file from the app', '<code>clamdscan --fdpass /srv/uploads/quarantine/7f3a9c2e.pdf</code>. Exit code 0 is clean, 1 is a detection'],
    ['Test the scanner safely', 'Use the EICAR test file from eicar.org. It is harmless text that scanners report as a test detection'],
    ['Nginx size limit', '<code>client_max_body_size 10m</code> in the server block'],
    ['Quarantine flow', 'Save to a quarantine folder, scan, then move to final storage only when clean']])}
{run('upload_log')}
''', kw=['ClamAV', 'clamdscan', 'freshclam', 'EICAR', 'quarantine', 'client_max_body_size', 'Nginx', 'setup'])

K.lesson('detect', 'Detecting upload problems', f'''
{talk('Upload features give defenders good signals. Count refusals per account: one wrong file is a mistake, many content mismatches and refused extensions in a row look like probing. Watch the storage area itself: new files appearing in the website folder, rather than in upload storage, should never happen, and file integrity monitoring catches it. Watch processes too. A web server process starting a shell or an unexpected program is a strong sign that something uploaded has run, and Sysmon or an EDR tool shows it. Antivirus detections in the upload pipeline should go to the SIEM, along with the account and IP address.')}
{detect('Where upload abuse shows up', [
    ['Many refused uploads from one account', 'Application logs', 'Review the account, slow it down'],
    ['New files in the website folder', 'File integrity monitoring (Wazuh syscheck, AIDE)', 'Compare with the release, remove, investigate'],
    ['Web server process starts a shell', 'Sysmon event ID 1, EDR', 'Treat as a likely compromise, isolate'],
    ['Antivirus detection on an upload', 'ClamAV logs into the SIEM', 'Quarantine, check other uploads from the same source'],
    ['Very large or very many files', 'Storage metrics', 'Check limits, look for abuse']])}
{attck([
    ['Persistence: server software component, web shell (T1505.003)', 'Prevent: storage outside the web root, no execute rights. Detect: file integrity monitoring, process alerts.'],
    ['Initial Access: exploit public facing application (T1190)', 'Prevent: patched image and document libraries, the five checks.'],
    ['User Execution: malicious file (T1204.002)', 'Prevent: scanning, protected view. Detect: antivirus and EDR alerts on staff machines.']])}
''', kw=['detection', 'file integrity monitoring', 'Wazuh syscheck', 'AIDE', 'Sysmon', 'EDR', 'web shell', 'T1505.003', 'T1190', 'T1204.002'])

K.lesson('teams', 'Red, Blue and Purple on uploads', f'''
{teams('With written permission and on a test copy, checks every upload feature against each of the five checks and how files are served back, and reports which checks are missing.',
       'Builds the five check pipeline, stores outside the web root, scans with ClamAV, serves with attachment and nosniff, and watches file integrity and process alerts.',
       'Agrees a harmless test such as uploading the EICAR test file and a text file renamed to .jpg, then checks both are refused, logged and alerted as expected.')}
{lab('In your own DVWA, open the File Upload page at the impossible security level and read its source code. List which of the five checks it performs. Then install ClamAV on your Ubuntu lab machine, save the EICAR test string to a file, and confirm clamdscan reports it.')}
''', kw=['red team', 'blue team', 'purple team', 'DVWA', 'EICAR', 'ClamAV'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a file name proves nothing. A student builds the five checks. A professional runs scanning, quarantine, separate domains and monitoring. An expert designs content isolation for whole platforms, such as separate sandboxed domains and processing in throwaway containers.')}
{ladder(
    '<p>Never trust the file name or the claimed type. Allow only the file types you need.</p>',
    '<p>Allow list, magic bytes, size limits, random names, storage outside the web root.</p>',
    '<p>Quarantine and ClamAV scanning, attachment and nosniff, separate user content domain, file integrity and process alerts.</p>',
    '<p>Process files in isolated, short lived sandboxes, rewrite content into safe formats, and design platform wide content isolation.</p>')}
{grow('Spot uploads stored under user names.', 'Build the five check pipeline.', 'Run isolated processing and monitoring at scale.')}
''', kw=['beginner', 'expert', 'content disarm and reconstruction', 'sandbox processing'])

K.lesson('recap', 'Chapter summary', f'''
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
