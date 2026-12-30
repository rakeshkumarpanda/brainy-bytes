# Tune 2.1: open weight models and running them locally. Checked against the Open Source Initiative's Open Source AI
# Definition 1.0 (October 2024), model cards and licences of Llama (Meta community licence), Mistral 7B (Apache 2.0),
# Qwen3 (Apache 2.0, April 2025), Gemma 3 (Gemma terms, March 2025), DeepSeek-R1 (MIT, January 2025), Phi-4 (MIT) and
# gpt-oss-120b and gpt-oss-20b (Apache 2.0, August 2025), the Ollama documentation (ollama run, REST API on port 11434,
# Python library), llama.cpp (GGUF, Q4_K_M), LM Studio, vLLM, GPTQ (Frantar et al. 2022), AWQ (Lin et al. 2023), and the
# Hugging Face Transformers pipeline documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-local')
K = Kit()

K.code('mem', r'''
# Will it fit? Rough memory for model weights at different bit widths, plus 20 percent extra
models = {"Llama 3.2 3B": 3.2, "Qwen3 8B": 8.2, "Gemma 3 27B": 27, "Llama 3.3 70B": 70}
for name, billions in models.items():
    row = []
    for bits in (16, 8, 4):
        gb = billions * bits / 8 * 1.2
        row.append(f"{bits:2d} bit {gb:6.1f} GB")
    print(f"{name:14s}", " | ".join(row))
''')

K.code('quant', r'''
# Symmetric 8 bit and 4 bit quantization of a few weights
weights = [0.12, -0.53, 0.91, -0.07, 0.33, -0.88]

def quantize(ws, bits):
    levels = 2 ** (bits - 1) - 1                 # 127 for 8 bit, 7 for 4 bit
    scale = max(abs(w) for w in ws) / levels     # one scale for the whole group
    q = [round(w / scale) for w in ws]           # small whole numbers, stored cheaply
    return q, scale

for bits in (8, 4):
    q, scale = quantize(weights, bits)
    back = [round(v * scale, 3) for v in q]
    err = max(abs(a - b) for a, b in zip(weights, back))
    print(f"{bits} bit: stored {q}")
    print(f"       back {back}  biggest error {err:.3f}")
''')

K.code('speed', r'''
# Writing each new token reads all the weights once, so memory bandwidth sets the speed limit
devices = {"laptop CPU, DDR5": 60, "Apple M3 Pro": 150, "RTX 4090 GPU": 1008}   # GB per second
model_gb = 8.2 * 4 / 8                                                          # an 8B model in 4 bit
for name, bw in devices.items():
    print(f"{name:18s} about {bw / model_gb:5.0f} tokens per second at best")
''')

OLLAMA = '''import ollama

reply = ollama.chat(
    model="llama3.2",
    messages=[{"role": "user", "content": "Give me three tips to save water at home."}],
)
print(reply["message"]["content"])'''

CURL = '''curl http://localhost:11434/api/chat -d '{
  "model": "llama3.2",
  "messages": [{"role": "user", "content": "Why is the sky blue?"}],
  "stream": false
}\''''

HF = '''from transformers import pipeline

chat = pipeline("text-generation", model="Qwen/Qwen2.5-1.5B-Instruct")
messages = [{"role": "user", "content": "Explain a rainbow in two sentences."}]
out = chat(messages, max_new_tokens=120)
print(out[0]["generated_text"][-1]["content"])'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('open', 'Open weight models', f'''
<h3>The recipe, the cake and the bakery</h3>
<p>There are three ways of getting a chocolate cake. You go to the bakery and buy a slice. You never find out what is in it, and if the bakery closes, there is no cake. Or somebody gives you a whole cake. You can cut it, freeze it, put cherries on it, eat it at three in the morning. But how it was made you do not know. Or you get the recipe with all the ingredients and can bake it yourself.</p>
<p>Models through an interface are the bakery. Open weight models are the whole cake. The numbers of the finished model are on the internet, you download them, and from then on they belong to you. Really open source would be the recipe, with a list of all the texts that it has read. This happens rarely.</p>
{wwh('An open weight model is one whose trained weights you can download and run yourself.',
     'For privacy, offline use, control over versions, fine tuning, and lower cost at high volume.',
     'Download weights from Hugging Face or a tool like Ollama, often in a quantized form, and run them on a GPU, a Mac or even a CPU.')}
{table(['Family', 'Maker', 'Licence (check the model card)'], [
    ['Llama 3 and 4', 'Meta', 'Llama community licence with limits'],
    ['Qwen3', 'Alibaba', 'Apache 2.0'],
    ['Mistral 7B and others', 'Mistral AI', 'Apache 2.0 for many, others differ'],
    ['Gemma 4 (April 2026)', 'Google', 'Apache 2.0. Gemma 3 and older: Gemma terms of use'],
    ['DeepSeek-V3 and R1', 'DeepSeek', 'MIT for R1'],
    ['Phi-4', 'Microsoft', 'MIT'],
    ['gpt-oss-20b and 120b', 'OpenAI', 'Apache 2.0']])}
<h3>Reading the label on the cake</h3>
<p>Look at the third column of the table, not only at the names. Apache 2.0 and MIT mean: do what you like with it, in your shop too. Others have conditions of their own. With Llama there is, among other things, a limit for very large companies. Google changed over with Gemma 4 in April 2026. Before that it had rules of its own, since then it is Apache 2.0.</p>
<p>This sounds like something for lawyers. But if you build a product on a model and after a year somebody reads the licence, it can be an expensive day. It takes ten minutes. The licence is on the model&rsquo;s page, and what counts is the one for precisely this version.</p>
{versus('API model', 'Open weight model on your machine', [
    ['Quality', 'Usually the strongest models', 'Good and improving, often a step behind'],
    ['Privacy', 'Data goes to the provider', 'Data never leaves your machine'],
    ['Cost', 'Pay per token', 'Pay for hardware and power'],
    ['Work', 'Almost none', 'Setup, updates, scaling and security are yours']])}
<h3>When your own cake is worth it</h3>
<p>If the texts must not leave the house. Patients&rsquo; files, contracts, a diary. This is the best reason of all.</p>
<p>If there is no internet. On a ship, in a mine, in a village where the line fails every day.</p>
<p>If it is a great deal and always the same. A machine that runs day and night costs the same whether it does one thing or a million.</p>
<p>And if you want to be sure that it is still there tomorrow in the same form. An online model gets replaced at some point. The file on your disk does not.</p>
<p>The reasons against it are just as honest. The very best models are not among them. You have to look after everything yourself. And for a hundred questions a day an interface costs a few cents, while the graphics card costs 1,500 dollars and hums.</p>
<h3>What it costs, worked out honestly</h3>
<p>Take a small law office with 400 letters a day. Each has 3,000 tokens going in and 500 out. That is 1.2 million in and 0.2 million out per day. With a small online model at 0.10 and 0.50 dollars per million this is 22 cents a day, so about five dollars a month.</p>
<p>The graphics card costs 1,500 dollars, and the electricity perhaps 15 a month. In terms of money the own machine never catches up here. The office buys it all the same, because in the letters there are divorces, debts and names. This is a good reason. It is only not a cheap one.</p>
<p>So say honestly to yourself which reason it is. Whoever says &ldquo;to save money&rdquo; should have calculated it. Whoever says &ldquo;because of the data&rdquo; does not need to calculate at all.</p>
''', kw=['open weight', 'open source AI definition', 'Llama', 'Qwen', 'Mistral', 'Gemma', 'DeepSeek', 'Phi', 'gpt-oss', 'licence', 'Apache 2.0', 'MIT'])

K.lesson('quant', 'Quantization: making models smaller', f'''
<h3>Packing for a cabin bag</h3>
<p>You are flying with hand luggage only. 16 kilos lie on the bed, 8 are allowed. You could leave half of it at home. Or you take the thin jumper instead of the thick one, the small tube instead of the large one, the paperback instead of the hardback. Everything is still there. Only in a lighter version.</p>
<p>This is what quantization does with a model. No number is thrown away. Each is written down more briefly.</p>
{viz('gaquant')}
<h3>Will it fit</h3>
<p>Eight billion numbers. With 16 bits each takes 2 bytes, so 16 gigabytes. With 8 bits 8. With 4 bits 4.</p>
<p>The animation shows how the six example numbers jump onto the nearest line. 0.12 moves a bit, −0.07 too. Then it adds up: 4.0 gigabytes for the numbers, plus a fifth for everything else that is needed while running. 4.8. Your graphics card has 8. It fits, and 3.2 are still free for long texts.</p>
<p>Set it to 16 bits: 19.2, does not fit. A model with 70 billion with 4 bits: 42. For this you need something large even in the light version.</p>
{run('quant')}
<h3>Looking at the rounding</h3>
<p>Six weights. With 8 bits there are 255 lines. The largest number is 0.91, so the lines are 0.0072 apart. 0.12 is stored as 17, and 17 × 0.0072 is 0.122. The largest error of all six is 0.002. One does not notice it.</p>
<p>With 4 bits there are only 15 lines, and they are 0.13 apart. 0.12 becomes 1, so 0.13. 0.33 becomes 3, so 0.39. The largest error is 0.060. That is a lot for one single number. For the whole model it is astonishingly little, since the errors go in all directions and largely cancel each other out.</p>
<p>But look at −0.07. It becomes −0.13, nearly double. This happens to the small numbers if a single large one stretches the whole ruler. This is why the good methods take a ruler of its own for each little group of 32 or 64 numbers. Then one outlier spoils only its neighbours.</p>
{eq('memory &asymp; parameters &times; bits / 8 &times; 1.2')}
{run('mem')}
<h3>The table for your purse</h3>
<p>3B with 4 bits: 1.9 gigabytes, runs on a telephone. 8B: 4.9, on an ordinary laptop with a graphics card. 27B: 16.2, on a large gaming card. 70B: 42, on two of these or a well-equipped Mac.</p>
<p>Learn the rule of thumb by heart. With 4 bits: half the number of billions in gigabytes, and a fifth on top. 14B: 7, plus 1.4, is 8.4.</p>
<h3>The names on the files</h3>
<p>Q4_K_M, Q8_0, Q5_K_S. The number after the Q is the bits. The rest says how cleverly it was rounded. Take Q4_K_M if you do not want to think about it. If there is room, Q5 or Q8. Below 4 rather take a smaller model with 4 bits than a larger one with 2. A complete small dictionary is better than a large one in which every second letter is missing.</p>
{note('Quantization makes the model smaller and faster but a little less accurate. Very low bits, such as 2 or 3, can hurt quality a lot, especially for small models. Test on your own task.', 'tip')}
<h3>Why the model does not get confused by it</h3>
<p>It is surprising that one may round so roughly. Think of a large choir. If a single singer is a little out of tune, nobody hears it. If 4,000 of them are each a tiny bit off, some too high and some too low, then together one still hears the right note, only a bit softer at the edges.</p>
<p>In a layer thousands of products are added up for each result. One was rounded up, the next one down. In the sum most of this cancels out. The errors only become a problem if they all go in the same direction, or if one single voice is so loud that everything else depends on it. The good methods look for these loud voices beforehand and treat them with care.</p>
''', kw=['quantization', 'GGUF', 'Q4_K_M', 'GPTQ', 'AWQ', 'bitsandbytes', '4 bit', '8 bit', 'memory estimate'])

K.lesson('run', 'Run a model on your own computer', f'''
<h3>A model in the kitchen</h3>
<p>Switch off the internet. Really, pull the plug out. Then ask your computer, &ldquo;How do I get a red wine stain out of a tablecloth?&rdquo; and it answers. The first time this is a strange feeling. Nobody is at the other end. It is only the fan that gets louder.</p>
<p>It takes ten minutes to get there.</p>
{setup('Ollama on Windows, macOS or Linux', [
    ['Install', 'Download from ollama.com, or on Linux run the install script shown on the site.'],
    ['First chat', '<code>ollama run llama3.2</code> downloads a 3B model of about 2 GB and opens a chat. Type /bye to leave.'],
    ['More models', '<code>ollama pull qwen3:8b</code>, then <code>ollama list</code> to see what you have.'],
    ['From Python', '<code>pip install ollama</code>, then run the program below while Ollama is running.'],
    ['LM Studio', 'Prefer windows and buttons: install LM Studio, search a model, download a GGUF file and chat.']])}
<h3>What happens in the background</h3>
<p>Ollama does three things. It fetches the model, in the compressed version, two gigabytes. It starts it, on the graphics card if there is one, otherwise on the processor. And it opens a small door on your computer, number 11434, through which other programs can ask.</p>
<p>This door is the clever part. Your own programs talk to it just as they would to a large provider. If you change over later, you only change one line. By the way, the door is open only to your own computer. Leave it like this. Whoever opens it to the internet gives a stranger a free model, and their electricity bill to themselves.</p>
{api('local_chat.py', OLLAMA, {1: 'The Ollama Python library talks to the local server.', 3: 'chat sends messages, like a cloud API.', 4: 'Any model you have pulled.', 7: 'The answer text.'})}
{api('chat.sh', CURL, {1: 'The same call over plain HTTP to port 11434.', 4: 'Ask for one complete answer instead of a stream.'}, lang='bash')}
{api('hf_chat.py', HF, {3: 'Downloads the model from the Hugging Face Hub the first time.', 5: 'Messages in, generated chat out.', 6: 'The last message is the model’s reply.'})}
<h3>Three ways to the same answer</h3>
<p>The first program uses the package, five lines. The second shows that it is nothing but an ordinary web request. You can make it from any language. With stream set to false the answer comes in one piece.</p>
<p>The third does without Ollama and uses the library Transformers directly. It is more laborious and needs more memory, but you can look inside and change things. For trying out take the first. For learning, the third.</p>
{run('speed')}
<h3>Why it is as fast as it is</h3>
<p>For each new word the whole model has to be read once from the memory. All of it. With 4.1 gigabytes and a memory that manages 60 per second, that makes about 15 times a second. More is not possible, however good the processor is. An Apple M3 Pro with 150: 37. A large graphics card with 1,008: 246.</p>
<p>It is like a clerk who has to leaf through the complete file from the first page to the last before each word. It is of little use if they can think faster. They have to be able to leaf faster.</p>
<p>15 words a second is roughly twice as fast as you read. For one person that is wonderful. If ten people want something at the same time, it is too little. And if you only remember one thing about buying a computer for this: not the processor, not the number of cores. The speed of the memory, and how much of it there is.</p>
<h3>The first evening and what usually happens</h3>
<p>The first answer takes twenty seconds, and you think that something is broken. It is not. The model is being loaded from the disk into the memory. From the second one on it is quick. If you leave it alone for a while, it is cleared away again.</p>
<p>If everything is very slow, one word every two seconds, then it did not fit on the graphics card, and a part has landed in the ordinary memory. Take the next smaller one. A small model that fits is nearly always nicer than a large one that crawls.</p>
<p>And if it forgets what you said ten minutes ago, then the window is set too small. Many programs begin with a few thousand tokens in order to save memory. One can raise this, and it costs memory, since each token leaves something behind. You will calculate this precisely in the chapter on serving.</p>
''', kw=['Ollama', 'ollama run', 'LM Studio', 'llama.cpp', 'local LLM', 'port 11434', 'Hugging Face pipeline', 'Apple silicon', 'memory bandwidth', 'tokens per second'])

K.lesson('choose', 'Choosing an open model', f'''
<h3>Trying on shoes, not reading about them</h3>
<p>There are lists on the internet of which model is the best. They change every week. They are like lists of the best shoes. There is nobody on them who has your feet.</p>
{steps('A quick model pick', [
    'Set your hardware limit: GPU or Mac memory.',
    'Shortlist 2 or 3 models that fit at 4 or 8 bit.',
    'Check the licence and the languages.',
    'Run 30 of your real tasks on each and score them.',
    'Measure speed in tokens per second on your machine.',
    'Pick the smallest model that passes.'])}
<h3>Going through it once</h3>
<p>A small library in a town wants something that suggests books. The computer has a card with 12 gigabytes. So with 4 bits at most about 14B.</p>
<p>It should speak Marathi. This throws out more candidates than anything else. Many models can say &ldquo;hello&rdquo; in 30 languages and tell a joke in three. For Indian languages there are teams that work on precisely this, such as AI4Bharat or Sarvam. Ask each candidate for ten sentences, and have them read by somebody who speaks it at home.</p>
<p>Three are left. The librarian writes down 30 real requests. &ldquo;Something like Agatha Christie, but not so much blood.&rdquo; She gives each answer 0, 1 or 2 points. One gets 51, one 48, one 33. The one with 48 is half as large and answers twice as quickly. She takes this one.</p>
<h3>Models with many experts inside</h3>
<p>There is a kind of which you should know what it means: mixture of experts. The model has, let us say, 16 departments, and for each word only two of them work. So it is fast, since only a part has to be leafed through. But all 16 have to be in the building. It is as fast as a small one and needs as much room as a large one. On a Mac with a lot of memory this is ideal. On a small graphics card it does not fit in at all.</p>
<h3>Distrust round numbers</h3>
<p>Sometimes a new model is right at the top of a list and turns out to be mediocre when one uses it. It may be that the questions on the list were in its reading matter. Nobody has to have cheated. The internet is full of these questions. This is why your 30 are worth more. Do not put them on the internet.</p>
{lab('Local model bake off', 'Install Ollama and pull three small models, for example llama3.2, qwen3:4b and gemma3:4b. Write ten questions from your own studies, including two in an Indian language you know. Ask each model, score the answers from 0 to 2, and time each answer. Write which model you would keep and why.')}
<h3>Writing down why</h3>
<p>When you have decided, write four lines. Which model, with its exact name and the version. Where the file came from, and on which day. Which licence it had on that day. And how many points it got with your 30 questions.</p>
<p>This looks like office work. In half a year somebody will ask why it is precisely this one, whether one may use it in the shop, and whether the new one is better. Then you take out the sheet, let the new one answer the same 30 questions, and have an answer by lunchtime. Without the sheet you begin from the beginning.</p>
''', kw=['choosing a model', 'leaderboards', 'Indian languages', 'AI4Bharat', 'Sarvam AI', 'mixture of experts', 'context length'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Open weight models run on your own computer. Ollama makes it one command.</p>',
    '<p>Memory = parameters &times; bits / 8, plus extra. Call local models from Python or HTTP.</p>',
    '<p>Licences, GGUF, GPTQ and AWQ, bandwidth limits, model selection on your own tests.</p>',
    '<p>Serving with vLLM, fine tuned and quantized fleets, total cost against APIs.</p>')}
{grow('Run a local model.', 'Choose and size models.', 'Run open models for an organisation.')}
{see('genai', 'ga-serve', 'Serving at scale', 'Production 2.2 covers vLLM, batching and GPU serving for many users.')}
<h3>A second example: the lighthouse of Mr Halvorsen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On a small island off the coast of Norway Mr Halvorsen looks after a lighthouse and a weather station. There is internet if the weather is good. In a storm there is none. In a storm he would need it most.</p>
<p>His daughter had shown him an assistant that is somewhere in a data centre. He liked it. &ldquo;What does this error light on the pump mean?&rdquo; It knew. Then came the storm in January. The pump stopped, the light was on, and on the screen it said, &ldquo;No connection.&rdquo; He repaired it by candlelight with a manual from 1988.</p>
<p>&ldquo;You need one that lives with you,&rdquo; says his daughter. She comes in spring with a laptop. The good model is far too large, 140 gigabytes. The laptop has 8. She shows him a table. &ldquo;We take a smaller one, and then we press it together.&rdquo; &ldquo;Does it get stupid from that?&rdquo; &ldquo;A bit less exact. Like a photocopy.&rdquo; They try three of them. The first answers in Danish. The second is quick and talks nonsense about pumps. The third takes its time and is right 26 times out of 30. Mr Halvorsen wrote the 30 questions himself, in winter, from his logbook.</p>
<p>There is one sentence in the small print of the second one that he does not like: &ldquo;not for commercial use&rdquo;. He sells fish on the side. &ldquo;Then it would not have been that one anyway.&rdquo;</p>
<p>The laptop makes two words per second. It drives him mad. His daughter explains it to him: it has to read the whole book for each word. He nods. &ldquo;And if I read quicker?&rdquo; &ldquo;Then you need a quicker memory.&rdquo; She finds him a used Mac with 16 gigabytes. Now it is as fast as he can read.</p>
<p>In November a cutter calls on the radio, the pump on board is failing, no internet out there either. Mr Halvorsen types and reads aloud. &ldquo;It says that you should first check the fuse behind the grey flap.&rdquo; A crackle. &ldquo;There is no grey flap here.&rdquo; He looks at the screen for a while, switches it off, and explains it to them from memory.</p>
<p>In the evening he writes it into the logbook as number 31.</p>
<p>His neighbour on the mainland asks him why he does not simply use the big one, it is so much cleverer. &ldquo;When it is there,&rdquo; says Mr Halvorsen, &ldquo;I do use it.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;If it runs locally, it is automatically safe and private.&rdquo; Your texts do stay at home, that is true. But a program that you have downloaded from somewhere is still a program from a stranger. Fetch models from the maker&rsquo;s page and not from &ldquo;BestModel-FREE-uncensored&rdquo;. Take file formats that contain only numbers, such as safetensors or GGUF. And if you give your local model tools, then an instruction hidden in a letter is just as dangerous as with a large one. Often more so, since small models are easier to talk round.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find out how much memory your computer has, and whether it has a graphics card, and how much memory that has. Work out with the rule of thumb what the largest model is that fits in with 4 bits. Then look up the speed of your memory and calculate how many words per second you may expect at most.</p>
<p>If you want, install it and check whether you were right. Nearly everybody gets a little less than calculated. Think about where the rest has gone.</p>
{recap([
    '<b>Open weight</b>: download and run the weights. Not always open source. Licences differ: Apache 2.0, MIT, or custom.',
    '<b>Quantization</b>: fewer bits per weight. Memory &asymp; parameters &times; bits / 8 &times; 1.2. GGUF, GPTQ, AWQ, bitsandbytes.',
    '<b>Run</b>: ollama run, LM Studio, llama.cpp, Transformers pipeline. Local API on port 11434.',
    '<b>Speed</b>: tokens per second &asymp; memory bandwidth / model size.',
    '<b>Choose</b>: fits hardware, licence, languages, your own tests, smallest that passes.'],
    'Tune 2.2: models that see, hear and create images.')}
{files('Two tasks: quantize weights and check whether a model fits.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An open weight model is one where', ['You can only chat on a website', 'You can download the trained weights and run them yourself', 'There are no weights', 'It is always free of rules'], 1, 'Download.', 'Licences still apply.')
K.quiz('e', 'Which tool runs a local model with one command?', ['Ollama', 'A spreadsheet', 'A PDF reader', 'None'], 0, 'ollama run.', 'LM Studio and llama.cpp are other options.')
K.quiz('e', 'Quantization means', ['Adding more weights', 'Storing weights with fewer bits', 'Deleting the model', 'Training longer'], 1, 'Fewer bits.', 'Smaller and faster, slightly less accurate.')
K.quiz('m', 'An 8B model at 4 bits needs about how many GB for its weights?', ['32', '16', '4', '1'], 2, '8 &times; 0.5.', 'Plus some extra for the KV cache.')
K.quiz('m', 'What is GGUF?', ['A GPU brand', 'The model file format used by llama.cpp and Ollama', 'A licence', 'A benchmark'], 1, 'File format.', 'With types such as Q4_K_M.')
K.quiz('m', 'What mostly limits tokens per second on a local machine?', ['Screen size', 'Memory bandwidth', 'Keyboard speed', 'Disk colour'], 1, 'Reading weights.', 'Each token reads all weights once.')
K.quiz('m', 'Open weight models are always open source by the OSI definition.', ['True', 'False'], 1, 'Not always.', 'OSI also asks for data information and code.')
K.quiz('h', 'Why can a 16 GB Mac run bigger models than a laptop with a 16 GB GPU plus less shared memory?', ['Macs are magic', 'Apple silicon shares main memory with the GPU', 'Macs use no memory', 'They cannot'], 1, 'Unified memory.', 'The GPU can use most of the system memory.')
K.quiz('h', 'A mixture of experts model', ['Uses all weights for every token', 'Uses only some experts per token, but all weights must still fit in memory', 'Needs no memory', 'Is always small'], 1, 'Sparse use.', 'Faster than its size, not smaller.')
K.quiz('h', 'Which licence is used by gpt-oss and Qwen3?', ['Apache 2.0', 'No licence', 'GPL only', 'Proprietary only'], 0, 'Permissive.', 'Always read the model card.')
K.quiz('x', 'Interview: a hospital wants a chatbot that never sends patient data outside. What do you propose?', ['A public API without checks', 'An open weight model served inside the hospital network, quantized to fit their GPUs, tested on their tasks, with access control and logging', 'No chatbot ever', 'A bigger prompt'], 1, 'Keep data inside.', 'Open weights make on premises serving possible.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A 3 billion parameter model at 16 bits. GB for the weights?', '6', 'Parameters times 2 bytes.', ['16 bits = 2 bytes.', '3 &times; 2.', eq('6 GB')], check=6)
K.calc('e', 'The same model at 4 bits?', '1.5', 'Half a byte each.', ['4 bits = 0.5 bytes.', '3 &times; 0.5.', eq('1.5 GB')], check=1.5)
K.calc('m', 'A 14B model at 4 bits plus 20 percent extra. Total GB?', '8.4', 'Weights then extra.', ['14 &times; 0.5 = 7 GB.', '&times; 1.2.', eq('8.4 GB')], check=8.4)
K.calc('m', 'With 8 bit symmetric quantization, the largest weight is 0.91. Scale = 0.91 / 127. Stored value for 0.33? Round to a whole number.', '46', 'Weight over scale.', ['Scale = 0.007165.', '0.33 / 0.007165 = 46.06.', eq('46')], check=46)
K.calc('h', 'A Mac reads memory at 150 GB per second. An 8B model at 4 bits is about 4.1 GB. Best case tokens per second? Round to a whole number.', '37', 'Bandwidth over size.', ['Each token reads 4.1 GB.', '150 / 4.1 = 36.6.', eq('about 37 tokens per second')], check=37)
K.calc('h', 'An API costs 0.5 dollars per million tokens. A team uses 600 million tokens a month. A local GPU server costs 2,400 dollars a year to run. Yearly API cost minus server cost?', '1200', 'Yearly API cost first.', ['Monthly: 600 &times; 0.5 = 300 dollars.', 'Yearly: 300 &times; 12 = 3,600.', eq('3,600 &minus; 2,400 = 1,200 dollars')], check=1200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('quantize', 'm', 'Quantize weights',
         '<p>Write <code>quantize(ws, bits)</code>. levels = 2<sup>bits &minus; 1</sup> &minus; 1. scale = the largest absolute weight / levels. Return the list of round(w / scale) for each weight.</p>',
         '''
def quantize(ws, bits):
    # your code here
    pass
''', [('quantize([0.12, -0.53, 0.91, -0.07], 8)', [17, -74, 127, -10]), ('quantize([0.5, -1.0, 0.25], 4)', [4, -7, 2]), ('quantize([2.0, -2.0], 2)', [1, -1])],
         '''
def quantize(ws, bits):
    levels = 2 ** (bits - 1) - 1
    scale = max(abs(w) for w in ws) / levels
    return [round(w / scale) for w in ws]
''', 'Find the scale from the biggest absolute weight first.', '<p>Real formats use one scale per small block of weights, which keeps errors lower.</p>')
K.assign('fits', 'e', 'Does it fit?',
         '<p>Write <code>fits(billions, bits, vram_gb)</code> that returns True if billions &times; bits / 8 &times; 1.2 is at most vram_gb, else False.</p>',
         '''
def fits(billions, bits, vram_gb):
    # your code here
    pass
''', [('fits(8, 4, 8)', True), ('fits(8, 16, 8)', False), ('fits(70, 4, 24)', False), ('fits(3, 8, 4)', True)],
         '''
def fits(billions, bits, vram_gb):
    return billions * bits / 8 * 1.2 <= vram_gb
''', 'One line with the memory formula.', '<p>Long prompts make the KV cache bigger, so leave extra room for them.</p>')

K.must('Open weight', 'Downloadable weights: Llama, Qwen, Mistral, Gemma, DeepSeek, Phi, gpt-oss. Not always open source (OSI 2024). Read the licence.')
K.must('Quantization', 'Fewer bits per weight. Memory &asymp; parameters &times; bits / 8 &times; 1.2. GGUF (llama.cpp, Ollama), GPTQ, AWQ, bitsandbytes.')
K.must('Running', 'ollama run llama3.2, Python ollama.chat, HTTP on port 11434, LM Studio, llama.cpp, Transformers pipeline. Apple silicon shares memory.')
K.must('Speed', 'Tokens per second &asymp; memory bandwidth / model size in bytes. Mixture of experts uses part of the weights per token but needs all in memory.')
K.must('Choosing', 'Fits hardware, licence, languages, your own tests over leaderboards, smallest model that passes.')

T = K.topic(
    slug='ga-local', topic='ga-local', step=(2, 'Open models and many senses', 'ga-t2', 'Running open weight models on your own computer, and models that work with images, sound and video.', 'Fine tuning and open models'),
    title='Open models and running LLMs locally', short='Open and local models', badge='2.1', minutes=50,
    lead='What open weight means, the main model families and licences, quantization and memory, running models with Ollama, LM Studio and Transformers, and how to choose one.',
    desc='open weight models, open source AI, Llama, Qwen, Mistral, Gemma, DeepSeek, Phi, gpt-oss, licences, quantization, GGUF, GPTQ, AWQ, Ollama, LM Studio, llama.cpp, Hugging Face Transformers, memory bandwidth, tokens per second',
    summary='Open weight models, quantization, running LLMs locally and choosing the right one.',
    keywords=['open models', 'Ollama', 'quantization', 'GGUF', 'local LLM'],
    recap='<p>Open weight models let you keep data on your own machine, so size them with the memory formula, read the licence, and test them on your own tasks.</p>',
    added='2026-12-02')
