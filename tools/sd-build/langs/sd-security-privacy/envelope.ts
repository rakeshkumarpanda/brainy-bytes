//@note The encryption comes from the module node:crypto. It gives the seal of 16 bytes separately, so lock puts the random number, the text and the seal together.
// Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";

function lock(key: Buffer, text: Buffer, label: string): Buffer {
  //@ A fresh random number for each locking. With GCM, using one twice under the same key destroys the protection.
  const nonce = randomBytes(12);                             // never the same number twice for one key
  //@ The label is not secret, but it is sealed with the text.
  const cipher = createCipheriv("aes-256-gcm", key, nonce).setAAD(Buffer.from(label));
  return Buffer.concat([nonce, cipher.update(text), cipher.final(), cipher.getAuthTag()]);
}

function unlock(key: Buffer, box: Buffer, label: string): Buffer {
  const decipher = createDecipheriv("aes-256-gcm", key, box.subarray(0, 12), { authTagLength: 16 });
  decipher.setAAD(Buffer.from(label)).setAuthTag(box.subarray(-16));
  return Buffer.concat([decipher.update(box.subarray(12, -16)), decipher.final()]);      // final throws if the seal is wrong
}

type Wrapped = { version: number; box: Buffer };

/** Stands for a key service. The master keys are never given out. */
class Safe {
  private masters = new Map([[1, randomBytes(32)]]);
  private current = 1;
  readonly log: string[][] = [];

  private wrap(key: Buffer, label: string): Wrapped {
    return { version: this.current, box: lock(this.master(this.current), key, label) };
  }

  private master(version: number): Buffer {
    const key = this.masters.get(version);
    if (!key) throw new Error(`master key ${version} is gone`);
    return key;
  }

  newDataKey(label: string): { key: Buffer; wrapped: Wrapped } {
    const key = randomBytes(32);
    //@ The caller gets the key open for use at once, and locked for storing.
    return { key, wrapped: this.wrap(key, label) };
  }

  open({ version, box }: Wrapped, label: string, who: string): Buffer {
    //@ Every opening is written down with the name of the caller.
    this.log.push([who, label]);
    return unlock(this.master(version), box, label);
  }

  rotate(): void {
    this.masters.set(++this.current, randomBytes(32));
  }

  rewrap({ version, box }: Wrapped, label: string): Wrapped {
    //@ The small key is opened and locked again inside the safe.
    return this.wrap(unlock(this.master(version), box, label), label);
  }

  forget(version: number): void {
    this.masters.delete(version);
  }
}

type Row = { wrapped: Wrapped; box: Buffer };

const safe = new Safe(), table = new Map<string, Row>();

function save(name: string, text: string): void {            // the name ties the box to its place in the table
  const { key, wrapped } = safe.newDataKey(name);
  table.set(name, { wrapped, box: lock(key, Buffer.from(text), name) });
}

function read(name: string, who = "shop"): string {
  const { wrapped, box } = table.get(name)!;
  return unlock(safe.open(wrapped, name, who), box, name).toString();
}

save("asha", "12 Lake Road, Pune");
save("ben", "4 Hill Street, Leeds");
console.log("read by the app:   ", read("asha"));
const good = table.get("asha")!, other = table.get("ben")!;
console.log("seen by a thief:   ", good.box.includes("Lake") ? "the address is visible" : "only noise", `(${good.box.length} bytes)`);

//@ Two valid boxes change places.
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
  //@ Only the small keys pass through the safe. The data is not touched.
  table.set(name, { wrapped: safe.rewrap(wrapped, name), box });
}
//@ If anything still needed the old master key, it would now be lost.
safe.forget(1);                                              // the old master key is gone
const changed = [...table].some(([name, { box }]) => !box.equals(before.get(name)!));
console.log("new master key:    ", table.size, "small keys wrapped again, data changed:", changed);
console.log("still readable:    ", read("ben", "support desk"));
console.log("who opened what:   ", safe.log);
