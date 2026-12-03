// ws-thr.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ws-thr.js
import { WebSocket } from 'k6/websockets';
import { setTimeout } from 'k6/timers';

export const options = {
  vus: 5,
  duration: '3s',
  thresholds: {
    ws_connecting: ['p(95)<100'],
    ws_msgs_received: ['count>10'],
  },
};

export default function () {
  const ws = new WebSocket('ws://localhost:3333/ws/chat');
  ws.onopen = () => {
    ws.send(`hello from VU ${__VU}`);
    setTimeout(() => ws.close(), 500);
  };
}
