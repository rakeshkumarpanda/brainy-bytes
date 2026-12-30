# Interviews 8.16: mock interviews and the final exam. Checked against the interview preparation pages of Amazon for software
# development engineers II and III, Google re:Work, "A guide to structured interviewing for better hiring practices", and the
# report of North Carolina State University of July 2020 on the study of Behroozi, Shirolkar, Barik and Parnin (ESEC/FSE 2020).
# All conversations, the companies in them, the score card and the plans of minutes are invented for this course. No company
# publishes how it scores a design round, and nothing here claims so. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-mock')
K = Kit()

K.code('burst', r'''
# The last hour before the deadline, minute by minute. Uploads go to file storage, the check of each file waits in a line.
arrive = [1_000] * 50 + [4_444] * 9 + [20_004]          # 110,000 of 200,000 students come in the last hour
CHECKED = 100 * 60 // 2                                 # 100 workers, 2 seconds for each file

waiting, longest, minute = 0, 0, 0
while minute < len(arrive) or waiting:
    waiting += arrive[minute] if minute < len(arrive) else 0
    waiting -= min(waiting, CHECKED)
    longest = max(longest, waiting)
    minute += 1
    if minute in (50, 59, 60):
        print(f"minute {minute}: {waiting:6,} files wait for their check")
print("handed in:", f"{sum(arrive):,}", " busiest minute:", f"{max(arrive) / 60:.0f} a second")
print("the last check is done", minute - len(arrive), "minutes after the deadline")
print("workers needed to check everything at once:", -(-max(arrive) * 2 // 60))
''', long=True)
K.code('meter', r'''
# Usage of one customer in March, as it reaches the billing system. Each report has its own id.
# (id, day of use, calls, day of arrival). Day 32 is the 1st of April.
reports = [
    ("a1", 3, 4000, 3), ("a2", 9, 2500, 9), ("a2", 9, 2500, 9),      # a2 is sent twice after a timeout
    ("a3", 17, 6000, 17), ("a4", 30, 1500, 32),                      # a4 was stuck for two days
    ("a5", 31, 3000, 31), ("a6", 12, 800, 41), ("a5", 31, 3000, 33), # a6 comes from a server that was down
]
PRICE = 2                                                            # euros for 1,000 calls
true = 4000 + 2500 + 6000 + 1500 + 3000 + 800

def bill(reports, closes, by_id):
    seen, march, later = set(), 0, 0
    for id_, used, calls, came in reports:
        if by_id and id_ in seen:
            continue
        seen.add(id_)
        if came <= closes:
            march += calls
        else:
            later += calls
    return march, later

for name, closes, by_id in [("count each report", 31, False), ("count each id once", 31, True), ("and wait three days", 34, True)]:
    march, later = bill(reports, closes, by_id)
    print(f"{name:20s} March {march:6,} calls, {march * PRICE / 1000:5.2f} euros, after closing {later:5,}, together {march + later:6,}")
print(f"{'really used':20s}       {true:6,} calls, {true * PRICE / 1000:5.2f} euros")
''')
K.code('library', r'''
# The core of the library task: copies, loans and a fair line of waiting readers.
class Library:
    def __init__(self, copies, days=14, hold=3):
        self.free = dict(copies)                 # title -> copies on the shelf
        self.loans, self.lines, self.kept = {}, {}, {}
        self.days, self.hold = days, hold

    def borrow(self, who, title, today):
        self._expire(title, today)
        if (who, title) in self.loans or title not in self.free:
            return "no"
        if (title, who) in self.kept:            # a copy was laid aside for this reader
            del self.kept[title, who]
        elif self.free[title]:
            self.free[title] -= 1
        else:
            line = self.lines.setdefault(title, [])
            if who not in line:
                line.append(who)
            return f"place {line.index(who) + 1} in line"
        self.loans[who, title] = today + self.days
        return f"until day {today + self.days}"

    def give_back(self, who, title, today):
        if self.loans.pop((who, title), None) is None:
            return "no"
        self._pass_on(title, today)
        return "thanks"

    def _pass_on(self, title, today):            # the next in line, or the shelf
        if self.lines.get(title):
            self.kept[title, self.lines[title].pop(0)] = today + self.hold
        else:
            self.free[title] += 1

    def _expire(self, title, today):             # laid aside and not fetched in time
        for key in [k for k, last in self.kept.items() if k[0] == title and last < today]:
            del self.kept[key]
            self._pass_on(title, today)

    def copies(self, title):                     # always true: this number never changes
        return (self.free[title] + sum(t == title for _, t in self.loans) + sum(t == title for t, _ in self.kept))

lib = Library({"Momo": 1})
for act, who, day in [("borrow", "Ada", 1), ("borrow", "Ben", 2), ("borrow", "Cem", 3), ("give_back", "Ada", 9),
                      ("borrow", "Dia", 10), ("borrow", "Cem", 13), ("give_back", "Ben", 14), ("borrow", "Ben", 14)]:
    print(f"day {day:2d} {who} {act:9s} {getattr(lib, act)(who, 'Momo', day):16s} copies {lib.copies('Momo')}")
''')
K.code('bug', r'''
# The debug round. The report of single days does not fit the report of the month. The program is given, the fault is not.
import random

def day_report(sales, day):                       # sales are (minute since the start of the month, cents)
    start, end = day * 1440, (day + 1) * 1440
    return sum(cents for minute, cents in sales if start <= minute <= end)

def month_report(sales):
    return sum(cents for _, cents in sales)

def wrong(sales):                                 # the complaint, written as a question with yes or no
    return sum(day_report(sales, d) for d in range(30)) != month_report(sales)

random.seed(4)
sales = [(random.randrange(30 * 1440), random.randrange(100, 9000)) for _ in range(4000)]
print("month:", month_report(sales), " sum of days:", sum(day_report(sales, d) for d in range(30)))

small, looks = sales, 0                           # cut in half while one half still shows the fault
while len(small) > 1:
    half = len(small) // 2
    small = small[:half] if wrong(small[:half]) else small[half:]
    looks += 1
minute, cents = small[0]
print("after", looks, "cuts one sale is left:", small[0], " minute", minute, "=", minute // 1440, "x 1440 +", minute % 1440)
print("day", minute // 1440 - 1, "counts", day_report(small, minute // 1440 - 1), " day", minute // 1440, "counts", day_report(small, minute // 1440))
print("sales at midnight in all:", sum(m % 1440 == 0 for m, _ in sales))
''', long=True)

PARTNER = r'''
import json, os, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
ORDERS = [dict(id=i, version=1, cents=c) for i, c in enumerate([1200, 800, 2500, 400, 1900, 3000, 700], start=1)]
ORDERS.insert(5, dict(id=2, version=2, cents=950))       # order 2 was corrected and comes again
trouble = {2: 429, 4: 500}                               # the 2nd and the 4th request go wrong
count = 0

class Partner(BaseHTTPRequestHandler):
    def do_GET(self):
        global count
        count += 1
        status = trouble.get(count, 200)
        at = int(self.path.split("after=")[1])
        more = at + 3 < len(ORDERS)
        body = dict(orders=ORDERS[at:at + 3], next=at + 3 if more else None) if status == 200 else dict(error="try later")
        data = json.dumps(body).encode()
        self.send_response(status)
        if status == 429:
            self.send_header("Retry-After", "1")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *args): pass

def get(after):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/orders?after={after}", timeout=5) as r:
            return r.status, r.headers, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.headers, json.load(e)

def hasty():                                             # reads the first page, adds up, hopes
    status, headers, body = get(0)
    total = sum(o["cents"] for o in body["orders"])
    while body.get("next"):
        status, headers, body = get(body["next"])
        total += sum(o["cents"] for o in body.get("orders", []))
    return total

def careful(store):
    while store["after"] is not None:
        for attempt in range(5):
            status, headers, body = get(store["after"])
            if status == 200:
                break
            if status != 429 and status < 500:
                raise RuntimeError(f"our own mistake: {status}")
            wait = float(headers.get("Retry-After", 0.1 * 2 ** attempt))
            print(f"  {status}, waiting {wait} s")
            time.sleep(wait)
        else:
            raise RuntimeError("the partner is down, go on later from " + str(store["after"]))
        for o in body["orders"]:
            old = store["orders"].get(o["id"])
            if old is None or o["version"] > old["version"]:
                store["orders"][o["id"]] = o
        store["after"] = body["next"]                    # only now, after the page is stored
    return sum(o["cents"] for o in store["orders"].values())

server = HTTPServer(("127.0.0.1", PORT), Partner)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("hasty:  ", hasty(), "cents after", count, "requests")
count = 0
total = careful(store := {"after": 0, "orders": {}})
print("careful:", total, "cents after", count, "requests,", len(store["orders"]), "orders")
server.shutdown()
'''

CARD = '''Score card of this course        task: ____________________   level I aim at: __________   date: ________

                 0 not shown    1 after a hint    2 on my own    3 I led, and gave the reason first

Task      did I find out what is needed and what is not?                       [ ]
Numbers   did a number change a decision?                                      [ ]
Design    does one request run through it from the first box to the last?      [ ]
Depth     did I go down to the mechanism at the hardest place?                 [ ]
Speaking  could the other person follow, and did I use what he said?           [ ]

The minute in which my first full design stood on the paper: ______
The sentence I am proud of:   ______________________________________
The one thing for next time:  ______________________________________'''

WEEK = '''Four weeks, about five hours each

Monday      30 minutes   read one chapter summary, then draw its main picture from memory
Wednesday   75 minutes   a mock of 45 minutes, spoken aloud, then the score card and one corrected drawing
Friday      45 minutes   only the weakest row of the card: five small exercises for this one thing
Sunday      60 minutes   the same task as Wednesday once more, but at the next level

Week 1   products: links, feed, chat                week 3   practical round and low level design
Week 2   systems: crawler, analytics, storage       week 4   two full rounds a week with another person'''

LIBSHEET = '''Wishes        a reader borrows a title, gives it back, and waits in line if no copy is free
Not today     fines, several branches, reading rights
Always true   shelf + loans + laid aside = number of copies we own
              nobody has the same title twice
              the line is served in the order of asking
Doors         borrow(who, title, today)     until day ... / place ... in line / no
              give_back(who, title, today)  thanks / no
Heart         a copy that comes back goes to the first in line and not to the shelf'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('how', 'What a mock is for', f'''
<h3>The pilot and the burning engine</h3>
<p>A pilot sits in a simulator, and the left engine burns. He knows what to do. He has read it, he has passed a test about it, and he could write it down at home at his desk. But now a bell rings, a voice asks something on the radio, and his hand reaches for the wrong switch. After the fourth time the hand is right. Nobody has told him anything new. What he has practised is to use his knowledge while something else pulls at him.</p>
<p>A mock interview is this simulator. The bell is the clock, the voice is the interviewer, and the switches are the things that you have learned in the chapters before this one. The comparison has a gap. The simulator shows clearly whether the aeroplane has landed. After an interview, real or practised, nobody tells you exactly why it went as it did. So we need a score card of our own, and we need to be honest with it.</p>
<h3>Why reading solutions is not enough</h3>
<p>After fifteen chapters you will recognise every solution. Recognising feels like knowing, but it is a different thing. If I show you a design with a queue, you nod. If I give you an empty sheet and 45 minutes, you must first find out that a queue is needed. This second ability grows only by doing it, and it grows quickly. In our view the largest step usually lies between the first and the third mock, because the first one shows them that they talk for twelve minutes before drawing anything.</p>
<p>There is also the matter of being watched. Researchers around North Carolina State University have measured what it does.</p>
{story('Half the performance, with somebody watching', 'July 2020', '<p>48 students solved a programming task. One group did it as in a usual interview, at a whiteboard and explaining aloud while an interviewer watched. The other group worked alone in a room and could explain afterwards. The people who were watched performed about half as well, and the measurements showed more stress and a higher load on their thinking. The researchers conclude that such an interview partly measures fear of an audience, and not only ability.</p>', 'https://news.ncsu.edu/?p=509799')}
<p>One can complain about it, and with good reason. Until interviews change, you can also use it. Part of this fear becomes smaller when the situation is no longer new. So practise aloud, with a clock, and at least twice with a person who watches. And if a bad round lies behind you, remember that it has measured more than your knowledge.</p>
<h3>What companies say in public</h3>
<p>Very little, and it is worth knowing how little. Amazon has a <a href="https://amazon.jobs/content/en/how-we-hire/sde-iii-interview-prep" target="_blank" rel="noopener">public page of preparation</a> for software engineers of level III. It says that the main round consists of five interviews of 55 minutes, that you should expect at least one question on the design of software systems, and that code must be written correctly and not as pseudo code. Google has published a <a href="https://rework.withgoogle.com/intl/en/guides/a-guide-to-structured-interviewing-for-better-hiring-practices" target="_blank" rel="noopener">guide on interviewing</a> in general. It recommends asking all candidates the same questions, writing down grades with a clear description, and judging with the same measure. The guide does not show the grades for a design round. We found no company that publishes those.</p>
<p>So treat every table on the internet that claims to be the secret score sheet of a company as the opinion of its author. That includes ours, which we now introduce, with the difference that we say so.</p>
<h3>Our card, and how to use it by hand</h3>
{tmpl('a score card for a mock', CARD)}
<p>Five rows are enough. Each gets 0 to 3 points. Suppose that you have done a mock about a chat. You asked good questions, 2. You calculated the messages per second and never used the number again, 1. The design was complete, 2. In the deep dive the other person had to ask twice how the order of messages is kept, 1. You spoke clearly, 2. The sum is 8 of 15, and the sum is the least useful number on the sheet. Look at the lowest rows. For the next week practise only one of them, for example the rule that each number must end in a decision.</p>
<p>The line about the minute is there because time is the most frequent cause of a weak round. In our plan for 45 minutes, which you know from the chapter on the method, the drawing begins after about 16 minutes. If your first complete picture stands on the paper at minute 35, you do not have a knowledge problem.</p>
<h3>How to read the mocks in this chapter</h3>
<p>Now come six rounds: one design task for junior and mid level, one for senior, one for staff, then low level design, and the two practical rounds, in which you write a program against an API and look for a bug. Each design task is new, so you cannot know it from the cases. The conversation is shortened to the places that matter, with the minute in front. After each part we say how we would score it and why.</p>
<p>Use them like this. Read only the task and stop. Take a sheet, set the clock, do it yourself, speaking aloud. Then read the conversation. If you read first, you have had a nice hour and lost an exercise. We could print this in red, and most people would still read on. The ones who stop here gain the most from the whole chapter.</p>
{field('when you are the interviewer in a mock', [
    ['The candidate is silent', 'Wait ten seconds, then ask what he is thinking about right now. Do not give the answer'],
    ['He goes in a wrong direction', 'Let him go for two minutes. Then ask a question that shows the problem, for example what happens if this box dies'],
    ['He has finished after 25 minutes', 'Change one requirement and watch where he changes the drawing'],
    ['The round is over', 'First ask him what he would do differently. Then name one thing that was good and one thing for next time, no more']])}
<h3>The price and a wrong belief</h3>
<p>A good mock costs two hours, one for the round and one for the card and the repair. Three in a day are useless, because the third one is only tiring. And some people believe that they should begin with mocks when they know everything. It is the other way round. The mock tells you what to learn next, so do the first one early and badly.</p>
<p>Keep this picture in mind: the simulator is the place where the wrong switch costs nothing. Use it for the things that you are afraid of.</p>
{see('system-design', 'sd-interview-method', 'The interview method and the design doc', 'The seven steps and the plan of minutes that these rounds follow.')}
''', kw=['mock interview', 'score card', 'rubric', 'practice', 'interview stress', 'Amazon SDE', 'structured interview'])

K.lesson('first', 'Round one: handing in exams', f'''
<h3>The task</h3>
<p>&ldquo;Design a system with which the students of a country hand in their final papers online. There is one deadline for all.&rdquo; 45 minutes. Stop here, take your sheet and do it. The letter box of a university is a good picture for the beginning: a slot, a box behind it, and a porter who stamps the time. At five to twelve there is a crowd in front of the slot. What the box has never had to do is prove afterwards to a crying student that her envelope arrived at 23:58, and this will be the interesting part.</p>
<p>We listen to two people. Lena answers as a junior engineer, and Tom at mid level. Both get the same question.</p>
<h3>The first ten minutes</h3>
<p><b>Minute 1, Lena.</b> &ldquo;May I ask some questions first? What do they hand in, one file? And can they replace it before the deadline?&rdquo; <b>Interviewer.</b> &ldquo;One PDF, usually about 2 megabytes. Yes, they can replace it.&rdquo; <b>Lena.</b> &ldquo;How many students?&rdquo; <b>Interviewer.</b> &ldquo;200,000.&rdquo; <b>Lena.</b> &ldquo;Then I write down: upload a file, replace it, see that it has arrived, and the teacher can read it.&rdquo;</p>
<p><b>Minute 2, Tom.</b> He asks the same and then two more things. &ldquo;What happens if a file comes one minute late? Is there a rule by law?&rdquo; <b>Interviewer.</b> &ldquo;Late is late. But the student must be able to prove that she was in time.&rdquo; <b>Tom.</b> &ldquo;So the receipt is as important as the file. And is anything done with the file when it arrives?&rdquo; <b>Interviewer.</b> &ldquo;Yes, it is checked for viruses and for copied text. That takes about 2 seconds of work.&rdquo;</p>
<p>For the row Task we would give Lena 2 and Tom 3. Lena has found the functions without help. Tom has asked for what happens at the border, and this question gave him the heart of the problem, the receipt. Notice that he did not ask more, he asked at the right place. Neither of them asked whether the students sit in different time zones. It would have been a pretty question and would have changed nothing.</p>
<h3>A number that decides something</h3>
<p><b>Minute 7, Lena.</b> &ldquo;200,000 times 2 megabytes are 400 gigabytes. That fits on one disk, but I would put files into object storage.&rdquo; That is correct, and it leads to a decision. We give 2.</p>
<p><b>Minute 7, Tom.</b> &ldquo;The total is small, 400 gigabytes. The problem is the end. I assume that a tenth of them comes in the last minute, so 20,000 files in 60 seconds, about 333 a second. With 2 megabytes each this is 667 megabytes a second, more than 5 gigabits. I do not want this to go through my web servers. The browser should send the file directly to the storage.&rdquo; We give 3. The assumption is spoken aloud, so that it can be corrected, and the number has thrown a box out of the drawing, or rather a way.</p>
<h3>The receipt and the check</h3>
<p>Now both draw. Lena draws a browser, a web server, a database and a storage. When the student uploads, the server checks the file, stores it and answers with &ldquo;received&rdquo;. She walks one request through it, and it works. The interviewer asks: &ldquo;What happens in the last minute?&rdquo; Before you read her answer, try it in the animation. Both possible orders are in it.</p>
{viz('sdmckburst')}
<p>With 100 workers and the receipt after the check, 22,000 students had no receipt when the clock struck. The files were there, and the system knew nothing about it. When the receipt is given as soon as the file is stored, nobody waited, with the same 100 workers, and the last check was done 8 minutes later. The third suggestion solves it with 700 workers, who are needed for one minute in a year.</p>
<p><b>Minute 24, Lena.</b> &ldquo;The server would be busy with the checks. I could take more servers.&rdquo; <b>Interviewer.</b> &ldquo;Does the student need to wait for the check?&rdquo; <b>Lena.</b> &ldquo;No, she only needs to know that we have it. Then I could write the file into the storage, answer, and check later. For that I need a list of files that wait. A queue.&rdquo; We give 1 for Depth, since the hint was needed, and she used it well. For a junior level this is a good result. She found the reason herself, and only then the word.</p>
<p><b>Minute 15, Tom.</b> &ldquo;I separate two things. Handing in must be quick and certain. The check may take minutes. So the receipt depends only on a stored file and one row in the database. A row with the state waiting is my list of work, so I do not even need a second system for the queue. Let me see how long the line becomes.&rdquo; He calculates it roughly by hand, and here is the calculation as a program, with a more careful picture of the last hour.</p>
{run('burst')}
<p>In this version 1,000 files arrive in each minute until ten minutes before the end, then 4,444, and in the last minute 20,004. The workers manage 3,000 a minute. So nothing waits at minute 50, 12,996 files wait at minute 59 and 30,000 at the deadline. The line is empty 10 minutes later. To check all files of the busiest minute at once, 667 workers would be needed. If you change 100 workers to 200, the longest line is smaller and the end comes earlier. Try to say by how much before you run it.</p>
<h3>The question that separates them</h3>
<p><b>Minute 30, interviewer.</b> &ldquo;A student starts her upload at 23:58, with a slow connection. The file is complete at 00:03. Is she in time?&rdquo;</p>
<p><b>Lena.</b> &ldquo;I think the time when the file has arrived counts. So she is late.&rdquo; That is a clear rule and an acceptable answer. She could add that this must be written on the page in large letters.</p>
<p><b>Tom.</b> &ldquo;The rule must be decided by the university. But I would offer them something. When she presses the button, the browser first calculates a fingerprint of the file, a hash, and sends only this. It has 32 bytes and takes no time. We store it with our own clock, and she may send the file until 00:15. If its fingerprint is the one we have, it is the same file as at 23:58. So nobody can go on writing after the deadline, and a slow line is no longer a reason to fail.&rdquo; <b>Interviewer.</b> &ldquo;And if the clock of her computer is wrong?&rdquo; <b>Tom.</b> &ldquo;Only our clock counts, and the page shows it.&rdquo;</p>
<p>For this we give Tom 3 in Depth. He has separated the proof from the file. He has used nothing more than a hash, which every beginner knows, but he has understood what it is good for. This would be a strong answer at the senior level too.</p>
<h3>The two cards</h3>
{table(['', 'Lena, junior', 'Tom, mid level'], [
    ['Task', '2, all functions found alone', '3, the border and the receipt'],
    ['Numbers', '2, a total that chose the storage', '3, the last minute that removed the web server from the way'],
    ['Design', '2, simple and complete', '2, complete, but reading by the teachers was forgotten'],
    ['Depth', '1, found with a hint', '3, the fingerprint before the file'],
    ['Speaking', '3, short sentences, asked when unsure', '2, spoke for six minutes without a pause']])}
<p>How to read this table: Lena has 10 points and Tom has 13, and both rounds are good for their level. What is expected of a junior is a complete simple design in which every box can be explained. She has that. Tom lost points in places which have nothing to do with knowledge. He never came to the teachers, who must read the papers, and he did not let the other person in. If you recognise yourself in him, stop after each box and ask whether to go on or deeper.</p>
<p>Many people believe that a better answer would have been a larger system, with a stream, several regions and a cache. 200,000 rows a year is a tiny database. The task is hard in one minute and at one border. To find that out is what the round is about.</p>
''', kw=['deadline burst', 'upload', 'receipt', 'hash', 'queue', 'junior', 'mid level', 'presigned upload'])

K.lesson('senior', 'Round two: a bill for every call', f'''
<h3>The task</h3>
<p>&ldquo;Our company offers an API that translates texts. Customers pay for each call. Design the system that counts the calls and writes the bills.&rdquo; 45 minutes, senior level. Do it yourself first.</p>
<p>Think of the water meter in a cellar. It turns quietly for a whole month, and once a month somebody reads it. A meter that shows too much leads to a letter from a lawyer. A meter that shows too little leads to nothing at all, and the waterworks lose money for years without knowing it. In one respect our case is harder. The water meter is one wheel at one pipe. We have fifty servers, and each sees a part of the calls of each customer.</p>
<h3>Finding the hard part</h3>
<p><b>Minute 1, Sara.</b> &ldquo;Before I draw, let me find out which mistakes hurt. Is it worse to count too much or too little?&rdquo; <b>Interviewer.</b> &ldquo;What do you think?&rdquo; <b>Sara.</b> &ldquo;Too much is worse. A customer who finds one wrong call will doubt every bill. So my first rule is that no call is paid twice. The second is that we lose as little as possible and know how much. Do customers want to see their use during the month?&rdquo; <b>Interviewer.</b> &ldquo;Yes, about an hour old is fine.&rdquo; <b>Sara.</b> &ldquo;And there is a limit, that a customer is stopped when his money is used up?&rdquo; <b>Interviewer.</b> &ldquo;Leave this out today.&rdquo;</p>
<p>In three minutes she has a ranking of mistakes, a demand for freshness and one thing that she does not have to build. At the senior level we expect somebody to lead like this. Task: 3.</p>
<h3>The number that contradicts the first idea</h3>
<p><b>Minute 5, Sara.</b> &ldquo;How many calls?&rdquo; <b>Interviewer.</b> &ldquo;5 billion a month, 20,000 customers.&rdquo; <b>Sara.</b> &ldquo;A month has about 2.6 million seconds, so 1,900 a second on average. I take 10,000 at the peak. One row for each call would be possible, but it is 5 billion rows for a bill with one line. So each server adds up for a while and reports sums. Let me check that this helps. Say that 2,000 customers are active at the same time, and each of them reaches all 50 servers. If each server reports every 10 seconds, that is 2,000 × 50 / 10 = 10,000 reports a second. I have saved nothing.&rdquo; She laughs. &ldquo;With one report a minute it is 1,667 a second. That is worth it. I take a minute.&rdquo;</p>
<p>This is the best moment of the round. The idea was right and the first number was wrong, and she has noticed it herself, aloud, in twenty seconds. Somebody who only knows the word aggregation would have written it on the board and gone on. Numbers: 3.</p>
<h3>Once, and not twice</h3>
<p><b>Minute 12.</b> The drawing stands: servers, a stream of reports, a table with sums for each customer and hour, and a job that writes the bills. <b>Interviewer.</b> &ldquo;A server sends a report and gets no answer.&rdquo; <b>Sara.</b> &ldquo;Then it sends it again. So a report needs an id, and the id must be the same in both cases. I take the name of the server, the customer and the minute. The table remembers the ids that it has seen, in the same transaction in which it adds the sum.&rdquo;</p>
<p><b>Interviewer.</b> &ldquo;The server restarts in the middle of a minute.&rdquo; She is silent for a moment. &ldquo;Then there are two different reports for the same minute with the same id, and the second one would be thrown away. That is a mistake in my design. I add a number that grows with each start. Then the ids differ. And what was counted in memory before the crash is lost, at most a minute for one server.&rdquo; <b>Interviewer.</b> &ldquo;Is that all right?&rdquo; <b>Sara.</b> &ldquo;It is in favour of the customer, and it is small. If one server crashes each day, we lose one server minute of 72,000. I would accept it, write it down, and compare the sums with the access logs once a day, so that we see it if it grows.&rdquo;</p>
<p>50 servers × 1,440 minutes are 72,000 server minutes a day, so the number is right. Depth: 3. She has found a fault in her own work after a question, has not defended it, has repaired it with one small thing, and has given a price to what remains. We think more of this than of a design that was right at once and learned by heart.</p>
<h3>When is March over</h3>
<p><b>Minute 26, interviewer.</b> &ldquo;It is the first of April. You write the bill for March.&rdquo; <b>Sara.</b> &ldquo;Not yet. Some reports are still on the way. If one server was cut off from the network, its reports may come tomorrow.&rdquo; Play with it. Choose first the rules that somebody takes who has not thought about it.</p>
{viz('sdmcklate')}
<p>The five reports stood for 5,000 real calls. With the first idea the bill showed 4,000. One report was counted twice and two were thrown away, so the sum was wrong in both directions at the same time, and the two mistakes nearly hid each other. With ids and three days of patience only the very late one was missing. With a next bill for the rest, every call was paid once.</p>
<p>Here is the same with one customer and real sums. The March bill can be closed at three different times, or rather with three different rules. Look at the first line above all.</p>
{run('meter')}
<p>The first way counts each report as it comes. It shows 18,000 calls and 36.00 euros, although 17,800 were used. The second way knows the ids and closes on day 31. It shows 15,500, and 2,300 calls arrive after the closing. The third waits until day 34. Now 17,000 stand on the bill and only 800 come later. In the second and third line the two parts together are 17,800, exactly what was used, so nothing is lost if the rest goes on the next bill. In the first line together they are 23,300. If you change the arrival of a6 from 41 to 34, the third way is complete.</p>
<p><b>Sara.</b> &ldquo;A bill that has been sent is never changed. Late calls appear on the next one as a line of their own, with the month to which they belong. The accountants of the customer can work with this. What they cannot work with is a March bill that looks different in May.&rdquo; You know this idea from the ledger and from the watermarks in stream processing. She did not use either word, and we do not miss them.</p>
<h3>The card, and what was missing</h3>
<p>Task 3, Numbers 3, Design 2, Depth 3, Speaking 3. In Design she forgot how a customer looks at a single hour if he does not believe the bill. She said at minute 43: &ldquo;I have not shown how we answer a complaint. I would keep the reports for 13 months in cheap storage, so that each line of a bill can be calculated again.&rdquo; Said early, it would have been a 3.</p>
<p>Compare this with a mid level answer to the same task. It would have the same boxes, and it would solve the repeated report with an id, when asked. It would probably close the month on the first of April, and the interviewer would have to bring up the late reports. The knowledge is nearly the same. What the senior answer adds is that she goes looking for the trouble.</p>
{versus('The same task at two levels', ['', 'Mid level', 'Senior'], [
    ['Repeated reports', 'an id, after a question', 'an id at once, and the crash inside a minute after a question'],
    ['Late reports', 'when the interviewer asks', 'brought up by her, with the rule for the next bill'],
    ['Numbers', 'calls in a second', 'also the number of reports, which refuted her own first idea'],
    ['What is lost', 'not mentioned', 'one server minute of 72,000 a day, accepted and watched']],
    'The senior answer names its own losses before somebody finds them.')}
<p>So if you want to grow from one column to the other, practise one sentence. After each box say: this breaks when, and then I would. It costs ten seconds and is the most honest way to show experience.</p>
{see('system-design', 'sd-delivery', 'Delivery and exactly once', 'Ids, repeated messages and the transaction that remembers them.')}
''', kw=['usage metering', 'billing', 'late events', 'aggregation', 'idempotency', 'watermark', 'senior', 'API billing'])

K.lesson('staff', 'Round three: two companies, one login', f'''
<h3>The task</h3>
<p>&ldquo;We have bought a smaller company. Both have customers with accounts. We want one account for everything. How would you go about it?&rdquo; 45 minutes, staff level. The sentence contains no number, no system and no reason. That is the task.</p>
<p>Two villages become one town, and both have a Schmidt in Garden Street 5. Whoever puts the two files together because name and address are alike has perhaps just given one man the debts of the other. Merging is easy. Pulling apart again is hardly possible. The clerk in the town hall has a means that we lack, since she can ring the bell and ask. We will have to find a way to do exactly that.</p>
<h3>What is the purpose</h3>
<p><b>Minute 1, Nadia.</b> &ldquo;What should be possible afterwards that is not possible today?&rdquo; <b>Interviewer.</b> &ldquo;A customer of theirs should be able to buy our products without a new account. That is why we have paid for them.&rdquo; <b>Nadia.</b> &ldquo;By when?&rdquo; <b>Interviewer.</b> &ldquo;The board has promised it for the autumn. It is March.&rdquo; <b>Nadia.</b> &ldquo;Then I hear two different things. One login for both shops, and that is what was promised. And one database of customers, which nobody outside will ever see. I would like to plan the first for the summer and the second for later, with a point at which we decide whether we need it at all. May I go on like this?&rdquo;</p>
<p>She has cut a vague wish into a promise with a date and a piece of inner work without one. She has asked for agreement and has not assumed it. Task: 3.</p>
<h3>Numbers about people</h3>
<p><b>Minute 6, Nadia.</b> &ldquo;How many accounts are there?&rdquo; <b>Interviewer.</b> &ldquo;3 million here, 800,000 there. 90,000 mail addresses appear in both.&rdquo; <b>Nadia.</b> &ldquo;The load is not interesting. If 300,000 of them log in in one evening, that is some dozens a second. The 90,000 are interesting. Most of them are the same person twice. But some are not. There are addresses shared by a couple, addresses of a small firm, and addresses that were given to somebody else after years. I do not know the share. If it is one in a hundred, we would open the account of a stranger to 900 people. One such case is in the newspaper. So nothing is merged only because the address is the same.&rdquo;</p>
<p>Listen to how she handles a number that she does not have. She does not invent it. She says what would follow if it were one percent, and this is enough for the decision. Numbers: 3.</p>
<h3>The way, before the boxes</h3>
<p><b>Minute 10.</b> &ldquo;I see three ways. We copy all accounts in one night. We leave both and connect them with a link. Or we build something new for both. The first is a one way door with 900 possible strangers. The third takes more than a year and keeps both teams from their work. I take the link.&rdquo;</p>
<p>&ldquo;It works like this. We keep one table that says: their account 4711 is our account 88. One login page accepts both. If somebody comes with an account of theirs and we know no link, we give him an account of ours in the background and write the link. He has noticed nothing. If his address exists on our side already, we ask him. We say that there is an account with this address, and that he can connect both. To do this he must log in on both sides, once. Then he has proved that both belong to him. If he does not want to, both stay as they are.&rdquo;</p>
<p>This is the bell of the clerk. The people themselves do the merging, each at the moment when he is there, and with proof from both sides. It is also a door that opens in both directions, because a link can be deleted.</p>
<p><b>Interviewer.</b> &ldquo;What about their passwords? You cannot read them.&rdquo; <b>Nadia.</b> &ldquo;No, and nobody should. What is stored is the result of a slow one way function. We take over these results together with the name of the function. At the first login we check with the old function, and since we have the password in our hands at this moment, we store it again with ours. After some months most are moved. Those who never came get a mail to set a new one when they come.&rdquo; Here we see that she can still go down to the bottom. Without this the round would have been a talk about projects. Depth: 3.</p>
<h3>Twelve months on one sheet</h3>
<p><b>Minute 20.</b> &ldquo;I would do it in this order. In April I sit with the two teams, and we take the hardest case first, which is firms with several people in one account. Their data model has it, ours does not. If the link cannot express this, I want to know now. In May the shared login page goes live for our own employees, in June for one small country, in July for all. From that day on nobody can create an account in their old system. This is the closed door. In August we have what the board has promised. After that the link grows by itself with each login.&rdquo;</p>
<p><b>Interviewer.</b> &ldquo;And the ones who never log in?&rdquo; <b>Nadia.</b> &ldquo;That will be the long tail. Suppose that 60 percent have come after half a year. Then 320,000 are left. I would not move them silently. Many will never come back, and we need a reason to keep the data of people who do not use us. So I would ask the lawyers in April and not in October what we may keep and for how long. After twelve months we write to the rest, and then those accounts are closed and the old system is switched off. Until then it costs us two people, and I would put this number into every monthly report.&rdquo;</p>
<p>40 percent of 800,000 are 320,000. A date for the end, a price until then, and a talk with the lawyers half a year before it is urgent. This is what you know from the chapter on staff level design as closing the door and helping the last ones.</p>
<h3>Where she was in danger</h3>
<p>At minute 28 the interviewer says: &ldquo;Their team thinks that their login is better than ours, and does not want to give it up.&rdquo; <b>Nadia.</b> &ldquo;Perhaps it is. What do they do better?&rdquo; <b>Interviewer.</b> &ldquo;They say it is easier to use and that fewer people forget their password.&rdquo; <b>Nadia.</b> &ldquo;Then I would measure it. How many of 1,000 people who begin a login come through, here and there. If theirs is better, we take their page and our accounts. The table does not care which page is in front. And I would ask the person who has built it to lead the shared page. Then it is his success and not his defeat.&rdquo;</p>
<p>A weak answer at this place would be that the management must decide. It is true in the end, and it hands over the problem before the facts are on the table. An equally weak one would be to say that ours stays because we have bought them.</p>
{versus('Three beginnings for the same task', ['', 'First sentence', 'What follows from it'], [
    ['Mid level', 'We need a table users with a unique mail address', '90,000 conflicts in the first night, and strangers in accounts'],
    ['Senior', 'We copy the accounts step by step and compare, with a way back', 'a sound technical migration, and the question of who belongs together comes up on the way'],
    ['Staff', 'What should be possible in the autumn that is not possible today', 'a login in the summer, a link instead of a merge, an end after twelve months']],
    'Each row can be done well. The higher ones contain the lower ones and begin earlier.')}
<p>In words: the senior way is not wrong, and in many real cases it would be enough. If the interviewer had said that both databases must be one by June because a contract ends, it would be the better answer. The level lies in finding out which of the two situations it is.</p>
<h3>The card</h3>
<p>Task 3, Numbers 3, Design 2, Depth 3, Speaking 3. In Design a drawing was missing until minute 31. She explained the table in words, and the interviewer had to imagine it. A small sketch at minute 12, three boxes and one table with two columns, would have saved both of them some effort. This happens often to people who have not drawn for some years. So the wrong belief to leave behind is that at this level nobody wants to see boxes any more. They want to see few, and early.</p>
{see('system-design', 'sd-identity', 'Login and identity', 'How passwords are stored, and why a slow function is used.')}
''', kw=['account merge', 'acquisition', 'identity', 'staff', 'long tail', 'password hash migration', 'linking accounts'])

K.lesson('small', 'Round four: a library in code', f'''
<h3>The task</h3>
<p>&ldquo;Write the core of a program for a library. People borrow books and give them back. If a book is out, they can wait for it.&rdquo; 45 minutes, on a computer, in a language that you choose. It is the low level round from the last but one chapter, so take the sheet with the seven steps and begin.</p>
<p>The heart of this task stands behind the desk of every library. It is a shelf with books that have a paper slip in them: for Mrs. Yilmaz, until Friday. These books are neither on the open shelf nor lent. Many programs forget this third place. The picture shows it at once, and in the code you must find it.</p>
<h3>Ravi begins with classes</h3>
<p><b>Minute 2, Ravi.</b> He types: class Book, class Reader, class Librarian, class Shelf, class Loan, each with a constructor and four getters. At minute 14 there are 110 lines, and the program can do nothing. <b>Interviewer.</b> &ldquo;What happens when a book comes back that somebody waits for?&rdquo; <b>Ravi.</b> &ldquo;Then we set available to true, and the reader gets a mail.&rdquo; <b>Interviewer.</b> &ldquo;And if another person takes it from the shelf before he comes?&rdquo; Ravi stops. He adds a field reservedFor to the book. Then he sees that there are several copies of a title, and that Book means two things in his program, the title and the copy. At minute 40 borrowing works, and giving back does not compile.</p>
<p>Ravi is not a poor programmer. His code is clean, and each class has a good name. He has spent the first third of his time on the parts that are easy, and the question about the heart came from the other side of the table. We give Task 1, Design 1, Depth 1, Speaking 2.</p>
<h3>Mia begins with sentences</h3>
<p><b>Minute 1, Mia.</b> &ldquo;Can the library have several copies of a title?&rdquo; <b>Interviewer.</b> &ldquo;Yes.&rdquo; <b>Mia.</b> &ldquo;Then a reader waits for a title and not for a copy. How long do we lay a book aside for him?&rdquo; <b>Interviewer.</b> &ldquo;Three days.&rdquo; She writes on a sheet and turns it round, so that the interviewer can read it.</p>
{cfg('the sheet of Mia after five minutes', LIBSHEET, None, 'text')}
<p><b>Mia.</b> &ldquo;The first of the three sentences is the important one. A copy is on the shelf, or lent, or laid aside. If the sum ever changes, I have lost a book. I will print it after each step.&rdquo; It is minute 6, there is no code, and the interviewer already knows that this will go well. She writes one class. At minute 26 it runs.</p>
{run('library')}
<h3>Reading it like an interviewer</h3>
<p>Go through the output with her. There is one copy of the book. Ada borrows it on day 1. Ben and Cem stand in line, on places 1 and 2. On day 9 Ada gives it back, and the copy does not go to the shelf. It is laid aside for Ben until day 12. On day 10 Dia asks. No copy is free, although none is lent, and she gets place 2, behind Cem. On day 13 Cem comes. Ben has not fetched his book in time, so it is now laid aside for Cem, and he takes it until day 27. On day 14 Ben tries to give back a book that he never had and hears no. Then he asks again and stands behind Dia. The last column says 1 in each line. No copy has been lost.</p>
<p>If you set the hold to 5 days, the evening of day 13 looks different. The copy still belongs to Ben, Cem hears that he is on place 1, and on day 14 Ben can take it. Try to follow this in the code with your finger before you run it.</p>
<p>Look at the method that passes a copy on, _pass_on in Python. It is only a few lines long, and it is called from two places, from giving back and from the end of the three days. This is the heart. Each time a copy becomes free, for whatever reason, the same question is asked: is somebody waiting. In Ravi's design the answer would have been spread over three classes.</p>
<h3>The new wish</h3>
<p><b>Minute 33, interviewer.</b> &ldquo;Readers may extend a loan by a week, but not if somebody waits.&rdquo; <b>Mia.</b> &ldquo;That is a new door, extend. It looks at the line of this title. If it is empty and the loan exists, I add seven days. The sum of copies does not change, so my sentence stays true. Two lines.&rdquo; She writes them. <b>Interviewer.</b> &ldquo;Two people press borrow at the same moment.&rdquo; <b>Mia.</b> &ldquo;Look and take are in borrow, so one lock for the whole library, held during the method. No method waits for anything slow, so this is enough for a very large library. If it runs on two servers, the three tables go into a database, and a transaction takes the place of the lock.&rdquo;</p>
<p>We give Task 3, Design 3, Depth 3, Speaking 3. In Numbers we write a line, because in this round there was nothing to calculate. A row that does not fit is left empty and not filled with a kind guess.</p>
<h3>What the end of the minutes costs</h3>
<p>There is something to criticise in Mia's code as well. The laid aside copies are only checked when somebody asks for the same title. If nobody asks, a copy lies behind the desk for weeks. She said it herself at minute 38: &ldquo;In a real system a job runs every morning and calls the same method for all titles.&rdquo; That is the honest way to leave something out. Say what is missing, say where it would go, and go on.</p>
<p>It is often believed that in this round you must write as much as possible. Mia wrote about 50 lines and Ravi 160. What counted was that hers did the difficult thing. If you take away only one habit, take this one: no class before the first sentence that must always be true.</p>
{see('system-design', 'sd-lld', 'The low level design round', 'The seven steps, the sentences that are always true, and three tasks in four languages.')}
''', kw=['library management', 'low level design mock', 'waiting list', 'invariant', 'reservation', 'machine coding'])

K.lesson('practical', 'Rounds five and six: a real API and a real bug', f'''
<h3>The first day in a new kitchen</h3>
<p>Some rounds are not about drawing at all. You get a computer, a description of an API and an hour, and you write a program that works. Or you get a program that somebody else has written, and a complaint. This is like a trial day in a strange kitchen. Nobody asks you about the history of French cooking. They look at whether you taste before you serve, whether you read the label on the bottle, and what you do when the oven is colder than it claims to be. One thing is different from the real kitchen. You may ask where things are, and here it is always a good sign if you do.</p>
<h3>Round five: fetch the orders</h3>
<p>&ldquo;A partner offers his orders under /orders. The answer has up to three orders and a number for the next page. Store all of them and tell me the sum. Here is the description, two pages long.&rdquo; 60 minutes. The description says that an order may be changed and then appears again with a higher version, and that a client who asks too quickly gets the status 429 with a header Retry-After, which says how many seconds to wait. Both sentences stand on the second page.</p>
<p><b>Paul, minute 4.</b> He has seen that the answer is JSON and types a loop. It runs at once and prints a sum. At minute 9 he says that he is finished. <b>Interviewer.</b> &ldquo;How do you know that the sum is right?&rdquo; <b>Paul.</b> &ldquo;There was no error.&rdquo; Try both clients in the animation with a bad day of the partner.</p>
{viz('sdmckpage')}
<p>The hasty client asked, was told to slow down, found no orders in the answer and went on. Then it was restarted and stored the first pages again. At the end 3 orders were missing and 7 were stored twice, and there was not a single error message. On a quiet day, the third suggestion, it does everything right. That is why such a program passes its first test and fails in the second week.</p>
<p><b>Kim, minute 4.</b> She reads both pages to the end and writes four words on her sheet: pages, 429, version, restart. &ldquo;I first make one request by hand and look at the answer,&rdquo; she says. &ldquo;Then the loop, then the errors. Where may I store things?&rdquo; <b>Interviewer.</b> &ldquo;A dictionary is enough.&rdquo; Below are both programs, together with a small partner that behaves badly on purpose.</p>
{real('partner', PARTNER, {21: 'The partner tells us how long we should wait.', 34: 'Written in five minutes. It never looks at the status.', 39: 'If the answer is an error, there is no list of orders, and the sum simply stays as it is.', 46: 'Only a real answer ends the attempts.', 50: 'What the partner says comes first. Without a word from him we wait a little longer each time.', 57: 'The id decides whether we know the order, and the version which one is newer.', 59: 'The number of the page is remembered after its orders are stored, and never before.'}, needs=('http',), why='It starts a small web server that plays the partner.')}
<p>The hasty client found 4,500 cents after 2 requests. Its second request got the status 429, there was no next page in that answer, and so it stopped, happily, with the first three orders. The careful one waited one second after the 429, as the partner had asked, and a tenth of a second after the 500. After 5 requests it had 7 orders and 10,650 cents. The list contains 8 entries, but order 2 appears twice, first with 800 and then, corrected, with 950 cents. If you take away the comparison of versions and add every entry, you get 11,450, which is 800 too much.</p>
<p>Look at the line in which the page number is stored. It comes after the orders. If the program dies between the two, the page is fetched once more, and the ids make sure that nothing is counted twice. In the other order a page would be lost for ever. You have seen this pair again and again in this subject: do it at least once, and make the repetition harmless.</p>
<p>For Kim we write Task 3, Design 3, Depth 3, Speaking 2, and for Paul Task 1, Design 1, Depth 0, Speaking 2. The largest difference was made in the first five minutes, by reading to the end.</p>
<h3>Round six: the sum that does not fit</h3>
<p>&ldquo;This program makes a report for each day and one for the month. A customer says that the days together are more than the month. Find out why.&rdquo; 45 minutes, 4,000 sales, somebody else's code.</p>
<p><b>Paul</b> reads the program from the top to the bottom. After ten minutes he suspects the random numbers, after fifteen he changes a type, and after twenty he has changed four things at once and no longer knows which of them did something. Most of us have spent evenings like this.</p>
<p><b>Kim</b> does something else. &ldquo;First I want to see it with my own eyes,&rdquo; and she runs both reports. They differ by 18,161 cents. &ldquo;Good. Now I write a function that says yes or no: is it wrong for this list of sales. Then I can cut the list in halves.&rdquo; Why this is so strong you can see with 64 rows.</p>
{viz('sdmckhalve')}
<p>With halving, 6 questions were enough, wherever the row was hidden. Row by row it took 38, and on a bad day it takes 64. Each question that can be answered with yes or no throws away half of the suspects, and that also works with 4,000 sales, with a hundred changes in the history of a program, or with the parts of a system.</p>
{run('bug')}
<p>After 12 cuts one sale is left, at minute 14,400. This is exactly 10 × 1,440, midnight between two days. Day 9 counts it, and day 10 counts it again. Now the fault cannot hide any longer. In the report of a day the end is compared with smaller or equal, so midnight belongs to both days. There are 4 such sales among the 4,000. The repair is one sign: start &lt;= minute &lt; end.</p>
<p>And then she does what separates a repair from luck. She says why the sign explains the whole difference and not only a part of it: all doubled sales lie at midnight. She writes a test with one sale at midnight. She searches the program for other places with the same comparison. And she asks since when it has been so, because the customers have already received reports. We give 3 for Depth, and the row Speaking gets a 3 as well, since one could follow every step.</p>
<h3>The method in five sentences</h3>
<p>See the fault yourself before you explain it. Make it small, until one row, one request or one line is left. Say what you believe and what you would see if you were wrong, and then look. Change one thing at a time. When it is repaired, write the test that would have caught it, and look for its brothers.</p>
{field('practical rounds and practical days', [
    ['You get a description of an API', 'Read it to the last page before the first line of code, and write down everything that sounds like trouble'],
    ['Your program works', 'Ask how you would notice if it did not. Compare a count or a sum with the other side'],
    ['You have no idea where the bug is', 'Find a question with yes or no that cuts the system in halves, for example whether the data is already wrong in the database'],
    ['Time is running out', 'Say what works, what is missing and what you would do next. A small thing that runs beats a large one that nearly does']])}
<h3>A wrong belief about speed</h3>
<p>People think that these rounds reward quick typing. Paul was finished at minute 9. The hour was not given to see whether you can write a loop. It was given because the second page, the restart and the question of how you know take time, and because at work they take most of the time as well.</p>
{see('system-design', 'sd-resilience', 'Resilience', 'Waiting, repeating and giving up, and why every client should add some chance to its waiting time.')}
''', kw=['integration round', 'debugging interview', 'pagination', '429', 'Retry-After', 'bisect', 'cursor', 'bug hunt', 'API client'])

K.lesson('exam', 'Looking back, and the final exam', f'''
<h3>The chess player after the game</h3>
<p>After a lost game a weak chess player sets up the pieces and plays again. A strong one sits down with the list of moves and looks for the move after which it went wrong. It was usually not the last one. Two moves later he has found something that he will never do again. One evening with one game teaches him more than ten new games.</p>
<p>For our rounds the list of moves is the sheet of paper, the card and, if you dare, a recording. The comparison has a limit here too. In chess there is a best move. In a design there is a reason that fits its numbers, and sometimes your odd way was better than the one in this book. If you can say why, give yourself the point.</p>
<h3>Finding the move</h3>
<p>Go through the round from the end to the beginning. Suppose that you did not get to the deep dive. The reason is not that you were slow at the end. Perhaps the drawing took 20 minutes. It took 20 minutes because you changed the data model twice. You changed it because you had never written down how the data is read. So the thing to practise is a sentence at minute 10: this data is read by this key. It would be a mistake to practise quicker drawing.</p>
<p>Three questions back are nearly always enough, and they end at a small habit and not at a large lack of knowledge. If they do end at knowledge, for example because you did not know how a copy of a database falls behind, then you know which chapter to read tonight. Read one and not five.</p>
<h3>By hand: four cards in a row</h3>
<p>One card says little. Look at a row of them. Suppose that Numbers got 1, 1, 2, 2 in four mocks, Depth 2, 1, 1, 1, and all others 2 or 3. The average of Numbers is 6 / 4 = 1.5, that of Depth 5 / 4 = 1.25. The difference is small. But Numbers is on its way up, and Depth went down and stays there. So the next week belongs to Depth. Take one mechanism each day, such as how a lock with a time limit fails, and explain it aloud in three minutes to somebody who may ask why three times.</p>
{tmpl('a plan for four weeks', WEEK)}
<p>Five hours a week next to a job and a family are a lot. If you have only two, keep Wednesday and drop the others. The round with the card is the engine, and everything else is oil.</p>
<h3>The day itself</h3>
<p>Sleep is worth more than the last chapter. Put paper and a pencil on the table, even if you will draw on a screen. Write the seven words of the method in the corner in the first minute, because under stress the simplest things disappear: task, numbers, API, data, drawing, depth, end. If the mind goes blank, read the next word and say it aloud. &ldquo;Let me think about how the data is read.&rdquo; Such a sentence buys ten seconds and brings you back onto the road.</p>
<p>If you do not know something, say so, and say what you do know. &ldquo;I have never run this database. I would need to know whether it can keep the order for one key. If it can, my design works. If not, I would put the number of the message into the row.&rdquo; This is an honest answer and a good one, because the design no longer depends on your memory.</p>
<p>And remember that the other person is not an enemy. Most of them have a full day, would like to see you do well and are glad when it is an interesting conversation. Their questions are nearly always an offer. &ldquo;Are you sure about this?&rdquo; means: look here again.</p>
<h3>The final exam</h3>
<p>You will find it in the quiz of this chapter. It has twenty questions from the whole subject, from the first server to the last review. Set the clock to 40 minutes, use no notes, and write one sentence with your reason next to each answer before you look. An answer that is right for a wrong reason counts as half. Then do one design that you have not seen before, with the card. Here are four, one for each level.</p>
{table(['Level', 'The task', 'Where the heart probably lies'], [
    ['Junior', 'A system in which patients of one clinic book and cancel appointments', 'the same hour must not be given twice'],
    ['Mid level', 'A service that reminds 5 million people of their medicine at the time they have set', 'everybody has chosen eight o\'clock, and a missing reminder is worse than a second one'],
    ['Senior', 'The scoreboard of a sports event with 3 million viewers, which must never show an older score after a newer one', 'versions, copies that fall behind and a crowd after each goal'],
    ['Staff', 'Four regional train companies want to sell one ticket for a journey across all of them', 'who owns the price, the money and the complaint, and with which two companies one begins']])}
<p>Which one to choose: take the level at which you work today, and do it properly. If you have 12 points or more, take the next one. If you begin above your level, you will practise how to survive, and that is a different skill. The third column gives something away, so cover it with your hand first. You are reading this sentence after you have already seen it, which is a pity, and the clinic will forgive you.</p>
<p>Count the exam like this. 16 or more of 20 with good reasons means that the ground is firm and that you should now only do rounds. With 11 to 15, look at which section the wrong ones come from and read its summaries again. Below 11 it is worth going through the subject once more, chapter by chapter, with a pencil, and this is no shame. These limits are ours and have no science behind them.</p>
{ladder(
    '<p>Practise with a clock and a sheet of paper, and afterwards write down one thing that went well and one for next time.</p>',
    '<p>Follow the seven steps aloud, let every number decide something, and look at five rows of a card instead of a feeling.</p>',
    '<p>Lead the conversation to the hardest place, name what breaks and what it costs, and repair your own design when a question shows a hole.</p>',
    '<p>Find the reason behind the task, separate the promise from the inner work, plan the way with its end, and still draw early and go down to the mechanism.</p>')}
{grow('Do the clinic task aloud in 45 minutes and fill in the card.', 'Play the interviewer for a friend with the billing task, and ask only questions.', 'Invent a task of your own from your work, with a hidden heart, and write the answers of three levels to it.')}
<h3>What this subject leaves with you</h3>
<p>An interview is one hour. The habits are for much longer. Ask what is needed. Count before you build. Say what breaks. Write down why. Begin with the hard part, and finish what you have started. People who do these things are good to work with, whether somebody gives them points or not.</p>
<p>A last wrong belief. Many think that one day they will be ready, and that it will feel like it. It does not. Even very experienced people walk into the room with a warm face and a dry mouth. They have only learned to read the next word on the sheet. You have the sheet now. The clock starts when you say so.</p>
{setup('A room for practice', [
    ('Every system', 'Paper and a clock are enough. For drawing on a screen use the free tool at <code>excalidraw.com</code>.'),
    ('The practical rounds', 'Only Python 3.12 or newer is needed. Start <code>python3 partner.py</code>. If the port 8601 is in use, set another one with <code>SD_HTTP_PORT=8602</code> in front of the command.'),
    ('Windows', 'In PowerShell write <code>$env:SD_HTTP_PORT=8602</code> on a line of its own first.')])}
{lab('A bad partner for your friends', 'Download partner.py and make the partner worse: let him answer very slowly once, let him send a broken text instead of JSON, and let the number of the next page point to a page that you have read already. Repair the careful client so that it survives all three or stops with a clear message. Then delete the client, give only the partner and a short description to a friend, and be the interviewer for an hour. Fill in the card together.')}
''', kw=['final exam', 'review', 'practice plan', 'self assessment', 'interview day', 'exercise tasks'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>A mock</b> trains the use of knowledge under a clock. Do it before you read the answer, and score five rows.',
    '<b>Junior and mid level</b>: a complete simple design, then numbers that decide. The receipt needs only what must be sure now.',
    '<b>Senior</b>: find the trouble yourself, repair your own holes, and give a price to what is lost.',
    '<b>Staff</b>: ask what should be possible, separate the promise from the inner work, and plan the end.',
    '<b>Small design</b>: the sentence that is always true comes before the first class.',
    '<b>Practical rounds</b>: read to the last page, make repetition harmless, make a bug small by halving.'],
    'This was the last chapter of System Design. Go back to the case that frightened you most, and do it with a clock.')}
{files('Two tasks: close a month of use with late and repeated reports, and find the first bad version with few questions.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Final exam 1. A web server keeps the shopping baskets in its own memory. You add a second server with a load balancer in front. What happens?', ['Nothing changes', 'Some customers find an empty basket, because their next request reaches the other server', 'The baskets are doubled', 'The load balancer copies them'], 1, 'Where does the state live?', 'The second server knows nothing about the memory of the first. Put the state into a store that both can reach. A load balancer only passes requests on, it does not copy anything.')
K.quiz('e', 'Final exam 2. What does an index on the start time of concerts do?', ['It makes writing quicker', 'It lets the database find a range of times without reading the whole table, and makes each write a little more expensive', 'It keeps a copy of the table on another server', 'It prevents duplicate concerts'], 1, 'The list at the end of a book.', 'A sorted second structure leads to the rows. It must be kept up to date, so writing becomes a bit slower and not quicker. A copy on another server is replication.')
K.quiz('e', 'Final exam 3. Why does a cache need a time after which an entry expires?', ['Memory gets tired', 'So that a wrong or old value disappears by itself, even if the message about the change was lost', 'The law requires it', 'So that the hit rate is higher'], 1, 'What if nobody tells the cache?', 'The time is the safety net for forgotten changes. It lowers the hit rate a little, it does not raise it. That is the price.')
K.quiz('e', 'Final exam 4. A system has two parts in a row, each available 99.9 percent of the time and failing independently. How often do both work?', ['99.9 percent', 'about 99.8 percent', '99.99 percent', '199.8 percent'], 1, 'Multiply.', '0.999 × 0.999 = 0.998. A chain is weaker than each link. More nines come only from parts that stand side by side, where one of them is enough.')
K.quiz('e', 'Final exam 5. A student hands in a file, and the check for viruses takes 2 seconds. When should the receipt come?', ['After the check', 'When the file and one row about it are safely stored', 'Before the file arrives', 'The next day'], 1, 'What must be sure now?', 'The receipt promises that we have the file. For that the check is not needed. A receipt before the file is stored would be a promise that can break.')
K.quiz('m', 'Final exam 6. A message queue delivers at least once. What does the receiver have to do?', ['Nothing, the queue takes care', 'Recognise messages it has already handled by an id, in the same transaction as the work', 'Ask the sender each time', 'Throw away every second message'], 1, 'Make the repetition harmless.', 'At least once means that a message may come twice. The id and the work must be stored together, since otherwise a crash between them brings the problem back. No queue can know whether your work was finished.')
K.quiz('m', 'Final exam 7. Orders are spread over 8 partitions by customer number. One company places a third of all orders. What do you see?', ['All partitions work equally hard', 'One partition is overloaded while the others are bored', 'The orders get lost', 'The number of partitions grows by itself'], 1, 'A hot key.', 'One customer always lands in the same partition. More partitions do not help, because the key still points to one. A second part in the key, such as the order number modulo 10, spreads this customer.')
K.quiz('m', 'Final exam 8. A user changes his name and sees the old one after loading the page again. The database has copies for reading. What is the likely cause?', ['The change was lost', 'He reads from a copy that has not received the change yet', 'His browser is broken', 'The index is missing'], 1, 'How far behind is the copy?', 'The change is in the leader and on its way. Let a user read his own fresh changes from the leader for some seconds. A lost change would not appear later, and this one does.')
K.quiz('m', 'Final exam 9. A service calls another one that has become slow. All its threads wait, and it stops answering too. What belongs first into the design?', ['More threads', 'A time limit for each call, and a limit for how many may wait at once', 'A larger database', 'More detailed logs'], 1, 'How does slowness spread?', 'Without a time limit the slowness of one becomes the slowness of all. More threads fill up as well, only a little later.')
K.quiz('m', 'Final exam 10. You release a new version to 1 percent of the users first. What must you decide before?', ['The colour of the button', 'Which numbers you compare, and at which value you go back', 'Who writes the announcement', 'Nothing, the 1 percent will complain'], 1, 'The way back.', 'Without a limit that was fixed before, everybody will find reasons to wait a little longer. Most users do not complain, they leave.')
K.quiz('m', 'Final exam 11. Which question in the first minutes of a design round is worth most?', ['One whose answer would change the drawing', 'One that sounds experienced', 'Every question on a list, one after the other', 'None, begin to draw'], 0, 'The architect and the piano.', 'If two different answers lead to the same drawing, the question costs time and brings nothing. A whole list is tempting because it is safe, and it eats ten minutes.')
K.quiz('m', 'Final exam 12. An import from a partner ran without an error, and the sum is too small. What do you suspect first?', ['The partner has fewer orders', 'An answer with an error status was read as an empty page', 'The computer calculates wrongly', 'The network was too quick'], 1, 'The hasty client.', 'An error answer has no orders in it, and a loop that never looks at the status goes on or stops quietly. Compare the count with the partner, and look at each status.')
K.quiz('h', 'Final exam 13. Three servers agree by majority. The network separates one from the other two. What may the single one do?', ['Accept writes, since it is alive', 'Refuse writes, because it cannot reach a majority', 'Become the leader after one minute', 'Delete its data'], 1, 'Two of three.', 'If it accepted writes, both sides could decide differently. Time does not help, since the single one cannot know whether the others are dead or only unreachable.')
K.quiz('h', 'Final exam 14. A lock with a time limit of 10 seconds protects a file. The holder pauses for 15 seconds and then writes. What saves the file?', ['A longer time limit', 'A number that grows with each lock, which the storage checks at every write', 'A second lock', 'Better clocks'], 1, 'Who can notice that the holder is too late?', 'Only the storage sees the late write. If it refuses numbers smaller than the largest one it has seen, the old holder can do no damage. A longer limit makes the case rarer and does not remove it.')
K.quiz('h', 'Final exam 15. A seat must not be sold twice, and thousands press at the same moment. Which way is safest and simplest?', ['Read the seat, and if it is free, write it', 'One update that sets the buyer only where the seat is still free, and a look at how many rows changed', 'A message to all servers', 'Ask the user to wait'], 1, 'Look and take in one step.', 'The database carries out the update for one row in turn, so exactly one caller changes a row. In the first way another one can come between reading and writing.')
K.quiz('h', 'Final exam 16. Reports about use arrive up to 10 days late, and a bill must go out on the 4th. What do you do with later reports?', ['Throw them away', 'Change the bill that was sent', 'Put them on the next bill as a separate line that names their month', 'Wait until nothing comes any more'], 2, 'A sent bill stays as it is.', 'Every call is paid once, and the books of the customer stay valid. Waiting until nothing comes has no end, and throwing away loses money without a sound.')
K.quiz('h', 'Final exam 17. A column must be renamed while the shop stays open. Which order works?', ['Rename it, then deploy the new code', 'Deploy the new code, then rename it', 'Add the new column, write both, copy the old rows, read the new one, then remove the old one', 'Close the shop'], 2, 'Old and new code run at the same time.', 'During each deployment both versions of the code run. The first two orders break one of them. The long way has a working state after each step and a way back until the last one.')
K.quiz('h', 'Final exam 18. The average answer time is 80 milliseconds, and customers complain. What do you look at?', ['The average of last month', 'The slowest one percent, and which customers are in it', 'The number of servers', 'Nothing, 80 milliseconds are good'], 1, 'What does an average hide?', 'A page that makes thirty calls meets the slow one percent quite often, and large customers meet it more than others. The average can be fine all the time.')
K.quiz('x', 'Final exam 19. 90,000 customers have the same mail address in two systems that shall become one. What is the safest way?', ['Merge all accounts with the same address in one night', 'Ask each of them at the next login to prove both accounts, and connect the two with a link that can be removed', 'Delete the older account', 'Give all of them new addresses'], 1, 'Same address does not always mean same person.', 'Shared and passed on addresses would open the accounts of strangers. Proof from both sides removes the guess, and a link can be taken back while a merge cannot.')
K.quiz('x', 'Final exam 20. You are asked to design a system for 100 times your present load, and nobody can say where this number comes from. What is the strongest answer?', ['Design for it without a question', 'Refuse', 'Ask what would have to happen for it, design for the load that is likely within reach, show which part breaks first on the way, and name the sign at which you would take the next step', 'Choose the most scalable product'], 2, 'Let the design grow with a reason.', 'It takes the number seriously without paying for it today, and it says when to act. Building for 100 times at once costs money and time for a future that may not come. A flat refusal leaves the other person alone with his question.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'On your card you have 2, 1, 3, 1 and 2 points. How many of the 15 points are missing?', '6', 'Add the five rows.', ['2 + 1 + 3 + 1 + 2 = 9.', 'The best result is 5 × 3 = 15.', eq('15 − 9 = 6')], check=6)
K.calc('e', '60,000 forms arrive in the last 5 minutes before a deadline, evenly spread. How many is that in a second?', '200', 'Minutes to seconds.', ['5 minutes are 300 seconds.', 'Divide the forms by the seconds.', eq('60,000 / 300 = 200')], check=200)
K.calc('m', 'When the deadline strikes, 18,000 files wait for a check. 90 workers need 3 seconds for each file. After how many minutes is the line empty, if nothing more arrives?', '10', 'How many files do they manage in a second?', ['90 workers / 3 seconds = 30 files a second.', '18,000 / 30 = 600 seconds.', eq('600 / 60 = 10 minutes')], check=10)
K.calc('m', '40 servers report the use of 3,000 active customers, and each customer reaches every server. How many reports arrive in a second if each server reports every 60 seconds?', '2000', 'One report for each pair of server and customer.', ['40 × 3,000 = 120,000 pairs.', 'Each pair reports once in 60 seconds.', eq('120,000 / 60 = 2,000 a second')], check=2000)
K.calc('m', 'A fault sits in one of 1,000 changes of a program. Each test of a version tells you whether the fault is already in it. How many tests are enough when you halve each time?', '10', 'Powers of two.', ['After 9 tests you can tell 512 cases apart, which is too few.', 'After 10 tests 1,024.', eq('1,000 ≤ 1,024 = 2 to the power of 10')], check=10)
K.calc('h', '800,000 accounts shall move when their owners log in. In each month 30 percent of the accounts that are left come by. How many thousand are left after 3 months? Give the number of thousands.', '274.4', 'What remains each month is 70 percent.', ['After one month 560 thousand, after two 392 thousand.', 'After three 0.7 × 392.', eq('800 × 0.7 × 0.7 × 0.7 = 274.4 thousand, so without a date for the end this never becomes zero')], check=274.4)
K.calc('h', 'A partner gives pages of 50 orders and allows 2 requests a second. One request in ten fails and must be sent again, and assume that the second try works. How many seconds does it take to fetch 100,000 orders?', '1100', 'Pages, then requests, then seconds.', ['100,000 / 50 = 2,000 pages.', '200 of the first requests fail, so 2,200 requests in all.', eq('2,200 / 2 = 1,100 seconds, a little more than 18 minutes')], check=1100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('month', 'm', 'Close the month',
         '<p>Write <code>bills(reports, wait)</code>. Each report is a tuple: id, customer, month of use, calls, and how many days after the end of that month it arrived (0 if it came in time). The same id can appear several times, and only its first appearance counts. Reports that arrive at most <code>wait</code> days late go on the bill of their own month. Later ones go on the bill of the following month. Return a sorted list of lists <code>[customer, month of the bill, sum of calls]</code>.</p>',
         '''
def bills(reports, wait):
    # your code here
    return []
''', [('bills([("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3)', [['Kaya', 3, 500], ['Kaya', 4, 200]]),
      ('bills([("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3)', [['Kaya', 3, 500], ['Kaya', 4, 50], ['Ortiz', 3, 100]]),
      ('bills([("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0)', [['Kaya', 4, 570]]),
      ('bills([], 3)', [])],
         '''
def bills(reports, wait):
    seen, out = set(), {}
    for id_, customer, month, calls, late in reports:
        if id_ in seen:
            continue
        seen.add(id_)
        key = (customer, month if late <= wait else month + 1)
        out[key] = out.get(key, 0) + calls
    return sorted([customer, month, calls] for (customer, month), calls in out.items())
''', 'First throw out known ids. Then decide on which bill the report goes.', '<p>In the third test the late 500 calls of March stand on the bill of April, together with the 70 of April itself. A real bill would show them as two lines. The sum over all bills is always the sum over all different ids, and this is the sentence that you can check after each run.</p>')
K.assign('firstbad', 'm', 'The first bad version',
         '<p>Write <code>first_bad(n, is_bad)</code>. The versions 1 to n were released one after the other. From some version on all are bad. <code>is_bad(v)</code> tells you whether version v is bad, and each call is expensive. Return a pair: the first bad version, or 0 if none is bad, and the number of calls that you needed. In each step ask about the middle, <code>(low + high) // 2</code>, of the versions that can still be the first bad one, and count the case that none is bad as version n + 1.</p>',
         '''
def first_bad(n, is_bad):
    # your code here
    return 0, 0
''', [('first_bad(8, lambda v: v >= 6)', [6, 3]), ('first_bad(1000, lambda v: v >= 731)', [731, 10]), ('first_bad(8, lambda v: False)', [0, 3]), ('first_bad(8, lambda v: True)', [1, 4]), ('first_bad(1, lambda v: True)', [1, 1])],
         '''
def first_bad(n, is_bad):
    low, high, calls = 1, n + 1, 0
    while low < high:
        middle = (low + high) // 2
        calls += 1
        if is_bad(middle):
            high = middle
        else:
            low = middle + 1
    return (low if low <= n else 0), calls
''', 'Keep two borders: the first version that can still be the answer, and the last one.', '<p>If the middle is bad, the first bad one is the middle or lies before it. If it is good, it lies behind it. The case that none is bad is simply one more possible answer, and that is why 8 versions can need 4 questions, since there are 9 answers. The tool git bisect works on the history of a program in the same way.</p>')

K.must('The card', 'Task, numbers, design, depth, speaking. Practise the lowest row for a week.')
K.must('First try, then read', 'A solution that you have only read teaches you to recognise, not to find.')
K.must('A number decides', 'If a calculation changes nothing in the drawing, it was the wrong one.')
K.must('Name the loss', 'Say what your design loses, how much, and how you would notice that it grows.')
K.must('Read to the end', 'In a practical round the trouble stands on the second page: limits, repetitions, restarts.')
K.must('Make it small', 'See the bug, halve until one case is left, explain the whole difference, then write the test.')

T = K.topic(
    slug='sd-mock', topic='sd-mock', step=(3, 'The other rounds and the levels', 'sd-i3', 'Low level design, staff level work and full mock interviews.', 'Advanced to staff'),
    title='Mock interviews and the final exam', short='Mock interviews', badge='8.16', minutes=240,
    lead='Now the clock runs. You sit in six rounds: a design for junior and mid level, one for senior and one for staff, a small design in code, a program against a difficult API and a hunt for a bug. You hear what the candidates say minute by minute, and why we give each answer the points it gets. Then you score yourself, plan four weeks of practice and take a final exam over the whole subject.',
    desc='mock system design interview, system design interview practice, timed mock, rubric, score card, junior, mid level, senior, staff, usage metering design, billing system design, exam submission system, account merge, low level design library, API integration interview round, debugging interview round, pagination, rate limit, bisect, final exam',
    summary='Six full mock rounds with spoken answers at several levels, a score card with reasons, a practice plan and a final exam of twenty questions.',
    keywords=['mock interview', 'system design interview', 'rubric', 'billing', 'integration round', 'debugging', 'final exam', 'practice plan'],
    recap='<p>Try first, score five rows, repair the lowest one, and do the next round with a clock.</p>',
    added='2026-12-25')
