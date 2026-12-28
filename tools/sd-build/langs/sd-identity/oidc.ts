//@note The module node:crypto makes RSA keys and signatures, so no package is needed. A Map takes a text as its key, so issuer and number of the person are joined to one text. In a project take the package openid-client or jose.
// OpenID Connect: the login server signs an ID token, and the shop checks every part of it before it believes a word.
import { generateKeyPairSync, randomBytes, sign, verify } from "node:crypto";
import type { KeyObject } from "node:crypto";

type Claims = { iss: string; aud: string; sub: string; email: string; email_verified: boolean; iat: number; exp: number; nonce?: string };

const ISSUER = "https://login.example", CLIENT = "tea-shop", NOW = 1_000_000;

const b64 = (value: object) => Buffer.from(JSON.stringify(value)).toString("base64url");
const unb64 = (text: string) => JSON.parse(Buffer.from(text, "base64url").toString());

class LoginServer {
  #keys = new Map<string, { publicKey: KeyObject; privateKey: KeyObject }>();
  #current = "";

  constructor() {
    this.rotate("2026-11");
  }

  rotate(kid: string): void {
    this.#keys.set(kid, generateKeyPairSync("rsa", { modulusLength: 2048 }));
    this.#current = kid;
  }

  //@ Public keys at a public address. In real life this is a JSON document.
  jwks(): Map<string, KeyObject> {                              // a public address, everybody may read it
    return new Map([...this.#keys].map(([kid, pair]) => [kid, pair.publicKey]));
  }

  idToken(changes: Partial<Claims>): string {
    const claims: Claims = {
      iss: ISSUER, aud: CLIENT, sub: "u-81723", email: "asha@mail.example", email_verified: true, iat: NOW, exp: NOW + 300, ...changes,
    };
    const body = b64({ alg: "RS256", kid: this.#current }) + "." + b64(claims);
    return body + "." + sign("sha256", Buffer.from(body), this.#keys.get(this.#current)!.privateKey).toString("base64url");
  }
}

class Shop {
  #login: LoginServer;
  #known = new Map<string, KeyObject>();
  #accounts = new Map<string, number>();
  fetched = 0;

  constructor(login: LoginServer) {
    this.#login = login;
  }

  key(kid: string): KeyObject | undefined {
    //@ This is how a change of keys arrives at the shop without anybody typing anything.
    if (!this.#known.has(kid)) {                                // an unknown key: look once at the address of the issuer
      this.#known = this.#login.jwks();
      this.fetched++;
    }
    return this.#known.get(kid);
  }

  enter(token: string, nonce: string): string {
    const [first, second, sig] = token.split(".");
    const head = unb64(first), payload: Claims = unb64(second);
    const key = this.key(head.kid);
    if (head.alg !== "RS256" || !key) return "refused: method or key";
    if (!verify("sha256", Buffer.from(`${first}.${second}`), key, Buffer.from(sig, "base64url"))) return "refused: signature";
    if (payload.iss !== ISSUER) return "refused: issuer";
    //@ The question that access tokens could not answer.
    if (payload.aud !== CLIENT) return "refused: made for " + payload.aud;
    if (NOW >= payload.exp) return "refused: too old";
    //@ The token must belong to the journey that this browser has begun.
    if (payload.nonce !== nonce) return "refused: belongs to another login";
    //@ The one key that stays the same.
    const who = `${payload.iss} ${payload.sub}`;                // this pair is the person, not the mail address
    const old = this.#accounts.get(who);
    if (old) return `account ${old}`;
    this.#accounts.set(who, this.#accounts.size + 1);
    return `account ${this.#accounts.size} (new)`;
  }
}

const login = new LoginServer();
const shop = new Shop(login);
const nonce = randomBytes(16).toString("base64url");
console.log("first visit:           ", shop.enter(login.idToken({ nonce }), nonce));
console.log("new mail address:      ", shop.enter(login.idToken({ nonce, email: "asha.new@mail.example" }), nonce));
console.log("same mail, other person:", shop.enter(login.idToken({ nonce, sub: "u-99001" }), nonce));
console.log("made for another shop: ", shop.enter(login.idToken({ nonce, aud: "photo-app" }), nonce));
console.log("another login attempt: ", shop.enter(login.idToken({ nonce: "somebody-elses" }), nonce));
console.log("yesterday:             ", shop.enter(login.idToken({ nonce, exp: NOW - 86400 }), nonce));
login.rotate("2026-12");
console.log("after a key change:    ", shop.enter(login.idToken({ nonce }), nonce), "| keys fetched", shop.fetched, "times");
const fake = new LoginServer();
console.log("signed by somebody else:", shop.enter(fake.idToken({ nonce }), nonce));
