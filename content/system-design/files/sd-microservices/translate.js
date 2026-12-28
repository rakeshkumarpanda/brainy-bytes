// 6.8 Monolith to microservices and back
// Program "translate" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node translate.js (Node.js 22 or newer).

// Two contexts use the same word, and an old system has words of its own. One place translates.

const old = {                    // one row of the old system, exactly as it arrives
  K1: { NM1: "RAO", NM2: "Priya", STR: "Hill Road 4", FLG: "RX", KTO: "77-1", MAHN: 0 },
  K2: { NM1: "LEE", NM2: "Min", STR: "Lake View 9", FLG: "", KTO: "77-2", MAHN: 3 },
};

const title = (word) => word[0].toUpperCase() + word.slice(1).toLowerCase();

/** The only place that knows the words of the old system. */
class OldCustomers {
  recipient(key) {
    const r = old[key];
    return { name: `${r.NM2} ${title(r.NM1)}`, street: r.STR, needsRamp: r.FLG.includes("R") };
  }

  payer(key) {
    const r = old[key];
    return { account: r.KTO, trusted: r.MAHN < 2 };
  }
}

const door = new OldCustomers();
for (const key of Object.keys(old) ) {
  console.log(door.recipient(key));
  console.log("  ", door.payer(key));
}
