# 1.2 Network detection with Suricata and Zeek: alerts, logs and hunting patterns
# Example "community_id" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Community ID: one shared hash for a flow, so Suricata alerts and Zeek logs can be joined (version 1 algorithm)
import hashlib, base64, socket, struct

def community_id(saddr, daddr, sport, dport, proto=6, seed=0):
    s, d = socket.inet_aton(saddr), socket.inet_aton(daddr)
    if (s, sport) > (d, dport):                 # order the two ends so both directions give the same id
        s, d, sport, dport = d, s, dport, sport
    data = struct.pack("!H", seed) + s + d + struct.pack("!BBHH", proto, 0, sport, dport)
    return "1:" + base64.b64encode(hashlib.sha1(data).digest()).decode()

a = community_id("10.0.4.21", "203.0.113.50", 51515, 443)
b = community_id("203.0.113.50", "10.0.4.21", 443, 51515)
print(a)
print("same id for both directions:", a == b)
