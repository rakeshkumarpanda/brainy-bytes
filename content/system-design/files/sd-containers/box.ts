// 7.6 Containers and Kubernetes from zero
// Program "box" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node box.ts (Node.js 22.18 or newer).

// A container without Docker: one ordinary program, started behind walls that Linux itself offers.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { hostname } from "node:os";
import { fileURLToPath } from "node:url";

function look(): void {
  const numbers = readdirSync("/proc").filter(name => /^\d+$/.test(name));
  const names = numbers.map(p => readFileSync(`/proc/${p}/comm`, "utf8").trim());
  console.log("   my name for this machine:", hostname());
  console.log("   my process number:", process.pid, " programs I can see:", names.length > 9 ? names.length : names);
  console.log("   network cards:", readdirSync("/sys/class/net").sort());
}

function start(title: string, ...walls: string[]): void {
  console.log(title);
  const [command, ...rest] = [...walls, process.execPath, fileURLToPath(import.meta.url), "look"];
  const said = execFileSync(command, rest, { encoding: "utf8" });
  process.stdout.write(said.replaceAll(hostname(), "(the real name)"));
}

if (process.argv[2] === "look") {
  look();
} else {
  start("without walls");
  const walls = ["unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net"];
  const inside = 'mount -t sysfs none /sys; hostname tea-shop; exec "$@"';
  start("behind walls", ...walls, "sh", "-c", inside, "sh");
  console.log("outside, afterwards");
  console.log("   the name of the machine is unchanged:", hostname() !== "tea-shop");
}
