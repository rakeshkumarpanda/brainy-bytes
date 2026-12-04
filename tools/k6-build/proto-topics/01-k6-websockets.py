# Protocols 9.1: WebSockets. Facts from the Grafana k6 documentation (javascript-api/k6-websockets: the module
# implements the browser WebSocket API with k6 extras such as headers, cookies and tags, k6/experimental/websockets is
# deprecated, it uses a global event loop so one VU can hold several connections, unlike the older k6/ws; the
# methods send, close, ping, addEventListener and handlers onopen, onmessage, onclose, onerror, onping, onpong;
# using-k6/metrics/reference: ws_connecting, ws_msgs_received, ws_msgs_sent, ws_ping, ws_session_duration,
# ws_sessions), checked December 2026. All runs are real k6 v2.4.0 runs against the Bytes Cafe chat at /ws/chat.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('what', 'A phone call, not a letter', f'''
{talk('Plain HTTP works like letters. You write, you wait for a reply, and every reply needs a new letter. A WebSocket works like a phone call. Once connected, both sides can talk whenever they like until someone hangs up. Live cricket scores, chat apps, share prices and food delivery tracking all use this, because the server needs to push news the moment it happens. A WebSocket test measures how fast the call connects, how many messages flow, and how long the call lasts.')}
{wwh('k6/websockets gives k6 the same WebSocket class a web browser has, plus k6 extras such as headers, cookies and tags.',
     'Thousands of open connections load a server very differently from short HTTP requests. Memory per connection and message fan out are the usual limits.',
     'Create new WebSocket(url), react in onopen, onmessage and onclose, send with ws.send(), and end with ws.close().')}
{viz('k6ws')}
''', kw=['WebSocket', 'k6/websockets', 'real time', 'push messages', 'persistent connection'])

K.lesson('first', 'Your first WebSocket test', f'''
{talk('The Bytes Cafe has a chat room at ws://localhost:3333/ws/chat. It greets every new guest and repeats every message to everyone in the room. Our VU joins, says what it wants, waits until it has heard two messages, and leaves. A check at the end proves the conversation happened.')}
{k6('ws-first', 'Join the chat, send one message, leave', """
import { WebSocket } from 'k6/websockets';
import { check } from 'k6';

export const options = { vus: 2, iterations: 2 };

export default function () {
  const ws = new WebSocket('ws://localhost:3333/ws/chat');   ## starts connecting at once
  let heard = 0;

  ws.onopen = () => {
    ws.send('one masala dosa please');                      ## talk as soon as the line is open
  };

  ws.onmessage = (e) => {
    heard++;
    const m = JSON.parse(e.data);                           ## the cafe sends JSON text
    console.log(`${m.from}: ${m.text}`);
    if (heard >= 2) ws.close();                             ## welcome plus our own echo, then hang up
  };

  ws.onclose = () => {
    check(heard, { 'heard welcome and echo': (n) => n >= 2 });
  };
}
""", cut=None, expect='heard welcome and echo', lab=False)}
{note('The default function returns at once, but the iteration does not end until the connection is closed. k6 waits for the event loop to be empty, which is the main difference from older code that used k6/ws and its callback.', 'tip')}
''', kw=['WebSocket test', 'onopen', 'onmessage', 'onclose', 'ws.send', 'ws.close'])

K.lesson('metrics', 'What a WebSocket test measures', f'''
{table(['Metric', 'Type', 'Meaning'], [
    ['ws_connecting', 'Trend', 'time for the connection request, the upgrade from HTTP'],
    ['ws_session_duration', 'Trend', 'time from connect to close'],
    ['ws_sessions', 'Counter', 'connections started'],
    ['ws_msgs_sent', 'Counter', 'messages sent'],
    ['ws_msgs_received', 'Counter', 'messages received'],
    ['ws_ping', 'Trend', 'time between a ping and its pong']])}
{k6('ws-thr', 'Thresholds on connect time and messages', """
import { WebSocket } from 'k6/websockets';
import { setTimeout } from 'k6/timers';

export const options = {
  vus: 5,
  duration: '3s',
  thresholds: {
    ws_connecting: ['p(95)<100'],                           ## the call must connect fast
    ws_msgs_received: ['count>10'],                         ## and the room must be talking
  },
};

export default function () {
  const ws = new WebSocket('ws://localhost:3333/ws/chat');
  ws.onopen = () => {
    ws.send(`hello from VU ${__VU}`);
    setTimeout(() => ws.close(), 500);                      ## stay in the room for half a second
  };
}
""", cut='summary', expect='ws_connecting', lab=False)}
{deep('why a chat room multiplies messages', '<p>Each message in this room goes to every guest. With 5 VUs in the room, one message sent becomes 5 received. Real chat servers, live score feeds and multiplayer games behave the same way, so the number of messages received can grow with the square of the number of users. That fan out, not the number of connections, is often what breaks a real time server first.</p>')}
''', kw=['ws_connecting', 'ws_session_duration', 'ws_msgs_sent', 'ws_msgs_received', 'WebSocket thresholds', 'fan out'])

K.lesson('many', 'Several connections in one VU', f'''
{talk('Because k6/websockets runs on a global event loop, one VU can keep several connections open at the same time. This copies a browser tab that keeps a chat, a notification feed and a live order tracker open together. The k6 docs show this pattern, and it lets you open thousands of sockets with far fewer VUs.')}
{k6('ws-many', 'One VU, three open connections', """
import { WebSocket } from 'k6/websockets';
import { setTimeout } from 'k6/timers';

export const options = { vus: 1, iterations: 1 };

export default function () {
  for (let i = 1; i <= 3; i++) {                            ## three sockets from the same VU
    const ws = new WebSocket('ws://localhost:3333/ws/chat');
    ws.onopen = () => {
      console.log(`connection ${i} open`);
      setTimeout(() => ws.close(), 300 * i);                ## each one closes at a different time
    };
    ws.onclose = () => console.log(`connection ${i} closed`);
  }
}
""", expect='connection 3 closed', lab=False)}
{steps('Good habits for WebSocket tests', [
    'Always close every connection, or the iteration never ends until gracefulStop cuts it off.',
    'Use k6/timers setTimeout and setInterval for session length and periodic messages.',
    'Send ping with ws.ping() and use onpong to measure the round trip in ws_ping.',
    "Add tags in the params object, for example new WebSocket(url, null, { tags: { room: 'support' } }).",
    'For socket.io or STOMP, remember they add their own protocol on top of WebSocket frames.'])}
''', kw=['multiple connections', 'global event loop', 'k6/timers', 'ws.ping', 'socket.io'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Open a WebSocket, send a message, receive one and close it.</p>',
    '<p>Check messages, use timers for session length, and read the ws_ metrics.</p>',
    '<p>Hold several connections per VU, set thresholds on ws_connecting and messages, and model fan out.</p>',
    '<p>Test thousands of long lived connections, measure memory and file handles on the server, and combine WebSocket and HTTP scenarios.</p>')}
{note('The practice lab in your browser runs HTTP only, so the WebSocket examples here have no lab button. Download one and run it with k6 on your own computer against the Bytes Cafe server from Getting started 3.2.', 'tip')}
''', kw=['beginner to expert', 'WebSocket skills'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>k6/websockets</b>: new WebSocket(url), onopen, onmessage, onclose, send, close, ping. k6/experimental/websockets is deprecated.',
    '<b>The iteration ends</b> only when every connection has closed and the event loop is empty.',
    '<b>Metrics</b>: ws_connecting, ws_session_duration, ws_sessions, ws_msgs_sent, ws_msgs_received, ws_ping.',
    '<b>One VU, many sockets</b>: the global event loop allows several connections at once.',
    '<b>Fan out</b>: in a room, one message sent can become many received.'],
    'Protocols 9.2: gRPC with k6/net/grpc.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How is a WebSocket different from plain HTTP?', ['It is slower', 'The connection stays open and both sides can send at any time', 'It only sends files', 'It has no URL'], 1, 'Phone call.', 'HTTP needs a request for every response.')
K.quiz('e', 'Which module should new k6 scripts use?', ['k6/experimental/websockets', 'k6/websockets', 'k6/http', 'k6/socket'], 1, 'Not experimental.', 'The experimental one is deprecated.')
K.quiz('e', 'Which handler runs when a message arrives?', ['onopen', 'onmessage', 'onclose', 'onping'], 1, 'Message.', 'e.data holds the text.')
K.quiz('m', 'Which metric times the connection request?', ['ws_session_duration', 'ws_connecting', 'http_req_duration', 'ws_ping'], 1, 'Connecting.', 'It is a Trend.')
K.quiz('m', 'When does an iteration with a WebSocket end?', ['When the default function returns', 'When all connections are closed and the event loop is empty', 'After 1 second', 'Never'], 1, 'Event loop.', 'Close every socket.')
K.quiz('m', 'Why can one VU hold several WebSocket connections?', ['It cannot', 'k6/websockets uses a global event loop', 'Each VU is multi threaded', 'Because of HTTP/2'], 1, 'Event loop.', 'The older k6/ws module could not.')
K.quiz('m', 'Which metric counts messages the VU received?', ['ws_msgs_sent', 'ws_msgs_received', 'ws_sessions', 'iterations'], 1, 'Received.', 'A Counter.')
K.quiz('h', '5 VUs are in a chat room that repeats each message to everyone. Each sends 1 message. How many are received in total?', ['5', '10', '25', '1'], 2, 'Fan out.', '5 messages × 5 receivers.')
K.quiz('h', 'A VU never calls close(). What happens?', ['k6 closes it at once', 'The iteration keeps running until the scenario ends and gracefulStop cuts it off', 'The test fails at once', 'Nothing is measured'], 1, 'Hanging call.', 'It shows up as interrupted iterations.')
K.quiz('x', 'Interview: how would you load test a live sports score feed over WebSockets?', ['Send HTTP GET in a loop', 'Open many long lived connections with k6/websockets, keep them for a realistic session time, count received messages per second, threshold ws_connecting and session drops, and watch server memory and connection limits', 'Use one VU', 'Test only the web page'], 1, 'Long lived.', 'The server pushes, so received messages matter most.')

K.calc('e', '20 VUs each open 1 connection per iteration and run 3 iterations. How many ws_sessions?', '60', 'Multiply.', ['1 per iteration.', '20 × 3 iterations.', eq('60 sessions')], check=60)
K.calc('e', 'A VU sends 4 messages and gets 1 welcome plus 4 echoes. ws_msgs_received?', '5', 'Add.', ['1 welcome.', '4 echoes.', eq('5')], check=5)
K.calc('m', '10 guests in a room, each sends 3 messages, every message goes to all 10. Total received?', '300', 'Sent × receivers.', ['10 × 3 = 30 sent.', 'Each to 10 guests.', eq('30 × 10 = 300')], check=300)
K.calc('m', 'Each connection uses about 40 KB on the server. How many MB for 25,000 connections? Use 1 MB = 1000 KB.', '1000', 'Multiply.', ['25000 × 40 KB.', '= 1,000,000 KB.', eq('1000 MB')], check=1000)
K.calc('h', 'Sessions arrive at 50 per second and each lasts 120 s. How many connections are open at once?', '6000', "Little's Law.", ['L = λ × W.', '50 × 120.', eq('6000')], check=6000)
K.calc('h', 'With n users in a room each sending one message, how many receptions for n = 40?', '1600', 'n squared.', ['Each of 40 messages.', 'goes to 40 people.', eq('40 × 40 = 1600')], check=1600)

K.must('Module', "import { WebSocket } from 'k6/websockets'. The experimental path is deprecated.")
K.must('Handlers', 'onopen, onmessage (e.data), onclose, onerror, onping, onpong. Methods send, close, ping.')
K.must('Iteration end', 'Only when all sockets are closed and the event loop is empty. Always close.')
K.must('Metrics', 'ws_connecting, ws_session_duration, ws_sessions, ws_msgs_sent, ws_msgs_received, ws_ping.')
K.must('Scale', 'Many sockets per VU are possible. Watch fan out, memory per connection and file handle limits.')

T = K.topic(
    slug='k6-websockets', topic='k6-websockets', step=(9, 'Beyond HTTP', 'k6-p9', 'Test WebSockets, gRPC and other protocols.', 'Advanced'),
    title='WebSockets: real time connections', short='WebSockets', badge='9.1', minutes=40,
    lead='Load test real time features with k6/websockets: open a connection, send and receive messages, close cleanly, read the ws_ metrics, hold several connections per VU and understand message fan out.',
    desc='k6 WebSocket, k6/websockets, onopen, onmessage, ws.send, ws_connecting, ws_msgs_received, ws_session_duration, real time load test, chat load test',
    summary='Real time WebSocket tests with k6/websockets and the ws_ metrics.',
    keywords=['WebSocket', 'k6/websockets', 'ws_connecting', 'real time', 'fan out'],
    recap='<p>k6/websockets opens long lived connections that send and receive messages in both directions. Close every socket, and judge the test by connect time and messages.</p>',
    added='2026-12-03')
