# 2.4 Safe file uploads: allow lists, magic bytes, storage, scanning and serving
# Example "safe_name" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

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
