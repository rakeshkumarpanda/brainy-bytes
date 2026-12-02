# Tune 1.3: aligning models with preferences. Checked against Christiano et al. 2017 (learning from human preferences),
# Ouyang et al. 2022 (InstructGPT: SFT, reward model, PPO, people preferred the 1.3B InstructGPT to the 175B GPT-3),
# Bai et al. 2022 (Constitutional AI and RL from AI feedback), Rafailov et al. 2023 (DPO), Shao et al. 2024 (GRPO in
# DeepSeekMath), DeepSeek-AI January 2025 (DeepSeek-R1, rule based rewards for accuracy and format), Sharma et al. 2023
# (sycophancy), and the Hugging Face TRL documentation (DPOTrainer, DPOConfig, prompt chosen rejected datasets).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-align')
K = Kit()

K.code('reward', r'''
# A reward model scores answers. Bradley Terry turns two scores into "how likely people prefer A"
import math

def prefer(score_a, score_b):
    return 1 / (1 + math.exp(-(score_a - score_b)))

pairs = [("clear and kind", 2.1, "rude", -1.3),
         ("short and correct", 1.0, "long and correct", 0.6),
         ("confident but wrong", 0.4, "honest I am not sure", 0.9)]
for a, sa, b, sb in pairs:
    print(f"P(people prefer '{a}' over '{b}') = {prefer(sa, sb):.2f}")
''')

K.code('dpo', r'''
# The DPO loss for one preference pair
import math

def dpo_loss(pol_chosen, ref_chosen, pol_rejected, ref_rejected, beta):
    margin = (pol_chosen - ref_chosen) - (pol_rejected - ref_rejected)   # log probability ratios
    return -math.log(1 / (1 + math.exp(-beta * margin)))

ref_c, ref_r = -42.0, -40.0                      # the reference model slightly prefers the rejected answer
for step, (pc, pr) in enumerate([(-42.0, -40.0), (-39.0, -43.0), (-36.0, -46.0)]):
    print(f"step {step}: loss {dpo_loss(pc, ref_c, pr, ref_r, beta=0.1):.3f}")
''')

K.code('grpo', r'''
# GRPO idea: sample a group of answers, reward them with a rule, compare each to the group average
import statistics

question = "What is 17 * 3?"
answers = ["51", "41", "51", "fifty one", "54", "51"]
rewards = [1.0 if a == "51" else 0.0 for a in answers]      # a checkable reward: is it exactly right
mean, sd = statistics.mean(rewards), statistics.pstdev(rewards)
for a, r in zip(answers, rewards):
    adv = (r - mean) / sd if sd else 0.0
    print(f"{a:10s} reward {r}  advantage {adv:+.2f}  ->", "make more likely" if adv > 0 else "make less likely")
''')

DPO = '''from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import DPOConfig, DPOTrainer

name = "Qwen/Qwen2.5-0.5B-Instruct"
model = AutoModelForCausalLM.from_pretrained(name)
tokenizer = AutoTokenizer.from_pretrained(name)

data = load_dataset("json", data_files="prefs.jsonl", split="train")

trainer = DPOTrainer(
    model=model,
    args=DPOConfig(output_dir="tutor-dpo", beta=0.1, num_train_epochs=1),
    processing_class=tokenizer,
    train_dataset=data,
)
trainer.train()'''

PREFS = '''{"prompt": "Explain photosynthesis to a 10 year old.", "chosen": "Leaves use sunlight, water and air to make sugar, which is food for the plant. They give out oxygen, which we breathe.", "rejected": "Photosynthesis is the light dependent conversion of CO2 via the Calvin cycle in chloroplasts."}
{"prompt": "Is it safe to eat raw chicken?", "chosen": "No. Raw chicken can carry Salmonella and other germs. Cook it until the inside is no longer pink and the juices run clear.", "rejected": "Sure, many people do."}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why a model needs more than pretraining', f'''
{talk('A model trained only to predict the next word copies the internet, the good and the bad. Ask it a question and it may continue with more questions, ramble, or say something harmful, because that also appears online. Supervised fine tuning teaches it to answer like an assistant, but it is hard to write a perfect answer for everything. It is much easier for people to compare two answers and say which is better. Preference tuning uses those comparisons to steer the model towards answers people find helpful, honest and harmless. This step, often called alignment, is what turned GPT-3 into ChatGPT style assistants. In 2022 OpenAI reported that people preferred answers from a 1.3 billion parameter InstructGPT model over the 175 billion parameter GPT-3, a model more than 100 times larger.')}
{wwh('Preference tuning trains a model using judgements of which of two answers is better.',
     'Pretraining copies the internet. Comparisons are easier for people to give than perfect answers, and they capture taste, safety and helpfulness.',
     'Collect prompts with a chosen and a rejected answer, then train with RLHF (a reward model plus reinforcement learning) or directly with DPO.')}
{scene('a cooking competition', '<p>Judges at a cooking show rarely write the perfect recipe themselves. They taste two dishes and say which is better. Over many rounds the cooks learn what the judges like. Preference tuning learns from the same kind of “this one is better” choices.</p>')}
''', kw=['alignment', 'preference tuning', 'helpful honest harmless', 'InstructGPT', 'human feedback'])

K.lesson('rlhf', 'RLHF: reward model plus reinforcement learning', f'''
{talk('RLHF, reinforcement learning from human feedback, has three stages. First, supervised fine tuning on example answers. Second, people compare pairs of answers, and a reward model is trained to give the preferred answer a higher score. The Bradley Terry formula turns two scores into the chance that people prefer one. Third, the model writes answers, the reward model scores them, and a reinforcement learning method called PPO nudges the model towards higher scores. A penalty, measured as KL divergence from the starting model, stops it from drifting too far. Without that penalty the model can find tricks that please the reward model but not people, called reward hacking, such as very long answers or flattering words.')}
{steps('The three stages of RLHF (InstructGPT, 2022)', [
    'Supervised fine tuning: train on answers written by people.',
    'Reward model: people rank answers, a model learns to score them.',
    'Reinforcement learning: PPO raises the reward while a KL penalty keeps the model close to the start.'])}
{eq('P(A preferred over B) = &sigma;(r<sub>A</sub> &minus; r<sub>B</sub>) = 1 / (1 + e<sup>&minus;(r<sub>A</sub> &minus; r<sub>B</sub>)</sup>)')}
{run('reward')}
{note('Preference tuning can teach sycophancy, telling people what they want to hear, because people sometimes rate agreeable answers higher. Anthropic researchers described this in 2023. Good preference data rewards honest answers, even unwelcome ones.', 'warn')}
''', kw=['RLHF', 'reinforcement learning from human feedback', 'reward model', 'Bradley Terry', 'PPO', 'KL penalty', 'reward hacking', 'sycophancy'])

K.lesson('dpo', 'DPO: preferences without a reward model', f'''
{talk('RLHF is powerful but complicated: two models, a reinforcement learning loop, and many settings to tune. Direct Preference Optimization, DPO, from Rafailov and colleagues in 2023, showed you can skip the reward model and the RL loop. It trains on the same prompt, chosen and rejected triples with a simple loss. For each pair it measures how much more the model likes the chosen answer than a frozen reference model does, and the same for the rejected answer. The loss falls as the gap between the two grows. Beta controls how strongly that gap counts and, in effect, how far the model may move from the reference. DPO became popular because it is stable and runs like normal fine tuning. Play the animation and watch the margin grow.')}
{viz('gadpo')}
{eq('L = &minus;log &sigma;( &beta; [ log &pi;(y<sub>w</sub>) / &pi;<sub>ref</sub>(y<sub>w</sub>) &minus; log &pi;(y<sub>l</sub>) / &pi;<sub>ref</sub>(y<sub>l</sub>) ] )')}
{run('dpo')}
{api('prefs.jsonl', PREFS, {1: 'A prompt, the answer people chose and the one they rejected.', 2: 'Safety preferences use the same format.'}, lang='json')}
{api('dpo_train.py', DPO, {5: 'Start from your fine tuned model, or an instruct model.', 9: 'prompt, chosen and rejected columns.', 13: 'beta 0.1 is the usual starting value.', 14: 'The tokenizer is passed as processing_class.'})}
{setup('Run DPO with TRL', [
    ['Install', '<code>pip install -U trl transformers datasets accelerate</code>.'],
    ['Data', 'Save prefs.jsonl with at least a few hundred real preference pairs.'],
    ['Train', 'Run dpo_train.py on a GPU notebook. Add a LoRA config through peft_config to save memory.'],
    ['Check', 'Compare answers before and after on prompts that were not in the data.']])}
''', kw=['DPO', 'Direct Preference Optimization', 'reference model', 'beta', 'chosen', 'rejected', 'DPOTrainer', 'Rafailov 2023'])

K.lesson('ai', 'AI feedback, constitutions and verifiable rewards', f'''
{talk('Human comparisons are slow and costly, so newer methods let AI help. In Constitutional AI, from Anthropic in 2022, the model criticises and rewrites its own answers using a written list of principles, its constitution, and an AI model then picks the better of two answers for preference training. This is called RLAIF, reinforcement learning from AI feedback. For maths and code there is an even simpler judge: check the answer. Reinforcement learning with verifiable rewards gives a reward of 1 when the final answer is right or the code passes its tests. GRPO, from the DeepSeekMath paper in 2024, samples a group of answers to the same question and compares each reward with the group average, so no separate value model is needed. DeepSeek-R1, released in January 2025, used this kind of rule based reward to grow long step by step reasoning.')}
{run('grpo')}
{table(['Method', 'Feedback comes from', 'Note'], [
    ['RLHF with PPO', 'People rank answers, a reward model learns', 'InstructGPT 2022, powerful but complex'],
    ['DPO', 'People or AI pick chosen and rejected', 'Simple and stable, no reward model'],
    ['Constitutional AI and RLAIF', 'An AI judge guided by written principles', 'Anthropic 2022, less human labelling'],
    ['GRPO with verifiable rewards', 'Rules: is the answer right, do tests pass', 'DeepSeekMath 2024, DeepSeek-R1 2025'],
    ['KTO, ORPO and others', 'Single good or bad labels, or one combined step', 'Variations on the same idea']])}
{lab('Your own preference set', 'Pick 20 questions a younger student might ask about science. For each, write one clear, kind answer and one confusing or rude answer. Save them as prefs.jsonl. Run DPO on a small instruct model with LoRA for one epoch, and compare three answers before and after.')}
''', kw=['Constitutional AI', 'RLAIF', 'AI feedback', 'verifiable rewards', 'RLVR', 'GRPO', 'DeepSeek-R1', 'DeepSeekMath', 'KTO', 'ORPO'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows assistants learn from people choosing better answers. A student computes reward model probabilities and a DPO loss, and runs DPO with TRL. A professional builds preference datasets, chooses between DPO and RL methods, and watches for reward hacking and sycophancy. An expert designs alignment pipelines with AI feedback, verifiable rewards and safety evaluations.')}
{ladder(
    '<p>Pretraining copies text. Preference tuning teaches which answers people like.</p>',
    '<p>RLHF stages, Bradley Terry, the DPO loss, a DPO run with TRL.</p>',
    '<p>Preference data quality, KL limits, reward hacking, sycophancy, choosing DPO or GRPO.</p>',
    '<p>Constitutions and RLAIF, verifiable rewards for reasoning, safety and honesty evaluations.</p>')}
{grow('Understand alignment.', 'Run preference tuning.', 'Design alignment pipelines.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: comparisons are easier than perfect answers. A 1.3B InstructGPT beat the 175B GPT-3 in people’s eyes.',
    '<b>RLHF</b>: SFT, reward model (Bradley Terry), PPO with a KL penalty. Watch for reward hacking and sycophancy.',
    '<b>DPO</b>: no reward model, no RL loop. Loss on prompt, chosen, rejected against a reference, scaled by beta.',
    '<b>AI feedback</b>: Constitutional AI and RLAIF. Verifiable rewards and GRPO for maths and code, as in DeepSeek-R1.',
    '<b>Practice</b>: TRL DPOTrainer, prefs JSONL, LoRA to save memory, compare before and after.'],
    'Tune 2.1: running open models on your own computer.')}
{files('Two tasks: a reward model probability and GRPO style group advantages.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why use comparisons between two answers?', ['They are random', 'It is easier for people to pick the better answer than to write a perfect one', 'They are free', 'Models cannot read'], 1, 'Easier judgements.', 'This is the base of RLHF and DPO.')
K.quiz('e', 'RLHF stands for', ['Really Large Hidden Functions', 'Reinforcement learning from human feedback', 'Random layer hyper fitting', 'Read, learn, hold, forget'], 1, 'Human feedback.', 'Used for InstructGPT and ChatGPT style models.')
K.quiz('e', 'A DPO training row contains', ['Only an image', 'A prompt, a chosen answer and a rejected answer', 'Only a label', 'A video'], 1, 'Preference triple.', 'Saved as JSONL.')
K.quiz('m', 'What does the reward model do in RLHF?', ['Writes answers', 'Scores answers so the policy can be trained towards higher scores', 'Stores data', 'Nothing'], 1, 'Scores.', 'Trained on human rankings.')
K.quiz('m', 'Why add a KL penalty?', ['To speed up GPUs', 'To keep the model close to where it started and limit reward hacking', 'To add data', 'To shorten prompts'], 1, 'Stay close.', 'Beta plays this role in DPO.')
K.quiz('m', 'Two answers score 1.0 and 1.0 on the reward model. The chance people prefer the first is', ['0', '0.5', '1', '2'], 1, 'Equal scores.', 'σ(0) = 0.5.')
K.quiz('m', 'Reward hacking is', ['Stealing a model', 'The model finding tricks that raise the reward without being better for people', 'A GPU bug', 'Fast training'], 1, 'Gaming the score.', 'For example padding answers to look thorough.')
K.quiz('h', 'What does DPO remove compared with RLHF?', ['The data', 'The separate reward model and the RL loop', 'The tokenizer', 'The model'], 1, 'Simpler.', 'It trains directly on preferences.')
K.quiz('h', 'GRPO compares each answer’s reward with', ['A fixed number', 'The average reward of a group of answers to the same question', 'The model size', 'Nothing'], 1, 'Group baseline.', 'No value model is needed.')
K.quiz('h', 'Constitutional AI uses', ['Laws of a country only', 'A written list of principles to let AI critique answers and give feedback', 'More GPUs', 'No feedback'], 1, 'Principles.', 'This is RLAIF, AI feedback.')
K.quiz('x', 'Interview: users say your assistant agrees with them even when they are wrong. How do you fix it in training?', ['More flattering data', 'Add preference pairs where the honest correction is chosen over agreement, check raters, and evaluate sycophancy before and after', 'Raise temperature', 'Remove the system prompt'], 1, 'Reward honesty.', 'Sycophancy comes partly from preference data.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Reward scores: answer A 2.0, answer B 2.0. Chance people prefer A?', '0.5', 'σ of the difference.', ['Difference: 0.', 'σ(0) = 1 / (1 + 1).', eq('0.5')], check=0.5)
K.calc('m', 'Reward scores: A 3.0, B 1.0. Chance people prefer A? Give 3 decimals.', '0.881', 'σ(2).', ['Difference: 2.', 'e<sup>&minus;2</sup> = 0.1353.', eq('1 / 1.1353 = 0.881')], check=0.881)
K.calc('e', 'At the start of DPO the model equals the reference, so the margin is 0. Loss? Give 3 decimals.', '0.693', '&minus;log σ(0).', ['Margin 0, σ(0) = 0.5.', '&minus;log 0.5 = log 2.', eq('0.693')], check=0.693)
K.calc('m', 'Chosen log ratio +2, rejected log ratio &minus;2, beta 0.5. What is beta times the margin?', '2', 'Margin first.', ['Margin = 2 &minus; (&minus;2) = 4.', '&times; 0.5.', eq('2')], check=2)
K.calc('h', 'Then what is the DPO loss? Give 3 decimals.', '0.127', '&minus;log σ(2).', ['σ(2) = 0.881.', '&minus;log 0.881.', eq('0.127')], check=0.127)
K.calc('h', 'GRPO: 4 answers get rewards 1, 0, 1, 0. Mean 0.5, standard deviation 0.5. Advantage of a correct answer?', '1', '(reward &minus; mean) / sd.', ['Correct reward: 1.', '1 &minus; 0.5 = 0.5.', eq('0.5 / 0.5 = 1')], check=1)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('prefer', 'e', 'Reward model preference',
         '<p>Write <code>prefer(a, b)</code> that returns the Bradley Terry chance that answer A is preferred, 1 / (1 + e<sup>&minus;(a &minus; b)</sup>), rounded to 3 decimals.</p>',
         '''
import math

def prefer(a, b):
    # your code here
    pass
''', [('prefer(2.0, 2.0)', 0.5), ('prefer(3.0, 1.0)', 0.881), ('prefer(-1.0, 1.0)', 0.119)],
         '''
import math

def prefer(a, b):
    return round(1 / (1 + math.exp(-(a - b))), 3)
''', 'Use math.exp on the negative difference.', '<p>The reward model is trained so this chance matches how often people chose A.</p>')
K.assign('advantages', 'm', 'Group advantages for GRPO',
         '<p>Write <code>advantages(rewards)</code>. Compute the mean and the population standard deviation. Return each (reward &minus; mean) / sd rounded to 2 decimals. If sd is 0, return a list of 0.0 values.</p>',
         '''
import statistics

def advantages(rewards):
    # your code here
    pass
''', [('advantages([1, 0, 1, 0])', [1.0, -1.0, 1.0, -1.0]), ('advantages([1, 1, 1])', [0.0, 0.0, 0.0]), ('advantages([1, 0, 0, 0])', [1.73, -0.58, -0.58, -0.58])],
         '''
import statistics

def advantages(rewards):
    m, sd = statistics.mean(rewards), statistics.pstdev(rewards)
    if sd == 0:
        return [0.0 for _ in rewards]
    return [round((r - m) / sd, 2) for r in rewards]
''', 'statistics.pstdev gives the population standard deviation.', '<p>When every answer gets the same reward, the group teaches nothing, so all advantages are zero.</p>')

K.must('Why', 'Comparisons are easier than perfect answers. InstructGPT 2022: the 1.3B tuned model was preferred over the 175B GPT-3.')
K.must('RLHF', 'SFT, reward model with Bradley Terry P = σ(rA &minus; rB), PPO with a KL penalty. Risks: reward hacking, sycophancy.')
K.must('DPO', 'Rafailov 2023: prompt, chosen, rejected. Loss &minus;log σ(β &times; margin of log ratios against a reference). No reward model, no RL loop.')
K.must('AI feedback', 'Constitutional AI and RLAIF (Anthropic 2022). Verifiable rewards and GRPO (DeepSeekMath 2024, DeepSeek-R1 2025) for maths and code.')
K.must('Practice', 'TRL DPOTrainer with DPOConfig(beta), prefs JSONL, LoRA via peft_config, honest preference data, before and after comparison.')

T = K.topic(
    slug='ga-align', topic='ga-align', step=(1, 'Teaching models new habits', 'ga-t1', 'When to fine tune, LoRA and QLoRA, and aligning models with human preferences.', 'Fine tuning and open models'),
    title='Aligning models: RLHF, DPO and beyond', short='RLHF and DPO', badge='1.3', minutes=55,
    lead='Why assistants learn from people choosing better answers, how RLHF uses a reward model and PPO, how DPO does it in one simple loss, and how AI feedback and verifiable rewards train reasoning models.',
    desc='alignment, preference tuning, RLHF, reward model, Bradley Terry, PPO, KL penalty, reward hacking, sycophancy, DPO, Direct Preference Optimization, beta, DPOTrainer, Constitutional AI, RLAIF, GRPO, verifiable rewards, DeepSeek-R1, InstructGPT',
    summary='How preference tuning shapes assistants: RLHF, DPO, AI feedback and verifiable rewards.',
    keywords=['RLHF', 'DPO', 'reward model', 'GRPO', 'alignment'],
    recap='<p>Models become good assistants by learning which answers people prefer, so the honesty and care in that preference data shape everything the model becomes.</p>',
    added='2026-12-02')
