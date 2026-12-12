type Signals = Record<string, boolean>;
const WEIGHTS: Record<string, number> = { passkey: 40, compliant_device: 25, usual_location: 15, no_recent_failures: 20 };
const NEEDS: Record<string, number> = { wiki: 50, mail: 60, payroll: 85 };

function score(signals: Signals): number {
  return Object.entries(WEIGHTS).reduce((t, [k, w]) => t + (signals[k] ? w : 0), 0);
}

function decide(resource: string, signals: Signals): string {
  const s = score(signals);
  return `${resource.padEnd(8)} score ${String(s).padStart(3)} needs ${String(NEEDS[resource]).padStart(3)} -> ${s >= NEEDS[resource] ? "allow" : "step up or deny"}`;
}

const good: Signals = { passkey: true, compliant_device: true, usual_location: true, no_recent_failures: true };
const travel: Signals = { ...good, usual_location: false };
const burst: Signals = { passkey: false, compliant_device: true, usual_location: true, no_recent_failures: false };
console.log(decide("payroll", good));
console.log(decide("payroll", travel));
console.log(decide("wiki", burst));
