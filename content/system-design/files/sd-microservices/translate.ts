// 6.8 Monolith to microservices and back
// Program "translate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node translate.ts (Node.js 22.18 or newer).

// Two contexts use the same word, and an old system has words of its own. One place translates.
type Recipient = {               // what the shipping context calls a customer
  name: string;
  street: string;
  needsRamp: boolean;
};

type Payer = {                   // what the payment context calls a customer
  account: string;
  trusted: boolean;
};

const old = {                    // one row of the old system, exactly as it arrives
  K1: { NM1: "RAO", NM2: "Priya", STR: "Hill Road 4", FLG: "RX", KTO: "77-1", MAHN: 0 },
  K2: { NM1: "LEE", NM2: "Min", STR: "Lake View 9", FLG: "", KTO: "77-2", MAHN: 3 },
};
type Key = keyof typeof old;

const title = (word: string) => word[0].toUpperCase() + word.slice(1).toLowerCase();

/** The only place that knows the words of the old system. */
class OldCustomers {
  recipient(key: Key): Recipient {
    const r = old[key];
    return { name: `${r.NM2} ${title(r.NM1)}`, street: r.STR, needsRamp: r.FLG.includes("R") };
  }

  payer(key: Key): Payer {
    const r = old[key];
    return { account: r.KTO, trusted: r.MAHN < 2 };
  }
}

const door = new OldCustomers();
for (const key of Object.keys(old) as Key[]) {
  console.log(door.recipient(key));
  console.log("  ", door.payer(key));
}
