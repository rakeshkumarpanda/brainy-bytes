// 5.1 Logs, Kafka and brokers
// Program "brokers" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node brokers.ts (Node.js 22.18 or newer).

// Starts and stops a small family of Kafka servers on this machine.
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { mkdtempSync, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { setTimeout as sleep } from "node:timers/promises";

const HOME = process.env.SD_KAFKA_HOME ?? `${homedir()}/kafka`;
const PORTS = (process.env.SD_KAFKA_PORTS ?? "9192 9193 9194 9195 9196 9197").split(" ").map(Number);
const ENV = { ...process.env, KAFKA_HEAP_OPTS: "-Xmx384m -Xms128m" };

class Family {
  readonly dir = mkdtempSync(`${tmpdir()}/kafka-family-`);
  readonly running = new Map<number, ChildProcess>();
  readonly address: string;

  /** roles: { 1: "controller", 2: "broker", 3: "broker,controller" } */
  constructor(roles: Record<number, string>) {
    const servers = Object.entries(roles).map(([n, role], i, all) =>
      ({ n: Number(n), role, port: PORTS[i], cport: PORTS[all.length < 4 ? i + 3 : i] }));
    const brokers = servers.filter(s => s.role.includes("broker"));
    this.address = brokers.map(s => `127.0.0.1:${s.port}`).join(",");
    const voters = servers.filter(s => s.role.includes("controller")).map(s => `${s.n}@127.0.0.1:${s.cport}`).join(",");
    for (const { n, role, port, cport } of servers) {
      const listeners = [];
      if (role.includes("broker")) listeners.push(`PLAINTEXT://127.0.0.1:${port}`);
      if (role.includes("controller")) listeners.push(`CONTROLLER://127.0.0.1:${cport}`);
      writeFileSync(this.conf(n), `process.roles=${role}
node.id=${n}
controller.quorum.voters=${voters}
listeners=${listeners.join(",")}
controller.listener.names=CONTROLLER
log.dirs=${this.dir}/data-${n}
controlled.shutdown.enable=false
`);
      this.tool("kafka-storage.sh", "format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", this.conf(n));
    }
    for (const { n } of servers) this.start(n);
  }

  conf(n: number): string {
    return `${this.dir}/server-${n}.properties`;
  }

  tool(name: string, ...args: string[]): string {
    return execFileSync(`${HOME}/bin/${name}`, args, { encoding: "utf8", stdio: "pipe", env: { ...ENV, LOG_DIR: this.dir } });
  }

  start(n: number): void {
    const out = openSync(`${this.dir}/out-${n}.log`, "w");
    this.running.set(n, spawn(`${HOME}/bin/kafka-server-start.sh`, [this.conf(n)],
      { stdio: ["ignore", out, out], env: { ...ENV, LOG_DIR: `${this.dir}/logs-${n}` } }));
  }

  async ready(): Promise<void> {
    for (const n of this.running.keys()) {
      while (!readFileSync(`${this.dir}/out-${n}.log`, "utf8").includes("Kafka Server started")) await sleep(200);
    }
  }

  kill(n: number): void {
    this.running.get(n)?.kill("SIGKILL");                    // like pulling the plug
    this.running.delete(n);
  }

  close(): void {
    for (const n of [...this.running.keys()]) this.kill(n);
    rmSync(this.dir, { recursive: true, force: true, maxRetries: 5 });
  }
}

const family = new Family({ 1: "broker,controller" });
try {
  await family.ready();
  console.log("a Kafka server is ready at", family.address);
} finally {
  family.close();
}
console.log("stopped, and its files are gone");
