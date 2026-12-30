//@note The class Family is the helper from the program before this one, copied into this file. The list ErrorCodes of the client turns the number of an error into its name.
// One partition on three brokers. Brokers die one after another, and the topic asks for two copies of each write.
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

const family = new Family({ 1: "broker", 2: "broker", 3: "broker", 9: "controller" });
const kafka = new KafkaJS.Kafka({ kafkaJS: { brokers: family.address.split(","), logLevel: KafkaJS.logLevel.NOTHING } });
try {
  await family.ready();

  async function ask<T>(question: (admin: KafkaJS.Admin) => Promise<T>): Promise<T> {
    const admin = kafka.admin();       // a new client each time, because an old one may hold on to a dead broker
    await admin.connect();
    try {
      return await question(admin);
    } finally {
      await admin.disconnect();
    }
  }

  //@ Three copies, and each confirmed write must be on two of them.
  const configEntries = [{ name: "min.insync.replicas", value: "2" }];
  await ask(admin => admin.createTopics({
    topics: [{ topic: "payments", numPartitions: 1, replicationFactor: 3, configEntries }],
  }));

  async function state(): Promise<{ leader: number; isr: number[] }> {
    while (true) {                     // a dead broker does not answer, and a new topic takes a moment, so ask again
      try {
        const [topic] = await ask(admin => admin.fetchTopicMetadata({ topics: ["payments"], timeout: 3000 }));
        return topic.partitions[0];
      } catch {
        await sleep(100);
      }
    }
  }

  async function waitUntil(copies: number): Promise<void> {
    for (let now = await state(); now.isr.length !== copies || now.leader === -1; now = await state()) await sleep(200);
  }

  async function write(text: string, acks: "all" | "1" = "all"): Promise<void> {
    const p = kafka.producer({
      acks: acks === "all" ? -1 : 1, "enable.idempotence": false, retries: 0,
      "message.timeout.ms": 5000,      //@ Give up after five seconds, so that a refusal becomes visible. A real producer would go on trying for two minutes.
    });
    await p.connect();
    let answer: string;
    try {
      //@ The broker answers with an offset or an error name.
      const [saved] = await p.send({ topic: "payments", messages: [{ value: text }] });
      answer = `saved at offset ${saved.baseOffset}`;
    } catch (e) {
      if (!(e instanceof KafkaJS.KafkaJSError)) throw e;
      const name = Object.entries(KafkaJS.ErrorCodes).find(([, code]) => code === e.code)?.[0];
      answer = name?.replace("ERR_", "") ?? e.message;
    }
    await p.disconnect();
    console.log(`in sync ${(await state()).isr.length} of 3   write with acks=${acks}: ${answer}`);
  }

  await waitUntil(3);
  await write("first");
  const firstLeader = (await state()).leader;
  const [follower, other] = [1, 2, 3].filter(n => n !== firstLeader);

  //@ First a follower dies.
  family.kill(follower);
  await waitUntil(2);
  await write("second");

  //@ Then the leader. Only one broker is left.
  family.kill(firstLeader);
  await waitUntil(1);
  console.log("the leader died, a follower took over:", (await state()).leader === other);
  await write("third");
  //@ The same event without the promise.
  await write("third", "1");

  //@ The old leader comes back and must follow now.
  family.start(firstLeader);
  await waitUntil(2);
  console.log("the old leader is back, as a follower:", (await state()).leader === other);
  await write("fourth");
} finally {
  family.close();
}
