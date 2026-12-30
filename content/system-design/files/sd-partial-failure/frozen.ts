// 4.1 The trouble with distributed systems
// Program "frozen" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node frozen.ts (Node.js 22.18 or newer).

// A program checks that it may work, is frozen by the operating system, and then works on without noticing.
import { type ChildProcess, fork } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";

const clock = () => Number(process.hrtime.bigint()) / 1e9;   // in seconds
const tell = (text: string) => process.send!(text);

/** May work until a moment on the shared clock. Checks first, then writes. */
function worker(until: number, careful: boolean): void {
  if (clock() < until) {
    tell("checked");
    const a = clock();
    while (clock() - a < 0.3);                         // prepares the write. The freeze happens in here
    const now = clock();
    if (careful && now >= until) {
      tell(`checked once more, ${(now - until).toFixed(1)} s too late, and did not write`);
    } else {
      const late = now - until;
      tell(late > 0 ? `wrote ${late.toFixed(1)} s after its right had ended` : "wrote in time");
    }
  }
}

async function hear(child: ChildProcess): Promise<string> {
  const [text] = await once(child, "message");
  return text;
}

async function trial(freeze: number, careful: boolean): Promise<string> {
  const child = fork(import.meta.filename, ["worker"]);
  await hear(child);                                   // it has started
  child.send({ until: clock() + 1.0, careful });       // the right lasts one second
  await hear(child);                                   // it has checked
  const said = hear(child);
  if (freeze > 0) {
    child.kill("SIGSTOP");                             // as a full garbage collection or a paused VM would do
    await sleep(1000 * freeze);
    child.kill("SIGCONT");
  }
  return said;
}

if (process.argv[2] === "worker") {
  tell("started");
  const [task] = await once(process, "message");
  worker(task.until, task.careful);
  process.disconnect!();
} else {
  console.log("not frozen:             ", await trial(0, false));
  console.log("frozen for 2 s:         ", await trial(2, false));
  console.log("frozen, checks again:   ", await trial(2, true));
}
