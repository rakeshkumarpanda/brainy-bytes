// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx budgetguard.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A budget guard: stop the agent loop before it spends more than its token or step budget.
type Budget = { maxTokens: number; maxSteps: number };

function runWithBudget(stepTokens: number[], b: Budget): string {
  let used = 0;
  for (let i = 0; i < stepTokens.length; i++) {
    if (i >= b.maxSteps) return `stopped: step limit ${b.maxSteps} reached, used ${used} tokens`;
    if (used + stepTokens[i] > b.maxTokens) return `stopped before step ${i + 1}: would pass ${b.maxTokens} tokens`;
    used += stepTokens[i];
  }
  return `finished in ${stepTokens.length} steps, ${used} tokens`;
}

const normal = [5000, 6500, 8000, 9500];
const runaway = Array.from({ length: 40 }, (_, i) => 5000 + i * 1500);
console.log(runWithBudget(normal, { maxTokens: 60_000, maxSteps: 20 }));
console.log(runWithBudget(runaway, { maxTokens: 60_000, maxSteps: 20 }));
