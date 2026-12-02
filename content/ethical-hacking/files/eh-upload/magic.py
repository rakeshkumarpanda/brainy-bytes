# 2.4 Safe file uploads: allow lists, magic bytes, storage, scanning and serving
# Example "magic" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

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
