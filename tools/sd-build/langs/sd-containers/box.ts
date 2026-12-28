//@note The program inside is this same file, started again with the word look. The walls come from the command unshare, as in Python.
// A container without Docker: one ordinary program, started behind walls that Linux itself offers.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { hostname } from "node:os";
import { fileURLToPath } from "node:url";

//@ The program inside. It only asks and prints.
function look(): void {
  //@ In Linux every process has a folder in /proc, so this lists all that can be seen.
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
  //@ We hide the real name of the build machine in the output.
  process.stdout.write(said.replaceAll(hostname(), "(the real name)"));
}

if (process.argv[2] === "look") {
  look();
} else {
  start("without walls");
  //@ New namespaces for the name, the process numbers, the files and the network.
  const walls = ["unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net"];
  //@ Inside we show the new network, give the box a name and then become the real program.
  const inside = 'mount -t sysfs none /sys; hostname tea-shop; exec "$@"';
  start("behind walls", ...walls, "sh", "-c", inside, "sh");
  console.log("outside, afterwards");
  //@ Outside, nothing has been renamed.
  console.log("   the name of the machine is unchanged:", hostname() !== "tea-shop");
}
