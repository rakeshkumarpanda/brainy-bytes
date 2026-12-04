// ws-many.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ws-many.js
import { WebSocket } from 'k6/websockets';
import { setTimeout } from 'k6/timers';

export const options = { vus: 1, iterations: 1 };

export default function () {
  for (let i = 1; i <= 3; i++) {
    const ws = new WebSocket('ws://localhost:3333/ws/chat');
    ws.onopen = () => {
      console.log(`connection ${i} open`);
      setTimeout(() => ws.close(), 300 * i);
    };
    ws.onclose = () => console.log(`connection ${i} closed`);
  }
}
