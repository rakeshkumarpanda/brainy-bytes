# Tune 1.2: LoRA, QLoRA and other parameter efficient methods. Checked against Hu et al. 2021 (LoRA: on GPT-3 175B,
# 10,000 times fewer trainable parameters and 3 times less GPU memory, no extra inference delay once merged, B starts
# at zero), Dettmers et al. 2023 (QLoRA: 4 bit NormalFloat, double quantization, paged optimizers, a 65B model fine
# tuned on one 48 GB GPU, Guanaco at 99.3% of ChatGPT on the Vicuna benchmark), Houlsby et al. 2019 (adapters),
# Li and Liang 2021 (prefix tuning), Lester et al. 2021 (prompt tuning), Liu et al. 2024 (DoRA), and the Hugging Face
# PEFT, Transformers (BitsAndBytesConfig) and TRL documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-lora')
K = Kit()

K.code('lowrank', r'''
# LoRA in numbers: W stays frozen, the change is B @ A with a small rank r
import numpy as np

rng = np.random.default_rng(0)
d, r = 8, 2
W = rng.normal(size=(d, d))             # frozen pretrained weights
A = rng.normal(size=(r, d)) * 0.1       # small random start
B = np.zeros((d, r))                    # zero start, so B @ A adds nothing at first
x = rng.normal(size=d)

print("change at start:", np.abs(B @ A @ x).max())
B[:, 0] = 0.5                           # pretend training has updated B
y = W @ x + B @ A @ x                   # the adapted layer
print("trained numbers:", A.size + B.size, "instead of", W.size)
print("rank of the change:", np.linalg.matrix_rank(B @ A))
W_merged = W + B @ A                    # merge for serving: no extra cost at run time
print("merged gives same output:", np.allclose(W_merged @ x, y))
''')

K.code('count', r'''
# Count trainable parameters for full fine tuning and for LoRA
def lora_params(d, r, layers, matrices_per_layer):
    return layers * matrices_per_layer * 2 * d * r

d, layers = 4096, 32                      # about the size of an 8B model
full_attention = layers * 4 * d * d       # q, k, v and o matrices only
for r in [4, 8, 16, 64]:
    p = lora_params(d, r, layers, 2)      # adapt q and v, as in the LoRA paper
    print(f"rank {r:2d}: {p:>11,} trainable  ({p / full_attention * 100:.2f}% of the attention weights)")
''')

K.code('memory', r'''
# Why QLoRA fits on one GPU: rough memory for an 8 billion parameter model
P = 8e9
full_ft = P * 16 / 1e9                    # weights, gradients and Adam states in mixed precision
lora_16 = P * 2 / 1e9                     # frozen 16 bit weights, the adapter is tiny
qlora_4 = P * 0.5 / 1e9                   # frozen 4 bit weights
for name, gb in [("full fine tuning", full_ft), ("LoRA on 16 bit base", lora_16), ("QLoRA on 4 bit base", qlora_4)]:
    print(f"{name:20s} about {gb:5.0f} GB plus activations and the adapter")
''')

PEFT = '''import torch
from transformers import AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model

quant = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
)
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct", quantization_config=quant)

lora = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    task_type="CAUSAL_LM",
)
model = get_peft_model(model, lora)
model.print_trainable_parameters()'''

TRAIN = '''from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

data = load_dataset("json", data_files="train.jsonl", split="train")
lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-1.5B-Instruct",
    args=SFTConfig(output_dir="support-lora", num_train_epochs=2, learning_rate=2e-4),
    train_dataset=data,
    peft_config=lora,
)
trainer.train()
trainer.save_model("support-lora")'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why not change every weight', f'''
<h3>New spectacles instead of new eyes</h3>
<p>If you no longer see well, nobody operates on your whole head. You get two small pieces of glass. Your eyes stay as they are. The glass bends the light a little, just enough, and suddenly you can read the bus timetable. For reading you have another pair. For the sun a third. Three pairs of spectacles, one head.</p>
<p>Full fine tuning is the large operation. All eight billion numbers of the model are changed. For this you need an enormous amount of memory, and at the end there is a second complete model on your disk, 16 gigabytes. For ten tasks there are ten.</p>
<p>The clever idea is: leave the model as it is. Do not touch a single number. Put something small beside it that corrects the result a little, and only train this small thing. It is called PEFT, parameter efficient fine tuning. The best known pair of spectacles is called LoRA.</p>
{wwh('Parameter efficient fine tuning trains a small number of new parameters while the pretrained weights stay frozen.',
     'Full fine tuning needs huge GPU memory and stores a full copy per task. PEFT is cheaper, faster and easy to swap.',
     'Add small trainable pieces such as LoRA matrices or adapters, train only them, and save them as a small file next to the base model.')}
{run('memory')}
<h3>Three numbers that say everything</h3>
<p>A model with eight billion numbers. Changing everything: about 128 gigabytes. With LoRA on the ordinary model: about 16. With LoRA on a compressed model: about 4.</p>
<p>Where do the 128 come from? While learning one needs not only the numbers themselves. For each number one also has to remember in which direction it should move, how strongly it has moved recently, and how much this fluctuates. Altogether about 16 bytes for each. If a number is not to move, all this is dropped. This is the actual saving. It is not that the model gets smaller but that one no longer has to keep a diary for each of the eight billion.</p>
<p>4 gigabytes fit on the graphics card of an ordinary gaming laptop. From &ldquo;only for companies&rdquo; it became &ldquo;on a Sunday in the kitchen&rdquo;. Few ideas have changed so much for so many people.</p>
{scene('sticky notes in a textbook', '<p>A student does not rewrite the whole textbook to add what the teacher said in class. They add a few sticky notes on the right pages. The book stays the same, the notes are small, and a friend can use the same book with different notes. LoRA adapters are those notes.</p>')}
<h3>What this changed for ordinary people</h3>
<p>Before 2021 fine tuning a large model was something for companies with a hall full of computers. A teacher in Bhopal who wanted a model that explains physics in the way of her school could forget it. Today she can do it with a free notebook in the browser, on a Sunday, with 300 examples that she has written herself.</p>
<p>And the result fits on a USB stick. She can give it to a colleague, who has the same basic model. On the internet there are now tens of thousands of such small files. One makes a model write in old Tamil. Another draws in the style of children&rsquo;s books. Each is a few megabytes, and all of them sit on the same few basic models.</p>
''', kw=['PEFT', 'parameter efficient fine tuning', 'frozen weights', 'full fine tuning memory', 'adapters'])

K.lesson('lora', 'LoRA: low rank adaptation', f'''
<h3>Describing a change in two lines</h3>
<p>Somebody retouches a photograph with 12 million dots. You could write down for each dot how it has changed. 12 million entries. Or you say, &ldquo;Everything a bit warmer, and darker towards the edges.&rdquo; Two sentences. The change to a large thing is often much simpler than the thing itself.</p>
<p>This is precisely what Hu and his colleagues suspected about models in 2021. The knowledge in a layer is complicated. But what training changes in it is simple. It has only a few directions.</p>
{viz('galora')}
<h3>The large matrix and the two thin ones</h3>
<p>A layer has a table with 4,096 rows and 4,096 columns. That is 16.8 million numbers. This table is called W, and it is locked.</p>
<p>Beside it one puts two thin strips. A has 8 rows and 4,096 columns. B has 4,096 rows and 8 columns. Each has 32,768 numbers. If one multiplies them, a table comes out that is just as large as W. So one can add it.</p>
<p>Together the strips have 65,536 numbers. That is 0.39% of the 16.8 million. Only these are trained.</p>
<p>The 8 is called the rank. It says how many directions the change may have. With 1 it is one sentence, &ldquo;everything warmer&rdquo;. With 8 there are eight sentences. With 64 it is already a short essay. Turn the wheel in the animation and watch how little even 64 is next to W.</p>
{eq('h = W x + (&alpha; / r) &middot; B A x')}
<h3>Reading the formula</h3>
<p>h is what comes out. W x is what would have come out before. B A x is the correction. And in front of it is a volume control, alpha divided by r. With alpha 16 and rank 8 it is 2, so the correction counts double.</p>
{run('lowrank')}
<h3>Checking it with small numbers</h3>
<p>Eight rows, eight columns, rank 2. The change at the start: 0.0. That is not a coincidence. B is filled with nothing but zeros in the beginning. So the correction is zero, and the model answers precisely as before. One begins with plain glass and then grinds it carefully.</p>
<p>32 numbers are trained instead of 64. With such a tiny table it is only half. With 4,096 it is one two hundred and fiftieth. The saving gets larger, the larger the table is.</p>
<p>&ldquo;Rank of the change: 1.&rdquo; In the program only one of the two columns of B was filled, so only one of the two possible sentences was used.</p>
<p>And the last line is the nicest. &ldquo;Merged gives same output: True&rdquo;. If you are finished, you can add the correction into W once. Then the strips are gone, the model is just as fast as before, and it still has learned.</p>
{run('count')}
<h3>How large the file is</h3>
<p>With rank 8, two tables in each of 32 layers: 4.2 million numbers. In the usual form it is 8.4 megabytes. As large as two songs. The model has 16 gigabytes. You can send your work by e-mail.</p>
{table(['Setting', 'Typical values', 'What it does'], [
    ['r (rank)', '4 to 64, often 8 or 16', 'Size of the change. Larger learns more, costs more'],
    ['lora_alpha', 'Often equal to r or twice r', 'Scales the change by alpha over r'],
    ['target_modules', 'q, k, v, o projections, or all linear layers', 'Which weight matrices get adapters'],
    ['lora_dropout', '0 to 0.1', 'Regularisation against overfitting'],
    ['learning rate', 'About 1e-4 to 2e-4', 'Usually higher than for full fine tuning']])}
<h3>Which settings</h3>
<p>Begin with rank 16, alpha 32, all the linear layers, a learning rate of 0.0002. This works for nearly everything. Only if it does not learn enough, try 32. If it learns by heart, take less, or more examples. Do not spend a week on these wheels. A day with better examples nearly always brings more.</p>
<h3>An example with three columns</h3>
<p>If you like numbers, here is the smallest one there is. W has 2 rows and 2 columns: 1, 0 in the first row and 0, 1 in the second. So it changes nothing. If (3, 5) goes in, then (3, 5) comes out.</p>
<p>Now A is one row, (1, 1), and B is one column, (0.5, 0). A adds up what goes in: 3 + 5 = 8. B turns this into a correction: 8 × 0.5 = 4 in the first place, and 0 in the second. So altogether (3 + 4, 5) = (7, 5).</p>
<p>The A asks a question: &ldquo;How much is there in total?&rdquo; The B says what is done with the answer: &ldquo;Raise the first one by half of it.&rdquo; This is what each of the 8 or 16 pairs does. A question to what is coming in, and a small consequence from it. Training finds out which questions are worth asking.</p>
''', kw=['LoRA', 'low rank adaptation', 'rank r', 'lora_alpha', 'target modules', 'B A', 'merge', 'Hu 2021'])

K.lesson('qlora', 'QLoRA: LoRA on a 4 bit model', f'''
<h3>The well folded map</h3>
<p>You want to go hiking and have a map as large as a table. You will not change anything on it. So you photograph it, a bit coarser, and put the small picture into your pocket. The paths can still be seen. What you find out on the way you write into a little notebook, neatly, in proper handwriting.</p>
<p>LoRA has the notebook. But the large map still lies in the memory in full resolution, 16 gigabytes. Tim Dettmers and his colleagues asked in 2023: if we are not changing it anyway, then why in full resolution? They stored each number with only 4 bits instead of 16. The 16 gigabytes turned into 4. The notebook stays exact.</p>
{api('qlora_setup.py', PEFT, {5: 'Load the frozen base model in 4 bits.', 7: 'NormalFloat 4, the QLoRA number format.', 8: 'Double quantization saves a little more memory.', 9: 'Computation happens in bfloat16.', 13: 'The LoRA settings.', 17: 'Adapters on all four attention projections.', 21: 'Prints something like 0.5 percent of parameters are trainable.'})}
<h3>Going through the settings</h3>
<p>Load in 4 bits: the small photograph. &ldquo;nf4&rdquo; is a clever way of rounding. With 4 bits there are only 16 different values. One can spread these evenly, like the lines on a ruler. But the numbers in a model are not spread evenly. Most lie close to zero. So one puts more of the 16 lines there, where most of the numbers are. It is like with a tailor&rsquo;s tape for children&rsquo;s clothes: fine lines in the lower part and coarse ones above.</p>
<p>&ldquo;Double quant&rdquo; also rounds the numbers that one needs for the rounding. It brings a little more.</p>
<p>&ldquo;bfloat16&rdquo;: the calculating itself is done exactly.</p>
<p>Then the LoRA settings that you know. And at the end it is printed how many numbers are trained: something like half a percent.</p>
<h3>What became possible</h3>
<p>With this they trained a model with 65 billion numbers on one single graphics card with 48 gigabytes. Before that one needed a whole cabinet full. For a model with 8 billion a free notebook on the internet is enough.</p>
<p>Is it worse for that? In their tests hardly measurably. The rounded map has small errors, but while training, the notebook learns to correct these as well. A bit slower it is. With each step the numbers have to be unfolded once.</p>
{note('Quantizing the base model loses a little accuracy. For most fine tunes the loss is small, but always compare on your test set.', 'tip')}
<h3>How much is lost through rounding</h3>
<p>Take the number 0.3372. With 16 bits it is 0.3372. With 4 bits perhaps 0.35. If one does this once, it does not matter. With eight billion numbers the errors partly cancel out, one is too large, the next one too small.</p>
<p>It is like with a newspaper photograph. Look at it through a magnifying glass, and you see nothing but dots, black or not black. From arm&rsquo;s length it is a face.</p>
<p>But there is a limit. With 2 bits there are four values. Then the face becomes a mask. This is why 4 has become the usual thing. Below that it quickly gets worse, above that one gains little.</p>
''', kw=['QLoRA', 'NF4', 'NormalFloat', 'double quantization', 'paged optimizers', 'bitsandbytes', 'BitsAndBytesConfig', 'Guanaco', 'Dettmers 2023'])

K.lesson('run', 'Train, save, merge and serve adapters', f'''
<h3>The stamp and the letter</h3>
<p>A local authority has 40,000 sheets of paper, all alike. Each office has a stamp of its own. Nobody has 40,000 sheets printed for each office. They take a sheet and stamp it. The stamp fits in a trouser pocket.</p>
<p>Your adapter is the stamp. The basic model is the paper.</p>
{setup('LoRA fine tune on a free GPU', [
    ['GPU', 'A Colab or Kaggle notebook with a T4 GPU (16 GB) is enough for a 1.5B model, and for 7B to 8B models with QLoRA.'],
    ['Install', '<code>pip install -U trl peft transformers datasets bitsandbytes accelerate</code>.'],
    ['Data', 'train.jsonl in the messages format from Tune 1.1.'],
    ['Train', 'Run the script below. It saves only the adapter in support-lora.'],
    ['Merge (optional)', 'Load base plus adapter with PEFT, call <code>merge_and_unload()</code> and save the merged model.']])}
{api('lora_train.py', TRAIN, {5: 'The training conversations.', 6: 'all-linear puts adapters on every linear layer.', 10: 'LoRA likes a higher learning rate than full fine tuning.', 12: 'Passing peft_config turns on LoRA.', 15: 'Saves just the small adapter.'})}
<h3>The script</h3>
<p>It is nearly the same as in the last chapter. There are two differences. The learning rate is higher, 0.0002, since the small strips begin from zero and have to come from further away. And one gives it a peft_config. This single line turns the large operation into spectacles.</p>
<p>At the end a folder is saved, a few megabytes in it. If you look inside and are startled, &ldquo;Where is my model?&rdquo;, then this is right. The model is where it was before. In the folder there is only what you have changed.</p>
{versus('Keep the adapter separate', 'Merge it into the model', [
    ['File size', 'Small adapter next to a shared base', 'A full model per task'],
    ['Many tasks', 'Swap adapters on one base', 'One model per task'],
    ['Speed', 'A tiny extra step unless the server fuses it', 'Same as the base model'],
    ['Best for', 'Many customers or tasks', 'One final model to ship']])}
<h3>Keeping it apart or adding it in</h3>
<p>If you have one single task, add it in. You get an ordinary model that every program can load.</p>
<p>If you have many, keep them apart. A company has 60 customers, and each wants its own tone. With 60 complete models one would need 60 large graphics cards. With one model and 60 stamps a single one is enough. A server such as vLLM keeps the model in memory and takes the right stamp for each request. The customers notice nothing of it. Each of them believes that they have a model of their own.</p>
<h3>A mistake that costs an evening</h3>
<p>The stamp fits only the paper for which it was made. If you have trained on version 2.5 of a model and put the stamp on version 3, then either there is an error, or, and this is worse, there is none and rubbish comes out. So write into the name what it belongs to. And keep the basic model. If it disappears from the internet one day, your stamp is worth nothing.</p>
<h3>Checking whether it has really worked</h3>
<p>Three small tests before you tell anybody about it. First: ask the basic model and then the one with the adapter the same question. If both answer exactly the same, then the adapter was not loaded. This happens more often than one would think, and without any error message.</p>
<p>Second: ask something that has nothing to do with your examples. &ldquo;What is the capital of Peru?&rdquo; If the answer comes in the style of your customer letters, then it has learned too much.</p>
<p>Third: add it in, and ask the first question again. The answers should be the same as with the adapter apart, up to tiny differences. If not, then something has gone wrong while merging, mostly because one half was compressed and the other was not.</p>
''', kw=['SFTTrainer peft_config', 'adapter file', 'merge_and_unload', 'multi LoRA serving', 'vLLM LoRA'])

K.lesson('others', 'Other efficient methods', f'''
<h3>More than one way of altering a pair of trousers</h3>
<p>You can take trousers in, put in a strip of cloth, change the belt, or simply turn up the legs. It depends on what does not fit. With models too there are several small interventions.</p>
{table(['Method', 'What is trained', 'Note'], [
    ['Full fine tuning', 'Every weight', 'Most memory, a full copy per task'],
    ['Adapters', 'Small new layers in each block', 'Adds a little delay at run time'],
    ['Prefix tuning', 'Virtual tokens at every layer', 'Very few parameters'],
    ['Prompt tuning', 'Virtual tokens at the input', 'Works best on large models'],
    ['LoRA', 'Low rank B and A beside chosen matrices', 'No delay after merging, the usual choice'],
    ['QLoRA', 'LoRA on a 4 bit frozen base', 'Fits big models on one GPU'],
    ['DoRA', 'Direction with LoRA, size separately', 'Often a little better than LoRA']])}
<h3>What the rows mean</h3>
<p>Adapters: from 2019, the oldest idea. Small new layers are built in, between the old ones. It works, but at each answer one has to go through an additional door.</p>
<p>Prefix tuning: one learns a kind of secret instruction. Not in words but as numbers that no word corresponds to, placed in front in every layer. Prompt tuning is the same, only right at the very front. It is charming. A few thousand numbers are enough. But it only works well with very large models.</p>
<p>DoRA: from 2024. It takes a table apart into &ldquo;in which direction&rdquo; and &ldquo;how strongly&rdquo; and trains both separately. Often slightly better than LoRA and slightly slower.</p>
<h3>What you should take</h3>
<p>LoRA, or QLoRA if the memory is not enough. Not because the others are bad. But because all the tools know it, because for every error message somebody has already written the answer, and because the differences are small. If somebody shows you a table in which a new method is 0.4 points better, then ask how much better 100 more examples would have been.</p>
{lab('Rank sweep', 'Fine tune the same small model with QLoRA at ranks 4, 16 and 64 on your ticket dataset from Tune 1.1. Record trainable parameters, adapter file size, training time and test accuracy. Plot accuracy against rank and say which rank you would choose and why.')}
<h3>What all of them have in common</h3>
<p>If you look at the table once more, you see the same idea in each row. The large thing is left in peace. Something small is learned. And the small thing can be taken off again.</p>
<p>The last point is underestimated. If an adapter turns out to be bad, because somebody has overlooked something in the examples, then you pull it out. The model is as before. With full fine tuning you would have to find the old version again. If you have ever tried to get the salt out of a soup, then you know what it is worth when something can be undone.</p>
''', kw=['adapters', 'prefix tuning', 'prompt tuning', 'DoRA', 'PEFT methods'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Freeze the model, train a small add on. Small files, less memory.</p>',
    '<p>LoRA with PEFT and TRL, QLoRA with 4 bit loading on a free GPU.</p>',
    '<p>Choosing r, alpha and target modules, merging versus separate adapters, multi LoRA serving.</p>',
    '<p>DoRA and other variants, quantization error, adapter libraries per customer, cost planning.</p>')}
{grow('Know what LoRA does.', 'Run LoRA and QLoRA.', 'Run adapter fleets in production.')}
<h3>A second example: the organ of Saint Willibrord</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the church of Saint Willibrord there is an organ from 1782 with 2,300 pipes. A specialist would like to rebuild it so that one can play modern music on it. Each pipe would be altered. Two years, 800,000 euros. The parish council turns pale. &ldquo;And if we want Bach again?&rdquo; &ldquo;Then you would have to build it back.&rdquo;</p>
<p>The organist, Hanneke, has another idea. She does not touch a single pipe. Next to the keyboard she builds a small wooden box with a few rods. If one plugs it in, then with certain keys a second pipe sounds along, very softly. That is all. If one pulls it out, the organ is again from 1782.</p>
<p>On the first day the box is connected, but all the rods are set to zero. &ldquo;I do not hear anything,&rdquo; says the priest. &ldquo;Precisely,&rdquo; says Hanneke. &ldquo;It should begin as it was.&rdquo; Then she turns, a tiny bit each day. After three weeks the gospel choir sings to it, and somebody cries.</p>
<p>How many rods does she need? With two everything sounds a bit warmer, and that is it. With eight it is what she wanted. With sixty the box becomes as large as a wardrobe, and she notices that she has only copied her favourite piece with it. Any other sounds strange. She goes back to eight.</p>
<p>Next year the parish wants something for children&rsquo;s services, with bells. She builds a second box. A third for funerals. Each fits into a rucksack. The specialist comes by and looks at them. &ldquo;In your case I would have rebuilt three organs,&rdquo; he says. He is a fair man.</p>
<p>To practise at home she does not need the real pipes. She has had the organ recorded, in rather poor quality, so that it fits on her old computer. She connects the box to this. To her it sounds tinny. But what she sets there with the rods is right in the church too, nearly to a hair.</p>
<p>Once a colleague from the next town borrows a box. He plugs it into his own organ. It shrieks. &ldquo;Mine is from 1911,&rdquo; he says. &ldquo;I thought a box is a box.&rdquo; She has now burned the year into the wood on each one.</p>
<p>At her farewell they ask whether one should not fix the box for the gospel choir in permanently, since it is used every Sunday. She thinks about it. &ldquo;One can do that. Then nobody has to plug it in any more. But make a photograph of the pipes first.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;LoRA is a cheap substitute, and real fine tuning is better.&rdquo; In many comparisons one can hardly tell the two apart, as long as it is a matter of a style, a form or a narrow task. Sometimes LoRA is even better, since it cannot forget so much. The large operation is worth it if a model has to learn something fundamentally new, a new language for instance, with millions of examples. Whoever has 500 examples and a tone does not need it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a photograph on your telephone and use a filter. The photograph has 12 million dots. How many controls did the filter have? Three? Five? This is the rank. Try to imitate the same with only one control. What is missing?</p>
<p>Then calculate: a table with 1,024 rows and columns, rank 4. How many numbers do the two strips have, and what percentage is it of the table? You should get 8,192 and 0.78%.</p>
{recap([
    '<b>PEFT</b>: freeze the base, train a few new parameters. Much less memory, small files, swappable.',
    '<b>LoRA</b>: h = W x + (alpha / r) B A x. B starts at zero. GPT-3: 10,000 times fewer trained parameters, 3 times less memory. Merge for no extra delay.',
    '<b>QLoRA</b>: 4 bit NF4 base, double quantization, paged optimizers. 65B on one 48 GB GPU. Guanaco 99.3% of ChatGPT on Vicuna.',
    '<b>In practice</b>: TRL with peft_config, adapters of tens of MB, merge_and_unload, multi LoRA serving.',
    '<b>Others</b>: adapters, prefix and prompt tuning, DoRA. LoRA and QLoRA are the usual start.'],
    'Tune 1.3: aligning models with human preferences through RLHF and DPO.')}
{files('Two tasks: count LoRA parameters and estimate memory.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does LoRA keep frozen?', ['Nothing', 'The original pretrained weights', 'Only the tokenizer', 'The GPU'], 1, 'Frozen base.', 'Only the small B and A are trained.')
K.quiz('e', 'What is saved after LoRA training?', ['A new full model always', 'A small adapter file', 'Nothing', 'A video'], 1, 'Small file.', 'It can be merged later if wanted.')
K.quiz('e', 'QLoRA stores the frozen base model in', ['64 bits', '4 bits', '1 bit', 'Text'], 1, 'Four bits.', 'NF4 format.')
K.quiz('m', 'Why does B start at zero?', ['To save disk', 'So B A adds nothing at first and training starts from the original model', 'It is random', 'No reason'], 1, 'Safe start.', 'A is small and random, B is zero.')
K.quiz('m', 'W is 4,096 by 4,096 and r is 8. How many numbers are in A and B together?', ['65,536', '16,777,216', '32,768', '8'], 0, '2 &times; d &times; r.', '2 &times; 4,096 &times; 8 = 65,536.')
K.quiz('m', 'After merging B A into W, inference is', ['Twice as slow', 'As fast as the base model', 'Impossible', 'Text only'], 1, 'No extra delay.', 'W + B A is just another matrix.')
K.quiz('m', 'What does lora_alpha do?', ['Picks the GPU', 'Scales the LoRA change by alpha over r', 'Sets epochs', 'Deletes layers'], 1, 'Scaling.', 'Often set to r or 2r.')
K.quiz('h', 'QLoRA fine tuned a 65B model on', ['A phone', 'One 48 GB GPU', '1,000 GPUs', 'A CPU only'], 1, 'One GPU.', 'Dettmers and colleagues, 2023.')
K.quiz('h', 'On GPT-3 175B, LoRA reduced trainable parameters by about', ['2 times', '10,000 times', '10 times', 'Not at all'], 1, 'Huge saving.', 'And GPU memory by about 3 times.')
K.quiz('h', 'Which method learns virtual tokens only at the input?', ['Prompt tuning', 'LoRA', 'Full fine tuning', 'QLoRA'], 0, 'Virtual tokens.', 'Prefix tuning adds them at every layer.')
K.quiz('x', 'Interview: 40 business customers each want their own tuned tone on one 8B model. Design?', ['40 full fine tunes', 'One shared base with 40 LoRA adapters served by a multi LoRA server, each tested on the customer’s set', 'One prompt for all', 'Pretrain 40 models'], 1, 'Shared base, many adapters.', 'Cheap storage and serving.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A matrix is 1,024 by 1,024. How many numbers does it hold?', '1048576', 'd times d.', ['d = 1,024.', 'd &times; d.', eq('1,048,576')], check=1048576)
K.calc('e', 'LoRA with r = 8 on that matrix trains how many numbers?', '16384', '2 times d times r.', ['A: 8 &times; 1,024 = 8,192.', 'B: 1,024 &times; 8 = 8,192.', eq('16,384')], check=16384)
K.calc('m', 'What percent of the matrix is that? Give 2 decimals.', '1.56', 'LoRA over full times 100.', ['16,384 / 1,048,576 = 0.015625.', '&times; 100.', eq('1.56 percent')], check=1.56)
K.calc('m', 'A model has 32 layers and LoRA with d = 4,096 and r = 16 adapts 2 matrices per layer. Trainable parameters?', '8388608', 'Layers times matrices times 2 d r.', ['2 &times; 4,096 &times; 16 = 131,072 per matrix.', '32 &times; 2 = 64 matrices.', eq('64 &times; 131,072 = 8,388,608')], check=8388608)
K.calc('h', 'Saved at 2 bytes each, how many MB is that adapter? Give 1 decimal (1 MB = 1,000,000 bytes).', '16.8', 'Parameters times 2 bytes.', ['8,388,608 &times; 2 = 16,777,216 bytes.', 'Divide by 1,000,000.', eq('16.8 MB')], check=16.8)
K.calc('h', 'An 8 billion parameter base is stored in 4 bits for QLoRA. GB for the frozen weights?', '4', 'Half a byte per weight.', ['4 bits = 0.5 bytes.', '8 &times; 10<sup>9</sup> &times; 0.5 = 4 &times; 10<sup>9</sup> bytes.', eq('4 GB')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('loracount', 'e', 'Count LoRA parameters',
         '<p>Write <code>loracount(d, r, layers, per_layer)</code> that returns the number of trainable LoRA parameters: layers &times; per_layer &times; 2 &times; d &times; r.</p>',
         '''
def loracount(d, r, layers, per_layer):
    # your code here
    pass
''', [('loracount(4096, 16, 32, 2)', 8388608), ('loracount(1024, 8, 1, 1)', 16384), ('loracount(8192, 4, 80, 4)', 20971520)],
         '''
def loracount(d, r, layers, per_layer):
    return layers * per_layer * 2 * d * r
''', 'Each adapted matrix gets an A (r by d) and a B (d by r).', '<p>The PEFT library prints the same number with print_trainable_parameters().</p>')
K.assign('vram', 'm', 'Pick a fine tuning method that fits',
         '<p>Write <code>vram(billions, gpu_gb)</code>. Estimated GB: full fine tuning 16 per billion parameters, LoRA on a 16 bit base 2 per billion, QLoRA 0.5 per billion, each times 1.3 for activations and extras. Return the first of "full", "lora", "qlora" whose estimate is at most gpu_gb, or "none".</p>',
         '''
def vram(billions, gpu_gb):
    # your code here
    pass
''', [('vram(1, 24)', 'full'), ('vram(8, 24)', 'lora'), ('vram(8, 16)', 'qlora'), ('vram(70, 24)', 'none')],
         '''
def vram(billions, gpu_gb):
    for name, per in [("full", 16), ("lora", 2), ("qlora", 0.5)]:
        if billions * per * 1.3 <= gpu_gb:
            return name
    return "none"
''', 'Try the methods from most to least memory hungry.', '<p>Real needs also depend on sequence length and batch size.</p>')

K.must('PEFT', 'Freeze the base, train a few new parameters: less memory, small adapter files, one base for many tasks.')
K.must('LoRA', 'h = W x + (alpha / r) B A x, A is r by d, B is d by r and starts at zero. Hu 2021: 10,000 times fewer trained parameters on GPT-3. Merge for no extra delay.')
K.must('QLoRA', 'Dettmers 2023: 4 bit NF4 frozen base, double quantization, paged optimizers, 65B on one 48 GB GPU, Guanaco 99.3% of ChatGPT on Vicuna.')
K.must('Practice', 'r 8 to 16, alpha r or 2r, attention or all linear modules, learning rate about 1e-4 to 2e-4. TRL peft_config, merge_and_unload, multi LoRA serving.')
K.must('Other methods', 'Adapters (2019), prefix tuning and prompt tuning (2021), DoRA (2024).')

T = K.topic(
    slug='ga-lora', topic='ga-lora', step=(1, 'Teaching models new habits', 'ga-t1', 'When to fine tune, LoRA and QLoRA, and aligning models with human preferences.', 'Fine tuning and open models'),
    title='LoRA, QLoRA and efficient fine tuning', short='LoRA and QLoRA', badge='1.2', minutes=50,
    lead='Why changing every weight is costly, how LoRA trains two thin matrices beside a frozen one, how QLoRA fits big models on one GPU, and how to train, merge and serve adapters.',
    desc='PEFT, parameter efficient fine tuning, LoRA, low rank adaptation, rank, lora_alpha, target modules, QLoRA, NF4, double quantization, paged optimizers, bitsandbytes, adapters, merge_and_unload, multi LoRA serving, prefix tuning, prompt tuning, DoRA',
    summary='LoRA and QLoRA explained with numbers and code, and how to train, merge and serve adapters.',
    keywords=['LoRA', 'QLoRA', 'PEFT', 'adapters', 'NF4'],
    recap='<p>Freeze the big model and train small, well chosen add ons, and you can tune large models on one GPU and serve many tasks from one base.</p>',
    added='2026-12-02')
