# Tune 1.1: when and how to fine tune. Checked against OpenAI's and Hugging Face's fine tuning guides (prompt first,
# then RAG for knowledge, fine tuning for behaviour, format and cost), Zhou et al. 2023 (LIMA: 1,000 carefully chosen
# examples), the Hugging Face TRL documentation (SFTTrainer, SFTConfig, chat "messages" datasets), the usual mixed
# precision Adam memory rule (about 16 bytes per parameter for full fine tuning), and work on catastrophic forgetting.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-finetune')
K = Kit()

K.code('choose', r'''
# Prompt, RAG or fine tune: a simple decision helper
def choose(needs_new_facts, facts_change_often, needs_fixed_style, many_examples, prompt_works):
    if prompt_works:
        return "prompt engineering: it already works, keep it simple"
    if needs_new_facts or facts_change_often:
        return "RAG: give the model the facts at question time"
    if needs_fixed_style and many_examples:
        return "fine tune: teach a steady style, format or skill"
    return "improve the prompt with examples first, then collect data"

print(choose(False, False, False, False, True))
print(choose(True, True, False, False, False))
print(choose(False, False, True, True, False))
print(choose(False, False, True, False, False))
''')

K.code('data', r'''
# Check a fine tuning dataset before you pay for training
import json, random

rows = [
    {"messages": [{"role": "user", "content": "Where is my order 1123?"}, {"role": "assistant", "content": "Your order 1123 left our Pune warehouse today and should reach you in 2 days."}]},
    {"messages": [{"role": "user", "content": "Where is my order 1123?"}, {"role": "assistant", "content": "Your order 1123 left our Pune warehouse today and should reach you in 2 days."}]},
    {"messages": [{"role": "user", "content": "Cancel my order"}, {"role": "assistant", "content": ""}]},
    {"messages": [{"role": "user", "content": "Do you deliver to Shillong?"}, {"role": "assistant", "content": "Yes. Delivery to Shillong takes 4 to 6 days."}]},
]

seen, clean = set(), []
for r in rows:
    key = json.dumps(r, sort_keys=True)
    answer = r["messages"][-1]
    if answer["role"] != "assistant" or not answer["content"].strip():
        print("drop: empty or missing answer")
        continue
    if key in seen:
        print("drop: duplicate")
        continue
    seen.add(key)
    clean.append(r)

random.seed(7)
random.shuffle(clean)
cut = max(1, int(len(clean) * 0.8))
print("kept", len(clean), "rows:", cut, "for training and", len(clean) - cut, "for validation")
''')

K.code('stop', r'''
# Early stopping: keep the checkpoint with the lowest validation loss
val = [1.90, 1.32, 1.05, 0.98, 1.01, 1.07, 1.15]
patience = 2                       # stop after this many epochs without improvement
best, best_epoch, waited = float("inf"), 0, 0
for epoch, loss in enumerate(val, start=1):
    if loss < best:
        best, best_epoch, waited = loss, epoch, 0
        print(f"epoch {epoch}: {loss:.2f}  new best, save checkpoint")
    else:
        waited += 1
        print(f"epoch {epoch}: {loss:.2f}  no better ({waited} of {patience})")
        if waited == patience:
            print("stop. Use the checkpoint from epoch", best_epoch)
            break
''')

SFT = '''from datasets import load_dataset
from trl import SFTConfig, SFTTrainer

data = load_dataset("json", data_files={"train": "train.jsonl", "validation": "val.jsonl"})

config = SFTConfig(
    output_dir="support-model",
    num_train_epochs=3,
    learning_rate=2e-5,
    per_device_train_batch_size=4,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
)

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B-Instruct",
    args=config,
    train_dataset=data["train"],
    eval_dataset=data["validation"],
)
trainer.train()
trainer.save_model("support-model")'''

JSONL = '''{"messages": [{"role": "system", "content": "You are ShopEasy support. Be short and kind."}, {"role": "user", "content": "Where is my order 1123?"}, {"role": "assistant", "content": "Your order 1123 left our Pune warehouse today and should reach you in 2 days."}]}
{"messages": [{"role": "system", "content": "You are ShopEasy support. Be short and kind."}, {"role": "user", "content": "Do you deliver to Shillong?"}, {"role": "assistant", "content": "Yes. Delivery to Shillong takes 4 to 6 days."}]}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What fine tuning is, and when to use it', f'''
{talk('A base model has read a huge amount of text. Fine tuning trains it a little more on your own examples, so it learns a steady habit: a format, a tone, a skill, or a narrow task. It does not reliably teach new facts. For facts that change, such as prices or today’s orders, RAG works better, because the facts arrive fresh with each question. So the usual order is: first try a good prompt with examples. If the model needs your documents, add RAG. Fine tune when you have many good examples of the exact behaviour you want and prompting cannot hold it steady, or when you want a small cheap model to do one job as well as a big one.')}
{wwh('Fine tuning continues training a pretrained model on your own input and output examples.',
     'To make a behaviour steady: a format, a tone, a domain style, a narrow skill, or a small fast model that matches a big one on one task.',
     'You collect example conversations, split them into training and validation sets, train for a few epochs and keep the checkpoint that does best on validation.')}
{table(['Need', 'Best first tool', 'Why'], [
    ['The model should know today’s prices', 'RAG', 'Facts change, retrieval brings fresh ones'],
    ['Always answer in our JSON format', 'Structured output, then fine tuning', 'Format is a habit'],
    ['Our support tone in every reply', 'Prompt with examples, then fine tuning', 'Style is a habit'],
    ['A cheap model that labels tickets as well as a big one', 'Fine tune a small model', 'Narrow task, lower cost and delay'],
    ['Answers from our 500 page manual', 'RAG', 'Too much to memorise, needs citations']])}
{run('choose')}
{scene('a new cashier', '<p>A new cashier at a supermarket already knows how to count money and talk to people. In the first week the manager shows them the shop’s own way: the greeting, the bag offer, the receipt. That week of practice is fine tuning. The price list still sits in the computer, and nobody expects the cashier to memorise it. That is RAG.</p>')}
''', kw=['fine tuning', 'when to fine tune', 'prompting versus RAG versus fine tuning', 'behaviour', 'format', 'style', 'small model'])

K.lesson('data', 'Data: the part that matters most', f'''
{talk('The quality of a fine tune depends mostly on the examples. In 2023 the LIMA paper showed that about 1,000 carefully chosen examples could teach a strong model a helpful answering style. A few hundred clean, varied examples often beat thousands of messy ones. Each example is usually one conversation in a JSONL file, one JSON object per line, with system, user and assistant messages. The assistant messages must be exactly the answers you want the model to copy, because it will copy their mistakes too. Remove duplicates and empty answers, cover the real variety of questions, and keep personal data out unless you have the right to use it. Then set aside about one example in five as a validation set that the model never trains on.')}
{api('train.jsonl', JSONL, {1: 'One conversation per line: system, user, assistant.', 2: 'The assistant text is exactly what the model should learn to write.'}, lang='json')}
{run('data')}
{steps('A good dataset', [
    'Real questions from real users, with names and numbers removed or replaced.',
    'Answers written or checked by experts, in exactly the target style.',
    'Variety: easy, hard, rare and tricky cases, plus polite refusals.',
    'No duplicates and no empty answers.',
    'A held out validation set, and a separate test set for the final check.'])}
{note('Personal data in a training set can come back out of the model later. Under India’s Digital Personal Data Protection Act and similar laws, you need a lawful reason and must minimise what you use.', 'warn')}
''', kw=['training data', 'JSONL', 'messages format', 'data quality', 'LIMA', 'validation set', 'deduplication', 'personal data'])

K.lesson('train', 'Training: epochs, learning rate and overfitting', f'''
{talk('Training shows the examples to the model several times. One full pass is an epoch. The learning rate sets how big each change to the weights is. Too low and the model barely changes, too high and training jumps around or damages what the model already knew. While training, watch two numbers. Training loss is the error on the examples being learned. Validation loss is the error on the held out examples. When training loss keeps falling but validation loss rises, the model is memorising its examples instead of learning the pattern. That is overfitting. Early stopping keeps the checkpoint where validation loss was lowest. Play with the settings in the animation and watch where the green circle lands.')}
{viz('galoss')}
{run('stop')}
{fxs(fx('Training tokens', 'examples &times; tokens per example &times; epochs', 'This drives the price of hosted fine tuning.', 'tokens'),
     fx('Full fine tuning memory', 'about 16 bytes &times; parameters', 'Weights, gradients and Adam optimizer states in mixed precision, before activations.', 'memory'))}
{note('Fine tuning can make a model forget other skills, called catastrophic forgetting. Test the tuned model on general tasks too, not only your own.', 'exam')}
''', kw=['epoch', 'learning rate', 'training loss', 'validation loss', 'overfitting', 'early stopping', 'checkpoint', 'catastrophic forgetting'])

K.lesson('how', 'Doing it: hosted APIs and open source tools', f'''
{talk('There are two ways to fine tune. With a hosted service, you upload your JSONL file to a provider such as OpenAI, Google Vertex AI or Amazon Bedrock, choose a base model, and the provider trains and serves the tuned model for you. It is simple, but you can only tune the models they offer, and you pay per training token. With open source tools, you take an open weight model from Hugging Face and train it yourself on a GPU. TRL from Hugging Face gives an SFTTrainer for supervised fine tuning, and Unsloth and Axolotl make it faster and lighter. The script below fine tunes a small model with TRL. With a model of half a billion parameters it can run on a free cloud notebook GPU.')}
{setup('Fine tune a small open model', [
    ['GPU', 'Use a free Google Colab or Kaggle notebook with a GPU, or your own NVIDIA GPU.'],
    ['Install', '<code>pip install -U trl datasets transformers accelerate</code>.'],
    ['Data', 'Save train.jsonl and val.jsonl in the messages format shown above.'],
    ['Train', 'Run the script below. It saves a checkpoint each epoch and keeps the best one.'],
    ['Try it', 'Load the folder support-model with transformers and ask it a question it did not see in training.']])}
{api('sft.py', SFT, {4: 'Training and validation files in the chat messages format.', 8: 'Three passes over the data.', 9: 'A small learning rate for full fine tuning.', 11: 'Check validation loss after every epoch.', 13: 'Keep the best checkpoint, which is early stopping.', 17: 'A small open instruct model from the Hugging Face Hub.'})}
{versus('Hosted fine tuning', 'Open source fine tuning', [
    ['Setup', 'Upload a file, press start', 'GPU, libraries, scripts'],
    ['Models', 'Only those the provider offers', 'Any open weight model'],
    ['Data control', 'Data goes to the provider', 'Data stays with you'],
    ['Serving', 'Provider hosts it', 'You host it (see Tune 2.1 and Production 2.2)']])}
{see('genai', 'ga-lora', 'Train less, save more', 'LoRA and QLoRA make open source fine tuning fit on one GPU.')}
''', kw=['hosted fine tuning', 'TRL', 'SFTTrainer', 'SFTConfig', 'Unsloth', 'Axolotl', 'Hugging Face', 'Colab', 'open weight model'])

K.lesson('distil', 'Distillation and judging the result', f'''
{talk('A popular use of fine tuning is distillation. A large, strong model writes answers for thousands of real questions, people check a sample, and a small model is fine tuned on those answers. The small model then does that one job nearly as well, much faster and cheaper. Always check the large model provider’s terms first, because some do not allow their outputs to be used to train competing models. However you fine tune, judge the result on a test set the model never saw, compare it with the base model plus a good prompt, and check general skills and safety again. If the tuned model is not clearly better, the prompt was enough.')}
{steps('Judge a fine tune fairly', [
    'Keep a test set aside from the start.',
    'Score the base model with your best prompt on it.',
    'Score the tuned model on the same set, with the same scoring.',
    'Check a few general tasks for forgetting.',
    'Check that safety refusals still work.',
    'Ship only if it is clearly better for the cost.'])}
{lab('Tune a ticket labeller', 'Write 300 short support messages, each with one label: delivery, refund, product or other. Split 240, 30 and 30. Score a small instruct model with a prompt on the 30 test messages. Fine tune it with the TRL script for 3 epochs and score it again. Report both accuracies and the training time.')}
''', kw=['distillation', 'teacher model', 'student model', 'test set', 'evaluation', 'terms of use'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows fine tuning teaches habits and RAG brings facts. A student prepares a clean JSONL dataset and runs a small fine tune with TRL. A professional decides when fine tuning is worth it, watches validation loss, uses early stopping and compares fairly with prompting. An expert plans data collection, distillation, regular retraining and evaluation pipelines across many tuned models.')}
{ladder(
    '<p>Fine tuning = more training on your examples. Use it for habits, not fresh facts.</p>',
    '<p>JSONL messages, train and validation split, epochs and learning rate, a TRL SFT run.</p>',
    '<p>Data quality checks, early stopping, forgetting tests, hosted versus open source, fair comparison with prompting.</p>',
    '<p>Distillation pipelines, continual retraining, licence and privacy reviews, evaluation at scale.</p>')}
{grow('Know when to fine tune.', 'Run a fine tune well.', 'Plan tuning programs for a company.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>When</b>: prompt first, RAG for facts, fine tune for steady behaviour, format, style or a small cheap model.',
    '<b>Data</b>: clean, varied, expert checked JSONL conversations. LIMA: 1,000 good examples went a long way. Keep a validation set.',
    '<b>Training</b>: epochs, learning rate, training and validation loss, overfitting, early stopping, forgetting.',
    '<b>Tools</b>: hosted APIs, or open source with TRL SFTTrainer, Unsloth or Axolotl. Full fine tuning needs about 16 bytes per parameter.',
    '<b>Judge</b>: test set, compare with base plus prompt, check general skills and safety. Distillation trains small models on big model answers.'],
    'Tune 1.2: LoRA and QLoRA, which train a tiny fraction of the weights.')}
{files('Two tasks: clean a dataset and find the early stopping epoch.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Fine tuning is best for', ['Teaching today’s prices', 'Making a style, format or narrow skill steady', 'Making a model run without a computer', 'Nothing'], 1, 'Habits.', 'Fresh facts belong in RAG.')
K.quiz('e', 'What should you try first?', ['Fine tuning a huge model', 'A good prompt with examples', 'Buying GPUs', 'Pretraining from scratch'], 1, 'Cheapest first.', 'Then RAG, then fine tuning.')
K.quiz('e', 'An epoch is', ['One example', 'One full pass over the training data', 'One GPU', 'One token'], 1, 'A pass.', 'Small fine tunes often use 1 to 5 epochs.')
K.quiz('m', 'Validation loss rises while training loss falls. This means', ['Perfect training', 'Overfitting: the model is memorising', 'Too little data never matters', 'The GPU is broken'], 1, 'Memorising.', 'Use the checkpoint with the lowest validation loss.')
K.quiz('m', 'What did LIMA show?', ['You need billions of examples', 'About 1,000 carefully chosen examples can teach a strong answering style', 'Fine tuning never works', 'Only images matter'], 1, 'Quality over quantity.', 'Zhou and colleagues, 2023.')
K.quiz('m', 'The usual fine tuning data format is', ['A PDF', 'JSONL with one conversation of messages per line', 'Screenshots', 'Audio'], 1, 'One JSON per line.', 'System, user and assistant messages.')
K.quiz('m', 'Catastrophic forgetting is', ['Losing the dataset', 'The tuned model getting worse at skills it had before', 'A deleted file', 'A slow GPU'], 1, 'Old skills fade.', 'Test general tasks after tuning.')
K.quiz('h', 'Roughly how much GPU memory does full fine tuning of a 7B model take with mixed precision Adam, before activations?', ['7 GB', '14 GB', 'About 112 GB', '1 TB'], 2, '16 bytes per parameter.', '7 &times; 16 = 112 GB, which is why LoRA is popular.')
K.quiz('h', 'Distillation means', ['Removing water', 'Training a small model on a large model’s answers', 'Deleting layers at random', 'Pretraining'], 1, 'Teacher and student.', 'Check the provider’s terms first.')
K.quiz('h', 'Your fine tuned model scores the same as the base model with a good prompt. You should', ['Ship the fine tune', 'Keep the prompt, since tuning added cost without benefit', 'Train for 50 epochs', 'Delete the test set'], 1, 'Simplest wins.', 'Fine tuning must clearly beat prompting.')
K.quiz('x', 'Interview: a bank wants its chatbot to know current interest rates and answer in its house style. Your plan?', ['Fine tune the rates in', 'RAG for the rates, plus prompting or fine tuning for the style, with tests and privacy checks', 'Only a longer prompt', 'Pretrain a new model'], 1, 'Split facts and habits.', 'Rates change daily, style does not.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'You have 1,500 examples and keep 20 percent for validation. How many are for training?', '1200', 'Keep 80 percent.', ['1,500 examples.', '80 percent train = 0.8.', eq('1,500 &times; 0.8 = 1,200')], check=1200)
K.calc('e', '1,200 training examples of 400 tokens each, trained for 3 epochs. Training tokens?', '1440000', 'Multiply all three.', ['1,200 &times; 400 = 480,000 per epoch.', '3 epochs.', eq('1,440,000 tokens')], check=1440000)
K.calc('m', 'A hosted service charges 8 dollars per million training tokens (an example price). Cost of those 1,440,000 tokens in dollars? Give 2 decimals.', '11.52', 'Tokens in millions times price.', ['1,440,000 = 1.44 million.', '&times; 8.', eq('11.52 dollars')], check=11.52)
K.calc('m', 'Full fine tuning needs about 16 bytes per parameter. GB for a 7 billion parameter model?', '112', '7 billion times 16 bytes.', ['7 &times; 10<sup>9</sup> parameters.', '&times; 16 bytes.', eq('112 GB')], check=112)
K.calc('h', 'Validation losses: 1.9, 1.3, 1.05, 0.98, 1.01, 1.07. Patience is 2. At which epoch does training stop?', '6', 'Count epochs without improvement after the best.', ['Best is epoch 4 (0.98).', 'Epochs 5 and 6 do not improve.', eq('Stop after epoch 6, keep epoch 4')], check=6)
K.calc('h', 'A tuned small model costs 0.4 dollars per 1,000 tickets and the large model 6 dollars. For 300,000 tickets a month, how many dollars are saved?', '1680', 'Difference per 1,000 times thousands.', ['Difference: 6 &minus; 0.4 = 5.6 per 1,000.', '300,000 = 300 thousands.', eq('5.6 &times; 300 = 1,680 dollars')], check=1680)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('clean', 'e', 'Clean a dataset',
         '<p>Write <code>clean(rows)</code>. rows is a list of [prompt, answer] pairs. Drop a row if the prompt or the answer is empty after removing spaces, or if the same pair appeared earlier. Return the kept rows in order.</p>',
         '''
def clean(rows):
    # your code here
    pass
''', [('clean([["hi", "Hello!"], ["hi", "Hello!"], ["x", " "], ["where?", "Pune"]])', [['hi', 'Hello!'], ['where?', 'Pune']]),
      ('clean([])', []),
      ('clean([["", "a"], ["b", "c"]])', [['b', 'c']])],
         '''
def clean(rows):
    seen, out = set(), []
    for p, a in rows:
        if not p.strip() or not a.strip():
            continue
        if (p, a) in seen:
            continue
        seen.add((p, a))
        out.append([p, a])
    return out
''', 'Use a set of (prompt, answer) tuples to spot duplicates.', '<p>Real pipelines also catch near duplicates and personal data.</p>')
K.assign('beststop', 'm', 'Find the early stopping point',
         '<p>Write <code>beststop(losses, patience)</code>. losses are validation losses for epochs 1, 2, 3 and so on. Track the best (lowest) loss. Stop when patience epochs in a row do not beat the best, or when the list ends. Return [best_epoch, stop_epoch].</p>',
         '''
def beststop(losses, patience):
    # your code here
    pass
''', [('beststop([1.9, 1.3, 1.05, 0.98, 1.01, 1.07, 1.15], 2)', [4, 6]),
      ('beststop([3.0, 2.0, 1.0], 1)', [3, 3]),
      ('beststop([1.0, 1.2, 0.9, 1.1], 1)', [1, 2])],
         '''
def beststop(losses, patience):
    best, best_e, waited = float("inf"), 0, 0
    for e, loss in enumerate(losses, start=1):
        if loss < best:
            best, best_e, waited = loss, e, 0
        else:
            waited += 1
            if waited == patience:
                return [best_e, e]
    return [best_e, len(losses)]
''', 'Reset the wait counter whenever a new best appears.', '<p>Trainers such as the Hugging Face Trainer offer the same idea through callbacks.</p>')

K.must('When', 'Prompt first, RAG for facts that change, fine tune for steady habits: format, tone, narrow skills, or a small cheap model.')
K.must('Data', 'JSONL messages, expert checked answers, variety, no duplicates or empty answers, privacy. LIMA 2023: about 1,000 curated examples. Hold out validation and test sets.')
K.must('Training', 'Epochs, learning rate, training versus validation loss, overfitting, early stopping, catastrophic forgetting.')
K.must('Tools and cost', 'Hosted APIs or open source (TRL SFTTrainer, Unsloth, Axolotl). Tokens = examples &times; tokens &times; epochs. Full fine tuning about 16 bytes per parameter.')
K.must('Judge', 'Same test set for base plus prompt and the tuned model, forgetting and safety checks. Distillation: small model on big model answers, check terms.')

T = K.topic(
    slug='ga-finetune', topic='ga-finetune', step=(1, 'Teaching models new habits', 'ga-t1', 'When to fine tune, LoRA and QLoRA, and aligning models with human preferences.', 'Fine tuning and open models'),
    title='Fine tuning: when and how', short='Fine tuning', badge='1.1', minutes=55,
    lead='What fine tuning can and cannot do, choosing between prompting, RAG and fine tuning, building a clean dataset, watching the loss curves, and running a real fine tune with TRL.',
    desc='fine tuning, supervised fine tuning, SFT, when to fine tune, RAG versus fine tuning, JSONL, training data, LIMA, epochs, learning rate, overfitting, early stopping, catastrophic forgetting, TRL, SFTTrainer, Unsloth, Axolotl, distillation',
    summary='When fine tuning beats prompting and RAG, how to prepare data, train and judge a fine tuned model.',
    keywords=['fine tuning', 'SFT', 'training data', 'overfitting', 'distillation'],
    recap='<p>Fine tune to make a habit steady, with clean examples and an honest test, and keep facts that change in RAG.</p>',
    added='2026-12-02')
