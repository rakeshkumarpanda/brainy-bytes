// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx todo_tool.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A to-do list tool, like the one coding agents use to plan: one item in progress at a time.
type Status = "pending" | "in_progress" | "completed";
type Todo = { text: string; status: Status };
const todos: Todo[] = [];

function plan(items: string[]): void {
  for (const text of items) todos.push({ text, status: "pending" });
}

function start(i: number): string {
  if (todos.some((t) => t.status === "in_progress")) return "finish the current item first";
  todos[i].status = "in_progress";
  return `working on: ${todos[i].text}`;
}

function done(i: number): void { todos[i].status = "completed"; }
const show = () => todos.map((t) => (t.status === "completed" ? "[x] " : t.status === "in_progress" ? "[>] " : "[ ] ") + t.text).join("\n");

plan(["Run the tests", "Find the failing function", "Fix it", "Run the tests again"]);
console.log(start(0));
console.log(start(1));
done(0);
console.log(start(1));
console.log(show());
