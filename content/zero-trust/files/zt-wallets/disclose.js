const b64u = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const enc = new TextEncoder();

const salt = "2GLC42sKQveCfGfryNRN9w";
const disclosure = b64u(enc.encode(JSON.stringify([salt, "age_over_18", true])));
const digest = b64u(new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(disclosure))));
console.log("disclosure:", disclosure);
console.log("digest    :", digest);
console.log("in signed list:", [digest, "some-other-hash"].includes(digest) ? "True" : "False");
