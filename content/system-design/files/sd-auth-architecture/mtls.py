# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
# Program "mtls.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Mutual TLS: both sides show a certificate, and the service lets in only the callers on its list. Certificates live one hour.
import datetime
import os
import socket
import ssl
import tempfile
import threading

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
NOW = datetime.datetime.now(datetime.timezone.utc)
box = tempfile.mkdtemp()


def name(text):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])


class Authority:
    def __init__(self, title):
        self.key, self.title = ec.generate_private_key(ec.SECP256R1()), name(title)
        self.cert = self.sign(self.title, self.key.public_key(), x509.BasicConstraints(ca=True, path_length=0), None, 0, 24)
        self.file = self.save(title, [self.cert])

    def sign(self, subject, public, basic, uri, start, end):
        b = x509.CertificateBuilder().subject_name(subject).issuer_name(self.title).public_key(public)
        b = b.serial_number(x509.random_serial_number()).add_extension(basic, critical=True)
        b = b.add_extension(x509.SubjectKeyIdentifier.from_public_key(public), critical=False)
        b = b.add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(self.key.public_key()), critical=False)
        if basic.ca:
            b = b.add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
        b = b.not_valid_before(NOW + datetime.timedelta(hours=start, minutes=-1)).not_valid_after(NOW + datetime.timedelta(hours=end))
        if uri:
            b = b.add_extension(x509.SubjectAlternativeName([x509.UniformResourceIdentifier(uri), x509.DNSName(uri.rsplit("/")[-1])]), critical=False)
        return b.sign(self.key, hashes.SHA256())

    def save(self, title, certs, key=None):
        path = os.path.join(box, title.replace("/", "_"))
        with open(path, "wb") as f:
            for c in certs:
                f.write(c.public_bytes(serialization.Encoding.PEM))
            if key:
                f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        return path

    def workload(self, who, start=0, end=1):                    # the name of a workload, in the form of SPIFFE
        key = ec.generate_private_key(ec.SECP256R1())
        cert = self.sign(name(who), key.public_key(), x509.BasicConstraints(ca=False, path_length=None), f"spiffe://shop.internal/{who}", start, end)
        return self.save(f"{self.title.rfc4514_string()}-{who}-{end}", [cert], key)


def payments(ca, mine, allowed):
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=ca)
    ctx.load_cert_chain(mine)
    ctx.verify_mode = ssl.CERT_REQUIRED                         # without this line only the server shows a certificate
    door = socket.create_server(("127.0.0.1", PORT))
    while True:
        raw, _ = door.accept()
        try:
            with ctx.wrap_socket(raw, server_side=True) as s:
                who = dict(s.getpeercert()["subjectAltName"])["URI"]
                s.sendall(b"200 paid" if who in allowed else b"403 " + who.encode() + b" may not call payments")
        except (ssl.SSLError, ConnectionError):
            raw.close()


def call(ca, mine=None):
    ctx = ssl.create_default_context(cafile=ca)
    if mine:
        ctx.load_cert_chain(mine)
    try:
        with ctx.wrap_socket(socket.create_connection(("127.0.0.1", PORT), timeout=3), server_hostname="payments") as s:
            answer = s.recv(200).decode()
            return answer or "the line was closed"
    except (ssl.SSLError, ConnectionError) as e:
        text = str(e).upper()
        return "no line: " + ("a certificate is required" if "REQUIRED" in text else "expired" if "EXPIRED" in text else "unknown authority" if "UNKNOWN" in text else "certificate refused")


ours, foreign = Authority("shop-ca"), Authority("other-ca")
threading.Thread(target=payments, args=(ours.file, ours.workload("payments"), {"spiffe://shop.internal/orders"}), daemon=True).start()
print("orders:                 ", call(ours.file, ours.workload("orders")))
print("newsletter:             ", call(ours.file, ours.workload("newsletter")))
print("without a certificate:  ", call(ours.file))
print("from another authority: ", call(ours.file, foreign.workload("orders")))
print("yesterday's certificate:", call(ours.file, ours.workload("orders", start=-25, end=-24)))
