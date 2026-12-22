# 4.6 Enterprise integrations: APIs, webhooks, files and legacy
# Example "filedrop" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# An SFTP drop folder: only take files that are complete, check each checksum, quarantine bad ones, alert on late ones
import hashlib, os, tempfile
from datetime import date, timedelta

root = tempfile.mkdtemp()
inbox, archive, quarantine = (os.path.join(root, d) for d in ("inbox", "archive", "quarantine"))
for d in (inbox, archive, quarantine):
    os.makedirs(d)

def partner_upload(name, data, finished=True, wrong_sum=False):
    open(os.path.join(inbox, name), "wb").write(data)
    if finished:                                   # the partner writes the checksum, then the .done marker last
        digest = hashlib.sha256(b"x" if wrong_sum else data).hexdigest()
        open(os.path.join(inbox, name + ".sha256"), "w").write(digest)
        open(os.path.join(inbox, name + ".done"), "w").write("")

partner_upload("claims_2026-03-16.csv", b"id,amount\n1,120\n2,80\n")
partner_upload("claims_2026-03-17.csv", b"id,amount\n3,45\n", wrong_sum=True)
partner_upload("claims_2026-03-18.csv", b"id,amount\n4,", finished=False)   # still uploading

def collect():
    for name in sorted(os.listdir(inbox)):
        if name.endswith((".done", ".sha256")):
            continue
        path = os.path.join(inbox, name)
        if not os.path.exists(path + ".done"):
            print(f"WAIT   {name}: no .done marker yet, still arriving")
            continue
        data = open(path, "rb").read()
        ok = hashlib.sha256(data).hexdigest() == open(path + ".sha256").read().strip()
        target = archive if ok else quarantine
        os.replace(path, os.path.join(target, name))     # a rename on the same disk is atomic
        for extra in (".done", ".sha256"):
            os.remove(path + extra)
        print(f"{'LOAD' if ok else 'BAD':6s} {name}: {len(data)} bytes, checksum {'matches' if ok else 'differs, quarantined'}")

collect()
expected = [date(2026, 3, 16) + timedelta(days=i) for i in range(4)]
arrived = {n[7:17] for n in os.listdir(archive) + os.listdir(quarantine) + os.listdir(inbox)}
for d in expected:
    if d.isoformat() not in arrived:
        print(f"ALERT  no file for {d}: ask the partner before the business notices")
