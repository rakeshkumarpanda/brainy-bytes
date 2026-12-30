//@note fork starts this file once more as a child process, and both sides can send each other messages. The method kill sends any signal, so SIGSTOP freezes the child and SIGCONT lets it go on. The clock process.hrtime counts from the start of the machine, so both processes read the same time.
// A program checks that it may work, is frozen by the operating system, and then works on without noticing.
import { type ChildProcess, fork } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";

const clock = () => Number(process.hrtime.bigint()) / 1e9;   // in seconds
const tell = (text: string) => process.send!(text);

/** May work until a moment on the shared clock. Checks first, then writes. */
function worker(until: number, careful: boolean): void {
  //@ The check. This clock counts on during a freeze.
  if (clock() < until) {
    tell("checked");
    const a = clock();
    //@ Stands for preparing the data. It keeps the processor busy for 0.3 seconds.
    while (clock() - a < 0.3);                         // prepares the write. The freeze happens in here
    const now = clock();
    //@ The second look, for the careful version only.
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
    //@ From here on, not a single instruction of the child is carried out.
    child.kill("SIGSTOP");                             // as a full garbage collection or a paused VM would do
    await sleep(1000 * freeze);
    //@ It goes on in the middle of the line where it stood.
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
