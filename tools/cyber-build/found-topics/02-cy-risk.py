# Foundations 1.2: risk in numbers. Checked against NIST SP 800-30 Rev. 1 (Guide for Conducting Risk Assessments,
# 2012), NIST SP 800-37 Rev. 2 (Risk Management Framework, 2018, seven steps), ISO/IEC 27005:2022, the CompTIA
# Security+ SY0-701 objectives (control categories and types, SLE, ARO, ALE, RTO, RPO, MTTR, MTBF), the Open Group
# FAIR standard (O-RA), Bruce Schneier, "Attack Trees", Dr. Dobb's Journal (December 1999), and Microsoft's STRIDE
# (Kohnfelder and Garg, 1999).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk

chapter('cy-risk')
K = Kit()

K.code('ale', r'''
# Quantitative risk: how much money a risk is expected to cost each year
asset_value = 2000000        # AV: value of the customer database in rupees
exposure_factor = 0.4        # EF: share of the value lost in one incident (40%)
aro = 0.5                    # ARO: incidents expected per year (once every 2 years)

sle = asset_value * exposure_factor      # single loss expectancy: cost of ONE incident
ale = sle * aro                          # annualised loss expectancy: cost per YEAR
print("SLE (one incident):", sle)
print("ALE (per year):    ", ale)

# A control cuts the ARO to 0.1 and costs 60,000 rupees a year. Is it worth it?
ale_after = sle * 0.1
control_cost = 60000
value = ale - ale_after - control_cost
print("ALE after the control:", ale_after)
print("value of the control per year:", value)
if value > 0:
    print("worth buying")
else:
    print("costs more than it saves")
''')

K.code('register', r'''
# A small risk register: each risk gets likelihood and impact from 1 to 5
risks = [
    ["phishing", 4, 3],
    ["laptop theft", 3, 2],
    ["ransomware", 2, 5],
    ["website down", 3, 3],
    ["flood in server room", 1, 4],
]

def zone(score):
    if score >= 16:
        return "critical"
    if score >= 10:
        return "high"
    if score >= 5:
        return "medium"
    return "low"

for r in risks:
    r.append(r[1] * r[2])          # score = likelihood x impact

risks.sort(key=lambda r: r[3], reverse=True)
appetite = 8
for name, likelihood, impact, score in risks:
    action = "treat" if score > appetite else "accept and watch"
    print(name, "| score", score, "|", zone(score), "|", action)
''')

K.code('attack_tree', r'''
# An attack tree: a leaf is a cost. A node is ("AND", children) or ("OR", children).
tree = ("OR", [
    ("AND", [1, 5]),        # take over an admin: phishing email AND beat MFA
    3,                      # SQL injection
    20,                     # bribe an insider
    ("AND", [4, 50]),       # steal a backup AND crack its encryption
])

def cheapest(node):
    if not isinstance(node, tuple):    # a leaf: its cost
        return node
    kind, children = node
    costs = []
    for child in children:
        costs.append(cheapest(child))
    if kind == "AND":
        return sum(costs)              # every step must be paid for
    return min(costs)                  # OR: the attacker picks the cheapest route

print("cheapest attack costs:", cheapest(tree), "thousand")

# The same tree with chances of success instead of costs
chance_tree = ("OR", [("AND", [0.3, 0.2]), 0.1, 0.5, ("AND", [0.2, 0.01])])

def success(node):
    if not isinstance(node, tuple):
        return node
    kind, children = node
    if kind == "AND":
        p = 1
        for child in children:
            p = p * success(child)
        return p
    fail = 1
    for child in children:
        fail = fail * (1 - success(child))
    return 1 - fail

print("chance the goal is reached:", round(success(chance_tree), 4))
''')

K.code('monte_carlo', r'''
import random

# FAIR style: simulate many years. Each month a breach happens with a small chance,
# and each breach costs a random amount between a low and a high estimate.
random.seed(1)
chance_per_month = 0.04
low, high = 200000, 1500000

years = []
for y in range(5000):
    loss = 0
    for month in range(12):
        if random.random() < chance_per_month:
            loss = loss + random.uniform(low, high)
    years.append(loss)

years.sort()
average = sum(years) / len(years)
print("average loss per year:", round(average))
print("years with no breach:", sum(1 for v in years if v == 0), "of", len(years))
print("1 year in 10 is worse than:", round(years[int(0.9 * len(years))]))
print("1 year in 100 is worse than:", round(years[int(0.99 * len(years))]))
''', long=True)

K.code('nines', r'''
# Availability and downtime: how many minutes per year can a service be down?
minutes_per_year = 365 * 24 * 60

for availability in [0.99, 0.999, 0.9999, 0.99999]:
    down = (1 - availability) * minutes_per_year
    print(str(availability * 100) + "% up ->", round(down, 1), "minutes down per year")

# Availability from failures: MTBF = mean time between failures, MTTR = mean time to repair
mtbf = 1000   # hours
mttr = 2      # hours
print("availability =", round(mtbf / (mtbf + mttr), 5))
''')

K.lesson('idea', 'What risk is and why we measure it', f'''
<h3>The packed lunch and the thunderstorm</h3>
<p>A family wants to go on a day&rsquo;s hike. On the table lie four things that might be packed: rain jackets, plasters, a rope and a snake bite kit. The rucksack is not large. The father has read an article on snakes and is in favour of the kit. The grandmother says: &ldquo;In 40 years I have never seen a snake here. But I have had blisters every single time.&rdquo;</p>
<p>They take the plasters and the jackets.</p>
<p>The grandmother has just done risk management. She did not ask what is the scariest thing. She asked how often something happens and how bad it is then. And she had noticed that the rucksack is not large.</p>
{wwh('<b>Risk</b> is the chance that a threat uses a vulnerability to harm an asset, combined with how much harm it would do. In one line: <b>risk = likelihood &times; impact</b>.',
     'Money, people and time are limited. Without measuring risk, teams fix whatever is loudest, not what is most dangerous. Measuring risk lets you compare very different problems (a flood, a phishing attack, a lost laptop) on one scale and spend where it matters most.',
     'List the assets, the threats and the weaknesses. Score each risk for likelihood and impact, with words (low to critical) or with money (expected loss per year). Sort the list, compare with the risk the business is willing to accept, and pick a response for each risk above that line.')}
<h3>The rucksack is never large enough</h3>
<p>This is the real reason why one measures risks. If a company had unlimited money and time, it could protect everything. It has neither. So every hour that somebody spends on the snake is missing for the blisters. Measuring risk means deciding what you will not do, and being able to give a reason for it.</p>
{src('NIST SP 800-30 Rev. 1, NIST SP 800-37 Rev. 2, ISO/IEC 27005:2022, the CompTIA Security+ SY0-701 objectives and the Open Group FAIR standard.')}
{scene('the school server room', '<p>A school keeps its marks server in a small room. The head teacher worries about three things: a hacker, a flood and a stolen laptop. Floods are rare here (once in 20 years) but would destroy the server. Laptops are stolen about once a year but hold only a few files. Phishing emails arrive every week, and one success could leak every student’s data. Ranking these by likelihood and impact shows that phishing training and backups matter far more than a waterproof door, even though the flood sounds scarier.</p>')}
<h3>Why the flood seems worse</h3>
<p>In the school the flood is the picture everyone has in mind: water, a dead server, a photo in the newspaper. The phishing email is a grey line in a mailbox. The brain takes pictures more seriously than numbers. This was useful as long as danger was a bear. With computers it leads us astray, since the most frequent dangers look like nothing at all.</p>
<p>So the two questions, how often and how bad, are above all a protection against your own imagination.</p>
{fxs(fx('Risk', 'risk = likelihood &times; impact', 'Likelihood: how often. Impact: how bad one event is. Both can be scores (1 to 5) or numbers (events per year, rupees).', key=True),
     fx('Inherent and residual risk', 'residual risk = inherent risk &minus; what the controls remove', 'Inherent risk is the risk before any control. Residual risk is what is left after controls. Some residual risk always stays.'))}
<h3>Before and after</h3>
<p>The second formula introduces two words. The risk as it is if you do nothing is the inherent risk. What remains after the jackets and the plasters is the residual risk. It is never zero. You can still twist your ankle.</p>
<p>If somebody tells you that after their measures there is no risk left, then they have either not understood it or want to sell you something. The honest question is: is what remains small enough for us? This limit is called risk appetite, and somebody has to have said it out loud.</p>
{note('Risk is never zero. The goal is to bring it down to a level the business accepts, called the <b>risk appetite</b>, at a sensible cost.', 'tip')}
''', kw=['risk', 'likelihood', 'impact', 'risk management', 'inherent risk', 'residual risk', 'risk appetite'])

K.lesson('matrix', 'Qualitative risk: the risk matrix', f'''
<h3>The table of the innkeeper</h3>
<p>An innkeeper in the mountains has to decide before the winter what he will do. He has little time and no statistics. So he calls his wife, the cook and the caretaker to a table and asks for each worry: how likely, from one to five? How bad, from one to five?</p>
<p>&ldquo;The pipe freezes.&rdquo; &ldquo;Four&rdquo;, says the caretaker. &ldquo;And how bad?&rdquo; &ldquo;Three.&rdquo; Twelve. &ldquo;The bridge is washed away.&rdquo; &ldquo;One.&rdquo; &ldquo;And if so?&rdquo; &ldquo;Five.&rdquo; Five. After half an hour there is a list, and they know what they are doing on Monday.</p>
<p>This is the oldest tool in the trade, and it is still the one with which nearly everyone begins.</p>
{viz('cyrisk')}
<h3>Five risks take their seats</h3>
<p>The animation first draws an empty board: across how often, upwards how bad. Then the risks come one after another. Phishing 4 times 3, twelve, into the red. The stolen laptop 3 times 2, six, yellow. Ransomware 2 times 5, ten, red. The flood 1 times 4, four, green.</p>
<p>At the end they are sorted, and a line is drawn at 8. This is the appetite. Whatever is above has to be dealt with. Below it one accepts and keeps an eye on it. Pull the control down to 4, as a cautious bank would, and suddenly nearly everything has to be dealt with. The risks have not changed. Only the patience has.</p>
{run('register')}
<p>The program prints the same list as a register, that is, a table that is looked at again each quarter. The most important word in it is the last one in each line: &ldquo;treat&rdquo;, or &ldquo;accept and watch&rdquo;. A register without this column is only a collection of worries.</p>
{table(['Score', 'Likelihood words', 'Impact words'], [
    ['1', 'Rare: may happen once in many years', 'Negligible: a small delay, no data lost'],
    ['2', 'Unlikely: could happen in a few years', 'Minor: a little data or a few hours lost'],
    ['3', 'Possible: about once a year', 'Moderate: a day of downtime, some customers affected'],
    ['4', 'Likely: several times a year', 'Major: large data leak, big fines, news stories'],
    ['5', 'Almost certain: monthly or more', 'Severe: the business may not survive, or lives are at risk']])}
<h3>Agree on the words beforehand</h3>
<p>&ldquo;Likely&rdquo; means something different to everybody. For the caretaker it is once a winter, for the wife once in ten years. If you do not agree on it, you multiply opinions about words. That is what this table is for. It says that a 3 means about once a year. Then you are no longer arguing about feelings but about a number of years, and with that one can check.</p>
{note('Matrix scores are labels, not real measurements. Do not add or average them across risks, and do not say a 12 is exactly twice a 6. Use them to sort and to start a conversation.', 'warn')}
<h3>Two mistakes that even professionals make</h3>
<p>The first: they calculate with the points as if they were kilos. Twelve is not twice six. It is a place in a queue.</p>
<p>The second is more important. A 1 times 5 and a 5 times 1 both give five and are entirely different things. One is a nuisance every week. The other is an event that ends the company. If a risk could end you, take it out of the matrix and talk about it separately, whatever the multiplication says.</p>
''', kw=['qualitative risk', 'risk matrix', 'heat map', 'risk register', 'likelihood score', 'impact score', 'appetite'])

K.lesson('ale', 'Quantitative risk: SLE, ARO and ALE', f'''
<h3>The broken cups in the café</h3>
<p>In a café cups break. One costs 8 euros. If it falls down, it is completely gone. 50 a year fall. This makes 400 euros a year. The owner sees robust cups at 9 euros, of which only ten a year would break. She does not have to think for long.</p>
<p>Someone who runs a café does this calculation in her head. The three short names that follow are the same calculation, with a tie on.</p>
{wwh('<b>Quantitative risk assessment</b> gives each risk a money value per year, so it can be compared with the cost of controls.',
     'A board must decide between buying a backup system, more training or cyber insurance. Money makes these choices comparable and easy to explain.',
     'Find the asset value (AV) and the share lost in one incident, the exposure factor (EF). Their product is the single loss expectancy (SLE). Multiply by the number of incidents expected per year, the annualised rate of occurrence (ARO), to get the annualised loss expectancy (ALE).')}
{fxs(fx('Single loss expectancy', 'SLE = AV &times; EF', 'AV is the asset value in money. EF is the fraction of that value lost in one incident, from 0 to 1.', key=True),
     fx('Annualised loss expectancy', 'ALE = SLE &times; ARO', 'ARO is how many incidents are expected per year. Once in 4 years is 0.25.', key=True),
     fx('Value of a control (safeguard)', 'value = ALE<sub>before</sub> &minus; ALE<sub>after</sub> &minus; annual cost of the control', 'Positive means the control saves more than it costs.', key=True))}
<h3>The three names, one at a time</h3>
<p>AV is what the thing is worth, the asset value. EF is which share of it is lost if it happens, the exposure factor. With the cup it is everything, so 1. With a database that is half destroyed 0.5. Multiplied together they give SLE: what does it cost once?</p>
<p>ARO is how often per year. 50 with the cups. Once in five years is 0.2. SLE times ARO gives ALE: what does it cost each year on average? That is all.</p>
{run('ale')}
<p>A database is worth 2,000,000. An incident destroys 40 percent: 800,000 once. It happens every two years: 400,000 a year. After the measure only 80,000 remain. So it saves 320,000 and costs 60,000 itself. What is left is 260,000 a year. &ldquo;worth buying&rdquo;.</p>
{steps('Worked example: should a shop buy a backup service?', [
    'The online shop’s order database is worth AV = 10,00,000 rupees. Ransomware would destroy 60% of its value, so EF = 0.6.',
    eq('SLE = 10,00,000 &times; 0.6 = 6,00,000 rupees'),
    'Ransomware is expected once every 5 years, so ARO = 0.2.',
    eq('ALE = 6,00,000 &times; 0.2 = 1,20,000 rupees per year'),
    'A backup service costs 30,000 a year and cuts EF to 0.05 (only a few hours of orders are lost). New SLE = 50,000, new ALE = 10,000.',
    eq('value = 1,20,000 &minus; 10,000 &minus; 30,000 = 80,000 rupees per year'),
    'The value is positive, so the backup service is worth buying.'])}
<p>Calculate the shop once with a pencil. The whole trick is in the last line: subtract the price of the measure as well. Many presentations leave this out and show only what is saved.</p>
<h3>Where the numbers come from</h3>
<p>Here people often stop and say: &ldquo;But I do not know how often it happens.&rdquo; Nobody knows exactly. But you know more than you think. How often did it happen in the last three years? In your industry? What did it cost others? Take a low and a high value, calculate both. If the measure pays off in both cases, then you do not need to know it more exactly.</p>
<p>And if it depends on the exact value, then you have found out what you have to look into. That is also a result.</p>
{note('ARO is a rate per year, not a probability. An event expected twice a year has ARO = 2. For rare events the ARO and the yearly probability are close, but they are not the same thing.', 'exam')}
''', kw=['quantitative risk', 'SLE', 'ALE', 'ARO', 'AV', 'EF', 'asset value', 'exposure factor', 'single loss expectancy', 'annualised loss expectancy', 'cost benefit', 'safeguard value'])

K.lesson('respond', 'What to do with a risk: four responses and control types', f'''
<h3>The wobbly chair</h3>
<p>A chair in the kitchen wobbles. There are four things you can do. You can throw it away. You can glue it. You can sell it to somebody who is fully aware of it, or insure yourself against falling off. Or you can leave it and say: &ldquo;It wobbles, I know, I sit down carefully.&rdquo;</p>
<p>There is no fifth. Every measure that you will ever read about belongs to one of these four.</p>
{table(['Response', 'Plain meaning', 'Example'], [
    ['Avoid', 'Stop doing the risky thing', 'Do not store card numbers at all, let a payment company handle them'],
    ['Reduce (mitigate)', 'Add controls to lower likelihood or impact', 'Patching, MFA, backups, training'],
    ['Transfer (share)', 'Move the money loss to someone else', 'Cyber insurance, a contract that makes a supplier pay for its mistakes'],
    ['Accept', 'Live with it, with a written sign off by someone senior', 'An old internal printer with a known bug, behind a firewall, worth little']])}
<h3>The first is forgotten the most</h3>
<p>People who like technology immediately reach for the glue. But the best answer is often to throw it away. A shop that lets a payment service handle the card numbers does not have to protect any. A form that no longer asks for the date of birth cannot lose one.</p>
<p>So first ask: do we have to do this at all?</p>
<h3>What you cannot sell</h3>
<p>With the third there is a misunderstanding. An insurance company pays money. It does not take over the angry customers, the bad night and the article in the newspaper. And it often pays only if you did what was in the contract. You share the damage, you do not get rid of it.</p>
{note('Accepting a risk is a real decision only when an owner with authority signs it, with a date to review. Ignoring a risk is not accepting it.', 'warn')}
{table(['Control category (what it is)', 'Examples'], [
    ['Technical (logical)', 'Firewalls, encryption, MFA, antivirus, access control lists'],
    ['Managerial (administrative)', 'Policies, risk assessments, security awareness programmes, hiring checks'],
    ['Operational', 'Guards checking IDs, backup procedures, patch routines, done by people'],
    ['Physical', 'Locks, fences, CCTV, badge readers, fire suppression']])}
{table(['Control type (what job it does)', 'Job', 'Examples'], [
    ['Preventive', 'Stops the attack from happening', 'Firewall rule, MFA, door lock'],
    ['Deterrent', 'Makes the attacker not want to try', 'Warning banner, visible cameras, legal notices'],
    ['Detective', 'Spots an attack that is happening or happened', 'Intrusion detection, log review, CCTV recording'],
    ['Corrective', 'Fixes the damage and restores normal', 'Restoring from backup, patching after an incident'],
    ['Compensating', 'A replacement when the normal control is not possible', 'Extra monitoring on an old machine that cannot be patched'],
    ['Directive', 'Tells people what to do', 'Policy saying "lock your screen", signs, procedures']])}
<h3>Sorting twice</h3>
<p>These two tables sort the same things in two different ways. The first asks: what is it made of? Technology, paper, people, concrete. The second asks: when does it act? Before, during or after.</p>
<p>The second one is more useful for thinking. Take your own list and put each measure under &ldquo;before&rdquo;, &ldquo;during&rdquo; or &ldquo;after&rdquo;. With most, everything lands under &ldquo;before&rdquo;: lock, firewall, password. If nothing is under &ldquo;during&rdquo;, you do not notice it when somebody is in. If nothing is under &ldquo;after&rdquo;, you stand there.</p>
<p>A camera is a good example of the fact that one thing can do several jobs. If it is visible, it deters. If somebody looks at the pictures, it detects. If nobody looks, it is decoration.</p>
{note('One control can belong to a category and a type at once. A CCTV camera is a physical control that is both deterrent (people see it) and detective (it records).', 'exam')}
''', kw=['risk response', 'avoid', 'mitigate', 'transfer', 'accept', 'cyber insurance', 'control categories', 'technical', 'managerial', 'operational', 'physical', 'preventive', 'detective', 'corrective', 'deterrent', 'compensating', 'directive'])

K.lesson('threat', 'Threat modelling: STRIDE and attack trees', f'''
<h3>Playing burglar in your own house</h3>
<p>You have locked yourself out. It is raining. You walk round the house and look at it for the first time with different eyes. The cellar window. The ladder that the neighbour always leaves outside. The spare key under the flowerpot. After ten minutes you are inside, and you no longer feel quite so good in this house.</p>
<p>Threat modelling is doing this on purpose, before it rains, and with a pencil.</p>
{table(['STRIDE threat', 'It breaks', 'Example', 'Control'], [
    ['Spoofing', 'Authenticity', 'Logging in with someone else’s stolen password', 'MFA, strong authentication'],
    ['Tampering', 'Integrity', 'Changing a price in a web request', 'Signatures, server side checks, hashes'],
    ['Repudiation', 'Non repudiation', 'A user says "I never sent that order"', 'Signed records, secure logs'],
    ['Information disclosure', 'Confidentiality', 'An error page shows the database password', 'Encryption, least privilege, safe error messages'],
    ['Denial of service', 'Availability', 'Flooding the login page', 'Rate limits, DDoS filtering, capacity'],
    ['Elevation of privilege', 'Authorisation', 'A normal user gets admin rights through a bug', 'Least privilege, patching, input checks']])}
<h3>Six questions for each door</h3>
<p>STRIDE is a reminder so that you do not only think of what you would think of anyway. Take one arrow in your drawing, for example from the browser to the shop, and ask it all six questions. Can someone pretend to be somebody else here? Can someone change something on the way? Could someone deny it afterwards? Does something get out? Can someone block it? Can someone do more than they are allowed to?</p>
<p>With most arrows you will answer four times &ldquo;no, because…&rdquo;. Write down the &ldquo;because&rdquo;. With the other two you have found your work.</p>
{viz('cyattacktree')}
<h3>The tree with the cheapest branch</h3>
<p>At the top is what the attacker wants: the customer data. Underneath, four paths. Taking over an administrator needs two things at the same time, an email for 1 and getting round the second factor for 5, so 6. A bug in the search form: 3. Bribing somebody: 20. Stealing a backup and cracking it: 54.</p>
<p>He needs only one of the four. So he takes the cheapest, for 3. All the rest is irrelevant for the moment. If you now make the encryption of the backup even better, this path costs 540 instead of 54, and nothing whatsoever has changed.</p>
{run('attack_tree')}
<p>The program finds the 3 as well. It also calculates the chance that at least one of the paths works: about 58 percent. Now go to the settings of the animation and repair the search form. The cheapest path is now the administrator, 6. Then you repair that. This is how one works through a tree: always the lowest branch, and after each cut look again.</p>
{fxs(fx('Attack tree with costs', 'AND node: cost = sum of children &nbsp;&nbsp; OR node: cost = smallest child', 'The attacker pays for every step of an AND route, and picks the cheapest OR route.', key=True),
     fx('Attack tree with chances', 'AND node: p = p<sub>1</sub> &times; p<sub>2</sub> &times; ... &nbsp;&nbsp; OR node: p = 1 &minus; (1 &minus; p<sub>1</sub>)(1 &minus; p<sub>2</sub>)...', 'Assumes the steps are independent and that the attacker tries every OR route.'))}
<h3>Draw it with other people</h3>
<p>The nicest thing about the tree is not the calculation. It is the evening when four people stand in front of a whiteboard and the woman from accounts says: &ldquo;But you can also simply call Mr Berger, he gives everybody the password.&rdquo; No tool in the world would have found this branch.</p>
{note('Fix the cheapest route first. Making an expensive route even more expensive does nothing while a cheap route is still open.', 'tip')}
''', kw=['threat modelling', 'STRIDE', 'spoofing', 'tampering', 'repudiation', 'information disclosure', 'denial of service', 'elevation of privilege', 'attack tree', 'Schneier', 'AND OR node'])

K.lesson('simulate', 'Better numbers: FAIR and Monte Carlo simulation', f'''
<h3>The two brothers with the same income</h3>
<p>Two brothers each earn 30,000 a year on average. One is a postman and gets 2,500 every month. The other paints pictures. For nine years he earns nothing, and in the tenth he sells one for 300,000. On average exactly the same. But only one of them can pay the rent.</p>
<p>With risks one has to know which brother one has in front of one. The average does not tell you.</p>
{wwh('<b>Monte Carlo risk simulation</b> plays out thousands of random years using ranges for how often incidents happen and how much each costs, then reports the average and the bad tail.',
     'Averages hide rare but huge losses. A company needs to know how bad a 1 in 10 or 1 in 100 year could be, to choose insurance and reserves.',
     'For each simulated year, draw whether incidents happen (for example a small chance each month) and draw a cost for each one from its range. Repeat many times, sort the yearly losses and read off the average and the high percentiles.')}
<h3>Rolling 5,000 years</h3>
<p>Nobody can live through 5,000 years to see how they turn out. But a computer can play them. In each month it throws a dice: did something happen? If so, it draws how much it costs, between a low and a high estimate. After twelve months it adds up. Then the next year.</p>
{run('monte_carlo')}
<p>Read the four numbers one after another. On average 412,863 a year. In 3,056 of the 5,000 years nothing happened at all. So in the usual year, three out of five, one would say: &ldquo;We are spending far too much on this!&rdquo; But in one year in ten it is worse than 1.3 million. And in one in a hundred worse than 2.6 million.</p>
<p>Now the question is no longer &ldquo;What does it cost?&rdquo; but &ldquo;Could we survive 1.3 million?&rdquo;. This is a question that a managing director can answer.</p>
{fxs(fx('FAIR top level', 'risk = loss event frequency &times; loss magnitude', 'Loss event frequency = threat event frequency &times; vulnerability (the chance a threat event becomes a loss).', key=True),
     fx('Percentile of yearly loss', '90th percentile = the loss that only 1 year in 10 is worse than', 'Also called loss exceedance. Insurers and boards often ask for the 1 in 10 and the 1 in 100 year loss.'))}
<h3>Frequent and small, rare and large</h3>
<p>The FAIR method takes the risk apart: how often does someone try, how often does it succeed, how big is the damage then? For each part you estimate a range and not a number. It is easier than it sounds. &ldquo;Between 50,000 and 400,000&rdquo; can be said honestly by anybody. &ldquo;183,000&rdquo; by nobody.</p>
{deep('Why the average alone is dangerous', '<p>In the simulation above most years have no breach at all, yet the average is far from zero because of the rare bad years. Cyber losses have <b>heavy tails</b>: a few events cause most of the total loss. Research on breach sizes finds distributions such as the log normal or power law, where the mean can be much larger than the typical (median) event. This is why FAIR reports a loss exceedance curve, the chance that yearly loss exceeds each amount, instead of one ALE.</p>')}
<h3>Do not believe the third digit</h3>
<p>The program writes 412,863. It looks exact. But what went in was two estimates. If you start it again with different random numbers, it says 405,000 or 419,000. So say &ldquo;about 400,000&rdquo; when you talk about it. A result can never be more exact than what somebody put into it.</p>
''', kw=['FAIR', 'Monte Carlo', 'simulation', 'loss event frequency', 'loss magnitude', 'percentile', 'loss exceedance', 'heavy tail'])

K.lesson('continuity', 'Availability numbers: RTO, RPO, MTBF and the nines', f'''
<h3>The bakery without a till</h3>
<p>In a bakery the till fails on Saturday morning. For ten minutes they write on paper. After an hour the queue reaches out into the street. After three hours they close. At some point in between there was a moment from which on it became really expensive. When was it?</p>
<p>And the second question: when the till is working again, is what was sold this morning still in it? If not, somebody has to type in the slips of paper. If there are slips of paper.</p>
{table(['Term', 'Plain meaning', 'Example'], [
    ['RTO (recovery time objective)', 'The longest the service may be down before it must be back', 'Online banking RTO 2 hours'],
    ['RPO (recovery point objective)', 'The most data, counted in time, that may be lost', 'RPO 15 minutes means back up at least every 15 minutes'],
    ['MTD (maximum tolerable downtime)', 'After this long, the business suffers severe damage. RTO must be shorter', 'A shop may survive 3 days without its website'],
    ['MTBF (mean time between failures)', 'Average time a system runs before it fails', '1000 hours'],
    ['MTTR (mean time to repair)', 'Average time to fix it after a failure', '2 hours']])}
<h3>Two clocks that run in different directions</h3>
<p>RTO looks forward. The thing is broken now, how long until it is back? RPO looks backward. The last backup was at which time, and how much has happened since then?</p>
<p>With the bakery: &ldquo;In one hour we have to be able to sell again&rdquo; is the RTO. &ldquo;We can live with the last 15 minutes being gone&rdquo; is the RPO. The first decides how fast you have to be able to restore. The second how often you have to back up. Whoever backs up once a night has promised an RPO of 24 hours, whether they know it or not.</p>
{note('RPO is about data loss and decides how often you back up. RTO is about downtime and decides how fast you restore. Exams love to swap them.', 'exam')}
{fxs(fx('Availability from MTBF and MTTR', 'A = MTBF / (MTBF + MTTR)', 'The share of time the system is working.', key=True),
     fx('Downtime allowed', 'downtime per year = (1 &minus; A) &times; 525,600 minutes', '99.9% gives about 525.6 minutes (8.76 hours). 99.99% gives about 52.6 minutes. 99.999% gives about 5.3 minutes.', key=True),
     fx('Two parts in a chain (both needed)', 'A = A<sub>1</sub> &times; A<sub>2</sub>', 'A chain is weaker than each part.'),
     fx('Two copies in parallel (either works)', 'A = 1 &minus; (1 &minus; A<sub>1</sub>)(1 &minus; A<sub>2</sub>)', 'A spare copy raises availability, the same maths as an OR node.'))}
<h3>What nines cost</h3>
{run('nines')}
<p>99 percent sounds excellent. In a year this is 5,256 minutes of standstill, more than three and a half days. 99.9: almost nine hours. 99.99: 53 minutes. 99.999: five minutes, and that is over a whole year.</p>
<p>Each additional nine makes the standstill ten times smaller, and the price usually rises by much more than one would like. With five minutes a year no human being can intervene any more. Until somebody has found their glasses, the year is used up.</p>
<p>Then the program calculates the availability from two measured values. On average it runs for 1,000 hours, then a repair takes 2. This makes 0.998. If you want to improve that, there are two ways: that it breaks less often, or that it is repaired faster. The second is almost always cheaper.</p>
<h3>A chain and a pair</h3>
<p>The last two formulas are worth a small calculation. If three things are needed, each with 99 percent, and all have to work, then it is 0.99 times 0.99 times 0.99, just 97 percent. A chain is worse than its worst link.</p>
<p>If on the other hand there are two of one thing and one is enough, then both have to fail at the same time: 1 percent times 1 percent, one in ten thousand. This makes 99.99 percent out of two mediocre parts. But only if they do not both hang on the same socket.</p>
''', kw=['RTO', 'RPO', 'MTD', 'MTBF', 'MTTR', 'availability', 'nines', 'downtime', 'business continuity', 'redundancy'])

K.lesson('frameworks', 'Risk frameworks used in the real world', f'''
<h3>The checklist of the pilot</h3>
<p>A pilot with 20,000 flying hours takes out a card before every take-off and reads it aloud. She knows it by heart. She reads it nevertheless. Not because she is stupid, but because precisely on the day on which something is different, one forgets the third line.</p>
<p>Frameworks are such cards for companies. Somebody has written down what comes after what so that not every firm has to have the same accidents again. And there is a second reason: if you want to sell something to a large customer, they ask which card you use.</p>
{table(['NIST RMF step (SP 800-37 Rev. 2)', 'What happens'], [
    ['1. Prepare', 'Set roles, risk strategy and appetite for the organisation and the system'],
    ['2. Categorise', 'Decide how bad a loss of C, I or A would be for this system (low, moderate, high)'],
    ['3. Select', 'Choose controls from the NIST SP 800-53 catalogue that fit the category'],
    ['4. Implement', 'Put the controls in place and write down how'],
    ['5. Assess', 'Test that the controls work as intended'],
    ['6. Authorise', 'A senior official accepts the remaining risk and allows the system to run'],
    ['7. Monitor', 'Keep watching controls, changes and new threats, and repeat']])}
<h3>Seven steps, and the seventh leads to the first</h3>
<p>Look at the first and the last. At first one prepares: who decides, how much risk is all right? Many jump over this and go straight to selecting measures. Then in step six nobody knows who is allowed to sign.</p>
<p>And the last is called monitor, and it never stops. A house that was checked in 2019 has a different neighbour today, a new door and three tenants more. In computers a year is long.</p>
{versus('Ways to assess risk', ['', 'Qualitative (matrix)', 'Quantitative (ALE)', 'FAIR with Monte Carlo'], [
    ['Inputs', 'Scores 1 to 5 from experts', 'Single money values: AV, EF, ARO', 'Ranges for frequency and loss'],
    ['Output', 'Colour zones and a ranked list', 'Money per year for each risk', 'Average loss plus bad year percentiles'],
    ['Speed', 'Fast, a workshop', 'Medium, needs some data', 'Slower, needs data and a tool'],
    ['Strength', 'Easy for everyone to read', 'Direct cost benefit of controls', 'Shows uncertainty and rare big losses'],
    ['Weakness', 'Scores are opinions, cannot be added', 'Single numbers look more exact than they are', 'Needs skill, ranges can still be guesses']],
    'Start with a matrix to find the big risks fast, use ALE to justify spending on them, and use FAIR style simulation for the few risks where rare huge losses matter, such as ransomware or a major data leak.')}
<h3>Take them one after another</h3>
<p>You do not have to choose one of the three. Start with the table and the four people round it, for an hour. This gives you a list. Take the top five and calculate an amount for each. Then two or three remain that could be dangerous for the whole company. For these a simulation is worthwhile.</p>
<p>Whoever begins with the simulation spends three weeks calculating what the caretaker could have said in three minutes.</p>
''', kw=['NIST RMF', 'SP 800-37', 'SP 800-53', 'SP 800-30', 'ISO 27005', 'ISO 27001', 'framework', 'qualitative vs quantitative', 'FAIR'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the weather proverb to the weather centre</h3>
<p>A farmer looks at the sky and brings in the hay. His daughter looks at an app. At the weather centre someone calculates with 50 models which contradict each other and says: 70 percent. And at the institute somebody is working on why all 50 are wrong in the same direction on certain days.</p>
<p>All of them are concerned with the same question: do I bring in the hay? This is worth remembering when risk becomes mathematical. If a calculation at the end does not help anybody to decide something, it was for nothing.</p>
{ladder(
    '<p>Risk is how likely something bad is and how bad it would be. We fix the biggest risks first, and we can never make risk zero.</p>',
    '<p>Use a risk matrix to rank risks, and SLE = AV &times; EF, ALE = SLE &times; ARO to price them. Choose avoid, reduce, transfer or accept for each risk above the appetite, and pick controls by category and type.</p>',
    '<p>Model frequency and severity as distributions (for example Poisson events with log normal losses), simulate yearly loss, and report expected loss and value at risk. Threat models (STRIDE, attack trees) feed the likelihoods. Controls are chosen to maximise risk reduction per rupee, subject to a budget.</p>',
    '<p>Research covers correlated cyber risk (one cloud outage or one software flaw hitting thousands of firms at once, which makes cyber insurance hard to price), game theoretic models of attacker and defender investment, the Gordon and Loeb model and its extensions, and externalities: when a firm’s weak security mainly harms others, the market under invests, which is why laws such as breach notification rules exist.</p>')}
<h3>The difficult thing at the top</h3>
<p>The fourth level contains an idea that one can also understand without formulas. Two houses in different towns do not burn down on the same night. This is why fire insurance works. But if ten thousand companies use the same program and it has a hole, then ten thousand burn on the same night. An insurance company cannot deal with this. It is one of the reasons why insurance against cyber attacks is expensive and has so many exceptions.</p>
<p>And the other: if your badly protected computer is used to attack others, then others have the damage. You notice only that the fan is a little louder. Whoever does not feel the damage does not pay for protection. This is why there are laws for it.</p>
{grow('Explain risk, read a risk matrix and name the four responses.',
      'Compute SLE, ALE and control value, availability and downtime, and evaluate an attack tree.',
      'Run a Monte Carlo loss model, read percentiles, and explain correlated risk and security externalities.')}
''', kw=['beginner', 'expert', 'value at risk', 'correlated risk', 'cyber insurance', 'externalities', 'game theory'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What an hour at the table is worth</h3>
<p>Let us take the innkeeper with his three companions. An hour for four people, say 160 euros. The result: the pipe goes to the top of the list. Insulating it costs 300. A frozen pipe in the winter season costs 9,000, with a chance of one in three.</p>
<p>3,000 a year of expected loss for 460 euros. And the second thing that came out of it: they do not build the 12,000 euro barrier on the stream which the innkeeper had been thinking about for two years.</p>
<h3>A second example: the salt boats of Trinidad de Cuba</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the bay near Trinidad in the south of Cuba a cooperative with 26 people runs a small nature reserve, with boats for visitors. The bookings are in a program on a laptop. Yanet Prieto had been asked by the chair of the cooperative to &ldquo;do something about security&rdquo;. She had 400 dollars and a week.</p>
<p>On Monday she drew a grid on the back of a map, five by five. She asked the boat people, the cook and the woman at the ticket hut to name worries. There were 19. The loudest was the hurricane. The chair wanted a waterproof box for the laptop.</p>
<p>She asked for each: how often? The power goes off three times a week. Someone books the same boat twice, once a week. The laptop is stolen, perhaps once every five years. A hurricane that reaches the hut: twice in 20 years.</p>
<p>And how bad? The double booking got a 2 from most of them. Then the woman from the ticket hut, Odalys, said quietly that in July a family with a sick child had been left standing on the jetty for four hours, and that they had written about it, in three languages. It became a 4.</p>
<p>Four times four, sixteen. It had not been on anyone&rsquo;s list as a security matter. Why had it happened? Two people had written in the program at the same time after a power cut, and one had overwritten the other. Something was changed, and nobody noticed. Yanet wrote &ldquo;integrity&rdquo; in the margin and explained it to nobody.</p>
<p>She calculated. A double booking cost around 60 dollars, once a week in the season, 30 times: 1,800 a year. A small battery for the laptop and the router cost 140. A rule cost nothing: whoever books says the number of the boat aloud, and the other one repeats it.</p>
<p>For the theft she did the maths too. The laptop was worth 300. What was on it was worth a season. She bought two memory sticks, one for Odalys&rsquo;s handbag, one for the chair. Every evening they swapped.</p>
<p>The hurricane she wrote down as well. &ldquo;Accepted. If it comes, take the stick and leave.&rdquo; Below it the chair signed. He said that this was the first time that somebody had written down what one does not do.</p>
<p>115 dollars were left over. They bought rain jackets.</p>
<h3>A wrong belief: with risk one can only guess, so one can also leave it</h3>
<p>&ldquo;These are all just estimated numbers.&rdquo; That is true. And from it people conclude that one might as well decide by gut feeling.</p>
<p>But the gut feeling is an estimate too. It is only one that nobody has said out loud. If the chair says &ldquo;I want the box&rdquo;, then behind it stands an assumption about how often a hurricane comes. As long as it is not on the table, no one can contradict it. As soon as it says &ldquo;twice in 20 years&rdquo;, Odalys can say: &ldquo;I have been here for 30 years, it was only once.&rdquo;</p>
<p>An estimated number is not there to be right. It is there so that somebody can correct it.</p>
<h3>What you should take with you</h3>
<p>How often and how bad, and the rucksack is small. Agree on what &ldquo;likely&rdquo; means. SLE, ARO and ALE are the cups in the café. Four answers and no fifth, and the first is to throw the chair away. The attacker takes the lowest branch. Ask which of the two brothers you have. One clock runs forward and one backward. And whoever accepts something signs for it.</p>
<p>Something for today: draw a grid of five by five and enter six worries of your household, from the lost key to the broken phone. Do it with somebody. Where you do not agree on a number is where the interesting conversation is.</p>
{recap([
    '<b>Risk = likelihood &times; impact.</b> Inherent risk is before controls, residual risk is after. Risk appetite is how much the business accepts.',
    'A <b>risk matrix</b> scores likelihood and impact from 1 to 5. Scores rank risks but are opinions, so do not add them.',
    '<b>SLE = AV &times; EF</b>, <b>ALE = SLE &times; ARO</b>, and a control is worth buying when ALE<sub>before</sub> &minus; ALE<sub>after</sub> &minus; cost &gt; 0.',
    'Four responses: <b>avoid, reduce, transfer, accept</b>. Control categories: technical, managerial, operational, physical. Types: preventive, deterrent, detective, corrective, compensating, directive.',
    '<b>STRIDE</b>: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege.',
    '<b>Attack trees</b>: AND adds costs (multiplies chances), OR takes the cheapest (1 minus the product of failure chances). Fix the cheapest route first.',
    '<b>FAIR and Monte Carlo</b> use ranges and simulation to show the average loss and the bad 1 in 10 or 1 in 100 year.',
    'RTO is time to restore, RPO is data you may lose. A = MTBF / (MTBF + MTTR). 99.9% allows about 8.76 hours of downtime a year.'],
    'Foundations 1.3 teaches the maths every later chapter uses: binary and hex, XOR, modular arithmetic, probability, entropy and the size of key spaces.')}
{files('Three tasks: annualised loss expectancy, the yearly value of a control, and the cheapest attack in a nested attack tree.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Risk is best described as', ['Likelihood plus impact', 'Likelihood times impact', 'Impact only', 'The number of attackers'], 1, 'Two questions, multiplied.', 'Risk combines how likely and how bad: likelihood times impact.')
K.quiz('e', 'Buying cyber insurance is which risk response?', ['Avoid', 'Reduce', 'Transfer', 'Accept'], 2, 'The money loss moves to someone else.', 'Insurance transfers the financial loss.')
K.quiz('e', 'A CCTV camera that records a break in is mainly a', ['Preventive control', 'Detective control', 'Corrective control', 'Directive control'], 1, 'It spots and records.', 'Recording shows what happened, so it detects.')
K.quiz('e', 'Restoring files from a backup after ransomware is a', ['Deterrent control', 'Corrective control', 'Preventive control', 'Physical control'], 1, 'It fixes the damage.', 'Corrective controls restore normal operation.')
K.quiz('m', 'SLE stands for', ['Secure login entry', 'Single loss expectancy', 'System loss estimate', 'Standard loss exposure'], 1, 'The cost of one incident.', 'SLE = AV &times; EF, the cost of one incident.')
K.quiz('m', 'An event expected once every 4 years has an ARO of', ['4', '0.25', '0.4', '1'], 1, 'Events per year.', 'One event per 4 years is 0.25 per year.')
K.quiz('m', 'Which STRIDE threat is a normal user getting admin rights through a bug?', ['Spoofing', 'Tampering', 'Elevation of privilege', 'Repudiation'], 2, 'Gaining more rights.', 'Getting more rights than allowed is elevation of privilege.')
K.quiz('m', 'In an attack tree with costs, an OR node takes', ['The sum of its children', 'The cheapest child', 'The most expensive child', 'The average'], 1, 'Any one route is enough.', 'The attacker picks the cheapest route.')
K.quiz('m', 'A company must back up at least every 15 minutes. Which number sets this?', ['RTO', 'RPO', 'MTBF', 'MTTR'], 1, 'How much data may be lost.', 'The recovery point objective limits data loss in time.')
K.quiz('h', 'Why should risk matrix scores not be added across risks?', ['They are too big', 'They are ordinal labels from judgement, not real measurements', 'Addition is slower than multiplication', 'Because the matrix has 25 cells'], 1, 'Is 12 really twice 6?', 'The scores only order risks. Their gaps have no fixed meaning.')
K.quiz('h', 'Two servers each 99% available run in parallel, and either one can serve. Availability is', ['98%', '99%', '99.99%', '100%'], 2, '1 &minus; (1 &minus; A)<sup>2</sup>.', '1 &minus; 0.01 &times; 0.01 = 0.9999.')
K.quiz('h', 'Two risks have the same ALE. Risk X loses a small amount every year, risk Y loses nothing for decades then a huge amount. What does FAIR style simulation show that ALE hides?', ['Nothing, they are equal', 'The tail: Y has a much worse 1 in 100 year loss', 'X is always worse', 'Y has a higher average'], 1, 'Look beyond the mean.', 'Percentiles of the simulated yearly loss reveal the heavy tail of Y.')
K.quiz('x', 'In the style of a Stanford MS&amp;E risk question: a control lowers ARO from 0.5 to 0.1 for an SLE of 8 lakh and costs 2 lakh a year. What is its yearly value?', ['1.2 lakh', '3.2 lakh', '4 lakh', '&minus;0.8 lakh'], 0, 'ALE before minus after minus cost.', '4 &minus; 0.8 &minus; 2 = 1.2 lakh.')
K.quiz('x', 'In the style of a CMU 18-631 question: an attack tree OR node has children with success chances 0.5 and 0.5, tried independently. A defender can halve one child or remove the other. Which gives the lower root chance?', ['Halving one child', 'Removing one child', 'Both give the same', 'Neither changes it'], 1, 'Compute 1 &minus; product of failures.', 'Halve: 1 &minus; 0.75 &times; 0.5 = 0.625. Remove: 0.5. Removing is better.')

K.calc('e', 'An asset is worth 5,00,000 rupees and one incident destroys 20% of it. What is the SLE in rupees?', '100000', 'SLE = AV &times; EF.', ['AV = 5,00,000.', 'EF = 0.2.', eq('SLE = 5,00,000 &times; 0.2 = 1,00,000')], check=500000 * 0.2)
K.calc('e', 'SLE is 1,00,000 rupees and the event happens twice a year. What is the ALE?', '200000', 'ALE = SLE &times; ARO.', ['SLE = 1,00,000.', 'ARO = 2.', eq('ALE = 2,00,000')], check=100000 * 2)
K.calc('e', 'A risk has likelihood 4 and impact 4. What is its matrix score?', '16', 'Multiply.', ['Likelihood 4.', 'Impact 4.', eq('4 &times; 4 = 16')], check=16)
K.calc('m', 'AV = 20,00,000, EF = 0.4, ARO = 0.5. What is the ALE?', '400000', 'First SLE, then ALE.', ['SLE = 20,00,000 &times; 0.4 = 8,00,000.', 'ALE = 8,00,000 &times; 0.5.', eq('= 4,00,000')], check=2000000 * 0.4 * 0.5)
K.calc('m', 'ALE falls from 4,00,000 to 80,000 with a control that costs 60,000 a year. What is the control’s yearly value?', '260000', 'Before minus after minus cost.', ['Saving = 4,00,000 &minus; 80,000 = 3,20,000.', 'Minus cost 60,000.', eq('value = 2,60,000')], check=400000 - 80000 - 60000)
K.calc('m', 'MTBF is 999 hours and MTTR is 1 hour. What is the availability?', '0.999', 'MTBF / (MTBF + MTTR).', ['999 + 1 = 1000.', '999 / 1000.', eq('A = 0.999')], check=999 / 1000)
K.calc('m', 'How many minutes per year may a 99.99% available service be down? Round to 1 decimal place.', '52.6', '(1 &minus; A) &times; 525,600.', ['1 &minus; 0.9999 = 0.0001.', '0.0001 &times; 525,600 = 52.56.', eq('&asymp; 52.6 minutes')], check=round((1 - 0.9999) * 525600, 1))
K.calc('h', 'An attack tree OR node has an AND child with costs 2 and 7, and a leaf of cost 8. What is the cheapest attack?', '8', 'AND adds, OR takes the minimum.', ['AND child: 2 + 7 = 9.', 'OR of 9 and 8.', eq('min = 8')], check=min(2 + 7, 8))
K.calc('h', 'An OR node has independent children with success chances 0.2 and 0.5. What is the chance the goal is reached?', '0.6', '1 &minus; (1 &minus; 0.2)(1 &minus; 0.5).', ['Both fail: 0.8 &times; 0.5 = 0.4.', 'Complement.', eq('1 &minus; 0.4 = 0.6')], check=1 - 0.8 * 0.5, tol=1e-9)
K.calc('h', 'A web server (99.9%) and a database (99.5%) are both needed. What is the overall availability? Round to 4 decimal places.', '0.994', 'Chain: multiply.', ['0.999 &times; 0.995.', '= 0.994005.', eq('&asymp; 0.9940')], check=round(0.999 * 0.995, 4))
K.calc('x', 'In the style of an MIT 15.S quiz: incidents arrive as a Poisson process with rate 0.5 per year. What is the chance of at least one incident in a year? Round to 4 decimal places.', '0.3935', 'P(none) = e<sup>&minus;&lambda;</sup>.', ['P(0 events) = e<sup>&minus;0.5</sup> &asymp; 0.6065.', '1 &minus; 0.6065.', eq('&asymp; 0.3935')], check=round(1 - 2.718281828459045 ** -0.5, 4))

K.assign('ale', 'e', 'Annualised loss expectancy',
         '<p>Write <code>ale(asset_value, exposure_factor, aro)</code> that returns the annualised loss expectancy: first the single loss expectancy (asset value times exposure factor), then times the yearly rate.</p>',
         '''
def ale(asset_value, exposure_factor, aro):
    # your code here
    pass
''', [('ale(2000000, 0.4, 0.5)', 400000.0), ('ale(100, 1, 3)', 300), ('ale(500000, 0.2, 0)', 0.0)],
         '''
def ale(asset_value, exposure_factor, aro):
    sle = asset_value * exposure_factor
    return sle * aro
''', 'Two multiplications: AV &times; EF gives the SLE, then SLE &times; ARO.', '<p>ALE puts every risk on a money scale per year, so a manager can compare risks of very different kinds.</p>')
K.assign('value', 'e', 'Is the control worth it?',
         '<p>Write <code>control_value(ale_before, ale_after, cost)</code> that returns a pair: the yearly value of the control (before minus after minus cost) and the word "buy" when the value is above 0, otherwise "skip".</p>',
         '''
def control_value(ale_before, ale_after, cost):
    # your code here
    pass
''', [('control_value(400000, 80000, 60000)', [260000, 'buy']), ('control_value(10000, 9000, 5000)', [-4000, 'skip']), ('control_value(100, 50, 50)', [0, 'skip'])],
         '''
def control_value(ale_before, ale_after, cost):
    value = ale_before - ale_after - cost
    if value > 0:
        return [value, "buy"]
    return [value, "skip"]
''', 'Work out the value first, then decide the word with one if.', '<p>A control that costs more than the loss it removes is not worth it, however impressive it sounds. This simple test stops wasteful spending.</p>')
K.assign('tree', 'm', 'The cheapest attack in an attack tree',
         '<p>Write <code>cheapest(node)</code>. A node is either a number (the cost of one action) or a list whose first item is "AND" or "OR" followed by its children. An AND node costs the sum of its children, an OR node costs its cheapest child. For example <code>["OR", ["AND", 1, 5], 3]</code> costs 3.</p>',
         '''
def cheapest(node):
    # your code here
    pass
''', [('cheapest(["OR", ["AND", 1, 5], 3])', 3), ('cheapest(7)', 7), ('cheapest(["OR", ["AND", 1, 5], 3, 20, ["AND", 4, 50]])', 3), ('cheapest(["AND", ["OR", 9, 4], ["OR", 2, ["AND", 1, 1]]])', 6)],
         '''
def cheapest(node):
    if not isinstance(node, list):
        return node
    kind = node[0]
    costs = []
    for child in node[1:]:
        costs.append(cheapest(child))
    if kind == "AND":
        return sum(costs)
    return min(costs)
''', 'A number is its own cost. For a list, work out each child with the same function (recursion), then add for AND or take the smallest for OR.', '<p>This bottom up rule is exactly how attack tree tools rank routes. The same recursion with other rules gives the chance of success or the time an attack needs.</p>')

K.must('Risk', 'Risk = likelihood &times; impact. Inherent before controls, residual after. Appetite = what the business accepts.')
K.must('Money', 'SLE = AV &times; EF. ALE = SLE &times; ARO. Control value = ALE<sub>before</sub> &minus; ALE<sub>after</sub> &minus; cost.')
K.must('Responses and controls', 'Avoid, reduce, transfer, accept. Categories: technical, managerial, operational, physical. Types: preventive, deterrent, detective, corrective, compensating, directive.')
K.must('Threat models', 'STRIDE: spoofing, tampering, repudiation, information disclosure, DoS, elevation of privilege. Attack trees: AND adds, OR takes the cheapest.')
K.must('Uncertainty', 'FAIR: risk = loss event frequency &times; loss magnitude. Monte Carlo gives the average and the 1 in 10 or 1 in 100 year loss.')
K.must('Time', 'RTO = time to restore, RPO = data you may lose. A = MTBF / (MTBF + MTTR). 99.9% = 8.76 h down per year.')

T = K.topic(
    slug='cy-risk', topic='cy-risk', step=(1, 'Start here', 'cy-f1', 'What security protects and from whom, how risk is measured, and the maths every security decision uses.', 'Beginner'),
    title='Risk in numbers: matrices, ALE, attack trees and continuity', short='Risk in numbers', badge='1.2', minutes=60,
    lead='Learn to measure risk: the risk matrix, SLE, ARO and ALE with control cost benefit, the four risk responses and every control type, threat modelling with STRIDE and attack trees, FAIR with Monte Carlo simulation, RTO, RPO and the nines, and the NIST and ISO frameworks.',
    desc='risk equals likelihood times impact, inherent and residual risk, risk appetite, risk matrix, risk register, qualitative and quantitative risk, asset value, exposure factor, SLE, ARO, ALE, safeguard value, avoid reduce transfer accept, control categories and types, STRIDE, attack trees, FAIR, Monte Carlo, loss exceedance, RTO, RPO, MTD, MTBF, MTTR, availability, nines, NIST RMF, SP 800-37, SP 800-30, ISO 27005, correlated cyber risk.',
    summary='risk matrices, SLE, ARO and ALE, risk responses and control types, STRIDE and attack trees, FAIR simulation, RTO, RPO and the nines.',
    keywords=['risk', 'risk matrix', 'ALE', 'SLE', 'ARO', 'controls', 'STRIDE', 'attack tree', 'FAIR', 'RTO RPO'],
    recap='<p>Score risks to rank them, price them with ALE to choose controls, model attackers with trees, and plan recovery with RTO and RPO.</p>',
    added='2026-11-14')
