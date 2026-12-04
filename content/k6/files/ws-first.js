// ws-first.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ws-first.js
import { WebSocket } from 'k6/websockets';
import { check } from 'k6';

export const options = { vus: 2, iterations: 2 };

export default function () {
  const ws = new WebSocket('ws://localhost:3333/ws/chat');
  let heard = 0;

  ws.onopen = () => {
    ws.send('one masala dosa please');
  };

  ws.onmessage = (e) => {
    heard++;
    const m = JSON.parse(e.data);
    console.log(`${m.from}: ${m.text}`);
    if (heard >= 2) ws.close();
  };

  ws.onclose = () => {
    check(heard, { 'heard welcome and echo': (n) => n >= 2 });
  };
}
