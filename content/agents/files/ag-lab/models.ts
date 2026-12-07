// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx models.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// One interface, many models. The agent code only knows the interface.
interface Model {
  reply(messages: { role: string; content: string }[]): string;
}

class Scripted implements Model {
  constructor(private replies: string[]) {}
  reply(): string {
    return this.replies.shift() ?? "(no more replies)";
  }
}

class Echo implements Model {
  reply(messages: { role: string; content: string }[]): string {
    return "You said: " + messages[messages.length - 1].content;
  }
}

function ask(model: Model, q: string): string {
  return model.reply([{ role: "user", content: q }]);
}

for (const m of [new Scripted(["New Delhi."]), new Echo()]) {
  console.log(m.constructor.name, "->", ask(m, "Capital of India?"));
}
