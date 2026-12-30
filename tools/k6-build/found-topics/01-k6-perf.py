# Foundations 1.1: what performance testing is and why it matters. Facts checked against ABC News on the HealthCare.gov
# launch memo (6 enrollments on 1 October 2013), Ticketmaster's own statement on the Taylor Swift Eras Tour onsale
# (November 2022: 14 million users and bots, 3.5 billion system requests, four times the previous peak), TechCrunch and
# the ICC on the 2023 Cricket World Cup final (19 November 2023, 59 million peak concurrent viewers on Disney+ Hotstar),
# and the Grafana k6 documentation (grafana/k6-docs, docs/sources/k6/next, December 2026).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, see

K = Kit()

K.lesson('what', 'What performance testing is', f'''
<h3>The wedding hall</h3>
<p>A family rents a hall for a wedding. Two weeks before the day, the uncle goes there to look at everything. He opens the door, it works. He switches on the light, it works. He turns on the tap in the kitchen, water comes out. He takes one chair, sits down on it, and it holds. He goes home happy and says, &ldquo;Everything is fine.&rdquo;</p>
<p>On the wedding day 600 guests come. At one o&rsquo;clock all of them want to eat at the same time. There is one door to the dining room, and the queue reaches out to the street. In the kitchen five taps are opened together, and from each comes only a thin stream. The two toilets have a queue of forty people. The fans, the lights and the music are all running, and at a quarter past one the fuse goes. It is dark.</p>
<p>Nothing in the hall was broken. The door, the tap, the light and the chair did exactly what they had done when the uncle was there. The uncle had not made a mistake with any single thing. He had only asked the wrong question. He asked, &ldquo;Does it work?&rdquo; He should have asked, &ldquo;Does it still work when 600 people use it at the same time?&rdquo;</p>
<h3>What this has to do with software</h3>
<p>A website is such a hall. The door is the server that receives the visitors. The kitchen is the program that does the work. The tap is the database from which everybody wants something. If you try out a shop on your laptop, you are the uncle. You are alone in the hall. You search for a shoe, you put it into the basket, you pay, and everything is quick and correct. This says a great deal about whether the shop works. It says nothing at all about what happens on the evening of a big sale.</p>
<p>Performance testing is the second question. We let many guests come before the real ones arrive. They are not real people, of course. A program plays them. It opens the page, waits a moment, searches, puts something into the basket, just as a person would do, and it does this 600 times at once. Meanwhile we look at the clock and write down how long everybody has to wait. And we go on adding guests until somewhere the first queue forms. Then we know where the narrow door is, and we still have two weeks to make it wider.</p>
{wwh('Performance testing checks how fast, how stable and how scalable a system is when many people use it at the same time.',
     'A system that works for one tester can still fall over for ten thousand customers. Slow pages lose sales, and a crash on a big day can make the news.',
     'A tool such as k6 plays the part of many users (virtual users), sends real requests, measures every response, and compares the numbers with goals you agreed in advance.')}
<h3>Three things that one wants to find out</h3>
<p>If you look closely, there are three separate questions in the wedding story, and they come up in every performance test in this subject.</p>
<p>The first is about speed. How long does a guest wait for the food? In software, how long does it take until the page is there?</p>
<p>The second is about the amount. How many guests can the kitchen feed per hour? In software, how many requests can the system finish in a second?</p>
<p>The third is about stability. What happens after four hours, when the bins are full and the cooks are tired? And what happens when it is simply too much? Does everything become a little slower, or does the fuse go, and nobody gets anything any more? In software, does the system slow down, does it send error messages, or does it fall over completely?</p>
<p>A good test answers all three. A website can be fast with ten visitors and collapse with a hundred. Another is a little slower from the beginning but remains calm with ten thousand. For a small club page the first is fine. For a shop before a festival you want the second.</p>
{scene('a new railway station', '<p>Before a new station opens, engineers do not wait for the first festival rush. They send test trains, count how many people the platforms hold, check that the ticket machines keep up, and time how long a queue takes to clear. Performance testing does the same for software: it rehearses the rush before it happens.</p>')}
<p>The railway station is the wedding hall in large. Notice one word in it, &ldquo;rehearses&rdquo;. A rehearsal is there so that mistakes can happen. If the test train gets stuck, everybody is glad, because it happened in March and not on the day of the festival. It is the same with a load test. If the system breaks during the test, the test was a success. You have found something that would have cost you a lot of money later.</p>
{note('Functional testing asks: does it work? Performance testing asks: does it still work, and how fast, when many people use it at once?', 'tip')}
<h3>Where the line between the two kinds of testing lies</h3>
<p>People like to argue about this, and a small example settles it. You press &ldquo;Pay&rdquo; and the shop charges the wrong amount. This is a functional mistake. It happens with one visitor just as with a thousand. You press &ldquo;Pay&rdquo;, the amount is right, but it takes 40 seconds, and only when many people are paying at once. This is a performance problem. You will never find it alone, no matter how carefully you look.</p>
<p>And there is a third kind that lies exactly in between. Two people buy the last pair of shoes in the same second, and both get a confirmation. With one visitor this can never happen. It is a wrong result, and it only appears under load. This is why, in a load test, one does not only measure the time. One also checks whether the answers are right. You will see this in the very first script, where every answer is checked.</p>
''', kw=['performance testing', 'load testing', 'what is performance testing', 'virtual users', 'non functional testing'])

K.lesson('why', 'Why speed and stability matter', f'''
<h3>Three days on which the hall was full</h3>
<p>You could think that this is a matter for engineers. In truth it has cost governments their reputation and companies millions. Let us look at three days on which very many guests came at once.</p>
<p>The first is 1 October 2013. The United States opened a website by the name of HealthCare.gov. Millions of people were supposed to be able to buy health insurance there. It had been in the news for months, so everybody knew the date. A memo that was published later showed how many people managed it on the first day: six. Not six thousand. Six. The others looked at a page that was loading, or at an error message. The site had been tested in parts. The whole journey, from the first page to the finished contract, with as many people as were to be expected, had not been rehearsed sufficiently.</p>
<p>The second is November 2022. Ticketmaster was selling tickets in advance for a tour by Taylor Swift. The company had expected a great rush. According to its own statement, 14 million users and automatic programs came, and they made 3.5 billion requests. This was four times as many as at its previous peak. The sale broke down for many fans. There is a lesson in this that is easily missed: not only people come. Where there is something rare to buy, programs come too, and they do not get tired and press the button a hundred times per second. Whoever only plans with people plans too small.</p>
<p>The third is a good day. On 19 November 2023 India played against Australia in the final of the Cricket World Cup. The service Disney+ Hotstar reported 59 million people who were watching at the same moment. Imagine this number. It is as if the entire population of Italy were watching the same stream. And it held. Of course nobody tried this out for the first time on that evening. Such teams rehearse for months, with artificial viewers, and switch off parts on purpose in order to see what happens.</p>
{table(['When', 'What happened', 'The performance lesson'], [
    ['Oct 2013', 'HealthCare.gov: 6 enrolments on day one', 'Test the whole journey at launch scale before launch day'],
    ['Nov 2022', 'Ticketmaster Eras Tour presale: 3.5 billion requests, sale disrupted', 'Plan for the real peak plus bots, not the average day'],
    ['Nov 2023', 'Disney+ Hotstar: 59 million viewers at once, stream held', 'Huge events can succeed when load is rehearsed in advance']])}
<h3>The small days cost money as well</h3>
<p>You do not have to be in the news in order to lose something. Think of yourself. You are standing at the bus stop and want to order something quickly. The page loads. After two seconds you look at the bus. After five seconds you close it and open another app. You do not write a complaint. The shop never learns about you. It only sees that fewer people buy in the evening than one would expect, and wonders why.</p>
<p>Let us put this into numbers. A shop has 50,000 visitors a day, 2 out of 100 buy, for 30 dollars on average. That is 1,000 purchases and 30,000 dollars. Now the page becomes slower in the evening, and because of this only 1.8 out of 100 buy. This sounds like nothing. It is 900 purchases, so 3,000 dollars less, every day. In a year it is more than a million, and nobody has ever seen an error message.</p>
<h3>Why it becomes slow so suddenly</h3>
<p>Now comes the strangest thing about this subject, and it is worth taking time over it. You would think that twice as many visitors means twice as slow. This is not so. For a long time nothing happens at all. Then, within a short stretch, everything becomes terrible.</p>
<p>You know this from the supermarket. There is one cash desk, and the cashier needs one minute for each customer. If one customer comes every two minutes, there is never a queue. If one comes every 65 seconds, it is still all right most of the time. Sometimes two come at once, then one waits a little. But if one comes every 58 seconds, slightly quicker than the cashier can work, then the queue becomes longer with every customer. After an hour it is as far as the milk. The cashier is not slower than before. Each customer still takes exactly one minute. Everybody is only waiting for those in front.</p>
{viz('k6queue')}
<p>The animation shows this in the kitchen of Bytes Cafe, the practice app of this subject. There are 6 cooks, and each order takes 60 milliseconds. How many orders can they manage in one second? One cook does 1,000 ÷ 60 = 16.7. Six cooks do 6 × 16.7 = 100. Remember this number, for it is the width of the door.</p>
<p>Now 90 orders arrive per second. The kitchen is 90 per cent busy. Go through it step by step: each second all the orders are cooked, and nobody is left over. And yet the average wait in line is about 90 milliseconds, longer than the cooking itself. Why is anybody waiting if there is enough room? Because orders do not arrive evenly like a clock. Sometimes ten come in one moment and then none for a while. The fuller the kitchen, the longer it takes until such a small rush has been worked off.</p>
<p>Now take the second suggestion and set 110 orders. Only 20 more than before. Now 10 orders are left over each second. After one second there are 10 in the queue, after eight seconds 80. And the queue never becomes shorter again, no matter how long you wait. This is the moment in which the lights go out in the wedding hall.</p>
<p>Then try something yourself. Leave the 110 and add a seventh cook. Now the kitchen can do 116.7, and everything is calm again. So one more cook made the difference between a disaster and a normal evening. Finding out how many cooks you need before the guests come is precisely what a load test is for.</p>
''', kw=['why performance testing', 'HealthCare.gov', 'Ticketmaster Eras Tour', 'Hotstar World Cup', 'outage', 'cost of slowness'])

K.lesson('words', 'The words every performance tester uses', f'''
<h3>Five words for one restaurant</h3>
<p>Every trade has its words. A carpenter says dowel, a sailor says port. In performance testing there are five that come up in every sentence. Let us learn them in a restaurant, since you have known all five things for a long time and only need the names.</p>
<p>You sit down and order a soup. Six minutes later it is standing in front of you. This is the response time, also called latency. It begins when you ask and ends when you have everything. If the waiter brings the spoon after four minutes and the soup after six, it is six. Software people measure in milliseconds, thousandths of a second. 200 milliseconds is about as long as the blink of an eye. At one second you notice that you are waiting. At ten you do something else.</p>
<p>At the end of the evening the owner counts. 180 guests got their food in three hours, so 60 per hour. This is the throughput. It says nothing about how long an individual waited. It says how much the entire place has managed. In software it is requests per second.</p>
<p>At half past eight the owner looks into the room, and at this moment 45 people are sitting there. This is the concurrency, how many are there at the same time. Please do not confuse this with the throughput. In a fast food place 60 guests per hour may come, and at any moment only 5 are sitting there, since each one leaves after five minutes. In a fine restaurant 60 come per hour too, and 120 are sitting there, because everybody stays for two hours. The same throughput, and a completely different picture.</p>
<p>Of 180 dishes, 3 were wrong or never came. This is the error rate, 1.7 per cent. And the cook at the stove was busy for 50 of 60 minutes. This is the utilisation, 83 per cent. If it is at 100, then he is the narrow door, and every further order only makes the queue longer.</p>
{table(['Word', 'Plain meaning', 'Typical unit', 'k6 metric'], [
    ['Response time (latency)', 'How long one request takes', 'milliseconds', 'http_req_duration'],
    ['Throughput', 'How much work finishes per second', 'requests per second', 'http_reqs (rate)'],
    ['Concurrency', 'Users active at the same moment', 'virtual users', 'vus'],
    ['Error rate', 'Share of requests that failed', 'percent', 'http_req_failed'],
    ['Utilisation', 'How busy a resource is', 'percent', 'measured on the server, not by k6']])}
<p>Look at the last column. These are the names under which you will find the same things in k6. And the last line is important. How busy the server is, k6 cannot know. It is standing outside, like a guest. It sees how long the soup takes, and it does not see that the cook is sweating. For that you have to look into the kitchen, with a different tool. This is a subject of its own later on.</p>
<h3>Calculating with two of them</h3>
<p>Two of the five are pure arithmetic, and you should be able to do them in your head.</p>
{fx('Throughput', eq('throughput = completed requests ÷ seconds'), 'If 6,000 requests finish in 60 seconds, the throughput is 100 requests per second.', key=True)}
<p>Example: a test runs for one minute, and 6,000 requests are finished. 6,000 ÷ 60 = 100 per second. If it runs for five minutes and 12,000 requests are finished, it is 12,000 ÷ 300 = 40 per second. Note the word &ldquo;finished&rdquo;. If you send 6,000 and only 4,500 come back, then the throughput is 75 and not 100.</p>
{fx('Error rate', eq('error rate = failed requests ÷ all requests × 100'), '12 failures in 4,000 requests is 0.3 percent.')}
<p>12 out of 4,000 is 0.3 per cent. Is this a lot or a little? It depends on what failed. If 12 pictures did not load, nobody cares. If it was 12 payments, there are 12 angry people who do not know whether their money is gone. So never only report the percentage. Say with it which requests they were.</p>
<h3>Why one word alone always deceives</h3>
<p>Imagine that somebody proudly says, &ldquo;Our system answers in 50 milliseconds!&rdquo; The first question back must be, &ldquo;With how many users?&rdquo; With one it is no achievement. Somebody else says, &ldquo;We manage 5,000 requests per second!&rdquo; The question back is, &ldquo;And how long does each wait, and how many fail?&rdquo; A kitchen can also send out 5,000 plates by leaving out the food.</p>
<p>So the numbers only make sense together, in one sentence: &ldquo;With 300 users at the same time we finish 120 requests per second, 95 out of 100 of them within 400 milliseconds, and 0.1 per cent fail.&rdquo; Read this sentence twice. It contains four of the five words. If you can say a sentence like this about your own system, you know more about it than most teams do. By the end of this section you will be able to.</p>
''', kw=['latency', 'response time', 'throughput', 'concurrency', 'error rate', 'utilisation', 'requests per second'])

K.lesson('first', 'A first look at k6', f'''
<h3>The school class that tests the shop</h3>
<p>A teacher has made a small online shop for the school festival. She wants to know whether it holds. So she takes five children to the computer room, gives everybody the same slip of paper and a stopwatch. On the slip it says: &ldquo;Open the menu. Check that it really is the menu. Wait for half a second, as if you were reading. Then begin again from the start. Stop when I clap my hands.&rdquo; After three seconds she claps. Then she collects the slips and calculates: how often was the menu opened, how long did it take, did anything go wrong?</p>
<p>k6 is this teacher together with her children. The slip of paper is a small program that you write. The children are called virtual users, VUs for short. k6 reads the slip, gives it to as many children as you want, claps at the end and does all the arithmetic.</p>
<p>The tool is free, its source code is open, and it comes from the company Grafana Labs. You write the slip in JavaScript, a language that many people know from websites. k6 itself is written in Go, a language in which one can let very many things run side by side without needing much memory. So on a normal laptop there is room for hundreds of children.</p>
{k6('first-look', 'Five users read the menu for three seconds', """
import http from 'k6/http';                                         ## the module that sends HTTP requests
import { check, sleep } from 'k6';                                  ## check tests a response, sleep pauses like a real person

export const options = { vus: 5, duration: '3s' };                  ## 5 virtual users, for 3 seconds

export default function () {                                        ## every VU runs this function again and again
  const res = http.get('http://localhost:3333/api/menu');           ## ask Bytes Cafe for its menu
  check(res, { 'menu loaded': (r) => r.status === 200 });           ## did the server answer 200 OK
  sleep(0.5);                                                       ## think for half a second, then loop
}
""", expect='menu loaded')}
<h3>Reading the slip of paper</h3>
<p>Press &ldquo;Explain line by line&rdquo; and go through it, and compare it with the story. The first two lines fetch the tools: http can open pages, check can check, sleep can wait. The line with options is what the teacher says before the start: 5 children, 3 seconds. Everything between the braces after &ldquo;default function&rdquo; is the slip itself.</p>
<p>On the slip are three lines. Open the menu at the address of Bytes Cafe. Check whether the answer has the number 200, for in the language of the web 200 means &ldquo;all is well&rdquo;. And wait for half a second. When a child has reached the bottom, it begins again at the top by itself. You do not have to write a loop.</p>
<p>Why the waiting? Because real people do that. Nobody opens a menu and opens it again a thousandth of a second later. Without the pause five children would make as many requests as several hundred people. This is one of the most frequent mistakes of beginners, and it has a lesson of its own later on.</p>
<h3>Reading the result</h3>
<p>Below the program is a real result. At first it looks like a wall of numbers. But you know the words now, so let us look for them.</p>
<p>At the very top are the checks: 30 out of 30 successful. So the menu really came every time. Then http_req_duration, that is the response time: on average 9.13 milliseconds, the slowest 10.3. Then http_req_failed, the error rate: 0 per cent. Then http_reqs, the number of requests: 30, that is 9.79 per second. This is the throughput.</p>
<p>Now check whether this fits together. Each child needs about 510 milliseconds for one round: 9 for the request and 500 for the pause. In 3 seconds it manages 3,000 ÷ 510 = 5.9, so 6 rounds, because the last one that was begun is still finished. 5 children times 6 rounds are 30. Exactly this is what it says. Get used to calculating roughly like this after every test. If the number is completely different from what you expect, then either the test is wrong or your idea of it, and both are worth knowing.</p>
{note('Read the summary from the top: checks first, then http_req_duration with avg, med and p(95), then how many requests and iterations ran. Each chapter teaches one part of it.', 'tip')}
<p>Do not worry about the other lines yet. avg, med and p(95) have a whole chapter to themselves. The only thing that matters now is that you have seen once how a slip of paper with ten lines becomes an answer with numbers.</p>
''', kw=['k6', 'Grafana k6', 'first script', 'virtual user', 'end of test summary', 'Bytes Cafe'])

K.lesson('when', 'When to test performance', f'''
<h3>The dentist</h3>
<p>There are people who go to the dentist only when it hurts. By then the tooth has a deep hole, it costs a lot of money, and it is not pleasant. Others brush their teeth every day, go for a check-up twice a year, and have a small spot filled in before it hurts.</p>
<p>With performance the first way was normal for a long time. A team built for a year. In the last two weeks before the launch a specialist came, let many artificial users loose on the system and wrote a thick report: &ldquo;It holds 200 users. You need 5,000.&rdquo; Now what? The mistake was in a decision from the second month. To change it would mean rebuilding half of it. So the launch was postponed, or people crossed their fingers.</p>
<p>The modern way is brushing your teeth. A small test runs with every change, takes one minute and only asks, &ldquo;Has it become noticeably slower since yesterday?&rdquo; If the answer is yes, only ten lines were changed since yesterday, and it takes ten minutes to find the cause. After a year nobody would find it any more.</p>
<h3>Moving to the left and to the right</h3>
<p>If you draw a project as a line, on the left the first idea and on the right the finished product, then the old test stood far to the right. This is why people say that testing &ldquo;shifts left&rdquo; when it is done earlier.</p>
<p>But one also goes on testing after the launch. Real visitors use other telephones, slower networks and do things that nobody had thought of. So one measures with them how long it really takes. And small programs visit the site every minute like a night watchman and raise the alarm if it is slow. This is called shifting right. You need both. The left side prevents mistakes, and the right side finds those that slipped through.</p>
{steps('Where performance testing fits in a project', [
    'Agree performance goals with the business, for example 95 percent of searches under 500 ms.',
    'Write a small k6 smoke test with the first working API and run it in CI on every change.',
    'Add an average load test and run it every night against a test environment that looks like production.',
    'Before a big event, run stress, spike and soak tests and fix what breaks.',
    'In production, watch the same metrics on dashboards and keep improving.'])}
<h3>The six steps in one example</h3>
<p>Let us go through these steps with a small company that delivers vegetables to people&rsquo;s homes.</p>
<p>Step one, goals. They sit down together and agree: 95 out of 100 searches should be answered in under half a second. Not &ldquo;it should be fast&rdquo;. A number that one can check. Step two: when the first part of the program is working, the search, somebody writes a small test with 5 virtual users. It runs with each change. In the fourth week it goes red. Somebody had added pictures and loaded them all in full size. Found after ten minutes.</p>
<p>Step three: every night a larger test runs with 300 users, as many as they expect on a normal evening. In the morning the numbers are there with the coffee. Step four: before the festival, when four times as many orders come in, they increase it on purpose until it breaks. It breaks at 900. They need 1,200. The reason is a missing index in the database, and it is repaired in a day. They test again, and now it holds 2,000. Step five: on the evening of the festival they watch the same numbers live. Nothing happens, and that is exactly how it should be.</p>
{versus('Old way and modern way', ['Question', 'Old way', 'Modern way'], [
    ['When', 'Once, just before launch', 'Small tests every day, big tests before events'],
    ['Who', 'A separate performance team', 'Developers, testers and SRE together'],
    ['Tooling', 'Heavy GUI tools', 'Tests as code in Git, run in CI'],
    ['Result', 'A report nobody reads', 'Pass or fail rules (thresholds) that stop a bad release']],
    'Performance is a habit, not a single event.')}
<h3>Who does it</h3>
<p>In the old way there was a separate department for it. In the modern way everybody does a part. Developers write the small test for their own part, since they know it best. Testers build the larger scenarios. The people who look after the servers watch what happens inside. k6 fits this well because the test is a text file. It lies next to the program, it is read by others in the same way, and one can see who changed what and when.</p>
<p>If you are the only person in a small team, do not be frightened. You do not need all six steps. Begin with a single small test for the most important page and let it run before each release. This is one evening of work, and it is already more than most small teams have.</p>
''', kw=['shift left', 'when to performance test', 'continuous performance testing', 'CI', 'performance goals', 'SLO'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Many people at once can make an app slow or crash. We test that on purpose before it happens.</p>',
    '<p>Run k6 scripts, read response times, throughput and errors, and know the six test types.</p>',
    '<p>Model workloads with Little’s law, design scenarios and thresholds, run tests in CI and find bottlenecks with Grafana.</p>',
    '<p>Plan capacity for big events, run distributed tests at millions of requests per minute and build a performance culture.</p>')}
{grow('Know why performance matters.', 'Test one system well.', 'Lead performance for a company.')}
{deep('performance testing and performance engineering', '<p>Performance testing measures. Performance engineering also fixes and designs: choosing caches, database indexes, connection pools, autoscaling and timeouts so the system is fast by design. Good testers grow into performance engineers by asking why a number is slow, not only what the number is.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We have fast servers, so we do not need to test.&rdquo; Think of the wedding hall. A larger hall does not help if the kitchen has only one tap. In most cases the narrow place is not the power of the machine. It is one slow question to the database, one lock that everybody waits for, one setting that allows only ten connections. If you buy a computer twice as fast, the queue in front of this one place remains exactly as long. One only finds it by letting the guests come.</p>
<p>And a second one: &ldquo;We only have a few users, so it does not concern us.&rdquo; Perhaps. But few users can come at the same moment. A school with 400 pupils publishes the exam results at 10 o&rsquo;clock. At 10:00 and 5 seconds all 400 are there. For five minutes this small school has more load than a medium-sized shop. The question is never only how many there are but how many there are at once.</p>
''', kw=['performance engineer', 'beginner to expert', 'performance engineering', 'capacity planning'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look for a place in your own surroundings where there is a queue at certain times: a bakery on Sunday morning, a cash machine at the end of the month, a lift at nine o&rsquo;clock. Watch for ten minutes and write down the five words with real numbers. How long did one person wait? How many were served per minute? How many were standing there at the same time? Did anybody leave without getting anything? How busy was the person or the machine that does the work?</p>
<p>Then set the animation in this chapter to your bakery: the number of people serving, the time per customer, the customers arriving. The numbers in the animation are in milliseconds and seconds, so treat one second as one hour if you like. See whether the queue behaves in the way that you saw it. If it does, you have carried out your first performance analysis, without a computer and without a line of code.</p>
{recap([
    '<b>Performance testing</b> checks speed, stability and scalability when many people use a system at once.',
    '<b>Real events</b>: HealthCare.gov 2013 (6 enrolments on day one), Ticketmaster 2022 (3.5 billion requests), Hotstar 2023 (59 million viewers held).',
    '<b>Five words</b>: response time, throughput, concurrency, error rate, utilisation.',
    '<b>k6</b> is open source, scripts are JavaScript, the engine is Go, and a VU runs the default function in a loop.',
    '<b>Shift left</b>: small tests on every change, bigger tests before big events.'],
    'Foundations 1.2: the six test types and when to use each one.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Performance testing mainly checks', ['Whether buttons have the right colour', 'How fast and stable a system is under many users', 'Spelling on the page', 'Whether the code is pretty'], 1, 'Many users at once.', 'Functional testing checks the rest.')
K.quiz('e', 'In k6, a virtual user (VU) is', ['A real person paid to click', 'A simulated user that runs your script in a loop', 'A server', 'A database row'], 1, 'Pretend user.', 'Each VU runs the default function again and again.')
K.quiz('e', 'Throughput means', ['How long one request takes', 'How much work finishes per second', 'How many testers there are', 'The size of the page'], 1, 'Per second.', 'For example 100 requests per second.')
K.quiz('m', 'Which k6 metric holds the response time of each request?', ['http_reqs', 'http_req_duration', 'vus', 'iterations'], 1, 'Duration.', 'http_reqs counts requests, it does not time them.')
K.quiz('m', 'How many people enrolled on HealthCare.gov on its first day in October 2013?', ['6', '6,000', '60,000', '6 million'], 0, 'A very small number.', 'A government memo showed only 6.')
K.quiz('m', 'Why add sleep() in a k6 script?', ['To make k6 faster', 'To act like a real person who pauses between actions', 'To save memory', 'It is required by JavaScript'], 1, 'Think time.', 'Without it each VU hammers the server non stop.')
K.quiz('m', 'What does shifting performance testing left mean?', ['Testing only in production', 'Running small performance tests early and often, for example in CI', 'Moving the tester’s desk', 'Testing on the left half of the screen'], 1, 'Earlier in the project.', 'Problems found early are cheaper to fix.')
K.quiz('h', 'Ticketmaster said its Eras Tour presale got how many system requests?', ['3.5 million', '35 million', '3.5 billion', '350 billion'], 2, 'Billions.', 'Four times its previous peak.')
K.quiz('h', 'k6 scripts are written in', ['Python', 'JavaScript (or TypeScript)', 'Go', 'XML'], 1, 'The engine is Go, the script is not.', 'k6 runs JavaScript inside its own runtime.')
K.quiz('h', 'Utilisation of a server is measured by', ['k6 http_reqs', 'Monitoring on the server, such as CPU percent', 'The number of VUs', 'The test name'], 1, 'k6 sees the outside.', 'Pair k6 results with server monitoring to find the cause.')
K.quiz('x', 'Interview: what is the difference between performance testing and performance engineering?', ['None', 'Testing measures behaviour under load. Engineering also designs and fixes the system so it is fast and scales.', 'Engineering is only about hardware', 'Testing is only manual'], 1, 'Measure or fix.', 'Senior roles are expected to do both.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6,000 requests finish in 60 seconds. What is the throughput in requests per second?', '100', 'Requests over seconds.', ['Completed requests: 6,000.', 'Time: 60 s.', eq('6000 ÷ 60 = 100 requests per second')], check=6000 / 60)
K.calc('e', '12 of 4,000 requests failed. What is the error rate in percent? Give 1 decimal.', '0.3', 'Failed over all, times 100.', ['12 ÷ 4000 = 0.003.', '× 100.', eq('0.3 percent')], check=0.3, tol=0.01)
K.calc('m', 'Five VUs each finish one iteration every 0.51 seconds. About how many iterations run in 3 seconds? Give a whole number.', '29', 'Iterations per VU, times VUs.', ['One VU: 3 ÷ 0.51 = 5.88 iterations.', 'Five VUs: 5 × 5.88 = 29.4.', eq('about 29 iterations (k6 counted 30 because each VU starts one at time 0)')], check=29, tol=1)
K.calc('m', 'A page takes 2.4 seconds. The team wants it under 0.8 seconds. By what percent must it get faster? Give a whole number.', '67', 'Saving over the old time.', ['Saving: 2.4 − 0.8 = 1.6 s.', '1.6 ÷ 2.4 = 0.667.', eq('67 percent faster')], check=67, tol=0.5)
K.calc('h', 'Ticketmaster said 3.5 billion requests were four times its previous peak. What was the previous peak in billions? Give 3 decimals.', '0.875', 'Divide by four.', ['3.5 ÷ 4.', '= 0.875.', eq('0.875 billion, or 875 million requests')], check=0.875)
K.calc('h', '59 million viewers watched at once. If each player asked the server for a new video piece every 4 seconds, how many requests per second is that in millions? Give 2 decimals.', '14.75', 'Viewers divided by seconds per request.', ['59,000,000 ÷ 4.', '= 14,750,000 per second.', eq('14.75 million requests per second')], check=14.75)

K.must('Performance testing', 'Checks speed, stability and scalability under many users, before real customers find the problems.')
K.must('Five words', 'Response time (latency), throughput, concurrency, error rate and utilisation.')
K.must('Real events', 'HealthCare.gov 2013 (6 enrolments on day one), Ticketmaster Eras Tour 2022 (3.5 billion requests), Hotstar World Cup final 2023 (59 million at once).')
K.must('k6', 'Open source tool from Grafana Labs. Scripts in JavaScript, engine in Go, each VU runs the default function in a loop.')
K.must('Shift left', 'Small tests on every change, nightly load tests, big tests before big events, and monitoring in production.')

T = K.topic(
    slug='k6-perf', topic='k6-perf', step=(1, 'Why performance matters', 'k6-f1', 'What performance testing is, the test types and the numbers that matter.', 'Beginner'),
    title='What performance testing is and why it matters', short='Why performance', badge='1.1', minutes=40,
    lead='What performance testing is, real events where speed made the news, the five words every tester uses, a first real k6 script, and where performance testing fits in a project.',
    desc='performance testing, load testing, latency, throughput, concurrency, error rate, HealthCare.gov, Ticketmaster, Hotstar, k6 first script, shift left',
    summary='What performance testing is, with real events, the key words and a first k6 script.',
    keywords=['performance testing', 'load testing', 'latency', 'throughput', 'k6'],
    recap='<p>Performance testing pretends to be many users at once and measures speed and stability before real customers arrive. k6 does it with JavaScript scripts run by a fast Go engine.</p>',
    added='2026-12-03')
