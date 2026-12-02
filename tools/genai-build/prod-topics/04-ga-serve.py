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
{talk('Using a provider’s API is the easiest way to run an LLM app. Some teams serve open models on their own GPUs instead: when data must not leave their network, when they fine tuned their own model, when volume is so high that renting GPUs is cheaper than paying per token, or when they need full control of speed and versions. Self hosting brings new work: choosing GPUs, fitting the model and its memory, keeping the GPU busy, scaling up and down, and keeping it secure. The key idea is that a GPU costs the same per hour whether it is busy or idle, so the whole craft of serving is about keeping it busy.')}
{wwh('LLM serving is running a model behind an API so many users can send requests at once.',
     'For privacy, custom models, high volume cost savings and control over speed.',
     'An inference server such as vLLM loads the weights onto GPUs, batches many requests together, manages the KV cache and exposes an HTTP API.')}
{versus('Provider API', 'Self hosted serving', [
    ['Start up work', 'An API key', 'GPUs, server, scaling, monitoring'],
    ['Cost shape', 'Pay per token', 'Pay per GPU hour, busy or not'],
    ['Models', 'The provider’s models', 'Any open or fine tuned model'],
    ['Data', 'Goes to the provider', 'Stays in your network']])}
{run('cost')}
''', kw=['LLM serving', 'self hosting', 'inference server', 'GPU cost', 'build versus buy'])

K.lesson('inside', 'Inside inference: prefill, decode and the KV cache', f'''
{talk('Answering a request has two phases. In prefill, the model reads the whole prompt at once. This is heavy maths, and the GPU is good at it. In decode, it writes the answer one token at a time, and each token needs all the weights read from memory again, so memory speed sets the pace. To avoid redoing work, the model keeps the key and value vectors of every earlier token in every layer. This is the KV cache. It grows with every token and every user. For a Llama 3 8B shaped model it is 128 kilobytes per token, so one user with 8,000 tokens needs about 1 gigabyte, and 16 such users need 16 gigabytes on top of the weights. Long contexts and many users are mostly a KV cache memory problem.')}
{run('kv')}
{eq('KV bytes = 2 &times; layers &times; KV heads &times; head size &times; bytes per value &times; tokens')}
{table(['Phase', 'What happens', 'Limited by', 'Users feel it as'], [
    ['Prefill', 'Reads the whole prompt in parallel', 'GPU compute', 'Time to first token'],
    ['Decode', 'Writes one token at a time', 'Memory bandwidth', 'Tokens per second while streaming']])}
{see('genai', 'ga-transformer', 'Attention and the KV cache', 'Foundations 1.4 explains the keys and values that the cache stores.')}
''', kw=['prefill', 'decode', 'KV cache', 'time to first token', 'memory bandwidth', 'grouped query attention', 'context length'])

K.lesson('batch', 'Batching, PagedAttention and speculative decoding', f'''
{talk('A GPU can work on many requests at the same time for almost the same cost as one, so servers batch them. With static batching, a batch starts together and the next batch waits until the longest request finishes, which leaves slots idle. Continuous batching, from the Orca paper in 2022, adds a new request into any slot the moment one finishes. vLLM, from Berkeley in 2023, added PagedAttention: it stores the KV cache in small fixed blocks, like pages of computer memory, so very little memory is wasted and more users fit at once. Its launch post reported up to 24 times the throughput of plain Hugging Face Transformers. Speculative decoding speeds up each user: a small draft model guesses a few tokens and the big model checks them all in one pass, keeping the correct ones, with exactly the same final output distribution.')}
{viz('gabatch')}
{run('spec')}
{table(['Technique', 'What it improves', 'Source'], [
    ['Continuous batching', 'GPU stays busy, higher throughput', 'Orca, 2022'],
    ['PagedAttention', 'Less KV cache waste, more users per GPU', 'vLLM, 2023'],
    ['Speculative decoding', 'Faster tokens for each user', 'Leviathan and Chen, 2023'],
    ['Quantization', 'Smaller weights and KV cache', 'Tune 2.1'],
    ['Prefix caching', 'Reuse KV cache of shared prompt starts', 'vLLM and SGLang']])}
''', kw=['batching', 'static batching', 'continuous batching', 'Orca', 'PagedAttention', 'vLLM', 'throughput', 'speculative decoding', 'draft model', 'prefix caching'])

K.lesson('deploy', 'Deploy a model with vLLM', f'''
{talk('vLLM is one of the most used open source inference servers. One command downloads a model from Hugging Face and starts an HTTP server on port 8000 that speaks the widely used chat completions format, so existing client code can point at it. The official Docker image does the same in a container, which is how teams deploy it on Kubernetes. For models too big for one GPU, tensor parallelism splits each layer across several GPUs. Other servers include SGLang, NVIDIA TensorRT-LLM, and llama.cpp for CPUs and small machines.')}
{setup('Serve a model with vLLM', [
    ['GPU', 'A Linux machine or cloud VM with an NVIDIA GPU of at least 16 GB, such as an L4 or A10.'],
    ['Install', '<code>pip install vllm</code> in a fresh virtual environment.'],
    ['Serve', '<code>vllm serve Qwen/Qwen2.5-1.5B-Instruct</code> and wait for “Application startup complete”.'],
    ['Call it', 'Run the curl command below from another terminal.'],
    ['Container', 'Or use the Docker command below. Add <code>--tensor-parallel-size 2</code> to split a big model over 2 GPUs.']])}
{api('call.sh', CURL, {1: 'vLLM’s server listens on port 8000.', 4: 'The model name the server loaded.', 6: 'A cap on the answer length.'}, lang='bash')}
{api('docker.sh', DOCKER, {1: 'Give the container the GPUs and open port 8000.', 2: 'Reuse downloaded models between runs.', 3: 'The official vLLM server image.', 5: 'Limit context length to save KV cache memory.'}, lang='bash')}
{stack([
    ['vLLM', 'PagedAttention, continuous batching, many models', 'The default open source choice'],
    ['SGLang', 'Fast serving with prefix reuse and structured output', 'Agent and multi call workloads'],
    ['TensorRT-LLM', 'NVIDIA optimised engines', 'Highest speed on NVIDIA GPUs'],
    ['llama.cpp server', 'GGUF models on CPU, Mac or small GPUs', 'Edge devices and laptops'],
    ['KServe on Kubernetes', 'Model serving with autoscaling', 'Company platforms']])}
''', kw=['vLLM', 'vllm serve', 'OpenAI compatible API', 'Docker', 'tensor parallelism', 'SGLang', 'TensorRT-LLM', 'llama.cpp server', 'KServe', 'Kubernetes'])

K.lesson('scale', 'Scaling, cost and reliability', f'''
{talk('Plan capacity from real traffic: requests per second at peak, prompt and answer lengths, and the latency you promise. Measure your server’s throughput at that latency, then work out how many GPUs you need, with spare room. Scale on queue length or GPU use, not just CPU. Loading a large model takes time, so keep warm replicas instead of scaling to zero for live traffic. Put an API gateway in front for authentication, rate limits and logging, and keep the server off the public internet. Compare your cost per million tokens with provider prices regularly, because both GPU prices and API prices change.')}
{steps('Capacity planning', [
    'Measure peak requests per second and average tokens in and out.',
    'Benchmark tokens per second on your GPU at your latency target.',
    'GPUs needed = peak load / per GPU throughput, plus 30 percent spare.',
    'Set autoscaling on queue length, with warm replicas.',
    'Add a gateway with auth, rate limits and logs.',
    'Recheck cost per million tokens against APIs every quarter.'])}
{lab('Load test a model server', 'Serve a 1.5B model with vLLM on a cloud GPU. Write a small script that sends 1, 8, 32 and 64 requests at the same time. Record time to first token, tokens per second per user and total tokens per second. Plot them, and compute the cost per million tokens from your GPU’s hourly price at each load.')}
''', kw=['capacity planning', 'autoscaling', 'queue length', 'warm replicas', 'cold start', 'API gateway', 'load testing', 'cost per million tokens'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows self hosting trades per token fees for GPU hours. A student serves a model with vLLM and calls it. A professional sizes KV cache and GPUs, tunes batching and load tests. An expert runs multi GPU, multi model fleets with speculative decoding, prefix caching, autoscaling and cost controls.')}
{ladder(
    '<p>Serving = model behind an API. GPUs cost the same busy or idle.</p>',
    '<p>Prefill and decode, KV cache size, vllm serve, a curl call.</p>',
    '<p>Continuous batching, PagedAttention, tensor parallelism, load tests, capacity planning.</p>',
    '<p>Speculative decoding, prefix caching, multi LoRA fleets, Kubernetes autoscaling, cost per token engineering.</p>')}
{grow('Understand serving.', 'Run a model server.', 'Run an inference platform.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
