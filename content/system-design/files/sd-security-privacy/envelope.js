// 7.8 Security and privacy architecture
// Program "envelope" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node envelope.js (Node.js 22 or newer).

// Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";

function lock(key, text, label) {
  const nonce = randomBytes(12);                             // never the same number twice for one key
  const cipher = createCipheriv("aes-256-gcm", key, nonce).setAAD(Buffer.from(label));
  return Buffer.concat([nonce, cipher.update(text), cipher.final(), cipher.getAuthTag()]);
}

function unlock(key, box, label) {
  const decipher = createDecipheriv("aes-256-gcm", key, box.subarray(0, 12), { authTagLength: 16 });
  decipher.setAAD(Buffer.from(label)).setAuthTag(box.subarray(-16));
  return Buffer.concat([decipher.update(box.subarray(12, -16)), decipher.final()]);      // final throws if the seal is wrong
}

/** Stands for a key service. The master keys are never given out. */
class Safe {
  masters = new Map([[1, randomBytes(32)]]);
  current = 1;
  log = [];

  wrap(key, label) {
    return { version: this.current, box: lock(this.master(this.current), key, label) };
  }

  master(version) {
    const key = this.masters.get(version);
    if (!key) throw new Error(`master key ${version} is gone`);
    return key;
  }

  newDataKey(label) {
    const key = randomBytes(32);
    return { key, wrapped: this.wrap(key, label) };
  }

  open({ version, box }, label, who) {
    this.log.push([who, label]);
    return unlock(this.master(version), box, label);
  }

  rotate() {
    this.masters.set(++this.current, randomBytes(32));
  }

  rewrap({ version, box }, label) {
    return this.wrap(unlock(this.master(version), box, label), label);
  }

  forget(version) {
    this.masters.delete(version);
  }
}

const safe = new Safe(), table = new Map();

function save(name, text) {            // the name ties the box to its place in the table
  const { key, wrapped } = safe.newDataKey(name);
  table.set(name, { wrapped, box: lock(key, Buffer.from(text), name) });
}

function read(name, who = "shop") {
  const { wrapped, box } = table.get(name);
  return unlock(safe.open(wrapped, name, who), box, name).toString();
}

save("asha", "12 Lake Road, Pune");
save("ben", "4 Hill Street, Leeds");
console.log("read by the app:   ", read("asha"));
const good = table.get("asha"), other = table.get("ben");
console.log("seen by a thief:   ", good.box.includes("Lake") ? "the address is visible" : "only noise", `(${good.box.length} bytes)`);

table.set("asha", other);                                    // somebody with write access swaps two rows
try {
  console.log("after a swap:      ", read("asha"));
} catch {
  console.log("after a swap:       refused, the box does not belong to this row");
}
table.set("asha", good);

for (let i = 0; i < 1000; i++) save(`customer ${i}`, "x".repeat(5000));
const before = new Map([...table].map(([name, row]) => [name, row.box]));
safe.rotate();
for (const [name, { wrapped, box }] of table) {
  table.set(name, { wrapped: safe.rewrap(wrapped, name), box });
}
safe.forget(1);                                              // the old master key is gone
const changed = [...table].some(([name, { box }]) => !box.equals(before.get(name)));
console.log("new master key:    ", table.size, "small keys wrapped again, data changed:", changed);
console.log("still readable:    ", read("ben", "support desk"));
console.log("who opened what:   ", safe.log);
