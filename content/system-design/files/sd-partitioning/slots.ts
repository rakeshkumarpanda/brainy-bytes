// 3.6 Partitioning and sharding
// Program "slots" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node slots.ts (Node.js 22.18 or newer).

// A real Redis Cluster of three servers. We look at the slots, at the redirections, and move one slot while it is in use.
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const PORTS = [0, 1, 2].map(i => Number(process.env.SD_HTTP_PORT ?? 8601) + i);

/** Only the part in curly brackets counts, if there is one. */
function slot(key: string): number {
  const part = key.match(/\{(.+?)\}/)?.[1] ?? key;
  let crc = 0;
  for (const byte of Buffer.from(part)) {
    crc ^= byte << 8;
    for (let bit = 0; bit < 8; bit++) crc = (crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1) & 0xffff;
  }
  return crc % 16384;
}

type Send = (...command: (string | number)[]) => Promise<unknown>;

/** Waits until the server answers, and returns a function that sends it a command as it is. */
async function connect(port: number) {
  for (;;) {
    try {
      const client = createClient({ url: `redis://127.0.0.1:${port}`, socket: { reconnectStrategy: false } });
      client.on("error", () => {});
      await client.connect();
      const send: Send = (...command) => client.sendCommand(command.map(String));
      return { send, close: () => client.destroy() };
    } catch {
      await sleep(50);
    }
  }
}

const folder = mkdtempSync(`${tmpdir()}/cluster-`);
const servers: ChildProcess[] = [];
try {
  for (const port of PORTS) {
    mkdirSync(`${folder}/${port}`);
    servers.push(spawn("redis-server", ["--port", String(port), "--bind", "127.0.0.1",
      "--cluster-enabled", "yes", "--dir", `${folder}/${port}`, "--save", ""], { stdio: "ignore" }));
  }
  const nodes = await Promise.all(PORTS.map(connect));
  for (const [i, node] of nodes.entries()) {
    await node.send("CLUSTER", "ADDSLOTSRANGE", i * 5462, Math.min(i * 5462 + 5461, 16383));
    await node.send("CLUSTER", "SET-CONFIG-EPOCH", i + 1);
    await nodes[0].send("CLUSTER", "MEET", "127.0.0.1", PORTS[i]);
  }
  for (const node of nodes) {
    while (!String(await node.send("CLUSTER", "INFO")).includes("cluster_state:ok")) await sleep(100);
  }
  const ids = await Promise.all(nodes.map(async node => String(await node.send("CLUSTER", "MYID"))));

  /** Send a command as it is, without the help of a cluster client, and show what comes back. */
  async function ask(node: number, ...command: string[]): Promise<unknown> {
    try {
      return await nodes[node].send(...command);
    } catch (e) {
      return PORTS.reduce((text, port, i) => text.replace(`127.0.0.1:${port}`, `server ${i}`), (e as Error).message);
    }
  }

  console.log("slot of basket:42 by hand", slot("basket:42"), "and by Redis", await nodes[0].send("CLUSTER", "KEYSLOT", "basket:42"));
  const home = Math.floor(slot("basket:42") / 5462), wrong = (home + 1) % 3;
  console.log("asking server", wrong, "->", await ask(wrong, "SET", "basket:42", "milk"));
  console.log("asking server", home, "->", await ask(home, "SET", "basket:42", "milk"));
  const other = Math.floor(slot("user:42:name") / 5462);
  console.log("two keys at once:   ", await ask(other, "MSET", "user:42:name", "Asha", "user:42:city", "Pune"));
  const same = slot("{user:42}"), from = Math.floor(same / 5462), to = (from + 1) % 3;
  console.log("with a common part: ", await ask(from, "MSET", "{user:42}:name", "Asha", "{user:42}:city", "Pune"), "in slot", same);

  console.log(`moving slot ${same} from server ${from} to server ${to}`);
  await nodes[to].send("CLUSTER", "SETSLOT", same, "IMPORTING", ids[from]);
  await nodes[from].send("CLUSTER", "SETSLOT", same, "MIGRATING", ids[to]);
  await nodes[from].send("MIGRATE", "127.0.0.1", PORTS[to], "{user:42}:name", 0, 1000);
  console.log("   city, not moved yet:", await ask(from, "GET", "{user:42}:city"));
  console.log("   name, already gone: ", await ask(from, "GET", "{user:42}:name"));
  await nodes[from].send("MIGRATE", "127.0.0.1", PORTS[to], "{user:42}:city", 0, 1000);
  for (const i of [to, from]) await nodes[i].send("CLUSTER", "SETSLOT", same, "NODE", ids[to]);
  console.log("   after the move:     ", await ask(from, "GET", "{user:42}:name"));
  console.log("   the new home says:  ", await ask(to, "GET", "{user:42}:name"));
  for (const node of nodes) node.close();
} finally {
  for (const server of servers) {
    server.kill("SIGKILL");
    await once(server, "exit");
  }
  rmSync(folder, { recursive: true, force: true });
}
