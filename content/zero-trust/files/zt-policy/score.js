const WEIGHTS = { passkey: 40, compliant_device: 25, usual_location: 15, no_recent_failures: 20 };
const NEEDS = { wiki: 50, mail: 60, payroll: 85 };

function score(signals) {
  return Object.entries(WEIGHTS).reduce((t, [k, w]) => t + (signals[k] ? w : 0), 0);
}

function decide(resource, signals) {
  const s = score(signals);
  return `${resource.padEnd(8)} score ${String(s).padStart(3)} needs ${String(NEEDS[resource]).padStart(3)} -> ${s >= NEEDS[resource] ? "allow" : "step up or deny"}`;
}

const good = { passkey: true, compliant_device: true, usual_location: true, no_recent_failures: true };
const travel = { ...good, usual_location: false };
const burst = { passkey: false, compliant_device: true, usual_location: true, no_recent_failures: false };
console.log(decide("payroll", good));
console.log(decide("payroll", travel));
console.log(decide("wiki", burst));
