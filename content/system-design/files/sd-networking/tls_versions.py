# 1.2 Networking that changes designs
# Program "tls_versions.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
import os
import queue
import socket
import ssl
import subprocess
import tempfile
import threading
import time

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))   # the relay; the TLS server uses PORT + 1
ONE_WAY = 0.025                                       # seconds of delay in each direction

# 1. a throwaway certificate for localhost, made with the openssl command
d = tempfile.mkdtemp()
cert, key = os.path.join(d, "cert.pem"), os.path.join(d, "key.pem")
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                "-nodes", "-keyout", key, "-out", cert, "-days", "1", "-subj", "/CN=localhost",
                "-addext", "subjectAltName=DNS:localhost"], check=True, capture_output=True)

# 2. a tiny HTTPS server
server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
server_ctx.load_cert_chain(cert, key)
backend = socket.create_server(("127.0.0.1", PORT + 1))


def serve():
    while True:
        raw, _ = backend.accept()
        with server_ctx.wrap_socket(raw, server_side=True) as s:
            s.recv(1000)
            s.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")


# 3. the relay: every chunk is delivered ONE_WAY seconds after it was read, like a long cable
def pipe(src, dst):
    q = queue.Queue()

    def reader():
        while data := src.recv(65536):
            q.put((time.perf_counter() + ONE_WAY, data))
        q.put((0, b""))

    def writer():
        while True:
            due, data = q.get()
            if not data:
                dst.shutdown(socket.SHUT_WR)
                return
            time.sleep(max(0, due - time.perf_counter()))
            dst.sendall(data)

    threading.Thread(target=reader, daemon=True).start()
    threading.Thread(target=writer, daemon=True).start()


def relay():
    front = socket.create_server(("127.0.0.1", PORT))
    while True:
        c, _ = front.accept()
        b = socket.create_connection(("127.0.0.1", PORT + 1))
        pipe(c, b)
        pipe(b, c)


threading.Thread(target=serve, daemon=True).start()
threading.Thread(target=relay, daemon=True).start()
time.sleep(0.2)

# 4. the client: the same request with TLS 1.2 and with TLS 1.3
rtt_ms = 2 * ONE_WAY * 1000
print(f"one round trip through the relay: {rtt_ms:.0f} ms")
for top in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
    ctx = ssl.create_default_context(cafile=cert)
    ctx.maximum_version = top
    with socket.create_connection(("127.0.0.1", PORT)) as raw:
        t0 = time.perf_counter()
        s = ctx.wrap_socket(raw, server_hostname="localhost")     # the TLS handshake happens here
        t1 = time.perf_counter()
        s.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
        first = s.recv(1000).split(b"\r\n")[0].decode()
        t2 = time.perf_counter()
        hs, req = (t1 - t0) * 1000, (t2 - t1) * 1000
        print(f"{s.version()}: handshake {hs:4.0f} ms = {hs / rtt_ms:.1f} round trips, "
              f"request {req:3.0f} ms, got '{first}', cipher {s.cipher()[0]}")
        s.close()
