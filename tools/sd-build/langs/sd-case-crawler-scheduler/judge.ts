//@note The strange programs are written in JavaScript, and node runs them. Node.js cannot set limits for a new process, so a tiny shell sets them with ulimit and then turns itself into the strange program with exec. Node.js reserves many addresses at its start, so the limit for the memory is 1.5 GB here and not 512 MB.
// A tiny judge: run small programs of strangers with limits and compare their output. Linux or macOS, for learning only.
import { spawnSync } from "node:child_process";
import { closeSync, mkdtempSync, openSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

//@ One second of work, three seconds on the clock.
const CPU = 1, WALL = 3, MEMORY = 1536 * 1024, OUTPUT = 100 * 1024;      // seconds of work, seconds on the clock, kilobytes, bytes

const SENT = {
  "right": "const n = Number(require('fs').readFileSync(0)); console.log(n * (n + 1) / 2)",
  "wrong": "const n = Number(require('fs').readFileSync(0)); console.log(Math.floor(n * n / 2))",
  "never ends": "for (;;);",
  "sleeps": "setTimeout(() => {}, 60_000)",
  "too hungry": "const x = new Uint8Array(2 * 1024 ** 3); console.log(x.length)",
  "crashes": "JSON.parse('{')",
  "talks too much": "for (;;) console.log('la'.repeat(1000))",
};
const TESTS = [["10", "55"], ["1", "1"]];

//@ Set in the new process, so the limits hold for the stranger and not for us. A file may have 200 blocks of 512 bytes.
const LIMITS = `ulimit -t ${CPU}; ulimit -v ${MEMORY}; ulimit -f ${OUTPUT / 512}; exec "$0" -e "$1"`;

function judge(program: string): string {
  for (const [given, wanted] of TESTS) {
    const room = mkdtempSync(join(tmpdir(), "judge-"));
    const out = openSync(join(room, "out"), "w");
    //@ The clock on the wall is watched from outside.
    const p = spawnSync("sh", ["-c", LIMITS, process.execPath, program],
      { input: given, stdio: ["pipe", out, "pipe"], cwd: room, env: {}, timeout: WALL * 1000, killSignal: "SIGKILL" });
    closeSync(out);
    const said = readFileSync(join(room, "out"), "utf8");
    rmSync(room, { recursive: true });
    if (p.error) return "time on the clock is over";                    // spawnSync gives the error ETIMEDOUT
    if (said.length >= OUTPUT) return "too much output";                 // first, because an endless talker also works too long
    //@ The system ended the process because the work took too long.
    if (p.signal === "SIGKILL" || p.signal === "SIGXCPU") return "time of the processor is over";
    if (String(p.stderr).includes("allocation failed")) return "memory is over";
    if (p.status !== 0) return "stopped with an error";
    //@ Compare only after all limits are checked.
    if (said.trim() !== wanted) return `wrong answer for ${given}`;
  }
  return "accepted";
}

const start = performance.now();
for (const [name, program] of Object.entries(SENT)) console.log(name.padEnd(15), judge(program));
console.log("the judge itself is still alive:", performance.now() - start < 30_000);
