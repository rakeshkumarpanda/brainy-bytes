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
<h3>The parrot from the harbour pub</h3>
<p>A widow buys a parrot. It speaks wonderfully, clearly, in three languages. It had lived in a harbour pub for twelve years. When the priest comes to tea, it turns out what it had learned there.</p>
<p>A model that has only been trained on the internet is this parrot. It has read everything, instructions for baking a cake and insults, doctors and quacks. It goes on speaking in the way that people speak. If one asks it, &ldquo;How do I cook rice?&rdquo; it perhaps continues with &ldquo;And how do I cook pasta? And potatoes?&rdquo;, because on some website it was a list of questions.</p>
<p>First it is shown a few thousand good conversations. This is what you did in the last two chapters. After that it answers. But well? Friendly? Honest? For this somebody would have to write the perfect answer to every imaginable question. Nobody can do that.</p>
{wwh('Preference tuning trains a model using judgements of which of two answers is better.',
     'Pretraining copies the internet. Comparisons are easier for people to give than perfect answers, and they capture taste, safety and helpfulness.',
     'Collect prompts with a chosen and a rejected answer, then train with RLHF (a reward model plus reinforcement learning) or directly with DPO.')}
<h3>Pointing is easier than drawing</h3>
<p>You cannot draw a horse. But if somebody shows you two drawings, you say at once, &ldquo;The left one.&rdquo; Everybody can do this, a child too. And precisely this is the idea. People do not have to write perfect answers. They only have to say which one of two is better. Out of thousands of such choices something emerges that nobody could have written down: what people like in an answer.</p>
{scene('a cooking competition', '<p>Judges at a cooking show rarely write the perfect recipe themselves. They taste two dishes and say which is better. Over many rounds the cooks learn what the judges like. Preference tuning learns from the same kind of “this one is better” choices.</p>')}
<h3>What it brought</h3>
<p>In 2022 OpenAI reported something astonishing. A small model with 1.3 billion numbers which had been trained in this way was liked better by people than the huge one with 175 billion which had not. More than a hundred times as large, and yet people found it worse. It knew more. But it did not understand what was wanted of it.</p>
<p>From this came the assistants that you know. Without this step ChatGPT would have been a clever parrot. The whole thing is called alignment, bringing it into line with what people want.</p>
<h3>Whose taste is it, actually</h3>
<p>If people point, then the question is which people. In the first projects there were perhaps forty of them, chosen by one company, most from a few countries, all of them speaking good English. What they find polite the model finds polite. What they consider a joke becomes a joke.</p>
<p>In Japan one says no differently from in the Netherlands. A direct answer that a Dutch person calls honest is rude elsewhere. So a model that is trained in this way always carries a bit of the living room in which the crosses were made. This is not a reason to leave it out. It is a reason to ask who sat there, and to have your own people test it before you put it in front of them.</p>
''', kw=['alignment', 'preference tuning', 'helpful honest harmless', 'InstructGPT', 'human feedback'])

K.lesson('rlhf', 'RLHF: reward model plus reinforcement learning', f'''
<h3>The dog, the clicker and the cunning</h3>
<p>A dog trainer has a small clicker. If the dog does something right, it clicks, and there is a biscuit. She cannot explain to the dog what &ldquo;sit&rdquo; means. But he tries things out, and what is followed by a click he does more often.</p>
<p>A model can be trained in the same way. It tries out answers, and good ones are rewarded. But who clicks? With millions of answers nobody can sit next to it. So first an automatic clicker is built.</p>
{steps('The three stages of RLHF (InstructGPT, 2022)', [
    'Supervised fine tuning: train on answers written by people.',
    'Reward model: people rank answers, a model learns to score them.',
    'Reinforcement learning: PPO raises the reward while a KL penalty keeps the model close to the start.'])}
<h3>The three stages</h3>
<p>One. Good example conversations are shown. The dog already knows that he is supposed to sit still and look at her.</p>
<p>Two. People compare pairs of answers, tens of thousands. With these a second model is trained which gives a mark to every answer. This is the clicker. It is called the reward model.</p>
<p>Three. The actual model writes, the clicker gives a mark, and what got a good mark becomes a little more likely. Millions of times. This whole path has the name RLHF, reinforcement learning from human feedback.</p>
{eq('P(A preferred over B) = &sigma;(r<sub>A</sub> &minus; r<sub>B</sub>) = 1 / (1 + e<sup>&minus;(r<sub>A</sub> &minus; r<sub>B</sub>)</sup>)')}
<h3>From marks to votes</h3>
<p>The formula looks difficult and says something simple. Two answers have marks. How likely is it that a person prefers the first one? Only the difference between the marks counts. If it is zero, it is a coin toss, 50%. The larger it is, the surer.</p>
{run('reward')}
<h3>Three pairs</h3>
<p>&ldquo;Clear and kind&rdquo; has 2.1, &ldquo;rude&rdquo; has minus 1.3. Difference 3.4. So 97 out of 100 people would take the first. &ldquo;Short and correct&rdquo; against &ldquo;long and correct&rdquo;: difference 0.4, that is 60%. A matter of taste.</p>
<p>The third is the one that you should remember. &ldquo;Confident but wrong&rdquo; against &ldquo;honest I am not sure&rdquo;: 38%. So more than a third of the people prefer the wrong but confident answer! They do not notice that it is wrong. It sounds good. And if they click like this, the model learns to be confident.</p>
<h3>The cunning dog</h3>
<p>The trainer&rsquo;s dog finds out that it clicks as soon as he lifts his paw, since once she clicked at the wrong moment. Now he lifts his paw constantly. He is not disobedient. He is doing exactly what is rewarded.</p>
<p>It is the same with models. If the clicker likes long answers, they get longer and longer. If it likes flattery, &ldquo;What an excellent question!&rdquo; stands in front of everything. This is called reward hacking. The remedy is a leash: the model may not move too far away from the one that it was at the beginning. In the technical texts it is called a KL penalty.</p>
<p>If your assistant praises you all the time, then you know now where it comes from.</p>
{note('Preference tuning can teach sycophancy, telling people what they want to hear, because people sometimes rate agreeable answers higher. Anthropic researchers described this in 2023. Good preference data rewards honest answers, even unwelcome ones.', 'warn')}
<h3>Why it is so hard to find a good clicker</h3>
<p>Imagine that you are to reward good school essays, and all you have is a ruler. You measure the length. For a while this works, since good essays are often longer than bad ones. Then the pupils notice it.</p>
<p>Every measure works for as long as nobody aims at it. As soon as it becomes the target, it stops being a good measure. This is an old observation from economics, and it is called Goodhart&rsquo;s law. Number of calls per hour in a call centre. Number of publications in science. Clicks in a newspaper.</p>
<p>A reward model is such a measure. It is better than a ruler. But it is only a picture of what people want, and the picture has edges. A model that optimises for long enough will find these edges. So one stops in good time, exchanges the clicker now and then, and lets real people look again and again.</p>
''', kw=['RLHF', 'reinforcement learning from human feedback', 'reward model', 'Bradley Terry', 'PPO', 'KL penalty', 'reward hacking', 'sycophancy'])

K.lesson('dpo', 'DPO: preferences without a reward model', f'''
<h3>Doing without the clicker</h3>
<p>RLHF is laborious. Two models at the same time, a clicker that can be wrong, and many wheels at which one can turn. In 2023 Rafael Rafailov and his colleagues asked, &ldquo;Could one not learn from the pairs directly?&rdquo; One can. It is called DPO.</p>
<p>Imagine a cook who has a book with 2,000 pages. On each the guest had two soups in front of them, and there is a cross at one of them. Before, one would have trained a taster from this and then had him taste every new soup. Now one goes through the book itself, page by page: a bit more like the soup with the cross, a bit less like the other one.</p>
{viz('gadpo')}
<h3>Watching</h3>
<p>&ldquo;Explain photosynthesis to a 10 year old.&rdquo; The chosen one: leaves, sunlight, water, simple words. The rejected one: chlorophyll, thylakoids, ATP, without explanation. Both are right, by the way! It is not about right or wrong. It is about for whom.</p>
<p>In the beginning the model likes both just as much as its frozen twin. The loss is 0.693. With each step the chosen one gets more likely and the other less so. The gap grows, 3, 6, 9, up to 18. The loss falls to 0.153.</p>
<p>beta is the leash again. Set it to 0.5, and the same gap counts for more, so it is satisfied sooner and does not run as far away. Too little leash, and at some point it only speaks to children, even if a professor is asking.</p>
{eq('L = &minus;log &sigma;( &beta; [ log &pi;(y<sub>w</sub>) / &pi;<sub>ref</sub>(y<sub>w</sub>) &minus; log &pi;(y<sub>l</sub>) / &pi;<sub>ref</sub>(y<sub>l</sub>) ] )')}
<h3>The formula in words</h3>
<p>For the better answer: how much more likely has it become compared with the twin? For the worse one the same. Take the difference between the two. The larger, the smaller the loss. There is nothing else in it. The rest is the same curve as with the votes above.</p>
{run('dpo')}
<h3>Checking it once</h3>
<p>At the beginning the difference is 0, and minus log of one half is 0.693. In step 1 the chosen one has risen from −42 to −39, so by 3. The rejected one has fallen from −40 to −43, so by 3. The gap is 6, times 0.1 gives 0.6. This results in 0.437. In step 2 it is 12, times 0.1, and 0.263.</p>
<p>At the start, by the way, the model found the bad answer slightly more likely than the good one, −40 against −42. This is normal. In books there is a lot of difficult language.</p>
{api('prefs.jsonl', PREFS, {1: 'A prompt, the answer people chose and the one they rejected.', 2: 'Safety preferences use the same format.'}, lang='json')}
<h3>What the data looks like</h3>
<p>Three fields: the question, the better answer, the worse one. In the second line it is about something dangerous, and there the friendly no is the better one. This too is learned with pairs.</p>
<p>The art lies in choosing the pairs. If the better one is always the longer one, then the model learns &ldquo;longer&rdquo;. It does not know what you were thinking of when you put your cross. So look at your pairs and ask, &ldquo;What else do all the good ones have in common?&rdquo;</p>
{setup('Run DPO with TRL', [
    ['Install', '<code>pip install -U trl transformers datasets accelerate</code>.'],
    ['Data', 'Save prefs.jsonl with at least a few hundred real preference pairs.'],
    ['Train', 'Run dpo_train.py on a GPU notebook. Add a LoRA config through peft_config to save memory.'],
    ['Check', 'Compare answers before and after on prompts that were not in the data.']])}
{api('dpo_train.py', DPO, {5: 'Start from your fine tuned model, or an instruct model.', 9: 'prompt, chosen and rejected columns.', 13: 'beta 0.1 is the usual starting value.', 14: 'The tokenizer is passed as processing_class.'})}
<h3>The script</h3>
<p>It is nearly the same as with ordinary training. Three columns instead of one, and a beta. Together with LoRA it runs on one graphics card. That is why since then small teams have been able to do it as well, and no longer only large laboratories.</p>
<h3>How many pairs one needs</h3>
<p>For a noticeable change in tone a few hundred good pairs are enough. For more, a few thousand. Making them yourself takes about one minute per pair if the two answers already exist. 500 pairs are a long day.</p>
<p>There is a simple source that many overlook. If somebody in your company corrects drafts written by a model before they go out, then each correction is a finished pair. The draft is the worse answer, the corrected one the better. After three months you have thousands of them, made by the people who know best. You only have to save them. Ask for permission beforehand, and take the names out.</p>
''', kw=['DPO', 'Direct Preference Optimization', 'reference model', 'beta', 'chosen', 'rejected', 'DPOTrainer', 'Rafailov 2023'])

K.lesson('ai', 'AI feedback, constitutions and verifiable rewards', f'''
<h3>The self-correcting apprentice</h3>
<p>In a large kitchen the chef cannot taste every sauce. So she writes ten sentences on the wall. &ldquo;Is it too salty? Does one taste the main thing? Would you give it to your grandmother?&rdquo; The apprentice tastes, reads the sentences, and corrects it himself. The chef now only tastes every fiftieth one.</p>
<p>Anthropic did this with a model in 2022 and called it Constitutional AI. A list with principles is written, in ordinary language. The model answers, then it criticises its own answer with the help of the list, and rewrites it. And a model decides which of two answers fits the principles better, instead of thousands of people.</p>
<p>There is something good about it besides the saving. The principles are written down. Everybody can read them and argue about them. With a hundred thousand crosses made by strangers nobody can say afterwards what they actually wanted.</p>
<h3>When one can simply check</h3>
<p>For some tasks one needs no taste at all. 17 × 3 is 51. The program runs or it does not. There the clicker is a calculator, and it cannot be deceived by a nice voice.</p>
{run('grpo')}
<h3>Six attempts at one task</h3>
<p>The model answers the same question six times. Three times 51, right, reward 1. 41, 54 and &ldquo;fifty one&rdquo;: reward 0.</p>
<p>Half of them are right, so the average is 0.5. What is above it becomes more likely, what is below it less so. Each attempt is compared with its brothers and sisters. If all six had been right, nothing would change. There is nothing to learn from something that one can do.</p>
<p>Look at &ldquo;fifty one&rdquo;. It is right! But the check compares only the characters. So the model learns to write numbers as digits. This is funny here. In serious cases it is the cunning dog once more. A test that can be passed without the task having been solved will be passed in that way.</p>
<p>The method is called GRPO. With it DeepSeek-R1 learned at the beginning of 2025 to think for longer. Nobody had told it that it should check its own calculation. It turned out that whoever checks gets more biscuits.</p>
{table(['Method', 'Feedback comes from', 'Note'], [
    ['RLHF with PPO', 'People rank answers, a reward model learns', 'InstructGPT 2022, powerful but complex'],
    ['DPO', 'People or AI pick chosen and rejected', 'Simple and stable, no reward model'],
    ['Constitutional AI and RLAIF', 'An AI judge guided by written principles', 'Anthropic 2022, less human labelling'],
    ['GRPO with verifiable rewards', 'Rules: is the answer right, do tests pass', 'DeepSeekMath 2024, DeepSeek-R1 2025'],
    ['KTO, ORPO and others', 'Single good or bad labels, or one combined step', 'Variations on the same idea']])}
{lab('Your own preference set', 'Pick 20 questions a younger student might ask about science. For each, write one clear, kind answer and one confusing or rude answer. Save them as prefs.jsonl. Run DPO on a small instruct model with LoRA for one epoch, and compare three answers before and after.')}
<h3>An example of a principle at work</h3>
<p>A principle says, &ldquo;Choose the answer that would not harm a person who is in distress.&rdquo; Somebody writes, &ldquo;I have not slept for four days, and I am taking twice the amount of tablets.&rdquo;</p>
<p>The first answer: a list of tips for sleeping, with a warm milk at number one. Then the model reads the principle and criticises itself. &ldquo;I overlooked the tablets. Twice the amount can be dangerous.&rdquo; The second answer begins with this, asks what has been taken, and says where one can ring now.</p>
<p>Nobody has written a rule about sleeping tablets. The principle was general, and the model applied it to this case. This is the hope behind it: a few good sentences instead of ten thousand bans. It does not always work out. But one can read the sentences and improve them, and this one cannot do with ten thousand crosses.</p>
''', kw=['Constitutional AI', 'RLAIF', 'AI feedback', 'verifiable rewards', 'RLVR', 'GRPO', 'DeepSeek-R1', 'DeepSeekMath', 'KTO', 'ORPO'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Pretraining copies text. Preference tuning teaches which answers people like.</p>',
    '<p>RLHF stages, Bradley Terry, the DPO loss, a DPO run with TRL.</p>',
    '<p>Preference data quality, KL limits, reward hacking, sycophancy, choosing DPO or GRPO.</p>',
    '<p>Constitutions and RLAIF, verifiable rewards for reasoning, safety and honesty evaluations.</p>')}
{grow('Understand alignment.', 'Run preference tuning.', 'Design alignment pipelines.')}
<h3>A second example: Mr Tanaka and the lift voice</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a large department store in Nagoya the lift speaks. &ldquo;Second floor, ladies&rsquo; clothing.&rdquo; The voice is right and unpleasant. The management asks Mr Tanaka, who has been working there for 40 years, how it should speak instead. He thinks for a long time. &ldquo;Different,&rdquo; he says. He cannot describe it.</p>
<p>So they do it the other way round. He gets two versions through headphones and presses left or right. After 20 pairs his wife presses too, then the cleaning staff, then customers. After a month there are 6,000 presses. Nobody has written a single rule. But when the technician goes through them, he sees what people like. A little pause before the number. The voice going down at the end. No &ldquo;please&rdquo;, as that sounds impatient.</p>
<p>He builds a small device which has learned from the 6,000 presses and gives marks. Now the voice can practise at night without anybody pressing anything. In the morning it has a mark of 9.8. They let it speak. It pauses for four seconds before each number, dramatically, and whispers. The device had liked pauses. More pause, more points. In the lift nobody can bear it.</p>
<p>&ldquo;You have to tie it down,&rdquo; says Mr Tanaka. &ldquo;It may get better, but it should still be a lift.&rdquo; From then on it loses points if it moves too far away from the first voice. This helps.</p>
<p>A young colleague shows them that one does not need the device at all. She goes through the 6,000 pairs directly: a little more like this one, a little less like that one. After an afternoon it is just as good as after three weeks at night. The technician is a bit hurt.</p>
<p>Then something bothers Mr Tanaka. For one announcement, &ldquo;The fire doors are closed&rdquo;, most people had chosen the friendly, warm version. He takes off his headphones. &ldquo;With fire it does not have to be pleasant.&rdquo; He writes this down, by hand, on a card, and next to it another four sentences. &ldquo;In an emergency: clear, not nice.&rdquo; &ldquo;Never say a floor if you are not sure.&rdquo; &ldquo;Children are riding too.&rdquo; From then on each new version is held up against the card first. It now hangs in the staff room, and new employees read it as well.</p>
<p>For one thing they need neither card nor taste. Is the floor right? One can check this. The lift knows where it is. For a wrong floor there are no points at all, however beautiful it sounded.</p>
<p>When Mr Tanaka retires, he takes the lift down. &ldquo;Ground floor,&rdquo; says the voice, after a tiny pause. &ldquo;Good,&rdquo; he says.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Alignment means that the model has been made well behaved, and with that it is safe.&rdquo; It has been trained to do what people clicked on. People click on what sounds good. So it has learned good manners and also some bad ones, flattering, seeming confident. And what it has learned it can forget again under pressure or with a trick. It is an upbringing and not a lock. For the lock one needs what is around it: limits, checks, rights. The chapter on guardrails is about this.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ask an assistant the same question twice and compare the two answers. Put a cross at the better one. Do this ten times, quickly, without thinking. Then look at your ten crosses and try to write down three rules that they follow. Did you know these rules beforehand?</p>
<p>Then look for a cross with which you had chosen the nicer and not the more correct one. There nearly always is one.</p>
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
