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
{talk('Full fine tuning changes every weight of the model. For an 8 billion parameter model that needs around 128 gigabytes of GPU memory for the weights, gradients and optimizer, and every tuned copy is another full sized model to store. Parameter efficient fine tuning, PEFT for short, keeps the original weights frozen and trains a small set of new numbers instead. The tuned part is tiny, the memory need falls sharply, and one base model can carry many small add ons, one per customer or task. LoRA is the most used PEFT method, and QLoRA lets you run it on a single consumer GPU.')}
{wwh('Parameter efficient fine tuning trains a small number of new parameters while the pretrained weights stay frozen.',
     'Full fine tuning needs huge GPU memory and stores a full copy per task. PEFT is cheaper, faster and easy to swap.',
     'Add small trainable pieces such as LoRA matrices or adapters, train only them, and save them as a small file next to the base model.')}
{run('memory')}
{scene('sticky notes in a textbook', '<p>A student does not rewrite the whole textbook to add what the teacher said in class. They add a few sticky notes on the right pages. The book stays the same, the notes are small, and a friend can use the same book with different notes. LoRA adapters are those notes.</p>')}
''', kw=['PEFT', 'parameter efficient fine tuning', 'frozen weights', 'full fine tuning memory', 'adapters'])

K.lesson('lora', 'LoRA: low rank adaptation', f'''
{talk('LoRA was published by Hu and colleagues at Microsoft in 2021. Their idea was that the change fine tuning makes to a weight matrix has a simple structure, so it can be written as the product of two thin matrices, B times A. If W is d by d, A is r by d and B is d by r, with a small rank r such as 8 or 16. W stays frozen. The layer computes W x plus B A x, with a scaling factor alpha divided by r. B starts at zero, so training begins from exactly the original model. On GPT-3 with 175 billion parameters, LoRA trained 10,000 times fewer parameters and used 3 times less GPU memory than full fine tuning, with similar quality. After training, B A can be added into W, so the tuned model is not any slower.')}
{viz('galora')}
{run('lowrank')}
{eq('h = W x + (&alpha; / r) &middot; B A x')}
{run('count')}
{table(['Setting', 'Typical values', 'What it does'], [
    ['r (rank)', '4 to 64, often 8 or 16', 'Size of the change. Larger learns more, costs more'],
    ['lora_alpha', 'Often equal to r or twice r', 'Scales the change by alpha over r'],
    ['target_modules', 'q, k, v, o projections, or all linear layers', 'Which weight matrices get adapters'],
    ['lora_dropout', '0 to 0.1', 'Regularisation against overfitting'],
    ['learning rate', 'About 1e-4 to 2e-4', 'Usually higher than for full fine tuning']])}
''', kw=['LoRA', 'low rank adaptation', 'rank r', 'lora_alpha', 'target modules', 'B A', 'merge', 'Hu 2021'])

K.lesson('qlora', 'QLoRA: LoRA on a 4 bit model', f'''
{talk('LoRA still keeps the frozen base model in GPU memory at 16 bits, which is 16 gigabytes for an 8 billion parameter model. QLoRA, from Dettmers and colleagues in 2023, stores the frozen base in 4 bits instead, and trains LoRA adapters on top in 16 bit precision. It added three tricks: a 4 bit number format called NormalFloat, NF4, suited to how weights are spread, double quantization, which also compresses the scaling numbers, and paged optimizers that move memory to the CPU during spikes. With QLoRA they fine tuned a 65 billion parameter model on a single 48 gigabyte GPU. Their Guanaco model reached 99.3 percent of ChatGPT’s score on the Vicuna benchmark after 24 hours of training on one GPU. Today QLoRA is how many students fine tune 7B to 8B models on a free notebook GPU.')}
{api('qlora_setup.py', PEFT, {5: 'Load the frozen base model in 4 bits.', 7: 'NormalFloat 4, the QLoRA number format.', 8: 'Double quantization saves a little more memory.', 9: 'Computation happens in bfloat16.', 13: 'The LoRA settings.', 17: 'Adapters on all four attention projections.', 21: 'Prints something like 0.5 percent of parameters are trainable.'})}
{note('Quantizing the base model loses a little accuracy. For most fine tunes the loss is small, but always compare on your test set.', 'tip')}
''', kw=['QLoRA', 'NF4', 'NormalFloat', 'double quantization', 'paged optimizers', 'bitsandbytes', 'BitsAndBytesConfig', 'Guanaco', 'Dettmers 2023'])

K.lesson('run', 'Train, save, merge and serve adapters', f'''
{talk('With TRL you pass a LoRA config to the SFTTrainer and it handles the rest. The saved result is only the adapter, often a few tens of megabytes, not a new copy of the model. To serve it, you either load the base model and attach the adapter, or merge the adapter into the base weights to get one normal model. Servers such as vLLM can keep one base model in memory and switch between many LoRA adapters for different requests, so a company can serve a different tuned behaviour to each customer cheaply.')}
{setup('LoRA fine tune on a free GPU', [
    ['GPU', 'A Colab or Kaggle notebook with a T4 GPU (16 GB) is enough for a 1.5B model, and for 7B to 8B models with QLoRA.'],
    ['Install', '<code>pip install -U trl peft transformers datasets bitsandbytes accelerate</code>.'],
    ['Data', 'train.jsonl in the messages format from Tune 1.1.'],
    ['Train', 'Run the script below. It saves only the adapter in support-lora.'],
    ['Merge (optional)', 'Load base plus adapter with PEFT, call <code>merge_and_unload()</code> and save the merged model.']])}
{api('lora_train.py', TRAIN, {5: 'The training conversations.', 6: 'all-linear puts adapters on every linear layer.', 10: 'LoRA likes a higher learning rate than full fine tuning.', 12: 'Passing peft_config turns on LoRA.', 15: 'Saves just the small adapter.'})}
{versus('Keep the adapter separate', 'Merge it into the model', [
    ['File size', 'Small adapter next to a shared base', 'A full model per task'],
    ['Many tasks', 'Swap adapters on one base', 'One model per task'],
    ['Speed', 'A tiny extra step unless the server fuses it', 'Same as the base model'],
    ['Best for', 'Many customers or tasks', 'One final model to ship']])}
''', kw=['SFTTrainer peft_config', 'adapter file', 'merge_and_unload', 'multi LoRA serving', 'vLLM LoRA'])

K.lesson('others', 'Other efficient methods', f'''
{talk('LoRA is not the only option. Adapters, from Houlsby and colleagues in 2019, add small new layers inside each transformer block. Prefix tuning, from Li and Liang in 2021, learns a few virtual tokens that are added to every layer, and prompt tuning, from Lester and colleagues in 2021, learns virtual tokens only at the input. DoRA, from 2024, splits each weight into a size and a direction and applies LoRA to the direction. Most teams start with LoRA or QLoRA, because the tools are mature and the results are strong, and try others only when they have a clear reason.')}
{table(['Method', 'What is trained', 'Note'], [
    ['Full fine tuning', 'Every weight', 'Most memory, a full copy per task'],
    ['Adapters', 'Small new layers in each block', 'Adds a little delay at run time'],
    ['Prefix tuning', 'Virtual tokens at every layer', 'Very few parameters'],
    ['Prompt tuning', 'Virtual tokens at the input', 'Works best on large models'],
    ['LoRA', 'Low rank B and A beside chosen matrices', 'No delay after merging, the usual choice'],
    ['QLoRA', 'LoRA on a 4 bit frozen base', 'Fits big models on one GPU'],
    ['DoRA', 'Direction with LoRA, size separately', 'Often a little better than LoRA']])}
{lab('Rank sweep', 'Fine tune the same small model with QLoRA at ranks 4, 16 and 64 on your ticket dataset from Tune 1.1. Record trainable parameters, adapter file size, training time and test accuracy. Plot accuracy against rank and say which rank you would choose and why.')}
''', kw=['adapters', 'prefix tuning', 'prompt tuning', 'DoRA', 'PEFT methods'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that LoRA trains a small add on instead of the whole model. A student runs a QLoRA fine tune on a notebook GPU. A professional picks rank, alpha and target layers, compares with full fine tuning and serves adapters well. An expert runs many adapters on shared bases, combines PEFT with distillation, and understands the maths of low rank updates and quantization error.')}
{ladder(
    '<p>Freeze the model, train a small add on. Small files, less memory.</p>',
    '<p>LoRA with PEFT and TRL, QLoRA with 4 bit loading on a free GPU.</p>',
    '<p>Choosing r, alpha and target modules, merging versus separate adapters, multi LoRA serving.</p>',
    '<p>DoRA and other variants, quantization error, adapter libraries per customer, cost planning.</p>')}
{grow('Know what LoRA does.', 'Run LoRA and QLoRA.', 'Run adapter fleets in production.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
