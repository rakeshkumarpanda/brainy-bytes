//@note The class Family is the helper from the program before this one, copied into this file. createTopics of this client comes back with false when the topic exists already, so that is no error here.
// Three servers that are brokers and controllers at once. The active controller dies, then a second one.
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { mkdtempSync, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { setTimeout as sleep } from "node:timers/promises";
import { KafkaJS } from "@confluentinc/kafka-javascript";

const HOME = process.env.SD_KAFKA_HOME ?? `${homedir()}/kafka`;
const PORTS = (process.env.SD_KAFKA_PORTS ?? "9192 9193 9194 9195 9196 9197").split(" ").map(Number);
const ENV = { ...process.env, KAFKA_HEAP_OPTS: "-Xmx384m -Xms128m" };

class Family {
  readonly dir = mkdtempSync(`${tmpdir()}/kafka-family-`);
  readonly running = new Map<number, ChildProcess>();
  readonly address: string;

  //@ A server can be a broker, a controller or both.
  /** roles: { 1: "controller", 2: "broker", 3: "broker,controller" } */
  constructor(roles: Record<number, string>) {
    const servers = Object.entries(roles).map(([n, role], i, all) =>
      ({ n: Number(n), role, port: PORTS[i], cport: PORTS[all.length < 4 ? i + 3 : i] }));
    const brokers = servers.filter(s => s.role.includes("broker"));
    this.address = brokers.map(s => `127.0.0.1:${s.port}`).join(",");
    //@ The servers that decide together who leads.
    const voters = servers.filter(s => s.role.includes("controller")).map(s => `${s.n}@127.0.0.1:${s.cport}`).join(",");
    for (const { n, role, port, cport } of servers) {
      const listeners = [];
      if (role.includes("broker")) listeners.push(`PLAINTEXT://127.0.0.1:${port}`);
      if (role.includes("controller")) listeners.push(`CONTROLLER://127.0.0.1:${cport}`);
      //@ The last setting means that we want crashes, no polite goodbyes.
      writeFileSync(this.conf(n), `process.roles=${role}
node.id=${n}
controller.quorum.voters=${voters}
listeners=${listeners.join(",")}
controller.listener.names=CONTROLLER
log.dirs=${this.dir}/data-${n}
controlled.shutdown.enable=false
`);
      //@ Each server gets an empty data folder with the same cluster id.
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
    //@ The process is ended from outside and cannot tidy up.
    this.running.get(n)?.kill("SIGKILL");                    // like pulling the plug
    this.running.delete(n);
  }

  close(): void {
    for (const n of [...this.running.keys()]) this.kill(n);
    rmSync(this.dir, { recursive: true, force: true, maxRetries: 5 });
  }
}

const family = new Family({ 1: "broker,controller", 2: "broker,controller", 3: "broker,controller" });
try {
  await family.ready();

  function quorum(): { leaderId: number; leaderEpoch: number } {
    while (true) {
      try {
        //@ This tool of Kafka shows who leads the controllers.
        const text = family.tool("kafka-metadata-quorum.sh", "--bootstrap-server", family.address, "describe", "--status");
        const number = (name: string) => Number(text.match(new RegExp(`${name}:\\s+(\\d+)`))![1]);
        //@ The epoch is the number of the reign. A larger one wins over a smaller one.
        return { leaderId: number("LeaderId"), leaderEpoch: number("LeaderEpoch") };
      } catch {
        // the tool found nobody who could answer, so ask again
      }
    }
  }

  async function create(topic: string): Promise<string> {
    const kafka = new KafkaJS.Kafka({ kafkaJS: { brokers: family.address.split(","), logLevel: KafkaJS.logLevel.NOTHING } });
    const end = Date.now() + 25_000;
    while (Date.now() < end) {
      const admin = kafka.admin();
      await admin.connect();
      try {
        //@ After a time out we do not know whether the topic was made. The answer false is the proof that it was.
        await admin.createTopics({ topics: [{ topic, numPartitions: 1 }], timeout: 6000 });
        return "created";              // or an earlier try had worked, only its answer was lost
      } catch {
        // no answer in time, so try again
      } finally {
        await admin.disconnect();
      }
    }
    return "no decision in 25 seconds";
  }

  const before = quorum();
  console.log("a controller leads:", [1, 2, 3].includes(before.leaderId), "  new topic:", await create("orders"));
  family.kill(before.leaderId);
  const after = quorum();
  console.log("another one leads:", after.leaderId !== before.leaderId, "  epoch went up:", after.leaderEpoch > before.leaderEpoch,
    //@ Two of three are a majority, so decisions go on.
    "  new topic:", await create("refunds"));
  family.kill(after.leaderId);
  //@ One of three is not.
  console.log("one of three left, new topic:", await create("complaints"));
} finally {
  family.close();
}
