//@note The function fetch hands over the body while it is still arriving. An AbortController is the way to hang up in Node. It ends the wait for a silent model, and it closes the line when the reader has left.
//@varies The times differ a little. Node reports a closed line at once with the event close, and does not have to fail at writing first. So the model stops after 5 or 6 words in place of the 9 of the Python program.
// A gateway that passes on words while they are made. Three fake models on real sockets: one refuses, one hangs, one works.
import { once } from "node:events";
import http from "node:http";
import type { AddressInfo } from "node:net";
import { json } from "node:stream/consumers";
import { setTimeout as sleep } from "node:timers/promises";

type Ask = { id: string; words: number; breaksAt?: number; leavesAfter?: number; cancel?: boolean };
type Event = [kind: string, data: any];

const made = new Map<string, number>();                        // how many words each request cost at the model

function begin(response: http.ServerResponse): void {
  response.writeHead(200, { "content-type": "text/event-stream" });
}

function send(response: http.ServerResponse, kind: string, data: unknown): void {
  response.write(`event: ${kind}\ndata: ${JSON.stringify(data)}\n\n`);
}

function model(kind: string): http.RequestListener {           // writes a word every 20 ms
  return async (request, response) => {
    const ask = await json(request) as Ask;
    if (kind === "refuses") return response.writeHead(503).end();
    if (kind === "hangs") {
      await sleep(1500);
      return response.destroy();
    }
    begin(response);
    for (let n = 1; n <= ask.words; n++) {
      //@ One word every 20 milliseconds.
      await sleep(20);
      //@ The line is closed when nobody listens any more.
      if (response.destroyed) return;
      if (n === ask.breaksAt) return response.destroy();       // the machine is gone in the middle of a sentence
      made.set(ask.id, n);
      send(response, "word", `w${n}`);
    }
    send(response, "end", { words: ask.words });
    response.end();
  };
}

async function* events(answer: Response): AsyncGenerator<Event> {
  const pieces = answer.body!.pipeThrough(new TextDecoderStream()).getReader();
  let text = "";
  for (let piece = await pieces.read(); !piece.done; piece = await pieces.read()) {
    text += piece.value;
    const whole = text.split("\n\n");                          // an empty line ends an event
    text = whole.pop()!;
    for (const event of whole) {
      const [, kind, data] = event.match(/^event: (.*)\ndata: (.*)$/)!;
      yield [kind, JSON.parse(data)];
    }
  }
}

const post = (port: number, ask: Ask, signal?: AbortSignal) =>
  fetch(`http://127.0.0.1:${port}/`, { method: "POST", body: JSON.stringify(ask), signal });

const gateway: http.RequestListener = async (request, response) => {
  const ask = await json(request) as Ask;
  const tried: string[] = [];
  for (const { name, port } of models) {
    const line = new AbortController();
    //@ Wait for the beginning at most 0.4 seconds.
    const patience = setTimeout(() => line.abort(), 400);      // then try the next one
    try {
      const answer = await post(port, ask, line.signal);
      const stream = events(answer);
      const first = await stream.next();
      if (!answer.ok || first.done) throw new Error("no answer");
      //@ The first word is here. Until this line another model could be asked.
      clearTimeout(patience);
      return await passOn(response, ask, { name, tried }, first.value, stream, line);
    } catch {
      clearTimeout(patience);
      tried.push(name);
    }
  }
  response.writeHead(503).end();
};

async function passOn(response: http.ServerResponse, ask: Ask, who: object, first: Event, stream: AsyncGenerator<Event>, line: AbortController) {
  begin(response);
  send(response, "model", who);
  //@ The reader has left, so the gateway hangs up on the model.
  if (ask.cancel ?? true) response.on("close", () => line.abort());
  let last = first;
  send(response, ...last);
  try {
    for await (last of stream) {
      //@ Every word is passed on at once.
      if (!response.destroyed) send(response, ...last);
    }
  } catch {
    // the line to the model was cut
  }
  //@ The answer broke off. The status 200 was sent long ago, so an event must say it.
  if (last[0] !== "end" && !response.destroyed) send(response, "error", "the answer broke off, please ask again");
  response.end();
}

async function serve(handler: http.RequestListener): Promise<number> {
  const server = http.createServer(handler);
  await once(server.listen(0, "127.0.0.1"), "listening");
  const { port } = server.address() as AddressInfo;
  return port;
}

const models: { name: string; port: number }[] = [];
for (const name of ["refuses", "hangs", "works"]) models.push({ name, port: await serve(model(name)) });
const door = await serve(gateway);

async function client(ask: Ask): Promise<{ words: number; first: number; whole: number }> {
  const start = performance.now(), window = new AbortController();
  let words = 0, first = 0;
  for await (const [kind, data] of events(await post(door, ask, window.signal))) {
    if (kind === "model") console.log(`  answered by ${data.name}, tried before:`, data.tried);
    else if (kind === "word") first = words++ === 0 ? performance.now() - start : first;
    else console.log(`  ${kind}:`, data);
    if (words === ask.leavesAfter) {
      console.log("  the reader closes the window after", words, "words");
      window.abort();
      break;
    }
  }
  return { words, first: first / 1000, whole: (performance.now() - start) / 1000 };
}

console.log("a long answer");
let seen = await client({ id: "long", words: 100 });
console.log(`  first word after ${seen.first.toFixed(1)} s, all ${seen.words} words after ${seen.whole.toFixed(1)} s`);
//@ From now on the healthy model is asked first.
models.sort((a, b) => Number(b.name === "works") - Number(a.name === "works"));      // the gateway has learned who works
console.log("the same, asked again");
seen = await client({ id: "again", words: 100 });
console.log(`  first word after ${seen.first.toFixed(2)} s, all ${seen.words} words after ${seen.whole.toFixed(1)} s`);
for (const cancel of [false, true]) {
  console.log("a reader who leaves,", cancel ? "and the model is stopped" : "and nobody tells the model");
  await client({ id: `left ${cancel}`, words: 100, leavesAfter: 5, cancel });
  await sleep(2600);
  console.log("  words made by the model:", made.get(`left ${cancel}`));
}
console.log("a machine that dies after 7 words");
seen = await client({ id: "broken", words: 100, breaksAt: 8 });
console.log("  words that the reader got:", seen.words);
process.exit();                                                // the servers would run on for ever
