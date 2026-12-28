//@note The three servers are node:http, and the door asks the other two with fetch.
// A door in front of an old and a new program. First the new one only gets copies, then real customers.
import { once } from "node:events";
import http from "node:http";

const BASE = Number(process.env.SD_HTTP_PORT ?? "8601");
const [OLD, NEW, DOOR] = [BASE, BASE + 1, BASE + 2];

type Rule = (user: number, amount: number) => number;
type Answer = { body: string; by: string };

//@ The secret of the old program. Every 50th customer is a student.
const oldPrice: Rule = (user, amount) => (user % 50 === 0 ? amount * 0.9 : amount);   // every 50th is a student. It is written nowhere

//@ The new program learns the rule only in phase 3.
const newPrice: Rule = (user, amount) => (repaired && user % 50 === 0 ? amount * 0.9 : amount);

async function listen(port: number, answer: (path: string) => Promise<Answer>): Promise<http.Server> {
  const server = http.createServer(async (request, response) => {
    const { body, by } = await answer(request.url ?? "/");
    response.setHeader("X-Answered-By", by);
    response.end(body);
  });
  await once(server.listen(port, "127.0.0.1"), "listening");
  return server;
}

const program = (name: string, rule: Rule) => async (path: string): Promise<Answer> => {
  const [, , user, amount] = path.split("/");
  return { body: rule(Number(user), Number(amount)).toFixed(2), by: name };
};

async function fetchFrom(port: number, path: string): Promise<Answer> {
  const answer = await fetch(`http://127.0.0.1:${port}${path}`, { signal: AbortSignal.timeout(5000) });
  return { body: await answer.text(), by: answer.headers.get("X-Answered-By") ?? "" };
}

let repaired = false;
let shadow = false;
let percent = 0;
let differ: [number, string, string][] = [];

async function door(path: string): Promise<Answer> {
  const user = Number(path.split("/")[2]);
  //@ Decided by the number of the customer. Chance would show him two different prices in one hour.
  if (user % 100 < percent) return fetchFrom(NEW, path);      // the same customer always meets the same program
  const answer = await fetchFrom(OLD, path);
  if (shadow) {
    //@ The new program answers as well, and nobody is told.
    const copy = await fetchFrom(NEW, path);                  // compared and thrown away
    if (copy.body !== answer.body) {
      //@ This list is worth more than any document about the old system.
      differ.push([user, answer.body, copy.body]);
    }
  }
  return answer;
}

async function customers(what: string): Promise<void> {
  differ = [];
  const by: string[] = [];
  for (let user = 1; user <= 200; user++) by.push((await fetchFrom(DOOR, `/price/${user}/200`)).by);
  const count = (name: string) => String(by.filter((b) => b === name).length).padStart(3);
  console.log(`${what.padEnd(32)} old: ${count("old")}  new: ${count("new")}  differences: ${differ.length}`);
}

const servers = [
  await listen(OLD, program("old", oldPrice)),
  await listen(NEW, program("new", newPrice)),
  await listen(DOOR, door),
];
await customers("1. the door only passes on");
shadow = true;
await customers("2. copies for the new program");
console.log("   customer, old, new:", differ.slice(0, 2));
repaired = true;
await customers("3. copies after the repair");
percent = 10;
await customers("4. a tenth of the customers");
percent = 100;
await customers("5. everybody");
for (const server of servers) server.close();
