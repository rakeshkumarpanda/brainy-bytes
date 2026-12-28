"""System Design interview questions. Built by ../build.py into data/interview/system-design.js and
content/system-design/interview-questions.html. The comment above each question names the chapter that the facts come
from (content/system-design/<chapter>.html, sources in tools/sd-build/*-topics, which cite the primary sources in each
topic file header). Worked numbers use the same rules of thumb as the chapters: a day has 86,400 seconds, one database
does about 20,000 simple reads per second. No question claims to be asked by a named company."""

SUBJECT = dict(
    sid='system-design', folder='system-design', subject='System Design', lang='py',
    title='System Design Interview Questions',
    intro='110 questions over the whole System Design subject, from the path of one request to staff level design: foundations and estimates, building blocks, data and storage, distributed systems theory, data in motion, backend engineering, production, the deciding question of each of the twelve case studies, the low level design round and the rounds for senior and staff roles. Answers are written the way you would say them, with the numbers worked out and the tempting wrong answer named. Output and Coding questions are Python programs that were really run.',
    sub='Answer out loud first, the way you would in the interview. Open the hint only if you are stuck, then compare your answer with the model answer and try the follow up questions.',
    must=[
        ['1', 'Foundations', 'The path of a request, round trips, DNS moves, the tail at scale, estimates, availability of a chain.'],
        ['2', 'Building blocks', 'Layer 4 and 7, hashing, health checks, cache failures, cache keys, queues, token buckets, search copies.'],
        ['3', 'Data and storage', 'Index order, lost updates, partition keys, LSM and B-tree, schema change, lag, failover, quorums, sketches.'],
        ['4', 'Distributed systems', 'No answer is not a no, fencing, logical clocks, CAP and PACELC, Raft, write skew, two phase commit.'],
        ['5', 'Data in motion', 'Order per key, acks, idempotency keys, outbox and inbox, sagas, replay, watermarks.'],
        ['6', 'Backend engineering', 'Cursors, ETags, deadlines, realtime, object level checks, tenants, pools, retries, metastable failure.'],
        ['7', 'Production', 'Signals, cardinality, burn rate, canary size, schema change without downtime, RPO and RTO, cost, keys.'],
        ['8', 'Case studies', 'One deciding question for each of the twelve cases, with the numbers that decide it.'],
        ['9', 'Low level design', 'Invariants first, look and take under one lock, wrappers in the right order, the new wish.'],
        ['10', 'Rounds and staff level', 'The practical round, build or buy, migrations, and what a staff answer adds.'],
    ],
)


def Q(id, topic, lv, q, hint, answer, explain, **more):
    item = dict(id=id, topic=topic, lv=lv, q=q, hint=hint, answer=answer, explain=explain)
    item.update({k: v for k, v in more.items() if v})
    return item


F, B, D, T = 'Foundations', 'Building blocks', 'Data and storage', 'Distributed systems'
M, E, P = 'Data in motion', 'Backend engineering', 'Production'
C, L, S = 'Case studies', 'Low level design', 'Rounds and staff level'

ITEMS = [
    # ================================================================ Foundations
    # sd-what-is-a-server
    Q('open-link', F, 'e',
      "What happens between typing an address and seeing the page, and where does the time go?",
      "Name, connection, lock, request, then the boxes behind the door.",
      "First the browser needs the IP address, so it asks DNS, unless the answer is already cached. Then it opens a TCP connection, which costs one round trip, and agrees on keys with TLS 1.3, which costs one more. Only now does the request leave. It reaches a load balancer, which picks an app server. The app looks into a cache and, on a miss, asks the database. The answer goes back the same way. On a first visit most of the time is spent on round trips and not on our code.",
      "<p>Take the chapter’s example. DNS 60 ms, TCP 40 ms, TLS 40 ms, request 20 ms, app 6 ms, cache 1 ms, database 10 ms, response 20 ms. That is 197 ms, and only 17 ms of it is work on our servers. On the next visit DNS is cached, the connection is open and the cache answers, so 20 + 6 + 1 + 20 = 47 ms remain.</p><p>The tempting wrong answer is a list of boxes without any times. It shows that you know the names. The times show why a faster database changes almost nothing for a first visitor who lives far away.</p>",
      points=["DNS, TCP, TLS, load balancer, app, cache, database and back", "Each handshake costs a round trip before the request can leave", "A return visit skips DNS, TCP, TLS and often the database"],
      follow=["Which of these steps does a CDN shorten, and which does it remove?", "How would you measure each step with curl?"]),
    # sd-what-is-a-server
    Q('read-the-error', F, 'e',
      "Users report four different errors: connection refused, a connection timeout, 502 and 504. What does each one tell you?",
      "Ask who gave the answer, and whether anybody answered at all.",
      "Each error points to a different box. Connection refused means that the machine answered, but no program listens on that port, so I check whether the server process is running. A connection timeout means that nobody answered at all, so I look at the network path, the firewall or the address. A 502 comes from a proxy that reached for the app server and got a broken answer or none, for example because the process died. A 504 also comes from a proxy, but here the app server took longer than the proxy was willing to wait, so I look for slow requests behind it.",
      "<p>The useful habit is to ask how far the request came. A refusal is a quick and definite no from the machine itself. A timeout is silence. A 502 or 504 proves that DNS, TCP, TLS and the load balancer all worked, because the load balancer wrote that answer.</p><p>The tempting mistake is to raise the timeout of the proxy when you see 504. The users then wait longer for the same slow query, and more requests pile up in the meantime.</p>",
      points=["Refused: no program on the port", "Timeout: silence on the path", "502: broken answer behind the proxy", "504: too slow behind the proxy"],
      follow=["You see 502 only during releases. What do you change?", "Why is a retry after a 504 on a payment dangerous?"]),
    # sd-what-is-a-server
    Q('loop-blocked', F, 'm',
      "A server with a single event loop answers thousands of users well. Then one user uploads a large picture for resizing and everybody waits. Why, and what do you change?",
      "Waiting is free for the loop. Calculating is not.",
      "An event loop serves many people with one thread because most requests only wait, for the database or for another service. While one request waits, the loop takes care of another. Resizing a picture is not waiting. It keeps the processor busy, and as long as it runs, the one thread cannot look at anybody else. So I move the calculation out of the loop. If the user needs the result now, a pool of worker processes does it. If the user can wait a little, I put a job into a queue and answer at once.",
      "<p>Put numbers on it. If the resize takes 800 ms and 500 requests arrive per second, then 400 requests are standing in front of the loop when it is done, although each of them needs only a few milliseconds.</p><p>The tempting answer is to add more servers. That makes the accident rarer for each user and does not remove it, since every server still stops while it calculates. The opposite reflex, to give up the event loop for threads, solves this case and gives away the low cost of thousands of open connections.</p>",
      points=["An event loop is good at waiting", "Processor work blocks everybody", "Worker pool for now, queue for later"],
      follow=["How many threads would you need for 300 requests per second that each take 50 ms?", "How would you notice a blocked loop in your metrics?"],
      kind='Scenario'),
    # sd-networking
    Q('handshake-out', F, 'm',
      "What does this program print, and what do the four lines tell you about a new connection?",
      "Handshake round trips plus one for the request itself.",
      "It prints 450, 350, 250 and 150. The time to the first byte is the number of handshake round trips plus one, times the round trip time, plus the work of the server. With a round trip of 100 ms and 50 ms of server work, TCP with TLS 1.2 needs 4 × 100 + 50 = 450 ms. TLS 1.3 saves one round trip, QUIC joins both handshakes into one, and 0-RTT sends the request in the very first packet.",
      "<p>The plus one is the request and its answer, and forgetting it is the most common slip. People answer 2 round trips for TCP with TLS 1.3 and get 250 ms, which is the value for QUIC.</p><p>The lines also show what a faster server can win. Halving the 50 ms saves 25 ms on every line, while the change from the first to the third line saves 200 ms. Reusing an open connection saves the handshakes for every protocol, so that comes first. 0-RTT has a price: its first packet can be recorded and sent again, so it is only for requests that may safely be repeated.</p>",
      kind='Output', lang='py',
      code='''RTT, SERVER = 100, 50
handshakes = {
    "TCP + TLS 1.2": 3,
    "TCP + TLS 1.3": 2,
    "QUIC": 1,
    "QUIC 0-RTT": 0,
}
for name, trips in handshakes.items():
    print(name, (trips + 1) * RTT + SERVER)''',
      acode='''TCP + TLS 1.2 450
TCP + TLS 1.3 350
QUIC 250
QUIC 0-RTT 150''',
      points=["First byte = (handshakes + 1) × round trip + server time", "Reuse connections first", "0-RTT only for requests that may be repeated"],
      follow=["Why can 0-RTT data be replayed although it is encrypted?", "What happens to these numbers when the server moves next to the user?"]),
    # sd-networking
    Q('hol-block', F, 'h',
      "HTTP/2 made your site faster at the office and slower for people on trains. How can that be, and does HTTP/3 help?",
      "Many streams, one ordered pipe.",
      "HTTP/2 sends all files of a page as streams inside one TCP connection. TCP promises to hand over the bytes in order. So when one packet is lost, everything behind it has to wait until the packet has been sent again, even the bytes of files that lost nothing. On a clean office line this almost never happens. On a train packets get lost all the time, and each loss stops the whole page. HTTP/3 runs over QUIC, which knows the streams itself. A lost packet then stops only the stream it belongs to, and the others go on.",
      "<p>This is called head of line blocking. HTTP/1.1 had several connections, so one loss stopped about one sixth of the page. HTTP/2 put everything on one connection, which saves handshakes and also puts all eggs into one basket.</p><p>The tempting answer is that HTTP/2 has larger headers or more connections. Both are the wrong way round. The honest limit of the good news is that HTTP/3 runs over UDP port 443. Some networks block it, so you keep TCP as a way back, and a load balancer has to route by the connection id, because the address of a phone changes when it moves from the train to the station network.</p>",
      points=["TCP keeps order for the whole connection", "One lost packet stops all HTTP/2 streams", "QUIC stops only the stream that lost something", "Keep a TCP fallback"],
      follow=["What breaks if the load balancer routes QUIC by client address and port?", "How would you prove that loss is the cause and not the server?"],
      kind='Scenario'),
    # sd-networking
    Q('dns-move', F, 'm',
      "You must move a shop to a new IP address without losing customers. The DNS record has a TTL of one day. What is your plan?",
      "Old notes live as long as the old promise.",
      "I start at least one day before the move, because a resolver that fetched the record a minute ago may keep it for a full day. First I lower the TTL to something short, for example 60 seconds, and wait out the old day. Now every copy in the world lives for at most a minute. Then I bring up the new servers next to the old ones and change the record. Both addresses keep serving while the traffic moves over. I watch the old address until it is quiet, switch it off some days later and raise the TTL again.",
      "<p>The order matters because lowering the TTL does not reach copies that were handed out before. With a TTL of 86,400 seconds the last old copy expires a day after the change. If you lower the value and move an hour later, a part of your customers still goes to the old address for up to 23 hours.</p><p>The tempting answer is to change the record and wait for DNS to spread. Nothing spreads in DNS. Resolvers ask again when their copy has run out, and you cannot restart the resolvers of other companies. Keeping the old address alive is the part that is forgotten most, and some clients hold an address even longer than they should.</p>",
      points=["Lower the TTL one old TTL before the move", "Serve from both addresses", "Change the record, watch the old side dry out", "Raise the TTL again"],
      follow=["What do you do when you have to move right now because the old site is burning?", "Why not keep a TTL of 60 seconds for ever?"],
      kind='Scenario'),
    # sd-networking
    Q('bgp-vanish', F, 'h',
      "On 4 October 2021 Facebook disappeared from the internet although its servers were healthy. What happened, and what would you copy into your own design from it?",
      "The DNS sites judged themselves and all came to the same verdict.",
      "The backbone between the data centres went down. The DNS sites of the company were built to withdraw their own route announcements when they could no longer reach the data centres, because a site that cannot see its data should not answer. That is a sensible rule for one broken site. On that day every site saw the same thing at the same time, so all of them stopped announcing, and from the outside the names could no longer be looked up. I take two lessons from it. An automatic check that removes a part must have a limit, so that it can never remove all of them. And the tools for the repair must not depend on the network that has failed.",
      "<p>Anycast lets many sites announce the same address, and routing brings each user to a near one. If one site withdraws, the users go to the next. If all withdraw, there is no next one.</p><p>The first guess of most people is an attack or an expired certificate. The servers were healthy and only unreachable. The same pattern returns in many places of this subject. A load balancer whose health checks all test the same database empties its own pool, and a watcher that lost its network declares forty machines dead in one second. In each case one shared cause looks like many separate failures.</p>",
      points=["Withdrawn routes, not dead servers", "A safety rule fired everywhere at once", "Limit how much an automatic check may remove", "Keep recovery tools independent"],
      follow=["How would you limit a health check so that it cannot empty the pool?", "Which of your own tools would stop working if your main network were gone?"]),
    # sd-numbers
    Q('tail-at-scale', F, 'h',
      "Each of your servers answers slowly in only one request of a hundred. A page asks 100 of them and waits for all. How many page views are slow, and what can you do?",
      "Count the lucky pages in which nobody was slow.",
      "About 63 percent of the pages are slow. A page is quick only if all 100 servers are quick, and that chance is 0.99 to the power of 100, which is about 0.37. So the rare case of one server becomes the normal case of the page. I have three tools against it. I ask fewer servers for each page. I answer without the last few, if the page is still useful. Or I send a second request to another copy when the first one takes unusually long, and I use whichever comes first.",
      "<p>With 10 servers it is 1 − 0.99<sup>10</sup>, about 9.6 percent. With 50 it is about 39 percent. The growth explains why every team can show a green dashboard while the product is slow.</p><p>The tempting answer is 100 percent, from 100 × 1 percent. That counts a page with three slow servers three times. The second tempting answer is to retry everything. A hedged request helps when the slowness is random, such as a pause on one machine. When all servers are overloaded, second tries add load at the worst moment, so you allow them only for the slowest few percent.</p>",
      points=["Slow pages = 1 − (1 − q)<sup>n</sup>", "The tail of a part is the normal case of the whole", "Ask fewer, do not wait for the last, hedge with a limit"],
      follow=["Why can you not average the p99 values of the 100 servers?", "When does a hedged request make things worse?"]),
    # sd-numbers
    Q('photo-estimate', F, 'm',
      "Estimate the load and the storage of a photo app with 100 million new photos a day of 200 KB each, kept in three copies. What does each number decide?",
      "Per second, then the peak, then the size. Each number ends in a decision.",
      "A day has 86,400 seconds, which I round to 100,000, so 100 million photos a day are about 1,000 per second. With a peak factor of three that is about 3,000 writes per second. The bytes are 100 million × 200 KB = 20 TB a day, and three copies make 60 TB a day, or about 22 PB in a year. The first number says that the rows about the photos are within reach of a database, perhaps with a few shards later. The second number says that the pictures themselves do not belong into a database at all. They go to an object store, and the browser should upload them there directly.",
      "<p>Check the network too, because it is often forgotten. At the peak 3,000 × 200 KB are 600 MB per second, or about 4.8 Gbit per second. If these bytes passed through our app servers, we would pay for them twice and the servers would do little else.</p><p>The tempting mistake is to forget the three copies and say 20 TB, or to slip by a zero. Writing 10<sup>8</sup> ÷ 10<sup>5</sup> = 10<sup>3</sup> protects you from the second one. The larger mistake is to stop after the calculation. An estimate that changes nothing in the drawing was not worth the minute.</p>",
      points=["Per second ≈ per day ÷ 100,000, then × the peak factor", "Storage = writes × size × days × copies", "Rows in the database, bytes in the object store"],
      follow=["How does the answer change if each photo is viewed 50 times?", "Which of your assumptions would you check first?"],
      kind='Design'),
    # sd-numbers
    Q('utilisation', F, 'h',
      "Your servers are 80 percent busy and a request takes 50 ms. Traffic grows a little, the servers reach 95 percent, and suddenly a request takes 200 ms. Why does so little growth hurt so much?",
      "Look at what is left, not at what is used.",
      "Because the waiting time depends on the free part of the server and not on the busy part. The rule of thumb is time inside equals the work divided by one minus the utilisation. If the work itself takes 10 ms, then at 80 percent a request spends 10 ÷ 0.2 = 50 ms inside. At 95 percent it is 10 ÷ 0.05 = 200 ms. The free part shrank from 20 to 5 percent, to a quarter, so the time became four times as long. That is why I plan with room to spare and scale before the machines look full.",
      "<p>The curve is flat for a long time and then turns upward. At 50 percent the same request takes 20 ms, at 90 percent 100 ms, at 99 percent a full second. The formula assumes that requests arrive irregularly, as they do from real people.</p><p>The tempting calculation adds the 15 percent of growth to the 50 ms and expects 58 ms. Waiting does not grow in a straight line. There is a second reason for the spare room. If you have four servers at 85 percent and one of them dies, the other three would need 113 percent, and then they fail one after the other.</p>",
      points=["Time inside = work ÷ (1 − utilisation)", "80 percent: 50 ms, 90 percent: 100 ms, 95 percent: 200 ms", "Leave room for growth and for one lost machine"],
      follow=["What load would you choose as the limit for a pool of four servers, and why?", "Why is the average processor use of a day a poor signal here?"]),
    # sd-requirements
    Q('chain-availability', F, 'm',
      "A request needs a load balancer with 99.99 percent, an app with 99.9 percent and a database with 99.9 percent availability. What can you promise, and how do you get higher?",
      "In a row you multiply.",
      "All three must work, so I multiply: 0.9999 × 0.999 × 0.999 is about 0.9979, which is 99.79 percent. In a month of 43,200 minutes that is about 91 minutes of failure. The whole is always worse than its worst part, so I could not even promise 99.9. To get higher I either add copies of the weak parts, or I make the request independent of a part, for example by serving a slightly old answer from a cache when the database is away. Two copies of the app that fail independently are both down only in 0.001 × 0.001 of the time.",
      "<p>The word independently carries the whole second half of the answer. Two copies that get the same faulty release at the same moment fail together, and then the formula 1 − (1 − A)<sup>2</sup> says nothing. The same holds for one power line or one shared setting. So copies go into different zones and get new versions one after the other.</p><p>The tempting answer is the average of the three, about 99.93 percent. Availabilities in a row never average. A close relative is the promise of 99.99 percent for a service that cannot work without a payment provider with 99.9. It cannot be kept unless you have a second provider or can take orders without the first one.</p>",
      points=["In a row: multiply", "Copies: 1 − (1 − A)<sup>k</sup>, only if failures are independent", "Fewer hard dependencies beat better parts"],
      follow=["Which shared causes would make two copies fail together in your system?", "What does your page show while the database is away?"]),
    # sd-requirements
    Q('vague-wish', F, 'e',
      "A product manager says that the new checkout must be fast and always available. How do you turn this into something you can build?",
      "Every vague word becomes a number with a place where it is measured.",
      "I ask what fast and available mean for this checkout and then offer numbers, because a person can correct a number more easily than invent one. For example, 99 percent of the payments answer within 800 ms, measured at the load balancer. For availability I say 99.9 percent of valid requests succeed over 30 days, and I translate it: that allows about 43 minutes of complete failure in a month. I ask whether this is acceptable and what it is worth to go further, since each additional nine divides the time by ten and costs much more. Finally I write down what we will not do in the first version.",
      "<p>A requirement needs four parts: what is measured, where, over which time, and what happens when it is missed. The gap below 100 percent is the error budget. It is useful, because it says how much risk a release may take. When it is used up, risky changes stop until the service is stable again.</p><p>The tempting answer is to promise 100 percent. Nobody can keep that, and the user could not even notice it, since his own network fails more often. The opposite mistake is to write down fast and available and start drawing. Then every later quarrel has no number that could end it.</p>",
      points=["Replace each vague word with a number", "Say where and over which window it is measured", "99.9 percent is about 43 minutes in 30 days", "Write down what is left out"],
      follow=["Why measure at the load balancer and not in the app?", "What is the difference between an SLO and an SLA?"],
      kind='Scenario'),
    # sd-interview-method
    Q('no-cache-please', F, 'm',
      "In a design round your estimate shows 2,300 reads and 4,000 writes per second at the peak. The interviewer asks where you would put the cache. What do you say?",
      "What breaks without it.",
      "I would not add one yet, and I say why. One database can do about 20,000 simple reads per second, so 2,300 reads are a small part of what it can carry. A cache would bring copies that can be old, one more part that can fail and a cold start after a restart, and it would buy us nothing that the requirements ask for. The writes are the larger number here, and a cache does not help with writes. So I would rather spend the minute on how we take in 4,000 writes per second without losing any. Then I name the number at which I would change my mind, for example when reads come close to half of what the database was measured at.",
      "<p>The question tests whether your boxes come from the numbers or from habit. Most famous examples are read far more often than they are written, so many people draw a cache before they have calculated anything. This system is the other way round.</p><p>The tempting answer is to add Redis because it never hurts. It does hurt a little, every day, in the form of stale data and more things to operate. It is just as wrong to say that caches are bad. With thirty times as many reads the answer would be different, and saying so shows that you decide by the number.</p>",
      points=["Compare the load with what one machine was measured at", "Every box needs a requirement that breaks without it", "Name the number that would change the decision"],
      follow=["At which read load would you add a replica before a cache?", "How do you protect 4,000 writes per second from a crash?"],
      kind='Design'),

    # ================================================================ Building blocks
    # sd-load-balancing
    Q('l4-l7', B, 'e',
      "What is the difference between a layer 4 and a layer 7 load balancer, and when does the difference hurt?",
      "Envelope or letter. Connection or request.",
      "A layer 4 balancer sees addresses and ports, like the outside of an envelope. It chooses a server once, when a connection opens, and from then on it passes bytes. A layer 7 balancer ends the connection, reads the HTTP request and can choose a server for every single request, by path, header or load. Layer 4 is simpler and very fast. Layer 7 can route, retry and add headers, and it usually ends TLS. The difference hurts with long connections. If ten clients each keep one connection open and I add a server behind a layer 4 balancer, the new server gets nothing until somebody connects again.",
      "<p>This is a common surprise with gRPC and other protocols over HTTP/2, because many requests share one connection for hours. The pool looks balanced by connections and is badly balanced by requests. The cure is a layer 7 balancer, a client that knows several servers, or a limit on how long a connection may live.</p><p>The tempting answer is that layer 7 is newer and therefore better. Large sites use both, layer 4 in front because it can spread packets over many machines, and layer 7 behind it, where the decisions need the content.</p>",
      points=["Layer 4: one choice per connection", "Layer 7: one choice per request, reads the content", "Long connections stay where they are"],
      follow=["Why must the first trusted proxy overwrite X-Forwarded-For?", "How do you take a server out of the pool without breaking open requests?"]),
    # sd-load-balancing
    Q('least-conn-trap', B, 'h',
      "A server in the pool is broken and answers every request with an error within 2 ms. Which balancing rule hurts your users most, and what do you change?",
      "Which server always looks free.",
      "Least connections hurts most. The broken server finishes at once, so it never has open requests and always looks like the freest one. The balancer therefore sends it nearly everything. In the simulation of our chapter that was 85 percent of the traffic, while round robin gave it only its fair share. I keep a rule that looks at open requests, because it is good for normal days, but I count errors as well and take a server out for a while when its answers fail. That is called a passive health check, and it works on real traffic within seconds.",
      "<p>Round robin loses only the share of that one server, one request in five in a pool of five. Least connections loses far more. The rule that is cleverer on a good day is more dangerous on a bad one.</p><p>The tempting answer is a faster active health check. It helps, but only if the check itself fails, and a small check page may work while the real requests do not. The time to notice is about interval times threshold, so 5 seconds and three failures mean about 15 seconds of errors. Another good habit is to look at two random servers and take the one with fewer open requests. It avoids the crowd that forms when many balancers all pick the same best server.</p>",
      points=["Failing fast looks like being free", "Combine open requests with an error count", "Time to notice ≈ interval × threshold"],
      follow=["How many servers may a passive check remove at most, and why do you need a limit?", "Why does picking the better of two random servers work so well?"],
      kind='Scenario'),
    # sd-load-balancing, sd-partitioning
    Q('modulo-out', B, 'm',
      "You go from 4 to 5 cache servers. What does this program print, and what does it mean for the database behind the cache?",
      "How many numbers have the same remainder for 4 and for 5.",
      "It prints 800 200. With hash modulo the number of servers, 800 of 1,000 keys get another server when the fifth one joins. Those keys are not on their new server, so for a while 80 percent of the lookups miss and go to the database. With consistent hashing only the keys that the new server takes over have to move, which is about one in five, so 200.",
      "<p>A key stays only if its remainder is the same for 4 and for 5. The pattern repeats every 20 numbers, and within 20 only 0, 1, 2 and 3 agree. That is 4 of 20, so 80 percent move. On a ring the servers and the keys lie on a circle, and each key belongs to the next server clockwise. A new server takes a piece from its neighbours and leaves everybody else alone.</p><p>The tempting answer is that a fifth of the keys move, because one of five servers is new. That is the fair number, and only a ring or a fixed table reaches it. If the database was built for the misses of a warm cache, say 5 percent of the reads, then 80 percent misses are sixteen times the load. This is how adding a cache server can bring a site down.</p>",
      kind='Output', lang='py',
      code='''keys = range(1000)
moved = sum(k % 4 != k % 5 for k in keys)
fair = len(keys) // 5
print(moved, fair)''',
      acode='800 200',
      points=["hash mod N moves most keys when N changes", "A ring moves about 1 in N", "Moved keys are misses, and misses are database load"],
      follow=["Why does each server get many points on the ring?", "Why does Redis Cluster use a modulo and still not have this problem?"]),
    # sd-load-balancing
    Q('deep-health', B, 'h',
      "Every app server checks the database inside its health check, so that a broken server is found early. The database becomes slow for a minute. What happens?",
      "One cause, ten identical verdicts.",
      "All servers fail their check at the same moment, because they all ask the same database. The load balancer then removes all of them, and a site that was slow is now completely down, although not one app server was broken. When the database recovers, the servers come back together and rush at it. So the check that decides about the pool should only test what belongs to this one server: does the process answer, are its threads alive, has it finished starting. The state of the database belongs on a dashboard and in an alarm, not in the decision to remove a server.",
      "<p>Ask of every check what the reaction will change. Removing a server helps if this server is the problem. If the shared database is the problem, removing servers only takes away the ones that could still show a cached page or a friendly message.</p><p>The tempting answer is that a deep check is better because it finds more. It does find more, and it reacts to all of it with the same hammer. Many balancers have a safety net and keep sending traffic when all servers look unhealthy. That is called failing open. It is good to have and not something to build on. The same mistake exists in Kubernetes, where a liveness probe that asks the database restarts every copy at once.</p>",
      points=["A shared dependency fails all checks together", "Test only what a removal would cure", "Limit how much of the pool may be removed"],
      follow=["Where would you show that the database is slow?", "What should a readiness check test while the server is starting?"],
      kind='Scenario'),
    # sd-caching
    Q('delete-not-update', B, 'm',
      "In the cache-aside pattern, why do you change the database first and then delete the cached copy, instead of writing the new value into the cache?",
      "Two writers, two places, no common order.",
      "The database is the truth, so it changes first. If the program dies after that, the cache holds an old copy until its time to live runs out, which is limited damage. If I changed the cache first and then the database refused, everybody would read a value that never existed. I delete and do not update, because two writers can overtake each other. Writer one saves 10 and writer two saves 12 in the database. If writer one is slower on the way to the cache, it puts 10 there last, and the old value stays. A deletion has no order problem, since deleting twice gives the same result.",
      "<p>One small race remains. A reader misses, reads the old value from the database and is slow. In the meantime a writer changes the value and deletes the copy. Then the reader stores the old value. A time to live limits how long this lasts. A lease closes it: the reader gets a token with its miss, the deletion destroys the token, and the cache refuses the late store.</p><p>The tempting answer is to update both so that the next reader has a hit. You save one miss and gain a class of errors that shows up only under load and that nobody can reproduce.</p>",
      points=["Truth first, copy second", "Deletions can be repeated and reordered", "A TTL limits every mistake", "A lease closes the last race"],
      follow=["When is write-behind the right choice, and what can it lose?", "What do you do if the deletion itself fails?"]),
    # sd-caching
    Q('single-flight', B, 'h',
      "A popular page is read 500 times per second and takes 0.4 seconds to build. When its copy expires, the database suffers. Write a small helper that lets only one caller build the value.",
      "One lock for each key, and look again after you have the lock.",
      "Without protection, 500 × 0.4 = 200 readers miss before the first new copy is stored, so the same query runs 200 times at once. This is a cache stampede. My helper keeps one lock for each key. The first caller takes the lock and builds. The others wait for the lock, and after they get it they look into the cache again and find the finished value. The second look is the important line. Without it the 200 callers would build one after the other instead of side by side.",
      "<p>The test starts eight threads for the same key, and the build runs once. The guard around the dictionary of locks is needed because two threads could otherwise create two different locks for one key.</p><p>This works inside one process. With 50 app servers you still get up to 50 builds, which is usually fine and far better than 200 for each. For one build in the whole fleet you put the lock into Redis with an end time. In production I also serve the old copy while the new one is built, so that nobody waits at all, and I add a random part to the time to live, so that a thousand keys stored together do not expire together. The tempting repair is a longer time to live. It makes the accident rarer and not smaller.</p>",
      kind='Coding', lang='py',
      acode='''import threading, time

class OneBuilder:
    def __init__(self):
        self.values, self.locks = {}, {}
        self.guard = threading.Lock()

    def get(self, key, build):
        if key in self.values:
            return self.values[key]
        with self.guard:                      # one lock object for each key
            lock = self.locks.setdefault(key, threading.Lock())
        with lock:
            if key not in self.values:        # look again, somebody may have built it
                self.values[key] = build(key)
            return self.values[key]

builds = []
def slow(key):
    builds.append(key)
    time.sleep(0.05)
    return key.upper()

cache = OneBuilder()
threads = [threading.Thread(target=cache.get, args=("page", slow)) for _ in range(8)]
for t in threads: t.start()
for t in threads: t.join()
print(len(builds), cache.values["page"])      # 1 PAGE''',
      points=["Queries at once ≈ reads per second × build time", "One lock per key, second look inside the lock", "Serve the old copy, add jitter to the TTL"],
      follow=["What happens to the waiting callers if build raises an error?", "How would you add an expiry without bringing the stampede back?"]),
    # sd-caching
    Q('cold-cache', B, 'h',
      "60,000 reads per second arrive, the cache answers 90 percent of them, and the database can do 20,000 per second. Is this design safe?",
      "Calculate the minute after the cache has restarted.",
      "On a normal day it is comfortable. Ten percent of 60,000 are 6,000 reads for the database, less than a third of what it can do. It is not safe on the day when the cache restarts empty, because then all 60,000 go to the database, three times its limit. And it does not recover by itself. The queries run into their timeouts, so no answer is ever stored, and the cache stays empty. I need a limit on how many queries may run at the database at the same time. Some of them then finish, their results fill the cache, and the load falls. The rest of the visitors get an old copy or an honest please try again.",
      "<p>A hit rate hides load. With 95 percent hits the hidden load is twenty times what the database sees. So calculate the cold case for every cache and decide which of three things you want: a database that can bear it, a cache on several machines that do not fail together, or a limit in front of the database.</p><p>The tempting answer is that 6,000 is well below 20,000, so all is well. The second tempting answer is to retry failed queries. That adds load to a database that is already three times over its limit and keeps the system down after the cause has gone.</p>",
      points=["Look at the misses and at the empty cache", "A cold cache may never warm up without a limit", "Return slowly, share by share"],
      follow=["How would you fill a new cache before it gets traffic?", "How do you test this case without hurting customers?"],
      kind='Scenario'),
    # sd-cdn-edge
    Q('cdn-language', B, 'm',
      "After you put a CDN in front of the site, some visitors in Spain see the page in German. The hit rate looks excellent. What went wrong?",
      "What decides the answer, and what decides the key.",
      "The page depends on the language header of the browser, but the CDN stores it under the address alone. The first visitor after each expiry decides which language all the others get. So the cache key is missing something that changes the answer. I would give each language its own address, such as /de and /es, because then the key is right by itself and people can share a link. If the address has to stay the same, I add the language to the key, but a cleaned one with only our five languages, and not the raw header, which comes in very many forms.",
      "<p>A key must contain everything that changes the answer and nothing else. Too little gives wrong pages. Too much gives many copies that are hardly ever hit. With 5 languages, 4 screen sizes and 2 kinds of compression there are 40 forms of one page, and in 50 cities up to 2,000 copies.</p><p>The high hit rate is the tempting trap. It looks like success, and it is high because different answers were thrown together. The same mistake becomes dangerous with private pages. If an account page can be stored under a public looking address, the next visitor gets the data of a stranger. So pages for one person are marked as private or no-store, and a shared cache stores only what the origin has clearly marked as public.</p>",
      points=["Key = everything that changes the answer, nothing else", "Separate addresses for languages are simplest", "A wrong hit is worse than a miss"],
      follow=["How would you find out from outside which copy the CDN served?", "Which header keeps an account page out of every shared cache?"],
      kind='Scenario'),
    # sd-cdn-edge
    Q('edge-worse', B, 'x',
      "A team moves its page builder from the data centre to the edge, close to the users, to make it faster. The page now takes six times as long. What did they overlook?",
      "Count the trips on both sides of the program.",
      "They looked only at the distance to the user and not at the distance to the data. The program asks the database six times, one query after the other. Before, it stood next to the database, so the queries were nearly free and the user paid one trip of 150 ms. Now the user is close, and each of the six queries crosses the 150 ms, so the page takes 900 ms. A program should stand next to the partner it talks to most. So I would move it back, or keep a thin part at the edge that only does what needs no data, or bring the six queries down to one.",
      "<p>By hand: before, 1 × 150 = 150 ms. After, 6 × 150 = 900 ms. The edge wins only when the number of trips to the data is smaller than the number of trips to the user, for example for redirects, a check of a signed cookie, or a page whose data is already cached at the edge.</p><p>The tempting diagnosis is that the edge platform is slow or needs more memory, because the promise of the edge is to be near the user. Nearness has two sides. The other frequent surprise is the way of failing. Many cities share one configuration, so a rule that is wrong is wrong everywhere within seconds. The outages at Cloudflare in 2019 and at Fastly in 2021 both began with a small change that took effect in all places at once.</p>",
      points=["Put the program next to the partner it talks to most", "6 queries × 150 ms = 900 ms", "Edge work should need no origin data", "Roll out edge rules in steps"],
      follow=["The six queries do not depend on each other. How does that change the numbers?", "Which parts of a login could safely run at the edge?"],
      kind='Scenario'),
    # sd-blob-storage
    Q('upload-order', B, 'm',
      "Design the upload of a profile video of up to 2 GB. Which way do the bytes take, and in which order do you write the row and the file?",
      "The app gives permission, and only orphans may remain after a crash.",
      "The bytes should not pass through my app servers. The browser asks the app for permission, and the app checks the user and the size and returns a signed address that allows exactly one action on one key for a short time. Before that, the app writes a row with the state waiting. The browser then uploads directly to the object store, in parts, so that a broken line costs one part and not two gigabytes. When the upload is complete, the app checks the object and sets the row to ready. Only ready rows are shown. So if anything dies in between, there is at most a file or a waiting row that nobody sees, and a cleaner removes both after a day.",
      "<p>There is no transaction over a database and an object store, so I choose the order whose failure does no harm. An unused file costs a little money. A visible row without a file is a broken picture on every page. For a deletion it is the other way round: first the row, then the file.</p><p>The signature covers the method, the key, the limits and the end time. A user can read the address and change the key from 17 to 18, but then the signature no longer fits. What is not signed is not protected, so the size limit has to be part of it. The tempting design sends the file through the app because that is easy to write. At 100 uploads at once your servers then hold hundreds of gigabytes on their way and serve nobody else.</p>",
      points=["Signed address: one action, one key, short life", "Upload in parts, repeat only the broken part", "Waiting, upload, check, ready", "Only orphans may remain, and a cleaner finds them"],
      follow=["How do you find unfinished multipart uploads that cost money?", "The store has eleven nines of durability. Why do you still need versions?"],
      kind='Design'),
    # sd-queues
    Q('job-twice', B, 'm',
      "A worker takes a message from a queue, pays out money and crashes before it confirms the message. What happens next, and how do you make it safe?",
      "The queue lends. It does not know what you did.",
      "The queue only lends the message. Because no confirmation arrives before the visibility timeout, the queue gives it to another worker, and the money is paid out twice. The queue is right to do so, because it cannot know whether the first worker did the job. So I expect every message to come more than once and make the second time harmless. I save the id of the message and the change of the balance in the same database transaction, with a unique key on the id. If the message comes again, the insert of the id is refused, I change nothing and confirm.",
      "<p>The same transaction is the point. If I store the id first and crash, the money never moves, because the id says that it is done. If I move the money first and crash, it moves twice. Only together are both right.</p><p>The tempting answers are to confirm before the work, which loses the job when the worker dies, and to raise the timeout to an hour, which hides crashes for an hour. For long jobs a heartbeat is better. It extends the loan while the worker is alive, so 30 seconds are enough to find a dead one. If the payout goes to a bank and not to my own table, my transaction does not reach it. Then I pass the id on as an idempotency key.</p>",
      points=["At least once: expect repetitions", "Id and effect in one transaction", "Heartbeat for long jobs, not a huge timeout", "Outside systems get an idempotency key"],
      follow=["After how many tries does a message go to the dead letter queue, and who looks there?", "How long do you have to keep the ids?"],
      kind='Scenario'),
    # sd-rate-limiting
    Q('token-bucket', B, 'm',
      "Write a token bucket rate limiter. It should allow short bursts and need no background job. Then say what changes when 20 servers share one limit.",
      "Store the count and the time of the last look, and fill up when somebody asks.",
      "A bucket has a size and a rate. A request takes one token, and an empty bucket means no. I do not need a timer that drops tokens in. I store how many tokens there were and when I last looked, and at the next request I add the tokens of the time that has passed, up to the size. In any span of t seconds at most size plus rate times t requests pass. With 20 servers the count has to live in one place, for example in Redis, and the look and the change must be one step there. If two servers read 1 token at the same moment, both would let their request pass, so I put the code below into a Lua script and use the clock of Redis.",
      "<p>In the test the bucket holds 3 and refills 2 per second. Three requests at time 0 pass and the fourth is refused. After half a second exactly one token is back, so one passes and the next is refused.</p><p>The tempting alternative is a counter for each minute of the clock. It lets through twice the limit around the border, 100 at 11:59:59 and 100 more at 12:00:00. A refusal should be a 429 with Retry-After, given before any expensive work. Decide as well what happens when Redis is away. A limiter that protects a public API lets requests pass, keeps a local limit and raises an alarm. A limiter that protects a password form must not do that.</p>",
      kind='Coding', lang='py',
      acode='''class TokenBucket:
    def __init__(self, size, rate):
        self.size, self.rate = size, rate
        self.tokens, self.seen = size, 0.0

    def allow(self, now):                    # the clock comes from outside
        passed = now - self.seen
        self.tokens = min(self.size, self.tokens + passed * self.rate)
        self.seen = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

b = TokenBucket(size=3, rate=2)
print([b.allow(t) for t in (0, 0, 0, 0, 0.5, 0.5)])
# [True, True, True, False, True, False]''',
      points=["Lazy refill from the time that passed", "At most size + rate × t in t seconds", "Shared count: one atomic step in Redis", "Decide: fail open or fail closed"],
      follow=["Why should the script take its time from Redis and not from the app server?", "Every customer keeps to the limit and the server is still overloaded. What now?"]),
    # sd-search
    Q('search-copy', B, 'h',
      "Your program saves a product in the database and then sends it to the search index. Some products can never be found. Why, and how do you build it so that the index always catches up?",
      "Two writes that cannot succeed or fail together.",
      "The two writes are independent. If the process dies between them, or the index refuses for a moment, the database has the product and the index does not, and nothing in the system remembers that something is missing. I treat the index as a copy that can always be made again. In the same transaction as the product I write a row into a table of changes. A separate worker reads this table, sends the changes to the index and marks what is done. After a crash it goes on where it stopped. Each change carries a version, so that an old one can never replace a newer one.",
      "<p>For a new analyzer or a repair I build a second index next to the first, feed both, compare the counts and then switch an alias. 200 million documents at 8,000 per second with 500 changes per second going on need 200,000,000 ÷ 7,500 seconds, about 7.4 hours, and nobody notices the switch.</p><p>The tempting repair is to retry the second write in the same request. It helps against a short failure of the index and not against a crash of the program itself. Sending to the index first only turns the error around, and then people find products that do not exist. If a product is in the index and still not found, look at the analyzer. The question must go through the same steps as the text, or teapots will never meet teapot.</p>",
      points=["The index is a copy, the database is the truth", "Table of changes in the same transaction", "Versions against old updates", "Rebuild next to it and switch an alias"],
      follow=["The search is over private files. Why is it wrong to remove forbidden hits after taking the best ten?", "How would you measure that the index is behind?"],
      kind='Scenario'),

    # ================================================================ Data and storage
    # sd-db-basics
    Q('index-order', D, 'm',
      "A page shows the newest 20 orders of one customer, and the orders table has 50 million rows. Which index do you create, and why is the order of its columns important?",
      "What do you search by, and what do you sort by.",
      "I create one index on customer_id and then placed_at. An index is a sorted list. With this order all orders of one customer are neighbours, and among them they are already sorted by time. So the database goes to the place of the customer, reads the last 20 entries and stops. That is a handful of pages out of a table of hundreds of thousands. If I turned the columns round, the newest orders of all customers would lie next to each other, and the database would have to walk past those of strangers until it had found 20 of mine.",
      "<p>The rule is: first the columns that you compare with an exact value, then the column that you sort by or search a range in. A B-tree over a million rows is about three levels deep, so one lookup reads about 4 pages with the page of the table.</p><p>The tempting answer is an index on each column alone. The database can use one of them and then has to sort or filter the rest itself. The other reflex is a cache. It hides the missing path for visitors who come twice and does nothing for the first visit. Keep the price in mind too. Each index is changed by every insert, so a table with six indexes writes seven places for each new row.</p>",
      points=["Exact columns first, sort column second", "Neighbours in the index are cheap to read", "Every index is paid for with each write"],
      follow=["Why does the planner ignore an index when 90 percent of the rows match?", "What would you look at in EXPLAIN ANALYZE first?"]),
    # sd-db-basics
    Q('lost-seat', D, 'e',
      "Two buyers buy at the same moment. Both transactions read that 10 seats are free and both write 9. Both used BEGIN and COMMIT. Why is one sale missing, and how do you fix it?",
      "All or nothing is not the same as one after the other.",
      "BEGIN and COMMIT promise that my changes happen completely or not at all. They do not promise that nobody else reads the same number in between. At the usual level, read committed, both read 10, both calculate 9, and the second write covers the first. This is called a lost update. The simplest repair is to let the database read and write in one step: UPDATE show SET seats = seats − 1 WHERE id = 7 AND seats > 0. The row is locked during the statement, so the second buyer waits, sees 9 and writes 8. Then I check how many rows were changed. Zero means that the show is sold out.",
      "<p>If the program must think between reading and writing, there are two other ways. SELECT ... FOR UPDATE takes the lock at the reading, so the second buyer waits longer. Or the row carries a version number, and the write says WHERE version = 4. Whoever changes zero rows starts again.</p><p>The tempting repair is to read the value a second time before writing. That makes the gap smaller and leaves it open. The accident becomes rare, which makes it harder to find and not less expensive.</p>",
      points=["A transaction alone does not stop a lost update", "One statement with a condition closes the gap", "Look at the number of changed rows"],
      follow=["Why should you not wait for a payment service while the row is locked?", "What happens with this row when 1,000 orders per second want it?"]),
    # sd-data-models
    Q('hot-partition', D, 'h',
      "You store chat messages in a wide column store such as Cassandra. What is your key, why does it contain a piece of time, and what still goes wrong in a very loud channel?",
      "The first part picks the machine, the second part sorts.",
      "My partition key is the channel together with a bucket of time, and the clustering key is the message id, newest first. The partition key picks the machine, so all messages of a channel for some days lie together, already sorted, and the newest 50 are one short read. The bucket is needed because a channel lives for years, and without it the partition would grow without end. I choose its length from the traffic, so that a partition stays below about 100 MB. What still hurts is one channel in which everybody reads the same new messages at once. They all go to one machine and its copies, and more machines do not help. Then I join equal requests that arrive together and cache the newest messages.",
      "<p>By hand: 50,000 messages a day of 250 bytes are 12.5 MB a day, so a bucket of 8 days reaches the 100 MB. Discord wrote in 2017 that it used about ten days with this kind of key, and in 2023 that a big announcement in a large channel still overloaded single machines.</p><p>The tempting wrong key is the channel alone, which works in every test and fails after a year. The other extreme hurts too. If quiet channels with one message a week use buckets of one day, then reading 50 messages means asking up to 350 mostly empty partitions. The size of the bucket has to fit the channel.</p>",
      points=["Partition key = place, clustering key = order", "Buckets keep partitions bounded", "One hot key is cured by asking less, not by more machines"],
      follow=["How do you find the right bucket when a reader scrolls back?", "Which question about messages can this table not answer?"],
      kind='Design'),
    # sd-storage-engines
    Q('lsm-or-btree', D, 'h',
      "Somebody says that an LSM tree is always better for writing than a B-tree. When is that true, when is it false, and what bill comes later?",
      "Count the bytes that reach the disk for each byte of news.",
      "It is true when the writes hit random places in a table that is much larger than memory. A B-tree changes a page in place, so for 100 bytes of news it may write a page of 8 KB into its log and later the same page into the table. That is about 166 times the news. An LSM tree collects changes in memory and writes sorted files one after the other. It is false when many changes meet in the same page. If forty changes share the page, the B-tree falls to about 5 times, while the LSM tree in our example stays at 34, because it merges its files again and again. That merging is the later bill. If it cannot keep up, the store stops accepting writes for a while.",
      "<p>So ask three things: how much is written, how many places are read and how much space is used for each byte of data. No engine makes all three small. A read in an LSM tree may ask several files, and a Bloom filter for each file avoids most of these looks.</p><p>The tempting shortcut is to choose by the name of the product. Look at your keys first. Random keys such as UUID version 4 are the bad case for a B-tree, because each insert needs another page. In the measurement of our chapter they left 187 entries on a page and not 259. Keys that grow with time keep the inserts together. And do not let an LSM store fill the disk to 95 percent. A deletion writes a mark first, and the space comes back only after a merge, which needs free space itself.</p>",
      points=["Random writes in a huge table favour the LSM tree", "Many changes per page favour the B-tree", "Compaction is a debt that must be paid", "Deleting makes an LSM store fuller at first"],
      follow=["Which graph tells you that compaction is falling behind?", "Why would you use a column store for reports?"]),
    # sd-encoding
    Q('add-a-field', D, 'm',
      "You add a field to a message that travels through a queue. Servers are updated one by one, and old messages wait in the queue. How do you make sure that nothing breaks?",
      "Old reads new, and new reads old.",
      "During a rolling update old and new programs run side by side, and old messages are still there. So both directions must work. New programs must read old messages, which is called backward compatible, and old programs must read new messages, which is called forward compatible. I add the field as optional with a default. Then a new reader that meets an old message uses the default, and an old reader ignores the field it does not know. In Protocol Buffers I take a new number and never use an old number again. If I need to remove or rename something, I do it in steps: add the new one, write both, copy, switch the readers, and remove the old one at the end.",
      "<p>Without a default the order matters. A new reader then cannot live with old messages, so the writers go first, and the queue must be empty of old messages before the readers follow. A default makes the order free, and it also makes the way back safe, because after a rollback an old program meets messages of the new one.</p><p>The tempting belief is that a green schema check is enough. A schema checks the shape and not the meaning. If a release adds the value refunded to a text field, every check is green, and an old server that treats everything except open as ready will ship refunded orders. New values need the same care as new fields: first teach the readers, then let a writer send it.</p>",
      points=["Backward: new reads old. Forward: old reads new", "A default gives both", "Never reuse a field number", "Shape can be compatible while the meaning is not"],
      follow=["Why is a rename neither backward nor forward compatible in Avro?", "How can a service in the middle lose the new field?"],
      kind='Scenario'),
    # sd-replication
    Q('read-own-write', D, 'm',
      "A user changes his profile, the page reloads, and he sees the old profile. A minute later all is fine. What is happening, and how do you repair it without sending all reads to the primary?",
      "Which copy answered, and how far had it come.",
      "The write went to the primary, and the reload was answered by a replica that had not received the change yet. The user does not read his own write. I give the user a mark. After the write the server returns the position in the log at which the change lies, and the user’s next requests carry it. A replica answers only if it has reached this position. Otherwise it waits for a moment or the read goes to the primary. Only this user pays for it, and only for a short time. A simpler version sends the reads of a user to the primary for some seconds after he has written.",
      "<p>By hand: the replica is 120 ms behind and the reload comes 45 ms after the write. With the mark the read waits 75 ms, which nobody notices. Without it the user sees his old name and saves again.</p><p>The tempting answer is to tie each user to one replica. That cures a different complaint. It stops the time from running backwards between two reloads, but this one replica can still be behind the user’s own write. The other reflex is synchronous replication to all replicas. Then every write waits for the slowest copy, and one silent replica stops the shop. And if the change never appears, it is no lag. Then look for a lost update.</p>",
      points=["Replication lag, not data loss", "Carry the log position with the user", "Sticky replicas cure going backwards, not this"],
      follow=["How do you handle the same user on two devices?", "What do you do when the lag grows to ten minutes?"],
      kind='Scenario'),
    # sd-replication
    Q('failover-split', D, 'h',
      "Your primary does not answer. A majority of watchers agrees and promotes a replica. Why can you still end up with two primaries, and what is missing?",
      "The election reaches everybody except one.",
      "The vote decides who is the new primary. It does not stop the old one. Perhaps the old primary is alive and only cut off from the watchers, and some app servers still reach it. It never hears of the election and goes on accepting writes. Now there are two histories that nobody can merge. What is missing is a way to stop the old one without its help. Either it holds a lease and stops accepting writes by itself when it cannot renew it, or somebody cuts its power or its network before the new one starts. I also decide in advance how much confirmed work may be missing, because with asynchronous copies the new primary may lack the last seconds.",
      "<p>GitHub met this on 21 October 2018. The connection between two sites was gone for 43 seconds. The tool did its job and moved the primaries to the other coast. But both coasts then held writes that the other did not have, and it took about a day until the data was whole again.</p><p>The tempting answer is that a majority makes it safe. A majority prevents two new leaders in the same election. It has no power over a machine that it cannot reach. The other temptation is a very short timeout, so that the switch is fast. Then every small pause of the network starts a failover, and each failover is a risk of its own.</p>",
      points=["Silence is not death", "Vote to choose, lease or power switch to stop", "Decide the acceptable loss before the night comes"],
      follow=["Why do you wait for any one of two synchronous standbys and not for one named standby?", "How would you repair the data if both sides had written?"],
      kind='Scenario'),
    # sd-replication
    Q('quorum-out', D, 'm',
      "What does this program print, and what does it say about choosing R and W?",
      "Try every group of writers against every group of readers.",
      "It prints True, False and True. The program tries every possible group of W machines that confirmed a write against every possible group of R machines that answer a read, and asks whether they always share a machine. With three copies, W = 2 and R = 2 always meet, because 2 + 2 is more than 3. W = 2 and R = 1 can miss each other, since the reader may ask exactly the machine that the writers left out. W = 3 and R = 1 always meet, but then one dead machine stops every write.",
      "<p>The rule is R + W &gt; N. If the sum is only equal to N, the two groups can stand next to each other without touching, and this is the tempting mistake. With N = 5 and W = 3 you need R = 3, not 2.</p><p>The rule promises less than it seems to. It speaks about writes that are finished. While a write has reached only one of three machines, one reader can see the new value and the next reader the old one. A write that failed may still sit on one machine and appear later. And it says nothing about two writers at once. For those you need versions or a leader.</p>",
      kind='Output', lang='py',
      code='''from itertools import combinations

def always_meet(n, w, r):
    nodes = range(n)
    return all(set(a) & set(b)
               for a in combinations(nodes, w)
               for b in combinations(nodes, r))

for w, r in [(2, 2), (2, 1), (3, 1)]:
    print("W", w, "R", r, always_meet(3, w, r))''',
      acode='''W 2 R 2 True
W 2 R 1 False
W 3 R 1 True''',
      points=["R + W &gt; N makes the groups share a machine", "Equal to N is not enough", "It covers finished writes only"],
      follow=["Which values would you take for N = 5 if two machines may be down?", "What does a sloppy quorum do to this rule?"]),
    # sd-partitioning
    Q('newest-of-all', D, 'x',
      "Orders are divided over 64 shards by customer. Now the start page shall show the 20 newest orders of the whole shop, and it is opened 500 times per second. What do you do?",
      "The key fits every question except this one.",
      "I would not touch the partition key, because it is right for all other pages. But asking all shards on every visit is far too expensive: 500 × 64 are 32,000 shard queries per second for one small box on a page. All visitors see the same list, so I build it once. A small job follows the stream of changes of all shards and keeps the newest 20 orders in one place, and the page reads this list from a cache that is a second old. If the job stands still, the box is a bit old, and no order is lost, because the shards remain the truth and the list can be built again.",
      "<p>There is a second reason against asking everybody. If each shard is slow in 1 percent of the cases, then 1 − 0.99<sup>64</sup>, about 47 percent of the visits, wait for at least one slow shard.</p><p>The tempting answer is to divide by time instead. Then the newest orders lie together, and at the same moment all writes of the shop hit the one shard that holds today, and the page of a customer has to ask all shards. You would cure one box and make everything else ill. This is a general pattern. When a question does not fit the key, build a second small view from the changes and leave the key alone.</p>",
      points=["Keep the key that fits the main questions", "Fan out: 500 × 64 = 32,000 queries per second", "Build a shared view once, from the changes", "A derived view may be old and can be rebuilt"],
      follow=["How do you keep an email address unique when users are divided by user id?", "How would you go from 64 to 96 shards without cutting any shard?"],
      kind='Design'),
    # sd-databases-at-scale
    Q('vacuum-blocked', D, 'h',
      "A Postgres table grows every day although the number of rows stays the same and VACUUM runs all the time. What do you look for?",
      "Who might still need the old versions.",
      "I look for a transaction that has been open for a long time. In Postgres an update does not change a row in place. It writes a new version and leaves the old one behind, and VACUUM gives the space of the old ones back. It may only do that when no open transaction could still see them. So one forgotten transaction, for example a console that somebody left open on Friday, holds back the cleaning for all tables. A replication slot whose reader is gone has the same effect. I find the oldest open transaction, end it if nobody needs it, and then set a limit on how long a transaction may sit idle.",
      "<p>By hand: 10 million rows of 200 bytes are 2 GB. If every row is updated four times and nothing is cleaned, there are five versions of each, so 10 GB. The queries read the dead versions too and become slower each day.</p><p>The tempting answer is VACUUM FULL, because it makes the file small again. It locks the whole table while it writes a second copy, and it does not remove the cause, so the growth starts again. Watch the age of the transaction numbers as well. About two billion of them count as the past, and if old rows are never frozen, Postgres stops accepting writes in the end to protect the data. The alarm belongs far before that.</p>",
      points=["Updates leave dead versions", "The oldest open transaction decides what may go", "Limit idle transactions, watch replication slots", "Set an alarm on the transaction age"],
      follow=["Why is dropping a monthly partition so much kinder than deleting its rows?", "Which queries get slower when a table is cut by month?"],
      kind='Scenario'),
    # sd-databases-at-scale
    Q('shard-too-early', D, 'x',
      "A startup with 5,000 users wants to begin with 64 shards, because it expects to grow a lot. You are asked for advice. What do you say?",
      "What does it cost today, and what keeps the door open.",
      "I advise one Postgres, and I name what keeps the way to shards open. Every table gets the id of the customer, and every query names it. That costs almost nothing today, and it is the part that would be terribly expensive to add later. Then I write down the ladder that we will climb first: find and repair the expensive queries, take a larger machine, put a pool in front of the connections, cache, send reports to a replica, and move large files out. Dividing the data comes last. And I write down the load at which we talk again, for example when the largest machine that we want to pay for is half full.",
      "<p>Shards take things away from every feature from the first day. Joins and transactions across customers become hard, each schema change runs 64 times, and unique values need a home. 5,000 users do not come near the limits of a single machine that does thousands of writes per second.</p><p>The tempting answer is that it is cheaper to do it right from the beginning. That assumes that you know today what the load will look like, and startups often change the very thing they store. The other extreme, to say that growth is no topic, is just as weak. The strong answer pays the small price now, which is the customer id everywhere, and moves the large price to the day when a number demands it.</p>",
      points=["Customer id in every table and every query", "Climb the cheap steps first", "Dividing the data is the last step", "Name the number that reopens the question"],
      follow=["Which key would you choose if one customer is a thousand times larger than the others?", "Why did Notion choose 480 logical shards and not 512?"],
      kind='Design'),
    # sd-sketches
    Q('bloom-direction', D, 'm',
      "What does a Bloom filter promise, how large is it, and where would its error hurt you?",
      "Certain in one direction only.",
      "A Bloom filter answers whether I have seen a key before, in very little memory. A no is certain. A yes is only probable. That is because each key switches on a few bits, and if one of them is dark, the key was never here. But other keys may have switched on all bits of a stranger. With about 10 bits for each key roughly 1 percent of the strangers get a wrong yes. So 200 million keys need about 240 MB. I use it where a wrong yes only costs an extra look, for example before asking a database for a short link that does not exist. I would not use it alone where a yes has consequences.",
      "<p>Take a login service with a filter of revoked tokens. Everybody who was revoked is found, that side is safe. But 1 percent of the honest users would be thrown out. The cure is to treat yes as a question and ask the exact list.</p><p>The tempting mistake is to believe that more hash functions make it better. With 10 bits per key and 20 functions about 86 percent of the bits are on, and the false alarms rise to about 5 percent. The filter also fails without a sound. Built for 1 million keys and filled with 4 million, it says yes to most strangers, and the database behind it gets nearly all questions again. So watch the share of bits that are on, and build a new one before it is more than half full.</p>",
      points=["No is certain, yes is probable", "About 10 bits per key for 1 percent", "After a yes ask the exact store", "It cannot delete, and it overfills without a warning"],
      follow=["Why can you not switch bits off to delete a key?", "Which error does a crawler make when it trusts the filter alone?"]),
    # sd-sketches
    Q('unique-visitors', D, 'm',
      "You know the number of different visitors for every hour. Your manager wants the number for the day. Why can you not add the 24 numbers, and what do you store so that it works?",
      "One person can be in many hours.",
      "A person who comes in the morning and in the evening is counted in two of the 24 numbers, so the sum is too large, and nobody can tell from the numbers by how much. If 100,000 people came on Monday and 100,000 on Tuesday, the two days together had anything between 100,000 and 200,000 different people. So I do not store the number, I store something that can be merged. A HyperLogLog is a small sketch that remembers records in many registers. In Redis it takes at most 12 KB and is off by about 0.81 percent, no matter how many people come. To join two sketches I take the larger value in each register, and the result is the same as if one sketch had watched the whole time.",
      "<p>The general question for every stored number is whether it can be joined. Counts, sums and largest values can. Averages, percentiles and numbers of different people cannot, so you store the parts from which they are made: count and sum, the buckets of a histogram, or the sketch.</p><p>The tempting answer is to keep a set of all ids. It is exact, and for a small shop it is the right choice. For 100 million visitors with 16 bytes each it is 1.6 GB for every single hour. Know the direction of the error and the use of the number too. For a page that shows popularity 0.81 percent does not matter. For a payment you count the stored orders exactly.</p>",
      points=["Numbers of different people cannot be added", "HyperLogLog: 12 KB, about 0.81 percent", "Merge by taking the maximum of each register", "Exact counts where money depends on it"],
      follow=["How many registers do you need to halve the error?", "Events can arrive twice. Which sketches care and which do not?"]),

    # ================================================================ Distributed systems
    # sd-partial-failure
    Q('no-answer', T, 'e',
      "You call another service and get a timeout. What do you know about the work you asked for?",
      "There are three results, not two.",
      "I know nothing about the work. The request may have been lost on the way there, the other side may still be busy with it, or it may be finished and only the answer was lost. From my side all three look the same. So a call over the network has three results: yes, no and no answer. I must not write failed when I mean unknown. If I need to be sure, I ask again, and I make asking again harmless. I give each wish a key, send the same key with every try, and the other side does the work once and gives the same answer to every repetition.",
      "<p>Some requests are harmless by nature. Set the address to 5 Main Street has the same result after one and after two times. Add 10 to the balance does not, and neither does send a mail. Those need the key.</p><p>The tempting answer is that a timeout means failure, so one simply tries again. That is how customers pay twice. The opposite is just as wrong. If the program reports an error and does nothing more, the customer sees a failure while the money is gone. A connection refused is different. There I know that no program took the request, so a second try is safe.</p>",
      points=["Yes, no and no answer", "A timeout means unknown", "One key for one wish, the same for every try"],
      follow=["How do you choose the length of the timeout?", "Where does the other side store the key, and together with what?"]),
    # sd-partial-failure
    Q('watcher-alone', T, 'm',
      "Your monitor reports that all 40 machines of a cluster died in the same second, and it wants to replace them. What do you think, and how should the monitor be built?",
      "One failure or forty.",
      "I think that the monitor is the one with the problem. Forty independent crashes in the same second practically do not happen, while one broken network card near the monitor explains everything. A monitor that hears nothing can only suspect, it cannot know. So I build two brakes. Several watchers in different places must agree before a machine counts as gone. And no automatic action may remove more than a small part of the group, for example 10 percent. If more machines look dead than that, the system stops, changes nothing and calls a person.",
      "<p>With 1,000 machines that are each healthy 99.9 percent of the time, about one is broken at any moment. So single failures are daily life and should be handled without a person. The shape of the news tells the difference between daily life and a broken watcher.</p><p>The tempting answer is to make the timeout longer. That helps against small delays and not against a watcher that is cut off for ten minutes. A check must also ask in the way in which customers ask. In November 2020 a switch at Cloudflare did not die, it lost only some of the traffic, and three machines of one cluster then had three different views of who was reachable. A half broken part can do more harm than a dead one, because the spare part does not take over.</p>",
      points=["A detector suspects, it does not know", "Several watchers in different places", "Limit how much automation may remove", "Half broken is worse than dead"],
      follow=["What does a phi value of 3 say about a silent machine?", "Why may a suspicion start a vote but not make a new leader?"],
      kind='Scenario'),
    # sd-partial-failure, sd-consensus
    Q('fencing', T, 'h',
      "A worker takes a lock with an end time, checks that the lock is still valid, and then writes a file. Explain how the write can still do damage, and write the storage side that prevents it.",
      "A program can sleep between any two lines.",
      "Between the check and the write the worker can be paused for any length of time, by the garbage collector, by the operating system or because the virtual machine is moved. It does not notice. Meanwhile the lock runs out, another worker gets it and writes, and then the first one wakes up and covers the new file with old data. No check in the worker can close this gap, because the pause can always come after the check. So the storage has to decide. Each time the lock is given out, it comes with a number that is larger than the last one. The worker sends the number with the write, and the storage refuses every number that is lower than the highest it has seen.",
      "<p>In the test worker A has number 33 and falls asleep. B gets number 34 and writes. When A wakes up, its write carries 33 and is refused. The file keeps the text of B. This number is called a fencing token.</p><p>The tempting answer is a longer end time. It makes the accident rarer, and a dead worker then blocks everybody for longer. The random value of a Redis lock does not help either. It says whose lock it is, and one cannot see from two random values which one is newer. If the storage cannot compare numbers, be honest about what the lock is worth. It saves double work on most days, and it does not protect the data.</p>",
      kind='Coding', lang='py',
      acode='''class Storage:
    def __init__(self):
        self.highest = 0
        self.content = None

    def write(self, token, content):
        if token < self.highest:          # somebody newer was already here
            return False
        self.highest = token
        self.content = content
        return True

store = Storage()
a, b = 33, 34                             # the lock service counts upwards
print(store.write(b, "from B"))           # True, A is asleep meanwhile
print(store.write(a, "from A"))           # False, A woke up too late
print(store.content)                      # from B''',
      points=["A pause can follow every check", "The resource refuses late writers", "The number must grow with each lock"],
      follow=["Must the comparison and the write be one step in the storage? Why?", "Which services can give you such a growing number?"]),
    # sd-clocks-ids
    Q('lamport-out', T, 'm',
      "Two machines keep Lamport clocks. What does this program print, and what may you conclude from two of these numbers?",
      "On receiving, take the larger one and add one.",
      "It prints 1, 2, 3, 1 and 4, 4. Machine A does two things on its own and then sends, so the message carries 3. Machine B has done one thing alone and stands at 1. When the message arrives, B takes the larger of 1 and 3 and adds one, so receiving has number 4. A goes on by itself and also reaches 4. The numbers promise one thing: if one event led to another, the first has the smaller number. They do not promise the reverse.",
      "<p>The two events with number 4 show it. One is the receiving at B, the other is something that A did alone, and neither knew of the other. They happened side by side. So from a smaller number I may only conclude that the later number did not cause the earlier one.</p><p>The tempting answer is that number 3 always happened before number 7. That is the reverse direction and does not hold. If you need to know whether two changes knew of each other, for example to keep both versions of a shopping basket, you need a vector clock with one counter for each writer. If one vector is larger in one place and smaller in another, the two changes happened side by side.</p>",
      kind='Output', lang='py',
      code='''class Machine:
    def __init__(self):
        self.count = 0
    def event(self):
        self.count += 1
        return self.count
    def receive(self, stamp):
        self.count = max(self.count, stamp) + 1
        return self.count

a, b = Machine(), Machine()
print(a.event(), a.event())     # two things alone
message = a.event()             # sending is an event too
print(message, b.event())       # B does one thing alone
print(b.receive(message), a.event())''',
      acode='''1 2
3 1
4 4''',
      points=["Receiving: max(own, message) + 1", "Cause has the smaller number", "A smaller number does not prove a cause"],
      follow=["Which numbers would a vector clock show for the two events with number 4?", "What does a hybrid logical clock add?"]),
    # sd-clocks-ids
    Q('last-write-wins', T, 'h',
      "A replicated store keeps the value with the newest timestamp. A customer’s confirmed change disappears, and no machine has failed. How is that possible, and when is this rule acceptable?",
      "Who made the timestamp.",
      "The rule compares timestamps from different machines, and their clocks do not agree. Say the clock of machine A runs 5 seconds ahead. A writes at the true time 12:00:00 with the stamp 12:00:05. Three seconds later the customer writes at machine B, which is correct and stamps 12:00:03. The later write has the smaller stamp, so it loses, and it loses without any error, after the customer was told that it is saved. The rule makes all copies equal, and it pays for that by throwing confirmed writes away. I accept it for values that nobody will miss, such as the last time a user was seen. For a basket or an address I want versions that know which value they replaced.",
      "<p>Better clocks make the case rarer and do not remove it. Two writers who did not know of each other also collide with perfect clocks, and one of them is thrown away without a word. NTP itself can be wrong by up to half the difference between the way there and the way back, and nothing tells you.</p><p>The tempting search is for a broken disk or a lost message, because losing data sounds like a fault. Here every part did what it should. A good habit is to use the monotonic clock for durations and leases, the wall clock only for dates that people read, and neither of them to decide who was right.</p>",
      points=["Copies agree, confirmed writes vanish without a sound", "Clock skew turns the order round", "Also two honest writers at once lose one change", "Use versions where a loss matters"],
      follow=["How would version numbers or vector clocks change the result?", "Why does Spanner wait before it confirms a write?"],
      kind='Scenario'),
    # sd-clocks-ids
    Q('which-id', T, 'm',
      "You need ids for a new table. How do you choose between a database counter, UUID version 4, UUID version 7 and a Snowflake id?",
      "Who makes them, how sorted are they, and what do they give away.",
      "If one database makes all rows, a counter as a bigint is the simplest, and it is short and sorted. If many programs make ids without asking anybody, I take UUID version 7. It has the time in front, so new ids land at the end of the index, and random bits behind it, so two makers do not collide. If I need very many short ids that fit into 64 bits, I take the Snowflake form: 41 bits of time in milliseconds, 10 bits for the machine and 12 bits for a counter. UUID version 4 is completely random. I take it when the id must not tell anything, not even when it was made.",
      "<p>The Snowflake numbers in words: 1,024 machines, each with 4,096 ids in one millisecond. Each machine needs its own number, and it must refuse or wait when its clock goes back, otherwise it repeats an id.</p><p>The tempting choice is version 4 for everything, because it needs no thought. As a primary key of a large table it hits a random page with every insert. The pages split in the middle and stay partly empty, in our measurement 187 entries per page against 259. The second trap is to use an id as a secret. A counter shows how many orders you have, and a time based id shows when. Even a random id does not replace the check whether this user may see this row.</p>",
      points=["One database: counter", "Many makers: UUID version 7", "Very many short ids: Snowflake", "Must say nothing: UUID version 4", "An id is never a permission"],
      follow=["What does a Snowflake maker do when the clock jumps back by 20 ms?", "What would a competitor learn from your order numbers?"]),
    # sd-consistency
    Q('new-then-old', T, 'x',
      "Three copies, W = 2 and R = 2, so 2 + 2 is more than 3. One reader sees the new value, and a later reader sees the old one. Nobody made a mistake. Explain it and repair it.",
      "The rule speaks about finished writes.",
      "The write was still running. It had reached only one of the three copies. The first reader asked two copies, met the one with the new value and returned it. The second reader began later and asked the other two copies, which knew nothing yet, so he got the old value. The rule R + W greater than N guarantees that readers meet a write that has been confirmed, and this one was not. The repair is that a reader takes responsibility. Before he returns the new value, he writes it back to a majority. From then on every other group of two contains it, and nobody who begins later can see the old one.",
      "<p>This property is called linearizable. The system behaves like a single copy: once somebody has seen the new value and finished, nobody who starts later sees the old one. Hagit Attiya, Amotz Bar-Noy and Danny Dolev published the idea with the write back in 1995.</p><p>The tempting answer is that this cannot happen because of the formula, and many descriptions of quorums stop there. The other temptation is R = 3. It helps here and stops every read when one machine is away. The write back costs a second round for the reader, so ask whether you need it. For a like counter nobody cares. For a lock or a decision that can be made only once, a leader with consensus is the better tool, because quorums do not put two writers in an order.</p>",
      points=["R + W &gt; N covers confirmed writes only", "During a write, new then old is possible", "The reader writes back before he answers", "Two writers still need an order"],
      follow=["Is a system with a single leader always linearizable?", "How would a Jepsen test find this?"]),
    # sd-consistency
    Q('cap-pacelc', T, 'm',
      "Explain CAP without the sentence that you can pick two of three. What does PACELC add that matters on a normal day?",
      "The cut is not your choice. The answer during the cut is.",
      "Copies of data live on machines that can be cut off from each other, and that is not something I can choose away. While they are cut off, a request reaches a machine that cannot ask the others. It has two honest options. It answers with what it has, which may be old, or it refuses. That is the whole choice of CAP, and I can make it differently for each kind of data. PACELC adds the other days. If there is a partition, choose between availability and consistency. Else, choose between latency and consistency. That second choice is made with every request, because asking other machines for the newest value takes time.",
      "<p>An example with numbers: five copies answer after 1, 12, 35, 80 and 150 ms. A write that waits for a majority needs the third answer, so 35 ms. If it is content with one copy, it needs 1 ms and may be lost or read too late. This difference is paid thousands of times each second, while a partition may happen twice a year.</p><p>The tempting sentence is that a database is CP or AP and that is that. Availability in the theorem means that every healthy machine must answer. A majority system does not do that, and its users may still be content for years. Better sentences name the operation: the number of likes may be old, the last seat may not.</p>",
      points=["During a cut: old answer or no answer", "Otherwise: fast or surely new", "Decide for each kind of data", "Availability in CAP is stricter than the word in a contract"],
      follow=["Which model can a copy still keep while it is cut off?", "What would your shop do during a cut for baskets, and what for payments?"]),
    # sd-consensus
    Q('three-or-four', T, 'e',
      "Why do people run consensus groups with three or five servers and not with four?",
      "How many may die before the majority is gone.",
      "A decision needs more than half of all members, so that any two majorities share at least one server, and this shared server remembers what was decided. With three members a majority is two, so one may fail. With four members a majority is three, so again only one may fail. I pay for one more machine and gain nothing. With five a majority is three, so two may fail. So the size goes in odd steps: three for one failure, five for two. More than that is rare, because the leader has to wait for more answers and each order is stored more often.",
      "<p>The number is counted over all members, not over those that happen to be alive. That is the point that protects against two halves of a network that both go on. With four members split two against two, neither side can decide anything, and that is right.</p><p>The tempting answer is that four is safer because it is more. It is even slightly worse, since there is one more machine that can fail while the number of allowed failures stays at one. Also tempting is to spread three servers over two buildings. One building then holds two of them, and its loss stops the group. Use three places for three servers.</p>",
      points=["Majority = half rounded down, plus one, over all members", "3 allows 1 failure, 4 allows 1, 5 allows 2", "Spread them over as many places"],
      follow=["What may the single server do when the network separates it from the other two?", "Why should ordinary application data not go into this small group?"]),
    # sd-consensus
    Q('commit-index-out', T, 'h',
      "Five Raft servers have stored the log up to the positions in the list. What does the program print, and when may the leader tell a client that an entry is safe?",
      "Which position do at least three servers have.",
      "It prints 7. Sorted from the largest, the positions are 9, 9, 7, 7 and 5. The third largest is 7, so at least three of five servers have everything up to 7. An entry is committed when a majority has stored it, and then the leader may say ok. The entries 8 and 9 are only on two servers and may still disappear if those two are lost. There is one more condition. The entry must be from the current term of the leader. An older entry counts only when an entry of the current term behind it has reached a majority.",
      "<p>The second condition is the corner that people miss. Suppose the leader finds an entry of an older term on three servers and says ok at once. Another server, whose last entry has a higher term, could still win an election and overwrite it, because voters compare the last term first and the length second. An entry of the leader’s own term on a majority stops that server from being elected. This is why a new leader begins with an empty entry of its own.</p><p>The tempting answer is 9, because the leader has it. The leader’s own log proves nothing to anybody. The other tempting answer is 5, what all five have. Waiting for all would mean that one dead server stops the group.</p>",
      kind='Output', lang='py',
      code='''stored = [9, 7, 7, 5, 9]          # one number for each server, the leader has 9
majority = len(stored) // 2 + 1
commit = sorted(stored, reverse=True)[majority - 1]
print(commit)''',
      acode='7',
      points=["Committed = stored by a majority", "And an entry of the current term", "Entries 8 and 9 may still be lost"],
      follow=["Can a leader that was replaced without knowing it confirm a write?", "Why must a server store its vote on the disk before it answers?"]),
    # sd-transactions
    Q('write-skew', T, 'h',
      "A hospital rule says that at least one doctor must be on call. Two doctors are on call, and both sign off at the same moment. Each transaction checks the rule first, and still nobody is on call afterwards. How, and what do you do?",
      "They read the same and write different rows.",
      "Each transaction works on a snapshot from its beginning. Both see two doctors on call, both decide that one may leave, and each changes its own row. Because they write different rows, the database sees no conflict, and both commit. This accident is called write skew. The rule lies between the rows, and nobody guards it. I have three cures. I can use the level SERIALIZABLE, where Postgres notices the dangerous pattern and refuses one of them with the error 40001, and my program repeats the whole transaction. I can give the rule a row of its own, such as the shift, and lock it before the check. Or I find a constraint that the database can check itself.",
      "<p>The retry has to start at the first read. The decision was made from numbers that are now out of date, so repeating only the last UPDATE would bring the accident back. Nothing that cannot be undone, such as a mail, belongs into the repeated part.</p><p>The tempting cure is REPEATABLE READ, because the name sounds strict. In Postgres it stops lost updates and lets write skew through. The other temptation is SELECT ... FOR UPDATE on the rows of the check. For the doctors it works, since the rows exist. For a room that must not be booked twice the check finds no row, so there is nothing to lock. There you lock the row of the room or use an exclusion constraint on the time range.</p>",
      points=["Same reads, different writes, broken rule between them", "SERIALIZABLE plus a retry from the first read", "Or one row that stands for the rule", "FOR UPDATE cannot lock what does not exist yet"],
      follow=["Why did the strictest level cause many retries on a small table without an index?", "Find the same pattern in a banking app with two accounts."],
      kind='Scenario'),
    # sd-transactions
    Q('two-phase-block', T, 'h',
      "An order lives in one database and the stock in another. Somebody proposes two phase commit. How does it work, what happens if the coordinator dies in the middle, and what would you do instead?",
      "After a yes, you have given your freedom away.",
      "The coordinator first asks both databases whether they can commit. Each writes its promise to disk, keeps its rows locked and says yes. When all have said yes, the coordinator writes commit into its own log. That line is the decision. Then it tells both. If it dies after the promises and before anybody hears the decision, both databases must wait. They may not commit, because the other one may have said no, and they may not take it back, because the other one may already have committed. The rows stay locked until the coordinator comes back. For an order and its stock I would put both into one database. If that is not possible, I use an outbox or a saga with a reservation that can be undone.",
      "<p>There is a price on good days as well. With 40 ms one way and 5 ms for a disk write, a row is locked for 5 + 40 + 5 + 40 = 90 ms. One popular row can then change at most 1,000 ÷ 90, about 11 times per second.</p><p>The tempting answer is that a participant can simply give up after a timeout. Before its yes it can. After its yes it cannot, and this is the whole difference between two phase commit and consensus. Consensus goes on with a majority because all members do the same thing. Here each side does its own part, so all are needed. Databases such as Spanner make it bearable by keeping each participant alive as a consensus group.</p>",
      points=["Ask all, decide in one log line, tell all", "After its yes a participant can only wait", "Rows stay locked, here 90 ms and 11 changes per second", "First keep together what changes together"],
      follow=["How would you find transactions in Postgres that are stuck in the prepared state?", "Which steps of a saga can other people see, and is that acceptable for stock?"],
      kind='Scenario'),

    # ================================================================ Data in motion
    # sd-logs-streams
    Q('order-per-key', M, 'e',
      "Does Kafka keep your messages in order? Say exactly what you can rely on.",
      "Order belongs to one partition.",
      "It keeps the order within one partition and gives no promise across partitions. A message with a key goes to the partition that the hash of the key points to, so all messages with the same key land in the same partition, one behind the other. Within a consumer group each partition is read by one worker. So if I use the order number as the key, then created, paid and shipped of one order are handled in this order. Two different orders may overtake each other, and that is fine, because they have nothing to do with each other.",
      "<p>So the question for the design is: which things must stay in order, and what do they have in common. That common part is the key. It also decides how evenly the work is spread. If one customer makes a third of all orders and the customer is the key, one partition carries a third of the load, and more partitions do not help.</p><p>The tempting answer is one partition for everything, which gives a total order. It also gives you exactly one worker. If a worker needs 4 ms for an event, it handles 250 per second, so 6,000 events per second need at least 24 partitions. The other trap is a worker that hands messages to its own threads. Then the order is lost inside the worker, after Kafka has kept it so carefully.</p>",
      points=["Order within a partition, not across", "Same key, same partition", "One worker of a group for each partition", "Partitions ≥ arrivals ÷ speed of one worker"],
      follow=["What do you do with one customer who fills a partition alone?", "When is a queue the better choice than a log?"]),
    # sd-logs-streams
    Q('more-partitions', M, 'h',
      "A topic with keys has 6 partitions, and the workers fall behind. A colleague wants to change it to 8 partitions while everything is running. What can go wrong?",
      "Where does the next message of an old key go.",
      "The partition is the hash of the key modulo the number of partitions. With 8 in place of 6 most keys point to another partition from now on. The old messages of a key stay where they are. So for a while a key has old messages in one partition and new ones in another, and two different workers read them. If the new partition is quicker, paid is handled before created. The order that I relied on is broken, without any error. The safe way is to make a new topic with more partitions, let the old one run empty, and switch the readers over then. If the workers check a version on each message, I can also do it while everything runs.",
      "<p>First I would check whether partitions are the limit at all. If the workers wait for a slow database, more partitions send more waiting queries to it. Often it is enough to handle a batch in one transaction. With 12 ms for a transaction and 0.2 ms for each event, one event at a time gives about 82 per second and 100 events together about 3,125.</p><p>The tempting answer is that Kafka moves the old messages to their new place. It does not. The offsets also stay valid, which makes the change look harmless. This is why topics with keys get more partitions than they need on the first day.</p>",
      points=["hash mod count changes for most keys", "Old and new messages of one key are read by two workers", "New topic and a clean switch, or versions", "First ask what the workers are waiting for"],
      follow=["How many partitions would you start with for 2,000 events per second, and why?", "How would you notice that events were handled in the wrong order?"],
      kind='Scenario'),
    # sd-logs-streams
    Q('acks-settings', M, 'm',
      "Payments go through a Kafka topic, and none may be lost. Which settings do you choose, and how many brokers may fail?",
      "On how many machines is an event when you say thank you.",
      "I keep three replicas, set min.insync.replicas to 2 and let the producer use acks=all. Then an event counts as saved only when every replica that is in step has it, and at least two must be in step. With these numbers one broker may be away and writing goes on. If two are away, the last one refuses new events, and that is what I want, because it could not keep them safe. For the promise I say it exactly: a confirmed event is on at least two machines, so I can lose one disk at the worst moment. The producer must also repeat a send after a timeout, and the reader must recognise repetitions.",
      "<p>acks=all without the minimum is the trap in the settings. If two replicas have fallen behind, all in step means one, and an event on a single machine is confirmed. The setting acks=1 is quicker and confirms when only the leader has the event. If this leader dies a moment later, the event is gone although the producer was told that all is well.</p><p>The tempting answer to the last question is that two brokers may fail because there are three copies. Three copies exist most of the time, but the promise covers two. And no setting removes duplicates. If the answer to a send is lost, the producer cannot know whether the event arrived, so it sends again.</p>",
      points=["3 replicas, min.insync.replicas=2, acks=all", "One broker away: writing goes on. Two: it stops", "A confirmed event survives the loss of one disk", "Retry at the producer, recognise repeats at the reader"],
      follow=["Why is a refused write better here than an accepted one?", "What does unclean leader election trade away?"]),
    # sd-delivery
    Q('idempotency-race', M, 'm',
      "Your payment endpoint looks up the idempotency key, and if it is new, it charges the customer and stores the key. Two identical requests arrive at the same moment. What happens, and how do you write it?",
      "Look and claim must be one step.",
      "Both requests look and find nothing, so both charge. The key is stored too late. I turn it round and make the claim the first step. The server inserts the key into a table with a unique constraint, in the same transaction as the work. The second insert waits for the first transaction and is then refused, and the server returns the stored answer of the first request. If the work is a call to a bank, the transaction cannot cover it. So I store the key with the state started before I call the bank, hand the same key on to the bank, and store the result afterwards.",
      "<p>The key is made once for each wish, by the side of the customer, before the first try. If the app makes a new key for every try, the server sees different wishes and the whole mechanism is worthless.</p><p>The tempting repair is a lock in the memory of the server. It works until there is a second server. Another trap is a known key with a different amount. The old answer would be a lie, because the caller would believe that the new amount was paid. That is an error, for example 422, since the key belongs to another wish. The stored answer should also be the same as the first one, including the number of the payment, so that a repetition cannot be told apart from the first success.</p>",
      points=["Insert the key first, with a unique constraint", "Key and work in one transaction", "For outside work: started, call with the same key, result", "Same key and different content is an error"],
      follow=["A row has stood on started for ten minutes. Who moves it on, and how?", "How long do you keep the keys?"],
      kind='Scenario'),
    # sd-delivery
    Q('outbox', M, 'm',
      "An order service saves an order in its database and must tell other services through Kafka. Why can it not simply do both, one after the other, and how does an outbox solve it?",
      "One transaction reaches only one of the two.",
      "The database and Kafka cannot commit together. If I save first and the process dies before sending, the order exists and nobody hears of it. If I send first and the save fails, the others ship an order that does not exist. With an outbox I only write to the database. In one transaction I save the order and a note about it in a second table. Either both are there or neither. A small relay reads the notes, sends them to Kafka and deletes each one after it was accepted. If the relay dies between sending and deleting, it sends the note again after the restart. So nothing is ever lost, and something may come twice, with the same id.",
      "<p>The readers have the matching half, the inbox. They store the id of the event together with their own change in one transaction and ignore an id they already know. At least once delivery plus a reader that recognises repetitions gives exactly one effect. That is what exactly once means in practice.</p><p>The tempting answer is to repeat the send until it works. The process that would repeat it is the one that died. Also tempting is to send inside the open transaction. The commit can still fail afterwards. If you do not want a relay that asks every second, change data capture reads the committed changes from the log of the database. Then limit how much log the slot may keep. In November 2022 the disk of Hex filled up because of a slot whose reader could no longer connect.</p>",
      points=["Order and note in one local transaction", "A relay sends, then deletes", "Never lost, sometimes twice", "Inbox: id and change together"],
      follow=["How late are events if the relay looks every 2 seconds?", "What do consumers see if two relays run at the same time?"],
      kind='Design'),
    # sd-delivery
    Q('outbox-gap', M, 'x',
      "Your outbox relay keeps a bookmark: it reads the notes with a number above the last one it sent, in order. Once in a while an event is never sent, although its note is in the table. Why?",
      "Numbers are given out in one order and become visible in another.",
      "A transaction takes its number when it inserts the note and not when it commits. Say transaction one gets number 57 and is slow, and transaction two gets 58 and commits first. The relay looks, sees 58 and not 57, sends it and moves its bookmark to 58. Then 57 becomes visible, below the bookmark, and the relay never looks there again. The simplest cure is to have no bookmark. The relay takes whatever notes it finds and deletes each one after sending, so 57 is found in the next round. The other cure is to read from the log of the database, where changes stand in the order in which they were committed.",
      "<p>The error is so unpleasant because it needs two transactions that overlap at exactly the moment when the relay looks. In tests with one user it never happens, and in production it loses one event among a million, and nobody knows which.</p><p>The tempting repair is to wait a few seconds before reading, so that all small numbers are there. That makes it rarer, until one transaction takes longer than the pause. The same trap appears wherever a client asks for everything after the last number it has seen, for example in a chat or in file sync. There the cure is a counter for each chat or folder that is raised inside the commit, under a lock, so that a later number has to wait for the earlier one.</p>",
      points=["A sequence is not the commit order", "A bookmark skips numbers that appear late", "Delete after sending, or read the log", "Same trap in every sync with a last seen number"],
      follow=["How would you write a test that shows the lost event every time?", "How would you prove from the data that events are missing today?"],
      kind='Scenario'),
    # sd-delivery
    Q('inbox-out', M, 'm',
      "A stock of 50 pieces is reduced by sale events that may be delivered more than once. What does this program print, and what is the difference between the two numbers?",
      "Only the extra deliveries make the difference.",
      "It prints 25 37. The three real sales are 4, 3 and 6, together 13, so 50 − 13 = 37 is right. The event with the 3 comes three times and the one with the 6 comes twice. The first reader subtracts every delivery, so 2 × 3 + 6 = 12 pieces too many, and lands at 25. The second reader remembers the ids it has handled and ignores repetitions, so it is right however often the queue repeats itself.",
      "<p>In a real service the set of ids is a table, and the id and the new stock are written in one transaction. If the ids lie in Redis and the stock in Postgres, a crash between the two brings the error back. With the id first the sale is never counted. With the stock first it is counted twice.</p><p>The tempting shortcut is to compare only with the last event. It would catch b, b and miss the b that comes after c, as in this list. Another idea that often works better is a statement that may be repeated: write the stock is now 37 with a version, and not subtract 3. For a value that is replaced as a whole, a version is enough, and you do not need to remember any ids.</p>",
      kind='Output', lang='py',
      code='''events = [("a", 4), ("b", 3), ("b", 3), ("c", 6), ("b", 3), ("c", 6)]

trusting = 50
for _, pieces in events:
    trusting -= pieces

careful, seen = 50, set()
for event_id, pieces in events:
    if event_id in seen:
        continue
    seen.add(event_id)
    careful -= pieces

print(trusting, careful)''',
      acode='25 37',
      points=["At least once delivery repeats events", "Remember ids together with the effect", "Comparing with the last event only is not enough"],
      follow=["For how long must the ids be kept?", "The events set a price and carry a version. What changes?"]),
    # sd-workflows
    Q('saga-order', M, 'h',
      "A trip consists of a flight, a hotel, a payment and a confirmation mail, each in another system. In which order do you put the steps, and what happens when one fails?",
      "What can be undone, what decides, and what only needs patience.",
      "I sort the steps into three groups. First come those that can be undone: I reserve the flight and the hotel, each with an end time. Then comes the one step that decides, the payment. After it I put only steps that cannot fail for good and just have to be repeated, which are the confirmation of the reservations and the mail. If a step before the payment fails, I undo the finished ones in reverse order. After the payment I only go forward. This is a saga, a chain of local transactions with a counter step for each. Every step and every undo gets a key, because they may run twice.",
      "<p>The need is real. If five steps each work with 98 percent, then 0.98<sup>5</sup> is about 0.904, and about one trip in ten needs the way back.</p><p>The tempting order puts the mail early, because it is quick. A mail cannot be called back, so the customer reads that his trip is booked, and then the hotel fails. The second trap is the undo itself. It must reverse its own change, for example add 700 back, and never restore the balance that it saw at the start, since others may have changed it. And a saga is not a transaction. Others can see the middle, for example a seat that is reserved and then free again. If all tables are in one database, use a real transaction, which is simpler and stronger.</p>",
      points=["Undoable steps, then the deciding step, then repeatable steps", "Undo in reverse order, by reversing and not by restoring", "Others see the middle", "One database: use a transaction"],
      follow=["What do you do when an undo fails again and again?", "When would you use one conductor, and when only events?"],
      kind='Design'),
    # sd-workflows
    Q('replay-deterministic', M, 'h',
      "A durable execution engine lets a workflow run for weeks and survive crashes. How does it do that, and why may the workflow code not call the clock or a random function directly?",
      "The program runs again from the first line.",
      "The engine does not save the memory of the program. It writes the result of every step into a journal. After a crash it starts the same program from the first line. When the program comes to a step whose result is in the journal, the engine hands the old result over and does not do the work again. So within a moment the program stands where it was and goes on. That works only if it takes the same path as the first time. If the code asks for a random number and decides by it, the second run may go left where the first one went right, and the journal no longer fits. So the clock, chance and every call go into steps, whose results are recorded.",
      "<p>The engine does not promise that a step runs once. A worker can book a hotel and die before the journal is written, and then the engine must call again, because it cannot know better. The protection is a key made from the workflow and the step, which the hotel recognises. The belief that the engine takes care of this is the most common mistake here.</p><p>The history also has a limit. A workflow that asks a service once per minute and writes two events each time makes 2,880 events a day. With a limit of 51,200 events it stops after about 18 days. The cure is that it starts itself anew with its present state. The same care is needed for new versions of the code, since running workflows replay an old journal with it.</p>",
      points=["Journal of results plus a replay from the start", "Workflow code must take the same path again", "Steps may run twice, so they need keys", "Long histories need a fresh start"],
      follow=["How do you change the code while thousands of workflows are asleep?", "What is the difference from event sourcing?"]),
    # sd-batch-stream
    Q('silent-partition', M, 'h',
      "A stream job counts orders per minute. It reads thousands of events per second and shows no errors, and for two hours it has written no result. What do you look at first?",
      "Who holds the clock back.",
      "I look at whether one of its sources has gone silent. The job works with the time at which an order happened, and it closes a minute only when it believes that no older event will come. That belief is the watermark. It is the newest time of the slowest source, minus some slack. If one partition of twelve gets no events, its newest time stands still, so the watermark of the whole job stands still, and no minute is ever closed. The events pile up in memory. The cure is to mark a source as idle after some time without events, so that it no longer counts, and to raise an alarm on how far the watermark is behind the clock.",
      "<p>By hand: partition A is at 12:30, partition B at 12:10, and the slack is 2 minutes. The watermark is 12:08, and only minutes before that are finished. If B stays silent, it is still 12:08 at three o’clock.</p><p>The tempting answer is that the windows are too large or that the job needs more machines. It has no lack of power, it waits. Also tempting is to count by the time of arrival. The results then come promptly and are wrong whenever a phone was offline, and a repeated run gives other numbers. Decide as well what happens to orders that come after their minute was closed. You can correct the result later or put them aside for a nightly count, but do not drop them without a counter.</p>",
      points=["Watermark = slowest source − slack", "One silent source stops all windows", "Mark idle sources, alarm on the watermark delay", "Event time gives the same answer on every run"],
      follow=["The results are added into a table, and the job restarts from a checkpoint. What happens?", "How do you choose the slack?"],
      kind='Scenario'),

    # ================================================================ Backend engineering
    # sd-api-design
    Q('breaking-change', E, 'e',
      "Which changes to a public API are safe for clients that you cannot update, and which ones break them?",
      "Ask for less, promise more.",
      "Safe changes are those that an old client can ignore: a new address, a new field in an answer, or a new optional field in a request. Breaking changes are those that ask the client for more or give it less: a new required field in a request, a field that is removed or renamed, a different type, a new meaning for an old value. For those I need a new version, or I translate at the edge so that old clients still see the old form. I let a machine compare the old and the new description in the build, because people overlook such things in a review.",
      "<p>A short rule is that the server may ask for less and promise more. Old clients never notice either of them. When something has to go, I mark it as deprecated, name the date on which it will be switched off, look at who still uses it and talk to them.</p><p>The tempting mistake is to think that adding is always safe. A new required field is an addition, and every old client is refused from that day on. A new value in a list can break clients as well, if they treat everything unknown as an error or, worse, as the usual case. So the documentation should say from the first day that new fields and values may appear.</p>",
      points=["Safe: new address, new answer field, optional request field", "Breaking: required field, removal, rename, new meaning", "Compare the contracts in the build"],
      follow=["How would you find out which clients still use the old field?", "How does a contract test between two services help here?"]),
    # sd-api-design
    Q('cursor-code', E, 'm',
      "Users complain that entries appear twice when they scroll a list that keeps growing. Write a paging query with a cursor that fixes this, also when several entries have the same time.",
      "Remember the last entry you saw, and make its place unique.",
      "With OFFSET the server counts rows from the top. When a new entry arrives at the top while I read page one, everything moves down by one, and the last entry of page one is the first of page two. A cursor does not count. It names the last entry that I have seen, and the next page begins behind it. The sort needs a second, unique column, because three entries can have the same time. So I sort by time and id, and I ask for rows whose pair of time and id is smaller than the pair in the cursor. I fetch one row more than I show, to know whether there is another page.",
      "<p>In the test five entries exist and three of them share the time 12:05. A new entry arrives between the pages, and still nothing appears twice and nothing is missing. If the cursor held only the time, the query time &lt; 12:05 would jump over the two entries that were not shown yet, and time ≤ 12:05 would show the first one again.</p><p>The price of OFFSET is also in the work. Reading 10,000 rows in pages of 100 makes the database walk over 495,000 rows and throw them away. With an index on time and id each cursor page costs the same, no matter how deep. What you give up is the jump to page 57, and hardly anybody misses it. The tempting repair is to remove doubles in the browser. It hides them and cannot bring back entries that were jumped over.</p>",
      kind='Coding', lang='py',
      acode='''import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE post (id INTEGER PRIMARY KEY, at TEXT)")
db.execute("CREATE INDEX newest ON post (at, id)")
db.executemany("INSERT INTO post VALUES (?, ?)",
               [(1, "12:01"), (2, "12:05"), (3, "12:05"), (4, "12:05"), (5, "12:09")])

def page(cursor=None, size=2):
    at, last_id = cursor or ("99:99", 0)
    rows = db.execute("""SELECT at, id FROM post WHERE (at, id) < (?, ?)
                         ORDER BY at DESC, id DESC LIMIT ?""", (at, last_id, size + 1)).fetchall()
    more = len(rows) > size
    rows = rows[:size]
    return [r[1] for r in rows], (rows[-1] if more else None)

first, cursor = page()
db.execute("INSERT INTO post VALUES (6, '12:10')")      # somebody posts meanwhile
second, cursor = page(cursor)
third, cursor = page(cursor)
print(first, second, third, cursor)                      # [5, 4] [3, 2] [1] None''',
      points=["The cursor names the last entry seen", "Sort by time and a unique column", "Index in the same order", "Fetch one more to know if there is a next page"],
      follow=["What should the cursor look like from outside, and why?", "How would you page backwards?"]),
    # sd-api-design
    Q('etag-race', E, 'h',
      "Your API uses ETags so that two people cannot overwrite each other. The handler reads the version, compares it with If-Match in the program and then runs the UPDATE. Both users still get 200, and one change is lost. Where is the hole?",
      "The world may change between the comparison and the write.",
      "The comparison and the write are two steps. Both requests carry version 1, both read version 1 from the database, both find that it matches, and both write. The second write covers the first. The header did its job, but the check happened in the wrong place. It has to be a part of the write: UPDATE page SET text = ..., version = 2 WHERE id = 12 AND version = 1. Then I look at how many rows were changed. One row means that I was first, and I answer 200 with the new tag. Zero rows means that somebody else was faster, and I answer 412. The client loads the new state and decides how to join the two changes.",
      "<p>This is the same gap as with a seat, a stock counter or a lock. Whenever a program looks and then acts, ask who can come in between. A single statement with the condition inside has no in between, because the database handles one row for one writer at a time.</p><p>The tempting repair is to put both steps into one transaction. At the usual level both transactions still read version 1, so nothing changes. SELECT ... FOR UPDATE would work and holds the lock for longer. Do not mix up the headers either. If-None-Match belongs to reading and gives a 304 when the copy is still good. If-Match belongs to writing and gives 412.</p>",
      points=["Compare inside the WHERE of the UPDATE", "One row changed: 200. Zero rows: 412", "BEGIN and COMMIT alone do not close the gap"],
      follow=["What does the client show to the user after a 412?", "Should a write without If-Match be allowed?"],
      kind='Scenario'),
    # sd-api-design, sd-resilience
    Q('deadline', E, 'm',
      "A request passes the services A, B and C. Each of them has its own timeout of one second, and the user waits 900 ms at most. What is wrong, and what do you do?",
      "One train, one departure time.",
      "Each service measures for itself and knows nothing about the user. When the user has gone after 900 ms, C may only be starting, and it then works for nobody, usually in the very minute when everything is overloaded. I use one deadline for the whole journey. The first service gets 900 ms, and each one passes on what is left. If A takes 200 ms, B takes 350 ms and each of the three hops takes 10 ms, C gets the request with 900 − 580 = 320 ms left. If C knows that it usually needs 500 ms, it refuses at once, and the time can still be used for a simpler answer. When the deadline has passed, everybody stops.",
      "<p>gRPC has this built in, and with plain HTTP you pass a header. The same rule holds inside one service. The limit for a database statement must be shorter than the limit for the request. If a web request may take 2 seconds and the statement 10, the database goes on for 8 seconds for a customer who has left.</p><p>The tempting answer is to raise all timeouts so that nothing fails. Then waiting requests hold threads and connections until the healthy services stop too. A deadline that has run out also does not say whether the work was done. For a booking, DEADLINE_EXCEEDED means unknown, so the client asks again with the same key.</p>",
      points=["One end for the whole journey", "Pass on what is left, here 320 ms", "Refuse early what cannot be finished", "Inner limits end before outer ones"],
      follow=["Service A wants to be able to try B twice. How long may each try be?", "How do you stop a query that is already running?"],
      kind='Scenario'),
    # sd-realtime
    Q('sse-or-ws', E, 'e',
      "A page shall show the state of an order live. Would you use polling, server sent events or a WebSocket?",
      "Who speaks, and how often.",
      "The news flows in one direction only, from the server to the page, so I take server sent events. It is one HTTP answer that never ends. The browser reconnects by itself and says which event it has seen last, so the server can send the rest. A WebSocket is a line on which both sides speak at any time. I would take it for a chat or a game. It gives me more and asks for more, because reconnecting, errors, the check of the origin and the rights for each message are my job. If the news may be 30 seconds late, simple polling is enough and is the easiest to run.",
      "<p>The number of the last event is what makes it reliable. When the browser returns with Last-Event-ID: 41, the server sends everything after 41. Starting at 41 shows one event twice, and sending only the newest leaves a hole. If the server no longer has the old events, it must say so, and the page loads the whole state.</p><p>The tempting answer is a WebSocket for everything that is live. Most live pages never send anything. There is one trap with server sent events. Over HTTP/1.1 a browser opens at most six connections to one domain, so the seventh tab waits for ever. With HTTP/2 the streams share one connection.</p>",
      points=["One direction: server sent events", "Both directions, often: WebSocket", "News may be late: polling", "Number the events and resume after the last one"],
      follow=["Why must the server check the Origin header of a WebSocket request?", "What do you do with a client that reads too slowly?"]),
    # sd-realtime
    Q('reconnect-storm', E, 'm',
      "A gateway that holds 90,000 open connections dies. All clients notice at once. Your login service can handle 1,500 connections per second. What do you need to build in before that day?",
      "The crowd does not come from users. It comes from your own code.",
      "If every client reconnects at once, 90,000 logins hit a service that can do 1,500 per second. Most of them time out and try again, so the crowd never gets smaller. I need a random pause before the first try. The pause must be spread over at least 90,000 ÷ 1,500 = 60 seconds. If a try fails, the next pause grows and is random again. On the server side I limit how many new connections are let in per second, and the rest get a quick no with a time to come back. And I make the return cheap: the client says which event it has seen last and gets only what is missing.",
      "<p>The important word is first. Many clients wait only after a failure and start their first try at once, and then the first wave has the full height. A growing pause without chance does not help either, because all clients calculate the same pauses and stay together, just with larger gaps between the waves.</p><p>The tempting answer is more login servers. You would pay all year for a minute that you can spread for free. Also plan the ordinary case, a release. A gateway is emptied before it is stopped. If you close 200 of 48,000 lines per second, it takes 4 minutes, and nobody notices.</p>",
      points=["Random pause before the first try", "Spread ≥ clients ÷ capacity of the weakest part, here 60 s", "Limit admission on the server", "Drain gateways before a release"],
      follow=["How many gateways do you need for a million connections if one may die?", "What does the user see during these 60 seconds?"],
      kind='Scenario'),
    # sd-identity
    Q('jwt-audience', E, 'h',
      "Your orders API receives a JWT. The signature is right and comes from your own login server, and the token has not expired. Its audience says photo-app. Do you accept it?",
      "A right seal says who wrote the letter, not to whom.",
      "No. The token was made for another program. If I accept it, every program that receives tokens for the photo app could take such a token and act as this user in the orders API. So I check in a fixed order. I decide on the server which signing method and which issuer I accept, and I never take the method from the token itself. Then I check the signature, the issuer, the audience and the time. Only after that I look at the claims. And all this only tells me who the user is. Whether this user may see this order is a second question, which I answer at the data.",
      "<p>A JWT is signed and not encrypted, so everybody who holds it can read it. Nothing secret belongs into it. It is also hard to call back. If a token lives for 15 minutes, a stolen copy works for 7.5 minutes on average after a logout, and for 15 at most. That is why access tokens live for minutes and the longer refresh token can be revoked.</p><p>The tempting answer is yes, because the signature is right and both programs belong to us. The other tempting shortcut is a library call that only decodes the token. It shows all claims nicely and checks nothing.</p>",
      points=["Fix the method and the issuer on the server", "Signature, issuer, audience, time", "Signed is not encrypted", "Knowing who it is does not say what he may do"],
      follow=["A refresh token that was already replaced arrives again. What do you do?", "How do you change the signing key without logging everybody out?"],
      kind='Scenario'),
    # sd-auth-architecture
    Q('object-check', E, 'e',
      "Your gateway checks every login. Asha is logged in, changes the number in the address from her order to order 2, and sees the order of Ben. What was missing, and where do you put it?",
      "The gateway knows who she is. Who knows what is hers.",
      "The gateway answers only the first question: who are you. The second question is whether this person may see this order, and only the orders service can answer it, because it knows who owns what. The check was missing there. I put the owner into the query itself: SELECT ... WHERE id = 2 AND customer = the user from the token. If nothing comes back, I answer 404, for an order that does not exist and also for one that belongs to somebody else, so that the answer gives nothing away. And I write a test with two users in which each asks for the orders of the other, with every method.",
      "<p>This fault is called broken object level authorization, and it stands at the first place of the list of API dangers that OWASP publishes. It is so common because everything looks right. The code passes every test that is written with one user, and the status is 200.</p><p>The tempting repair is to use long random ids, so that nobody can guess them. That makes guessing harder and is no check. Ids stand in links, logs and mails. The other tempting place is the gateway, which would then have to know the owner of every object of every service. Checking after loading works too, but it is one more line that somebody can forget, and a condition in the query cannot be forgotten halfway.</p>",
      points=["Login at the edge, ownership at the data", "Owner in the WHERE clause", "404 for foreign and for missing objects", "Test as a second user"],
      follow=["Support staff may see orders of their region. Where does that rule go?", "Why should services inside your network not simply trust each other?"],
      kind='Scenario'),
    # sd-multi-tenancy
    Q('tenant-leak', E, 'h',
      "Many companies share one Postgres database. You use row level security, and the app sets the tenant with SET at the start of a request. One day a customer sees rows of another company. Where do you look?",
      "Who used this connection before.",
      "I look at the connection pool. A plain SET belongs to the connection and stays after my request has given the connection back. The next request gets the same connection. If it forgets to set its own tenant, for example in a background job, it works with the tenant of the last one. So I set the tenant for the transaction only, with set_config and its third parameter true, or with SET LOCAL. Then it ends with the transaction, and the policy is written so that no tenant means no rows. A forgotten setting now gives an empty page and not a leak. And there is one function that hands out connections, so that nobody can forget it.",
      "<p>Then I check who passes the policy by. The owner of a table does, unless FORCE is set, and so do superusers. So the app connects with a role that owns nothing. I also look outside of the database. A cache key without the tenant shows the numbers of the first customer to all others, although every query is right.</p><p>The tempting answer is that each query simply needs a WHERE tenant_id. That is right and not enough. If one query in a thousand is wrong and a page runs 600 of them, the chance that all are right is only about 55 percent. Row level security is the net below, not the replacement. A unique key can still betray something: a plain unique email tells one company that another one uses this address.</p>",
      points=["Tenant setting must end with the transaction", "No tenant, no rows", "App role owns nothing, FORCE is on", "Tenant in every cache key, file name and job"],
      follow=["How do you keep one very large customer from slowing down the others?", "How would you move this customer to his own database while he works?"],
      kind='Scenario'),
    # sd-backend-anatomy
    Q('pool-size', E, 'm',
      "A service gets 300 requests per second, and each holds a database connection for 30 ms. How large should the pool be, and what goes wrong if each of 40 copies simply takes 20?",
      "Rate times time held, then count the copies.",
      "The number of busy connections is the rate times the time each one is held: 300 × 0.03 = 9 on average. Requests do not arrive evenly, so I would take about 15. But this pool exists in every copy of the service. If 40 copies have 20 connections each, that is 800, and if the database allows 500, it will refuse connections in the busiest hour. In quiet hours nobody notices. So I calculate from the side of the database: what can it work on at the same time, and how much of that does each copy get. If there are many copies, I put a shared pool in front of the database.",
      "<p>A database with 16 cores cannot work on 800 queries at the same time. More connections only bring the waiting line inside, where it costs memory and switching. The old rule of the PostgreSQL project is twice the cores plus the number of turning disks, so for 8 cores and one disk it is 17.</p><p>The tempting reaction to waiting for a connection is a larger pool. First look at whether the database is busy. If it is almost idle and the pool is empty, the requests hold their connection while they do something else, for example call another service. Then you shorten the time held. A nasty special case is a request that takes a second connection while it holds the first. With ten threads and a pool of ten, all can wait for each other for ever.</p>",
      points=["Busy connections = rate × time held = 9", "Copies × pool size against the limit of the database", "Shorten the hold before you enlarge the pool", "Never take a second connection while holding one"],
      follow=["Why does transaction pooling break some features of a session?", "How large must a pool be so that 12 threads with 3 connections each can never block?"]),
    # sd-backend-anatomy, sd-containers
    Q('start-and-stop', E, 'm',
      "During every release a few customers see connection errors, and once a slow database made Kubernetes restart all copies at the same time. Which two settings of the service life cycle are wrong?",
      "One is about the end of a copy, one about the question of whether it lives.",
      "The first fault is the way in which a copy stops. When it gets SIGTERM, the load balancers have not heard of it yet and still send requests for some seconds. If the copy closes its door at once, those requests are refused. So after the signal it goes on serving for some seconds and reports that it is not ready, then it takes no new requests, finishes the running ones and ends. The second fault is that the liveness probe asks the database. A liveness probe should answer one question: would a restart of this copy help. A slow database does not get better when I restart the app. So liveness checks only the process itself, and readiness decides whether the copy gets traffic.",
      "<p>By hand: a pause of 8 seconds, then up to 20 seconds for the longest request, then 5 seconds of room make 33 seconds. The usual period of grace of 30 seconds is too short here, and the copy would be killed in the middle of the last request.</p><p>The tempting repair for the first fault is only a longer period of grace. The refused customers came at the beginning and not at the end, so it does not help them. The tempting repair for the second is to allow more failures before the restart. That only moves the common restart by some seconds. All copies ask the same database, so all of them fail together. They come back with empty caches and rush at the database that was the problem in the first place.</p>",
      points=["After SIGTERM: go on for some seconds, close, finish, exit", "Grace = pause + longest request + room", "Liveness: would a restart help", "Readiness: should it get traffic"],
      follow=["What should readiness check, and what happens if it checks the database too?", "How do you stop a worker that is in the middle of a long job?"],
      kind='Scenario'),
    # sd-resilience
    Q('retry-layers-out', E, 'm',
      "Three services call each other in a chain, and each one tries three times. The database at the end is down. What does this program print, and what is the lesson?",
      "Every try of the outer one starts a full round of the inner one.",
      "It prints 27 and 3. One request of a user becomes 27 calls to a database that is already in trouble, because each of three layers multiplies by three. If only the outermost layer repeats, the same request causes 3 calls. So retries belong to one layer, usually the one closest to the user or the one that knows whether a repetition is harmless. The others pass the error on. Between the tries I wait for a growing time with a random part, and I add a budget: at most 10 percent of the calls may be repetitions.",
      "<p>The budget is what helps in a long outage. A pause only moves the repetitions into the future. After an hour as many arrive per second as without any pause, only later. With 2,000 requests per second and a budget of 10 percent at most 2,200 arrive, no matter how long it lasts.</p><p>The tempting answer is 9, from three layers times three tries. Tries multiply and do not add up. The other trap is that each team finds its own three tries modest. Nobody sees the 27, because no single service has it in its code. Ask as well whether the call may be repeated at all. A payment without an idempotency key may not.</p>",
      kind='Output', lang='py',
      code='''calls = 0

def database():
    global calls
    calls += 1
    raise ConnectionError

def with_tries(inner, tries):
    def outer():
        for left in reversed(range(tries)):
            try:
                return inner()
            except ConnectionError:
                if left == 0:
                    raise
    return outer

for plan in [(3, 3, 3), (1, 1, 3)]:
    calls, service = 0, database
    for tries in plan:
        service = with_tries(service, tries)
    try:
        service()
    except ConnectionError:
        print(plan, calls)''',
      acode='''(3, 3, 3) 27
(1, 1, 3) 3''',
      points=["Calls at the bottom = tries to the power of the layers", "Repeat at one layer only", "Growing random pause and a budget of about 10 percent"],
      follow=["What does a circuit breaker add to this?", "How do you know in the inner service that a request is a repetition?"]),
    # sd-resilience
    Q('metastable', E, 'x',
      "A database can do 300 requests per second and normally gets 280. After a hiccup of ten seconds it stays down for hours, although the cause is gone. Every failed request is repeated once. Explain it, and say how you get out.",
      "Look for the loop that feeds itself.",
      "During the hiccup requests fail, and each is repeated once. So up to 560 requests per second arrive at a database that can do 300. Most of them time out, which causes more repetitions, and so the load stays high although the trigger has gone. This is called a metastable failure. The system has two stable states, a good one and a bad one, and the hiccup pushed it over. To get out I have to bring the load far below the limit. I turn away a large part of the traffic at the front, for example two thirds, wait until the queries succeed, and then let the traffic in again slowly. Later I weaken the loop, with a budget for retries.",
      "<p>The edge can be calculated. With one repetition, two times the load must fit into 300, so the system comes back by itself only up to 150 requests per second. At 280 it looked healthy for months and was one push away from the bad state. With two repetitions the edge is at 100.</p><p>The tempting first step is to restart everything. That empties the caches and adds load at the worst moment. Longer timeouts keep more work inside and make it worse too. The third temptation is to search for the cause of the hiccup. It is gone, and it does not explain why the system stays down. A cold cache can form the same kind of loop, since timed out queries never fill it.</p>",
      points=["The trigger is gone, a loop keeps it down", "Safe load = capacity ÷ (1 + retries) = 150", "Cut the load far below the limit, then return slowly", "Weaken the loop: retry budget, breaker, shedding"],
      follow=["Which graph shows you that you are in the bad state?", "Which requests would you turn away first?"],
      kind='Scenario'),
    # sd-microservices
    Q('split-or-not', E, 'm',
      "A team of nine people has a monolith in which every change breaks something elsewhere. The boss wants microservices. What do you advise?",
      "What exactly is broken, the size or the walls.",
      "I would not split it now. The trouble is that the parts have no borders inside the program. If we cut it today, the same confusion moves into the network, where each call is thousands of times slower than a function call and can fail. So first we draw borders between modules by business areas, such as orders, stock and billing. Each gets one door, its own tables and an owner, and a check in the build refuses every shortcut. That is a modular monolith, and it may be all that nine people ever need. We take a part out only for a reason that fits into one sentence, for example that it needs other machines, must be released by another team, or must survive when the rest is down.",
      "<p>When we do take one out, we put a door in front of it and send a copy of the reading traffic to the new program. We compare the answers, move 10 percent and then all, and delete the old code.</p><p>The tempting answer is yes, because large companies do it. The warning sign of a bad cut is that services are always released together. If orders and customers went out twelve times and always as a pair, they are one unit with a network in the middle. The availability speaks too. Three services in a row with 99 percent each give 97.03 percent. The Prime Video case of 2023 is often quoted as the proof against microservices. What it shows is narrower. One tool crossed a paid border several times for each second of video, and moving that border saved more than 90 percent of the cost.</p>",
      points=["First borders inside, guarded by the build", "Cut by business area, not by technique", "Split for a reason in one sentence", "Released together means one unit"],
      follow=["Which of the requests may you copy to the new program as shadow traffic, and which not?", "How do you find borders that hold?"],
      kind='Scenario'),
    # sd-testing-systems
    Q('test-the-unknown', E, 'h',
      "You want to test that a replicated store never loses a confirmed write, even when machines die. How do you set up such a test, and what do you write down when a request gets no answer?",
      "Clients, somebody who breaks things, a diary, and somebody who checks it.",
      "I follow the method of the Jepsen tests. Several clients write and read at the same time. A second program does harm meanwhile: it kills processes, cuts the network and moves clocks. Every client keeps a diary with the start, the end and the result of each operation. Afterwards a checker asks whether the promised model can explain this diary. If a request gets no answer, I write down unknown. It may have been carried out or not, so the checker accepts both. If I wrote failed and the value showed up later, it would look like an invention. If I left it out, nobody could explain the value either.",
      "<p>An example: 200 operations, 188 ok, 5 unknown and 7 refused. At the end 191 values are found, and all 188 confirmed ones are among them. Then 3 of the 5 unknown ones were carried out, and nothing is wrong.</p><p>The tempting conclusion from a green test is that the store is correct. It only says that no fault was found with these operations and this harm. One bad diary proves a fault, a good one proves only itself. And do not begin with the great machinery. A study of 198 failures in well known systems found that 92 percent of the catastrophic ones came from code that handled a signalled error wrongly, and that most failures could be produced with a unit test. So first make each neighbour fail in a small test.</p>",
      points=["Clients, saboteur, diary, checker", "Three results: ok, failed, unknown", "Green means that nothing was found", "Test the error handlers first"],
      follow=["What do you gain when clock, chance and network come from one seed?", "What must be fixed before you break something in the live system?"],
      kind='Design'),

    # ================================================================ Production
    # sd-observability
    Q('three-signs', P, 'e',
      "What is the difference between a metric, a trace and a log, and in which order do you use them at night?",
      "That, where, why.",
      "A metric is a number over time, and it tells me that something is wrong. It is cheap, so I keep it for everything and build my alarms on it. A trace follows one request through all services and tells me where the time went or where it broke. A log line tells me why, with the details of this one case. At night I go in this order. The alarm comes from a metric, for example too many failed checkouts. I open a trace of a failed one and see that the payment service waited for three seconds. Then I look for the log lines with the same trace id and read the reason. The trace id in every log line is what joins the three.",
      "<p>For the first page of a service four numbers are enough: latency, traffic, errors and how full it is. People should be woken up for what customers feel and not for a possible cause such as a busy processor.</p><p>The tempting answer is to log everything and search later. At 2,000 requests per second with 15 stretches of work each and 500 bytes for each one, that is 15 MB per second, and the search is slow when you need it most. A second trap is the latency during an outage. It can fall from 80 to 20 ms and look wonderful, because failing is quick. So show the latency of failed requests separately.</p>",
      points=["Metric: that. Trace: where. Log: why", "The trace id joins them", "Alarm on what customers feel", "Latency of failures in a separate line"],
      follow=["What must a service do with the traceparent header before it calls the next one?", "What do you look at when a service is slow and its processor is idle?"]),
    # sd-observability
    Q('cardinality', P, 'm',
      "A metric has the labels route with 40 values, status with 6 and pod with 50. A colleague wants to add the city of the user, with 3,000 values. What do you say?",
      "Labels multiply.",
      "I say no, and I show the multiplication. Each combination of label values is a time series of its own. Today there are 40 × 6 × 50 = 12,000. With the city there would be up to 12,000 × 3,000 = 36 million, and each one needs memory and an entry in the index. The metrics system would fall over, in the worst case during an outage. The question behind the wish is a good one, so I offer another place for it. The city goes into the trace or into a structured log line, where I can filter by it. If the city is really needed on a graph, I make one small metric with only the city and the count, and I group all but the largest cities.",
      "<p>If the metric is a histogram, it is even more. Ten buckets, a sum and a count make 12 series for each combination, so 3,000 combinations are already 36,000 series.</p><p>The tempting calculation adds: 40 + 6 + 50 + 3,000 is about 3,100, and that sounds harmless. The worst labels are those whose values come from users, such as a user id or a full address, because they grow without a limit. Set a limit for each metric in the collection, so that a careless release loses one metric and not the whole monitoring.</p>",
      points=["Series = product of all label values", "12,000 becomes 36,000,000", "Values from users never become labels", "Details belong into traces and logs"],
      follow=["How would you find the metric that uses most of the series?", "Ten servers each report a p99. How do you get the p99 of the service?"]),
    # sd-observability
    Q('tail-sampling', P, 'h',
      "Your trace store keeps every failed trace and one in a hundred of the good ones. In the store 40 percent of the traces have failed. What is the real error rate, and why did you sample this way?",
      "How many real requests does each kept trace stand for.",
      "The real rate is about 0.66 percent. I take 100 kept traces. 40 are failures, and each stands for itself. 60 are good, and each stands for 100, so they stand for 6,000. So there were 6,040 requests with 40 failures, and 40 ÷ 6,040 is 0.66 percent. We sample like this because the interesting traces are the failed and the slow ones, and those would nearly all be thrown away by a blind draw at the start. The decision is made at the end, when it is known how the request went, so all parts of a trace have to be kept in memory until then. For the error rate itself I ask the metric, which counts every request.",
      "<p>The memory is easy to calculate. If 4,000 traces of 8 KB arrive per second and we wait 20 seconds, 80,000 traces are in memory, about 640 MB.</p><p>The tempting answer is 40 percent, taking the sample for the whole. Dividing 40 by 100 gives 0.4 percent, which is close and still wrong, because the total changes as well. Another mistake is to let each service decide alone. If eight services each keep a stretch of work with 10 percent chance, a complete trace survives with 0.1<sup>8</sup>, which means never. The decision is made once for each trace and passed on, or it is calculated from the trace id, so that everybody comes to the same result.</p>",
      points=["Weight each kept trace with the inverse of its chance", "40 ÷ 6,040 = 0.66 percent", "Tail sampling costs memory and keeps the failures", "Count with metrics, understand with traces"],
      follow=["All parts of one trace must reach the same collector. How do you do that?", "When is sampling at the start good enough?"]),
    # sd-sre
    Q('burn-out', P, 'm',
      "The goal is 99.9 percent over 30 days. What does this program print, and at which of these error rates would you wake somebody up?",
      "The error rate divided by what is allowed.",
      "It prints a burn rate of 1 with 720 hours, 5 with 144 hours and 20 with 36 hours. The burn rate says how many times faster than allowed we use up the error budget. At a rate of 1 the budget lasts exactly for the 30 days. At 5 it is gone after 6 days, at 20 after a day and a half. I would wake somebody for the 20, because it is above 14.4, which means that more than 2 percent of the budget goes in one hour. The 5 is worth a ticket for the next working day. The 1 needs no alarm, since that is the failure we agreed to live with.",
      "<p>The number 14.4 comes from 0.02 × 720 hours, 2 percent of the budget in one hour. With a window of 28 days it is 0.02 × 672 = 13.4. The alarm looks at one hour and at the last five minutes together. The long window makes sure that it matters, and the short one makes the alarm stop soon after the trouble is over.</p><p>The tempting alarm is a fixed one: page when more than 1 percent of the requests fail. It rings for a blip of one minute that costs nothing, and it is silent about a leak of 0.25 percent that uses up the whole budget in 12 days. With very little traffic every such rule breaks. If a service has 12 requests per hour, one failure is a burn rate of 83.</p>",
      kind='Output', lang='py',
      code='''SLO, WINDOW_HOURS = 0.999, 30 * 24
allowed = 1 - SLO

for error_rate in (0.001, 0.005, 0.020):
    burn = round(error_rate / allowed, 1)
    print(error_rate, burn, WINDOW_HOURS / burn)''',
      acode='''0.001 1.0 720.0
0.005 5.0 144.0
0.02 20.0 36.0''',
      points=["Burn rate = error rate ÷ (1 − SLO)", "Time until empty = window ÷ burn rate", "Page above 14.4 over one hour and five minutes", "Slow leaks become tickets"],
      follow=["What should happen when the budget is used up on day ten?", "Where do you count good requests, and why not in the log of the app?"]),
    # sd-deploy-safety
    Q('canary-size', P, 'x',
      "Your usual error rate is 1 percent. A new version may raise it to 2 percent. The service has 40 requests per second, and the canary gets 5 percent of them. How long must it run before you can trust the comparison?",
      "Requests decide, not minutes.",
      "I need enough requests to tell 2 percent from 1 percent with some certainty. My rule of thumb is 9 × p × (1 − p) ÷ (q − p)². That is 9 × 0.01 × 0.99 ÷ 0.01², about 891 requests. The canary gets 5 percent of 40, so 2 requests per second, and needs about 446 seconds, seven and a half minutes. I would round up to 15 minutes and make sure that it is not a quiet hour. I compare it with a control group of the same size that runs the old version at the same time, and not with the numbers of yesterday. And before I start, I fix the value at which the tool goes back by itself.",
      "<p>If the new version had 3 percent errors, 223 requests would be enough. Half the difference needs four times as many requests. This is why a small fault passes a short canary, and why the later steps of a rollout still need watching. A canary that is half as large needs the same number of requests and therefore twice the time.</p><p>The tempting answer is a fixed time, such as ten minutes for every service. At 100 requests per hour ten minutes prove nothing. And if a canary shows no errors at all, first check whether it got any requests. Some faults do not show at any size, because the new code is not executed yet. It sleeps until a new kind of record appears, and then it wakes everywhere at once. Such a branch belongs behind a flag that is itself opened in steps.</p>",
      points=["n ≈ 9 × p × (1 − p) ÷ (q − p)² = 891", "2 requests per second: about 7.5 minutes", "Control group at the same time", "Half the difference needs four times the requests"],
      follow=["Which numbers besides errors would you compare?", "Which kind of fault does a canary never find?"],
      kind='Design'),
    # sd-deploy-safety
    Q('undo-half', P, 'h',
      "On 1 August 2012 Knight Capital removed its new code from seven correct servers during an incident, and the losses grew. What had happened, and which rules for releases do you take from it?",
      "The change had two halves.",
      "The new code used a flag again that had once switched on an old function. It was brought to eight servers, and one was forgotten. That server understood the flag in its old meaning and traded without a pause. In the search for the fault the new code was taken off the seven correct servers. But the orders still carried the flag, so now all eight servers had the old code that misunderstood it. My rules are these. A release belongs to a tool that checks that every server has the same version. The name of a flag is never used again. And undoing means undoing the whole change, the code and the setting, or stopping the machine.",
      "<p>There were also warnings. From about eight in the morning, an hour and a half before the market opened, the system sent 97 mails that named the old function. Nobody was told to act on them. An alarm that goes to a mailbox is not an alarm.</p><p>The tempting lesson is that people should be more careful. Careful people forget one of eight servers once in a while, so the check has to be a machine. The other tempting lesson is that undoing is always safe. It is safe only if the old version can still live with everything that the new one has left behind, which means flags, records and messages. Where that is not true, I first release a version that can read both forms and activate the new form in a second step.</p>",
      points=["Code and flag were one change", "Undo all of it or stop the machine", "Never reuse the name of a flag", "A tool checks that all servers are equal", "Alarms need a receiver who acts"],
      follow=["Version 2 writes records that version 1 cannot read. How do you release it?", "How would you limit the damage of a trading program that goes wild?"],
      kind='Scenario'),
    # sd-data-migrations
    Q('alter-queue', P, 'm',
      "An ALTER TABLE that needs one millisecond of work stopped the whole shop for half a minute. How is that possible, and how do you run such a change safely?",
      "It stood in a line, and everybody stood behind it.",
      "The change needs the table for itself for a moment. When it arrived, a long report was reading the table, so the change had to wait. That alone would be harmless. But every query that comes after a waiting ALTER TABLE has to wait behind it, even simple reads. So one report plus one tiny change stopped all customers. I set a lock timeout before the change, for example two seconds. If it does not get the lock in that time, it gives up, the line dissolves, and a script tries again a little later. I also look for long transactions before I start.",
      "<p>By hand: a report runs for 45 seconds, the change arrives after 15 seconds, and 80 readers come per second. The change waits for 30 seconds, and 30 × 80 = 2,400 readers stand behind it.</p><p>The tempting answer is that the change rewrote the table. Some changes do that, for example a new column with a random default, and then the time grows with the rows. At 1.5 seconds for a million rows, 400 million rows need 10 minutes. So ask of every command which kind it is: does it only change the catalog, does it read all rows, or does it write them anew. For the second kind there are gentle ways. Add a constraint with NOT VALID and check it later with VALIDATE, and build an index with CREATE INDEX CONCURRENTLY.</p>",
      points=["A waiting ALTER TABLE blocks all later readers", "lock_timeout and try again", "Catalog only, read all rows, or write all rows", "NOT VALID plus VALIDATE, index CONCURRENTLY"],
      follow=["Why should you not run this at night and hope for the best?", "How do you change the type of a column in a large table?"],
      kind='Scenario'),
    # sd-data-migrations
    Q('rename-column', P, 'h',
      "You must rename a column in a table with 400 million rows while the shop stays open and servers are updated one by one. List the steps, and say after which step you can no longer go back.",
      "Both versions of the program must be happy at every moment.",
      "First I add the new column, empty. Second, a release writes both columns and still reads the old one. Third, I copy the old rows in small portions along the primary key, with a bookmark and a brake, and only where the new column is still empty. Then I count the rows in which the two differ until the count is zero. Fourth, a release reads the new column and still writes both. Fifth, a release writes only the new one. Sixth, some time later, I drop the old column. The way back closes at step five. From then on new rows have nothing in the old column, so an old program would find holes.",
      "<p>Writing both must begin before the copy. Otherwise the rows that arrive during the copy are missing. The condition that the target is still empty must stand in the same statement as the write. If a program reads a batch, calculates and writes it back, it can cover a change that a customer made a moment ago with the old name.</p><p>The tempting answer is ALTER TABLE ... RENAME, which takes a millisecond. In that same millisecond every server that still runs the old code breaks. It is also tempting to say that the way back closes when the column is dropped. The loss begins one step earlier, quietly, and you would discover it only during a rollback. For the portions: if a customer may wait 40 ms and a row takes 0.02 ms at noon, a portion has at most 2,000 rows.</p>",
      points=["Add, write both, copy, read new, write only new, drop", "The way back closes at write only new", "Small portions, only empty rows, count the differences", "Never one step that breaks a running version"],
      follow=["How long does the copy take, and how would you slow it down automatically?", "How does this change when the two places are two different databases?"],
      kind='Design'),
    # sd-multi-region
    Q('rpo-rto', P, 'e',
      "Explain RPO and RTO with an example, and say why a replica is not a backup.",
      "One looks back, the other looks forward.",
      "RPO is how much work I may lose. It looks back from the disaster to the last good copy. RTO is how long it may take until customers are served again, and it looks forward. If the second region is 4 seconds behind and the shop takes 350 orders per second, a sudden switch may lose 1,400 orders. That is the RPO in real life. If it takes 10 minutes to notice, 25 to decide, 90 to copy and 40 to check, the RTO is 165 minutes, no matter what the plan says. A replica helps when a machine dies. It does not help when somebody deletes the wrong table, because it carries out the same command a moment later. For that I need a backup that can go back to a time before the mistake.",
      "<p>Such a backup is a full copy plus the archived log since then, so I can stop one minute before the mistake. At least one copy should be protected so that nobody can delete it for some weeks, not even an administrator, since stolen passwords give valid commands.</p><p>The tempting proof is that the backup job is green. It shows that a file exists. Only a restore, followed by questions to the restored data, shows that it is complete. The other thing that is forgotten in the RTO is the time to notice and to decide. In the example above only 90 of the 165 minutes are copying, so faster disks would not save the promise of two hours.</p>",
      points=["RPO: lost work, looking back", "RTO: time until served, with noticing and deciding", "A replica obeys a wrong delete", "Test by restoring and asking questions"],
      follow=["Which of the four disaster strategies fits an RTO of ten minutes?", "One file of the archived log is missing. How far does the recovery get?"]),
    # sd-multi-region
    Q('three-regions', P, 'm',
      "Three regions are active and share the load equally. How full may each one be, and what does a write that waits for two regions cost?",
      "Calculate the day after the loss.",
      "If one region fails, the other two must carry everything. So each may be filled to at most two thirds, about 67 percent. In general it is n − 1 divided by n. At 80 percent each, the loss of one would push the others to 120 percent, and then they fail as well. For the write, distance sets the price. Light in fibre covers about 200 km in a millisecond. If the regions are 7,000 km apart, the way there and back takes at least 70 ms, and every write that waits for the other side is slower by that much. In return no confirmed work is lost. If the line is cut, such a write cannot finish, so I also decide what happens then.",
      "<p>Many products choose differently for each kind of data. A customer gets a home region, his writes stay there, and the copy to the others is a few seconds late. Only the few things that must be unique in the whole world pay for the distance.</p><p>The tempting answer to the first part is to rely on autoscaling. In the minute in which a region fails, everybody else in the remaining regions asks for new machines too, and the service that starts machines may be ill itself. So the spare room already runs. The tempting slip in the second part is 35 ms, which counts only one way. And three regions that each serve every customer are no protection against a poisonous request. After an error it is sent to the next region and breaks that one as well.</p>",
      points=["Fill to at most (n − 1) ÷ n", "7,000 km: at least 70 ms for each waiting write", "Spare room must already run", "Give each customer a home region"],
      follow=["How do cells limit the damage of a poisonous request?", "Two regions change the same row during a cut. What are your options?"]),
    # sd-multi-region, sd-sre
    Q('rescue-strings', P, 'h',
      "Your failover plan starts new machines in the second region and changes a DNS record through the interface of the provider. What is the weak point, and how would you build the plan?",
      "Which parts must work on the worst night.",
      "The plan depends on the parts that are most likely to be ill in that hour. A cloud has a data plane, which does the daily work, such as answering DNS questions and passing requests, and a control plane, which makes changes, such as starting machines and editing records. The control plane is more complicated, and in a disaster everybody uses it at once. So the rescue may only use what already runs. The machines in the second region are running and warm. Both DNS entries exist, and a health check decides which one is given out. The access rights, the images and the runbook are already there too. Then we practise by cutting the regions apart on a normal day.",
      "<p>The event of 19 and 20 October 2025 in one region of AWS shows it. The entry in DNS was repaired after about two and a half hours, but starting new machines worked normally again only 14 hours after the start. Machines that were already running went on.</p><p>The tempting plan is the cheap one: start everything when it is needed. It works in each test, because in a test the control plane is healthy and nobody else is asking for machines. The other thing people overlook is a hidden string between the regions, for example a login service, a place for secrets or a build system that lives only in the first one. You find those only by cutting. Before you switch, also stop the writes in the old region, since it may be alive and only cut off.</p>",
      points=["Data plane for the rescue, never the control plane", "What you need in an emergency already runs", "Cut the regions apart on a normal day", "Stop the old writer before the new one starts"],
      follow=["What does it cost to keep the second region warm, and how would you defend that?", "Who may press the button, and how fast?"],
      kind='Design'),
    # sd-containers
    Q('throttled', P, 'h',
      "A container has a limit of half a processor. The dashboard shows that it uses only 20 percent on average, and still some requests are strangely slow. Explain it with numbers and say what you look at.",
      "The kernel counts in short periods.",
      "The limit is not a slower processor. The kernel gives the container 50 ms of work in each period of 100 ms, at full speed, and when they are used up, the program sleeps until the next period. A request that needs 60 ms of calculation works for 50 ms, sleeps for 50 and works for 10 more. It takes 110 ms and not 60. If the program has many threads, the share is gone even faster. Over a minute there are many quiet periods, so the average stays at 20 percent. I look at the count of throttled periods of the container, not at the average. Then I raise the limit, make the bursts smaller or run fewer threads.",
      "<p>With 8 threads and a limit of two processors the share is 200 ms per period. Eight threads use it up in 25 ms, and then everything sleeps for 75 ms of each 100.</p><p>The tempting answer is 120 ms for the request, as if the processor ran at half speed. The other tempting conclusion is that the application must be fine because 20 percent looks idle, so one searches in the database. Memory is different. There is no way to give a little less of it for a while, so a container that goes above its memory limit is killed without a word. In the first case you see slowness, in the second a restart with the reason OOMKilled.</p>",
      points=["Limit = share per 100 ms period at full speed", "60 ms of work needs 110 ms", "Look at throttled periods, not at the average", "Processor: slowed. Memory: killed"],
      follow=["Why can a pod stay pending although five cores are free in the cluster?", "What is the difference between a request and a limit?"],
      kind='Scenario'),
    # sd-compute-cost
    Q('function-or-box', P, 'm',
      "A small service can run as a function or as two containers that are always on. The containers cost 72 dollars a month together, and a million requests cost 1.80 dollars as a function. How do you decide?",
      "One price grows with each request, the other in steps.",
      "First the crossing point: 72 ÷ 1.80 = 40 million requests per month, which is about 15 per second all day long. Below that the function is cheaper, above it the containers. Then I look at the things that this number hides. A function pays for its running time, also when it only waits. If a partner becomes ten times slower, my bill for running time becomes about ten times larger, while a container can serve other requests in the meantime. A function may also have cold starts, for example when 50 requests arrive in one second and only 10 warm places are free. And at last I ask what the team knows. A difference of 50 dollars a month does not pay for a week of learning.",
      "<p>So for a service with quiet nights and sudden peaks I take the function. For steady traffic that waits a lot for others I take the containers. I write down the crossing point and look again when the traffic comes near it.</p><p>The tempting answer is a rule such as functions are cheap or functions are expensive. Both are true on one side of the crossing point. Another mistake is to compare only these two lines of the bill. Traffic through a network gateway or between zones can be larger than both. For 6,000 GB per month at 4.5 cents, the gateway alone costs 270 dollars, and a direct way to the object store inside the region may cost nothing.</p>",
      points=["Crossing point: 72 ÷ 1.80 = 40 million a month", "Waiting time is paid in a function and shared in a container", "Include the time of the team", "Write the cost of moving data on every arrow"],
      follow=["How do you measure the cost of one order?", "Which work would you put on machines that can be taken back within two minutes?"],
      kind='Design'),
    # sd-security-privacy
    Q('envelope', P, 'h',
      "You encrypt personal data in a database of 36 TB. Why do you use a data key for each record and a master key in a key service, and what does that make possible later?",
      "Lock the many small keys with one large one.",
      "Each record is encrypted with its own small data key. The data key is stored next to the record, but it is locked with the master key, and the master key never leaves the key service. This is called envelope encryption. If the master key has to be changed, I only lock the small keys again and do not touch the data. With one single key I would have to encrypt all 36 TB again, and at 250 MB per second that takes 40 hours. With small keys there are, for 3 million records, only about 180 MB of locked keys. It also lets me forget somebody. If I destroy the data key of one person, his data becomes unreadable in every copy and every backup.",
      "<p>The protection does not come from the method, it comes from the rights at the key service. A thief who copies the whole database gets noise in the encrypted fields and can still read the open ones, such as amounts and times. An attacker who can act as the app can ask the key service like the app does. So calls to it are limited and logged.</p><p>The tempting shortcut for personal data is a plain hash of the phone number. With 7 unknown digits there are 10 million possibilities, and a computer that tries 20 million hashes per second is through in half a second. The trap in the forgetting is the backup. If the table with the keys lies in the same backup as the data, a restore brings the person back. Keep keys in a separate backup with a short life and run the list of deletions again after every restore.</p>",
      points=["Data key per record, locked by a master key", "Changing the master key touches only small keys", "Destroying a data key makes every copy unreadable", "The rights at the key service are the real wall"],
      follow=["A database password was stolen. What do you do after you have changed it?", "From when on is a deleted person really gone from all backups?"],
      kind='Design'),

    # ================================================================ Case studies
    # sd-case-shortener
    Q('case-shortener', C, 'm',
      "URL shortener: do you answer a click with 301 or 302, and why is this one digit a decision for years?",
      "Who remembers the answer, and can you call it back.",
      "I answer with 302. A 301 says that the move is permanent, so browsers may remember it and never ask me again. That saves me some load, and it takes two things away. I can no longer count the later clicks, and if the owner changes the target or I must block a bad page, the browsers that remember the old answer still go there. I cannot reach into the memory of a stranger’s browser. With 302 every click comes to me. I can afford that. 100 million new links a month with 100 clicks each are about 3,900 clicks per second on average and 19,300 at the peak, which a cache and some replicas carry easily.",
      "<p>These numbers shape the whole design. New links are only about 39 per second, so making them is no problem, and opening them must nearly always work. The path of the click therefore uses the cache and replicas and never waits for the main database. Counting goes into a queue, because a counter in the row of a famous link would turn the cheapest request into a line in front of one row.</p><p>The tempting answer is 301, because it is faster and sounds like the right word for a link that never moves. If a service has used it for a year and then wants editable links, the honest answer is to switch to 302 for new visitors and to tell the owners that old visitors cannot be reached. For the code itself I propose a random one and let the primary key refuse a double. Looking first whether it is free leaves a gap between the look and the insert.</p>",
      points=["301 is remembered and cannot be called back", "302 keeps changes, blocking and counting possible", "39 writes against 19,300 clicks per second at the peak", "Random code plus primary key"],
      follow=["A robot asks for millions of codes that do not exist. Why does storing each no in the cache not help?", "How long must a code be if links are meant to be private?"],
      kind='Design'),
    # sd-case-feed
    Q('case-feed', C, 'h',
      "News feed: do you build the feed when somebody posts or when somebody reads, and what do you do with an author who has 30 million followers?",
      "Divide the feeds opened by the posts written.",
      "I divide first. 100 million people open the feed ten times a day, so that is 1,000 million readings against 20 million posts. The 200 followers of an average author stand on both sides and cancel out, so collecting at reading would be 50 times the work of delivering at writing. So each new post is delivered into the stored feeds of the followers. The famous author breaks this. 30 million deliveries for one post would fill the queue, and the posts of ordinary people would wait behind them. So above a limit, for example 100,000 followers, I do not deliver. The readers collect the newest posts of those few authors when they open the page, and the page joins both lists and removes doubles by the post number.",
      "<p>What is stored in a feed is only the number of the post, its author and its time, 16 bytes. With 800 entries for each of 100 million people that is 1.28 TB, spread over the memory of several machines. The text of the post, whether it was deleted and whether somebody is blocked are looked up when the page is built. That check at reading is what makes a block take effect at once.</p><p>The tempting answer is to copy what a famous company does. If a product has 50 million readings and 100 million notes a day, the same division says collect. The other thing people forget is the bad day. A feed can be built again from the posts, but if all stored feeds are lost at once, everybody collects at the same time, and that is 50 times the normal work. So rebuilding needs a limit too.</p>",
      points=["Readings ÷ posts = 50, so deliver at writing", "Above a limit of followers collect at reading", "Join, remove doubles, check rights at reading", "Feeds can be rebuilt, with a limit"],
      follow=["An account passes the limit today. Which data do you have to move?", "The ranking team changes the order twice a week. What must you not store?"],
      kind='Design'),
    # sd-case-chat
    Q('case-chat', C, 'h',
      "Chat: what does one tick on a message promise, and how do all phones in a group come to the same order without holes?",
      "Saved first, and one place that counts.",
      "One tick means that the message is saved on our side, nothing more and nothing less. The server writes it into the log of the chat first and confirms afterwards. If the confirmation is lost, the phone sends the message again with the same id, and the server recognises it and gives the old number back. For the order, one place is responsible for each chat and gives each message the next number, 51, 52, 53, without holes. Every phone sorts by this number. If a phone has 50 and receives 52, it knows that 51 is missing and asks for everything after 50. The time is shown and never used for sorting, since the clocks of phones are wrong.",
      "<p>The number is part of the primary key together with the chat. If after a network problem two servers both believe that they are responsible, the second number 51 is refused, and that server learns that it was replaced.</p><p>The live line is only the fast way and not the safe one. A table says which gateway holds which phone, and it may be wrong. Then the message comes a little later, when the phone reconnects and asks for what it has missed. The tempting design is one automatic counter for all messages in the database. Numbers then become visible in another order than they were given out, and a phone that asks for everything after its largest number misses a message for ever. The receipts follow the same idea. For each member I store delivered up to and read up to, and the unread number is a difference and not a counter that can go wrong.</p>",
      points=["Tick = saved, then confirmed", "One counter for each chat, complete numbers", "A hole in the numbers is visible to the phone", "Delivered up to, read up to"],
      follow=["Each of 300 group members is told about every reading. What happens to the cost when the group doubles?", "What changes when messages are encrypted from end to end?"],
      kind='Design'),
    # sd-case-collab
    Q('case-collab', C, 'h',
      "Shared document: somebody edits for two hours without a connection while the team goes on working. What does his device send when it returns, and who decides how the texts are joined?",
      "Changes, not documents.",
      "It does not send the document, because that would cover the work of the others. While offline it keeps a list of small changes, each with an id and the number of the server state on which it is based. When it returns, it first asks for everything after its last number and puts its own changes on top of that. Then it sends its list. One server is responsible for each document and puts all changes into one order, so everybody ends with the same text. For text the places have moved in the meantime, so a late change must either be rewritten to its new place, or the letters have names that never change. The first is called OT, the second CRDT. With a server in the middle OT is enough. If devices must join without a server, I take a CRDT.",
      "<p>A small example: the text is HOUSE. Asha inserts one letter at the front, and Ben deletes place 4, the E. When Ben’s change arrives at Asha, the E stands at place 5, so the change must be rewritten to 5. Without that she would delete the S.</p><p>The tempting answer is a CRDT for everything. The colour of a shape is replaced as a whole, so the last value in the order of the server is enough. A budget file whose inside we do not know is not merged at all. If both sides changed it, we keep both and let a person decide. And equal is not the same as right. A method can bring all copies to the same letter salad when two people type into the same gap. If a device was away for so long that the server no longer has the old changes, it gets the whole document, and only then its waiting changes are put on top.</p>",
      points=["Send changes with an id and a base number", "Fetch first, then send", "One server orders the changes of a document", "Text needs OT or CRDT, a colour does not", "Unknown files: keep both"],
      follow=["Why must a CRDT remember deleted letters?", "Asha moves folder A into B while Ben moves B into A. Why does the last value not solve this?"],
      kind='Design'),
    # sd-case-geo
    Q('case-geo', C, 'h',
      "Ride hailing: where do you keep the positions of a million drivers, and how do you make sure that one driver is never promised to two riders?",
      "Two kinds of data with two kinds of promises.",
      "I separate them. A million drivers who report every 4 seconds make 250,000 writes per second. That is by far the largest number in the design, and it leaves almost nothing behind, since only the newest position counts. With 100 bytes for each driver that is 100 MB. So positions live in memory, split by city, in a grid of boxes, and a driver who is silent is swept out of the search. If this store is lost, it fills itself again within seconds. The promise is different. Whether a driver is free lives in a database with transactions. The search only gives candidates. Then one statement claims the driver, but only where his state is still free. If it changes one row, he is mine. If it changes none, I try the next candidate.",
      "<p>For the search I ask my own box and its eight neighbours, because the nearest car may stand just behind a border, and then I measure the real distance of each candidate. The boxes must be at least as wide as the radius, otherwise places at the edge are missed without any error.</p><p>The tempting mistake is to read the state, think for a moment and then write. In our chapter twenty riders were promised the same driver that way, because all of them read free before anybody had written. With one statement that locks a free row and skips rows that others hold, each rider gets a different driver. The second mistake is to end a trip because the phone is silent. In a tunnel every phone is silent. Silence removes a driver from the search and never touches a running trip.</p>",
      points=["Positions: 250,000 writes per second, in memory, may be lost", "Trips and states: database, exact", "Claim with a condition, one row changed means yes", "Nine boxes, then measure"],
      follow=["The position store says free and the trip database says driving. Who is right?", "When does it pay to collect requests for a few seconds before matching?"],
      kind='Design'),
    # sd-case-booking
    Q('case-booking', C, 'h',
      "Ticket sale: two million people come in the first minute for 60,000 seats. Which part of the system is really in danger, and what do you put in front of it?",
      "Compare the orders with the requests.",
      "The sale itself is small. 60,000 seats of 100 bytes are 6 MB. With 2.5 tickets for each basket there are 24,000 orders, about 40 per second over ten minutes, and one database can do that. The danger is the crowd. Two million people in a minute are 33,000 arrivals per second, and with ten requests for each page 330,000 requests per second. So I solve two problems in two places. The crowd meets a waiting room, made of static pages and signed passes. It lets in only as many as leave. If the shop can serve 9,000 people at once and each stays three minutes, that is 9,000 ÷ 180 = 50 per second. Behind it, one statement with a condition sells a seat only if it is free, and a unique constraint makes a second ticket impossible.",
      "<p>A seat in a basket is held with an owner and an end time. Everybody compares the end with the clock, so no cleaning job is needed to free it. If the payment arrives after the end, I check whether the seat is still free and refund if it is not.</p><p>The tempting answer is more servers and a faster database. The wave comes from the rule that the first millisecond wins. If the waiting room opens at 9:30 and gives out places by chance at 10:00, people come over half an hour, and the wave is gone. Be honest with those who have no chance. If 60 percent of the visitors buy, about 40,000 people are enough for all tickets, so number 200,000 should hear it early. And if the waiting room does not know how full the shop is, it stays closed. An open door brings the crowd in, and then nobody buys.</p>",
      points=["40 orders against 330,000 requests per second", "Admission = room ÷ length of a visit = 50 per second", "Conditional write plus unique constraint", "Hold = owner and end time", "In doubt the door stays closed"],
      follow=["One popular item has a single stock row that is locked for 4 ms per order. What is the limit, and how do you raise it?", "Two families want the seats 3 and 4 in different order. How do you avoid a deadlock?"],
      kind='Design'),
    # sd-case-money
    Q('case-money', C, 'x',
      "Wallet: your server asks the bank to pay and gets no answer. What do you tell the customer, what stands in your books, and who finds out the truth?",
      "Unknown is a state of its own.",
      "I tell the customer that the payment has started and is not finished yet, because that is the truth. Before I asked the bank, I had written the payment into my database with its key and the state started. So even if my server dies now, there is a row that says what was going on. In the books the amount has left the wallet of the customer and lies in an account for money on its way, so the sum over all accounts is still zero. A worker looks at all payments that have stood on started for some time and asks the bank with the same key. If the bank knows the key, I get the old result. If it does not, I can send the payment again without danger. In the evening I compare my list line by line with that of the bank.",
      "<p>The books work with double entry. Each transfer is two or more lines that add up to zero, all in one transaction, and no line is ever changed. A mistake is corrected with a new transfer. Amounts are whole numbers in the smallest coin.</p><p>The tempting answer is to report an error so that the customer can try again. If the bank had paid, he pays twice. The opposite, to assume success, gives goods away. The comparison in the evening is needed although my own books are perfect. The rule that everything adds up to zero compares my lines only with each other, and the bank has its own book. If one payment in 500,000 loses its answer and there are 25 million a day, that is 50 open cases every day, so this is not an accident but a normal path of the program.</p>",
      points=["Write the intention before you act", "State started, money in a transit account", "A worker asks with the same key", "Lines add up to zero, never change one", "Compare with the bank each day"],
      follow=["All 2,300 payments per second raise the balance of one fee account. What do you do?", "Two wallets live in two databases. How does a transfer look in between?"],
      kind='Scenario'),
    # sd-case-media
    Q('case-media', C, 'm',
      "Video platform: why is a film cut into pieces of a few seconds in several sizes, and what does it mean when the share served by the CDN falls from 98 to 96 percent?",
      "Small pieces help the encoder, the phone and the cache.",
      "The pieces serve three partners. The encoder can work on many pieces side by side, and when a worker dies, one piece is lost and not the whole film. The phone can choose the size again for every piece. It looks at its buffer and at the measured speed, so it goes down to a smaller picture before the film stops. And the pieces never change, so a CDN can keep them for as long as it likes. The fall from 98 to 96 percent looks small and means that the load on my object store has doubled, because the misses went from 2 to 4 percent. If people watch 20 terabit per second, the store has to deliver 0.8 and not 0.4 terabit. So I put the misses on my dashboard and not the hits.",
      "<p>By hand for the phone: the next piece is 4 seconds of film with 5 Mbit per second, so 20 Mbit. Over a line with 2 Mbit per second it takes 10 seconds. With 6 seconds in the buffer the film stands still for 4 seconds. A player that had chosen 1.5 Mbit would have needed 3 seconds.</p><p>All sizes must be cut at the same moments, at key frames, or the phone cannot change between them. The bytes never pass through my servers. They go to the object store with a signed address and come back from the CDN. The tempting answer is very short pieces, since they lower the delay of a live match. They also mean more requests, a smaller buffer and more stops on a bad line. Order matters at the end of the work as well. First all pieces are stored, then the list that names them is published, so a crash leaves rubbish and not a film with holes.</p>",
      points=["Pieces: work side by side, change size, cache for ever", "Loading time = length × size ÷ speed", "98 to 96 percent doubles the load behind", "Pieces first, then the list"],
      follow=["A live match is 18 seconds late. Where does the delay come from?", "Why is it dangerous when a sync server says that it already has a block just because somebody names its hash?"],
      kind='Design'),
    # sd-case-crawler-scheduler
    Q('case-crawler', C, 'h',
      "Web crawler: a shop has 100,000 pages and answers in 300 ms. You have a thousand machines. How long does this shop take, and what does that say about the design?",
      "You are a guest.",
      "It takes about three and a half days, and my thousand machines do not change that. I ask a site only one question at a time and then wait about ten times as long as the last answer took. That is 3 seconds here, so 86,400 ÷ 3 = 28,800 pages a day. The speed of one site is set by politeness. More machines only help when many other sites are ready. So the heart of the design is not the program that fetches but the one that decides what may be fetched next. I give each site to one machine. Its queue, its pause, its rules from robots.txt and its memory of known pages live there, so no two machines must agree on when this site may be asked again.",
      "<p>The number of sites follows from it. If each site may be asked every 4 seconds and I want 500 pages per second, at least 2,000 different sites must be ready at every moment.</p><p>The tempting start is with threads and languages, because fetching feels like the work. The other trap is endless sites, for example a calendar with a link to the next day for ever. A filter for known addresses does not stop it, since every address is new, so there is a limit of pages for each site. If the filter is a Bloom filter with 1 percent error and nothing exact behind it, about 1 percent of the new pages is never fetched, and nobody notices. When robots.txt answers with a 404, all is allowed. When it answers with an error of the server, nothing is allowed for the time being.</p>",
      points=["Pause ≈ 10 × the last answer, one request at a time", "28,800 pages a day for this site", "Divide the work by site", "Limits against endless sites"],
      follow=["The same machines also run planned jobs. How do you make sure that the midnight report runs once?", "A worker wakes up after its loan has ended and writes its result. What stops it?"],
      kind='Design'),
    # sd-case-analytics
    Q('case-analytics', C, 'h',
      "Ad clicks: advertisers want live numbers and at the end of the month a bill. Do both come from the same place?",
      "One number steers, the other one pays.",
      "No. Every click goes into a log first, and from there two paths begin. The quick path adds clicks up in memory and writes one row for each advertisement and minute. A popular advertisement with 2,000 clicks per second is then one row per minute and not 120,000 updates. Those numbers are some seconds old and good enough to steer a campaign. The bill comes from a second count each night over the raw clicks of the whole day. It sees clicks that arrived late because a phone was offline, and it removes repetitions by the id of the click. Both numbers are compared every day, and an alarm rings when the difference is unusual.",
      "<p>In the quick path the sums and the place in the log are saved in one transaction. If the place is saved separately, a crash counts the last parcel twice or not at all. That still does not remove clicks that a phone sent twice. They stand in the log twice, and only the id of the click tells.</p><p>The tempting answer is that one exact system is better than two. It would have to wait for late clicks before it shows anything, and a program with an error on Tuesday would have no witness. Another trap is a perfect match. If both numbers agree to the last click for a month, I become suspicious, since late clicks exist every day. Perhaps both paths read the same source with the same mistake. The raw clicks are kept because every other number can be made again from them, 200 GB a day in our estimate.</p>",
      points=["Log first, everything else can be made again", "Add in memory, write once per window", "Quick number steers, nightly number pays", "Sum and place in one transaction, ids against repeats", "Watch the difference"],
      follow=["The readers are 60 million events behind, manage 50,000 per second, and 30,000 arrive. When have they caught up?", "Three servers each send their best ten songs. When is the joined top ten wrong?"],
      kind='Design'),
    # sd-case-kv
    Q('case-kv', C, 'x',
      "Distributed key value store: two of the three homes of a key are down, and a customer wants to put something into his basket. Do you accept the write, and what does that do to N = 3, W = 2, R = 2?",
      "Which is worse, a no now or an old value later.",
      "For a basket I accept it. I let the next machines on the ring stand in for the two that are missing. They keep the write with a note for whom it is, and hand it over when the home is back. This is called a sloppy quorum. The price is that the rule R + W greater than N no longer holds. It speaks about three fixed homes. If the write went to C and two neighbours, and then A and B come back, a reader may ask A and B and get the old basket. For a basket that heals in a moment and is better than an error at the till. For an account balance I would refuse the write and say so. So the first question in this case is which of the two the product can live with.",
      "<p>When both sides have changed, versions show whether one had seen the other. If not, I keep both and let the program join them, for a basket by putting both contents together. A deleted item can come back that way, and that must be acceptable too.</p><p>The tempting answer is that W = 2 was reached, so all is well. The other tempting belief concerns the strict store. If it refuses a write because only one home answered, that home may already have it on its disk, and it can appear later. A refusal means not confirmed, and not that nothing happened. Notes and repair while reading are only best efforts. The regular comparison of the copies with Merkle trees is what guarantees that they become equal, and marks for deleted keys must live longer than the time between two such comparisons, or deleted values return.</p>",
      points=["Sloppy quorum: writing goes on, the overlap is gone", "Basket yes, balance no", "Refused means not confirmed", "Keep both versions when neither saw the other", "Merkle comparison guarantees, hints only help"],
      follow=["Why does W = 3 and R = 3 still not give you a safe compare and set?", "One rack with 20 of 60 machines is unreachable. What should the store not do at once?"],
      kind='Design'),
    # sd-case-llm
    Q('case-llm', C, 'x',
      "LLM gateway: a team may use 30,000 tokens per minute. Nobody knows how long an answer will be before it is written. How do you enforce the limit?",
      "Lend the largest possible cost, give back the rest.",
      "I cannot wait for the answer to know its price, since many requests are on their way at the same time. In our chapter twenty requests came together, each looked at the counter, each saw that there was room, and 44,345 tokens passed a limit of 30,000. So I take the largest possible cost first, which is the length of the prompt plus the highest number of tokens that the answer may have. Checking and taking is one step in the shared store. When the answer is complete, I give back what was not used, once and only once. If the gateway dies meanwhile, the loan ends by itself after some time. If there is not enough left, the request gets a 429 with a time to come back.",
      "<p>By hand: a budget of 50,000, and each request lends 4,000 and uses 1,500 in the end. 12 requests pass at first. After they have settled, 12 × 1,500 = 18,000 are used and 32,000 are free again. So a high limit for the answer blocks room that nobody uses, and teams should ask for no more than they need.</p><p>The tempting limit counts requests. One request can cost a hundred times as much as another one, so it protects neither the money nor the machines. There is one more line in this design. Before the first word I may change to another model if the first one fails. After the first word I may not, since the reader would see two different answers sewn together. Then I send an event that says the answer broke off. And if the reader leaves, the gateway must hang up on the model, or it goes on writing for nobody and we pay for it.</p>",
      points=["Reserve prompt + maximum answer in one atomic step", "Give back the rest exactly once, loans expire", "Limits in tokens, not in requests", "Change the model only before the first word", "Cancel the model when the reader leaves"],
      follow=["All GPU machines show 100 percent. Do you need more of them?", "A cache for similar questions saves a lot of money. When is it dangerous?"],
      kind='Design'),

    # ================================================================ Low level design
    # sd-lld
    Q('lld-parking', L, 'm',
      "Low level design round: a parking lot. What do you write down before the first class, and how do you make sure that two cars never get the same spot?",
      "Sentences that are always true come before classes.",
      "First I ask what we need, for example three sizes of vehicles and a price by the hour. Then I write down what must always be true. No spot holds two cars. Each car inside has exactly one ticket. Free and used spots together are all spots. Then I name the doors, which are the public methods: enter and leave. Now I know which class I need, one that owns the board of free spots and the tickets and keeps those sentences true. A number plate does not need a class, because nothing about it changes. For two cars at once, looking for a free spot and taking it must happen under one lock that belongs to this board. The time comes in as a parameter, so that a test can park a car for 25 hours without waiting.",
      "<p>The rule for choosing is the smallest free spot that fits. If a motorbike takes the large spot, a van is sent away although a small spot is still free. The price is the part that will surely change, so it stands behind a small promise and is handed in.</p><p>The tempting start is to turn every noun into a class. After ten minutes there is a Driver who does nothing, and no line that protects a spot. The second trap is a map that is safe for threads. It protects each single call. Asking whether the spot is free and then taking it are two calls, and another thread can come in between. Hold the lock for these two steps only. If the ticket is printed inside the lock and that takes 20 ms, the last of 12 cars waits 240 ms.</p>",
      points=["Wishes, invariants, doors, then classes", "The smallest free spot that fits", "Look and take under one lock", "Time and price come from outside", "Nothing slow inside the lock"],
      follow=["The program is written in JavaScript with one thread. Can two requests still take the same spot?", "The lot gets three entrances and three servers. What changes?"],
      kind='Design'),
    # sd-lld
    Q('cents-out', L, 'e',
      "A function divides a bill among friends. What does it print, and why does it not simply divide?",
      "The parts must add up to the bill.",
      "It prints the shares 3334, 3333 and 3333 with the sum 10000, and then 251, 250, 250 and 250 with the sum 1001. The amounts are whole cents. The integer division gives everybody the same base, and the remainder says how many cents are left over. The first few people pay one cent more. So the parts always add up to the bill, and nobody pays more than one cent above anybody else.",
      "<p>If you divide 100.00 by three and round, everybody pays 33.33 and one cent is missing. Rounding up to 33.34 for all creates two cents that do not exist. In a system that handles money the sum is the rule that must always be true, and here it is true by construction and not by luck.</p><p>The tempting way is to calculate with decimal fractions and to round at the end. A number such as 0.1 cannot be stored exactly in the usual floating point form, so small errors collect, and one day a comparison with zero fails. Who pays the additional cent is a question for the product. If the same person always stands first in the list, he pays it every time, so a fair program changes the order.</p>",
      kind='Output', lang='py',
      code='''def split(cents, people):
    base, left = divmod(cents, people)
    return [base + 1 if i < left else base for i in range(people)]

for bill, people in [(10000, 3), (1001, 4)]:
    shares = split(bill, people)
    print(shares, sum(shares))''',
      acode='''[3334, 3333, 3333] 10000
[251, 250, 250, 250] 1001''',
      points=["Money is stored as whole cents", "Base plus remainder keeps the sum exact", "Equal up to one cent"],
      follow=["How would you divide by shares of 50, 30 and 20 percent?", "How many payments do 30 friends need at most to settle everything?"]),
    # sd-oop-patterns
    Q('wrapper-out', L, 'h',
      "Three wrappers are put around a service that fails twice before it works. The caller asks five times for the same thing. What does the program print, and which order would you choose?",
      "Follow one question from the outside to the inside.",
      "It prints 5 and 3 for the first order and 3 and 3 for the second. In the first order the log stands outside. It sees the five questions of the caller, and the cache answers four of them. In the second order the log stands inside of the retry, next to the service. It sees the two failures and the success, and nothing afterwards, because the cache answers. In both cases the service is called three times. So the order does not change the work here. It changes what the log can tell. If I want to know how the partner behaves, I choose the second one. If I want to know what our users ask for, the first one.",
      "<p>This is the decorator pattern. Each wrapper has the same shape as the thing inside, so they can be stacked in any order, and nobody has to open the service itself. The freedom is also the danger, because the wrong order compiles.</p><p>An order that is really wrong is a retry around the cache with the failure stored in the cache. Then all three tries get the same stored error. The tempting expectation is that a log shows everything. It shows what passes its place. Two retries around each other multiply: three tries outside and three inside are nine calls to a service that is already in trouble.</p>",
      kind='Output', lang='py',
      code='''def run(order):
    log, calls, stored = [], [], {}

    def service(q):
        calls.append(q)
        if len(calls) <= 2:
            raise ConnectionError
        return q.upper()

    def with_log(inner):
        def f(q):
            log.append(q)
            return inner(q)
        return f

    def with_cache(inner):
        def f(q):
            if q not in stored:
                stored[q] = inner(q)
            return stored[q]
        return f

    def with_retry(inner):
        def f(q):
            for _ in range(2):
                try:
                    return inner(q)
                except ConnectionError:
                    pass
            return inner(q)
        return f

    wrap = {"log": with_log, "cache": with_cache, "retry": with_retry}
    f = service
    for name in reversed(order):         # the first name is the outermost
        f = wrap[name](f)
    for _ in range(5):
        f("tea")
    return len(log), len(calls)

print(*run(["log", "cache", "retry"]))
print(*run(["cache", "retry", "log"]))''',
      acode='''5 3
3 3''',
      points=["Same shape outside and inside", "The first wrapper sees every question, the last one every real call", "Nested retries multiply"],
      follow=["Where would you put a circuit breaker in this stack?", "When is a wrapper better than a subclass?"]),
    # sd-lld, sd-staff
    Q('lld-new-wish', L, 'x',
      "Your parking lot works. Ten minutes before the end the interviewer says: now people want to reserve a spot for tomorrow. What do you say first, and what do you change?",
      "Which of your true sentences is no longer true.",
      "I say first that this wish changes what free means. Until now a spot was free or not free. Now it can be free today and taken tomorrow from nine to eleven, so free is a question about a span of time. That touches the heart of the design and not its edge. The invariant changes from no spot holds two cars to no two bookings of a spot overlap in time. The board of free spots gets a method that asks for a span, and enter must look whether a reservation begins soon. Tickets and prices stay as they are. Then I show the one method that changes most and say what I leave open, for example what happens when a car stays longer than planned.",
      "<p>In a database the same rule is an exclusion constraint on the spot and the time range. Two people who reserve overlapping hours at the same moment then cannot both succeed. A check with FOR UPDATE does not help, since it finds no row that it could lock.</p><p>The tempting answer is a field reserved with yes or no. It cannot say when, so the spot stands empty all day, or you add a second field, and then a third. The other extreme is to say that the whole program has to be written anew. Good interviewers watch how you find the place where the wish lands. If you can point at one sentence and one class, the first part of your work was good. Saying aloud that a wish is expensive is a strength and not a confession.</p>",
      points=["Say where the wish lands before you write code", "Free becomes a question about time", "New invariant: bookings of a spot do not overlap", "Name what you leave open"],
      follow=["What happens when a car is still there and the reserved one arrives?", "Which wish would have been cheap in your design, and why?"],
      kind='Design'),

    # ================================================================ Rounds and staff level
    # sd-staff, sd-interview-method
    Q('staff-answer', S, 'h',
      "You are asked in a staff level round to design a central notification service for the company. How does a staff answer begin, and how does it differ from a good senior answer?",
      "Is it the right problem, and who has to change.",
      "I spend the first minute or two on the problem itself. I ask what hurts today: do customers complain about too many messages, about missing ones, or do ten teams each pay for the same work. I ask how it was measured, because a central service is the cure for only some of these. Then I repeat the task with a number, for example that customers get at most three messages a day and that a payment message arrives within ten seconds. After that I do what a senior engineer does and draw a sound design with queues, one gate for each person, limits and keys against doubles. Then I add the path. Which team moves first, how both ways live side by side, who runs it, and what we switch off at the end.",
      "<p>The senior answer solves the given task well and finds its own weak points. The staff answer has all of that below it and adds what lies around it: whether it is the right task, what it costs over years, and how thirty teams get there. In the migration I take the team with the hardest case first and help it. If the new service cannot carry that one, I want to know in the first month.</p><p>The tempting answer is a larger drawing with more names of products. Boxes show knowledge at best. The other extreme is to talk only about people and process. Without a sound technical half that is only talk, and an interviewer will ask for the drawing. Keep an eye on the clock, since questions about the problem are worth minutes and not half of the round.</p>",
      points=["Ask whether it is the right problem, with a number", "Then a sound design, as before", "Then the path across the teams, and what is switched off", "Hardest case first"],
      follow=["Two teams disagree about the design for six weeks. Both designs work. What do you do?", "What would make you say no to this service?"],
      kind='Design'),
    # sd-staff
    Q('build-or-buy', S, 'm',
      "Your team says: we can build this tool in five months with two people, so we do not need the one that costs 7,000 euros a month. How do you check the sentence?",
      "The care begins when the building ends.",
      "The sentence compares only the first months. I calculate over years. If an engineer costs 9,000 euros a month in this example, two people for five months are 90,000 euros. After that somebody has to look after the tool, say a third of a person, which is 3,000 a month. In two years that makes 90,000 + 19 × 3,000 = 147,000 euros. Renting for two years costs 24 × 7,000 = 168,000 euros. So building looks a little cheaper, and the difference is smaller than the error of my estimate. Now the other questions decide. Is this tool something our customers come to us for, what else would the two people have built in five months, and how hard is it to leave the vendor.",
      "<p>I would also name the number that turns the answer round. If the care needs half a person and not a third, building costs 90,000 + 19 × 4,500 = 175,500 euros and is no longer cheaper. Such a sentence is more useful than a result with two decimals.</p><p>The tempting mistake is to forget the care completely, because the first version may really take five months. The opposite mistake is to rent everything. What makes the product special should be in our own hands. If it can be taken back easily, I decide quickly. If it cannot, for example because all customer data would lie with the vendor, I take more time and write down the reasons and the bad consequences too, so that a later team understands why.</p>",
      points=["Compare years, not the first version", "Build: 147,000 against rent: 168,000 in two years", "Name the number that turns the answer round", "Build what customers come for"],
      follow=["What belongs into the record of this decision?", "After three years nobody knows the tool any more. How do you prevent that?"],
      kind='Scenario'),
    # sd-staff
    Q('last-teams', S, 'h',
      "You lead a migration from an old system to a new one. After a year ten of twelve teams have moved, and your boss celebrates. What do you say, and what would you have planned from the beginning?",
      "When does the old system stop costing money.",
      "I say that we have saved almost nothing yet. The old system still runs, is patched and needs people on call, for two teams just as for twelve. The gain comes on the day on which it is switched off. So I now help the last two myself, because they are usually last for a good reason. From the beginning I would have planned three things. The hardest case moves first, so that we learn early whether the new system can carry it. Then we write a tool, because twelve teams should not all do the same work by hand. And the door of the old system is closed for new users, with a date on which it ends.",
      "<p>The closed door is worth a calculation. Forty teams use the old system, six leave each quarter, and two new ones start on it. The number falls by four, so it takes 10 quarters. With the door closed it falls by six and takes 7. The tool has a similar effect. If 30 teams need three weeks each, that is 90 weeks. A tool that takes 20 weeks and brings 27 of them down to half a week makes it 42.5.</p><p>The tempting measure of progress is the share of teams that have moved, because it grows so nicely. Show the date of the switching off beside it. The other tempting plan is to begin with the smallest team, for a quick success. It proves nothing about the hard cases, and those then appear when the money and the patience are used up.</p>",
      points=["The gain comes with switching off", "Hardest case first, then a tool, then a closed door", "Open door: 10 quarters, closed door: 7", "Help the last ones yourself"],
      follow=["One of the last two teams refuses to move. What do you do?", "Your tool is two weeks late. How do you find out whether the end date moves too?"],
      kind='Scenario'),
    # sd-mock
    Q('import-round', S, 'h',
      "Practical round: a partner offers orders in pages. The service sometimes answers 429 or 500, and an order can appear on two pages. Write an import that gets every order once and never reports a partial result as success.",
      "An error is not an empty page.",
      "I read the task to the end first, because the trouble stands on the second page: limits, errors and repetitions. My loop follows the cursor until there is none. For each page I look at the status. With 429 or a 5xx I wait and ask for the same page again, with a limited number of tries. When the tries are used up, I raise an error and do not return what I have so far, since a half import that looks complete is the worst result. Any other status is an error at once. The orders go into a dictionary by their id, so a repetition changes nothing. At the end I compare the count with the number that the partner names.",
      "<p>The test server answers the second page with 429 once and the third with 500 once, and order 3 comes twice. The import needs five requests, gets five orders, and the pauses are handed in, so the test does not wait.</p><p>The tempting loop is: while the page has orders, go on. An error answer has no orders in it, so the loop ends quietly after the first bad answer, and the sum is too small. This is the first suspicion whenever an import ran without an error and something is missing. The next step in the round is the question of size. With 100,000 orders in pages of 50 and two requests per second, it takes 2,000 ÷ 2 = 1,000 seconds, and if one in ten requests must be repeated, about 1,100. So the import should remember its cursor to go on after a crash.</p>",
      kind='Coding', lang='py',
      acode='''import time

def import_orders(get, tries=4, sleep=time.sleep):
    orders, cursor = {}, None
    while True:
        for attempt in range(tries):
            status, body = get(cursor)
            if status == 200:
                break
            if status != 429 and status < 500:
                raise RuntimeError(f"page {cursor}: status {status}")
            sleep(2 ** attempt)                  # add a random part in production
        else:
            raise RuntimeError(f"page {cursor}: gave up after {tries} tries")
        for order in body["orders"]:
            orders[order["id"]] = order          # a repetition changes nothing
        cursor = body["next"]
        if cursor is None:
            break
    if len(orders) != body["total"]:
        raise RuntimeError(f"got {len(orders)} of {body['total']}")
    return orders

pages = {None: ([1, 2, 3], "p2"), "p2": ([3, 4], "p3"), "p3": ([5], None)}
bad, asked, pauses = {"p2": 429, "p3": 500}, [], []

def partner(cursor):
    asked.append(cursor)
    if cursor in bad:
        return bad.pop(cursor), {}
    ids, following = pages[cursor]
    return 200, {"orders": [{"id": i} for i in ids], "next": following, "total": 5}

result = import_orders(partner, sleep=pauses.append)
print(sorted(result), len(asked), pauses)        # [1, 2, 3, 4, 5] 5 [1, 1]''',
      points=["Look at every status", "Limited tries, then a loud error", "Store by id, so repetitions do no harm", "Compare the count at the end", "Never return a partial result as a success"],
      follow=["The partner sends Retry-After. Where do you use it?", "New orders arrive while you import. What can go wrong with the pages?"]),
]
