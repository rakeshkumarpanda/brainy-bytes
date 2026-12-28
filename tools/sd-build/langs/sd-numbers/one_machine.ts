//@note The work is done by two tools, pgbench and redis-benchmark. The program only starts them with execFileSync and reads their text, so the language makes no difference to the numbers.
//@varies The numbers depend on the processor and on what else runs on it.
// How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
// Everything runs on this one computer: the tools and the servers share its processor cores.
import { execFileSync } from "node:child_process";
import { availableParallelism } from "node:os";

//@ pgbench comes with Postgres. Set PGBENCH if it lives in another place on your computer.
const PGBENCH = process.env.PGBENCH ?? "/usr/lib/postgresql/16/bin/pgbench";
const REDIS_PORT = new URL(process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0").port;

function out(command: string, ...args: (string | number)[]): string {
  return execFileSync(command, args.map(String), { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
}

// The last digits are noise, so round to hundreds.
const nice = (n: number) => (Math.round(n / 100) * 100).toLocaleString("en-US").padStart(9);

const find = (text: string, name: string) => Number(text.match(new RegExp(`${name} = ([\\d.]+)`))?.[1]);

console.log("processor cores on this machine:", availableParallelism());
//@ Fill a table with 1,000,000 rows. All of it fits in memory.
out(PGBENCH, "-i", "-q", "-s", 10);
for (const clients of [1, 8, 32]) {
  //@ -S means only reads, one row by its key. -c is how many clients ask at the same time, -T is the length in seconds.
  const text = out(PGBENCH, "-S", "-M", "prepared", "-c", clients, "-j", 2, "-T", 5);
  const wait = find(text, "latency average").toFixed(2);
  console.log(`Postgres, ${String(clients).padStart(2)} clients ${nice(find(text, "tps"))} indexed reads a second, ${wait} ms each`);
}
for (const clients of [1, 50]) {
  //@ redis-benchmark comes with Redis and sends small GET requests.
  const text = out("redis-benchmark", "-p", REDIS_PORT, "-t", "get", "-n", 200_000, "-c", clients, "--csv");
  const rate = text.trim().split("\n").at(-1)!.split(",")[1].replaceAll('"', "");
  console.log(`Redis,    ${String(clients).padStart(2)} clients ${nice(Number(rate))} reads a second`);
}
