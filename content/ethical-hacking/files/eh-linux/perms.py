# 1.2 Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging
# Example "perms" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find risky file permissions in a list of files (made up paths and modes), like a hardening scanner does
import stat

files = [("/usr/bin/passwd", 0o104755), ("/usr/local/bin/backup.sh", 0o100777),
         ("/etc/shadow", 0o100640), ("/opt/app/tool", 0o104755), ("/etc/ssh/sshd_config", 0o100600)]
EXPECTED_SUID = {"/usr/bin/passwd", "/usr/bin/sudo", "/usr/bin/su"}

for path, mode in files:
    notes = []
    if mode & stat.S_IWOTH:
        notes.append("anyone can change it")
    if mode & stat.S_ISUID and path not in EXPECTED_SUID:
        notes.append("unexpected SUID, runs with the owner's rights")
    print(f"{stat.filemode(mode)} {path:28} {'; '.join(notes) if notes else 'fine'}")
