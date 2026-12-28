//@note The hash and the signature come from the module node:crypto.
// The live system accepts an image only with a signed note that names exactly this image, this source and our build server.
import { createHash, generateKeyPairSync, type KeyObject, sign, verify } from "node:crypto";

const finger = (data: Buffer | string): string => createHash("sha256").update(data).digest("hex");

//@ The lock file: the content that we have once looked at.
const LOCK = new Map([["tea-lib 2.1", finger("def brew(): return 'tea'")]]);      // written when we last read this library
//@ In real life this key lives in a key service, and nobody can read it, not even the build.
const { privateKey: buildKey, publicKey: trusted } = generateKeyPairSync("ed25519");
// only the build server has buildKey, and the live system knows the other half

type Delivery = { image: Buffer; note: Buffer; signature: Buffer };

function build(source: string, libraries: Map<string, string>, key: KeyObject = buildKey): Delivery {
  //@ Before anything is built, the ingredients are compared.
  for (const [name, content] of libraries) {
    if (LOCK.get(name) !== finger(content)) throw new Error(`library ${name} has another fingerprint than the list`);
  }
  const image = Buffer.from([source, ...libraries.values()].join("\n"));
  //@ What was built, from which source, by whom.
  const note = Buffer.from(JSON.stringify({ image: finger(image), repository: "tea-shop", branch: "main", builder: "build-server" }));
  return { image, note, signature: sign(null, note, key) };
}

function admit({ image, note, signature }: Delivery): string {
  //@ First: is the note itself genuine.
  if (!verify(null, note, trusted, signature)) return "refused: the note was not signed by our build server";
  const says = JSON.parse(note.toString());
  //@ Then: does it belong to exactly this image.
  if (says.image !== finger(image)) return "refused: the note belongs to another image";
  //@ Last: do we want programs from this source.
  if (says.repository !== "tea-shop" || says.branch !== "main") return "refused: built from another source";
  return "started";
}

const library = new Map([["tea-lib 2.1", "def brew(): return 'tea'"]]);
const ours = build("print(brew())", library);
console.log("our image:              ", admit(ours));
const changed = Buffer.concat([ours.image, Buffer.from("\nprint('hello')")]);
console.log("changed in the registry:", admit({ ...ours, image: changed }));
const laptop = generateKeyPairSync("ed25519").privateKey;
console.log("built on a laptop:      ", admit(build("print(brew())", library, laptop)));
//@ The changed note no longer fits the signature.
const edited = Buffer.from(ours.note.toString().replace(finger(ours.image), finger(changed)));
console.log("note edited by hand:    ", admit({ ...ours, image: changed, note: edited }));
try {
  build("print(brew())", new Map([["tea-lib 2.1", "def brew(): return 'tea with a surprise'"]]));
} catch (e) {
  console.log("library replaced:        build stopped,", (e as Error).message);
}
