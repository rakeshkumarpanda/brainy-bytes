//@note The module node:crypto knows the curve P-256 under its older name prime256v1, so no package is needed. In a real browser navigator.credentials does the part of the device, and the package @simplewebauthn/server does the part of the server.
// A passkey in small: the device signs a random challenge together with the address of the page. The server keeps no secret.
import { generateKeyPairSync, randomBytes, sign, verify } from "node:crypto";
import type { KeyObject } from "node:crypto";

type Answer = { said: Buffer; signature: Buffer };

class Device {                                                  // the phone and its browser
  #keys = new Map<string, KeyObject>();

  register(site: string): KeyObject {
    const { publicKey, privateKey } = generateKeyPairSync("ec", { namedCurve: "prime256v1" });
    this.#keys.set(site, privateKey);
    //@ The server gets only the public half. A stolen table of public keys opens nothing.
    return publicKey;                                           // only the public half leaves the device
  }

  sign(page: string, challenge: string): Answer | null {
    const key = this.#keys.get(page.replace("https://", ""));
    //@ The browser compares the address, not the tired human.
    if (!key) return null;                                      // there is no key for this address
    const said = Buffer.from(JSON.stringify({ challenge, origin: page }));
    return { said, signature: sign("sha256", said, key) };
  }
}

class Server {
  page = "https://shop.example";
  publicKeys = new Map<string, KeyObject>();
  #open = new Set<string>();

  challenge(): string {
    const c = randomBytes(16).toString("hex");
    this.#open.add(c);
    return c;
  }

  login(name: string, answer: Answer | null): string {
    if (answer === null) return "no key for this page";
    const key = this.publicKeys.get(name);
    if (!key || !verify("sha256", answer.said, key, answer.signature)) return "refused: signature";
    const said: { challenge: string; origin: string } = JSON.parse(answer.said.toString());
    if (said.origin !== this.page) return "refused: signed for " + said.origin;
    //@ A challenge is good for one login.
    if (!this.#open.delete(said.challenge)) return "refused: challenge unknown or used";
    return "welcome " + name;
  }
}

const shop = new Server(), phone = new Device(), other = new Device();
shop.publicKeys.set("asha", phone.register("shop.example"));
other.register("shop.example");

const answer = phone.sign("https://shop.example", shop.challenge());
console.log("her phone:                 ", shop.login("asha", answer));
console.log("the same answer once more: ", shop.login("asha", answer));
console.log("another phone:             ", shop.login("asha", other.sign("https://shop.example", shop.challenge())));
console.log("on a page that looks alike:", shop.login("asha", phone.sign("https://sh0p.example", shop.challenge())));
