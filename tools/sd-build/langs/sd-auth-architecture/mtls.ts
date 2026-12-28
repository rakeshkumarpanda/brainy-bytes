//@note Node.js can check certificates, but it cannot make them, so they come from the package @peculiar/x509. Node.js looks at the papers of the caller at the end of the handshake and then cuts the line without a word. So the client only sees a closed line, and the program asks the server for the reason.
// Mutual TLS: both sides show a certificate, and the service lets in only the callers on its list. Certificates live one hour.
import "reflect-metadata";
import { once } from "node:events";
import { connect, createServer } from "node:tls";
import type { TLSSocket } from "node:tls";
import { BasicConstraintsExtension, KeyUsageFlags, KeyUsagesExtension, PemConverter, SubjectAlternativeNameExtension, X509CertificateGenerator } from "@peculiar/x509";
import type { X509Certificate } from "@peculiar/x509";

type Papers = { cert: string; key: string };

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const EC = { name: "ECDSA", namedCurve: "P-256", hash: "SHA-256" };
const newKeys = () => crypto.subtle.generateKey(EC, true, ["sign", "verify"]);
const hour = (hours: number) => new Date(Date.now() + hours * 3_600_000);

class Authority {
  #keys: CryptoKeyPair;
  #cert: X509Certificate;

  constructor(keys: CryptoKeyPair, cert: X509Certificate) {
    this.#keys = keys;
    this.#cert = cert;
  }

  static async create(title: string): Promise<Authority> {
    const keys = await newKeys();
    const extensions = [new BasicConstraintsExtension(true, 0, true), new KeyUsagesExtension(KeyUsageFlags.keyCertSign | KeyUsageFlags.cRLSign, true)];
    const cert = await X509CertificateGenerator.createSelfSigned({ name: `CN=${title}`, keys, signingAlgorithm: EC, notAfter: hour(24), extensions });
    return new Authority(keys, cert);
  }

  get pem(): string {
    return this.#cert.toString("pem");
  }

  async workload(who: string, start = 0, end = 1): Promise<Papers> {        // the name of a workload, in the form of SPIFFE
    const keys = await newKeys();
    const cert = await X509CertificateGenerator.create({
      subject: `CN=${who}`, issuer: this.#cert.subject, notBefore: hour(start - 1 / 60), notAfter: hour(end),
      publicKey: keys.publicKey, signingKey: this.#keys.privateKey, signingAlgorithm: EC,
      //@ The name of the program is written into the certificate as an address.
      extensions: [new SubjectAlternativeNameExtension([{ type: "url", value: `spiffe://shop.internal/${who}` }, { type: "dns", value: who }])],
    });
    const key = await crypto.subtle.exportKey("pkcs8", keys.privateKey);
    return { cert: cert.toString("pem"), key: PemConverter.encode(key, "PRIVATE KEY") };
  }
}

let reason = "";                                                // why the last caller got no line

function payments(ca: string, mine: Papers, allowed: Set<string>) {
  //@ This one setting makes TLS mutual. Without it, the caller stays unknown.
  const options = { ca, ...mine, requestCert: true, rejectUnauthorized: true };       // without requestCert only the server shows a certificate
  const door = createServer(options, (socket) => {
    const who = /URI:([^,]+)/.exec(socket.getPeerCertificate().subjectaltname ?? "")?.[1] ?? "";
    //@ After the papers have been checked, the list decides.
    socket.end(allowed.has(who) ? "200 paid" : `403 ${who} may not call payments`);
  });
  door.on("tlsClientError", (error: Error & { code?: string }, socket: TLSSocket) => {
    reason = String(socket.authorizationError ?? error.code);
  });
  return door.listen(PORT, "127.0.0.1");
}

async function call(ca: string, mine?: Papers): Promise<string> {
  try {
    let answer = "";
    for await (const part of connect({ port: PORT, host: "127.0.0.1", servername: "payments", ca, ...mine })) answer += part;
    if (answer) return answer;
  } catch {
    // the server sent an alarm in place of an answer
  }
  if (reason.includes("RETURN_A_CERTIFICATE")) return "no line: a certificate is required";
  return "no line: " + (reason === "CERT_HAS_EXPIRED" ? "expired" : reason === "UNABLE_TO_VERIFY_LEAF_SIGNATURE" ? "unknown authority" : "certificate refused");
}

const ours = await Authority.create("shop-ca"), foreign = await Authority.create("other-ca");
const door = payments(ours.pem, await ours.workload("payments"), new Set(["spiffe://shop.internal/orders"]));
await once(door, "listening");
console.log("orders:                 ", await call(ours.pem, await ours.workload("orders")));
console.log("newsletter:             ", await call(ours.pem, await ours.workload("newsletter")));
console.log("without a certificate:  ", await call(ours.pem));
//@ The same name, issued by an office that we do not trust.
console.log("from another authority: ", await call(ours.pem, await foreign.workload("orders")));
//@ A certificate whose hour was yesterday.
console.log("yesterday's certificate:", await call(ours.pem, await ours.workload("orders", -25, -24)));
door.close();
