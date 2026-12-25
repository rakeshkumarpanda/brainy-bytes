# Production 7.2: SLOs, incidents, postmortems. Checked against the Google SRE Workbook, chapter 5 "Alerting on SLOs"
# (burn rate, six approaches, 14.4 for 1 hour and 5 minutes, 6 for 6 hours and 30 minutes, 1 for 3 days and 6 hours, short
# window of one twelfth, low traffic), "Implementing SLOs" (SLI menu, good events divided by all events, four week window,
# error budget policy), "Example Error Budget Policy" (freeze, 20 percent rule), "Incident Response" (roles, three Cs,
# declare early, mitigate first), the SRE book chapters "Being On-Call" (25 percent, two incidents per 12 hours, 6 hours per
# incident, at least 8 engineers), "Monitoring Distributed Systems" (every page actionable), "Postmortem Culture",
# "Introduction" (playbook about 3 times better MTTR, 50 percent cap) and "Best Practices for Production Services" (three
# outputs of monitoring), and the AWS summaries of 7 December 2021 (message/12721) and 19 and 20 October 2025
# (message/101925). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-sre')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('where', r'''
# One minute of a shop, seen from two places. The app server crashed for a part of it.
requests = ["ok"] * 940 + ["slow"] * 20 + ["error"] * 10 + ["refused"] * 30      # refused: nobody was there to answer

seen_by_app = [r for r in requests if r != "refused"]        # a dead program writes no log
seen_by_balancer = requests                                  # it saw everybody who came to the door


def share(good, total):
    return f"{100 * good / total:.2f} percent of {total}"


def is_up(r):
    return r not in ("error", "refused")


print("availability, app log      :", share(sum(map(is_up, seen_by_app)), len(seen_by_app)))
print("availability, load balancer:", share(sum(map(is_up, seen_by_balancer)), len(seen_by_balancer)))
print("good means answered AND quick:", share(requests.count("ok"), len(requests)))
''', long=True)

K.code('burnmath', r'''
# Where 14.4 comes from, and how long each rule needs. All times are in hours.
MONTH = 30 * 24
budget = 0.001                                      # the goal is 99.9 percent

rules = [("page", 1, 0.02), ("page", 6, 0.05), ("ticket", 72, 0.10)]       # kind, window, share of the budget
rates = []
for kind, window, share in rules:
    rate = share * MONTH / window
    rates.append((kind, window, rate))
    print(f"{kind:6s} {share:4.0%} of the budget in {window:2d} h: burn rate {rate:4.1f}, error rate {rate * budget:.2%}")

print("errors   burn   empty after   first alarm")
for errors in (1.0, 0.1, 0.02, 0.01, 0.003, 0.0005):
    burn = errors / budget
    empty = MONTH / burn
    first = min(((window * rate / burn, kind) for kind, window, rate in rates if burn >= rate), default=None)
    alarm = f"{first[1]} after {first[0] * 60:6.1f} min" if first else "never, and that is right"
    print(f"{errors:6.2%}  {burn:5.1f}   {empty:7.1f} h    {alarm}")
''')

ALERTS = r'''
# Thirty days of a shop, minute by minute, and four ways to raise an alarm. The goal is 99.9 percent.
import random

random.seed(11)
MINUTES, PER_MINUTE, BUDGET = 30 * 24 * 60, 1000, 0.001
rate = [0.0002] * MINUTES                                          # the usual share of failures
for _ in range(60):                                                # sixty short hiccups that heal by themselves
    rate[random.randrange(MINUTES)] = 0.03
troubles = {"outage": (10_000, 10, 1.0), "bad release": (20_000, 90, 0.02), "slow leak": (30_000, 4000, 0.0025)}
for start, length, share in troubles.values():
    for m in range(start, start + length):
        rate[m] = share

total = [0]
for r in rate:
    total.append(total[-1] + r * PER_MINUTE)
spent = total[-1] / (MINUTES * PER_MINUTE * BUDGET)
print(f"budget used in the month: {spent:.0%}")


def burn(minute, window):                                          # how many times too fast, over the last window
    a = max(0, minute + 1 - window)
    return (total[minute + 1] - total[a]) / (window * PER_MINUTE) / BUDGET


def pair(minute, long, short, limit):                              # both windows must agree
    return burn(minute, long) >= limit and burn(minute, short) >= limit


rules = {
    "5 min over the goal": lambda m: burn(m, 5) >= 1,
    "36 h over the goal ": lambda m: burn(m, 36 * 60) >= 1,
    "1 h at 14.4        ": lambda m: burn(m, 60) >= 14.4,
    "two pairs that page": lambda m: pair(m, 60, 5, 14.4) or pair(m, 360, 30, 6),
    "3 day pair, ticket ": lambda m: pair(m, 4320, 360, 1),
}
print("rule                 alarms  false   " + "   ".join(f"{name:>17s}" for name in troubles))
for name, rule in rules.items():
    starts, on = [], False
    ends = {}
    for m in range(MINUTES):
        now = rule(m)
        if now and not on:
            starts.append(m)
        if on and not now:
            ends[starts[-1]] = m
        on = now
    cells, true = [], set()
    for start, length, _ in troubles.values():
        hit = [s for s in starts if start <= s < start + length]
        true.update(s for s in starts if start <= s < start + length + 60)
        if hit:
            quiet = max(0, ends.get(hit[0], MINUTES) - start - length)
            cells.append(f"{hit[0] - start + 1:4d} min, +{quiet:4d}")
        else:
            cells.append("missed")
    print(f"{name}  {len(starts):5d}  {len(starts) - len(true):5d}   " + "   ".join(f"{c:>17s}" for c in cells))
'''

K.code('minutes', r'''
# Four faults a month. Where do the minutes go, and which habit gives the most back?
faults = 4
stages = {"notice": 12, "answer": 8, "find the cause": 35, "repair": 15}      # minutes of a usual fault
month = 30 * 24 * 60


def show(name, stages, faults=4):
    lost = faults * sum(stages.values())
    print(f"{name:34s} {sum(stages.values()):3d} min each, {lost:3d} a month, available {1 - lost / month:.3%}")


show("today", stages)
show("half as many faults", stages, faults=2)
show("a good alarm", {**stages, "notice": 2})
first_repair = {"notice": 12, "answer": 8, "take the change back": 6}
show("undo first, search later", first_repair)
show("both habits", {**first_repair, "notice": 2})
''')

K.code('race', r'''
# Two workers bring address plans to DNS, and one of them is slow. A model of the fault, not the real program.
def run(check_when_writing):
    plans = {n: [f"10.0.{n}.1", f"10.0.{n}.2"] for n in (1, 2, 3, 4)}      # plan 4 is the newest
    active = 1                                                             # plan 1 is in use

    # The slow worker takes plan 2. It checks once that this is newer than the active one, and is held up.
    slow = 2
    allowed = slow > active
    print("slow worker : plan 2 is newer than plan", active, "->", allowed)

    active = 4                                                             # the quick worker brings the newest plan
    print("quick worker: plan 4 is active")

    # The slow worker goes on. Its permission is old by now.
    if check_when_writing:
        allowed = slow > active                                            # look again in the same step as the write
    if allowed:
        active = slow
    print("slow worker : writes plan 2" if allowed else "slow worker : plan 2 is refused", "-> active plan", active)

    for n in [n for n in plans if n < 4 - 1]:                              # the quick worker tidies up old plans
        if check_when_writing and n == active:
            continue
        del plans[n]
    print("clean up    : plans left", sorted(plans))
    print("DNS answers :", plans.get(active, "nothing, the record is empty"))


print("checked only at the start")
run(False)
print("checked in the moment of writing")
run(True)
''')

RULES = '''
groups:
  - name: checkout-slo
    rules:
      - record: checkout:errors:ratio_5m
        expr: sum(rate(http_requests_total{service="checkout",code=~"5.."}[5m])) / sum(rate(http_requests_total{service="checkout"}[5m]))
      - record: checkout:errors:ratio_1h
        expr: sum(rate(http_requests_total{service="checkout",code=~"5.."}[1h])) / sum(rate(http_requests_total{service="checkout"}[1h]))
      - alert: CheckoutBurnsFast
        expr: checkout:errors:ratio_1h > 14.4 * 0.001 and checkout:errors:ratio_5m > 14.4 * 0.001
        labels: {severity: page}
        annotations:
          summary: Checkout uses 2 percent of its monthly budget in one hour
          runbook: https://wiki.example/runbooks/checkout-errors
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('good', 'What good means, and who decides it', f'''
<h3>The train that was on time</h3>
<p>A railway company reports that 97 percent of its trains arrived on time last year. The passengers shake their heads. They remember standing on platforms. Both are honest. The company counts a train as punctual if it is less than six minutes late, and a train that was cancelled does not appear in the list at all, because it never arrived. And it counts trains. The empty one at five in the morning weighs as much as the one with 900 people who missed their connection.</p>
<p>Whoever chooses what is counted decides whether the number tells the truth. The trains are requests to your service, the six minutes are your limit for the speed, and the cancelled trains are the requests that never reached a living program. In the chapter on requirements we learned three words. The indicator, SLI, is what you measure. The objective, SLO, is the goal for it. The agreement, SLA, is a contract with a consequence. There we took the numbers as given. In this chapter we work with them every day, so we first have to make sure that they mean something.</p>
<h3>Good divided by all</h3>
<p>Almost every useful indicator has the same shape: the number of good events divided by the number of all events that count. It always lies between 0 and 100 percent, higher is better, and you can add up the numbers of two servers or two days before you divide. The error budget follows at once, since it is what is missing to 100.</p>
{fx('The indicator', '<p>SLI = good events ÷ valid events</p>', 'Valid leaves out what is not your business, such as attacks and requests that the caller formed wrongly. Write the definition of both down.', key=True)}
<p>For a service that answers requests there are three natural kinds of good: the answer came, the answer came in time, and the answer was complete. For a pipeline that processes data you ask other things: how much of the data is younger than ten minutes, how many of the records came out right, how many came out at all. For a store you ask how much of what was written can still be read.</p>
<p>Begin with what a person wants to do, not with what your services are. A customer wants to find a product, pay for it and see where the parcel is. These are three journeys, and each deserves an objective. The service that converts pictures needs none of its own as long as nobody notices it.</p>
<h3>Where you stand when you count</h3>
<p>The same minute looks different from different places. The program takes 1,000 requests, of which 30 arrived while the app server was dead, and computes the availability from the log of the app and from the log of the load balancer in front of it.</p>
{run('where')}
<p>In the log of the app the availability is 98.97 percent. The load balancer sees 96 percent, because it also saw the 30 people who found nobody. A dead program cannot write down that it is dead. So its own log becomes better the more it fails completely, which is absurd. The third line adds the speed. Now only 94 percent of the requests were good, and this number is nearest to what people felt. If you raise <code>refused</code> to 300, the first line hardly changes.</p>
<p>Measure at the outermost place that you control, usually the load balancer. Still better is the app on the phone of the user, which also sees a bad network and an expired certificate. But it reports late, in many versions, and mixes in troubles that are not yours. Many teams use the balancer for alarms and the phone for the monthly picture.</p>
<h3>An objective for speed</h3>
<p>For speed people often write that the p99 shall be below 400 ms. It is better to turn the sentence around: 99 percent of the requests shall take less than 400 ms. It says the same and has the form good divided by all. Then you have a budget for slowness too, which may be 1 percent of the requests. It needs only one counter in a histogram, at exactly 400 ms, and it can be added up over weeks, which a percentile cannot.</p>
<p>Often two limits are useful. 90 percent below 100 ms describes the usual feeling, and 99 percent below 400 ms protects those who have bad luck.</p>
<h3>The window</h3>
<p>An objective without a period says nothing. A calendar month fits well with reports to the boss, but on the first of the month all sins are forgiven, and users do not forget at midnight. A rolling window always looks back over the last days. The authors of the SRE Workbook recommend four weeks, because each window then holds the same number of weekends. In the sums of this chapter we take 30 days, as they do in their tables, because it gives round numbers: 720 hours, 43,200 minutes.</p>
<h3>How high the goal should be</h3>
<p>Look at the last months first. If the service reached 99.95 percent and nobody complained, 99.9 is an honest first goal. Then ask what a user would notice. Between him and you lie a phone network and a router in a cupboard, and together they fail more often than one request in a thousand. A goal beyond that is paid for and never felt. Third, remember the chain. If your service needs four others for each request and each of them reaches 99.9, you cannot promise 99.99 without a plan for the day on which one of them is away.</p>
<h3>The policy, written on a quiet day</h3>
<p>The most important part of an objective is not a number. It is one page that says what happens when the budget is used up. Google has published an example. When a service has used more than its budget in four weeks, all releases stop until it is back within its goal, except for urgent faults and security. If a single incident has used more than 20 percent of the budget, there must be a postmortem with at least one task of the highest priority. If people disagree on the calculation, a named person decides. The page is signed by the people for the product, for the code and for the operation. If one of them refuses to sign, you have learned before the outage that the number was a wish.</p>
{tmpl('Error budget policy on one page', """
Service:       checkout                Owner: team Orders        Next review: 1 March
Promise:       99.9 % of valid requests to POST /checkout are good, over the last 28 days
Good:          answered at the load balancer with a status below 500, within 800 ms
Not valid:     requests refused by the attack filter, load tests with the header X-Load-Test
Budget left more than 25 %:   release as usual
Budget left less than 25 %:   releases only with a canary of at least one hour, risky experiments wait
Budget used up:               only repairs of reliability and security fixes, until we are inside the goal again
One incident used over 20 %:  postmortem within five working days, one task goes to the top of the list
Who decides in a dispute:     the head of engineering, on the same day
""")}
<p>Between green and red the example has a yellow zone. Without it a team runs at full speed until the day on which everything stops, and then it has to repair under pressure what could have been repaired calmly.</p>
{field('objectives', [
    ['The dashboard says 99.99 and customers complain', 'You measure in the wrong place or the wrong thing. Take three complaints and look for these requests in your data'],
    ['The budget is empty every month and nothing happens', 'The policy is not real. Lower the goal honestly, or let the policy bite once'],
    ['The budget is never touched', 'The goal is too low, or the team is too careful. Release more often'],
    ['One robot causes all the failures', 'Decide whether it is valid traffic, write it down, and do not decide it anew each time']])}
<h3>A high number is not a sign of quality</h3>
<p>People like to compare nines as if they were medals. A page for the holiday plans of a company needs no 99.99, and the money for it would be better spent elsewhere. A good objective is one at which users are content and the team has room to move. So the work begins with the question who is on the platform and what he came for.</p>
<p>Hold on to this order: a person and his journey, then what good means for him, then where to count, then the number, then the page with the consequences.</p>
{see('system-design', 'sd-requirements', 'Requirements, availability and scalability', 'The first meeting with SLI, SLO, SLA and the error budget, and availability in a chain.')}
''', kw=['SLI', 'SLO', 'good events', 'valid events', 'user journey', 'rolling window', 'error budget policy', 'freeze', 'latency SLO'])

K.lesson('alarm', 'When a machine may wake a person', f'''
<h3>The smoke detector above the toaster</h3>
<p>A family has a smoke detector in the kitchen, right above the toaster. Every second morning it screams because the bread is a little dark. After two weeks the father takes out the battery. In the third week there is a fire in the cellar at night, and the detector there works, but nobody is worried about its scream, because in this house detectors scream.</p>
<p>Two things went wrong. The detector reacted to something that was no danger, and by this it destroyed the trust in all the others. An alarm for engineers can do the same harm. People who are woken five times for nothing are slow on the sixth time, and the sixth time is the real one. Unlike the family, you can rewrite the rule of your detector. So we look for a rule that screams for a fire and not for toast.</p>
<h3>Three outputs, and nothing in between</h3>
<p>The SRE book allows monitoring exactly three ways of speaking. A <b>page</b> means that a person must act now, even at night. A <b>ticket</b> means that a person must act within some days. Everything else is a <b>record</b> that somebody reads when he looks for something. There is no fourth kind. Mail to a list with forty members is the usual fourth kind, and the authors compare it with sending the alarms to the bin.</p>
<p>For pages the book sets a high bar. Each one must be about something that users feel or are about to feel, it must need a decision that only a person can make, and it must be urgent. If the answer is always the same command, let the machine give it.</p>
<h3>Four qualities of a rule</h3>
<p>To compare rules we need words for their mistakes. <b>Precision</b> asks how many of the alarms were about something real. The toaster ruins it. <b>Recall</b> asks how many of the real troubles raised an alarm. The empty battery ruins it. <b>Detection time</b> is how long it takes until the alarm comes. <b>Reset time</b> is how long it goes on after everything is well again. A long reset is worse than it sounds, because a second fault during that time stays hidden behind the first alarm.</p>
<p>The simple rule is: ring if more than 0.1 percent fail for five minutes. It catches everything at once, so its recall is perfect. But such a stretch uses only 5 of the 43,200 minutes, about 0.01 percent of the monthly budget. If it happened ten times a day for the whole month, the goal would still be met easily, and somebody would have been woken 300 times.</p>
<p>The usual cure is a delay: ring only if it lasts for an hour. Now the total outage needs an hour until somebody hears of it, and by then the budget of the month is gone, since 100 percent failure for 43 minutes is all we have. A longer window has a different fault. An average over 36 hours notices everything of weight, but once there was a real outage it stays above the line for a day and a half.</p>
<h3>Ask how fast, and not how much</h3>
<p>The way out is a new quantity. We do not ask how many requests fail, but how quickly the budget is being used up. If exactly 0.1 percent fail with a goal of 99.9, the budget lasts exactly for the 30 days. We call this a <b>burn rate</b> of 1. If 0.2 percent fail, it burns twice as fast and lasts 15 days. If everything fails, the rate is 1 ÷ 0.001 = 1,000, and it lasts 43 minutes.</p>
{fx('Burn rate', '<p>burn rate = error rate ÷ (1 − SLO)     time until empty = window ÷ burn rate</p>', 'With a goal of 99.9 percent and 1 percent of failures: 0.01 ÷ 0.001 = 10, so 30 days ÷ 10 = 3 days.', key=True)}
<p>It works like the display in a car that shows the kilometres that are left. The same litre per minute is harmless with a full tank and a short way. The burn rate is measured against your own promise, so one rule fits a service with 99 percent as well as one with 99.99. The animation lets a fault run and shows the tank. Start with three failures in a thousand and guess on which day it is empty.</p>
{viz('sdzburn')}
<p>At a burn rate of 3 the budget lasts for 10 days. That is a real problem and no reason to wake anybody, because it can be repaired tomorrow with a clear head. When everything failed, it was gone after 43 minutes, and each minute counts. With a goal of 99 percent, the same three in a thousand gave a rate of 0.3. Nothing has to be done at all. So the same fault was once a ticket and once a trifle, and the promise made the difference.</p>
<h3>How to read it by hand</h3>
{steps('A bad release at 99.9 percent', [
    'The shop gets 1,000 requests per second. After a release 20 of them fail in each second.',
    'Error rate: 20 ÷ 1,000 = 2 percent.',
    'Burn rate: 0.02 ÷ 0.001 = 20.',
    'Time until the budget is empty: 720 hours ÷ 20 = 36 hours.',
    'In one hour 20 ÷ 720 = 2.8 percent of the monthly budget are used.',
    'So this should wake somebody. In 36 hours the whole month would be lost, and one night is a quarter of that.'])}
<h3>From the inside and from the outside</h3>
<p>This rule looks at one symptom, and it replaces dozens of alarms about causes. You no longer need one for the processor, one for the memory and one for each dead copy. If they hurt users, the budget burns. If they do not, they can wait. When teams change to this kind of alarm, the greatest effect is usually the number of rules that they delete.</p>
<p>What remains beside it are a few exceptions. One is the silence. If no request arrives at all, there are no failures, and the ratio is 0 divided by 0. So you need an alarm for a sudden fall of the traffic, or requests of your own that come in all the time. Another is the danger with a clear date: the full disk, the certificate that ends on Friday, the quota that is at 90 percent. These are tickets, and they come early.</p>
{field('alarms', [
    ['The same alarm rings each night at two', 'A nightly job. Repair the job or take it out of the count. Do not teach people to ignore it'],
    ['One fault sends 40 alarms', 'Group them by service. The book aims at one alarm for one incident'],
    ['An alarm that nobody can act on', 'Delete it. If somebody protests, ask what he would do when it rings'],
    ['Customers call before the alarm does', 'Write down which signal would have shown it. This is a finding for the postmortem']])}
<h3>More alarms do not make you safer</h3>
<p>After each outage somebody proposes one more alarm. It feels like care. But attention is a budget too, and each rule that rings for nothing spends some of it. The person who gets three calls a month runs to the computer. The person who gets thirty turns around in bed.</p>
<p>Wake a person only for something that users feel, that cannot wait until morning, and that needs a human mind.</p>
''', kw=['page', 'ticket', 'precision', 'recall', 'detection time', 'reset time', 'burn rate', 'alert fatigue', 'symptom based alerting'])

K.lesson('maths', 'Fourteen point four: the arithmetic of a good alarm', f'''
<h3>Two people watch the bathtub</h3>
<p>A father lets water into the bathtub. He could look every ten seconds and shout at each splash. He could also look once per hour and find the floor under water. A clever pair divides the work. One watches how much the level has risen over a longer time, so that a splash does not disturb her. The other watches whether the tap is running at this moment. They shout only when both say yes: a lot has come in, and it is still coming. As soon as the tap is closed, the second one says no, and the shouting ends, although the tub is still full.</p>
<p>The first is the long window, the second the short one. The water is the budget that has been used. The picture is a little too simple, because a tub can be emptied, and a budget only comes back when old failures fall out of the window of 30 days.</p>
<h3>Where the number comes from</h3>
<p>In tools for alarms you will find the number 14.4, usually without a reason. It is worth deriving it once. We ask ourselves how much of the monthly budget may be lost before somebody is woken. Let us say 2 percent, within one hour. At a burn rate of 1 the whole budget lasts 720 hours, so one hour uses 1 ÷ 720 of it. We want one hour to use 0.02. So the fire must be 0.02 × 720 = 14.4 times as fast.</p>
{fx('Threshold of a burn rate alarm', '<p>burn rate = share of the budget × length of the SLO window ÷ length of the alarm window</p>', '2 percent in 1 hour: 0.02 × 720 ÷ 1 = 14.4. 5 percent in 6 hours: 0.05 × 720 ÷ 6 = 6. 10 percent in 3 days: 0.10 × 720 ÷ 72 = 1.', key=True)}
<p>One rule is not enough. A burn rate of 10 would empty the budget in three days and never touch the line at 14.4. So a second pair watches six hours with a limit of 6, and a third watches three days with a limit of 1. The first two wake somebody. The third writes a ticket. Everything that endangers the goal hits one of the three, because anything below a rate of 1 does not endanger it.</p>
<h3>How long it takes</h3>
<p>When does the alarm come? The average over the long window has to climb to the limit. If the fault burns with rate b and the limit is r, then the share r ÷ b of the window must be filled with the fault. So the detection time is window × r ÷ b, as long as there was calm before.</p>
{run('burnmath')}
<p>The upper part shows the three limits, and next to them what they mean for a goal of 99.9: more than 1.44 percent of failures in one hour, 0.6 percent in six hours, 0.1 percent in three days. The lower part follows six faults. If everything fails, the page comes after 0.9 minutes. If one in ten fails, it needs 8.6 minutes. At 2 percent it takes 43 minutes, and that is fine, since the budget would last for 36 hours. At 1 percent the first rule is silent and the second one speaks after 216 minutes. At 0.3 percent a ticket is written after a day. At 0.05 percent nobody is ever disturbed. The worse the fault, the quicker the alarm, and nobody had to write this down as a special case.</p>
<p>Change <code>budget</code> to 0.0001, which is a goal of 99.99. All rates become ten times as high, and a fault of 1 percent now pages after 8.6 minutes in place of 216. The rules have stayed the same.</p>
<h3>Why there must be a short window</h3>
<p>With the long window alone the alarm goes on ringing after the repair, until the bad minutes have left the hour. The short window ends this. The Workbook suggests one twelfth of the long one: 5 minutes beside 1 hour, 30 minutes beside 6 hours, 6 hours beside 3 days. In the animation each bar stands for five minutes. Watch the two boxes at the bottom after the trouble is over.</p>
{viz('sdzwin')}
<p>The trouble began at minute 20 of the chart. One bar of 15 percent gave an average of 1.25 for the hour, still below 1.44. With the second bar the bell rang. It stopped with the first calm bar, and the long window would have gone on for most of an hour. In the second example a single hiccup of 8 percent came and went, and nobody was woken. In the third example 2 percent failed without an end. The bell came late, with the ninth bad bar, and it was right to wait that long.</p>
<h3>Thirty days, four rules</h3>
<p>Now let the rules compete on a whole month. The program invents 43,200 minutes of a shop with a goal of 99.9 percent. In them hide sixty hiccups of one minute, an outage of ten minutes, a bad release with 2 percent failures for an hour and a half, and a slow leak with 0.25 percent for almost three days. For each rule we count all alarms and the false ones. For the three real troubles we print how long it took until the alarm and how long it rang after the end.</p>
{real('alerts', ALERTS, at(ALERTS, ('for _ in range(60)', 'Toast: short, harmless and frequent.'), ('troubles = ', 'Start, length in minutes and share of failures.'), ('def burn', 'With a running total, each window is one subtraction.'), ('def pair', 'The rule of the two people at the bathtub.'), ('"two pairs that page"', 'The first two rows of the table in the Workbook.'), ('"3 day pair, ticket "', 'The third row, which writes a ticket.')),
       why='It checks five rules in each of the 43,200 minutes.')}
<p>The simple rule raised 56 alarms, and 52 of them were for nothing. It caught every trouble at once, but nobody would still be listening. The window of 36 hours made no false alarm. It found the outage in 2 minutes and then rang for a day and a half. A second outage in this time would have gone unheard. One hour at 14.4 was much better. It still rang for an hour after the outage had ended, and it never saw the slow leak.</p>
<p>The two pairs rang twice in the whole month, both times rightly. The outage was found in a minute and the release after 44 minutes, just as the formula says. Half an hour after the outage and one minute after the release it was quiet again. They missed the leak, and that is where the ticket comes in. It was written after about a day. Look at the first line of the output: 72 percent of the budget is gone. The leak alone took 4,000 × 0.0025 = 10 minutes of full outage, exactly as much as the outage that everybody will talk about. Without the third rule nobody would ever have known.</p>
<h3>Written for a real tool</h3>
<p>In Prometheus two recording rules compute the two averages, and the alarm joins them with the word and.</p>
{cfg('The fast pair for Prometheus', RULES, at(RULES, ('ratio_5m', 'The short window, computed in advance and stored under a name of its own.'), ('ratio_1h', 'The long window.'), ('and checkout', 'Both must be above 14.4 times the budget of 0.001.'), ('severity: page', 'This one wakes somebody. The rule for three days would say ticket.'), ('runbook:', 'The person who is woken needs a page to begin with.')), lang='yaml')}
<h3>When hardly anybody comes</h3>
<p>A service with ten requests per hour breaks the arithmetic. One single failure is 10 percent of the hour, a burn rate of 100, and somebody is woken because one person had a bad connection. There are honest ways out. You can send requests of your own, so that there is always something to measure. You can put several small services with the same owner into one objective. You can let the client try again, so that a single failure no longer hurts anybody. Or you can count over a longer time and accept that a small service will be noticed later.</p>
<p>There is an opposite difficulty with very high goals. At 99.999 percent the budget of a month is 26 seconds. A total outage uses it before anyone has found his glasses. With such a promise people are too slow, and only a system that repairs itself can keep it. No alarm can save you.</p>
<h3>The numbers are not sacred</h3>
<p>Many teams copy 14.4 without knowing that it belongs to a window of 30 days. With four weeks it is 0.02 × 672 = 13.4, and with 7 days it would be 3.4. You may also decide that you want to be woken at 5 percent in place of 2. The form of the rule is what matters: it is derived from a promise to users, it is quick for large faults, slow for small ones, and it stops when the trouble stops.</p>
<p>From now on, when you see an alarm with a strange number, ask how much budget it stands for. If nobody can answer, it is toast.</p>
''', kw=['14.4', 'multiwindow', 'multi burn rate', 'long window', 'short window', 'detection time', 'PromQL', 'recording rule', 'low traffic'])

K.lesson('oncall', 'The person with the pager', f'''
<h3>The night porter</h3>
<p>A hotel has a night porter. He may sit in his chair and read, because the pay is for being there and for being able to act. On his desk lies a thin folder. It says where the main tap for the water is, which doctor comes at night, and whom he may wake if the lift is stuck. If guests rang every ten minutes because the heating made a noise, he could do nothing else, he would make mistakes, and he would leave after a month. The hotel would not solve this with a second porter. It would repair the heating.</p>
<p>The engineer on call is this porter. The chair is the evening at home with the computer nearby, the folder is the runbook, and the heating is an alarm that rings again and again. There is one difference. The porter cannot repair the heating himself. The engineer can, since he belongs to the team that built it, and that is the best thing about this arrangement.</p>
<h3>Why the builders should hold the pager</h3>
<p>In former times one department wrote programs and another one ran them. The first was praised for new things and never heard the phone at night. The second heard it and could not change the code. When those who build a service are also woken by it, a loop is closed. A sloppy timeout is repaired within a week, because its author has met it at four in the morning.</p>
<p>This only works if the burden is fair. The SRE book gives limits that have been tested over years. Nobody should spend more than a quarter of his time on call. In a shift of 12 hours there should be at most two incidents, because an incident with its search, repair and postmortem takes about six hours of work. On most days the number should be zero. A team in one place needs at least eight people to share weekly shifts with a first and a second person. If there are more incidents than this for a longer time, new features have to wait until the causes are removed.</p>
<h3>What a quarter of an hour is worth</h3>
<p>The response time follows from the promise. With 99.99 percent there are about 13 minutes of outage in three months, so the first person must be at the keyboard within some minutes. With 99.9 there are 43 minutes a month, and half an hour may be acceptable for a service that is not at the heart of the business. An objective that needs a reaction in five minutes is also a decision about the evenings of eight people. Whoever wants the nine must know this.</p>
<h3>The folder on the desk</h3>
<p>A <b>runbook</b>, also called a playbook, is a page for each alarm. It is written for a tired colleague who has never seen this service. The introduction of the SRE book reports that repairs with such a book took about a third of the time of repairs without one. A good page is short: what the alarm means for users, how to see how bad it is, three things to try first and how to undo each of them, and whom to call when they do not help.</p>
{tmpl('Runbook for one alarm', """
CheckoutBurnsFast
What it means:   more than 1.44 % of the payments failed in the last hour, and it is still going on.
How bad is it:   dashboard "Checkout", first row. Above 10 % call the second person at once.
First look:      1. Is there a release or flag line in the chart in the last two hours? Take it back. Do not search first.
                 2. Is one region or one version affected? Move the traffic away from it.
                 3. Does the payment partner fail (row 3)? Switch on "pay later" (flag checkout.pay_later).
Undo:            every step above can be undone with the same tool. None of them loses orders.
Do not:          restart the database. It takes 15 minutes to warm up.
Call:            payments team (rota "payments"), then the head of the day.
Last used:       14 November, by Ben. Step 2 was missing a link, now added.
""")}
<p>The last line is important. A runbook that nobody has used for a year is a story from the past. Read it in each handover, and correct it on the day after each use, as long as the anger is fresh. If a page consists only of commands without any decision, it is not a runbook but a program that nobody has written yet.</p>
<h3>Work that comes back</h3>
<p>The book has a word for work that is done by hand, comes again and again, grows with the service and leaves nothing better behind: <b>toil</b>. Cleaning a disk each Monday is toil. Writing the job that cleans it is engineering. Google limits all operational work of its reliability teams to half of their time. The other half must go into things that make the first half smaller. Without such a limit toil grows until it fills the week, because each piece is urgent and none is important.</p>
<p>Count it. For two weeks everybody writes down each piece of operational work with its minutes. At the end you have a list with three or four large items. They are almost never the ones people complained about.</p>
{steps('Is it worth automating? By hand', [
    'A certificate is renewed by hand for 12 services, each every 90 days: about 48 times a year.',
    'Each time costs 25 minutes and an interrupted hour. Count 45 minutes: 48 × 45 = 2,160 minutes, or 36 hours a year.',
    'Twice a year one is forgotten. That was 40 minutes of outage and 6 hours of incident work for each: 12 hours more.',
    'The automation takes 3 days, about 24 hours, and perhaps 6 hours of care per year.',
    'In the first year 48 − 30 = 18 hours are gained, afterwards 42 per year, and the outages are gone.'])}
<h3>Handover, practice and rest</h3>
<p>A shift ends with a short talk. What happened, what is still strange, which alarms were useless, which change will come tomorrow. After a night with an incident nobody should be expected at nine. The book also names the opposite danger. If it is too quiet, people forget how the system feels, and their hands are unsure when it counts. So each engineer should be on call at least once or twice in three months, and the team should practise.</p>
<p>The exercise is simple and even fun. One person takes the postmortem of an old incident and plays the system. The others sit around a table and say what they look at and what they do, and he tells them what they see. Google calls it the Wheel of Misfortune. After an hour you know which dashboard nobody can find and who has no rights to switch off a flag. New people should watch several shifts before they get one of their own.</p>
<h3>What stress does to a good head</h3>
<p>Under stress people grab the first explanation that comes to mind, usually the one from last time. They restart the thing that helped last time. The book describes this pull towards habit and asks for the slower way: say aloud what you believe, say what you would see if it were wrong, and look there. A second person helps, simply because you have to explain it to her. Write each action with its time into the shared chat. In an hour you will not know any more what you did at 03:12.</p>
{field('on call', [
    ['Somebody was woken six times this week', 'Treat it as a fault of the system. The first task for tomorrow is the loudest alarm'],
    ['Only one person can repair the payment service', 'Let another one do it next time while she watches. Otherwise her holiday is a risk'],
    ['Alarms go to a channel that nobody owns', 'Every alarm has a team and a person of this week, or it is deleted'],
    ['People trade shifts because they are afraid', 'Practise with old incidents, and always give a second person to call']])}
<h3>Heroes are a warning</h3>
<p>Every company knows the engineer who saves the shop each time, at any hour. He deserves thanks, and he is a symptom. As long as he catches everything, nobody repairs the causes, and when he goes, the knowledge goes with him. A calm rota in which every member could have done it is worth more than a hero.</p>
<p>Being on call is bearable when the alarms are rare, the folder is good, and the time to remove the causes is protected.</p>
''', kw=['on-call', 'rota', 'runbook', 'playbook', 'toil', 'response time', 'handover', 'Wheel of Misfortune', 'escalation', 'automation'])

K.lesson('incident', 'The first hour of an incident', f'''
<h3>The fire brigade does not vote</h3>
<p>When a fire engine arrives, one person does not touch a hose. She stands where she can see the house, listens to the radio and tells the others where to go. One group fights the fire. Somebody else talks to the neighbours and to the press. Nobody asks at this moment who left the candle burning. And they do not learn these roles in front of the burning house. They learned them on a rainy Tuesday on a training ground.</p>
<p>An outage has the same roles. The one who does not touch the hose is the <b>incident commander</b>. The people at the hoses are the operations group. The one who talks to the neighbours is the communications lead. In two points a software incident differs from a fire. You can often undo it, which no fireman can. And nobody sees flames, so somebody has to say aloud that there is a fire.</p>
<h3>Where the minutes go</h3>
<p>Before we talk about people, look at time. The length of an outage has four parts: until someone notices, until someone answers, until the cause is found, until it is repaired. The program computes a month with four faults and tries out what each improvement would bring.</p>
{run('minutes')}
<p>Today each fault takes 70 minutes, and the month reaches 99.35 percent. Halving the number of faults, which is years of work, gives 99.68. A better alarm alone gives little. The largest gain comes from a habit that costs nothing: take the last change back first and look for the cause later. The search of 35 minutes falls out of the outage, because it happens when the users are already served again. With both habits the four faults cost 64 minutes in place of 280. If you set <code>find the cause</code> to 120, which is realistic for a strange fault, the difference becomes huge.</p>
<h3>First stop the bleeding</h3>
<p>So the rule is: mitigate first, understand later. A <b>mitigation</b> makes the pain of the users end without healing the cause. Three of them fit almost every fault. Take back what was changed last. Move the traffic away from the sick part. Switch off a function that is not vital, or let in fewer requests, as in the chapter on resilience. Prepare these three for each service and practise them, since then you do not need to understand anything at three in the morning in order to help.</p>
<p>It feels wrong to engineers, because evidence is lost when a process is restarted. Take a minute to save it, for example one copy that is taken out of the balancer and left alive, and the logs. Not an hour.</p>
<h3>Three jobs, three heads</h3>
<p>The commander holds the whole in view. She decides, she hands out tasks, and she keeps a list of what is known and what is being tried. The rules that Google uses call it the three Cs: coordinate, communicate, keep control. She does not search in logs. The moment she does, nobody leads. The operations lead is the only one whose group changes the system. Everybody else proposes. If two people change things at the same time, no effect can be assigned to a cause any more. The communications lead writes to support, to the bosses and to customers at fixed times, so that nobody has a reason to call the others.</p>
<p>All three jobs begin with one person, namely the one who was woken, and are given away as soon as someone else is there. The animation plays the same night twice, first without roles.</p>
{viz('sdzinc')}
<p>In the first night three able people were at work, and one of them knew all the time what had changed. Two of them searched in the same place, two changes hid each other, and the boss took the only head that was thinking. The outage lasted 95 minutes. In the second night it lasted 28. The decisive act was a question that somebody had time to ask: what has changed today.</p>
<h3>Say it early</h3>
<p>Many incidents become long because for an hour nobody wants to call it one. Two people fiddle with it, they do not want to disturb anyone, and they are ashamed to have been wrong. Google advises declaring early and often, since an incident that is declared and turns out to be nothing costs ten minutes. Fix the signs beforehand: a second team is needed, or customers notice it, or after half an hour you still do not know the reason. If one of them is true, it is an incident.</p>
<p>From three people on, open a shared document. It has four lines at the top that are always current: what is broken for whom, who has which role, what is being tried now, and when the next news will come. New helpers read it and ask nobody. Below it grows a list with times. It will be the skeleton of the postmortem.</p>
{tmpl('Messages in an incident', """
14:22  Declared. Incident 214, checkout. About 20 % of payments fail since 14:05. Users see "please try again".
       Lead: Asha. Work on the system: Ben. News: Chandra. Document: wiki.example/i/214
14:27  Ben takes back release 4f2a9c1. Expected effect: errors fall within 5 minutes.
14:30  To customers: Some payments fail at the moment. Nobody is charged twice. We are working on it. Next news at 15:00.
14:34  Errors at 0.1 %. We keep watching until 15:00. Nobody changes anything else until then.
15:00  Ended. Users were affected from 14:05 to 14:33. Postmortem: Ben, by Thursday.
""")}
<p>Look at the message to customers. It says what is not working, what they need not fear, and when they will hear more. It names no guess about the cause and no promise about the end. When you do not know something, say that you do not know it and when you will speak again. Silence is read as chaos.</p>
<h3>Long nights</h3>
<p>If it takes longer than some hours, plan it like a journey. The commander is replaced, and the handover is spoken aloud: you are now the commander, and the other one answers yes. In an incident that PagerDuty described for the SRE Workbook the commander changed every four hours. Tired people type the wrong command, and in an incident their hands hold the strongest rights in the house.</p>
<p>Keep one more thing in mind when you design. The tools for the emergency must not depend on the patient. If the login for the console runs through the service that is down, if the chat stands on the same cloud, if the runbook lies in the wiki that nobody can open, you are locked out. Both events in the last lesson of this chapter show it. Print the most important page if you must.</p>
<h3>The best engineer is not always the best commander</h3>
<p>People often think that the one with the deepest knowledge should lead. He is needed at the hose. Leading an incident needs a calm voice, the courage to decide with half of the facts, and the habit of asking again after five minutes. Many teams found their best commanders among people who do not know the code of the service at all. It can be learned, and it is learned by practising on quiet days.</p>
<p>Keep the order of the first hour: say that it is an incident, give three people three jobs, undo what was changed, tell the world, and only then ask why.</p>
''', kw=['incident commander', 'operations lead', 'communications lead', 'mitigation', 'MTTR', 'rollback', 'declare', 'status page', 'handover', 'break glass'])

K.lesson('postmortem', 'The postmortem: paid for already, so read it', f'''
<h3>Two hospitals</h3>
<p>In one hospital a nurse gives a patient the wrong medicine. The patient recovers. The director has her name written on a board, and she must apologise. In the next year this hospital reports no mistakes at all, and the director is proud. In another hospital the same thing happens. There they ask how it was possible. The two bottles had the same colour, stood side by side, and the night shift had two people for thirty beds. The bottles get different caps. In the next year this hospital reports three times as many mistakes as before, and fewer patients are harmed.</p>
<p>The first hospital has become blind. Mistakes still happen there, and nobody talks about them. The second has learned to see. A <b>postmortem</b> is the paper that the second hospital writes. It is a record of an incident: what happened, whom it hurt, how it was ended, why it was possible and what will be changed. We take over the hospital completely, apart from one thing. A server does not mind if we break it again on purpose to see whether the new cap helps.</p>
<h3>Blameless does not mean harmless</h3>
<p>The paper is written <b>without blame</b>. It assumes that everybody acted sensibly with what he knew at that moment. This is not politeness. It is the only way to get the facts. If the person who typed the command fears for his job, the paper will say that the server behaved strangely, and the next person will type the same command.</p>
<p>It has a practical side too. You cannot repair people, but you can repair systems. The sentence that Ben forgot the eighth server leads nowhere, for Ben will not forget it again and the next person will. The sentence that nothing compared the versions of the eight servers leads to a check that takes a day to build. So write roles in place of names, and whenever you find a human error, take it as the beginning of the search and not as its end. Ask what made the wrong action look right.</p>
<p>Blameless does not mean soft. It must be said clearly what was missing, also when this is unpleasant for a team or a manager. Everything may be named that can be changed.</p>
<h3>There is not one root</h3>
<p>People like to speak of the root cause, as if there were one. Look at any real outage and you find a row of conditions, and each was needed. A fault was in the code. The test did not cover it. The release went to all servers at once. The alarm came after 20 minutes. The way back was not practised. If one of them had been missing, it would have been a small thing. Therefore speak of contributing causes, and ask about each of the layers.</p>
{table(['Layer', 'Question', 'A typical answer', 'A change that lasts'], [
    ['It could arise', 'Why was the fault possible', 'A field may be empty and the code did not expect it', 'A type that cannot be empty, a check at the border'],
    ['It was not caught', 'Which test could have seen it', 'The test data was too friendly', 'Use real data, cut down, in the test'],
    ['It spread', 'Why did it reach everybody', 'The setting went to all servers in seconds', 'Release in steps'],
    ['It was seen late', 'What should have told us', 'There was an alarm only for the processor', 'An alarm on the burn rate'],
    ['It lasted', 'What slowed the repair', 'Nobody had the rights to switch it off', 'A switch for each new function, and practice']])}
<p>The table is a tool for your meeting. Go through the five rows and write at least one line in each. Most teams stop after the first, repair the code, and have the next outage with another fault through the same four holes.</p>
<h3>Tasks that change something</h3>
<p>The value of the paper lies in its tasks. Compare two of them. The first says: be more careful with releases. The second says: the release tool stops when the servers run different versions, Ben, 20 December. The first cannot be finished, so nobody will ever finish it. A good task has an owner, a date, and a state that can be checked. And there are kinds that differ in strength. Weakest is a warning or a training. Better is a checklist. Better still is a machine that checks. Best is a design in which the mistake cannot be made at all.</p>
<p>Take few tasks and finish them. Three that are done are worth more than fifteen in a list that everybody has stopped reading. Put them into the same plan as the features, because a separate list is a graveyard. Once a month look at which are open and how old they are.</p>
{tmpl('Postmortem', """
Title:        Payments failed after release 4f2a9c1            Date: 3 December     Status: reviewed
Impact:       28 minutes, 14:05 to 14:33. 41,200 payments failed, about 9,000 people did not come back that day.
              17 % of the budget of 28 days was used.
How we knew:  the alarm CheckoutBurnsFast at 14:12, seven minutes after the start.
What happened (all times with a source: chart, chat or log)
  14:03       release 4f2a9c1 to all 20 copies
  14:05       first failures, only for baskets with a voucher
  14:12       alarm   14:22 declared   14:27 release taken back   14:33 normal
Contributing causes
  1. The new code expected a currency in every voucher. 3 % of the old vouchers have none.
  2. The test data has only new vouchers.
  3. The release went to all copies at once, because a canary was optional.
  4. Ten minutes passed between the alarm and the first question about the release.
What went well:  taking it back took six minutes. Support had a text for customers after eight.
Where we had luck:  it was a Tuesday afternoon and not the Friday of the sale.
Tasks
  Canary of 5 % for 30 minutes is no longer optional     owner Asha    10 December    prevents the spread
  Nightly copy of 1,000 real vouchers for the tests      owner Ben     17 December    finds the fault earlier
  The alarm message shows the last release               owner Chandra  8 December    shortens the search
""")}
<p>Read the line about luck twice. It is the most honest question in the form. Luck will be missing next time, so each entry there is a hidden task. The line about what went well has a purpose as well. Whatever saved you should be protected and not be tidied away in the next year.</p>
<h3>When to write one, and what to do with it</h3>
<p>Decide this before the incident. The list in the SRE book can be taken over: users felt it above a certain limit, data was lost, somebody had to step in by hand, it took too long, or a person noticed it before the monitoring did. Anyone may also ask for one. Write it within a few days, because memory fades quickly and then rebuilds itself to look more sensible than it was.</p>
<p>Somebody from outside the incident reads it and asks whether the causes go deep enough and whether the tasks fit them. Then everybody in the company may read it. The best use comes months later. Read ten old ones side by side and you see patterns that no single one shows, for example that six of ten began with a changed setting. That is worth a project of its own. New colleagues who read them learn more about the system than from any drawing.</p>
<h3>A paper is not learning</h3>
<p>Some companies fill in the form for each trifle, and nobody reads it. The document is only the trace that the learning leaves. If the meeting is a hearing, or if everybody knows that the tasks will be dropped, stop writing them and first repair that. An outage is the most expensive lesson your company buys. The money has been spent. Only the reading is still open.</p>
<p>So describe what happened without judging anyone, look for the reason in every layer, and leave with three tasks that somebody will really finish.</p>
''', kw=['postmortem', 'blameless', 'contributing causes', 'root cause', 'action items', 'timeline', 'human error', 'near miss'])

K.lesson('casebook', 'Two days in Northern Virginia', f'''
<h3>Reading other people\u2019s postmortems</h3>
<p>Pilots read the reports about accidents of airlines they have never flown with. They do not do it out of curiosity. The next strange noise in their own cockpit may be the one from page 14. The large cloud companies publish such reports, and they are the best free textbook in our field. We read two of them together, both about the region us-east-1 of Amazon Web Services in Northern Virginia, four years apart. You have met single pieces of them in earlier chapters. Now we put the whole together and use the five layers from the last lesson.</p>
<h3>7 December 2021: a crowd on a small bridge</h3>
<p>AWS keeps a private network for its own basic services, such as monitoring, name lookup and parts of the control of EC2, its rented machines. The network of the customers is separate. Between the two stand network devices that carry the traffic across, like bridges between two islands.</p>
<p>At 7:30 in the morning, Pacific time, an automatic activity began to add capacity to one of the services. It caused many programs in the private network to behave in an unexpected way. They opened a great number of connections across the bridges. The devices were overwhelmed, answers came late or not at all, and the programs tried again. So the load that kept the bridges full was made by the very programs that suffered from it, which is the loop you know from the chapter on resilience. Those programs had well tested rules to step back in such a case. A hidden fault prevented the rules from working well enough on that day.</p>
<p>Then the second act began, and it is the reason why this report belongs into this chapter. The monitoring data had to cross the same bridges. The engineers lost their instruments and had to work from logs. Their first good step was at 9:28, when they moved the internal name lookups off the crowded way. That removed some errors and not the crowd. The tools for deploying changes were slowed down too, so each repair took longer than usual. At 1:34 in the afternoon the crowd was clearly smaller, and at 2:22 all devices had recovered. Some services needed until the evening to work off what had piled up. The page with the state of the services could not switch to its standby region and was updated only from 8:22 on, through a banner, and customers could not open support cases until 2:25.</p>
{story('The bridge between two networks', '7 December 2021, AWS Northern Virginia', '<p>About seven hours from the first connection storm to healthy devices. AWS switched off the automatic activity that had set it off, repaired the fault in the way its clients step back, added protection to the network devices, and announced a new page for the state of its services as well as a support system that runs in several regions at once. Machines of customers that were already running went on running. What failed was mostly the ability to start, change and see things.</p>', 'https://aws.amazon.com/message/12721/')}
<h3>19 and 20 October 2025: the plan that was too old</h3>
<p>DynamoDB is a database service that countless programs use, and many services of AWS itself use it as well. Its address in the region leads to a very large number of load balancers. Because they come and go, a program keeps the DNS record up to date, and for safety it consists of two parts. The <b>planner</b> writes a plan from time to time, which is a list of balancers. The <b>enactor</b> brings the newest plan to DNS. There are three enactors, independent of each other in three zones, so that the death of one does not matter. Before one of them begins to apply a plan, it checks that this plan is newer than the active one. Old plans are removed by a clean-up.</p>
<p>Each of these decisions is good. Read them again and look for the gap before you play the animation.</p>
{viz('sdzdns')}
<p>One enactor was unusually slow. It had looked once, at the start, and its plan was newer at that time. While it was stuck, newer plans were made, and a second enactor applied one of the newest. Then the slow one came free and wrote its old plan over it, with a permission that had long expired. At about the same time the second one cleaned up. It removed plans that were many generations older than its own, and one of them was now the active one. With the plan all addresses vanished from the record. At 11:48 in the evening of 19 October the name of the database led to nothing.</p>
<p>The automation could not repair this, because the state that it found was one that it did not know. People had to do it. The program below is a small model of the race, first with the check at the start only, then with a check in the moment of writing.</p>
{run('race')}
<p>In the first run the slow worker was allowed to go on, with a permission from another time. The clean-up kept plans 3 and 4, and the record asked for plan 2. In the second run the check and the writing are one step, so plan 2 was refused. We also taught the cleaner never to delete what is in use, which would have been enough on its own. You have met this pattern three times in this course: as the write skew between two doctors, as the lock that had expired while its holder slept, and as the lease that Memcache uses. Its cure has the same shape each time. The store itself must compare at the moment of the change, with a version, a condition or a fencing number.</p>
<h3>Why it did not end with the repair</h3>
<p>By 2:25 in the morning the record was right again, and by 2:40 the last wrong answers had left the caches. But EC2 keeps track of the physical machines on which it places the rented ones, and a manager holds a lease on each of them. These leases had run out, since renewing them needs DynamoDB. Now the manager tried to renew all of them at once. The work took so long that the leases timed out again before it was finished, and it began anew. The report calls it congestive collapse. No program was broken, and nothing went forward, a metastable state just as in the chapter on resilience. The engineers found no ready recipe for this case. At 4:14 they let in less work and restarted some of the managers, and by 5:28 all leases were there again. Then came the backlog of the network settings, then load balancers that took out healthy machines because their checks were confused by the delay. At 1:50 in the afternoon, 14 hours after the start, starting machines worked normally again.</p>
{story('An empty record and its long shadow', '19 and 20 October 2025, AWS Northern Virginia', '<p>The fault in DNS was repaired after a good two and a half hours, and the consequences took until the afternoon. AWS switched off the automation for these records in the whole world until the race is removed and a protection against wrong plans is in place. It announced a limit for the speed at which a load balancer may take machines out, a test for the recovery of the manager under load, and a better brake for work that waits in line. Customers who had their tables in several regions could reach the copies elsewhere, with a delay in copying from and to this region.</p>', 'https://aws.amazon.com/message/101925/')}
<h3>What both days have in common</h3>
{table(['Layer', '7 December 2021', '19 and 20 October 2025'], [
    ['The trigger', 'An automatic activity, meant to help', 'An automatic update, run many times before'],
    ['The hidden fault', 'Clients that did not step back properly', 'A check that was out of date when it was used'],
    ['How it spread', 'Many services shared the same bridges', 'Many services depend on the same database'],
    ['What slowed the repair', 'No monitoring, slow deployment tools', 'A state that automation did not know, and no recipe for the leases'],
    ['The long end', 'Work that had piled up', 'Leases, network settings, health checks']])}
<p>In neither case was there a broken disk, an attack or a foolish person. Good automation met a condition that nobody had tried. In both cases the first cause was over long before the outage was. The restart of a large system is an operation of its own, with its own crowds, and it has to be tested like everything else.</p>
<h3>What you do with it on Monday</h3>
<p>You cannot repair AWS. You can ask your own system the same questions. Would we see anything if our monitoring lost its network. Do our health checks have a limit on how much they may remove. Is there an operation in which a check and its use lie apart in time. What happens if all copies start at the same moment with nothing in memory. Which of our own services need this region, although we never decided it. The last question is the hardest one. The chapter on several regions takes it up.</p>
{ladder(
    '<p>We promise how often a service works. If it breaks the promise too quickly, a bell wakes somebody. That person first makes it work again, and later all of us find out why it could happen.</p>',
    '<p>Count good requests at the load balancer, over 28 days. Page on the burn rate with a long and a short window. Undo the last change first. Write a postmortem without blame and with three real tasks.</p>',
    '<p>Derive alarm limits from the share of budget you accept to lose, and check detection and reset time against real history. Give one person the lead. Keep the tools of the emergency independent of the patient.</p>',
    '<p>Large outages are sustained by feedback and by untested recovery paths, not by the trigger. Look for checks separated from their use, unbounded automatic removal, and cold start work that grows with the age of the backlog.</p>')}
{setup('Tools for this chapter', [
    ('Nothing to install', 'All programs of this chapter use plain Python.'),
    ('Alarms, if you like', 'Prometheus with its Alertmanager is free and runs on Windows, macOS and Linux. Its web page offers the programs as archives. <code>promtool check rules rules.yml</code> checks the file of the third lesson.'),
    ('A page for the rota', 'A shared calendar is enough for a small team. Write the names of the first and second person of each week, and a phone number.')])}
{lab('A fire drill for your team', 'Take a service that you run, or the shop of the last chapter. Write an objective and the policy page. Compute the limits for three pairs of windows for your own period. Then invite two friends for an hour. Choose a real report from this lesson and invent a similar fault in your service. You play the system and answer their questions with invented charts. Give one of them the lead. Stop the time until the first mitigation. At the end write a postmortem about the drill itself, with the three things that you could not find or were not allowed to do. Repeat it after a month and compare the times.')}
{grow('Write a runbook page for one alarm and let a colleague follow it without your help.', 'Replay three months of your own error rates against the pairs of windows and count pages and misses.', 'Read ten postmortems of your company side by side and name the layer that failed most often.')}
<h3>It will not be this fault next time</h3>
<p>After reading such a report teams check whether they have the same bug. Usually they do not, and they are relieved. The bug is the least transferable part. What transfers is the shape: help that turns into harm when it is not limited, knowledge that is old when it is used, and a way back that nobody has walked.</p>
<p>Read one such report each month, and always ask in which row of the table your own system would have stood.</p>
''', kw=['AWS 2021', 'AWS 2025', 'us-east-1', 'DynamoDB', 'race condition', 'DNS', 'congestive collapse', 'control plane', 'lease', 'check then act'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Objectives</b>: good events divided by valid events, counted near the user, over a rolling window, with a signed page of consequences.',
    '<b>Alarms</b>: page, ticket or record. Wake people for symptoms that cannot wait.',
    '<b>Burn rate</b>: error rate ÷ (1 − SLO). Rate 1 empties the budget exactly at the end of the window.',
    '<b>14.4</b>: 2 percent of the budget in one hour, 0.02 × 720. A long window for weight, a short one to stop in time.',
    '<b>On call</b>: at most two incidents a shift, a runbook for each alarm, and protected time to remove causes.',
    '<b>Incidents</b>: declare early, one leads, one repairs, one talks. Undo first, understand later.',
    '<b>Postmortems</b>: no blame, five layers, few tasks with owner and date.',
    '<b>Two days at AWS</b>: a crowd that fed itself, and a permission that was too old.'],
    'Next: how to change code and settings so that most of these nights never happen.')}
{files('Two tasks: decide whether an alarm rings, and refuse an old plan.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a burn rate of 1 mean?', ['One request has failed', 'The error budget lasts exactly until the end of the window', 'One percent of the requests fail', 'The budget is used up in one hour'], 1, 'It is measured against the promise.', 'At rate 1 the service fails exactly as often as the goal allows. One percent would be a rate of 10 with a goal of 99.9. One hour would be a rate of 720 with a window of 30 days.')
K.quiz('e', 'Who should change the system during an incident?', ['Everybody who has an idea', 'Only the group around the operations lead', 'The incident commander', 'The manager'], 1, 'Two hands at one switch hide each other.', 'If several people change things at once, nobody knows which change had which effect. The commander must keep the overview and loses it when she starts to type. The others bring ideas to her.')
K.quiz('e', 'What is the first aim in an incident?', ['Find the root cause', 'End the harm for the users', 'Find out who did it', 'Write the postmortem'], 1, 'First stop the bleeding.', 'Mitigation comes first, often by taking back the last change. The search for the cause can wait until users are served again. Who did it is never the question.')
K.quiz('e', 'An indicator is best written as', ['the average latency', 'good events divided by valid events', 'the number of errors per day', 'the load of the processor'], 1, 'It should lie between 0 and 100 percent.', 'This form can be added over servers and days and gives the budget directly. An average hides the tail. A number of errors says nothing without the number of requests, and a processor load is no experience of a user.')
K.quiz('m', 'The app server crashed for five minutes. Its own log shows an availability of 100 percent for this time. Why?', ['The log is broken', 'Requests that found no program were never counted', 'Five minutes are too short', 'The clock stopped'], 1, 'A dead program writes nothing.', 'Failed requests that never reach the program are missing in its log. The load balancer in front sees them. The log works as designed, it only stands in the wrong place.')
K.quiz('m', 'Why does a burn rate alarm need a short window beside the long one?', ['To save memory', 'So that it stops soon after the trouble has ended', 'To catch slower leaks', 'Because the tool demands two'], 1, 'Somebody has to say that the tap is closed.', 'The long window stays high until the bad minutes have left it. The short one falls at once and silences the alarm. Slow leaks are caught by longer windows with lower limits and not by short ones.')
K.quiz('m', 'A service has 12 requests per hour and a goal of 99.9 percent. One request fails. What happens with the rule of 14.4 over one hour?', ['Nothing, one failure is normal', 'It pages, since 1 of 12 is a burn rate of about 83', 'It writes a ticket', 'The rate is 1'], 1, '8.3 percent divided by 0.1 percent.', 'With so little traffic every single failure looks like a disaster. That it is normal is true in life and not in the formula. Add artificial requests, join small services or let the client retry.')
K.quiz('m', 'Which task from a postmortem is the strongest?', ['Everybody shall be more careful', 'A training about releases', 'A checklist for releases', 'The release tool refuses to go on when the canary fails'], 3, 'What works on a day when nobody thinks of it?', 'The last one works without the attention of anyone. A checklist helps as long as it is read. Training fades, and care is no task at all, because it can never be finished or checked.')
K.quiz('h', 'The window of your goal is 28 days. You want a page when 2 percent of the budget are lost within one hour. Which burn rate is the limit?', ['14.4', '13.4', '28', '6'], 1, 'Hours in the window times the share.', '28 days are 672 hours, and 0.02 × 672 = 13.44. The famous 14.4 belongs to 30 days. The mistake is small here and large for a window of 7 days, where the limit would be 3.4.')
K.quiz('h', 'In October 2025 a worker checked that its plan was newer than the active one and still overwrote a newer one. Which change removes the fault?', ['A third worker', 'A faster network', 'Compare and write in one step, or refuse plans with a lower number in the store', 'A longer pause before cleaning up'], 2, 'The check was true, long ago.', 'The gap between check and use is the fault, so both have to happen at the same moment, at the store. More workers make the race more frequent. A faster network or a longer pause make it rarer and do not remove it.')
K.quiz('h', 'A leak lets 0.25 percent of the requests fail for days. The goal is 99.9 percent. Which rule reports it?', ['14.4 over one hour', '6 over six hours', '1 over three days', 'None, it is within the goal'], 2, 'The burn rate is 2.5.', 'A rate of 2.5 is above 1 and below 6, so only the third rule sees it, as a ticket. It is not within the goal, since it would use the whole budget in 12 days.')
K.quiz('x', 'After a long outage the cause has been repaired, but the service does not recover. Leases expire faster than they are renewed. What is the best next step?', ['Restart everything at once', 'Let in less work, so that what is begun can be finished, then open slowly', 'Raise the number of retries', 'Wait'], 1, 'Work that is never finished is the fuel.', 'The system is in a stable bad state. Only if the load falls below the point at which work can be finished does it come out, and this is what AWS did at 4:14. Restarting all at once creates the same crowd again, retries add to it, and waiting does not change a loop that feeds itself.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'The goal is 99.5 percent. 2 percent of the requests fail. What is the burn rate?', '4', 'Divide by the budget.', ['Budget: 100 − 99.5 = 0.5 percent.', 'Error rate: 2 percent.', eq('2 ÷ 0.5 = 4')], check=4)
K.calc('e', 'How many minutes of full outage does a goal of 99.95 percent allow in 30 days?', '21.6', '30 days have 43,200 minutes.', ['Budget: 0.05 percent = 0.0005.', '43,200 × 0.0005.', eq('21.6 minutes')], check=21.6)
K.calc('m', 'The window of the goal is 30 days. A page shall come when 5 percent of the budget are used within 2 hours. What burn rate is the limit?', '18', 'Share × window ÷ alarm window.', ['30 days are 720 hours.', '0.05 × 720 = 36.', eq('36 ÷ 2 = 18')], check=18)
K.calc('m', 'The goal is 99.9 percent. Suddenly 5 percent of the requests fail. After how many minutes does the one hour window reach a burn rate of 14.4? (one decimal)', '17.3', 'Window × limit ÷ burn rate.', ['Burn rate of the fault: 0.05 ÷ 0.001 = 50.', 'Share of the window that must be filled: 14.4 ÷ 50 = 0.288.', eq('60 × 0.288 = 17.3 minutes')], check=17.3, tol=0.05)
K.calc('m', 'A service handles 4 million requests in 28 days with a goal of 99.9 percent. An incident lets 1,000 requests fail. How many percent of the budget did it use?', '25', 'First the budget in requests.', ['Budget: 4,000,000 × 0.001 = 4,000 requests.', 'Used: 1,000.', eq('1,000 ÷ 4,000 = 25 percent')], check=25)
K.calc('h', 'A service has 6 faults a month of 50 minutes each. A better practice cuts the duration to 15 minutes. How many minutes of outage per month are saved?', '210', 'Compare the two sums.', ['Before: 6 × 50 = 300 minutes.', 'After: 6 × 15 = 90 minutes.', eq('300 − 90 = 210')], check=210)
K.calc('h', 'An incident costs 6 hours of work. A team of 8 engineers with 40 hours a week wants to spend at most 5 percent of its time on incidents. How many incidents per week does this allow? (one decimal)', '2.7', 'Hours of the team first.', ['8 × 40 = 320 hours.', '5 percent: 16 hours.', eq('16 ÷ 6 = 2.7')], check=2.7, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('ring', 'h', 'Does it ring?',
         '<p>Write <code>rings(errors, slo, long, short, limit)</code>. errors is a list with the share of failures (0 to 1) of each minute, the last entry is now. slo is a number such as 0.999. long and short are window lengths in minutes. Return True if the average burn rate over the last long minutes and also over the last short minutes is at least limit. Minutes before the beginning of the list count as free of failures, so always divide by the full window. Allow a tolerance of 1e-9.</p>',
         '''
def rings(errors, slo, long, short, limit):
    # your code here
    return None
''', [('rings([0.0] * 50 + [1.0] * 10, 0.999, 60, 5, 14.4)', True), ('rings([1.0] * 10 + [0.0] * 5, 0.999, 60, 5, 14.4)', False), ('rings([0.02] * 30, 0.999, 60, 5, 14.4)', False), ('rings([0.02] * 44, 0.999, 60, 5, 14.4)', True), ('rings([0.02] * 60, 0.99, 60, 5, 14.4)', False)],
         '''
def rings(errors, slo, long, short, limit):
    budget = 1 - slo

    def burn(window):
        return sum(errors[-window:]) / window / budget

    return burn(long) >= limit - 1e-9 and burn(short) >= limit - 1e-9
''', 'Write a small function for the burn rate over one window and call it twice.', '<p>The first test is the outage in its tenth minute. The second one is the time after the repair: the hour still looks terrible, but the last five minutes are clean, so the bell is silent. Tests three and four lie on both sides of the 43.2 minutes of the lesson. In the last one the same errors meet a goal of 99 percent, and the burn rate is only 2. If you divide by the number of entries in place of the window, the alarm rings right after every start of the service.</p>')
K.assign('plans', 'm', 'Refuse the old plan',
         '<p>Write <code>apply(writes)</code>. writes is a list of tuples (plan, action) in the order in which they reach the store. The action <code>"set"</code> wants to make this plan the active one. It is allowed only if the number is larger than the active number (which starts at 0). The action <code>"clean"</code> wants to delete all plans with a smaller number than this plan, but never the active one. Return a tuple (active, deleted), where deleted is the sorted list of the plans that were deleted. A plan exists from the moment it was mentioned in a set, also if the set was refused.</p>',
         '''
def apply(writes):
    # your code here
    return 0, []
''', [("apply([(1, 'set'), (4, 'set'), (2, 'set'), (4, 'clean')])", (4, [1, 2])), ("apply([(1, 'set'), (3, 'clean')])", (1, [])), ("apply([(2, 'set'), (1, 'set')])", (2, [])), ("apply([])", (0, [])), ("apply([(1, 'set'), (2, 'set'), (3, 'set'), (3, 'clean'), (5, 'set'), (5, 'clean')])", (5, [1, 2, 3]))],
         '''
def apply(writes):
    active, known, deleted = 0, set(), set()
    for plan, action in writes:
        if action == "set":
            known.add(plan)
            if plan > active:
                active = plan
        else:
            old = {p for p in known if p < plan and p != active}
            deleted |= old
            known -= old
    return active, sorted(deleted)
''', 'Compare in the same step in which you write, and leave the active plan out when you clean up.', '<p>The first test is the night of 19 October. The late plan 2 is refused, so the clean-up removes only plans that nobody uses. The second test shows the other protection: somebody cleans up everything below 3, although plan 1 is still in use, and it survives. Each of the two rules alone would have prevented the empty record. Real systems should have both, because the next fault will break one of them.</p>')

K.must('Indicator', 'SLI = good events ÷ valid events, counted at the load balancer, over 28 or 30 days.')
K.must('Burn rate', 'Error rate ÷ (1 − SLO). Time until empty = window ÷ burn rate.')
K.must('Limits', '14.4 (1 h and 5 min) and 6 (6 h and 30 min) page, 1 (3 days and 6 h) writes a ticket. Limit = share × window ÷ alarm window.')
K.must('First hour', 'Declare, give roles, undo the last change, tell the users, then search for the cause.')
K.must('Postmortem', 'No blame. Ask why it arose, was not caught, spread, was seen late, lasted. Three tasks with owner and date.')

T = K.topic(
    slug='sd-sre', topic='sd-sre', step=(1, 'See it and change it safely', 'sd-p1', 'How you see what a running system does, how much failure you allow, and how you change code, settings and data without hurting anyone.', 'Advanced'),
    title='SLOs, incidents and postmortems', short='SLOs and incidents', badge='7.2', minutes=150,
    lead='How much failure you allow, when a machine may wake a person, and what that person does then. Objectives that mean something, the arithmetic behind the famous 14.4, a month of alarms replayed, life with the pager, the first hour of an incident, postmortems without blame, and two long days at AWS read from its own reports.',
    desc='SRE, SLI, SLO, error budget, error budget policy, burn rate, multiwindow multi burn rate alerts, 14.4, on-call, runbook, toil, incident commander, mitigation, MTTR, blameless postmortem, AWS 7 December 2021, AWS 20 October 2025, DynamoDB DNS',
    summary='From an honest objective to burn rate alarms with the maths, on-call that people can bear, incidents with roles, blameless postmortems, and the AWS events of 2021 and 2025.',
    keywords=['SLO', 'error budget', 'burn rate', '14.4', 'incident', 'postmortem', 'on-call', 'runbook'],
    recap='<p>Promise what users need, wake people by the speed at which the promise is being broken, undo before you understand, and learn without blame.</p>',
    added='2026-12-25')
