# Production 2.1: serving LLMs. Checked against Kwon et al. 2023 (PagedAttention and vLLM, KV cache in blocks, under
# 4% memory waste) and the vLLM launch post (up to 24 times the throughput of Hugging Face Transformers), Yu et al. 2022
# (Orca, iteration level or continuous batching), Leviathan et al. 2023 and Chen et al. 2023 (speculative decoding,
# 2 to 3 times faster with the same output distribution), the Llama 3 8B configuration (32 layers, 8 key value heads,
# head size 128), and the documentation of vLLM (vllm serve, OpenAI compatible server on port 8000, the
# vllm/vllm-openai Docker image, tensor parallelism), SGLang, TensorRT-LLM, llama.cpp and KServe.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-serve')
K = Kit()

K.code('kv', r'''
# KV cache size: every token keeps a key and a value vector in every layer
def kv_bytes(layers, kv_heads, head_dim, bytes_per, tokens):
    return 2 * layers * kv_heads * head_dim * bytes_per * tokens

per_token = kv_bytes(32, 8, 128, 2, 1)                 # Llama 3 8B shape, 16 bit values
print("per token:", per_token, "bytes =", per_token // 1024, "KiB")
for tokens in [1_000, 8_000, 128_000]:
    print(f"{tokens:>7,} tokens: {kv_bytes(32, 8, 128, 2, tokens) / 2**30:5.2f} GiB")
print("16 users with 8,000 tokens each:", round(16 * kv_bytes(32, 8, 128, 2, 8000) / 2**30, 1), "GiB on top of the weights")
''')

K.code('cost', r'''
# Self hosted cost per million output tokens from GPU price and throughput
def per_million(gpu_dollars_per_hour, tokens_per_second):
    tokens_per_hour = tokens_per_second * 3600
    return gpu_dollars_per_hour / tokens_per_hour * 1_000_000

for name, price, tps in [("small batch, idle GPU", 2.0, 60), ("good batching", 2.0, 1500), ("busy, big batches", 2.0, 3000)]:
    print(f"{name:22s} ${per_million(price, tps):7.2f} per million tokens")
print("The GPU costs the same per hour, so keeping it busy is what makes self hosting cheap.")
''')

K.code('spec', r'''
# Speculative decoding, step by step. A small draft model guesses k tokens, the big model checks them in one pass
import random

random.seed(5)
k, accept_rate, target = 4, 0.75, 40
made, passes = 0, 0
while made < target:
    passes += 1
    accepted = 0
    for _ in range(k):                     # draft tokens are kept until the first wrong one
        if random.random() < accept_rate:
            accepted += 1
        else:
            break
    made += accepted + 1                   # the big model always adds one token of its own
print(f"{target} tokens in {passes} big model passes instead of {target}")
print(f"about {target / passes:.1f} tokens per pass")
''')

CURL = '''curl http://localhost:8000/v1/chat/completions \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "Qwen/Qwen2.5-1.5B-Instruct",
    "messages": [{"role": "user", "content": "Name three rivers of India."}],
    "max_tokens": 100
  }\''''

DOCKER = '''docker run --gpus all -p 8000:8000 \\
  -v ~/.cache/huggingface:/root/.cache/huggingface \\
  vllm/vllm-openai:latest \\
  --model Qwen/Qwen2.5-1.5B-Instruct \\
  --max-model-len 8192'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'When to serve models yourself', f'''
<h3>The pottery kiln of Dolores</h3>
<p>Dolores makes pots. In her village there is a workshop where one can have things fired, two euros for each cup. For years this was perfect. Then a hotel ordered 900 cups. She sat down with a pencil and calculated, and in spring there was a kiln of her own in the shed.</p>
<p>Heating the kiln costs 40 euros, whether there is one cup in it or 200. With one cup it is the most expensive cup in the world. With 200 it is 20 cents each. In the first weeks she fired whenever something was finished, and she was close to giving up. Then she began to wait until it was full.</p>
<p>Everything in this chapter is this kiln. If you use a model through an interface, you pay per cup. If you run it yourself, you pay for the heating, and everything depends on how full it is.</p>
{wwh('LLM serving is running a model behind an API so many users can send requests at once.',
     'For privacy, custom models, high volume cost savings and control over speed.',
     'An inference server such as vLLM loads the weights onto GPUs, batches many requests together, manages the KV cache and exposes an HTTP API.')}
{versus('Provider API', 'Self hosted serving', [
    ['Start up work', 'An API key', 'GPUs, server, scaling, monitoring'],
    ['Cost shape', 'Pay per token', 'Pay per GPU hour, busy or not'],
    ['Models', 'The provider’s models', 'Any open or fine tuned model'],
    ['Data', 'Goes to the provider', 'Stays in your network']])}
{run('cost')}
<h3>Three times the same graphics card</h3>
<p>It costs 2 dollars an hour in the example, in all three lines. In the first it does 60 tokens per second, since only one person is asking at a time: 9.26 dollars per million. In the second there are many at once, 1,500 per second: 37 cents. In the third, 3,000: 19 cents.</p>
<p>So the same machine, the same model, and a factor of fifty in between. Calculate it by hand once. 60 per second are 216,000 in an hour. 2 dollars divided by 0.216 million is 9.26.</p>
<p>Now the comparison with a provider. A good small model costs perhaps 50 cents per million there for writing. So with your own kiln you only win if it is well filled, and not only at midday but also at night. Nearly everybody who calculates this for the first time takes the full kiln and has the empty one.</p>
<h3>Good reasons for a kiln</h3>
<p>If the data must not leave the house. If you have trained a model of your own that nobody else offers. If you really have a great deal to do, evenly, day and night. If you need to know that nothing about the model changes for three years.</p>
<p>A bad reason is, &ldquo;It cannot be that expensive.&rdquo; Add to the card the person who gets up when it stops at three in the morning.</p>
<h3>Renting the kiln by the hour</h3>
<p>Between the workshop in the village and a kiln of your own there is a third way. Some providers run your own model for you and charge only for the minutes in which it really does something. If nobody asks, it is switched off, and it costs nothing.</p>
<p>The price for this is the first cup of the day. If it has been cold, then loading it takes half a minute or longer, and somebody is waiting. For a tool that ten colleagues use now and then this is ideal. For a shop with customers at every hour it is not. So there are not only two answers to the question, and for most small teams with a model of their own the one in the middle is the right one to begin with.</p>
''', kw=['LLM serving', 'self hosting', 'inference server', 'GPU cost', 'build versus buy'])

K.lesson('inside', 'Inside inference: prefill, decode and the KV cache', f'''
<h3>The simultaneous interpreter and her notes</h3>
<p>An interpreter at a conference gets a speech of 20 pages in advance. She reads it in one go, quickly, with her finger. Then she begins to speak, word by word. Before each word she would have to go through everything that has been said so far, so that it fits together. Nobody could do that. So she has a notepad. For each sentence she has written down what matters about it, and a glance at it is enough.</p>
<p>A model works in the same two phases. First it reads your whole question in one go. This is called prefill. The graphics card likes that, since it can work on everything at the same time. Then it writes, one token after the other. This is called decode. And for each new one all the numbers of the model have to be brought from the memory once.</p>
{table(['Phase', 'What happens', 'Limited by', 'Users feel it as'], [
    ['Prefill', 'Reads the whole prompt in parallel', 'GPU compute', 'Time to first token'],
    ['Decode', 'Writes one token at a time', 'Memory bandwidth', 'Tokens per second while streaming']])}
<h3>What people feel</h3>
<p>The first phase is what one waits for until the first word appears. The longer the text you put in front of it, the longer it takes. The second is how quickly the words come after that. They are two different things with two different causes. If somebody says, &ldquo;It is slow&rdquo;, then ask which of the two they mean.</p>
{run('kv')}
<h3>The notepad gets large</h3>
<p>The notes are called the KV cache. For each token that has been, the model remembers two lists of numbers per layer, a key and a value. You know them from the chapter on attention.</p>
<p>For a model like Llama 3 with 8 billion numbers it is 128 kilobytes per token. This is as much as a small photograph for each piece of a word. 1,000 tokens: an eighth of a gigabyte. 8,000: one gigabyte. 128,000: nearly 16.</p>
<p>And this per person. If 16 people have a conversation with 8,000 tokens each, then it is 15.6 gigabytes of notes alone. The model itself, in the usual size, has 16. So the notes are as large as the book.</p>
{eq('KV bytes = 2 &times; layers &times; KV heads &times; head size &times; bytes per value &times; tokens')}
<h3>Doing the sum</h3>
<p>2 for key and value, times 32 layers, times 8 heads, times 128 numbers per head, times 2 bytes. 2 × 32 = 64. Times 8 is 512. Times 128 is 65,536. Times 2 is 131,072 bytes. This is 128 kilobytes. Now you can work it out for every model whose data sheet you find.</p>
<p>What follows from this: a card with 24 gigabytes takes the model with 16, and there are 8 left for notes, minus something for the machine itself. So about seven people with long conversations at the same time. If you allow only half the length, 14. This is why with your own server the first question is not &ldquo;How clever?&rdquo; but &ldquo;How long may the conversations be?&rdquo;</p>
{see('genai', 'ga-transformer', 'Attention and the KV cache', 'Foundations 1.4 explains the keys and values that the cache stores.')}
<h3>Why the second question is quicker</h3>
<p>If a hundred people use the same assistant, then their conversations all begin with the same two pages of rules. For each one the server would make the same notes anew. So good servers keep the notes on the common beginning and use them for everybody. This is called prefix caching.</p>
<p>You know this from the last chapter, there it was on the provider&rsquo;s bill. Here you see what is behind it: the notes on the first two pages already exist, and prefill is nearly dropped. With your own server you do not get a discount for it. You get time, and space for a few more guests.</p>
''', kw=['prefill', 'decode', 'KV cache', 'time to first token', 'memory bandwidth', 'grouped query attention', 'context length'])

K.lesson('batch', 'Batching, PagedAttention and speculative decoding', f'''
<h3>The cable car and the chairlift</h3>
<p>On one side of the mountain a cable car runs. Four people get in, the door closes, and up it goes. Whoever only wants to go to the middle station gets out there, and his place stays empty up to the top. Those waiting below have to wait until it is back.</p>
<p>On the other side there is a chairlift. A chair comes by, somebody sits down on it. If one gets off, the next one takes the free chair. It never stops.</p>
{viz('gabatch')}
<h3>Counting the empty seats</h3>
<p>Ten requests, four places. In the animation the cable car runs first. Some answers are short, two steps, others long. The four that begin together wait for the longest. The grey cells are empty places, and there are many of them. In the end it took 20 steps, and the places were busy for 56% of the time.</p>
<p>Now switch to continuous batching. The same ten requests. As soon as one is finished, the next one slips in. Fewer grey cells, finished sooner. Nobody has bought a second graphics card.</p>
<p>This idea came from a paper with the name Orca in 2022. Today every good server does it, and it is the largest single reason for the difference between the first and the third line in the table of costs.</p>
<h3>No more fixed tables</h3>
<p>A second problem was the notepads. In the past one gave each guest a place for the longest possible conversation, as if in a restaurant every couple were given a table for twenty, because perhaps relatives might still come. Most of it stayed empty.</p>
<p>In 2023 vLLM did it differently. The memory is cut up into small pieces, and each conversation gets one more whenever it needs one. They do not have to lie next to each other. A list notes which belong to whom. Your computer has been doing the same with its own memory for fifty years. It is called PagedAttention. At the start the makers spoke of up to 24 times the throughput compared with a simple program without all this. Up to. With yours it will be less, and still a lot.</p>
{run('spec')}
<h3>The assistant who guesses ahead</h3>
<p>An old notary dictates slowly. His assistant knows him well and already writes on: &ldquo;... with all rights and duties&rdquo;. He glances at it. If it is right, he nods, and five words have been done in one second. If the fourth is wrong, he crosses it out from there on and says it himself.</p>
<p>With speculative decoding a small, quick model guesses four words ahead. The large one looks at all four in one go. This takes hardly longer than producing one itself, since bringing the numbers from the memory is the slow part, and it does so only once. What is right stays.</p>
<p>In the program each guess is right in 75% of the cases. 40 tokens were finished in 16 rounds instead of 40. So 2.5 per round. And what comes out is just the same as if the large one had done it alone, since it checks each word by its own rules. One has only won time.</p>
<p>With texts that are easy to predict, such as program code or forms, it brings a lot. With poems little.</p>
{table(['Technique', 'What it improves', 'Source'], [
    ['Continuous batching', 'GPU stays busy, higher throughput', 'Orca, 2022'],
    ['PagedAttention', 'Less KV cache waste, more users per GPU', 'vLLM, 2023'],
    ['Speculative decoding', 'Faster tokens for each user', 'Leviathan and Chen, 2023'],
    ['Quantization', 'Smaller weights and KV cache', 'Tune 2.1'],
    ['Prefix caching', 'Reuse KV cache of shared prompt starts', 'vLLM and SGLang']])}
''', kw=['batching', 'static batching', 'continuous batching', 'Orca', 'PagedAttention', 'vLLM', 'throughput', 'speculative decoding', 'draft model', 'prefix caching'])

K.lesson('deploy', 'Deploy a model with vLLM', f'''
<h3>Moving into the shed</h3>
{setup('Serve a model with vLLM', [
    ['GPU', 'A Linux machine or cloud VM with an NVIDIA GPU of at least 16 GB, such as an L4 or A10.'],
    ['Install', '<code>pip install vllm</code> in a fresh virtual environment.'],
    ['Serve', '<code>vllm serve Qwen/Qwen2.5-1.5B-Instruct</code> and wait for “Application startup complete”.'],
    ['Call it', 'Run the curl command below from another terminal.'],
    ['Container', 'Or use the Docker command below. Add <code>--tensor-parallel-size 2</code> to split a big model over 2 GPUs.']])}
{api('call.sh', CURL, {1: 'vLLM’s server listens on port 8000.', 4: 'The model name the server loaded.', 6: 'A cap on the answer length.'}, lang='bash')}
<h3>What this call says</h3>
<p>It is the same letter as to a large provider. Which model, a message, how long the answer may be. Only the address is different: localhost, port 8000. So your own computer. Because so many servers speak this format, you can change the provider by changing one line. This is worth more than one thinks at first.</p>
{api('docker.sh', DOCKER, {1: 'Give the container the GPUs and open port 8000.', 2: 'Reuse downloaded models between runs.', 3: 'The official vLLM server image.', 5: 'Limit context length to save KV cache memory.'}, lang='bash')}
<h3>The box with everything in it</h3>
<p>The second command starts the same thing in a container. A container is like a removal box on which it says what is in it and that nothing else is needed. On your computer, on a rented one, with a colleague: it starts in the same way everywhere.</p>
<p>Look at the last line. &ldquo;max-model-len 8192&rdquo;. This limits how long a conversation may be. You have just calculated what this is about. If the server refuses to start and complains about too little memory, then this is the first number that you make smaller.</p>
<p>And the line with the volume: it means that the model stays on the disk. Without it 3 gigabytes are downloaded again at each start. With a large one it is 140.</p>
<h3>Keeping the door shut</h3>
<p>A fresh server has no password. Whoever finds the address can use it. There are programs that search the internet for such open doors day and night, and it often takes less than an hour. So never put it on the internet directly. Something goes in front of it that asks who is there, counts how much each one uses, and keeps a list.</p>
{stack([
    ['vLLM', 'PagedAttention, continuous batching, many models', 'The default open source choice'],
    ['SGLang', 'Fast serving with prefix reuse and structured output', 'Agent and multi call workloads'],
    ['TensorRT-LLM', 'NVIDIA optimised engines', 'Highest speed on NVIDIA GPUs'],
    ['llama.cpp server', 'GGUF models on CPU, Mac or small GPUs', 'Edge devices and laptops'],
    ['KServe on Kubernetes', 'Model serving with autoscaling', 'Company platforms']])}
<h3>Which one to take</h3>
<p>vLLM if there is no particular reason. SGLang if many requests begin with the same long text. TensorRT-LLM if you only have cards from NVIDIA and want to get out the last bit, and have somebody who enjoys that. llama.cpp for a laptop, a Mac or a small box in the corner. Do not try out all five. Start one, measure, and only change if you know what is missing.</p>
''', kw=['vLLM', 'vllm serve', 'OpenAI compatible API', 'Docker', 'tensor parallelism', 'SGLang', 'TensorRT-LLM', 'llama.cpp server', 'KServe', 'Kubernetes'])

K.lesson('scale', 'Scaling, cost and reliability', f'''
<h3>How many tills on a Saturday</h3>
<p>A supermarket does not open as many tills as there are customers in a week divided by the hours. It looks at Saturday at eleven. On Tuesday at eight half of them stay closed.</p>
{steps('Capacity planning', [
    'Measure peak requests per second and average tokens in and out.',
    'Benchmark tokens per second on your GPU at your latency target.',
    'GPUs needed = peak load / per GPU throughput, plus 30 percent spare.',
    'Set autoscaling on queue length, with warm replicas.',
    'Add a gateway with auth, rate limits and logs.',
    'Recheck cost per million tokens against APIs every quarter.'])}
<h3>Doing it once with numbers</h3>
<p>At the busiest time there are 6 requests a second. An answer has 300 tokens on average. So 1,800 tokens per second have to come out.</p>
<p>You measure your card. Not what stands in the brochure, but with your model, your lengths, and in such a way that nobody waits longer than you want. Result: 1,000 per second. So 1.8 cards. Plus 30% in reserve is 2.34. You need three.</p>
<p>If you had only looked at the average, one request a second, then one card would have been enough, and on Saturday at eleven there would have been a queue out of the door.</p>
<h3>Why the measured value is a pair</h3>
<p>You can always squeeze more out of a card if you let people wait longer. With 64 at the same time it produces the most, and each individual one has it slow. With 8 each has it quickly, and the card is half empty. So &ldquo;How many tokens per second does it manage?&rdquo; is an incomplete question. It has to be, &ldquo;How many, if the first word is to be there after one second?&rdquo;</p>
<h3>Opening another till takes time</h3>
<p>If the queue grows, a second card should start. But first a machine has to be found, then 16 or 140 gigabytes have to be loaded, then it warms up. This takes minutes. The people in the queue have gone by then.</p>
<p>So always leave one more running than is needed at the moment. Open according to the length of the queue, and not according to how busy the processor is, since that has nearly nothing to do here. And for work that nobody is waiting for, summaries for tomorrow for instance, take the night. That is when your kiln is empty anyway, and you fill it.</p>
{lab('Load test a model server', 'Serve a 1.5B model with vLLM on a cloud GPU. Write a small script that sends 1, 8, 32 and 64 requests at the same time. Record time to first token, tokens per second per user and total tokens per second. Plot them, and compute the cost per million tokens from your GPU’s hourly price at each load.')}
<h3>Looking again after three months</h3>
<p>Prices fall here, on both sides. What was right in spring can be wrong in autumn. So put a date in the calendar, calculate what a million tokens really cost you last month, all in, with the person and the reserve, and lay the price list of two providers next to it. Some went back to the workshop in the village after a year and were happy with it. This is no defeat.</p>
<h3>What happens if one falls over</h3>
<p>Three cards are running, and one of them stops. The other two now get half as much again. If they were at 90% before, they fall over as well, one after the other, like people on an icy slope who hold on to each other.</p>
<p>This is why there is a reserve. It is not there for good days. Calculate it like this: can the rest manage it if one is missing? With three cards each may be at two thirds at most. And try it out. Switch one off on a quiet morning and watch. Whoever does this for the first time in an emergency learns it with an audience.</p>
''', kw=['capacity planning', 'autoscaling', 'queue length', 'warm replicas', 'cold start', 'API gateway', 'load testing', 'cost per million tokens'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Serving = model behind an API. GPUs cost the same busy or idle.</p>',
    '<p>Prefill and decode, KV cache size, vllm serve, a curl call.</p>',
    '<p>Continuous batching, PagedAttention, tensor parallelism, load tests, capacity planning.</p>',
    '<p>Speculative decoding, prefix caching, multi LoRA fleets, Kubernetes autoscaling, cost per token engineering.</p>')}
{grow('Understand serving.', 'Run a model server.', 'Run an inference platform.')}
<h3>A second example: the night laundry in Osaka</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Ogawa has a laundry with four large machines. For a long time he took small orders just as they came. A restaurant brings 20 tablecloths, he fills a machine, starts it. Another brings a single wedding dress. Second machine. In the evening he has worked for 14 hours and looks at the water bill.</p>
<p>His niece Emi works with him in the summer. She draws small squares on a sheet, one row for each machine, one box for each quarter of an hour. She colours in when it was full. There is a lot of white. &ldquo;You wash air,&rdquo; she says.</p>
<p>They begin to collect. But then the restaurants complain, because they have to wait until the machine is full. He tries it with a clock: at the latest after half an hour it starts, full or not. This suits everybody.</p>
<p>Then he buys a different kind of machine, a long tunnel with chambers. Laundry goes in at the front and comes out at the back, and whenever a chamber gets free the next load moves up. A small one never waits for a large one again. On Emi&rsquo;s sheet there is hardly any white left.</p>
<p>The space gives him trouble. For each customer he has kept a whole shelf free, for the largest order they had ever had. The doctor&rsquo;s practice has a shelf of three metres for eight coats. Emi buys 200 equal boxes. Each customer gets as many as they need just now, wherever there is one free, and a list on the wall says who has which. Suddenly there is space for twice as many customers.</p>
<p>What is slow is ironing. An old lady, Mrs Hara, looks at each fold. A helper now folds everything beforehand as he thinks is right. Mrs Hara glances at it. Four out of five she passes on. With the fifth she shakes her head and does it herself. &ldquo;Is it still your work, then?&rdquo; asks Emi. &ldquo;Of course. Nothing goes out that I have not looked at.&rdquo;</p>
<p>In December a hotel wants 3,000 sheets a week. Mr Ogawa is about to order a second tunnel. Emi asks when the sheets are needed. &ldquo;By morning.&rdquo; At night the tunnel stands still.</p>
<p>One day a man with a calculator comes and offers to do all the washing for him, for so much per kilo. Mr Ogawa works it out honestly, with the water, the electricity, Mrs Hara and his own nights. In the busy months he is cheaper himself. In February the man is. He gives him February.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We rent a graphics card, and then the tokens are free.&rdquo; They are free in the way in which the water is free when you have bought a well. The hours in which nobody asks anything cost just as much as the full ones. A card for 2 dollars an hour is 1,460 dollars a month. For this you get an enormous amount from a provider with small models. First find out how full your kiln would be. Then buy it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Watch a lift or a bus for ten minutes and draw Emi&rsquo;s sheet. How many places were there, and how many of them were taken? What would have to be changed so that there is less white, and who would have to wait longer for it?</p>
<p>Then calculate: a card costs 3 dollars an hour and manages 2,000 tokens a second. What does a million cost? You should get about 42 cents. And if it only has something to do for a quarter of the time: 1.67.</p>
{recap([
    '<b>Why</b>: privacy, custom models, volume and control. A GPU costs the same busy or idle, so keep it busy.',
    '<b>Inside</b>: prefill (compute bound, first token) and decode (bandwidth bound, streaming). KV cache = 2 &times; layers &times; KV heads &times; head size &times; bytes &times; tokens.',
    '<b>Speed ups</b>: continuous batching (Orca), PagedAttention (vLLM, up to 24 times throughput), speculative decoding, prefix caching.',
    '<b>Deploy</b>: vllm serve or the vllm/vllm-openai image on port 8000, tensor parallelism, SGLang, TensorRT-LLM, llama.cpp.',
    '<b>Scale</b>: plan from peak load, autoscale on queues, warm replicas, gateway, compare cost per million tokens.'],
    'Production 2.2: real world case studies of GenAI in action.')}
{files('Two tasks: KV cache size and self hosted cost per million tokens.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why might a hospital serve a model itself?', ['It is always cheaper', 'Patient data must stay inside its own network', 'APIs are illegal', 'For fun'], 1, 'Privacy.', 'Self hosting keeps data in house.')
K.quiz('e', 'The KV cache stores', ['Model weights', 'Keys and values of earlier tokens, so they are not recomputed', 'User passwords', 'Images'], 1, 'Saved attention work.', 'It grows with tokens and users.')
K.quiz('e', 'vLLM is', ['A GPU', 'An open source LLM inference server', 'A model', 'A language'], 1, 'Server.', 'Known for PagedAttention.')
K.quiz('m', 'Decode speed is limited mostly by', ['Screen size', 'Memory bandwidth', 'Disk space', 'Keyboard'], 1, 'Reading weights.', 'Prefill is limited by compute.')
K.quiz('m', 'Continuous batching', ['Waits for the whole batch to finish', 'Fills a slot with a new request as soon as one finishes', 'Uses one request at a time', 'Turns off the GPU'], 1, 'No idle slots.', 'From the Orca paper, 2022.')
K.quiz('m', 'PagedAttention stores the KV cache', ['On disk', 'In small fixed blocks, like memory pages, to cut waste', 'In the prompt', 'Nowhere'], 1, 'Blocks.', 'More users fit per GPU.')
K.quiz('m', 'Time to first token mostly depends on', ['Decode', 'Prefill of the prompt', 'The logo', 'Disk'], 1, 'Reading the prompt.', 'Long prompts delay the first token.')
K.quiz('h', 'Speculative decoding', ['Changes the answers randomly', 'Lets a small model guess tokens that the big model verifies, keeping the same output distribution', 'Skips safety', 'Needs no big model'], 1, 'Draft and verify.', '2 to 3 times faster in reported results.')
K.quiz('h', 'Tensor parallelism is used to', ['Speed up the disk', 'Split each layer of a large model across several GPUs', 'Add more users', 'Translate text'], 1, 'Split layers.', '--tensor-parallel-size in vLLM.')
K.quiz('h', 'Why keep warm replicas for live chat traffic?', ['They are free', 'Loading a large model takes time, so scaling from zero adds long delays', 'They improve answers', 'No reason'], 1, 'Cold starts.', 'Scale to zero only for batch work.')
K.quiz('x', 'Interview: serve an 8B model to 200 concurrent users with 4,000 token contexts. What do you size?', ['Only the weights', 'Weights plus KV cache (about 128 KB per token here, so about 100 GB for all contexts), choose GPUs and quantization, continuous batching, load test, autoscale with spare room', 'Nothing', 'Only CPU'], 1, 'KV cache dominates.', '200 &times; 4,000 &times; 128 KB is about 100 GB.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A GPU costs 2 dollars per hour. How much per day if always on?', '48', 'Times 24.', ['2 dollars per hour.', '24 hours.', eq('48 dollars')], check=48)
K.calc('m', 'KV bytes per token for 32 layers, 8 KV heads, head size 128, 2 bytes per value?', '131072', '2 &times; layers &times; heads &times; size &times; bytes.', ['2 &times; 32 = 64.', '64 &times; 8 &times; 128 = 65,536.', eq('65,536 &times; 2 = 131,072 bytes')], check=131072)
K.calc('m', 'How many GiB of KV cache for 8,192 tokens at 131,072 bytes each? (1 GiB = 2<sup>30</sup> bytes)', '1', 'Bytes over 2<sup>30</sup>.', ['131,072 = 2<sup>17</sup>.', '8,192 = 2<sup>13</sup>.', eq('2<sup>30</sup> bytes = 1 GiB')], check=1)
K.calc('e', 'A server makes 1,500 tokens per second. How many tokens per hour?', '5400000', 'Times 3,600.', ['1,500 per second.', '3,600 seconds per hour.', eq('5,400,000 tokens')], check=5400000)
K.calc('h', 'At 2 dollars per hour and 5,400,000 tokens per hour, cost per million tokens in dollars? Give 3 decimals.', '0.37', 'Price over millions of tokens.', ['5.4 million tokens per hour.', '2 / 5.4.', eq('0.370 dollars')], check=0.37)
K.calc('h', 'Peak load is 9,000 tokens per second. Each GPU gives 1,500 at your latency target. With 30 percent spare, how many GPUs? Round up.', '8', 'Needed, then spare, then round up.', ['9,000 / 1,500 = 6 GPUs.', '6 &times; 1.3 = 7.8.', eq('8 GPUs')], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('kvbytes', 'e', 'KV cache size',
         '<p>Write <code>kvbytes(layers, kv_heads, head_dim, bytes_per, tokens)</code> that returns 2 &times; layers &times; kv_heads &times; head_dim &times; bytes_per &times; tokens.</p>',
         '''
def kvbytes(layers, kv_heads, head_dim, bytes_per, tokens):
    # your code here
    pass
''', [('kvbytes(32, 8, 128, 2, 1)', 131072), ('kvbytes(32, 8, 128, 2, 8192)', 1073741824), ('kvbytes(80, 8, 128, 1, 1000)', 163840000)],
         '''
def kvbytes(layers, kv_heads, head_dim, bytes_per, tokens):
    return 2 * layers * kv_heads * head_dim * bytes_per * tokens
''', 'The 2 is for keys and values.', '<p>With grouped query attention, kv_heads is smaller than the number of query heads, which shrinks the cache.</p>')
K.assign('permillion', 'm', 'Cost per million tokens',
         '<p>Write <code>permillion(dollars_per_hour, tokens_per_second)</code> that returns the dollars per million tokens, rounded to 3 decimals. Return None if tokens_per_second is 0.</p>',
         '''
def permillion(dollars_per_hour, tokens_per_second):
    # your code here
    pass
''', [('permillion(2.0, 1500)', 0.37), ('permillion(2.0, 60)', 9.259), ('permillion(2.0, 0)', None)],
         '''
def permillion(dollars_per_hour, tokens_per_second):
    if tokens_per_second == 0:
        return None
    return round(dollars_per_hour / (tokens_per_second * 3600) * 1_000_000, 3)
''', 'Tokens per hour is tokens per second times 3,600.', '<p>Throughput depends on batch size, so measure it under realistic load.</p>')

K.must('Why serve', 'Privacy, custom models, high volume cost, control. GPUs cost the same busy or idle, so serving is about keeping them busy.')
K.must('Inside', 'Prefill is compute bound and sets time to first token. Decode is bandwidth bound and sets streaming speed. KV cache = 2 &times; layers &times; KV heads &times; head size &times; bytes &times; tokens.')
K.must('Speed ups', 'Continuous batching (Orca 2022), PagedAttention (vLLM 2023, up to 24 times throughput), speculative decoding (2023, same output distribution), prefix caching, quantization.')
K.must('Deploy', 'vllm serve model on port 8000, vllm/vllm-openai Docker image, tensor parallelism, SGLang, TensorRT-LLM, llama.cpp, KServe.')
K.must('Scale', 'Plan from peak load and measured throughput plus spare, autoscale on queues, warm replicas, gateway, compare cost per million tokens.')

T = K.topic(
    slug='ga-serve', topic='ga-serve', step=(2, 'Shipping and growing', 'ga-q2', 'Serving models at scale, learning from real case studies, and building a career in GenAI.', 'Production LLM systems'),
    title='Serving LLMs at scale', short='Serving LLMs', badge='2.1', minutes=55,
    lead='When to self host, prefill and decode, the KV cache, continuous batching, PagedAttention and speculative decoding, deploying with vLLM, and planning capacity and cost.',
    desc='LLM serving, inference, self hosting, prefill, decode, KV cache, time to first token, continuous batching, Orca, PagedAttention, vLLM, speculative decoding, tensor parallelism, SGLang, TensorRT-LLM, llama.cpp, KServe, autoscaling, capacity planning, cost per million tokens',
    summary='How LLM inference works on GPUs and how to serve models efficiently.',
    keywords=['vLLM', 'KV cache', 'continuous batching', 'speculative decoding', 'LLM serving'],
    recap='<p>Serving is the craft of keeping expensive GPUs busy with many users while the KV cache, batching and scaling stay under control.</p>',
    added='2026-12-02')
