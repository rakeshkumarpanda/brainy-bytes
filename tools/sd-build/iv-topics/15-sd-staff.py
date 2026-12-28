# Interviews 8.15: staff level design. Checked against Michael Nygard, "Documenting Architecture Decisions" (15 November 2011),
# Jeff Bezos, letter to shareholders for 2015 (SEC filing), Dan McKinley, "Choose Boring Technology" (boringtechnology.club),
# Will Larson, "Staff archetypes" (staffeng.com) and "Migrations: the sole scalable fix to tech debt" (15 April 2018), the
# GitHub engineering post "Upgrading GitHub.com to MySQL 8.0" (December 2023) and the press release of the Financial Conduct
# Authority about TSB (20 December 2022). The ticket company, its teams, prices and weeks are an invented example. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, story, field, cfg, setup, lab, tmpl

chapter('sd-staff')
K = Kit()

K.code('adr', r'''
# Small check for a folder of decision records, to run on every change. The records are shortened to what the check needs.
records = [
    dict(no=1, title="Use PostgreSQL for orders", status="accepted", replaces=None, bad_news=True),
    dict(no=2, title="Send mails from the web server", status="superseded", replaces=None, bad_news=True),
    dict(no=3, title="Send mails through a queue", status="accepted", replaces=2, bad_news=True),
    dict(no=4, title="Keep sessions in Redis", status="accepted", replaces=None, bad_news=False),
    dict(no=6, title="One repository for all services", status="accepted", replaces=1, bad_news=True),
]

def problems(records):
    by_no = {r["no"]: r for r in records}
    found = []
    for want, r in enumerate(records, start=1):
        if want not in by_no:
            found.append(f"{want}: the number is missing. Was a record deleted?")
    for r in records:
        if not r["bad_news"]:
            found.append(f"{r['no']}: only good consequences are listed")
        old = by_no.get(r["replaces"])
        if old and old["status"] != "superseded":
            found.append(f"{r['no']} replaces {old['no']}, but {old['no']} still says {old['status']}")
    return found

for line in problems(records):
    print(line)
valid = [r["title"] for r in records if r["status"] == "accepted"]
print(len(valid), "decisions claim to be valid today")
''')
K.code('buy', r'''
# Build or buy, as money over time. All inputs are assumptions of the example. Change them, that is what the program is for.
PERSON_MONTH = 9_000                     # euros for one engineer and month, with everything around it

def build(months, people, first, care):  # people for the first months, then a part of a person for ever
    return [round(PERSON_MONTH * (people * min(m, first) + care * max(0, m - first))) for m in range(1, months + 1)]

def buy(months, fee, growth, connect):   # one person connects it, then a fee that grows with our use
    total, out = PERSON_MONTH * connect, []
    for m in range(months):
        total += fee * (1 + growth) ** (m // 12)
        out.append(round(total))
    return out

def crossing(a, b):                      # the first month in which building is cheaper in total
    return next((m for m, (x, y) in enumerate(zip(a, b), start=1) if x < y), None)

made = build(60, people=3, first=6, care=0.5)
for growth in (0.0, 0.5, 1.0):
    bought = buy(60, fee=4_000, growth=growth, connect=1)
    print(f"fee grows {growth:4.0%} a year: after 5 years built {made[-1]:>9,}  bought {bought[-1]:>9,}  building wins from month {crossing(made, bought)}")

late = build(60, people=3, first=9, care=1.0)
bought = buy(60, fee=4_000, growth=0.5, connect=1)
print(f"built late and with a full person of care: {late[-1]:,}, building wins from month {crossing(late, bought)}")
''', long=True)
K.code('plan', r'''
# Which work decides when the programme ends? Weeks and dependencies of the example.
work = {
    "agree on the design":   (3, []),
    "build the new login":   (8, ["agree on the design"]),
    "write the tool":        (5, ["agree on the design"]),
    "pilot with payments":   (4, ["build the new login"]),
    "move seven easy teams": (6, ["write the tool", "pilot with payments"]),
    "move the old app":      (9, ["pilot with payments"]),
    "switch off":            (2, ["move seven easy teams", "move the old app"]),
}

def plan(work):
    end, before = {}, {}
    for name, (weeks, needs) in work.items():          # the list is written so that needs come first
        last = max(needs, key=lambda n: end[n], default=None)
        before[name] = last
        end[name] = (end[last] if last else 0) + weeks
    path, name = [], max(end, key=end.get)
    while name:
        path.append(name)
        name = before[name]
    return max(end.values()), path[::-1]

weeks, path = plan(work)
print(weeks, "weeks:", " > ".join(path))
for name in work:
    changed = dict(work)
    changed[name] = (work[name][0] + 3, work[name][1])
    print(f"three weeks late: {name:22s} the end moves by {plan(changed)[0] - weeks}")
''', long=True)
K.code('ratchet', r'''
# A ratchet turns in one direction only. The number of old calls may fall and may never rise again.
allowed = {"shop": 14, "search": 6, "billing": 9}

def check(counted):
    ok = True
    for team, now in counted.items():
        limit = allowed.get(team, 0)
        if now > limit:
            ok = False
            print(f"  {team}: {now} old calls, allowed are {limit}. Use the new login instead.")
        elif now < limit:
            allowed[team] = now
            print(f"  {team}: {limit} down to {now}, and that is the new limit")
    return ok

changes = [
    ("shop moves five pages", {"shop": 9, "search": 6, "billing": 9}),
    ("search copies an old example", {"shop": 9, "search": 7, "billing": 9}),
    ("a new team starts with the old way", {"shop": 9, "search": 6, "billing": 9, "coupons": 1}),
    ("billing is finished", {"shop": 9, "search": 6, "billing": 0}),
    ("shop goes back a little", {"shop": 11, "search": 6, "billing": 0}),
]
for what, counted in changes:
    print(what)
    print("  merged" if check(counted) else "  stopped")
print("left:", sum(allowed.values()), "of 29")
''')

PROBLEM = '''A problem on half a page                     owner: ____________   date: __________

What happens       one sentence with a number, as somebody outside would notice it
Who is hurt        which users, which teams, how often
What it costs      hours, money or trust, with the way you counted it
Why now            what gets worse if we wait a year
What we do not know yet, and how we will find out in two weeks
What it is not     neighbouring problems that we leave alone'''

ADR = '''ADR 7: Send mails through a queue

Status         accepted, 3 March. Replaces ADR 2.

Context        The web server sends mails itself. On Monday the mail provider was slow for 40 minutes,
               and all buyers waited with it. We send about 30,000 mails a day. Nobody needs a mail
               within a second.

Decision       We will write each mail into a table of the order database, in the same transaction as
               the order. A worker reads the table and hands the mails to the provider.

Consequences   A slow provider no longer slows down the shop.
               Mails arrive some seconds later, and on a bad day hours later.
               A mail can be sent twice. We accept this for tickets and will look at it again for bills.
               One more process has to be watched. The shop team owns it.'''

BUYSHEET = '''Build or buy: __________________________      decided on: __________   look again on: __________

Is this why customers choose us?          yes / no, with one reason
What we need in the first year            three sentences, not a list of 80 features
Sum over 3 and 5 years, both ways         people x months x cost, fee x months, growth in between
The first year of care after building     who gets the call at night
If the seller stops or doubles the price  how we leave, how long it takes, what our data looks like then
What the seller will see                  which data of our customers, in which country
What we would build instead with the same people'''

MIGR = '''Migration: from ______________ to ______________       owner of the end: ______________

Why            what the old system costs each quarter, and what cannot be done until it is gone
Hardest first  the one or two teams whose case is most likely to break the plan
Way back       until which day a team can return, and what it loses if it does
Tool           what a team has to do by itself, in minutes
Closed door    from which day nothing new may start on the old system, and what stops it
Counting       one number for all to see: users of the old system, by team
The rest       who moves the teams that have no time, and in which weeks
Off            the day on which the old system is switched off, and who presses the button'''

REVIEW = '''Reviewing a design in 45 minutes

 5   Read the problem only. Say it in your own words. If you cannot, stop here and ask.
10   Read the rest once without writing.
10   Follow one request through the design, then one failure, then one change of a rule in two years.
10   Write down at most five points. Mark each one:
        must     I would not put my name under it with this open, because ...
        should   I expect trouble here, but it is your decision
        ask      I have not understood this, and somebody else will not either
        good     keep this, even if the rest changes
10   Say in one sentence what you would do now: go on, go on after two changes, or talk tomorrow.'''

REMIND = '''Problem: customers forget their concerts.
Solution: a new service called Reminder.
Every hour a job reads all tickets from the order database, looks for concerts that begin within 24
hours and sends a message to each buyer. When a message is sent, the job writes the ticket number
into Redis, so that nobody gets two.
We will use Kafka between the job and the sender, because later there may be more kinds of messages.
Expected load: 200,000 tickets a day.
Effort: three weeks.
We go live for all customers at once, because the feature is harmless.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('role', 'From the solution to the problem', f'''
<h3>The well and the village</h3>
<p>A village has a well, and the pump breaks once a month. A good mechanic is called and repairs it in an hour. A very good mechanic builds in a better valve, and now the pump breaks only twice a year. Then a third person comes. She walks through the village for two days and asks questions. She finds out that the pump breaks because the new bakery takes half of the water every morning at four o'clock, and that two more bakeries are planned. She does not touch the pump. She brings the bakers, the farmers and the mayor to one table, and at the end there is a tank on the hill that is filled at night.</p>
<p>The first mechanic solves the task he gets. The second solves it so well that it stays solved. The third one finds out which task it is. In many companies the levels of engineers follow this line, and the third one is often called staff engineer. The picture is unfair in one point. The third person must be able to repair a pump. If she cannot, nobody at the table will believe her when she says that the pump is not the problem.</p>
<h3>What changes at this level</h3>
<p>Until now every chapter began with a question that somebody else had asked. Design a chat. Design a feed. At staff level the question often reads like this: our releases have become slow, do something. Nobody says what slow means, which team is the cause, or whether it is a technical matter at all. The first piece of work is to turn this sentence into a problem that can be solved and measured.</p>
<p>Three things grow together with the level. The question becomes less clear. The time becomes longer, from weeks to years. And the number of people who must act becomes larger, while the number of people who must obey you stays at zero. A staff engineer usually has no team that has to follow orders. She needs reasons, numbers and trust, and most of them travel in writing, because she cannot sit in twelve meetings at once.</p>
<h3>A vague sentence, taken apart by hand</h3>
<p>We will use one invented company in the whole chapter. It sells concert tickets, and eighty engineers work there in twelve teams. The boss says that releases are slow. You ask for the times of the last month and get this. A change waits 2 hours for its tests, 20 hours for a review, 30 hours for the weekly release meeting, and then needs 1 hour to go live. Together 53 hours.</p>
<p>The first idea of the engineers was to make the tests quicker, since everybody complains about them. If the tests took no time at all, 51 of the 53 hours would remain. The release meeting is more than half. So you ask why there is a meeting. The answer is an accident two years ago, when a change to the ticket prices went live at the wrong time. Of the twelve teams, two touch prices. The other ten wait each week for a danger that they cannot cause.</p>
<p>Now the problem can be written down. Ten teams wait 30 hours for each change because of a rule that was made for two teams. The cure is to give the two teams a check of their own and to let the ten go without a meeting. Then their changes need 23 hours instead of 53. Not a single line of the test program became quicker. You have used no technique from this subject, and it may be the most useful thing that happened in the company that year.</p>
{tmpl('a problem on half a page', PROBLEM)}
<h3>Four ways of being useful</h3>
<p>Will Larson describes four kinds of people in such roles. The tech lead guides one team, or a few that work closely together, in how they approach their work and bring it to an end. The architect is responsible for the direction and quality of one critical area, for example everything that has to do with payments. The solver goes from one very hard problem to the next and leaves when it is under control. The right hand extends the attention of a leader of a large organisation and works with borrowed authority.</p>
<p>You do not need to choose one in an interview. The list helps you with something else. If you tell a story from your work, it shows you which kind of story it is, and what a listener will want to know. From a solver he wants to hear how you found the cause. From an architect he wants to hear how twelve teams came to follow one direction without being forced.</p>
{table(['', 'Senior', 'Staff'], [
    ['The question', 'is given: make this service hold ten times the load', 'must be found: why do we need ten times the load'],
    ['Time', 'weeks and months', 'quarters and years'],
    ['Reach', 'one team and its neighbours', 'many teams that do not report to you'],
    ['Good result', 'a system that works', 'several teams that make good decisions without you'],
    ['Typical failure', 'solves too much in one place', 'gives advice and never finishes anything']])}
<p>Read the table as a direction and not as a law, since every company draws the lines elsewhere, and some do not use these words. If you must decide what a question asks of you, look at the first row. When the number and the goal are given, solve it. When they are missing, finding them is the task.</p>
<h3>Under the surface: why a problem is hard to see</h3>
<p>Each team sees its own part and measures it. The test team knows that tests take two hours. The release manager knows that her meeting takes one hour. Nobody has the number 53, because it lies between the teams. Problems at this level nearly always live in such gaps. So the method is simple and a bit boring. Take one real thing, a change, an order or a complaint, and walk with it from the beginning to the end. Write down each wait. This is the same as following one request through a design, only that the boxes are now people.</p>
<h3>The price of the role</h3>
<p>Two days in the village are two days without a repaired pump. This work is slow to show results, and in a bad month you have nothing to show. If you write less code, you slowly lose the feeling for how hard things are. Many people in this role therefore keep a small part of the real work, for example the first difficult case of a migration, and we will see soon why just that one is a good choice.</p>
{field('a vague problem lands on your desk', [
    ['A leader says that the system must become modern', 'Ask what cannot be done today, and what it costs. Write it on half a page and let him correct it'],
    ['Two teams say that the other one is slow', 'Follow one real case through both and write down every wait with its time'],
    ['Everybody has already chosen a solution', 'Write down the problem it should solve, and ask what number will be different afterwards'],
    ['There is no number at all', 'Count by hand for one week. Twenty cases on paper are better than a feeling']])}
<h3>A wrong belief about the title</h3>
<p>Many people think that staff level means knowing more technology, so that they answer each question with a larger system. But look at the release example. The larger system would have been a new platform for tests, half a year of work for 2 of 53 hours. At this level the most valuable sentence is quite often: we do not need to build this.</p>
<p>So the first question of this chapter is always what the problem is, how you know, and who agrees. As soon as this is clear, somebody has to decide something, and the next lesson shows how a decision survives longer than the memory of those who took it.</p>
{see('system-design', 'sd-requirements', 'Requirements and trade-offs', 'How to turn a wish into numbers, for one system instead of a whole company.')}
''', kw=['staff engineer', 'senior vs staff', 'problem statement', 'archetypes', 'influence without authority', 'scope'])

K.lesson('write', 'Decisions that can be read later', f'''
<h3>The wall in the old house</h3>
<p>You buy an old house, and in the middle of the kitchen stands a thick wall. It is ugly. Perhaps it carries the roof, and perhaps a former owner only wanted to hide the stove from his guests. Nobody wrote it down. Now you can leave the wall alone for ever out of fear, or take a hammer and hope. If there were a single sheet of paper in a drawer, saying &ldquo;1974, built because the beam above is cracked&rdquo;, you would know what to do.</p>
<p>Software is full of such walls. The strange waiting time of 40 seconds, the second database, the rule that nobody may delete a customer. Michael Nygard described the two bad ways out in 2011. A new person can accept the old decision blindly, or change it blindly. Both are dangerous, and the reason is the same: the why is missing. A house differs from software in one way that makes it worse for us. A wall is visible. The decision to have no wall is not.</p>
<h3>One sheet for each decision</h3>
<p>Nygard's proposal is called an architecture decision record, or ADR. It is a short text of one or two pages for one decision, kept next to the code, with a number that is never used again. It has five parts. The title. The status, which says whether it is proposed, accepted, deprecated or replaced by a later one. The context, which describes the forces at that time in neutral words. The decision, written as a full sentence that begins with &ldquo;We will&rdquo;. And the consequences, all of them, the good ones and the bad ones.</p>
{tmpl('a decision record, filled in', ADR)}
<p>Notice what the sheet does not contain. It has no diagram of the whole system and no chapter about the history of mail. The most valuable lines are the last three, because they say what we have paid. Two years later somebody will complain that a mail came twice. He finds record 7 and sees that this was known and accepted for tickets, and that bills were left open. He can now decide something new without starting from zero.</p>
<p>An old record is never rewritten. If a decision changes, a new record is added, and the old one gets the status &ldquo;superseded by&rdquo; with the number of the new one. This is the same idea as in the ledger of the payment case, where a mistake is corrected by a new line. The past stays readable.</p>
<h3>A design document is something else</h3>
<p>In the chapter on the interview method you have met the design document. It is written before the work, it explores several ways, and it invites others to disagree. The ADR is written when the discussion is over. It is the receipt. A large design document may lead to four or five records. A small decision may have a record and no document at all. If you have time for only one of them, write the record, because the discussion helps today and the reason helps for years.</p>
<h3>Doors that open in both directions</h3>
<p>If every decision went through a document and a review, the company would stand still. So we need a rule for how much care a decision deserves. In his letter to shareholders for 2015, Jeff Bezos described two kinds. Some decisions are like doors that open in one direction only. If you do not like what you see behind them, you cannot come back. These need care, and many people. Most decisions are doors that open in both directions, and there you can simply walk back. He warns that large organisations tend to use the heavy process for both kinds, and names what follows: slowness, fear of risk and too few experiments.</p>
<p>In the animation six decisions wait. A long review takes 15 days and finds a mistake. A quick decision takes one day and finds nothing. These numbers are ours and simplified, since no review finds everything. First let all six go through the long review, then let all go quickly with a mistake at number 3, and then sort them by the kind of door.</p>
{viz('sdstfdoor')}
<p>With the long review for all, the team spent 90 days, and there was not even a mistake to be found. The colour of a button waited as long as a contract for three years. When everything was decided quickly, the six decisions took 6 days, but the form of the customer number was wrong. By then it was printed on tickets and stored by partners, and taking it back cost 120 days, 126 in all. Sorted by the kind of door, four small decisions took a day each and two large ones 15 days each, 34 together, and the mistake was found on paper.</p>
<h3>How to tell which door it is</h3>
<p>Ask what it would take to return after one year. Not what it takes tomorrow, since tomorrow everything is easy. A library that is used in one corner can be replaced in some days. A number that has left the house, on paper or in the systems of others, cannot be called back. Data that has been deleted is gone. In general the doors that close behind you have to do with data, with promises to people outside, with contracts, and with the way teams are cut.</p>
<p>The best answer to a one way door is often to build a second handle. Give partners a customer number that means nothing and keep the real one inside. Now you can change the inner one later. Put the new system next to the old one and let both run for some weeks. This costs something, and it turns a decision that needs ten people into one that needs two.</p>
<h3>Keeping the drawer in order</h3>
<p>Records are only useful if they are true. A drawer with forty sheets, of which nine are outdated and nobody knows which, is worse than no drawer, because people trust it. Since the records are plain files next to the code, a small program can look after them with each change. Here is one with five records and three faults. Try to find the faults in the list before you read the output.</p>
{run('adr')}
<p>The first line says that number 5 is missing. Somebody has deleted a record that he found embarrassing, and with it the reason for something. The second line is my favourite. Record 4 lists only good consequences. A decision without a price is an advertisement, and the check asks for one honest sentence. The third line finds a contradiction: record 6 replaces record 1, and record 1 still claims to be valid. The last line shows the damage, since four decisions claim to be valid today and one of them is not. If you set the status of record 1 to superseded, one complaint disappears and the count falls to 3.</p>
<h3>What this costs, and when to leave it</h3>
<p>A good record takes half an hour. For a decision that you will take back next week, that is too much. Write one if the answer to one of these is yes: would a new colleague ask why, did two sensible people disagree, or is the door hard to open again. For our company with twelve teams this may be one record in two weeks for each team. If you see ten in a week, they are being used as minutes of meetings.</p>
<p>It is a common belief that good code explains itself and needs no such paper. Good code explains what it does and how. It cannot explain what was tried and thrown away, or that a cheaper way was refused because of a law. The code shows the wall. The record tells about the beam.</p>
<p>What you can take with you is a pair of habits. Before a decision, ask how you would come back. After it, write down in five minutes why, and what you have paid.</p>
{see('system-design', 'sd-interview-method', 'The interview method and the design doc', 'The design document that comes before the decision, with a template.')}
''', kw=['ADR', 'architecture decision record', 'one way door', 'two way door', 'reversible decisions', 'design doc', 'superseded'])

K.lesson('buy', 'Build it, rent it, or leave it', f'''
<h3>Baking your own bread</h3>
<p>A restaurant thinks about its bread. The baker down the street delivers it for 60 euros a day. The cook says that he can bake it for 15 euros of flour. That sounds like an easy decision. Then somebody asks who gets up at four, what happens when he is ill, and who buys the second oven. After a year the bread costs more than before and is a little worse. But there is another restaurant in the same street, and people drive 50 kilometres for its bread. This one must not buy it from anybody.</p>
<p>Build or buy is this question for software. Shall we write our own login, our own search, our own system for sending mails, or pay a company for it. The flour is the time of the first version. The person who gets up at four is the care that begins afterwards. The picture is missing one thing. If you change the baker, tomorrow's bread comes from another one. If you change the seller of your login, millions of users have to come along.</p>
<h3>Three questions before the price</h3>
<p>The first question is whether customers choose you because of this thing. The ticket company is chosen because it has the concerts, because the queue is fair and because the site stays up at ten o'clock when the sale begins. Nobody buys a ticket there because of the way it sends mails. The fair queue is the bread for which people drive 50 kilometres. The mails are the other bread.</p>
<p>The second question is whether your need is ordinary. Thousands of companies need a login, a calendar and a way to take card payments. A seller who does nothing else has met cases of which you will dream at night. If your need is really strange, for example a hall in which each seat has three different prices, you will bend the bought product until it breaks.</p>
<p>The third question is what you would do with the same people instead. Three engineers for six months are eighteen months of work. If they build a mail system, they do not build the queue. This is called opportunity cost, the price of the thing that you leave out, and it never appears on a bill.</p>
<h3>The sum by hand</h3>
<p>Now the money. We take 9,000 euros for an engineer and month in our example. Building the mail system needs 3 people for 6 months. That is 18 × 9,000 = 162,000. After that somebody must look after it for half of his time, which is 4,500 a month. The rented service costs one month of work for the connection, 9,000, and then a fee of 4,000 a month. We expect to send more every year, so let the fee grow by half each year.</p>
<p>After one year building has cost 162,000 + 6 × 4,500 = 189,000, and renting 9,000 + 48,000 = 57,000. After three years it is 162,000 + 30 × 4,500 = 297,000 against 9,000 + 48,000 + 72,000 + 108,000 = 237,000. In the fourth year the fee is 13,500 a month, which is 9,000 more than the care. The gap of 60,000 is closed in 7 months, so building wins from month 43. See how the two lines come together.</p>
{viz('sdstfbuy')}
<p>The two curves have different shapes. The built one climbs steeply and then becomes nearly flat. The rented one begins low and bends upwards. The question is only whether they meet within the time that you care about. Now press the second suggestion, in which building takes 9 months instead of 6 and needs a whole person afterwards. The lines do not meet in five years at all. Two small and very ordinary mistakes in the plan have turned the answer around.</p>
{run('buy')}
<p>The program prints the same for several cases. If our use does not grow, the rented one costs 249,000 in five years and the built one 405,000, and building never wins. With growth of 50 percent it wins from month 43, with 100 percent from month 32. In the last line, late and with a full person of care, building costs 702,000 and loses again. The lesson is not a month. The lesson is that growth and care decide, and that these are exactly the two numbers which proposals like to leave out. So write a range, and say which number would change your mind.</p>
<h3>Boring on purpose</h3>
<p>There is a relative of this question inside the house: which technology to take. Dan McKinley has a picture for it that many teams use. Imagine that a company has only a few innovation tokens, perhaps three. Each time you choose something new and unknown, you pay one. If you spend one on a new database, one on a new language and one on a new way of running servers, nothing is left for the product that customers should love.</p>
<p>Boring here does not mean bad. It means that people know how it breaks. With an old database there are things that you do not know, but you know what they are. With a new one there are things of which you do not even know that you do not know them. And each further technology must be watched, repaired and taught to new colleagues for years. So before you add one, ask how you would solve the problem with what is already there. Often it is a little ugly and entirely sufficient.</p>
<h3>Under the surface: what binds you</h3>
<p>The fee is the visible part of the price. The invisible part is the way out. After three years your templates are written in the language of the seller, your data has the shape of his tables, and twenty places in your code call his library by name. When he doubles the price, he knows this as well as you do.</p>
<p>You can reduce it with a means that you know from the chapter on patterns. Put a small promise of your own in between, with the three calls you really need, and one adapter behind it. Export your data every month and try once whether you can read it. Do not go further than that. A layer that could work with five sellers at once is a product of its own, and you will use one of them.</p>
{table(['The thing is', 'Rather', 'Because'], [
    ['why customers come to you', 'build', 'your advantage must not be for sale to your neighbour'],
    ['needed by everybody in the same way', 'rent or use open source', 'others have already met the strange cases'],
    ['ordinary today, special in a year perhaps', 'rent behind a small promise of your own', 'you buy time and learn what you really need'],
    ['full of data that must not leave the house', 'run open source yourself, or build a small one', 'the seller sees what you send him'],
    ['not needed by anybody who can be named', 'leave it', 'this is the cheapest line in the table']])}
<p>To choose in words, start with the last row and go upwards. First ask whether you need it at all. Then ask whether your data may leave the house. Then whether you can wait with the decision, by renting for a year. Only what survives these questions and brings customers to you deserves eighteen months of work.</p>
<h3>The belief that built things are free</h3>
<p>The sentence &ldquo;we can do that ourselves in two weeks&rdquo; is often true. The first version really takes two weeks. The wrong belief is that this is the price. After the two weeks come the retries, the unsubscribed people, the strange letters in Turkish names, the day on which the provider blocks you, and the colleague who wrote it and leaves. The opposite belief is just as wrong. A rented service does not run by itself either. Somebody must watch it, know its limits and answer when it is down, and the customer will call you and not the seller.</p>
<p>So the way to remember it is this. Count the years and not the weeks, build what people come for, and buy time with everything else.</p>
{see('system-design', 'sd-compute-cost', 'Compute choices and cost', 'How the running costs of a system are calculated from its load.')}
''', kw=['build vs buy', 'total cost of ownership', 'opportunity cost', 'vendor lock-in', 'innovation tokens', 'boring technology', 'SaaS'])

K.lesson('migr', 'Migrations that come to an end', f'''
<h3>Moving with twelve families</h3>
<p>Twelve families live in an old house, and next door a better one is ready. If everybody moved on Saturday, the old one could be closed on Sunday. But the Schmidts have a piano, Mrs. Aydin works at night, and one flat has been let to somebody who arrived last week. After half a year ten families live in the new house. The old one is still heated, its roof is still repaired, and the caretaker looks after two houses for the rent of one.</p>
<p>This is a migration in a company, from an old system to a new one. The heating is the cost of the old system, and it does not fall when ten of twelve have moved. It falls when the last one has moved. In one respect the picture is too kind. The families know that they are moving. In a company, a team often hears of it in a mail that starts with &ldquo;please note&rdquo;.</p>
<h3>Why companies need them so often</h3>
<p>Whoever grows must exchange parts that were right for a smaller size. The technical side, copying data while the shop is open and moving readers and writers one after the other, was the topic of the chapter on data migrations. Here we look at the other side: twelve teams, each with plans of its own, and nobody who can give them orders. Will Larson, who has led many such programmes, calls them the only way to deal with technical debt that still works when a company grows, and divides them into three parts.</p>
<h3>Take out the risk, then make it easy, then finish</h3>
<p><b>Take out the risk.</b> Write the design, and then do not begin with the easy teams. Go to the one or two whose case is the hardest, sit with them and move them. If the new system cannot carry the payments team, you want to know it in week four and not in month fourteen. It feels wrong, since the first success comes later. But an easy success proves nothing about the piano.</p>
<p><b>Make it easy.</b> Most of the remaining cases are alike. Before you ask eleven teams to do the same work by hand, write a tool that does it. The tool should change the code, open the proposal for the change and show whether it worked, and a team should be able to go back by itself. Two months of work on a tool look slow in the report. They replace the evenings of eleven teams.</p>
<p><b>Finish.</b> This is the part that is easily forgotten. The first step is to stop the bleeding, which means that nobody may start with the old system any more. The second is to show each team what is left, with its name next to the number. The third is to do the rest yourself. The last teams have no time, or they have an application that nobody understands any more. Asking them a fifth time will not help. Go there and do it.</p>
<h3>The same twelve teams, three plans</h3>
<p>In the animation twelve teams use an old login system, and two of them are hard cases. In the first plan nothing is closed, everyone moves by hand and the hard ones get a mail. Each quarter with both systems costs the work of two engineers, which is 2 × 3 = 6 months of work.</p>
{viz('sdstfmigr')}
<p>In the first plan two teams move in each quarter and one new team starts on the old system, because nobody has told it not to. After three years, twelve quarters, there are still teams on the old system, and 72 months of work went into keeping it alive. In the second plan the door is closed and there is a tool. For two quarters nothing moves, which makes everybody nervous. Then ten teams move in two quarters. But the two hard ones remain, and at the end the bill is the same 72. In the third plan somebody helps the hard teams, one in each quarter, and after 4 quarters the old system is off, for 24 months of work.</p>
<p>So the tool and the closed door alone did not save anything. The saving came on the day of switching off. Say it like this to the people who pay, because they often want to stop at ninety percent and give the people something more exciting to do.</p>
<h3>A ratchet instead of a mail</h3>
<p>The strongest means against new users of the old system is a small check that runs with each change. A ratchet is a wheel that turns in one direction only, like the one on a bicycle. For each team we write down how many old calls it still has. The number may fall, and then the lower number becomes the new limit. It may never rise.</p>
{run('ratchet')}
<p>The shop team moves five pages, its count falls from 14 to 9, and 9 is the new limit. The search team copies an old example, and the check stops it and says what to do instead. The team for coupons is new and has no old calls allowed at all, so it cannot even begin with the old way. Billing goes to zero. When the shop tries to go back to 11, it is stopped, although 11 is less than the 14 at the beginning. In the end 15 of 29 calls are left. Change the last line of the changes to 9 for the shop, and the change is merged.</p>
<p>The beauty of the ratchet is that nobody has to be told off. The machine speaks on the day when the mistake is made, to the person who makes it, and the mistake is still one line long.</p>
{story('When the platform was not ready', 'April 2018, fined on 20 December 2022', '<p>The British bank TSB moved its customers to a new platform in April 2018. The Financial Conduct Authority writes that the data itself was moved successfully, but that the platform immediately had technical failures. All branches and a significant part of the 5.2 million customers were affected, and normal business was reached again only in December 2018. The bank paid 32.7 million pounds to customers who had suffered harm. Together the two authorities fined it 48.65 million pounds, because it had not organised and controlled the migration adequately, and had not managed the risks that came with its critical supplier.</p>', 'https://www.fca.org.uk/news/press-releases/tsb-fined-48m-operational-resilience-failings')}
<p>Compare this with a migration that went well. GitHub described in December 2023 how it moved more than 1,200 database hosts to a new version of MySQL. The preparation began in July 2022 and the whole work took over a year. They moved copies first and one after the other, kept servers with the old version ready so that they could go back, and removed those only after at least one full day of normal traffic. And still some queries failed in production which had passed all tests. The plan did not assume that everything would work. It assumed that something would not, and kept the way back open.</p>
<h3>The way back has an end</h3>
<p>Each plan needs a sentence about the way back, and a date for it. As long as the old system receives every change as well, a team can return in minutes. That costs double work each day. On some day you stop writing to the old one, and from then on returning means losing what has happened since. This is a one way door. Give it a day, a name and a review of its own, and never pass through it on a Friday.</p>
{tmpl('a migration programme on one page', MIGR)}
<h3>What people get wrong</h3>
<p>The usual belief is that a migration is finished when the new system is ready. In truth that is the day on which it begins. And many believe that it is a technical project with a bit of communication. In our three plans the new system was the same each time. What differed was the closed door, the tool and the help for the last two.</p>
<p>Keep one sentence from this lesson. The gain of a migration comes on the day when the old system is switched off, and before this day you have only paid.</p>
{see('system-design', 'sd-data-migrations', 'Data migrations', 'Copying and switching data while the shop stays open, with real databases.')}
''', kw=['migration', 'technical debt', 'ratchet', 'long tail', 'rollback', 'TSB', 'GitHub MySQL', 'deprecation'])

K.lesson('review', 'Reviewing the design of others', f'''
<h3>The second climber</h3>
<p>Before two climbers start, each checks the knot of the other. It takes ten seconds. Nobody is offended, and nobody says that he has tied this knot a thousand times. The second climber does not explain how he would have climbed the wall. He looks at the knot, because this is the point at which a fault is deadly, and because the one who has tied it sees what he wanted to tie and not what he tied.</p>
<p>A design review is this look at the knot. The author has lived with his design for weeks and no longer sees what is missing. You come from outside and see it, if you know where to look. The comparison has a limit. A knot is right or wrong. A design is a set of prices, and you may only disagree about which price is worth paying.</p>
<h3>What a poor review looks like</h3>
<p>There are two kinds. In the first, eleven people write 64 comments. Forty are about names, ten ask why another database was not used, and one says in the middle that a customer could be charged twice. The author works through the list from the top and reaches that one on Thursday, tired. In the second kind there is one comment: looks good to me. It was written after four minutes.</p>
<p>Both cost trust. The purpose of a review is to find the few points that would be expensive later, and to help the author to become better. For that you need an order in which you read, and a way to say how serious something is.</p>
<h3>Read the problem, then walk</h3>
<p>Begin with the problem and stop there. If you cannot say in your own words what hurts and how one will see that it is better, everything that follows is an opinion. Then read the rest once without writing. Then walk three times. Once with an ordinary request, from the first box to the last. Once with a failure, for example that the second box answers after 30 seconds. And once with the future, a change of a rule that will come in two years. These walks find more than any checklist, because most faults lie between the boxes and not in them.</p>
{tmpl('a review in 45 minutes', REVIEW)}
<h3>A design with faults, read together</h3>
<p>Here is a short design from our ticket company. Read it slowly and make your own notes before you go on.</p>
{cfg('the design to review: reminders before a concert', REMIND, None, 'text')}
<p><b>The problem.</b> It says that customers forget concerts. How many is not said, and nobody will know whether the feature helped. The question to the author is what share of tickets is not used today, and how much less would be a success. If only one in a hundred is unused, and half of these people were ill, three weeks may be better spent elsewhere.</p>
<p><b>The ordinary request.</b> A job reads all tickets every hour. If the company sells 200,000 a day and keeps them for two years, the table has 200,000 × 730 = 146 million rows. Reading them 24 times a day to find a few is a heavy load on the database that must also sell tickets. An index on the time of the concert, and a question only for the coming day, makes it a small query. This is not a matter of taste. At ten o'clock, when a sale begins, the shop would suffer from its own reminders.</p>
<p><b>The failure.</b> The job sends the message and then writes to Redis. If it stops between the two, the next run sends it again. If it wrote first and stopped then, the message would never be sent. You know this from the chapter on delivery guarantees. One of the two must be chosen, and here a second message is annoying while a missing one is the problem itself. So send at least once, and give the message a key by which the sender recognises repetitions. And if Redis loses its memory, everybody gets a second message at the same time. The database already exists and is the right place for this small note.</p>
<p><b>The future.</b> Kafka is there because there may be more kinds of messages. 200,000 messages a day are 200,000 / 86,400, a little more than 2 each second. A table in the existing database can do that easily. Kafka would be an innovation token, and three weeks of effort do not contain the learning. The honest sentence is: add it when a second kind of message really comes.</p>
<p><b>The start.</b> The feature is called harmless and goes to all at once. A fault that sends 24 messages to 200,000 people is not harmless. The message cannot be called back, so sending is a one way door for each person. Begin with one city, and put a limit on messages for each person and day.</p>
<h3>Say it so that it can be heard</h3>
<p>We have about nine remarks. Bring them down to the few that matter, and mark how serious each is. Compare two ways to write the same point. &ldquo;This will obviously kill the database. Why is there no index?&rdquo; And: &ldquo;Must. The job reads about 146 million rows each hour from the database that also sells tickets. I expect trouble at ten o'clock. A query for the next 24 hours with an index on the start time would read only what we need. Have I missed a reason why it must read all?&rdquo;</p>
<p>The second one is longer and does four things. It says how serious it is. It shows a number that the author can check. It offers a way without demanding it. And it leaves a real place for the author to be right, since he knows things that you do not. The word obviously does nothing except make the other person small.</p>
<p>Two more habits help. Say once what is good, and be exact about it, so that it survives the next version. Here it is the idea of the note that prevents a second message, which many beginners forget. And finish with a clear sentence: with the query and the order of sending changed I would agree, the rest is your decision. An author who does not know whether he may go on will ask three more people.</p>
{field('reviews in daily life', [
    ['There are 60 comments and the author is lost', 'Meet for half an hour, sort them into must, should and ask, and delete the rest together'],
    ['Two reviewers want opposite things', 'Let each write what would have to be true for the other to be right. Often one number decides'],
    ['The author defends each line', 'Go back to the problem and walk through a failure together. The design answers, not you'],
    ['You are the most senior person in the room', 'Speak last. After your opinion nobody tells you what he really thinks']])}
<h3>What a review cannot do</h3>
<p>A review costs an hour for each reader and some days of waiting for the author. For a two way door this is too much. It also cannot find what is not written. If the document does not mention that a partner needs the data by six in the morning, the best reader will not see it. That is why you invite the person who gets the call at night, and not only the most famous engineer.</p>
<p>A widespread belief is that a good reviewer finds many faults. A good reviewer finds the two that matter, and a very good one leaves behind an author who will not make them next time. You know that a review was good when the author thanks you and means it.</p>
''', kw=['design review', 'comments', 'code review tone', 'must should ask', 'failure walk', 'at least once', 'reviewer'])

K.lesson('round', 'Many teams, one end, and the staff interview', f'''
<h3>The conductor makes no sound</h3>
<p>In an orchestra of eighty people one person plays nothing. The violins know their part better than he does. What he knows is who comes in when, and what happens if the horns are half a second late. If he does his work badly, eighty good musicians produce noise. If he does it well, people talk about the violins.</p>
<p>A programme across many teams is similar. Each team knows its part. Somebody must know the order, the places where one waits for another, and the one delay that matters. There is a difference that you should not forget. The musicians have come in order to play this piece tonight. Your twelve teams have their own pieces, and yours is the third on their list.</p>
<h3>The chain that decides the end</h3>
<p>Let us return to the login that all teams must move to. There are seven pieces of work. Agree on the design, 3 weeks. Then two things can run side by side: build the new login, 8 weeks, and write the tool, 5 weeks. After the new login comes the pilot with the payments team, 4 weeks. When tool and pilot are ready, the easy teams move, 6 weeks. The old application needs only the pilot, and takes 9. When both are done, the old login is switched off, 2 weeks.</p>
<p>All pieces together are 37 weeks. Because some run side by side, the programme needs less. Follow the longest chain by hand: 3 + 8 + 4 + 9 + 2 = 26. This chain is called the critical path. A delay on it moves the end. A delay elsewhere is first swallowed by spare time. Make one piece late in the animation and look at what the last bar does.</p>
{viz('sdstfplan')}
<p>When the tool was three weeks late, nothing happened to the end, because it still had to wait for the pilot. When the pilot was three weeks late, the end moved by three. And when the easy teams were nine weeks late, the end moved by six, because three weeks were swallowed and then this chain became the longest. That last case is worth remembering. The chain can change, so you calculate it again each week.</p>
{run('plan')}
<p>The program tests each piece in turn with three weeks of delay. For the tool and for the easy teams the end moves by 0, for the five others by 3. So if you have one hour this week, spend it with the team that builds the login, and not with the team that sends the loudest messages. If you change the 9 weeks of the old application to 5, the path goes through the easy teams instead, and the programme ends in week 23.</p>
<h3>Getting teams to agree without power</h3>
<p>The plan is the easy half. For the other half there are a few habits that work, and none of them is a trick. Talk to each of the most affected people alone before the large meeting, and change your text because of what they say. When the meeting comes, nobody should hear the idea for the first time. This takes a week and saves a month.</p>
<p>Give before you ask. The payments team has no reason to be the first to move. If you say that you will come for four weeks and do half of the work, and that afterwards they are rid of the nightly restart, there is a reason. And write down who decides. A document in which eleven people must agree has given eleven people a veto. It is better to say that Asha decides, after she has heard these five, and that she will do it on the 14th.</p>
<p>When two teams cannot agree, do not look for the middle. The middle of two designs is often worse than both. Go back to the problem, find the one number or fact about which they really differ, and find it out together. If it is a question of values and not of facts, such as speed against safety, carry it to the person who answers for both, with both views written fairly. This is not a defeat. It is quicker than three months of friendly silence.</p>
<h3>How a staff interview differs</h3>
<p>In a design round at this level the question can sound the same as for everybody: design a system that reminds people of their concerts. What changes is what a listener can hear in your answer. Here are parts of two answers. The words are ours, and so is the judgement. We know of no company that has published such a comparison.</p>
<p><b>The interviewer</b> says: our teams all send their own mails, and customers complain that they get too many. Design something better.</p>
<p><b>A senior answer.</b> &ldquo;I would build one central service for messages. Each team sends an event. The service checks the wishes of the customer, limits the number of messages for each day, and sends them. I need a queue, a table for wishes, and workers. At 2 million messages a day this is about 23 a second, so one database is enough.&rdquo; Then a clean design follows, with retries and keys against repetition. This is a good answer. It is correct, it has numbers, and it solves the task that was given.</p>
<p><b>A staff answer.</b> &ldquo;Before I draw it, let me check the problem. Do they complain about the number, or about messages they do not want? If I could see one table, it would be messages by team against complaints. I suspect that two or three teams cause most of it.&rdquo; The interviewer says that she may assume this. &ldquo;Then there is something we can do this month: a daily limit in the library that all teams already use. It is a small change, and it can be taken back. The central service is the second step, and its hard part is not the queue. It is that twelve teams must give up their own way of sending. So I would design it around the move. I begin with the team that sends the bills, because its messages must never be lost, and if it works for them it works for all. From that day on nobody starts a new way of sending. I would rent the last part, the delivery, since nobody chooses us because of it. And I would call it a success if complaints fall by half within two quarters, and not when the service is live.&rdquo;</p>
<p>Then she draws nearly the same boxes as the first candidate, and she must be able to. If the interviewer asks how a repeated message is recognised, an answer about people and quarters does not help. The difference is that she has asked whether it is the right task, has found something quick, has planned the way of twelve teams, has said what not to build, and has named the number by which one will see the end.</p>
{versus('The same question, two answers', ['', 'Senior', 'Staff'], [
    ['Begins with', 'requirements and load', 'whether this is the problem, and how one would know'],
    ['First delivery', 'the new service', 'a small limit this month, then the service'],
    ['Hard part', 'repetition and failures', 'also the move of twelve teams'],
    ['Decisions', 'which database', 'also what is rented, and what is not built'],
    ['Success', 'the service holds the load', 'complaints fall by half']],
    'The staff answer contains the senior answer. Without the technical half it would only be a speech.')}
<p>In words: if you prepare for this level, do not learn more boxes. Take the designs you know and add four sentences to each. What the real problem might be, what can be done in a month, how people get from the old to the new, and what number shows that it worked.</p>
<h3>The question about your past</h3>
<p>Nearly always somebody will ask you to tell about a large piece of work. Tell it in this order: what hurt, with a number, what made it hard, what you decided and what you gave up for it, how others came along, and what you would do differently. Say I where it was you and we where it was the team. The part about what you would do differently is not a trap. A person who has led something large and regrets nothing has not looked.</p>
{ladder(
    '<p>Solve the given task well, ask when something is unclear, and write down why you chose your way.</p>',
    '<p>Turn a wish into requirements and numbers, name two ways and the price of each, and write a record for decisions that are hard to take back.</p>',
    '<p>Own a system over years: its running costs, its failures, its next migration. Review the designs of others so that they become better.</p>',
    '<p>Find the problem behind the request, say what not to build, plan the way for many teams, name the longest chain, and measure success outside of the system.</p>')}
{grow('Write a decision record for something you decided last week, with one honest bad consequence.', 'Take a build or buy decision of your team, calculate it for five years and show which number turns it around.', 'Write a one page plan for a migration across several teams, with the closed door, the way back and the day of switching off.')}
<h3>What this work costs</h3>
<p>Plans, talks and documents take the time of many people. A programme for two teams needs a conversation and not a programme. Many people believe that influence comes from the title. In practice it comes from having been right in small things, from having helped, and from having said openly when you were wrong. The title opens the door of the meeting, and what happens inside is up to you.</p>
<p>Take one thing along into the mock interviews. At every level the interviewer listens for reasons. The higher the level, the further away from the code the first reason lies, and the more surely you must still be able to walk all the way back to it.</p>
{setup('Keeping decision records in a repository', [
    ('Every system', 'Create the folder <code>docs/adr</code> next to the code and one file for each decision, for example <code>0007-mails-through-a-queue.md</code>.'),
    ('The first record', 'Number 1 says that you will use decision records. Then a new colleague finds the rules in the same place.'),
    ('The check', 'Run the small program from this chapter with each change, in the same place where your tests run. It needs only Python 3.')])}
{lab('A programme for a real system', 'Choose a system that you know, at work, in a club or in open source, with one part that everybody would like to replace. Write the problem on half a page, with a number that you counted yourself. Write two decision records. List the pieces of work with weeks and dependencies, put them into the program and find the longest chain. Then write the review of your own plan from the view of the team that has the least time, with at most five points. Give both texts to a friend and ask which one was easier to understand.')}
{see('system-design', 'sd-microservices', 'Monolith, modules and microservices', 'How the cut between teams and the cut between systems follow each other.')}
''', kw=['critical path', 'dependencies', 'alignment', 'staff interview', 'influence', 'behavioural questions', 'program management'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The problem first</b>: follow one real case through all teams, count every wait, and write the problem on half a page.',
    '<b>Decisions</b>: decide quickly what can be taken back, slowly what cannot, and leave a record with the price you paid.',
    '<b>Build or buy</b>: add up years, with care and growth. Build what customers come for.',
    '<b>Migrations</b>: hardest case first, then a tool, then a closed door and help for the last ones. The gain comes when the old system is off.',
    '<b>Reviews</b>: read the problem, walk through a request, a failure and the future, and say at most five things with their weight.',
    '<b>Programmes</b>: the longest chain decides the end, and agreement is built before the meeting.'],
    'Next: Mock interviews, where all of this is played through with a clock.')}
{files('Two tasks: find the end of a programme with its longest chain, and compare building with renting.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Your boss says that releases are slow. What is the best first step?', ['Make the tests quicker', 'Follow one real change from start to end and write down every wait', 'Buy a new release tool', 'Ask each team to work faster'], 1, 'The two days in the village.', 'Nobody has the whole number, because it lies between the teams. Quicker tests are tempting since everybody complains about them, and in our example they were 2 of 53 hours.')
K.quiz('e', 'Which part of a decision record is most often left out and helps most later?', ['The author\'s name', 'The bad consequences that were accepted', 'A diagram of the whole system', 'The length of the meeting'], 1, 'A decision without a price is an advertisement.', 'Somebody who meets the bad side in two years must see that it was known. A diagram is useful elsewhere and grows old quickly.')
K.quiz('e', 'Which of these is a door that opens in one direction only?', ['The colour of a button', 'The size of a rented server', 'A customer number that partners print and store', 'The order of two menu items'], 2, 'What has left the house?', 'What others have stored cannot be called back. The three others can be changed on an afternoon, so they do not need a long review.')
K.quiz('e', 'What does stop the bleeding mean in a migration?', ['Switch the old system off at once', 'Nobody may start new work on the old system', 'Pay for the damage', 'Move the largest team first'], 1, 'The closed door.', 'As long as new users arrive, moving old ones is like bailing water with the tap open. Switching off at once would hurt all who have not moved yet.')
K.quiz('m', 'Record 12 replaces record 5. What happens to record 5?', ['It is deleted', 'Its text is corrected', 'It stays and gets the status superseded by 12', 'It moves to the end'], 2, 'The past stays readable.', 'The old reasons explain why things were as they were. Deleting is tempting because it looks tidy, but then a reader meets old code without any reason.')
K.quiz('m', 'A proposal says: we build it in two weeks, so it is cheaper than renting. What is missing?', ['The name of the language', 'The care for the years after the two weeks, and what else the people could build', 'A logo', 'Nothing, two weeks are cheap'], 1, 'Who gets up at four?', 'The first version may really take two weeks. The sum is decided by the care that begins afterwards and by the growth. These two are left out most often.')
K.quiz('m', 'Ten of twelve teams have moved to the new system. How much of the cost of the old one is saved?', ['Ten twelfths', 'About half', 'Usually almost nothing until the last team has moved', 'All of it'], 2, 'The heating in the old house.', 'It must still be run, patched and watched. The share of teams that have moved feels like progress, and the saving comes only with switching off.')
K.quiz('m', 'Which team should move first in a migration programme?', ['The smallest', 'The one with the hardest case, with your help', 'The one that asks most loudly', 'All at once'], 1, 'The piano.', 'If the new system cannot carry the hard case, you learn it early. The smallest team gives a quick success that proves nothing.')
K.quiz('h', 'The tool of your programme is two weeks late. It has three weeks of spare time. What do you do?', ['Move the end by two weeks', 'Add three people to the tool', 'Keep the end, calculate the chain again, and look after the pieces on the longest chain', 'Cancel the pilot'], 2, 'Which delay moves the end?', 'The delay is swallowed by spare time. People added to a piece that decides nothing are missing where the end is decided. But only one week of spare time is left, so the chain must be watched.')
K.quiz('h', 'Which review comment helps the author most?', ['Obviously this will not scale', 'Why not use another database?', 'Must: this job reads 146 million rows each hour from the shop database. An index on the start time would read one day. Have I missed a reason?', 'Looks good to me'], 2, 'Weight, number, way out, open question.', 'It can be checked and answered. The first one is a judgement without a reason, the second one opens a discussion without a point, and the last one says nothing about what was read.')
K.quiz('h', 'In a staff round you are asked to design a central message service. Which beginning is strongest?', ['Drawing a queue and workers at once', 'Asking whether customers complain about the number or about unwanted messages, and how it was measured, then going on to the design', 'Explaining that people matter more than technology', 'Listing five databases'], 1, 'Problem first, and then still a design.', 'The question can change the task, and it takes a minute. Drawing at once is fine for a given task but misses the point here. Talking only about people leaves the technical half open, and that half is still required.')
K.quiz('x', 'Two teams have disagreed about a shared design for six weeks. Both designs work. What is the best next step?', ['Build the middle of both designs', 'Let the louder team win', 'Find the one fact or value on which they differ, test the fact together, and carry a question of values with both views to the person who answers for both', 'Wait until one team gives up'], 2, 'Facts can be tested, values must be decided.', 'The middle of two designs often has the price of both. Waiting looks polite and costs more than either design. A clear question for one person, with a date, ends it fairly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A change waits 3 hours for tests, 15 hours for a review and 42 hours for a weekly release. What share of the whole time disappears if the weekly release is removed? Write it as a decimal number.', '0.7', 'First the whole time.', ['The whole time is 3 + 15 + 42 = 60 hours.', 'The release is 42 of them.', eq('42 / 60 = 0.70')], check=0.7)
K.calc('e', 'A team takes 8 decisions. A long review takes 15 days, a quick decision 1 day. 2 of the 8 are hard to take back and get the long review. How many days are needed?', '36', 'Two groups.', ['2 × 15 = 30 days for the hard ones.', '6 × 1 = 6 days for the rest.', eq('30 + 6 = 36, against 120 with the long review for all')], check=36)
K.calc('m', 'Building needs 2 engineers for 5 months at 9,000 euros each, and then a third of an engineer. What does it cost in the first 2 years?', '147,000', 'The care begins after month 5.', ['2 × 5 × 9,000 = 90,000 for building.', 'A third of 9,000 is 3,000 a month, for 24 − 5 = 19 months: 57,000.', eq('90,000 + 57,000 = 147,000')], check=147000)
K.calc('m', 'Building has cost 120,000 and needs 2,000 of care each month. Renting has cost nothing so far and has a fixed fee of 7,000 a month. After how many months is building cheaper or equal in total?', '24', 'How much does the gap shrink in a month?', ['The gap at the start is 120,000.', 'It shrinks by 7,000 − 2,000 = 5,000 a month.', eq('120,000 / 5,000 = 24')], check=24)
K.calc('m', '40 teams use an old system. Each quarter 6 teams move away, and 2 new teams start on it. After how many quarters is it empty? The solution also shows the closed door.', '10', 'The difference in each quarter.', ['With the open door the number falls by 6 − 2 = 4 a quarter: 40 / 4 = 10.', 'With the closed door it falls by 6: 40 / 6 = 6.67.', eq('rounded up 7 quarters, so the open door costs 3 quarters')], check=10)
K.calc('h', 'A takes 4 weeks. B (6 weeks) and C (9 weeks) can start after A. D (5 weeks) needs B. E (3 weeks) needs C and D. In which week does the programme end? The solution also shows how late C may be.', '18', 'Two chains lead to E.', ['A, B, D: 4 + 6 + 5 = 15. A, C: 4 + 9 = 13.', 'E starts at the later of the two, in week 15, and ends at 18.', eq('15 − 13 = 2 weeks of spare time for C')], check=18)
K.calc('h', 'Moving by hand costs each of 30 teams 3 weeks. A tool takes 20 weeks to write and brings it down to half a week for 27 of them. The other 3 still need 3 weeks each. How many weeks of work are saved?', '47.5', 'Compare the sums of all teams.', ['By hand: 30 × 3 = 90 weeks.', 'With the tool: 20 + 27 × 0.5 + 3 × 3 = 20 + 13.5 + 9 = 42.5.', eq('90 − 42.5 = 47.5')], check=47.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('chain', 'm', 'The longest chain',
         '<p>Write <code>programme(work)</code>. The dictionary work maps the name of a piece to a pair: its weeks and the list of pieces that must be finished before. The pieces can stand in any order. Return a pair: the week in which the programme ends, and a sorted list of all pieces that may not be late by a single week without moving the end. If pieces wait for each other in a circle, return <code>(None, [])</code>.</p>',
         '''
def programme(work):
    # your code here
    return 0, []
''', [('programme({"a": (4, []), "b": (6, ["a"]), "c": (9, ["a"]), "d": (5, ["b"]), "e": (3, ["c", "d"])})', [18, ['a', 'b', 'd', 'e']]),
      ('programme({"end": (1, ["x", "y"]), "x": (2, []), "y": (2, [])})', [3, ['end', 'x', 'y']]),
      ('programme({"a": (1, ["b"]), "b": (1, ["a"])})', [None, []]),
      ('programme({})', [0, []])],
         '''
def programme(work):
    end, open_ = {}, dict(work)
    while open_:
        ready = [n for n, (w, needs) in open_.items() if all(x in end for x in needs)]
        if not ready:
            return None, []
        for n in ready:
            weeks, needs = open_.pop(n)
            end[n] = max((end[x] for x in needs), default=0) + weeks
    last = max(end.values(), default=0)
    latest = {n: last for n in work}
    for n in sorted(work, key=lambda n: -end[n]):
        for x in work[n][1]:
            latest[x] = min(latest[x], latest[n] - work[n][0])
    return last, sorted(n for n in work if latest[n] == end[n])
''', 'Go forward for the earliest end of each piece, then backward for the latest end it may have.', '<p>The forward way gives the earliest end of each piece. The backward way asks when each piece must be finished at the latest. Where both are equal, there is no spare time. In the second test two pieces are equally long, so both are critical. A single path from the end would have shown only one of them, and the other would have surprised you.</p>')
K.assign('rent', 'm', 'From which month on is building cheaper',
         '<p>Write <code>wins(build, care, fee, growth, months)</code>. Building costs <code>build</code> at the start and <code>care</code> in each month. Renting costs <code>fee</code> a month in the first year. After each 12 months the fee is multiplied by <code>1 + growth / 100</code>. Return the first month, from 1 to months, in which the sum for building is smaller than the sum for renting, or 0 if that does not happen. The sums are compared at the end of the month.</p>',
         '''
def wins(build, care, fee, growth, months):
    # your code here
    return 0
''', [('wins(120000, 2000, 7000, 0, 60)', 25), ('wins(162000, 4500, 4000, 50, 60)', 47), ('wins(162000, 4500, 4000, 0, 60)', 0), ('wins(1000, 0, 2000, 10, 12)', 1)],
         '''
def wins(build, care, fee, growth, months):
    built, rented = build, 0
    for month in range(1, months + 1):
        built += care
        rented += fee * (1 + growth / 100) ** ((month - 1) // 12)
        if built < rented:
            return month
    return 0
''', 'Add month by month. Which year does a month belong to?', '<p>Month 12 still belongs to the first year, so the exponent is (month − 1) // 12. In the first test the sums are equal after 24 months, and building is smaller only from month 25. Such an off by one decides nothing in real life, but a test that catches it shows that you have thought about the border.</p>')

K.must('The gap', 'Follow one real case through all teams. The large waits lie between them.')
K.must('Two kinds of doors', 'Ask how you would come back after a year. The answer decides how much care is needed.')
K.must('The record', 'Context, decision, consequences with the bad ones. Never rewrite, only replace.')
K.must('Years, not weeks', 'Build or buy is decided by care and growth. Write a range and the number that would change your mind.')
K.must('Switching off', 'A migration pays on the last day. Close the door, write the tool, help the last ones.')
K.must('Five points', 'A review names the few things that matter, with weight, number and a way out.')

T = K.topic(
    slug='sd-staff', topic='sd-staff', step=(3, 'The other rounds and the levels', 'sd-i3', 'Low level design, staff level work and full mock interviews.', 'Advanced to staff'),
    title='Staff level design', short='Staff level', badge='8.15', minutes=150,
    lead='At some point the hard part is no longer the system but the question, the years and the people around it. You learn to find the problem behind a request, to write decisions that can be read later, to calculate build or buy, to bring a migration to its end, to review the designs of others, and to answer in an interview at this level. One invented ticket company with twelve teams goes with you.',
    desc='staff engineer, staff level system design interview, design doc, architecture decision record, ADR, one way door, two way door, build vs buy, total cost of ownership, boring technology, innovation tokens, migration programme, technical debt, ratchet, design review, critical path, influence without authority, senior vs staff',
    summary='Finding the problem, decision records, build or buy over years, migrations that end, design reviews, and what changes in a staff interview.',
    keywords=['staff engineer', 'ADR', 'design review', 'build vs buy', 'migration', 'critical path', 'decision making', 'boring technology'],
    recap='<p>Find the problem, decide by the kind of door, write down the price, count in years, and finish what you migrate.</p>',
    added='2026-12-25')
