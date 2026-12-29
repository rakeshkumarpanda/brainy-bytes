# Security Operations 2.3: governance, risk, compliance and law. Checked against ISO/IEC 27001:2022 and 27002:2022 (93
# Annex A controls in four themes), the NIST Cybersecurity Framework 2.0 (February 2024), CIS Critical Security Controls
# v8 (18 controls, 153 safeguards, IG1 56), AICPA SOC 2 trust services criteria, PCI DSS v4.0, the Information
# Technology Act 2000 with the 2008 amendment (sections 43, 43A, 66, 66C, 66D, 66F, 72A), the Digital Personal Data
# Protection Act 2023 and its schedule of penalties, the CERT-In Directions of 28 April 2022, the RBI Cyber Security
# Framework for banks (2016), GDPR articles 5, 25, 33, 34, 35 and 83, the Irish DPC decision against Meta (May 2023), the
# Council of Europe Budapest Convention (2001), the US Computer Fraud and Abuse Act (1986), and AICPA audit sampling
# guidance.
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk

chapter('cy-grc')
K = Kit()

K.code('control_crosswalk', r'''
# One control, many frameworks: a crosswalk shows which NIST CSF 2.0 function each of our controls supports
controls = [
    # our control, ISO 27001:2022 Annex A, CIS Controls v8, CSF 2.0 function
    ("Security policy approved by the board", "5.1", "-", "GV"),
    ("Supplier security reviews", "5.19", "15", "GV"),
    ("Asset inventory", "5.9", "1", "ID"),
    ("MFA for all users", "8.5", "6", "PR"),
    ("Security awareness training", "6.3", "14", "PR"),
    ("Patch management", "8.8", "7", "PR"),
    ("Central logging and alerts", "8.15, 8.16", "8", "DE"),
    ("Incident response plan", "5.24", "17", "RS"),
]
FUNCTIONS = {"GV": "Govern", "ID": "Identify", "PR": "Protect", "DE": "Detect", "RS": "Respond", "RC": "Recover"}

count = {code: 0 for code in FUNCTIONS}
for name, iso, cis, fn in controls:
    count[fn] += 1
    print(f"{name:38} ISO A.{iso:10} CIS {cis:3} -> {FUNCTIONS[fn]}")

print()
for code, name in FUNCTIONS.items():
    print(f"{name:9} {'#' * count[code]:5} {count[code]}")
print("\nRecover has nothing: add tested backups and a recovery plan (ISO A.8.13, CIS 11).")
''')

K.code('audit_sample', r'''
# Audit sampling: how big a sample gives a good chance of catching a control failure?
import math
import random

def chance_to_catch(error_rate, n):
    """Probability that a sample of n contains at least one exception (independent draws)."""
    return 1 - (1 - error_rate) ** n

def sample_size(error_rate, confidence):
    """Smallest n so that the chance to catch at least one exception reaches the confidence."""
    return math.ceil(math.log(1 - confidence) / math.log(1 - error_rate))

for n in (5, 25, 45, 60):
    print(f"n = {n:2}: chance to catch a 5% failure rate = {chance_to_catch(0.05, n):.4f}")
print("\nsample needed for 95% confidence at a 5% failure rate:", sample_size(0.05, 0.95))
print("sample needed for 99% confidence at a 2% failure rate:", sample_size(0.02, 0.99))

# try it: 200 changes, 10 of them not approved, draw 25 at random 1000 times
random.seed(7)
population = [True] * 10 + [False] * 190          # True means "not approved"
hits = sum(any(random.sample(population, 25)) for _ in range(1000))
print(f"\nsimulation: a sample of 25 caught a problem in {hits} of 1000 audits")
''', long=True)

K.code('dpia_check', r'''
# Does this project need a data protection impact assessment (DPIA)? A simple screening like GDPR article 35.
projects = {
    "Staff canteen menu app": {"personal": False, "sensitive": False, "large_scale": False, "monitoring": False, "new_tech": False},
    "Face recognition at office gates": {"personal": True, "sensitive": True, "large_scale": False, "monitoring": True, "new_tech": True},
    "Loyalty card for 5 million shoppers": {"personal": True, "sensitive": False, "large_scale": True, "monitoring": True, "new_tech": False},
}

def needs_dpia(p):
    if not p["personal"]:
        return False, "no personal data"
    flags = [k for k in ("sensitive", "large_scale", "monitoring", "new_tech") if p[k]]
    # common rule of thumb from EU guidance: two or more high risk signs means do a DPIA
    return len(flags) >= 2, ", ".join(flags) if flags else "low risk processing"

for name, p in projects.items():
    need, why = needs_dpia(p)
    print(f"{name:36} {'DPIA needed' if need else 'no DPIA':12} ({why})")
print("\nPrivacy by design (GDPR article 25): build the safeguards in at the start, not after launch.")
''')

K.code('fine_calc', r'''
# The size of the stick: maximum fines under GDPR and India's DPDP Act
def gdpr_max(turnover_eur, serious=True):
    """Article 83: the higher of a fixed amount or a share of worldwide yearly turnover."""
    if serious:
        return max(20_000_000, 0.04 * turnover_eur)
    return max(10_000_000, 0.02 * turnover_eur)

for turnover in (50_000_000, 500_000_000, 2_000_000_000, 100_000_000_000):
    print(f"turnover EUR {turnover:>15,}: max serious fine EUR {gdpr_max(turnover):>15,.0f}")

# DPDP Act 2023 schedule, highest amounts in rupees (crore = 10 million)
CRORE = 10_000_000
dpdp = {
    "no reasonable security safeguards to prevent a breach": 250 * CRORE,
    "not telling the Board or people about a breach": 200 * CRORE,
    "breaking extra duties about children's data": 200 * CRORE,
}
print()
for breach, amount in dpdp.items():
    print(f"up to Rs {amount:>13,}  for {breach}")
print("\nThe biggest GDPR fine up to March 2026: EUR 1.2 billion against Meta (Irish DPC, May 2023), for data transfers to the US.")
''')

K.code('vendor_tier', r'''
# Third party risk: score suppliers from a questionnaire and decide how closely to watch each one
WEIGHTS = {"data_access": 0.4, "security_controls": 0.3, "past_incidents": 0.3}

vendors = {
    "Payroll SaaS": {"data_access": 90, "security_controls": 60, "past_incidents": 70},
    "Office plant supplier": {"data_access": 5, "security_controls": 40, "past_incidents": 10},
    "Cloud backup provider": {"data_access": 80, "security_controls": 85, "past_incidents": 20},
}
# each score is 0 (no risk) to 100 (high risk)

def risk_score(answers):
    total = 0
    for item, weight in WEIGHTS.items():
        total += weight * answers[item]
    return total

def tier(score):
    if score >= 60:
        return "Tier 1: yearly assessment, contract security clauses, SOC 2 Type II report"
    if score >= 30:
        return "Tier 2: questionnaire every two years"
    return "Tier 3: basic checks only"

for name, answers in sorted(vendors.items(), key=lambda v: -risk_score(v[1])):
    s = risk_score(answers)
    print(f"{name:22} risk {s:5.1f}  {tier(s)}")
''')

K.code('security_metrics', r'''
# Metrics for the board: key performance indicators (KPIs) and key risk indicators (KRIs) against thresholds
metrics = [
    # name, value, target, higher is better?
    ("MFA coverage (% of accounts)", 1840 / 2000 * 100, 99, True),
    ("Critical patches applied within 15 days (%)", 270 / 300 * 100, 95, True),
    ("Phishing test click rate (%)", 6.0, 5, False),
    ("Mean time to contain incidents (hours)", 1.4, 4, False),
    ("Backups restored successfully in tests (%)", 100.0, 100, True),
]
for name, value, target, higher in metrics:
    ok = value >= target if higher else value <= target
    print(f"{name:44} {value:6.1f}  target {'>=' if higher else '<='} {target:<4}  {'OK' if ok else 'ACTION NEEDED'}")

before, after = 18.0, 6.0
print(f"\nPhishing click rate fell from {before}% to {after}%: a {(before - after) / before * 100:.1f}% drop after training.")
''')

K.lesson('idea', 'Governance, risk and compliance: steering security', f'''
<h3>Who is allowed to unlock the gym</h3>
<p>A sports club has 300 members and a gym. Everybody who trains there has a key at some point. One day the ball pump is missing, then the loudspeaker, then somebody has a birthday party in there with candles on the wooden floor. At the general meeting everybody is outraged. Then somebody asks: &ldquo;Who decides who gets a key?&rdquo; It becomes quiet. Nobody had ever decided that.</p>
<p>Until now this course has been about locks, alarms and fire extinguishers. This chapter is about the question at the general meeting. Who decides. Which rules apply. How much are we prepared to risk. And how do we notice whether anybody sticks to it.</p>
<p>That sounds like paper. But at Equifax in 2017 a repair for a known gap was available, and there was even an instruction to install it within 48 hours. Nobody was clearly responsible for the machine in question, and nobody had checked. It was not technology that was missing.</p>
{wwh('<b>GRC</b> is how an organisation steers security: governance sets owners, rules and risk appetite, risk management decides what to fix first, and compliance proves the rules and laws are met.',
     'Without it, security spending is random, nobody owns the gaps, laws are broken without anyone noticing, and leaders cannot judge whether the organisation is safe.',
     'Leaders approve policies and risk appetite, a CISO runs a programme based on a framework, risks are registered and treated, controls are audited, and results are reported with clear metrics.')}
<p>The three letters GRC stand for three questions. Governance: who steers? Risk: what could happen, and how much of it do we accept? Compliance: which laws, contracts and standards apply to us, and can we show that we keep to them?</p>
<h3>The people in it</h3>
{table(['Role', 'Main job'], [
    ['Board of directors', 'Owns the risk in the end, sets risk appetite, asks hard questions'],
    ['CISO', 'Runs the security programme, reports to leaders and the board'],
    ['Data protection officer (DPO)', 'Watches over personal data handling, contact for regulators'],
    ['Risk and asset owners', 'Business leaders who decide on treating risks to their systems and data'],
    ['Internal audit', 'Checks independently that controls work as described']])}
<p>The most important word in the table is &ldquo;own&rdquo;, in the first and in the fourth row. The security officer does not own the risk. If the sales manager wants to have the customer list on his private phone, then the risk belongs to the sales manager, and he has to sign for it with his name. You would not believe how often a wish becomes smaller the moment somebody pushes a pen across the table.</p>
<p>And the last row stands on its own for a good reason. Whoever hands out the keys should not be the one who counts them.</p>
<h3>From a sentence to a movement of the hand</h3>
<p>In the club they now write: &ldquo;Our gym is to be treated with care.&rdquo; Everybody agrees. Nothing changes, because nobody knows what he should do differently on Tuesday.</p>
{viz('cypolicy')}
<p>The animation builds up four levels. At the top is the policy, one sentence that says what we want and why, signed by the management. Below it the standard, which makes it measurable: a second factor for everybody, at least 12 characters, locked after 10 mistakes. Below that the procedure, step by step, for the one who has to do it on Monday morning. And at the bottom the guideline, a piece of advice. The first three are mandatory, the last one is not.</p>
<p>You can check every rule with it. &ldquo;Handle passwords carefully&rdquo; is a wish. &ldquo;Everybody has a second factor, and whoever does not have one by the first of the month is locked out&rdquo; can be checked by a machine.</p>
{src('ISO/IEC 27001:2022 and 27002:2022, NIST Cybersecurity Framework 2.0 (2024), CIS Controls v8, AICPA SOC 2, PCI DSS v4.0, Information Technology Act 2000 and the 2008 amendment, Digital Personal Data Protection Act 2023, CERT-In Directions (2022), RBI Cyber Security Framework (2016), GDPR (EU 2016/679), Irish DPC decision against Meta (May 2023), Budapest Convention (2001), US CFAA (1986), US House Oversight report on Equifax (2018), SEC v. SolarWinds (2023 complaint, 2024 ruling, dropped by the SEC in November 2025).')}
''', kw=['governance', 'GRC', 'risk appetite', 'board', 'CISO', 'DPO', 'policy', 'standard', 'procedure', 'guideline', 'compliance', 'Equifax', 'SolarWinds SEC'])

K.lesson('frameworks', 'Frameworks: ISO 27001, NIST CSF 2.0, CIS Controls, SOC 2 and PCI DSS', f'''
<h3>The packing list</h3>
<p>You can think about what you need for a camping holiday. You will forget the tin opener. Or you take the packing list of an association that has been going camping for seventy years. It has too much on it, you do not need the snow anchor. But the tin opener is there.</p>
<p>A framework is such a list for security. There are several, because there are several kinds of journey.</p>
{versus('Which framework for which need', ['', 'ISO/IEC 27001:2022', 'NIST CSF 2.0', 'CIS Controls v8', 'SOC 2', 'PCI DSS v4.0'], [
    ['What it is', 'Certifiable management system', 'Outcome framework and common language', 'Prioritised technical safeguards', 'Auditor’s report on a service company', 'Mandatory rules for card data'],
    ['Size', '93 Annex A controls, 4 themes', '6 functions, 22 categories', '18 controls, 153 safeguards', '5 trust services criteria', '12 requirements'],
    ['Proof', 'Certificate from an accredited body', 'Self assessment, profiles', 'Self assessment', 'Type I or Type II report', 'Assessment by a QSA or self assessment'],
    ['Best for', 'Showing customers worldwide a managed programme', 'Planning and talking to leaders', 'Knowing what to do first', 'SaaS vendors selling to companies', 'Merchants and payment firms']],
    'Use NIST CSF to plan and report, CIS Controls to decide what to do first, ISO 27001 or SOC 2 when customers need proof, and PCI DSS whenever card data is involved.')}
<p>Read the row &ldquo;Best for&rdquo;. One wants to show something to customers. One wants to plan. One would like to know what he should do on Monday. One has to, because he accepts cards. And do not let the numbers frighten you: 93 examples in ISO, 153 at CIS. CIS has divided them into three groups for this reason. The first has 56 safeguards, and it is meant for a small company that wants to begin.</p>
<p>For SOC 2 there are two kinds, and the difference is worth money. Type I is a photograph: on this day the rules were good. Type II is a film: over several months they were also kept to. If a supplier sends you a Type I, ask for the film.</p>
<h3>Six words for a whole programme</h3>
<p>The NIST framework is the one with which you can talk to a board, because it gets by with six words.</p>
{viz('cycsf')}
<p>Play it and pay attention to the first one, Govern. It has only been there since version 2.0 of February 2024, and it stands in the middle, not in the row. The other five are arranged round it: knowing what you have, protecting it, noticing if something happens, acting, getting going again. You already know them from the chapters before. Only somebody has to steer them.</p>
<p>You write down where you are today, and where you want to be in a year. The gap between them is the plan.</p>
<h3>Doing it once, showing it five times</h3>
<p>Now the customer wants ISO, the bank wants PCI, and the board wants NIST. If you begin from the beginning each time, you do the same work three times. But &ldquo;everybody has a second factor&rdquo; is in all three, only with a different number.</p>
{run('control_crosswalk')}
<p>The program puts eight of its own measures next to the numbers of ISO and CIS and sorts them by the six words. Then it counts. Protect 3, Govern 2, three others 1 each, and with Recover there is a nought. Eight good measures, and none for the day on which everything is down. You do not see that as long as you look at the measures one by one. You see it only when you put them on the six shelves.</p>
''', kw=['framework', 'ISO 27001', 'ISMS', 'PDCA', 'Annex A', '93 controls', 'NIST CSF 2.0', 'Govern', 'profiles', 'tiers', 'CIS Controls v8', 'implementation groups', 'SOC 2', 'Type I', 'Type II', 'trust services criteria', 'PCI DSS', 'crosswalk'])

K.lesson('audit', 'Audits, evidence and sampling', f'''
<h3>The box of strawberries</h3>
<p>At the market you are buying a crate with 200 strawberries. The top layer is beautiful. Of course it is. You put your hand in further down and pull out three. All good. Are they all good then?</p>
<p>You do not know, and the seller smiles. If 10 out of 200 are mouldy, that is 5 percent. With three you miss them in six cases out of seven.</p>
<p>An auditor has the same problem. There are 200 changes to the system from last year, and each one should have been approved. He cannot read them all. So he pulls some out at random. The question is how many.</p>
{viz('cyaudit')}
<p>200 changes, 10 of them without approval. The sample is 25. In this draw he finds one. But that was luck too: the chance was 72 percent. Set the random draw to 3 and play again. 25 looked at, nothing found, a clean report. And there are 10 bad ones in the crate.</p>
{fxs(fx('Chance to catch at least one exception', 'P = 1 &minus; (1 &minus; p)<sup>n</sup>', 'p = 0.05, n = 45: P &asymp; 0.9006.', key=True),
     fx('Sample size for a confidence C', 'n = &lceil; ln(1 &minus; C) / ln(1 &minus; p) &rceil;', 'C = 0.95, p = 0.05: ln 0.05 / ln 0.95 = 58.4, so n = 59.', key=True))}
<p>The calculation goes through the back door. You do not ask &ldquo;how do I find one&rdquo;, you ask &ldquo;how do I find none&rdquo;. One draw is good with 95 percent. Two, both good: 0.95 × 0.95. 25 good ones in a row: 0.95 multiplied by itself 25 times, about 0.28. So in 28 out of 100 audits nothing is noticed. The rest, 0.72, is the chance of finding something.</p>
<p>If you want to be 95 percent sure, you need 59. If only 2 percent are bad and you want to be 99 percent sure, 228. It becomes expensive when the mistakes are rare and you want to be very certain.</p>
{run('audit_sample')}
<p>The program calculates the values and then tries it out a thousand times with random draws. A sample of 25 found something in 730 of 1,000 audits. The formula had said 72.3 percent. Close together, as it should be.</p>
{deep('Why the formula is only approximate', '<p>Picking without putting items back changes the odds a little after each pick, which the hypergeometric distribution handles exactly. When the sample is small compared with the population, the simple formula is close enough, and it errs on the safe side. Auditing standards publish tables built on the exact maths.</p>')}
<h3>What evidence looks like</h3>
<p>&ldquo;Do you check who has left the company?&rdquo; &ldquo;Yes, of course.&rdquo; That is a sentence. Evidence is the list of those who left in May, next to the log in which each of these accounts was locked, with the date. An auditor does not believe you less because he does not like you. His signature is worth something only because he does not believe anybody.</p>
<p>The easiest audit is the one for which nobody has to prepare. If the evidence comes into being by itself, because the system writes it down while you work, then you send a file. If you have to put it together in the week before, you are not showing how you work. You are showing how well you can tidy up.</p>
<p>And please: with random draws, really random. Whoever hands the auditor the 25 himself has turned the best strawberries to the top.</p>
''', kw=['audit', 'internal audit', 'external audit', 'evidence', 'sampling', 'confidence', 'sample size', 'exception', 'finding', 'hypergeometric', 'QSA'])

K.lesson('law', 'Cyber law in India and around the world', f'''
<h3>The house rules and the penal code</h3>
<p>In a block of flats it is written that you must not mow the lawn between one and three. If you do it anyway, the neighbour is cross. If you go into his flat, the police come. Both are rules. But the second kind applies whether you have signed it or not.</p>
<p>There are two kinds of law about computers. The one is aimed at people who do something. Getting into somebody else&rsquo;s computer is punishable almost everywhere, even if the door was open and even if you only wanted to look. The other is aimed at companies that have not looked after things.</p>
{table(['Law', 'Where', 'Key points'], [
    ['IT Act 2000, amended 2008', 'India', 'Sec 43 compensation, 66 hacking (3 years or 5 lakh), 66C identity theft, 66D cheating by personation, 66F cyber terrorism, 72A disclosure'],
    ['DPDP Act 2023', 'India', 'Consent and purpose, breach notice to the Board and people, penalties up to 250 crore rupees. Rules of November 2025, main duties from May 2027'],
    ['CERT-In Directions 2022', 'India', 'Report within 6 hours, keep logs 180 days, synchronise clocks'],
    ['GDPR (2016, applies from 2018)', 'EU and anyone handling EU residents’ data', 'Principles in article 5, privacy by design (25), 72 hour notice (33), DPIA (35), fines up to 4% (83)'],
    ['CFAA 1986', 'USA', 'Unauthorised access to protected computers'],
    ['Budapest Convention 2001', 'International treaty', 'Common definitions of cyber crimes and cooperation between countries']])}
<p>Start with your own country and read what you find there. In India the IT Act is the law against intruders, with section 66 for hacking, 66C for stolen identity and 66D for fraud under a false name. The newer DPDP Act of 2023 is aimed at those who hold data about people. Its rules were published in November 2025, and most of the duties apply from May 2027. In Europe the GDPR has been doing this since 2018, and it applies to a company in Pune as well if that company offers something to people in Paris.</p>
<p>Computers do not stop at borders, so states have had a treaty since 2001, the Budapest Convention, in which they agreed on what is a crime and how they help each other. In October 2025 a convention of the United Nations was added, which was opened for signature in Hanoi.</p>
<h3>Which clock is ticking?</h3>
{viz('cylaw')}
<p>Here you can put a case together. Begin with the setting that is there: customer names, no people from the EU, not a bank. Two duties appear, the report to CERT-In within 6 hours, and the notice under the data protection act. Then set &ldquo;people in the EU&rdquo; to yes, and the 72 hours of the GDPR are added. Then card data at a bank, and the card companies and the central bank join in.</p>
<p>The incident is the same every time. What changes is only whose data was in it. That is why a list of which data lies where is not a piece of paper for the auditor. It is the first thing that somebody asks at three in the morning.</p>
<h3>How big is the stick?</h3>
{run('fine_calc')}
<p>For serious breaches the GDPR has the rule: 20 million euros or 4 percent of the turnover worldwide, whichever is higher. For a company with 50 million in turnover that is the 20 million, and it would be the end. With 500 million both come out the same. With 2 billion it is 80 million. The rule has been built in such a way that it hurts the small and the large. These are upper limits, most fines are far below them. The highest up to March 2026 was 1.2 billion euros against Meta, imposed in Ireland in 2023.</p>
<p>In India the Act has fixed amounts, up to 250 crore rupees, which is 2.5 billion, if somebody has not taken sensible precautions.</p>
{fxs(fx('GDPR maximum fine (serious breaches)', 'fine<sub>max</sub> = max(20000000, 0.04 &times; worldwide turnover) euros', 'Turnover 2 billion euros: max(20 million, 80 million) = 80 million.', key=True),
     fx('Return on security investment', 'ROSI = (ALE before &minus; ALE after &minus; cost) / cost', 'ALE 50 lakh to 10 lakh for a cost of 15 lakh: (40 &minus; 15) / 15 &asymp; 1.67.'))}
<p>The second card turns it round and asks whether a protection is worth it. Before: 50 lakh of damage expected per year. After: 10. It costs 15. 40 saved, minus 15, divided by 15, makes 1.67. For every rupee you get it back and another 1.67 on top. The formula is simple. What is difficult is the 50, and you should say openly that it is an estimate.</p>
{note('This lesson explains the law in general terms for learning. For a real case, get advice from a qualified lawyer, because details, rules and court decisions change.', 'warn')}
''', kw=['cyber law', 'IT Act 2000', 'section 43', 'section 66', '66C', '66D', '66F', '43A', '72A', 'DPDP Act 2023', 'Data Protection Board', 'CERT-In', 'RBI', 'SEBI', 'GDPR', 'article 83', 'Meta fine', 'CFAA', 'Budapest Convention'])

K.lesson('privacy', 'Privacy, third parties and people', f'''
<h3>The very safe diary</h3>
<p>A father reads his daughter&rsquo;s diary. Afterwards he puts it in a safe, with a combination that nobody else knows. Is the diary secure? Completely. Is that all right? No, not at all.</p>
<p>This is the difference between security and privacy. Security asks whether a stranger can get at it. Privacy asks what you are doing with it yourself, and whether you should have it at all.</p>
{table(['GDPR article 5 principle', 'In plain words'], [
    ['Lawfulness, fairness, transparency', 'Have a legal reason, be fair, tell people what you do'],
    ['Purpose limitation', 'Use data only for the reason you collected it'],
    ['Data minimisation', 'Collect only what you need'],
    ['Accuracy', 'Keep it correct and up to date'],
    ['Storage limitation', 'Delete it when you no longer need it'],
    ['Integrity and confidentiality', 'Keep it secure'],
    ['Accountability', 'Be able to prove you follow all of the above']])}
<p>The seven principles are common sense if you imagine a guest book. Say why you are laying it out. Do not use the addresses for advertising if you said it was for the thank you cards. Do not ask for the date of birth if you do not need it. And burn it when the cards have been sent. The third and the fifth principle are also the cheapest security there is. What you do not have cannot be stolen from you.</p>
<h3>Asking before you build</h3>
<p>For projects that could be hard on people, you think in writing beforehand. This is called a data protection impact assessment, DPIA.</p>
{run('dpia_check')}
<p>Three projects. The canteen menu app: no personal data, nothing to do. Face recognition at the gate: sensitive, monitoring, new technology, three signs, so yes. The loyalty card for five million customers: that looks harmless. But it is very large, and it records who buys what and when. Two signs, yes as well. The rule of thumb is that from two signs on you think it over in writing.</p>
<h3>The key of the heating engineer</h3>
<p>The attackers of Target in 2013 came in with the login of a company that looked after the heating and the cooling. Nobody had asked what that company does with its passwords.</p>
<p>You cannot test every supplier as if he were a bank. So you sort them.</p>
{run('vendor_tier')}
<p>The payroll service gets 75, the backup provider 63.5, both in the top group. The supplier of the office plants gets 17. He brings a rubber plant and has no login. The score is a weighted average, how much data, how much access, how important, and what matters is not the decimal place. What matters is that you have more time for the payroll service because you do not send the gardener a questionnaire with 200 questions.</p>
<h3>Five numbers for the board</h3>
{run('security_metrics')}
<p>Look at the third column, the target. Without it 92 percent for the second factor would sound like a good mark. With &ldquo;at least 99&rdquo; next to it, it says <code>ACTION NEEDED</code>, and rightly so. If a company has 1,000 accounts, then 80 are open, and it is one of these 80 that somebody is looking for.</p>
{fxs(fx('Weighted vendor risk', 'R = &Sigma; w<sub>i</sub> s<sub>i</sub>, with &Sigma; w<sub>i</sub> = 1', 'Weights 0.4, 0.3, 0.3 and scores 80, 50, 70: 32 + 15 + 21 = 68, so tier 1.', key=True),
     fx('Relative change', 'change = (before &minus; after) / before', 'Click rate 18% to 6%: 12 / 18 &asymp; 66.7% lower.'))}
<p>The last line of the output is the one you may be pleased about: from 18 to 6 percent fell for the practice mail. That is 12 of 18, two thirds less. But read it properly too. &ldquo;66.7 percent less&rdquo; and &ldquo;12 percentage points less&rdquo; are the same fact, and somebody who wants to sell you something always chooses the bigger number. And a clicking rate only stays honest if nobody is punished for it. Otherwise people do not click less. They just do not report it any more.</p>
''', kw=['privacy', 'privacy by design', 'Ann Cavoukian', 'GDPR article 5', 'data minimisation', 'purpose limitation', 'DPIA', 'third party risk', 'vendor tiering', 'SOC 2 report', 'Target HVAC', 'security awareness', 'phishing simulation', 'KPI', 'KRI', 'metrics'])

K.lesson('versus', 'Compliance and security compared', f'''
<h3>Inspected on Monday</h3>
<p>A car has a new sticker. It was at the garage on Monday, everything was all right. On Wednesday it drives over a kerb. On Friday the sticker is still there, and nobody would say that it is lying. It says that on Monday everything was all right.</p>
<p>Target had been found compliant with the card standard only shortly before the break-in.</p>
{versus('Compliant versus secure', ['', 'Compliance focus', 'Security focus'], [
    ['Question', 'Do we meet the rules and can we prove it?', 'Can we stop, detect and recover from real attacks?'],
    ['Timing', 'Point in time or audit period', 'Every day'],
    ['Measured by', 'Audit findings, certificates', 'Incidents, time to detect and contain, attack simulations'],
    ['Risk', 'Box ticking that misses new threats', 'Spending without proof for customers and regulators'],
    ['Best use', 'Floor of good practice, discipline, trust with customers', 'Reducing real risk beyond the floor']],
    'Aim to be secure, and let compliance be the evidence. Map controls once to many frameworks, so the same work satisfies every audit.')}
<p>The two columns are not opponents. Compliance is a floor below which you do not fall, and it forces you to do dull things that you would otherwise put off. For a customer who does not know you, the certificate is the only thing he can see. But it answers a different question. The left column asks &ldquo;can we show it?&rdquo;. The right one asks &ldquo;does it hold?&rdquo;.</p>
<p>A sign that a company is confusing the two is a certain sentence: &ldquo;Do we have to do that, or does nobody ask about it?&rdquo;</p>
''', kw=['compliance versus security', 'box ticking', 'Target PCI', 'continuous compliance'])

K.lesson('levels', 'From beginner to expert', f'''
<p>At a board game the smallest child can say: &ldquo;That is cheating!&rdquo; The older one knows the rules by heart. The best one knows why the rule is there and suggests a better one for the next game.</p>
{ladder(
    '<p>Schools and companies write rules about using computers safely, and the law punishes people who break into computers or misuse other people’s data.</p>',
    '<p>Policy, standard, procedure, guideline. ISO 27001 Annex A themes, NIST CSF 2.0 functions, CIS IGs, SOC 2 types, PCI DSS. Audit sampling maths, GDPR and DPDP fines, IT Act sections.</p>',
    '<p>Run an ISMS to certification, lead SOC 2 and PCI audits, manage third party risk, write DPIAs, report KPIs and KRIs to the board, and earn CISSP, CISM or CISA.</p>',
    '<p>Cyber risk quantification for boards and insurers, measuring control effectiveness with data, regulation design and its economics, and international law on state cyber operations (the Tallinn Manual).</p>')}
{grow('Explain why organisations write security rules and why laws protect data.',
      'Compare frameworks, size audit samples and work out fines.',
      'Run governance, compliance and reporting for a whole organisation.')}
<p>If this field appeals to you, begin with a single page. Take a club, a shop or your own family, and write down: what is worth protecting here, who decides, which three rules apply, and how would we notice that somebody is not keeping to them. Whoever can write this page so that it is read can do the rest of this work as well.</p>
''', kw=['beginner', 'expert', 'CISSP', 'CISM', 'CISA', 'Tallinn Manual'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the music school in Sligo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Sligo in Ireland, Niamh runs a music school with 26 teachers and 700 pupils. The town would like to run a big project for schools with her. In the contract there is a sentence: &ldquo;The contractor shall demonstrate appropriate information security measures.&rdquo; Niamh reads it three times. Then she calls Declan, who teaches percussion and used to work for an insurance company.</p>
<p>Declan brings a book of 60 pages that he has found on the internet, with a gap for the name of the company. &ldquo;We could sign this,&rdquo; he says. Niamh reads a bit of it. On page 14 it says that the security committee meets monthly. &ldquo;Who is that, our security committee?&rdquo; They put the book away.</p>
<p>They begin with a big sheet of paper. What do we have? Names of children, telephone numbers of parents, bank details for the fees. And notes on some of the pupils: who has trouble hearing, who should not be picked up by their father. Niamh had never thought of that as &ldquo;data&rdquo;. It is in a table that all 26 teachers can open.</p>
<p>Then: who decides? They write it down. Niamh owns the risk. Declan looks after it. Old Mr. Feeney from the parents&rsquo; council, who used to be a bookkeeper, counts afterwards.</p>
<p>They write four sentences as rules, and below each one how you notice. &ldquo;Notes about a child are only seen by the teacher who teaches it.&rdquo; You can check that. &ldquo;Whoever leaves loses access on the last day.&rdquo; You can check that too. &ldquo;Everybody has a second factor.&rdquo; There is a long groan from the cello.</p>
<p>In November Mr. Feeney comes with a pencil. 9 teachers have left in the last three years. He does not ask whether their access has been removed. He asks for the list. With so few he needs no random sample, he takes all of them. Seven are locked. Two are still open, and one of them belongs to a colleague who died in the spring. Nobody says anything for a while.</p>
<p>Declan does not write &ldquo;human error&rdquo; in the report. He asks who should have known. The office knows when somebody leaves, because it stops the salary. But nobody had told the office that it should then also tell Declan. From now on it says so on the form for the last salary, in one line, with a box.</p>
<p>When the woman from the town comes, Niamh shows her four sentences, the sheet of paper and Mr. Feeney&rsquo;s report with the two open accounts. &ldquo;You are showing me your mistakes?&rdquo; asks the woman. &ldquo;I am showing you that we find them,&rdquo; says Niamh. She gets the contract. The book with the 60 pages is lying under the short leg of the piano.</p>
<h3>A wrong belief: &ldquo;We have a policy for that&rdquo;</h3>
<p>A policy is a piece of paper. It protects nobody. If you find a document of 80 pages in a company, then ask three people in the corridor what is in it. If nobody knows, the company does not have a rule. It has a document.</p>
<p>The other way round also happens. There are companies without any paper in which everything works, because one person has it all in their head. Then that person goes on holiday.</p>
<p>The short rule that everybody knows and that somebody checks beats the long one that is complete.</p>
<h3>What you should take with you</h3>
<ul><li>Somebody has to own the risk, with a name and a signature.</li><li>A rule is a rule when you can see whether it is being kept.</li><li>Packing lists are there to be used. Sort your measures on six shelves and look for the empty one.</li><li>A sample of 25 misses the 5 percent in more than one out of four audits.</li><li>Which law applies depends on whose data it is.</li><li>Data that you do not have needs no safe.</li><li>The sticker tells you about Monday.</li></ul>
<p>Something for today: look for the privacy notice of a service that you use every day, and answer only three questions from it. What do they know about me, what for, and when do they delete it? If you cannot find the third answer, you have found something.</p>
{recap([
    '<b>GRC</b>: governance (owners, rules, risk appetite), risk management, compliance with proof. Board, CISO, DPO. Policy, standard, procedure, guideline.',
    '<b>Frameworks</b>: ISO 27001:2022 (93 controls, 4 themes, PDCA, certifiable), NIST CSF 2.0 (Govern, Identify, Protect, Detect, Respond, Recover), CIS v8 (18 controls, IG1 56), SOC 2 Type I and II, PCI DSS v4.0.',
    '<b>Audit</b>: evidence and sampling. P(catch) = 1 &minus; (1 &minus; p)<sup>n</sup>, n = &lceil;ln(1 &minus; C) / ln(1 &minus; p)&rceil;. Owners and due dates for findings.',
    '<b>Law</b>: IT Act 43, 43A, 66, 66C, 66D, 66F, 72A. DPDP Act 2023 (up to 250 crore). CERT-In 6 hours, 180 days logs. GDPR up to 4% (Meta 1.2 billion euros). CFAA, Budapest Convention.',
    '<b>Privacy and people</b>: article 5 principles, privacy by design, DPIA. Vendor tiering with weighted scores and SOC 2 reports. Awareness and metrics, KPIs and KRIs.'],
    'Advanced 1.1: machine learning for security, teaching computers to spot attacks.')}
{files('Three tasks: GDPR maximum fine, audit sample size, and a weighted vendor risk score.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which document says why and what, and is approved by leaders?', ['Procedure', 'Policy', 'Guideline', 'Ticket'], 1, 'Top layer.', 'Standards and procedures sit below it.')
K.quiz('e', 'How many functions does NIST CSF 2.0 have?', ['4', '5', '6', '8'], 2, 'Govern was added.', 'Govern, Identify, Protect, Detect, Respond, Recover.')
K.quiz('e', 'Which Indian law is the main cyber crime law?', ['Companies Act', 'Information Technology Act 2000', 'Motor Vehicles Act', 'Income Tax Act'], 1, 'IT Act.', 'Amended in 2008 to add sections such as 66C and 66F.')
K.quiz('e', 'What is a guideline?', ['A mandatory rule', 'Helpful advice that is not compulsory', 'A law', 'An audit finding'], 1, 'Optional.', 'Policies, standards and procedures are mandatory.')
K.quiz('m', 'How many controls are in ISO/IEC 27001:2022 Annex A?', ['114', '93', '18', '153'], 1, '2022 version.', 'The 2013 version had 114. CIS v8 has 18 controls and 153 safeguards.')
K.quiz('m', 'What is the difference between a SOC 2 Type I and Type II report?', ['Type II is cheaper', 'Type I checks design at one point, Type II checks controls worked over a period', 'Type I is for banks', 'No difference'], 1, 'Point versus period.', 'Customers usually ask for Type II.')
K.quiz('m', 'Which IT Act section covers identity theft such as using someone’s password?', ['43', '66C', '66F', '72A'], 1, 'C for credentials.', '66D covers cheating by personation, 66F cyber terrorism.')
K.quiz('m', 'Under GDPR, how soon must a personal data breach usually be reported to the authority?', ['24 hours', '72 hours', '30 days', 'Never'], 1, 'Article 33.', 'People are told too when the risk to them is high (article 34).')
K.quiz('m', 'Why can being compliant still leave you insecure?', ['Audits are illegal', 'Compliance checks rules at a point in time and can miss new threats', 'Compliance means no controls', 'Frameworks forbid security'], 1, 'Floor, not ceiling.', 'Target was PCI compliant shortly before its 2013 breach.')
K.quiz('h', 'An auditor tests 25 random items from a population where 5% are bad. About how likely is the sample to find none?', ['5%', 'About 28%', '72%', '0%'], 1, '0.95<sup>25</sup>.', '0.95<sup>25</sup> &asymp; 0.277, so more than a quarter of audits miss it.')
K.quiz('h', 'A company has worldwide turnover of 100 million euros. What is the maximum GDPR fine for a serious breach?', ['4 million euros', '20 million euros', '100 million euros', '1 million euros'], 1, 'The higher of the two.', '4% is 4 million, so the 20 million floor applies.')
K.quiz('h', 'Which of these was new in NIST CSF 2.0?', ['Detect', 'Govern', 'Recover', 'Identify'], 1, 'At the centre.', 'It moved governance outcomes out of Identify into their own function.')
K.quiz('h', 'The 2013 Target breach began with', ['A cloud bucket', 'Stolen credentials of a heating and air conditioning contractor', 'A quantum attack', 'A lost laptop'], 1, 'Third party.', 'Supplier access is a classic way in, hence third party risk management.')
K.quiz('x', 'In the style of a CMU information security policy exam: what sample size gives 99% confidence of catching a 2% failure rate?', ['50', '228', '99', '1000'], 1, 'ln 0.01 / ln 0.98.', '= 227.9, round up to 228.')
K.quiz('x', 'In the style of a London School of Economics law and technology question: which treaty, opened for signature in 2001, sets common definitions of cyber crimes?', ['Wassenaar Arrangement', 'Budapest Convention', 'Geneva Convention', 'Paris Agreement'], 1, 'Council of Europe.', 'India has not joined it, but many countries use its definitions.')

K.calc('e', 'How many Annex A controls are in ISO/IEC 27001:2022?', '93', 'Add the four themes.', ['Organisational 37, people 8.', 'Physical 14, technological 34.', eq('37 + 8 + 14 + 34 = 93')], check=93)
K.calc('e', 'Turnover 2 billion euros. Maximum GDPR fine for a serious breach, in euros?', '80000000', 'Higher of 20 million or 4%.', ['4% of 2000000000 = 80000000.', 'Compare with 20000000.', eq('80000000')], check=80000000)
K.calc('e', '1840 of 2000 accounts have MFA. Coverage in percent?', '92', 'Part over whole.', ['1840 / 2000 = 0.92.', 'Times 100.', eq('92%')], check=92)
K.calc('m', 'Turnover 100 million euros. Maximum GDPR fine for a serious breach?', '20000000', 'The floor applies.', ['4% = 4000000.', 'max(20000000, 4000000).', eq('20000000')], check=20000000)
K.calc('m', 'Failure rate 5%, sample of 45. Chance to catch at least one? Round to 4 decimals.', '0.9006', '1 &minus; 0.95<sup>45</sup>.', ['0.95<sup>45</sup> &asymp; 0.0994.', 'Complement.', eq('&asymp; 0.9006')], check=round(1 - 0.95 ** 45, 4))
K.calc('m', 'Sample size for 95% confidence at a 5% failure rate?', '59', 'Round up.', ['ln 0.05 = &minus;2.9957, ln 0.95 = &minus;0.0513.', 'Ratio = 58.4.', eq('n = 59')], check=59)
K.calc('m', 'Click rate fell from 18% to 6%. Relative drop in percent? Round to 2 decimals.', '66.67', '(before &minus; after) / before.', ['18 &minus; 6 = 12.', '12 / 18 = 0.6667.', eq('66.67%')], check=round(12 / 18 * 100, 2))
K.calc('m', '270 of 300 critical patches were applied within 15 days. Percent?', '90', 'Divide.', ['270 / 300 = 0.9.', 'Times 100.', eq('90%')], check=90)
K.calc('h', 'CIS Controls v8: 56 of 153 safeguards are in IG1. Percent? Round to 1 decimal.', '36.6', 'Divide.', ['56 / 153 = 0.366.', 'Times 100.', eq('36.6%')], check=round(56 / 153 * 100, 1))
K.calc('h', 'The DPDP Act maximum of 250 crore rupees. Write it in rupees (1 crore = 10000000).', '2500000000', 'Multiply.', ['250 &times; 10000000.', 'That is 2.5 billion.', eq('2500000000')], check=2500000000)
K.calc('h', 'Vendor weights 0.4, 0.3, 0.3 and risk scores 80, 50, 70. Weighted score?', '68', 'Multiply and add.', ['0.4 &times; 80 = 32.', '0.3 &times; 50 = 15, 0.3 &times; 70 = 21.', eq('32 + 15 + 21 = 68')], check=68)
K.calc('x', 'Sample size for 99% confidence at a 2% failure rate?', '228', 'Round up.', ['ln 0.01 = &minus;4.6052, ln 0.98 = &minus;0.0202.', 'Ratio = 227.9.', eq('n = 228')], check=228)
K.calc('x', 'ALE falls from 50 lakh to 10 lakh rupees for a control costing 15 lakh. ROSI? Round to 4 decimals.', '1.6667', '(saving &minus; cost) / cost.', ['Saving = 40 lakh.', '(40 &minus; 15) / 15.', eq('&asymp; 1.6667, a 167% return')], check=round(25 / 15, 4))
K.calc('x', 'Population 200 with 10 bad items. Chance a sample of 25, with replacement, finds none? Round to 4 decimals.', '0.2774', '0.95<sup>25</sup>.', ['Each pick is good with 190 / 200 = 0.95.', '25 independent picks.', eq('0.95<sup>25</sup> &asymp; 0.2774')], check=round(0.95 ** 25, 4))

K.assign('gdpr_fine', 'e', 'GDPR maximum fine',
         '<p>Write <code>gdpr_fine(turnover)</code> that returns the maximum fine for a serious breach: the higher of 20000000 or 4% of turnover, as a float rounded to 2 decimals.</p>',
         '''
def gdpr_fine(turnover):
    # your code here
    pass
''', [('gdpr_fine(2000000000)', 80000000.0), ('gdpr_fine(100000000)', 20000000.0), ('gdpr_fine(0)', 20000000.0), ('gdpr_fine(600000000)', 24000000.0)],
         '''
def gdpr_fine(turnover):
    return round(float(max(20000000, 0.04 * turnover)), 2)
''', 'max of the fixed amount and the percentage.', '<p>Actual fines are set by regulators case by case, looking at the harm, intent, cooperation and past record. This is only the ceiling.</p>')
K.assign('audit_size', 'm', 'Audit sample size',
         '<p>Write <code>audit_size(error_rate, confidence)</code> that returns the smallest whole n with 1 &minus; (1 &minus; error_rate)<sup>n</sup> &ge; confidence, using <code>math.ceil(math.log(1 - confidence) / math.log(1 - error_rate))</code> or a loop.</p>',
         '''
import math

def audit_size(error_rate, confidence):
    # your code here
    pass
''', [('audit_size(0.05, 0.95)', 59), ('audit_size(0.02, 0.99)', 228), ('audit_size(0.1, 0.9)', 22), ('audit_size(0.5, 0.75)', 2)],
         '''
import math

def audit_size(error_rate, confidence):
    n = 0
    chance = 0.0
    while chance < confidence:
        n += 1
        chance = 1 - (1 - error_rate) ** n
    return n
''', 'Increase n one at a time until the chance to catch reaches the confidence.', '<p>The loop and the logarithm give the same answer. The loop is easier to read, the formula is faster for tiny error rates.</p>')
K.assign('vendor_score', 'h', 'Weighted vendor risk score',
         '<p>weights and scores are dictionaries with the same keys. Write <code>vendor_score(weights, scores)</code> that returns the weighted sum rounded to 1 decimal, and raises <code>ValueError</code> if the weights do not add up to 1 (allow a difference of 1e-9).</p>',
         '''
def vendor_score(weights, scores):
    # your code here
    pass
''', [('vendor_score({"a": 0.4, "b": 0.3, "c": 0.3}, {"a": 80, "b": 50, "c": 70})', 68.0),
      ('vendor_score({"a": 0.5, "b": 0.5}, {"a": 10, "b": 20})', 15.0),
      ('vendor_score({"a": 1.0}, {"a": 33})', 33.0)],
         '''
def vendor_score(weights, scores):
    if abs(sum(weights.values()) - 1) > 1e-9:
        raise ValueError("weights must add up to 1")
    total = 0
    for key, weight in weights.items():
        total += weight * scores[key]
    return round(total, 1)
''', 'Check the weights first, then add weight times score for each key.', '<p>Weighted scores are simple and easy to explain to a board, but the weights are opinions, so write down why you chose them.</p>')

K.must('GRC', 'Governance (owners, rules, risk appetite), risk management, compliance with proof. Board accountable, CISO runs it, DPO for personal data. Policy, standard, procedure (mandatory), guideline (optional).')
K.must('Frameworks', 'ISO 27001:2022: ISMS, PDCA, 93 Annex A controls (37 org, 8 people, 14 physical, 34 tech), certifiable. NIST CSF 2.0 (Feb 2024): GV, ID, PR, DE, RS, RC, profiles, tiers 1 to 4. CIS v8: 18 controls, 153 safeguards, IG1 56. SOC 2 Type I and II. PCI DSS v4.0.')
K.must('Audit', 'Evidence and sampling. P(catch) = 1 &minus; (1 &minus; p)<sup>n</sup>. n = &lceil;ln(1 &minus; C) / ln(1 &minus; p)&rceil;: 59 for 95% at 5%, 228 for 99% at 2%.')
K.must('India', 'IT Act 2000 (2008): 43 compensation, 43A reasonable security, 66 (3 years or 5 lakh), 66C identity theft, 66D personation, 66F terrorism, 72A disclosure. DPDP 2023 up to 250 crore. CERT-In 6 hours, 180 days.')
K.must('World', 'GDPR (2018): art. 5 principles, 25 privacy by design, 33 72 hours, 35 DPIA, 83 fines up to max(20 million euros, 4% turnover), Meta 1.2 billion (2023). CFAA 1986, Budapest Convention 2001.')
K.must('Privacy and suppliers', 'Privacy by design (Cavoukian), DPIA for high risk. Vendor tiers from R = &Sigma; w<sub>i</sub>s<sub>i</sub>, SOC 2 reports, contract clauses (Target 2013 HVAC). KPIs and KRIs. Compliance is the floor.')

T = K.topic(
    slug='cy-grc', topic='cy-grc', step=(2, 'Intelligence, cloud and governance', 'cy-o2', 'Learning about attackers before they arrive, securing the cloud, and the rules, risk methods and laws that guide security work.', 'Advanced'),
    title='Governance, risk, compliance and cyber law', short='Governance and law', badge='2.3', minutes=75,
    lead='How security is steered and proven: roles and the policy hierarchy, ISO 27001, NIST CSF 2.0, CIS Controls, SOC 2 and PCI DSS, audits with the maths of sampling, Indian cyber law (IT Act, DPDP Act, CERT-In) next to GDPR and other laws, privacy by design, third party risk and security metrics.',
    desc='governance, GRC, risk appetite, CISO, DPO, policy, standard, procedure, guideline, ISO 27001, ISMS, Annex A, NIST CSF 2.0, Govern, CIS Controls v8, SOC 2, Type II, PCI DSS, crosswalk, audit, sampling, sample size, IT Act 2000, section 66, 66C, 66D, 66F, 43A, 72A, DPDP Act 2023, CERT-In, RBI, GDPR, article 33, article 83, fines, Meta, CFAA, Budapest Convention, privacy by design, DPIA, third party risk, vendor tiering, KPI, KRI, ROSI',
    summary='Roles and policies, ISO 27001, NIST CSF 2.0, CIS, SOC 2, PCI DSS, audit sampling, Indian and world cyber law, privacy and third parties.',
    keywords=['governance', 'ISO 27001', 'NIST CSF', 'CIS Controls', 'SOC 2', 'PCI DSS', 'audit sampling', 'IT Act', 'DPDP Act', 'GDPR', 'DPIA'],
    recap='<p>Name owners, write rules in layers, pick a framework, prove controls with honest samples, know the laws that apply, and report results leaders can act on.</p>',
    added='2026-11-15')
