# Responsible AI 1.3: transparency and documentation. Checked against Mitchell et al. "Model Cards for Model Reporting"
# (2019), Gebru et al. "Datasheets for Datasets" (2018, CACM 2021), the Hugging Face model card guide, OpenAI's GPT-4
# system card (March 2023), the Stanford Foundation Model Transparency Index (October 2023), EU AI Act Articles 11 and
# 13 and Annex IV (technical documentation and instructions for use), Article 53 (documentation duties for general
# purpose AI providers) and the European Commission's template for the public summary of training content (July 2025),
# the CycloneDX and SPDX AI BOM formats, and the NIST AI RMF Map and Govern functions.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-transp')
K = Kit()

K.code('card', r'''
# Write a short model card from facts the team already has
facts = {
    "Model": "loan-risk v2",
    "Intended use": "Help staff rank loan applications for review. Not for automatic rejection.",
    "Training data": "Bank applications 2019 to 2024, 120,000 rows",
    "Evaluation": "AUC 0.81 overall, 0.80 women, 0.82 men",
    "Limitations": "Weak for applicants with no credit history",
    "Contact": "model-risk team",
}
for section, text in facts.items():
    print(section.upper())
    print("  " + text)
''')

K.code('lint', r'''
# A model card check in a release pipeline: block release if key sections are missing or empty
REQUIRED = ["Intended use", "Out of scope use", "Training data", "Evaluation by group", "Limitations", "Contact"]
card = {"Intended use": "Rank support tickets", "Training data": "Tickets 2023 to 2025",
        "Evaluation by group": "", "Limitations": "English only", "Contact": "ml-team"}

missing = [s for s in REQUIRED if not card.get(s)]
print("missing or empty:", missing)
print("release allowed:", not missing)
''')

K.code('datasheet', r'''
# A few datasheet questions (Gebru et al.) answered for a dataset, and the ones still open
questions = {
    "Why was the dataset created?": "To train a ticket router",
    "Who is in it, and who is missing?": "Customers in India and the UK. No users under 18.",
    "How was it collected, and with what consent?": "",
    "Was it labelled, and by whom?": "Two support agents per ticket",
    "Should it be used for anything else?": "",
}
open_items = [q for q, a in questions.items() if not a]
print(len(questions) - len(open_items), "answered,", len(open_items), "open")
for q in open_items:
    print("OPEN:", q)
''')

K.lesson('what', 'Why transparency matters', f'''
<h3>The medicine without a leaflet</h3>
<p>In the cupboard you find a little bottle of white tablets. No label. Your grandmother says that they helped her against something once. Would you take one?</p>
<p>Yet people take over models in just this way. In a folder lies <code>model_final_v2_new.pkl</code>. Somebody trained it two years ago, and they have since left. It &ldquo;worked quite well&rdquo;. Nobody knows with which data, for whom, or for which purposes it was never intended. And tomorrow it is to be used to decide about loans.</p>
{wwh('Transparency is clear, honest documentation of an AI system: its purpose, data, testing, limits and who is responsible, shared with the people who need it.',
     'People downstream cannot use, audit or challenge what they cannot see, and laws such as the EU AI Act now require this documentation.',
     'Use standard formats: datasheets for data, model cards for models, system cards for whole systems, and an AI BOM for parts, kept up to date with every release.')}
<p>A leaflet does not make a medicine better. It makes it possible to use it correctly. It says: for headaches. Not for children under six. Not together with alcohol. In 1 of 1,000 cases it causes a rash. Precisely these four kinds of information are what we need for a model.</p>
<p>In October 2023 researchers at Stanford asked how much the ten largest providers tell about their models. Out of 100 points the average was 37. The later editions showed that it goes up and down. So even at the top it is not a matter of course.</p>
{risk('Without documentation, a model built for one purpose gets reused for another, its known weak spots are forgotten, and when something goes wrong nobody can say what data or version was involved.')}
<h3>Who is reading</h3>
<p>Write down for whom it is meant before you begin. The colleague who wants to build it in asks: &ldquo;Can I use it for this?&rdquo; The auditor asks: &ldquo;Did you test it for all groups?&rdquo; And the person who has been refused asks: &ldquo;Whom can I call?&rdquo; The same document has to give all three an answer.</p>
''', kw=['transparency', 'documentation', 'Foundation Model Transparency Index', 'accountability', 'disclosure'])

K.lesson('cards', 'Model cards and datasheets', f'''
<h3>A form with nine questions</h3>
<p>In 2019 Margaret Mitchell and her colleagues suggested giving every model a card, no longer than two pages. It is called a model card, and it has become a standard around the world.</p>
<p>Two of its fields are worth more than all the others together. The first is &ldquo;out of scope&rdquo;: what is this model not intended for? This is uncomfortable to write down, and that is why it is left out so often. &ldquo;Not suitable for automatic refusals.&rdquo; &ldquo;Not tested on children.&rdquo; One sentence like this can prevent a disaster.</p>
<p>The second is the results by group. &ldquo;Accuracy 91 per cent&rdquo; hides more than it shows. &ldquo;91 overall, 92 for men, 90 for women, 71 for people over 75&rdquo; is a completely different piece of information, and it leads straight to a decision.</p>
{viz('astransp')}
<p>In the animation you can switch parts of the card on and off. At the beginning the results by group and the contact are missing. Now three people come and ask questions. The one who wants to use it gets an answer to both. The auditor asks, &ldquo;Was it tested for bias?&rdquo;, and there is silence. The person affected asks, &ldquo;Whom do I contact?&rdquo;, and there is silence again. 4 of 6. Switch on both fields and play it again. Then try the third suggestion, a card with nothing but the purpose. Many real cards look like this.</p>
{run('card')}
<p>The program prints a finished card for a loan model. Read it as though you had to decide tomorrow whether to use it. &ldquo;Not for automatic rejection&rdquo;: good, so there must be a human being there. &ldquo;0.80 women, 0.82 men&rdquo;: the difference is small. &ldquo;Weak for applicants with no credit history&rdquo;: this concerns young people and immigrants, so what do we do with them? In six lines you have learned what you would otherwise have found out after six months.</p>
<h3>The same for data</h3>
<p>A model is only as good as what it learned from. So data need a leaflet as well. Timnit Gebru and her colleagues had the idea from electronics: every resistor for a few cents comes with a data sheet, on which it says at what temperature it works. Collections of data that cost millions had nothing.</p>
{run('datasheet')}
<p>The program checks five questions. Three have been answered, two are open. And look at which ones: how were the data collected and with whose consent, and may they be used for something else? Those are the two uncomfortable ones. If nobody knows the answer, then that is an answer as well, and one has to write it down: &ldquo;Unknown. The person who collected them has left the company.&rdquo; An honest gap is better than a nice sentence.</p>
<h3>A card is filled in</h3>
<p>Let us fill one in together. The model estimates how long a repair in a bicycle workshop will take.</p>
<p>What is it for? &ldquo;It helps the person at the counter to tell a customer when the bicycle will be ready.&rdquo; What is it not for? &ldquo;Not for paying the mechanics by it. Not for electric bicycles, since there were only 12 of them in the data.&rdquo; Who built it, and when? &ldquo;Ravi, March 2026, version 3.&rdquo;</p>
<p>What did it learn from? &ldquo;4,200 repairs from 2023 to 2025 from our two shops.&rdquo; How good is it? &ldquo;On average it is 25 minutes out. With simple things such as a tyre 8 minutes. With gears 55 minutes.&rdquo; Is it worse for some? &ldquo;In the shop in the north it is 40 minutes out, since they write down the times differently there.&rdquo; What are we worried about? &ldquo;That customers take the number as a promise.&rdquo; What is to be done about it? &ldquo;The screen always shows a range.&rdquo; Who is responsible? &ldquo;Meera, extension 12.&rdquo;</p>
<p>This took ten minutes. Look at what it does. The sentence about electric bicycles prevents a wrong use that would certainly have happened, since half of the customers in 2027 will have one. The sentence about the north has shown Ravi what he has to do next. And the one about the pay is perhaps the most important. In half a year somebody will have the idea of measuring the mechanics by it. Then the sentence is already there.</p>
<p>You see that a good card is less a description of the past than a letter to people who will come later and do not know you.</p>
''', kw=['model cards', 'Mitchell 2019', 'datasheets for datasets', 'Gebru', 'intended use', 'out of scope', 'disaggregated evaluation', 'Hugging Face'])

K.lesson('system', 'System cards, AI BOMs and the law', f'''
<h3>The engine and the car</h3>
<p>A model card describes the engine. But nobody drives an engine. They drive a car, with brakes, with airbags, with a speed limit. Two cars with the same engine can be of very different safety.</p>
<p>What people really use is a system: the model, and in addition the instructions, the filters, the tools, the people who watch. A system card describes the whole thing. It also says what one was afraid of beforehand, how one tested it, what was found and what was done about it. When GPT-4 appeared in March 2023, such a card was published with it, and other providers do the same.</p>
<p>If you want to learn how professionals think about dangers, then read one of these. They are free, they are fairly easy to read, and they are full of real examples.</p>
{table(['Document', 'Describes', 'Main readers'], [
    ['Datasheet', 'A dataset', 'Data and model teams, auditors'],
    ['Model card', 'One model', 'Developers, deployers, auditors'],
    ['System card', 'A whole AI product', 'Users, public, regulators'],
    ['AI BOM', 'Every part and its origin', 'Security and supply chain teams'],
    ['Annex IV file', 'A high risk system for the EU AI Act', 'Notified bodies, regulators']])}
<h3>From good custom to law</h3>
<p>What began as a suggestion by researchers is now partly law in Europe. Whoever builds a high risk system there has to have technical documentation, and a list in the law, Annex IV, says what has to be in it. And those who use it have to receive instructions that they can understand. The providers of large general models have had duties of their own since August 2025, including a summary of what they trained with.</p>
{law([
    ['August 2025', 'EU AI Act Article 53 duties for general purpose AI providers apply, with the training content summary template from July 2025'],
    ['As high risk rules phase in', 'Article 11 and Annex IV technical documentation, Article 13 instructions for use']])}
<p>If you compare Annex IV with a good model card, you will find most things again: purpose, data, results, limits, supervision by people. Whoever fills in their cards properly has already done half of the work. Whoever begins only when the letter from the authority arrives has to try to remember what happened two years ago.</p>
{see('ai-security', 'as-supply', 'The AI supply chain', 'The AI BOM and how to verify each part.')}
<h3>Why a card for the model is not enough</h3>
<p>An example from a hospital. The model is excellent, and its card is exemplary. It recognises signs of a dangerous infection from the values in the laboratory. It is built into a system. This system sends a message to the ward. The message appears in a window in which there are already 140 others. The nurse clicks them away, since she has to look after eleven patients.</p>
<p>If you read only the card of the model, you see 0.89 and are pleased. If you describe the system, you have to write: &ldquo;The warning is seen on average after 3 hours.&rdquo; Suddenly it is clear that the most important improvement has nothing to do with the model. It has to do with the window.</p>
<p>So in a system card there are questions that no model can answer. Where does the input come from, and what if it is missing? What does a person see, and what do they do next? What happens if the model fails, is there a paper form? Which other parts could be wrong? Go through the whole way from the first number to the last hand movement. The weakest place is seldom where the mathematics is.</p>
''', kw=['system cards', 'GPT-4 system card', 'AI BOM', 'EU AI Act Annex IV', 'Article 13', 'Article 53', 'training content summary'])

K.lesson('practice', 'Making documentation real', f'''
<h3>The recipe book with yellow notes</h3>
<p>There are two kinds of recipe books. One stands on the shelf, beautiful and unread. The other lies beside the stove, has grease stains and little notes in it: &ldquo;less sugar&rdquo;, &ldquo;20 minutes were enough&rdquo;. Only the second one is alive.</p>
<p>Documentation dies if it lies somewhere else than the work. So put the card right beside the model, in the same place as the code. Whoever changes the model has to touch the card as well, in the same step.</p>
<p>And let a machine check that it is there.</p>
{run('lint')}
<p>The program looks at a card and lists what is missing or empty. Here it is the out of scope use and the results by group, so the two most important ones. In the last line it says: release allowed: False. The model does not go out. This sounds strict and is a relief. Nobody has to argue and nobody has to be the unpleasant one. The machine says no until it is filled in.</p>
<p>Even better: let it fill in itself what it can. The numbers from the last test can be entered automatically. Then they are never out of date. The human being writes only what no machine knows: what is it for, what not, what are we worried about?</p>
{controls([
    ['Card in version control', 'Card and model versions stay matched', 'Model repository'],
    ['Auto filled metrics', 'Numbers come from real evaluation runs', 'Training pipeline'],
    ['Release gate', 'Blocks models with missing sections', 'CI and deployment'],
    ['Plain language summary', 'Lets affected people understand', 'Product pages'],
    ['Review on change', 'Updates the card for every new version', 'Change management']])}
{setup('A model card on Hugging Face', [
    ['Create', 'Add a <code>README.md</code> to the model repository. Its top block (YAML) holds tags, licence and metrics.'],
    ['Fill', 'Use the Hugging Face model card template sections: uses, out of scope, bias and limits, training, evaluation.'],
    ['Check', 'Make sure evaluation results are split by the groups and conditions that matter.'],
    ['Keep current', 'Update the card in the same commit as every new model version.']])}
<h3>A test in five minutes</h3>
<p>Give your card to somebody from another department. They read it, put it down, and then you ask three questions. What is this model for? What should one not use it for? What would you do if you thought it was wrong? If they can answer all three, the card is good. If they begin to turn the pages, it is too long. If they say, &ldquo;It works with gradient boosting&rdquo;, then you wrote it for yourself.</p>
<p>And be honest. A card without a single weakness is advertising. Every reader with a little experience becomes suspicious at once. If there is a sentence such as &ldquo;We did not test it with people over 75&rdquo;, then one believes the rest too.</p>
<h3>Keeping it alive over the years</h3>
<p>A year later. Ravi has left, and the model is now in version 9. The card says version 3. What has happened? Nobody was careless. Each time there was a small change, &ldquo;not worth touching the card for&rdquo;, and six small ones make a large one.</p>
<p>Three habits help. The first: the card carries the same number as the model, and if they differ, the release stops. The second: every card has a date on which it expires. After twelve months somebody has to read it and confirm it, even if nothing has changed. The third: the old versions are kept. If somebody complains about a decision from last May, you have to be able to say what applied in May.</p>
<p>The last point is easily underestimated. A decision is judged by what was known at the time. Whoever can show the card from May has an answer in five minutes. Whoever has only the present one has to try to remember, and in court nobody likes to rely on memory.</p>
''', kw=['docs as code', 'release gate', 'honest limitations', 'plain language', 'Hugging Face model card template'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Every model needs a clear label: what it is for and where it fails.</p>',
    '<p>Model cards, datasheets, results split by group.</p>',
    '<p>System cards, AI BOMs, release gates, Annex IV and Article 53 duties.</p>',
    '<p>Organisation wide documentation programs, transparency indices, standards work.</p>')}
{grow('Label your models.', 'Write cards and datasheets.', 'Run documentation as a program.')}
{deep('transparency versus security', '<p>Some details, such as exact filters or system prompts, can help attackers if published. Good practice is layered disclosure: share full detail with regulators and auditors under confidentiality, give deployers what they need to use the system safely, and give the public a clear summary.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Being transparent means publishing everything, including the code and the data.&rdquo; It means giving everybody what they need in order to decide. For a patient a hundred thousand lines of code are no transparency. Two honest sentences are. And some things may not be published at all, for example personal data or exact limits that fraudsters would exploit.</p>
''', kw=['beginner', 'expert', 'layered disclosure'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write a card for something that you know well, your bicycle for example: what is it for, what not, where are its weaknesses, whom does one ask. It takes ten minutes. After that the card for a model will no longer seem strange to you.</p>
{recap([
    '<b>Why</b>: people cannot use, audit or challenge what they cannot see. FMTI 2023 average was 37 out of 100.',
    '<b>Model cards</b> (Mitchell 2019): uses, out of scope, data, results by group, limits, contact.',
    '<b>Datasheets</b> (Gebru 2018): why, what, how collected and with what consent, what not to use it for.',
    '<b>Systems and law</b>: system cards, AI BOM, EU AI Act Article 11 and Annex IV, Article 13, Article 53.',
    '<b>Make it real</b>: version control, auto filled metrics, release gates, honest limits, layered disclosure.'],
    'Responsible AI in practice 2.1: deepfakes, watermarks and content provenance.')}
{files('Two tasks: find missing card sections and score a datasheet.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A model card is', ['A payment card', 'A short document describing a model’s use, data, results and limits', 'A GPU part', 'A password'], 1, 'A label for a model.', 'Mitchell et al., 2019.')
K.quiz('e', 'Datasheets describe', ['Models', 'Datasets', 'Laptops', 'Prompts'], 1, 'Data.', 'Gebru et al., 2018.')
K.quiz('e', 'Why list out of scope uses?', ['For length', 'So nobody reuses the model where it was never meant to work', 'To hide data', 'For marketing'], 1, 'Prevent misuse.', 'Reuse causes harm.')
K.quiz('m', 'Why report results by group?', ['It looks nice', 'One overall number can hide poor results for some people', 'It is faster', 'It hides bias'], 1, 'Disaggregate.', 'A core model card idea.')
K.quiz('m', 'A system card describes', ['Only the weights', 'The whole product: model, prompts, filters, tools and safety testing', 'A dataset', 'A licence'], 1, 'Whole system.', 'GPT-4 system card, March 2023.')
K.quiz('m', 'Which EU AI Act part lists technical documentation for high risk systems?', ['Annex IV', 'Annex XIII', 'Recital 1', 'Article 99'], 0, 'Annex IV.', 'With Article 11.')
K.quiz('m', 'General purpose AI providers must publish', ['Their source code', 'A summary of training content using the Commission template', 'Their salaries', 'Nothing'], 1, 'Article 53.', 'Template released July 2025.')
K.quiz('h', 'The first Foundation Model Transparency Index (2023) found an average score of', ['37 out of 100', '90 out of 100', '100 out of 100', '5 out of 100'], 0, 'Low.', 'Lots of room to improve.')
K.quiz('h', 'A release gate for model cards should', ['Block models whose cards miss key sections', 'Delete old cards', 'Publish secrets', 'Skip tests'], 0, 'Docs as code.', 'Missing docs, no release.')
K.quiz('h', 'Layered disclosure means', ['Publishing everything', 'Full detail to regulators, what deployers need, and a clear public summary', 'Hiding everything', 'Only internal notes'], 1, 'Right detail for each reader.', 'Balances security and openness.')
K.quiz('x', 'Interview: your company has 40 models in production and almost no documentation. Where do you start?', ['Write everything at once', 'Inventory all models, rank by risk, write cards first for high risk ones using a standard template with results by group and limits, fill metrics from pipelines, add a release gate for new versions, and plan the rest over time', 'Ignore old models', 'Ask the models to document themselves'], 1, 'Inventory, prioritise, automate.', 'Start where harm is greatest.')

K.calc('e', 'A card template has 8 sections and a team filled 6. What percent is complete?', '75', '6 / 8 &times; 100.', ['6 / 8 = 0.75.', '&times; 100.', eq('75 percent')], check=75)
K.calc('e', 'A company has 40 models and 12 have cards. How many still need one?', '28', 'Subtract.', ['40 − 12.', '= 28.', eq('28')], check=28)
K.calc('m', 'Writing one card takes 6 hours. How many hours for 28 cards?', '168', 'Multiply.', ['28 &times; 6.', '= 168.', eq('168 hours')], check=168)
K.calc('m', 'Accuracy is 0.91 overall, 0.93 for group A and 0.82 for group B. What is the gap in points?', '11', 'Subtract, times 100.', ['0.93 − 0.82 = 0.11.', '&times; 100.', eq('11 points, hidden by the overall number')], check=11, tol=0.01)
K.calc('h', 'FMTI 2023 average was 37 of 100 indicators. How many indicators were missing on average?', '63', 'Subtract.', ['100 − 37.', '= 63.', eq('63')], check=63)
K.calc('h', 'Auto filling metrics cuts card time from 6 to 2 hours. Hours saved over 28 cards?', '112', 'Saving per card times cards.', ['6 − 2 = 4.', '4 &times; 28.', eq('112 hours')], check=112)

K.assign('miss', 'e', 'Find missing card sections',
         '<p>Write <code>missing_sections(card, required)</code>. card is a dict, required is a list. Return the list of required sections that are absent or whose text is empty after stripping spaces, in the order of required.</p>',
         '''
def missing_sections(card, required):
    # your code here
    pass
''', [('missing_sections({"Use": "x", "Data": " "}, ["Use", "Data", "Limits"])', ['Data', 'Limits']), ('missing_sections({"A": "1"}, ["A"])', []), ('missing_sections({}, [])', [])],
         '''
def missing_sections(card, required):
    return [s for s in required if not str(card.get(s, "")).strip()]
''', 'Use get with a default, then strip.', '<p>Run this in CI before every release.</p>')
K.assign('score', 'm', 'Score a datasheet',
         '<p>Write <code>datasheet_score(answers)</code>. answers maps questions to answer text. Return the percent of questions with a non empty answer, rounded to the nearest whole number. Return 0 for an empty dict.</p>',
         '''
def datasheet_score(answers):
    # your code here
    pass
''', [('datasheet_score({"a": "yes", "b": "", "c": "no", "d": "x"})', 75), ('datasheet_score({})', 0), ('datasheet_score({"a": " "})', 0)],
         '''
def datasheet_score(answers):
    if not answers:
        return 0
    done = sum(1 for v in answers.values() if v.strip())
    return round(done * 100 / len(answers))
''', 'Count answers that are not blank.', '<p>Open questions are a to do list, not a failure.</p>')

K.must('Why', 'People cannot use, audit or challenge what they cannot see. FMTI (October 2023) average 37 of 100.')
K.must('Model cards', 'Mitchell et al. 2019: intended and out of scope uses, data, results split by group, limits, contact.')
K.must('Datasheets', 'Gebru et al. 2018: motivation, composition, collection and consent, labelling, recommended and forbidden uses.')
K.must('Systems and law', 'System cards (GPT-4, March 2023), AI BOM, EU AI Act Article 11 with Annex IV, Article 13, Article 53 with the July 2025 template.')
K.must('Practice', 'Cards in version control, metrics from pipelines, release gates, honest limits, layered disclosure.')

T = K.topic(
    slug='as-transp', topic='as-transp', step=(1, 'Fair, explainable and documented', 'as-r1', 'Measuring and reducing bias, explaining decisions, and writing down how models were built.', 'Responsible AI in practice'),
    title='Transparency and documentation: model cards, datasheets and system cards', short='Transparency and docs', badge='1.3', minutes=40,
    lead='Why AI needs labels, how to write model cards and datasheets, system cards and AI BOMs for whole products, the EU AI Act documentation duties, and how to keep documentation honest and current.',
    desc='AI transparency, model cards, datasheets for datasets, system cards, AI BOM, Foundation Model Transparency Index, EU AI Act Annex IV, Article 13, Article 53, training content summary, Hugging Face model card, documentation as code',
    summary='Document data, models and systems with datasheets, model cards and system cards, and keep them honest.',
    keywords=['model cards', 'datasheets', 'system cards', 'transparency'],
    recap='<p>Give every model and dataset an honest label, split results by group, say clearly where it fails, and update the label with every release.</p>',
    added='2026-12-03')
