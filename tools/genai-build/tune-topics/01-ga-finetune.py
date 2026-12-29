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
<h3>The pianist and the wedding band</h3>
<p>A pianist has studied for fifteen years. She knows harmony, can read any score, can play Bach and Gershwin. Now she joins a wedding band. On the first evening she plays beautifully and wrongly. Too long an introduction. The bride&rsquo;s grandfather does not know when he is supposed to begin to sing. After eight weddings she knows how things are done here: four bars, look at the singer, never slow down, and after the cake always a waltz.</p>
<p>In these eight weddings she did not learn to play the piano. She could do that. She learned a habit. This is fine tuning. The model has read half the internet and can do an enormous amount. With a few hundred examples of your own you show it how things are done at your place, until it does so by itself, without being told each time.</p>
{wwh('Fine tuning continues training a pretrained model on your own input and output examples.',
     'To make a behaviour steady: a format, a tone, a domain style, a narrow skill, or a small fast model that matches a big one on one task.',
     'You collect example conversations, split them into training and validation sets, train for a few epochs and keep the checkpoint that does best on validation.')}
{scene('a new cashier', '<p>A new cashier at a supermarket already knows how to count money and talk to people. In the first week the manager shows them the shop’s own way: the greeting, the bag offer, the receipt. That week of practice is fine tuning. The price list still sits in the computer, and nobody expects the cashier to memorise it. That is RAG.</p>')}
<h3>What it learns and what it does not</h3>
<p>Look at what changes. The tone. The form. A certain way of deciding, &ldquo;this kind of damage belongs in class C&rdquo;. Such things can be learned from examples, because they are the same in every example.</p>
<p>What it learns badly: single facts. If you show it 500 answers in which the price of a room is 90 euros, then it will perhaps say 90. Perhaps also 95. And next month, when it is 100, it goes on saying 90 with great confidence, and nobody can take it out again. Facts belong in a folder where one can look them up. You built this folder in the last section but one.</p>
{table(['Need', 'Best first tool', 'Why'], [
    ['The model should know today’s prices', 'RAG', 'Facts change, retrieval brings fresh ones'],
    ['Always answer in our JSON format', 'Structured output, then fine tuning', 'Format is a habit'],
    ['Our support tone in every reply', 'Prompt with examples, then fine tuning', 'Style is a habit'],
    ['A cheap model that labels tickets as well as a big one', 'Fine tune a small model', 'Narrow task, lower cost and delay'],
    ['Answers from our 500 page manual', 'RAG', 'Too much to memorise, needs citations']])}
<h3>The order</h3>
<p>First a good prompt with examples. This costs an afternoon. If knowledge is missing, add the folder. Only when both are in place and it still does not hold its form steadily, or when it is right but too expensive, do you fine tune.</p>
<p>The last point is the most frequent good reason today. A large model sorts your 200,000 letters a month perfectly, and it costs too much. A small one with training does this one thing just as well for a twentieth of the money.</p>
{run('choose')}
<h3>Four questions, four answers</h3>
<p>The program is a tiny decision aid. Does the prompt already work? Then leave it. New or changing facts? The folder. A fixed style and many good examples? Then train. A fixed style and no examples? Then first improve the prompt, and collect examples while doing so.</p>
<p>The last case is the most frequent one. People ask, &ldquo;Can we fine tune?&rdquo; and the honest counter-question is, &ldquo;Have you got 300 answers that you would sign?&rdquo; Mostly there is silence then.</p>
<h3>A calculation with 200,000 letters</h3>
<p>A large model sorts 200,000 letters a month. Each one has 800 tokens going in, 500 of them only the instruction with its examples, and 20 come out. At 4 dollars and 20 dollars per million this is 640 for reading and 80 for writing: 720 dollars a month.</p>
<p>A small model that has been trained no longer needs the long instruction. It has it in its fingers. 300 tokens in, 20 out, at 0.10 and 0.50: 6 dollars for reading and 2 for writing. Eight dollars.</p>
<p>So 712 are saved per month. If the training with all the preparation has cost two weeks of somebody&rsquo;s time, then it has paid for itself after half a year. With 5,000 letters a month it would be 18 dollars saved. Then leave it.</p>
''', kw=['fine tuning', 'when to fine tune', 'prompting versus RAG versus fine tuning', 'behaviour', 'format', 'style', 'small model'])

K.lesson('data', 'Data: the part that matters most', f'''
<h3>The apprentice who copies everything</h3>
<p>An old baker has an apprentice. He shows him how to shape a loaf, a hundred times. The apprentice watches closely. After three months his loaves look exactly like the baker&rsquo;s. And each time before he puts them in the oven, he wipes his nose with the back of his hand. The baker does this, too. He had never noticed it.</p>
<p>A model copies everything. The good, the bad, the typing mistakes, the &ldquo;Kind regards, Tom&rdquo; at the end of each letter. If in 40 of your 300 answers somebody was in a bad mood, then it has learned that one is in a bad mood in 13% of all cases.</p>
{api('train.jsonl', JSONL, {1: 'One conversation per line: system, user, assistant.', 2: 'The assistant text is exactly what the model should learn to write.'}, lang='json')}
<h3>What one example looks like</h3>
<p>One line per conversation. Three voices: the rule at the top, what the customer asks, and what the answer is supposed to be. The third is the most important. It is not &ldquo;roughly like this&rdquo;. It is letter for letter what you want to see in future.</p>
<p>Read ten of your examples aloud. If with one of them you think, &ldquo;Well, all right&rdquo;, throw it out.</p>
<h3>Few and good</h3>
<p>In 2023 a team did an experiment with the name LIMA. They took only about 1,000 examples, but each of them chosen by hand and carefully written. The result could compete with models that had been given 50 times as many. A thousand loaves by a master are worth more than 50,000 by just anybody.</p>
<p>For a narrow task often 200 to 500 are enough. This sounds like little. Then try to write 200 really good answers. After the twentieth you will know why data is the actual work.</p>
{run('data')}
<h3>The sieve</h3>
<p>Four examples go in. The second is a copy of the first: out. The third has an empty answer: out. Imagine if it had stayed in. The model would have learned that saying nothing is a possible answer to a cancellation.</p>
<p>Two are left, one for training and one for checking. In real life take about one in five aside. The model never gets to see these. They are your honest mirror.</p>
{steps('A good dataset', [
    'Real questions from real users, with names and numbers removed or replaced.',
    'Answers written or checked by experts, in exactly the target style.',
    'Variety: easy, hard, rare and tricky cases, plus polite refusals.',
    'No duplicates and no empty answers.',
    'A held out validation set, and a separate test set for the final check.'])}
<h3>The strange cases belong in it</h3>
<p>If you only take the pretty questions, it can only do the pretty ones. Put in the rude customer, the one with three questions at once, the one who writes in two languages mixed together, and the one who wants something that you do not do. For these you write a friendly no as well. A model that has never seen a no in its examples does not say no.</p>
{note('Personal data in a training set can come back out of the model later. Under India’s Digital Personal Data Protection Act and similar laws, you need a lawful reason and must minimise what you use.', 'warn')}
''', kw=['training data', 'JSONL', 'messages format', 'data quality', 'LIMA', 'validation set', 'deduplication', 'personal data'])

K.lesson('train', 'Training: epochs, learning rate and overfitting', f'''
<h3>Learning for the test or learning by heart</h3>
<p>Two pupils prepare for a maths test with the same 50 exercises. The first goes through them once and understands roughly how it works. The second goes through them twenty times. In the end he knows: exercise 14 is 36. The test comes. There are new exercises. The second writes 36 for one that looks similar to number 14.</p>
<p>It is the same with training. A little is too little. Too much is worse than too little, because then the model knows your examples by heart instead of having understood what they have in common. This is called overfitting.</p>
{viz('galoss')}
<h3>The two curves</h3>
<p>One pass through all the examples is called an epoch. After each one two numbers are measured. The mistakes on what it practises with, and the mistakes on the ones put aside.</p>
<p>In the animation both fall together at first. 1.31 and 1.49. 0.80 and 0.98. After the fourth: 0.33 and 0.58. Then something interesting happens. The first one goes on falling, 0.23, 0.18, 0.14. The second one rises, 0.66, 0.87, 1.21, 1.66. From here on it is learning by heart.</p>
<p>If you only looked at the first number, you would be thrilled. It gets better and better! This is precisely what the second is for.</p>
<p>Now take 200 examples instead of 1,000. The turning point comes earlier. With fewer exercises one knows them by heart sooner. And set the learning rate to &ldquo;too high&rdquo;. The curve jumps about. This is a pupil who throws everything overboard after each exercise and begins again.</p>
{run('stop')}
<h3>Stopping at the right moment</h3>
<p>1.90, 1.32, 1.05, 0.98: better each time, and each time a copy is saved. Then 1.01. No better. Perhaps it was bad luck, one more try. 1.07. That was two in a row. Stop. The copy from the fourth pass is taken.</p>
<p>This patience is a setting. One failure is still chance. Two are a direction. With three you would only be wasting money.</p>
{fxs(fx('Training tokens', 'examples &times; tokens per example &times; epochs', 'This drives the price of hosted fine tuning.', 'tokens'),
     fx('Full fine tuning memory', 'about 16 bytes &times; parameters', 'Weights, gradients and Adam optimizer states in mixed precision, before activations.', 'memory'))}
<h3>Working out what it costs</h3>
<p>300 examples with 400 tokens each, three passes: 360,000 tokens. With a hosted service at, let us say, 8 dollars per million it is less than three dollars. The money is not the problem. The 300 examples are.</p>
<p>On a computer of your own it is about memory. A model with 8 billion numbers needs about 16 bytes for each while learning. That is 128 gigabytes. It would not fit on any graphics card that you can buy in a shop. In the next chapter you will see the trick with which it fits on one all the same.</p>
{note('Fine tuning can make a model forget other skills, called catastrophic forgetting. Test the tuned model on general tasks too, not only your own.', 'exam')}
<h3>What one sees in reality</h3>
<p>In reality the curves are not so smooth. They jump. One epoch 0.71, the next 0.74, then 0.69. With 60 examples put aside three strange ones are enough for a jump. So do not stop at the first hiccup, and do not look at the third decimal place.</p>
<p>And look at real answers as well as at numbers. After each epoch have five of the ones put aside answered and read them. The number says 0.58. The answers tell you that it now ends every sentence with an exclamation mark. No loss in the world shows you that.</p>
''', kw=['epoch', 'learning rate', 'training loss', 'validation loss', 'overfitting', 'early stopping', 'checkpoint', 'catastrophic forgetting'])

K.lesson('how', 'Doing it: hosted APIs and open source tools', f'''
<h3>Having a suit made, or sewing it yourself</h3>
<p>You can go to a tailor. You bring the cloth, he does the rest, and at the end you have a suit. He has twelve cuts, and you choose one. Or you buy a sewing machine. You can do whatever you like, and the first pair of trousers has legs of different lengths.</p>
<p>With a hosted service you upload your file, choose a model and press start. With open tools you do everything yourself, on a graphics card.</p>
{versus('Hosted fine tuning', 'Open source fine tuning', [
    ['Setup', 'Upload a file, press start', 'GPU, libraries, scripts'],
    ['Models', 'Only those the provider offers', 'Any open weight model'],
    ['Data control', 'Data goes to the provider', 'Data stays with you'],
    ['Serving', 'Provider hosts it', 'You host it (see Tune 2.1 and Production 2.2)']])}
<h3>The tailor may close his shop</h3>
<p>There is a lesson from the year 2026 that belongs here. OpenAI was for years the best known tailor. In May 2026 it stopped letting new customers in, and on 15 December 2026 it closed this service. Models that had already been made can still be used, but only for as long as the model on which they are built exists.</p>
<p>Amazon Bedrock and Google&rsquo;s Vertex AI still offer something like this, and there are smaller services that train open models. But take the point with you. Your examples and your tests belong to you. The trained model may one day be gone. If you have the first two, you can do it again somewhere else in a day. So keep them in a safe place, and not only with the service to which you uploaded them.</p>
{setup('Fine tune a small open model', [
    ['GPU', 'Use a free Google Colab or Kaggle notebook with a GPU, or your own NVIDIA GPU.'],
    ['Install', '<code>pip install -U trl datasets transformers accelerate</code>.'],
    ['Data', 'Save train.jsonl and val.jsonl in the messages format shown above.'],
    ['Train', 'Run the script below. It saves a checkpoint each epoch and keeps the best one.'],
    ['Try it', 'Load the folder support-model with transformers and ask it a question it did not see in training.']])}
{api('sft.py', SFT, {4: 'Training and validation files in the chat messages format.', 8: 'Three passes over the data.', 9: 'A small learning rate for full fine tuning.', 11: 'Check validation loss after every epoch.', 13: 'Keep the best checkpoint, which is early stopping.', 17: 'A small open instruct model from the Hugging Face Hub.'})}
<h3>The script</h3>
<p>You do not need to understand each line. Look at five of them. Where the files are. How many passes, three. The learning rate, a very small number, since one does not want to rebuild the house, only move the furniture. That the ones put aside are to be measured after each pass. And that at the end the best one is kept and not the last one.</p>
<p>The model has half a billion numbers. By today&rsquo;s standards it is tiny. For learning this is just right. It runs for free on a borrowed graphics card in the browser, and after a quarter of an hour you have something that answers differently from before. The moment when you see your own tone coming back is worth it.</p>
{see('genai', 'ga-lora', 'Train less, save more', 'LoRA and QLoRA make open source fine tuning fit on one GPU.')}
<h3>The evening on which nothing works</h3>
<p>At the first attempt something will go wrong, for everybody. Three things are the most frequent. &ldquo;Out of memory&rdquo;: then make the batch smaller, or take a smaller model. The loss does not fall at all: then the learning rate is too low, or the format of your file is wrong and it is learning something quite different. The loss is 0.01 after one pass: then the answers are probably already in the question.</p>
<p>Begin with 20 examples and one minute of training. It will not be any good. But you will see whether everything runs through, from the file to the finished answer. Only then the 300. Whoever starts with the large run finds the typing mistake after three hours.</p>
''', kw=['hosted fine tuning', 'TRL', 'SFTTrainer', 'SFTConfig', 'Unsloth', 'Axolotl', 'Hugging Face', 'Colab', 'open weight model'])

K.lesson('distil', 'Distillation and judging the result', f'''
<h3>The professor and the evening school</h3>
<p>A professor knows everything about mushrooms. He is expensive, and he only has time on Tuesdays. In the village they need somebody who can say each evening, &ldquo;You can eat this one, and not that one&rdquo;, for twelve kinds. So the professor sits down for a week, looks at a thousand baskets and writes something on each. With these a young woman from the village learns. She cannot explain to anybody how mushrooms are related to each other. But with the twelve kinds she is as good as he is, and she is there every evening.</p>
<p>This is called distillation. A large model answers thousands of real questions. People look at a sample and throw out what is wrong. A small model learns from it.</p>
<h3>Two warnings</h3>
<p>First: are you allowed to? Many providers write in their terms that their answers may not be used in order to build a competing model. For a small sorter for your own use it is often fine. Read it beforehand, and not only when the lawyer rings.</p>
<p>Second: the pupil takes over the teacher&rsquo;s mistakes. If the professor was wrong about one kind, the whole village will be wrong. So look at the sample seriously. With 2,000 answers read at least 100.</p>
{steps('Judge a fine tune fairly', [
    'Keep a test set aside from the start.',
    'Score the base model with your best prompt on it.',
    'Score the tuned model on the same set, with the same scoring.',
    'Check a few general tasks for forgetting.',
    'Check that safety refusals still work.',
    'Ship only if it is clearly better for the cost.'])}
<h3>An honest comparison</h3>
<p>This is where the most cheating goes on, mostly without intention. Somebody compares the trained model with the untrained one without a prompt. Of course it is better. Compare it with the untrained one plus the best prompt that you can write. This is the real opponent.</p>
<p>Let us say: untrained with a good prompt 88 out of 100. Trained 91. Is this worth it? You now have a model that you have to look after, that has to be trained anew when something changes, and that you cannot simply exchange for a newer one next year. For three points: perhaps not. If it were 88 against 97, or if the trained one is small and costs a twentieth, then yes.</p>
<h3>Has it forgotten anything</h3>
<p>Whoever only practises waltzes for three months loses a bit of Bach. After training ask a few quite different things. Can it still do sums? Does it still say no when it should? Models that were trained on harmless things have lost some of their caution in tests, without anybody intending it. So a few such questions belong in every comparison.</p>
{lab('Tune a ticket labeller', 'Write 300 short support messages, each with one label: delivery, refund, product or other. Split 240, 30 and 30. Score a small instruct model with a prompt on the 30 test messages. Fine tune it with the TRL script for 3 epochs and score it again. Report both accuracies and the training time.')}
''', kw=['distillation', 'teacher model', 'student model', 'test set', 'evaluation', 'terms of use'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Fine tuning = more training on your examples. Use it for habits, not fresh facts.</p>',
    '<p>JSONL messages, train and validation split, epochs and learning rate, a TRL SFT run.</p>',
    '<p>Data quality checks, early stopping, forgetting tests, hosted versus open source, fair comparison with prompting.</p>',
    '<p>Distillation pipelines, continual retraining, licence and privacy reviews, evaluation at scale.</p>')}
{grow('Know when to fine tune.', 'Run a fine tune well.', 'Plan tuning programs for a company.')}
<h3>A second example: Radio Aurora and the weather lady</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Radio Aurora in Tromsø has read its weather in the same way for 30 years. &ldquo;Up on the ridge they are holding on to their hats. In the harbour a jumper is enough.&rdquo; The listeners love it. The woman who wrote it, Solveig, is retiring.</p>
<p>The station tries it with a large language model. &ldquo;Write the weather report in a cosy style.&rdquo; Out comes, &ldquo;Good morning, dear listeners! Grab a cup of cocoa!&rdquo; Letters arrive. They put five of Solveig&rsquo;s old reports in front of it. Better. The hats come back. But on every fourth day the cocoa is there again.</p>
<p>Somebody suggests training a small model. &ldquo;How many of her reports do you still have?&rdquo; asks the technician. 9,000, on floppy disks. They are delighted. Solveig is not. &ldquo;In the nineties I was in a bad mood for two winters,&rdquo; she says. She sits down with a red pencil and a pot of coffee. After three weeks there are 412 left. &ldquo;I would sign these.&rdquo;</p>
<p>They put 80 aside and lock them in a drawer. With the others they train for four rounds. After the second it sounds friendly. After the fourth it sounds like Solveig. Because it is going so well they let it run to the tenth. Now it writes on a sunny day in June, &ldquo;The ferry to Finnsnes is cancelled.&rdquo; This had been in a report from 2004, word for word. They go back to the fourth.</p>
<p>The temperatures it knows only roughly. On the first day it said minus four and it was plus two. &ldquo;But it had to learn this!&rdquo; says the editor. &ldquo;How is it supposed to know today&rsquo;s weather from 2004?&rdquo; asks Solveig. The numbers now come from the weather service every morning and are put in front of it. It only says them in her way.</p>
<p>At the end they do the test. The 80 from the drawer, and next to each one the version of the large model with the good prompt and that of the small one. Ten listeners are to say which one is Solveig. The small one gets 71 out of 80. The large one 44. And it runs on the old computer under the desk in the studio, which costs nothing.</p>
<p>One thing nobody had thought of. On a day with a storm warning it wrote, &ldquo;Up on the ridge the hats are flying nicely today.&rdquo; There had been no real storm warning among the 412. Solveig comes by again and writes twelve of them. &ldquo;With a storm one does not joke,&rdquo; she says. Since then it no longer does.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We train the model on our documents, and then it knows them.&rdquo; This is the most frequent wish and the most frequent disappointment. After that it sounds like your documents. It uses your words and your abbreviations. And it invents things in this tone. That is more dangerous than before, since it now sounds as if it knew. For knowing, let it look things up. For sounding, train it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down ten answers on cards that you give again and again, at work, to your children, in your club. Look at what all ten have in common. The tone? The length? The way in which you begin? These are the things that a model would learn.</p>
<p>Then underline everything that will be wrong in a year. These are the things that it had better not learn. If more is underlined than not, you need a folder and not any training.</p>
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
