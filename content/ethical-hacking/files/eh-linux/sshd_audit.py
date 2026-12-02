# 1.2 Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging
# Example "sshd_audit" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check an SSH server config against a hardened baseline (made up sshd_config text)
config = """
Port 22
PermitRootLogin yes
PasswordAuthentication yes
MaxAuthTries 6
X11Forwarding yes
"""
WANT = {"permitrootlogin": "no", "passwordauthentication": "no", "kbdinteractiveauthentication": "no",
        "maxauthtries": "3", "x11forwarding": "no"}

have = {}
for line in config.strip().splitlines():
    key, value = line.split(None, 1)
    have[key.lower()] = value.strip()

for key, good in WANT.items():
    now = have.get(key, "(default)")
    print(f"{'OK ' if now == good else 'FIX'} {key:30} now: {now:10} want: {good}")
print("After editing, test with: sudo sshd -t   then see the real settings with: sudo sshd -T")
