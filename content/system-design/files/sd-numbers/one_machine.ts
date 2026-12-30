// 1.3 Latency numbers, percentiles and estimation
// Program "one_machine" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node one_machine.ts (Node.js 22.18 or newer).

// How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
// Everything runs on this one computer: the tools and the servers share its processor cores.
import { execFileSync } from "node:child_process";
import { availableParallelism } from "node:os";

const PGBENCH = process.env.PGBENCH ?? "/usr/lib/postgresql/16/bin/pgbench";
const REDIS_PORT = new URL(process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0").port;

function out(command: string, ...args: (string | number)[]): string {
  return execFileSync(command, args.map(String), { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
}

// The last digits are noise, so round to hundreds.
const nice = (n: number) => (Math.round(n / 100) * 100).toLocaleString("en-US").padStart(9);

const find = (text: string, name: string) => Number(text.match(new RegExp(`${name} = ([\\d.]+)`))?.[1]);

console.log("processor cores on this machine:", availableParallelism());
out(PGBENCH, "-i", "-q", "-s", 10);
for (const clients of [1, 8, 32]) {
  const text = out(PGBENCH, "-S", "-M", "prepared", "-c", clients, "-j", 2, "-T", 5);
  const wait = find(text, "latency average").toFixed(2);
  console.log(`Postgres, ${String(clients).padStart(2)} clients ${nice(find(text, "tps"))} indexed reads a second, ${wait} ms each`);
}
for (const clients of [1, 50]) {
  const text = out("redis-benchmark", "-p", REDIS_PORT, "-t", "get", "-n", 200_000, "-c", clients, "--csv");
  const rate = text.trim().split("\n").at(-1)!.split(",")[1].replaceAll('"', "");
  console.log(`Redis,    ${String(clients).padStart(2)} clients ${nice(Number(rate))} reads a second`);
}
