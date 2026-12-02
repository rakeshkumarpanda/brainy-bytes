# 2.4 Safe file uploads: allow lists, magic bytes, storage, scanning and serving
# Example "zip_slip" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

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
