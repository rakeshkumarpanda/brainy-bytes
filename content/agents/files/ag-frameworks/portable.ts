// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx portable.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Keep your app free of lock in: your code talks to one small interface, and an adapter wraps each framework.
interface AgentRunner {
  name: string;
  run(task: string): Promise<string>;
}

class PlainLoop implements AgentRunner {
  name = "plain SDK loop";
  async run(task: string) { return `answered "${task}" with my own loop`; }
}

class FrameworkAdapter implements AgentRunner {
  name = "framework adapter";
  async run(task: string) { return `answered "${task}" through a framework`; }
}

async function supportReply(agent: AgentRunner, task: string): Promise<string> {
  const answer = await agent.run(task);
  return `[${agent.name}] ${answer}`;
}

(async () => {
  for (const a of [new PlainLoop(), new FrameworkAdapter()]) {
    console.log(await supportReply(a, "Where is my order 4521?"));
  }
})();
