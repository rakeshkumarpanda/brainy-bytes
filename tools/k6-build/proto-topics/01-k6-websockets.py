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
<h3>Letters and a telephone call</h3>
<p>Two sisters live in different cities. In the past they wrote letters. One asks, &ldquo;How is the baby?&rdquo; She puts it in an envelope, sticks a stamp on it, takes it to the post box, and waits. Four days later the answer comes. If she then wants to know something else, she needs a new envelope, a new stamp and another four days. And there is something else that is annoying about letters. If the baby takes its first step at noon, the other one does not find out until she asks or until a letter happens to come.</p>
<p>Then they get telephones. One rings the other in the morning, and they do not hang up again. The telephone lies on the kitchen table. Now and then one of them says something. For half an hour nobody says anything. And when the baby takes its first step, one of them shouts, &ldquo;It is walking!&rdquo;, and the other hears it in the same second. Nobody had asked.</p>
<h3>Two ways to use a network</h3>
<p>Everything that we have tested so far was letters. A request, an answer, finished. For most things on the internet this is excellent. A menu does not change every second.</p>
<p>But think of a football match on your telephone. A goal is scored. With letters your app would have to ask, &ldquo;Is there a goal?&rdquo;, every second, and 5,000 times out of 5,001 the answer would be no. With a hundred thousand viewers that is a hundred thousand pointless letters per second. A telephone call is better. The line stays open, and when there is a goal, the server says so.</p>
<p>This open line is called a WebSocket. You use it every day without knowing: in a chat, when a taxi moves across the map towards you, when a price at the stock exchange changes, when three people are writing in the same document and you see the cursor of the others.</p>
{wwh('k6/websockets gives k6 the same WebSocket class a web browser has, plus k6 extras such as headers, cookies and tags.',
     'Thousands of open connections load a server very differently from short HTTP requests. Memory per connection and message fan out are the usual limits.',
     'Create new WebSocket(url), react in onopen, onmessage and onclose, send with ws.send(), and end with ws.close().')}
<h3>What changes for a load test</h3>
<p>With letters you count letters, and for each one you stop the time. With a telephone call these questions no longer fit. &ldquo;How long did the request take?&rdquo; Which request? The line has been open for three hours.</p>
<p>So there are new questions. How long does it take until the line is open? How long does it stay open? How many messages go back and forth? How quickly does a message arrive that somebody else has sent? And above all: how many lines can the server keep open at the same time? This last one is the actual challenge. 50,000 people who are only waiting quietly for a goal hardly cost any computing power. But each one occupies a line, and for each one the server has to remember who they are.</p>
{viz('k6ws')}
<h3>Follow one conversation</h3>
<p>In the animation it begins with an ordinary letter. &ldquo;Good day, may we change over to the telephone?&rdquo; The server answers with the number 101, &ldquo;changing over&rdquo;. From this moment on the same line is used differently. Then the user sends a message, and it comes back to him. This chat sends everything to everybody in the room, including the one who wrote it.</p>
<p>Look at the eighth step. There a message arrives that nobody in the script had asked for. Somebody else wrote something. This would not be possible with letters. Now set the number of other people in the chat to 3 and count the arrows. The user is not sending any more than before, and yet he is receiving more. In a room with 100 people, if each one writes one sentence, 100 sentences are sent and 10,000 are delivered. This is the arithmetic on which chat services break down, and you would never notice it with a test with two users.</p>
''', kw=['WebSocket', 'k6/websockets', 'real time', 'push messages', 'persistent connection'])

K.lesson('first', 'Your first WebSocket test', f'''
<h3>Meeting friends in a cafe with a notice</h3>
<p>You go into a cafe in which there is a large table. Whoever sits down is greeted by the waiter. Everything that somebody says is heard by everybody at the table. You sit down, say, &ldquo;One masala dosa please,&rdquo; hear yourself saying it, get up and leave.</p>
<p>The chat of Bytes Cafe works like this. And the script does precisely these four things.</p>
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
<h3>Why the script looks different</h3>
<p>Until now you could read a script from top to bottom. http.get, then check, then sleep. Here it is different, and it confuses everybody at first. In the script it does not say, &ldquo;Do this, then that.&rdquo; It says, &ldquo;When this happens, do that.&rdquo;</p>
<p>Think of instructions for a babysitter. You do not write, &ldquo;At 19:04 the child will cry, at 19:05 give it the bottle.&rdquo; You write, &ldquo;When it cries, give it the bottle. When the telephone rings, answer it. When we come home, you may go.&rdquo; You do not know when anything will happen, or in what order.</p>
<p>onopen: when the line is open, say what you want. onmessage: when somebody says something, count along, and after the second time hang up. onclose: when it is over, check whether you have heard two things.</p>
<p>The first line, new WebSocket(...), only begins to dial. The line after it is carried out at once, before anybody has answered. If you wrote ws.send directly underneath, you would be speaking into a telephone that is still ringing. This is the most common mistake with this subject. Always speak only after onopen.</p>
<h3>Reading the conversation</h3>
<p>In the output there are four lines, two per user. &ldquo;cafe: Welcome to the Bytes Cafe chat&rdquo;, then &ldquo;guest: one masala dosa please&rdquo;. The first is the greeting, the second is your own sentence coming back. Then the user hangs up.</p>
<p>In the report there is a new block, WEBSOCKET. ws_connecting, 1.41 milliseconds: this is how long it took until the line was open. ws_session_duration, 2.63: this is how long the whole conversation lasted. That is absurdly short, since nobody stayed. ws_sessions 2, two lines. Messages sent 4? We only sent two. In this version of k6 more is counted there than your own ws.send. So do not rely on this number without having compared it with a small test that you can count by hand.</p>
<p>The check says that both heard what they were supposed to hear. Notice where it is, in onclose. It could not be at the bottom of the function, since the function is long finished while the conversation is still going on.</p>
{note('The default function returns at once, but the iteration does not end until the connection is closed. k6 waits for the event loop to be empty, which is the main difference from older code that used k6/ws and its callback.', 'tip')}
<h3>When does a round end</h3>
<p>A reasonable question. The function has reached its end after a thousandth of a second. But the round is not over. k6 notices that there is still a line open, and waits. Only when all the lines are closed and no alarm clock is running any more does the round count as finished. This means that if you forget to hang up, the round never ends. The user sits there until k6 throws him out at the end, and in the report it says 0 completed iterations. If you ever see this, look for the missing ws.close().</p>
''', kw=['WebSocket test', 'onopen', 'onmessage', 'onclose', 'ws.send', 'ws.close'])

K.lesson('metrics', 'What a WebSocket test measures', f'''
<h3>What the telephone company measures</h3>
<p>A telephone company is not interested in what the sisters talk about. It looks at other things. How long does it ring before the connection is made? How long do people talk? How many calls are there at the same time? How many break off?</p>
<p>Such a set of numbers also exists for WebSockets, and k6 collects them by itself.</p>
{table(['Metric', 'Type', 'Meaning'], [
    ['ws_connecting', 'Trend', 'time for the connection request, the upgrade from HTTP'],
    ['ws_session_duration', 'Trend', 'time from connect to close'],
    ['ws_sessions', 'Counter', 'connections started'],
    ['ws_msgs_sent', 'Counter', 'messages sent'],
    ['ws_msgs_received', 'Counter', 'messages received'],
    ['ws_ping', 'Trend', 'time between a ping and its pong']])}
<h3>Which of them matters most</h3>
<p>ws_connecting is your first warning sign. If a server gets too many lines, it is precisely the picking up that becomes slow first. Whoever is already on the line hardly notices anything. Whoever wants to join has to wait. So a rule on this metric is a good first rule.</p>
<p>ws_session_duration you determine yourself, with your script. If you hang up after 30 seconds, it says 30 seconds. It only becomes interesting if it is shorter than you had planned. Then somebody has hung up, and it was not you. Servers often throw people out if nothing has been said for a minute. In between there are other devices that do so without telling anybody.</p>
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
<h3>138 messages from 30 conversations</h3>
<p>In the script five users stay in the room for half a second each. Then they hang up and come back. In three seconds that is six visits per user, 30 altogether. This is what ws_sessions says.</p>
<p>Each of them says one sentence. So 30 sentences and 30 greetings. But 138 messages were received. How does this come about? Because every sentence reaches everybody who is in the room at that moment. 138 minus the 30 greetings leaves 108. Divided by 30 sentences that is 3.6 listeners per sentence. There were never more than five in the room, and not all had arrived yet when somebody spoke. It fits.</p>
<p>This is worth a second thought. If you let 10 users in instead of 5, then twice as many sentences are spoken, and each is heard by twice as many. That is four times the work, not double. With 100 users in one room it is 400 times. When testing a chat, &ldquo;How many people are in one room?&rdquo; is therefore a more important question than &ldquo;How many people are there altogether?&rdquo;</p>
{deep('why a chat room multiplies messages', '<p>Each message in this room goes to every guest. With 5 VUs in the room, one message sent becomes 5 received. Real chat servers, live score feeds and multiplayer games behave the same way, so the number of messages received can grow with the square of the number of users. That fan out, not the number of connections, is often what breaks a real time server first.</p>')}
<h3>Measuring what people really feel</h3>
<p>One number is missing, and it is the one that the users care about: how long does it take until a message from me arrives at somebody else? You can build it yourself. When sending, write the time into the message. When receiving, subtract it from the time now. Put the result into a Trend of your own. This only works because in your test the sender and the receiver are on the same computer and have the same clock. With two computers the clocks would be a few milliseconds apart, and you would get negative times.</p>
''', kw=['ws_connecting', 'ws_session_duration', 'ws_msgs_sent', 'ws_msgs_received', 'WebSocket thresholds', 'fan out'])

K.lesson('many', 'Several connections in one VU', f'''
<h3>The person at the switchboard</h3>
<p>In old films you see people at a switchboard. In front of them are a hundred lines, on their head is a headset, and they keep them all going at the same time. They do not talk on one line until it is finished. They listen to where something is happening. A light goes on, they react, and go on listening.</p>
<p>A virtual user can do the same. He does not have to have only one line. If you open a website, your browser often keeps several open at the same time: one for the chat, one for messages, one for the map with the taxi. This is all still one person.</p>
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
<h3>Three lines, one user</h3>
<p>The loop opens three lines one after the other without waiting for the first. In the output you see: 1 open, 3 open, 2 open. Not in the order in which they were dialled, but in the order in which somebody picked up. Then they close one after the other, after 300, 600 and 900 milliseconds, as it says in the script.</p>
<p>There was one user and one round, and the round lasted for as long as the longest line, 0.9 seconds. In the report the average duration is 603 milliseconds. (300 + 600 + 900) ÷ 3 = 600. It fits.</p>
<h3>Why this saves money</h3>
<p>Imagine that you want to know whether your server can keep 20,000 lines open. With one line per user you need 20,000 users. Each one has their own copy of the script, and your computer runs out of memory. With 100 lines per user 200 users are enough. For the server there is no difference, it sees 20,000 lines.</p>
<p>Be honest about what you are testing in doing so. It is a test of the lines and not of the people. 200 users who each keep 100 lines open do not behave like 20,000 people. If you want to know whether the server can keep the lines, that is right. If you want to know what a visitor experiences, build it the way in which a visitor does it.</p>
{steps('Good habits for WebSocket tests', [
    'Always close every connection, or the iteration never ends until gracefulStop cuts it off.',
    'Use k6/timers setTimeout and setInterval for session length and periodic messages.',
    'Send ping with ws.ping() and use onpong to measure the round trip in ws_ping.',
    "Add tags in the params object, for example new WebSocket(url, null, { tags: { room: 'support' } }).",
    'For socket.io or STOMP, remember they add their own protocol on top of WebSocket frames.'])}
<h3>Two of the habits explained</h3>
<p>&ldquo;Send ping&rdquo;. In a long conversation in which nobody says anything, you sometimes ask, &ldquo;Are you still there?&rdquo; This is a ping, and the answer is a pong. With this you notice whether the line is still alive, and at the same time you measure how long the way there and back takes. In addition it prevents devices in between from thinking that nobody needs the line any more.</p>
<p>&ldquo;For socket.io&rdquo;. Many websites do not use the bare line. They have a collection of rules on top of it, a language of their own. There a message does not look like this: hello. It looks like this: 42[&ldquo;chat&rdquo;,&ldquo;hello&rdquo;]. If you simply connect and send hello, nobody answers. Look into the network view of your browser, choose the line, and read what is really being sent. Copy exactly this. Without this look you can guess for days.</p>
<h3>How many lines does a chat need: a full calculation</h3>
<p>A school with 1,200 pupils gets a chat. Before it is introduced, somebody should find out whether the server copes. Let us work out what such a test has to look like, step by step.</p>
<p>First the lines. In the lunch break about half of them have the app open. That is 600 lines at the same time. In the lessons it is perhaps 50. So the number rises from 50 to 600 within five minutes, when the bell rings. This is already a first finding: it is not the 600 that are dangerous but the ringing of the bell. 550 greetings in a few minutes, and opening is the expensive part.</p>
<p>Then the rooms. There are 40 classes with 30 pupils each. In each class about 15 are there during the break. Somebody writes a message every 20 seconds or so per class. 40 classes ÷ 20 seconds = 2 messages per second come in. Each is delivered to 15 people. 2 × 15 = 30 go out per second. This is nothing. Any small computer manages it.</p>
<p>Now the head teacher has an idea: one large room for the whole school. Suddenly 600 people are in the same room. If just one in 60 writes something in a minute, that is 10 messages per minute, so one every 6 seconds. Each goes to 600. That is 100 deliveries per second. And then somebody writes, &ldquo;No school tomorrow because of the snow!&rdquo;, and within one minute 300 people reply with a heart. 5 per second × 600 = 3,000 deliveries per second. This is a hundred times as much as in the classes, and nobody has done anything unusual.</p>
<p>So you write two scenarios. The first: 600 users, one line each, 40 rooms, one message every five minutes per person. It will be boring, and it is supposed to be. The second: 600 users in one room, and after two minutes half of them write something within 60 seconds. In both you measure how old a message is when it arrives, with the trick with the time in the message.</p>
<p>Then you go to the head teacher and say, &ldquo;The class rooms are no problem. The large room works for as long as only teachers may write in it.&rdquo; This is a decision that nobody would have been able to make without the calculation. And you see that the most important part of the test was done with a pencil.</p>
''', kw=['multiple connections', 'global event loop', 'k6/timers', 'ws.ping', 'socket.io'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Open a WebSocket, send a message, receive one and close it.</p>',
    '<p>Check messages, use timers for session length, and read the ws_ metrics.</p>',
    '<p>Hold several connections per VU, set thresholds on ws_connecting and messages, and model fan out.</p>',
    '<p>Test thousands of long lived connections, measure memory and file handles on the server, and combine WebSocket and HTTP scenarios.</p>')}
{note('The practice lab in your browser runs HTTP only, so the WebSocket examples here have no lab button. Download one and run it with k6 on your own computer against the Bytes Cafe server from Getting started 3.2.', 'tip')}
<h3>A wrong belief</h3>
<p>&ldquo;Our server handles 10,000 requests per second, so 10,000 WebSockets will be no problem.&rdquo; These are two different kinds of strength. A waiter who carries 200 plates per hour is good at running. Someone who listens to 200 people at the same time for three hours and remembers each of them is good at something else. An open line costs memory, a place in a table, and often a limit that nobody knows about until it is reached. Many operating systems allow a program about 1,000 open lines at first, until somebody raises this number. The first load test with WebSockets therefore very often stops at exactly 1,000 or 1,024, and everybody wonders about the round number. Now you know where it comes from.</p>
<h3>A second example: the taxi on the map</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Let us go through it once more with something else. You order a taxi. On your telephone a small car moves across the map. Every two seconds the driver&rsquo;s telephone tells the server where it is. The server passes it on to you. That is one line for the driver and one for you.</p>
<p>In a city on a Friday evening 4,000 taxis are on the road, and 3,000 of them have a customer who is watching. So 7,000 open lines. 4,000 ÷ 2 = 2,000 messages per second come in, and 1,500 go out. How would you test this? Two scenarios. The first are the drivers: they open a line, send a position every two seconds, and stay for half an hour. The second are the customers: they open a line, send nothing at all, only listen, and stay for six minutes. The most important measurement is how old a position is when it arrives. If it is three seconds, everything is fine. If it is 40, the customer is standing in the rain looking at an empty street, although the map says that the taxi is there.</p>
<p>In this example there is not a single ordinary request, and nevertheless you know everything that you need to write the test.</p>
''', kw=['beginner to expert', 'WebSocket skills'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a sheet of paper and write down three apps on your telephone that tell you something without your having asked: messages, a map, a game, a price. For each estimate how many lines are open at the same time in your town, and how many messages go over one line per minute. You will find that some have very many lines and hardly any messages, and others the other way round. These are two different tests.</p>
<p>Then set the animation to 4 messages and 3 other people. Before you play it, calculate how many arrows will come to the user: the greeting, his own sentences coming back, and those of the others. Compare. If you are wrong by one, it is probably the greeting.</p>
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
