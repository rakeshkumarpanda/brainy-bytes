# 1.2 Networking that changes designs
# Example "hol" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One lost packet. Packets of three files are mixed on the wire: h1 c1 j1 h2 c2 j2 ...
# Packet h1 is lost, and its second copy arrives some moments later. When can each file be read?
delay = 10
wire = ["h1", "c1", "j1", "h2", "c2", "j2", "h3", "c3", "j3"]
arrive = {p: i + 1 for i, p in enumerate(wire)}
arrive["h1"] += delay                               # lost, sent again

def ready_tcp(file):
    # TCP hands bytes over strictly in order, so a packet waits for every earlier packet
    last = max(i for i, p in enumerate(wire) if p[0] == file)
    return max(arrive[p] for p in wire[: last + 1])

def ready_quic(file):
    # QUIC keeps each stream in order on its own
    return max(arrive[p] for p in wire if p[0] == file)

for f, name in (("h", "HTML"), ("c", "CSS"), ("j", "JS")):
    print(f"{name:4s} HTTP/2 over TCP ready at {ready_tcp(f)},  HTTP/3 over QUIC ready at {ready_quic(f)}")
