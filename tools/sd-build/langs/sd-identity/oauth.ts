//@note The class URLSearchParams writes and reads the text of a form, and the option redirect: "manual" keeps fetch from following the redirect. In a project take the package openid-client for the print shop, and a ready login server such as Keycloak for the other side.
// OAuth 2.0 with PKCE. A print shop wants to read Asha's photos, and it never sees her password.
import { createHash, randomBytes } from "node:crypto";
import { once } from "node:events";
import { createServer } from "node:http";
import type { IncomingMessage, ServerResponse } from "node:http";
import { text } from "node:stream/consumers";

type Grant = { user: string; scope: string; alive: boolean };
type Code = { client: string; uri: string; challenge: string; used: boolean; grant: Grant };
type Form = Record<string, string>;

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const BACK = "https://print.example/back";
const clients = new Map([["print-shop", { redirectUris: [BACK], scopes: ["photos.read"] }]]);
const codes = new Map<string, Code>();                          // what the login server remembers
const access = new Map<string, Grant>();
const refresh = new Map<string, { grant: Grant; used: boolean }>();

const randomToken = (size: number) => randomBytes(size).toString("base64url");
const s256 = (text: string) => createHash("sha256").update(text).digest("base64url");
const parse = (form: string): Form => Object.fromEntries(new URLSearchParams(form));

function newTokens(grant: Grant): object {
  const a = randomToken(24), f = randomToken(24);
  access.set(a, grant);
  refresh.set(f, { grant, used: false });
  return { access_token: a, token_type: "Bearer", expires_in: 600, refresh_token: f, scope: grant.scope };
}

function say(answer: ServerResponse, status: number, body: object): void {
  answer.writeHead(status).end(JSON.stringify(body));
}

function authorize(q: Form, answer: ServerResponse): void {     // the browser of Asha comes here, she is logged in and says yes
  const client = clients.get(q.client_id);
  //@ Compare the whole text. When it is wrong, do not redirect at all, but show an error.
  if (!client || !client.redirectUris.includes(q.redirect_uri)) {
    return say(answer, 400, { error: "unknown address, no redirect" });
  }
  const code = randomToken(24);
  codes.set(code, {
    //@ The fingerprint is stored beside the code.
    client: q.client_id, uri: q.redirect_uri, challenge: q.code_challenge, used: false,
    grant: { user: "asha", scope: q.scope, alive: true },
  });
  answer.writeHead(302, { Location: `${q.redirect_uri}?${new URLSearchParams({ code, state: q.state })}` }).end();
}

function photos(request: IncomingMessage, answer: ServerResponse): void {   // the photo server
  const grant = access.get((request.headers.authorization ?? "").replace("Bearer ", ""));
  if (!grant?.alive) return say(answer, 401, { error: "invalid_token" });
  if (request.url === "/photos" && grant.scope.split(" ").includes("photos.read")) {
    return say(answer, 200, { "photos of": grant.user, files: 3 });
  }
  say(answer, 403, { error: "insufficient_scope" });
}

function token(q: Form, answer: ServerResponse): void {         // called by the server of the print shop
  if (q.grant_type === "authorization_code") {
    const c = codes.get(q.code);
    //@ Two people have the same code. We do not know which one is honest, so both lose.
    if (c?.used) {
      c.grant.alive = false;                                    // a code came twice: somebody has a copy, so end everything
      return say(answer, 400, { error: "invalid_grant", why: "code used twice" });
    }
    //@ This is all of PKCE.
    if (!c || c.client !== q.client_id || c.uri !== q.redirect_uri || s256(q.code_verifier) !== c.challenge) {
      return say(answer, 400, { error: "invalid_grant", why: "wrong verifier" });
    }
    c.used = true;
    return say(answer, 200, newTokens(c.grant));
  }
  const f = refresh.get(q.refresh_token);
  if (!f || f.used || !f.grant.alive) {
    if (f) f.grant.alive = false;
    return say(answer, 400, { error: "invalid_grant", why: "refresh token used twice" });
  }
  //@ A refresh token works once and is replaced by a new one. This is called rotation.
  f.used = true;
  say(answer, 200, newTokens(f.grant));
}

const server = createServer(async (request, answer) => {
  const [path, query = ""] = (request.url ?? "").split("?");
  if (path === "/authorize") authorize(parse(query), answer);
  else if (path === "/token") token(parse(await text(request)), answer);
  else photos(request, answer);
});

async function call(method: string, path: string, form?: Form, token?: string): Promise<[status: number, body: string]> {
  const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, {
    method,
    body: form && new URLSearchParams(form),
    headers: { connection: "close", ...(token && { authorization: `Bearer ${token}` }) },
    redirect: "manual",
  });
  return [answer.status, await answer.text() || (answer.headers.get("location") ?? "")];
}

async function begin(uri = BACK) {                              // the print shop sends the browser away
  const verifier = randomToken(32), state = randomToken(16);
  const question = new URLSearchParams({
    response_type: "code", client_id: "print-shop", redirect_uri: uri,
    scope: "photos.read", state, code_challenge: s256(verifier), code_challenge_method: "S256",
  });
  const [status, to] = await call("GET", `/authorize?${question}`);
  if (status !== 302) return { status, error: to, code: "", verifier };
  const back = parse(new URL(to).search);
  //@ The return belongs to our journey.
  if (back.state !== state) throw new Error("this answer belongs to the question of another browser");
  return { status, code: back.code, verifier };
}

function swap(code: string, verifier: string) {
  return call("POST", "/token", {
    grant_type: "authorization_code", code, code_verifier: verifier, client_id: "print-shop", redirect_uri: BACK,
  });
}

await once(server.listen(PORT, "127.0.0.1"), "listening");
console.log("the example of RFC 7636:", s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"));
const first = await begin();
console.log("1 back in the browser:  ", first.status, "with a code of", first.code.length, "characters");
let [status, body] = await swap(first.code, first.verifier);
const t = JSON.parse(body);
console.log("2 code for tokens:      ", status, `[${Object.keys(t).sort().join(", ")}]`);
console.log("3 the photos:           ", ...await call("GET", "/photos", undefined, t.access_token));
console.log("  the mails:            ", ...await call("GET", "/mails", undefined, t.access_token));
[status, body] = await call("POST", "/token", { grant_type: "refresh_token", refresh_token: t.refresh_token });
const t2 = JSON.parse(body);
console.log("4 a fresh pair:         ", status, "| new refresh token:", t2.refresh_token !== t.refresh_token);
console.log("  the old one again:    ", ...await call("POST", "/token", { grant_type: "refresh_token", refresh_token: t.refresh_token }));
console.log("  the photos now:       ", ...await call("GET", "/photos", undefined, t2.access_token));
const second = await begin();
console.log("stolen code, no verifier:", ...await swap(second.code, randomToken(32)));
const foreign = await begin("https://evil.example/back");
console.log("a foreign address:       ", foreign.status, foreign.error);
server.close();
