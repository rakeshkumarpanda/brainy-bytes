// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "passkey" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node passkey.ts (Node.js 22.18 or newer).

// A passkey in small: the device signs a random challenge together with the address of the page. The server keeps no secret.
import { generateKeyPairSync, randomBytes, sign, verify } from "node:crypto";
import type { KeyObject } from "node:crypto";

type Answer = { said: Buffer; signature: Buffer };

class Device {                                                  // the phone and its browser
  #keys = new Map<string, KeyObject>();

  register(site: string): KeyObject {
    const { publicKey, privateKey } = generateKeyPairSync("ec", { namedCurve: "prime256v1" });
    this.#keys.set(site, privateKey);
    return publicKey;                                           // only the public half leaves the device
  }

  sign(page: string, challenge: string): Answer | null {
    const key = this.#keys.get(page.replace("https://", ""));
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
