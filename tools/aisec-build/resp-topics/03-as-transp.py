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
{talk('Imagine buying medicine with no label: no ingredients, no dose, no warnings. Nobody would accept that, yet many AI models are shipped with little more than a name. Transparency means writing down, in plain words, what a model or dataset is for, how it was made, how well it works for different people and where it fails. That lets the next team use it safely, lets auditors check it and lets affected people understand it. In October 2023 Stanford’s first Foundation Model Transparency Index scored ten major model developers on 100 indicators. The average score was only 37 out of 100.')}
{wwh('Transparency is clear, honest documentation of an AI system: its purpose, data, testing, limits and who is responsible, shared with the people who need it.',
     'People downstream cannot use, audit or challenge what they cannot see, and laws such as the EU AI Act now require this documentation.',
     'Use standard formats: datasheets for data, model cards for models, system cards for whole systems, and an AI BOM for parts, kept up to date with every release.')}
{risk('Without documentation, a model built for one purpose gets reused for another, its known weak spots are forgotten, and when something goes wrong nobody can say what data or version was involved.')}
''', kw=['transparency', 'documentation', 'Foundation Model Transparency Index', 'accountability', 'disclosure'])

K.lesson('cards', 'Model cards and datasheets', f'''
{talk('In 2019 Margaret Mitchell and colleagues proposed model cards: a short document shipped with every model. It covers who made it and when, intended uses and uses that are out of scope, the factors that matter (such as groups of people or conditions), metrics, evaluation data, training data, ethical considerations, and caveats. A key idea is to report results separately for different groups, not just one overall number. Datasheets for datasets, from Timnit Gebru and colleagues (2018), do the same for data, with questions about why it was made, what is in it, how it was collected and with what consent, how it was cleaned and labelled, and what it should not be used for. Hugging Face shows a model card on every model page.')}
{viz('astransp')}
{run('card')}
{run('datasheet')}
''', kw=['model cards', 'Mitchell 2019', 'datasheets for datasets', 'Gebru', 'intended use', 'out of scope', 'disaggregated evaluation', 'Hugging Face'])

K.lesson('system', 'System cards, AI BOMs and the law', f'''
{talk('A model card describes one model, but users meet whole systems: the model plus prompts, filters, tools and people. A system card describes that whole system, including safety testing and what was done about the risks found. OpenAI published a system card with GPT-4 in March 2023, and other labs now do the same. The AI BOM from the supply chain chapter lists every part. The EU AI Act turns much of this into law. High risk systems need technical documentation listed in Annex IV (Article 11) and clear instructions for use for deployers (Article 13). Providers of general purpose AI models must keep technical documentation, give information to downstream providers and publish a summary of training content using a template the European Commission released in July 2025 (Article 53).')}
{table(['Document', 'Describes', 'Main readers'], [
    ['Datasheet', 'A dataset', 'Data and model teams, auditors'],
    ['Model card', 'One model', 'Developers, deployers, auditors'],
    ['System card', 'A whole AI product', 'Users, public, regulators'],
    ['AI BOM', 'Every part and its origin', 'Security and supply chain teams'],
    ['Annex IV file', 'A high risk system for the EU AI Act', 'Notified bodies, regulators']])}
{law([
    ['August 2025', 'EU AI Act Article 53 duties for general purpose AI providers apply, with the training content summary template from July 2025'],
    ['As high risk rules phase in', 'Article 11 and Annex IV technical documentation, Article 13 instructions for use']])}
{see('ai-security', 'as-supply', 'The AI supply chain', 'The AI BOM and how to verify each part.')}
''', kw=['system cards', 'GPT-4 system card', 'AI BOM', 'EU AI Act Annex IV', 'Article 13', 'Article 53', 'training content summary'])

K.lesson('practice', 'Making documentation real', f'''
{talk('Documents written once and forgotten do more harm than good, because they give false comfort. Good teams treat documentation like code. The card lives next to the model in version control, is filled in from real pipeline results where possible, and a release check blocks any model whose card is missing key sections. Write for the reader: a deployer needs to know when not to use the model, an affected person needs plain words and a contact. Be honest about limits. A card that only shows good numbers is marketing, not transparency.')}
{run('lint')}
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
''', kw=['docs as code', 'release gate', 'honest limitations', 'plain language', 'Hugging Face model card template'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a model should come with a label. A student writes a model card and a datasheet. A professional builds documentation into the pipeline, writes system cards and meets EU AI Act documentation duties. An expert designs documentation programs across an organisation and contributes to standards.')}
{ladder(
    '<p>Every model needs a clear label: what it is for and where it fails.</p>',
    '<p>Model cards, datasheets, results split by group.</p>',
    '<p>System cards, AI BOMs, release gates, Annex IV and Article 53 duties.</p>',
    '<p>Organisation wide documentation programs, transparency indices, standards work.</p>')}
{grow('Label your models.', 'Write cards and datasheets.', 'Run documentation as a program.')}
{deep('transparency versus security', '<p>Some details, such as exact filters or system prompts, can help attackers if published. Good practice is layered disclosure: share full detail with regulators and auditors under confidentiality, give deployers what they need to use the system safely, and give the public a clear summary.</p>')}
''', kw=['beginner', 'expert', 'layered disclosure'])

K.lesson('recap', 'Chapter summary', f'''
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
