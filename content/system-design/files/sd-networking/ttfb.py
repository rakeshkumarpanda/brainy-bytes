# 1.2 Networking that changes designs
# Example "ttfb" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Round trips before the first byte, for four protocol stacks.
# Change rtt to your own: 10 ms in one city, 80 ms across a continent, 200 ms across the world.
rtt = 100            # ms
server_ms = 20       # time the server spends on the request

handshake_trips = {
    "HTTP/2, TCP + TLS 1.2": 3,      # TCP 1, TLS 1.2 2
    "HTTP/2, TCP + TLS 1.3": 2,      # TCP 1, TLS 1.3 1
    "HTTP/3, QUIC new": 1,           # transport and TLS 1.3 together
    "HTTP/3, QUIC 0-RTT": 0,         # the request rides in the first flight
}
for stack, hs in handshake_trips.items():
    trips = hs + 1                    # plus the request and its reply
    print(f"{stack:24s} {trips} round trips -> first byte after {trips * rtt + server_ms} ms")
