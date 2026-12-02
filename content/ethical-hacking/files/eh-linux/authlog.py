# 1.2 Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging
# Example "authlog" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Spot repeated failed SSH sign ins and decide who to block, the way fail2ban does (made up log, documentation IPs)
import re
from collections import Counter

log = """Dec  2 09:00:01 web1 sshd[811]: Failed password for root from 203.0.113.7 port 50122 ssh2
Dec  2 09:00:03 web1 sshd[811]: Failed password for root from 203.0.113.7 port 50124 ssh2
Dec  2 09:00:05 web1 sshd[812]: Failed password for invalid user admin from 203.0.113.7 port 50130 ssh2
Dec  2 09:00:06 web1 sshd[813]: Failed password for asha from 198.51.100.20 port 61000 ssh2
Dec  2 09:00:07 web1 sshd[814]: Failed password for invalid user test from 203.0.113.7 port 50133 ssh2
Dec  2 09:00:09 web1 sshd[815]: Failed password for invalid user oracle from 203.0.113.7 port 50140 ssh2
Dec  2 09:00:30 web1 sshd[816]: Accepted publickey for asha from 198.51.100.20 port 61002 ssh2"""
MAXRETRY = 5                                     # fail2ban's default
fails = Counter(re.findall(r"Failed password for .*? from (\S+)", log))
for ip, n in fails.items():
    print(f"{ip:15} {n} failed -> {'BLOCK for 10 minutes' if n >= MAXRETRY else 'watch'}")
print("Better still: turn off password sign in, then these guesses cannot succeed at all.")
