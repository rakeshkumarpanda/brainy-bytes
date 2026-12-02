# 1.4 Deception: honeypots, honeytokens and honey accounts that catch intruders early
# Example "honeypot_log" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# What an internet facing SSH honeypot records (made up Cowrie style events, documentation addresses)
import json
from collections import Counter

lines = [
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "root"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "admin"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "198.51.100.9", "username": "pi"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "192.0.2.15", "username": "root"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "ubuntu"}',
]
events = [json.loads(l) for l in lines]
users = Counter(e["username"] for e in events)
ips = Counter(e["src_ip"] for e in events)
print("usernames tried:", users.most_common())
print("busiest sources:", ips.most_common(2))
print("Lesson for your real servers: no root sign in, no default accounts such as pi, keys only.")
