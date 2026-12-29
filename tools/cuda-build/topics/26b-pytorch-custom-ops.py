# Chapter 11.4: CUDA and Triton kernels inside PyTorch. Added in the Dec 2026 gap round.
# Sources (checked December 2026):
#   PyTorch custom operators tutorials (docs build 2.16): python_custom_ops.html, python_custom_ops_functional.html
#     (@torch.library.custom_op("lib::name", mutates_args=()), @op.register_fake returning torch.empty_like,
#     torch.library.opcheck(op, args)), cpp_custom_ops.html (TORCH_LIBRARY m.def schema, TORCH_LIBRARY_IMPL(..., CUDA, m),
#     TORCH_CHECK, data_ptr<float>(), launch on at::cuda::getCurrentCUDAStream(), register_fake from Python,
#     torch.ops.extension_cpp.mymuladd, CUDAExtension for .cu files, load_inline as the just in time route)
#   torch.utils.cpp_extension docs (load_inline(name, cpp_sources, cuda_sources=None, functions=None, extra_cuda_cflags=None,
#     ...), no bindings are generated for cuda_sources alone, so declare a wrapper in cpp_sources)
#   PyTorch recipe "Using user defined Triton kernels with torch.compile" (needs 2.3 or later, add_kernel with
#     tl.program_id, tl.arange, mask, grid lambda with triton.cdiv, torch.library.triton_op and wrap_triton added in 2.6,
#     register_autograd(backward, setup_context=...))
#   Triton tutorials on triton-lang.org: 01 vector add, 02 fused softmax (naive reads 5MN + 2M and writes 3MN + 2M
#     elements, fused reads and writes MN once, about 4 times, BLOCK_SIZE = triton.next_power_of_2(n_cols),
#     other=-float('inf'))
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local
from cudakit import cu, sh

K = Kit()

KERNEL = r'''
#include <cstdio>

__global__ void vadd_kernel(const float *a, const float *b, float *out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) out[i] = a[i] + b[i];
}

// The launcher PyTorch will call. It gets raw pointers and the stream to use.
void vadd_launch(const float *a, const float *b, float *out, int n, cudaStream_t s) {
    int threads = 256, blocks = (n + threads - 1) / threads;
    vadd_kernel<<<blocks, threads, 0, s>>>(a, b, out, n);
}

int main() {
    const int n = 1000;
    float *a, *b, *c;
    cudaMalloc(&a, n * sizeof(float)); cudaMalloc(&b, n * sizeof(float)); cudaMalloc(&c, n * sizeof(float));
    vadd_launch(a, b, c, n, 0);
    printf("%s\n", cudaGetErrorString(cudaDeviceSynchronize()));
    return 0;
}
'''

WRAP = r'''
#include <torch/extension.h>
#include <ATen/cuda/CUDAContext.h>

void vadd_launch(const float *a, const float *b, float *out, int n, cudaStream_t s);

torch::Tensor vadd(torch::Tensor a, torch::Tensor b) {
    TORCH_CHECK(a.is_cuda() && b.is_cuda(), "inputs must be on the GPU");
    TORCH_CHECK(a.sizes() == b.sizes(), "shapes must match");
    TORCH_CHECK(a.dtype() == torch::kFloat, "float32 only");
    auto ac = a.contiguous(), bc = b.contiguous();
    auto out = torch::empty_like(ac);
    vadd_launch(ac.data_ptr<float>(), bc.data_ptr<float>(), out.data_ptr<float>(),
                (int)ac.numel(), at::cuda::getCurrentCUDAStream());
    return out;
}
'''

LOADINLINE = r'''
import torch
from torch.utils.cpp_extension import load_inline

cuda_src = r"""
__global__ void vadd_kernel(const float *a, const float *b, float *out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) out[i] = a[i] + b[i];
}
torch::Tensor vadd(torch::Tensor a, torch::Tensor b) {
    TORCH_CHECK(a.is_cuda() && a.sizes() == b.sizes() && a.dtype() == torch::kFloat);
    auto ac = a.contiguous(), bc = b.contiguous();
    auto out = torch::empty_like(ac);
    int n = ac.numel(), t = 256;
    vadd_kernel<<<(n + t - 1) / t, t, 0, at::cuda::getCurrentCUDAStream()>>>(
        ac.data_ptr<float>(), bc.data_ptr<float>(), out.data_ptr<float>(), n);
    return out;
}
"""
cpp_src = "torch::Tensor vadd(torch::Tensor a, torch::Tensor b);"   # the declaration bindings are made from

ext = load_inline(name="vadd_ext", cpp_sources=cpp_src, cuda_sources=cuda_src,
                  functions=["vadd"], extra_cuda_cflags=["-O3"], verbose=True)

x = torch.randn(1_000_000, device="cuda")
y = torch.randn(1_000_000, device="cuda")
print(torch.allclose(ext.vadd(x, y), x + y))     # True
'''

CUSTOMOP = r'''
import torch

# 1. Name and schema. mutates_args=() promises the op changes none of its inputs.
@torch.library.custom_op("mylib::vadd", mutates_args=())
def vadd(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    return ext.vadd(a, b)                  # the load_inline extension from the last lesson

# 2. The fake kernel: shape, dtype and device of the output, no real work.
@vadd.register_fake
def _(a, b):
    torch._check(a.shape == b.shape)
    return torch.empty_like(a)

# 3. The gradient, so it can be trained through.
def setup_context(ctx, inputs, output):
    pass                                   # an add needs nothing saved

def backward(ctx, grad):
    return grad, grad                      # d(a + b)/da = d(a + b)/db = 1

vadd.register_autograd(backward, setup_context=setup_context)

# 4. Test every registration at once.
x = torch.randn(1000, device="cuda", requires_grad=True)
y = torch.randn(1000, device="cuda", requires_grad=True)
torch.library.opcheck(vadd, (x, y))       # raises an error if something is wrong

# 5. Use it inside a compiled model, with no graph break.
@torch.compile(fullgraph=True)
def f(x, y):
    return torch.relu(vadd(x, y)) * 2
print(f(x, y).sum())
'''

TRITONADD = r'''
import torch
import triton
import triton.language as tl

@triton.jit
def add_kernel(x_ptr, y_ptr, out_ptr, n_elements, BLOCK_SIZE: tl.constexpr):
    pid = tl.program_id(axis=0)                       # which block this program handles
    offsets = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = offsets < n_elements                       # switch off lanes past the end
    x = tl.load(x_ptr + offsets, mask=mask)
    y = tl.load(y_ptr + offsets, mask=mask)
    tl.store(out_ptr + offsets, x + y, mask=mask)

def add(x, y):
    out = torch.empty_like(x)
    n = out.numel()
    grid = lambda meta: (triton.cdiv(n, meta["BLOCK_SIZE"]),)   # number of programs
    add_kernel[grid](x, y, out, n, BLOCK_SIZE=1024)
    return out

x = torch.rand(98432, device="cuda")
y = torch.rand(98432, device="cuda")
print(torch.max(torch.abs(add(x, y) - (x + y))))  # 0
'''

TRITONSOFTMAX = r'''
import torch
import triton
import triton.language as tl

@triton.jit
def softmax_kernel(out_ptr, in_ptr, in_stride, out_stride, n_cols, BLOCK_SIZE: tl.constexpr):
    row = tl.program_id(0)                            # one program per row
    cols = tl.arange(0, BLOCK_SIZE)
    mask = cols < n_cols
    x = tl.load(in_ptr + row * in_stride + cols, mask=mask, other=-float("inf"))
    x = x - tl.max(x, axis=0)                         # subtract the max for safety
    num = tl.exp(x)                                   # padded lanes give exp(-inf) = 0
    out = num / tl.sum(num, axis=0)
    tl.store(out_ptr + row * out_stride + cols, out, mask=mask)

def softmax(x):
    M, N = x.shape
    out = torch.empty_like(x)
    softmax_kernel[(M,)](out, x, x.stride(0), out.stride(0), N,
                         BLOCK_SIZE=triton.next_power_of_2(N))
    return out

x = torch.randn(1823, 781, device="cuda")
print(torch.allclose(softmax(x), torch.softmax(x, dim=1)))   # True
'''

TRITONOP = r'''
import torch
from torch.library import triton_op, wrap_triton

@triton_op("mylib::tadd", mutates_args={})
def tadd(x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    out = torch.empty_like(x)
    n = out.numel()
    wrap_triton(add_kernel)[(triton.cdiv(n, 1024),)](x, y, out, n, BLOCK_SIZE=1024)
    return out
# torch.compile can now see inside the Triton kernel and place it in its graph.
'''

K.code('tgrid', r'''
# Which elements does each Triton program touch?
n = int(input("Elements n: "))
B = int(input("BLOCK_SIZE (a power of two): "))
programs = (n + B - 1) // B          # triton.cdiv(n, B)
print(f"grid = {programs} programs")
for pid in range(programs):
    offsets = [pid * B + i for i in range(B)]
    mask = [o < n for o in offsets]
    print(f"pid {pid}: offsets {offsets[0]} to {offsets[-1]}, {sum(mask)} of {B} lanes on")
print(f"lanes wasted: {programs * B - n}")
''', stdin='40\n16\n')

K.code('rowsoftmax', r'''
# The Triton softmax kernel for one row, in plain Python
import math
row = [float(v) for v in input("Row values, separated by spaces: ").split()]
n = len(row)
B = 1
while B < n:
    B *= 2                                   # triton.next_power_of_2(n)
x = [row[i] if i < n else -math.inf for i in range(B)]   # tl.load with other=-inf
m = max(x)
num = [math.exp(v - m) for v in x]           # padded lanes give exp(-inf) = 0
den = sum(num)
out = [v / den for v in num][:n]             # tl.store with the mask
print(f"n = {n}, BLOCK_SIZE = {B}, max = {m}")
print("softmax:", [round(v, 4) for v in out], "sum", round(sum(out), 6))
''', stdin='1 2 3 4 5\n')

K.code('traffic', r'''
# Memory traffic of softmax: five PyTorch calls against one fused kernel (Triton tutorial count)
M = int(input("Rows M: "))
N = int(input("Columns N: "))
bw = float(input("Memory bandwidth in GB/s: "))
naive = (5 * M * N + 2 * M) + (3 * M * N + 2 * M)   # reads + writes, in elements
fused = 2 * M * N                                   # read once, write once
for name, e in [("five calls", naive), ("fused kernel", fused)]:
    b = e * 4
    print(f"{name:13s} {e / 1e6:8.2f} M elements  {b / 1e6:8.1f} MB  {b / 1e9 / bw * 1e6:8.1f} us")
print(f"fused is about {naive / fused:.2f} x less traffic")
''', stdin='4096\n1024\n2000\n')

K.lesson('why', 'Why put your own kernel into PyTorch', f'''
<h3>A plug that fits in the wall</h3>
<p>You have built a lamp. It shines beautifully. But so that somebody can use it at home, it needs a plug. And the plug has to be exactly like all the others, otherwise it doesn&rsquo;t fit in the wall. Whoever builds lamps soon learns that the shining is only half of it.</p>
<p>By now you can build kernels. But most of the people who work with networks don&rsquo;t write CUDA. They write PyTorch. They want to call a function, get a result, and also be able to train through it. If your kernel is to be of use to anybody, it needs a plug.</p>
<p>This chapter is about the plug. There are only a few parts to it, and each has a clear purpose.</p>
{table(['Route', 'You write', 'Good for'], [
    ['PyTorch operations only', 'Python', 'Most models. Try this first, then torch.compile.'],
    ['torch.compile', 'nothing new', 'Fuses chains of element wise and reduction ops into generated Triton kernels.'],
    ['A Triton kernel', 'Python with tl.* calls', 'Custom fused kernels without CUDA C++. Block level, the compiler handles threads.'],
    ['A CUDA C++ extension', 'CUDA C++ plus a small wrapper', 'Full control: shared memory, warps, tensor core instructions, existing CUDA code.']])}
<p>Read the table from top to bottom, and stop at the first row that is enough. Often it is the second. A single additional line, <code>torch.compile</code>, and PyTorch puts the steps together for you. Only when there is something that it can&rsquo;t do do you go one row further.</p>
<p>There is a sentence in PyTorch&rsquo;s own instructions that you can take to heart: if you can put it together from what is already there, you don&rsquo;t need your own kernel. That is the screw from the shop again.</p>
{scene('a new dish on a restaurant menu', '<p>A chef invents a new dish. Cooking it once in the kitchen is not enough. It needs a name on the menu, a description so the waiter can tell customers what comes on the plate, and a recipe card so other cooks can make it the same way. A custom op is the same: the kernel is the cooking, the schema is the menu entry, the fake kernel is the description of the plate, and opcheck is the head chef tasting it.</p>')}
{setup('a machine to run this chapter', [
    ('GPU', 'Any NVIDIA GPU with a recent driver, or Google Colab with Runtime, Change runtime type, T4 GPU.'),
    ('PyTorch', '<code>pip install torch</code> with a CUDA build. Check with <code>python -c "import torch; print(torch.__version__, torch.cuda.is_available())"</code>.'),
    ('Triton', 'The Linux PyTorch wheels for CUDA install Triton with them. Check with <code>python -c "import triton; print(triton.__version__)"</code>.'),
    ('Compiler', 'load_inline needs nvcc and a C++ compiler. Colab has both. On your own machine install the CUDA toolkit and check <code>nvcc --version</code>.')])}
<p>You don&rsquo;t need a machine of your own for this chapter. In Colab you are lent a card for nothing, and everything that you need is already installed there. The first time, set the runtime to GPU and check with the second line whether it really is there. It is annoying to find out after an hour that you have been calculating on the CPU.</p>
''', kw=['PyTorch', 'custom op', 'extension', 'Triton', 'torch.compile', 'schema', 'fake kernel', 'opcheck'])

K.lesson('inline', 'A CUDA kernel called from PyTorch', f'''
<h3>A tensor is an address with a label</h3>
<p>What is a tensor on the card actually? Behind the friendly name is an address in the card&rsquo;s memory, and a label: this many rows, this many columns, this kind of number, and how far it is from one row to the next. That is all.</p>
<p>Your kernel wants an address and a length. So the bridge between the two is short.</p>
{cu('vadd.cu', KERNEL, {
    3: 'An ordinary kernel. PyTorch does not change how kernels are written.',
    9: 'The launcher takes a stream, so the kernel runs in order with the other PyTorch work.',
    10: 'Grid size by ceiling division, as in chapter 2.1.'},
    out='no error')}
<p>The kernel is one that you could write in your sleep by now. Two lists are added. The only thing to notice is line 9. The launching function takes a queue along with it. In chapter 7.2 you learned what queues are for. Here it becomes important.</p>
{cu('vadd_torch.cpp', WRAP, {
    2: 'Gives at::cuda::getCurrentCUDAStream, the stream PyTorch is using right now.',
    7: 'TORCH_CHECK raises a normal Python error with your message if the condition fails. Never let a wrong tensor reach the kernel.',
    10: 'contiguous() makes sure the elements sit one after the other, as the kernel assumes. It copies only if needed.',
    11: 'Allocate the output through PyTorch, so its caching allocator manages the memory.',
    12: 'data_ptr<float>() is the raw GPU pointer. Launch on the current stream, not on stream 0.'},
    check=False)}
<p>This is the bridge, and it does four things.</p>
<ul><li>It checks (line 7). Are the two equally long, are they on the card, is it the right kind of number? If not, a normal Python error message comes. The kernel can&rsquo;t check that. It would simply calculate with rubbish.</li><li>It makes sure that the numbers really lie one after another (line 10). A tensor can also be a view, every second column of a larger table for instance. Then there are gaps in between that your kernel knows nothing about.</li><li>It asks PyTorch for the memory for the result (line 11). Not <code>cudaMalloc</code>. PyTorch has its crates behind the market stall, you remember.</li><li>It starts the kernel in the queue that PyTorch is using at the moment (line 12).</li></ul>
<p>Look at the first of the four points once more, because people like to leave it out. A tensor can live on the CPU without you noticing. If somebody forgets the <code>.cuda()</code> and hands it to your function, then the kernel is given an address in the wrong memory. With luck it crashes straight away. With the check it says in plain words which condition wasn&rsquo;t met. Whoever writes such a sentence saves somebody else an evening, and usually this somebody else is themselves half a year later.</p>
{note('Launching on stream 0 instead of the current PyTorch stream is a classic bug. It works in simple tests and breaks when PyTorch runs work on another stream, for example inside CUDA graphs or with data loading streams.', 'warn')}
<p>This last one is the mistake that costs people the most nerves. If you take the default queue instead of the current one, everything works in the test. PyTorch usually uses the default itself. Then somebody uses your function in a program with several queues, and your kernel starts before its input has been calculated. The result is wrong now and then. You know from chapter 8.1 what that is called.</p>
{local('load_inline: compile and call a CUDA kernel from Python', LOADINLINE, 'python', 'Run it in Colab with a GPU runtime. The first run compiles for a minute and prints the nvcc command because of verbose=True. Later runs reuse the build.')}
<p>The quickest way to try all of this out is <code>load_inline</code>. You put both texts into it as strings, it translates them, and gives you back something that you can call from Python. The first time it takes a minute. For a real project you put the texts in files and build them beforehand, so that not everybody who uses your function needs a compiler.</p>
''', kw=['load_inline', 'cpp_extension', 'CUDAExtension', 'TORCH_CHECK', 'data_ptr', 'getCurrentCUDAStream', 'contiguous', 'TORCH_LIBRARY', 'torch.ops'])

K.lesson('customop', 'custom_op, register_fake and opcheck', f'''
<h3>What&rsquo;s in the parcel, without opening it</h3>
<p>At the post office somebody weighs parcels, measures them and works out which van they fit in. For this they don&rsquo;t have to open any. The label is enough: 40 by 30 by 20, 5 kilos.</p>
<p><code>torch.compile</code> works exactly like this. Before anything is calculated, it plans. Which steps are there, how large are the results in between, what can be put together? For this it doesn&rsquo;t need a single real number. But it must be able to find out from every function: if I give you something of this shape, what shape comes out?</p>
<p>For your own function it doesn&rsquo;t know. So you have to tell it. That is what the fake kernel is for. It is given labels and returns a label. It doesn&rsquo;t calculate anything.</p>
{viz('opdispatch')}
<p>Go through the three situations. In a normal call your real kernel is asked. When it is being compiled, the fake one is asked instead, and nothing happens on the card at all. In the backward pass a third one is asked. One name, three doors.</p>
{local('Make the extension a real PyTorch op', CUSTOMOP, 'python', 'Run after the load_inline cell, so ext exists. opcheck prints nothing when all is well.')}
{steps('What each part is for', [
    '<b>custom_op("mylib::vadd", mutates_args=())</b>: the name (library::op) and the promise that no input is changed. The type hints become the schema.',
    '<b>register_fake</b>: a fake (meta) kernel that returns an empty tensor of the right shape, dtype and device. torch.compile and torch.export use it to trace without running the real kernel.',
    '<b>register_autograd(backward, setup_context=...)</b>: setup_context saves what backward needs during the forward pass, and backward returns one gradient per input.',
    '<b>torch.library.opcheck(op, args)</b>: runs a set of tests on the op, including that the fake kernel and the real kernel agree and that the registrations are consistent.'])}
<p>Let&rsquo;s go through the parts. The first gives your function a name and a promise: I don&rsquo;t change any of the inputs. The second is the label. The third is the way back when training. The fourth is a test.</p>
{fxs(
    fx('One rule for the fake kernel', 'fake(x).shape = real(x).shape', 'Same for dtype, device and strides. It must not look at the values.', key=True),
    fx('Gradient of an add', '∂(a + b) ÷ ∂a = ∂(a + b) ÷ ∂b = 1', 'So backward returns grad, grad.'))}
<p>What does the test do exactly? It calls your function in all the ways that PyTorch knows, and compares. Does it really leave the inputs alone, as you have promised? Does the fake one report the same shape as the real one? Does it also work when it is being compiled? That is one line for you, and behind it there are half a dozen checks which you would hardly have thought of yourself. Run it every time that you have changed something in the kernel.</p>
<p>The way back needs a word of explanation. When training, the network wants to know: if I had turned this input up a little, how much would the result have changed? With an addition it is simple. If a becomes larger by one, the sum becomes larger by one. The same with b. So both simply get what comes from behind passed on. If your kernel does something more complicated, you have to calculate the derivative once on paper. No tool can do that for you, but the test tells you whether you have done it right.</p>
{note('A fake kernel must never read the data. Under torch.compile there is no data, only shapes. If the output shape depends on the values (for example a nonzero count), the docs describe how to mark it as data dependent.', 'warn')}
<p>And the promise about the inputs is a real promise. If you say that you don&rsquo;t change anything, and then you do write in one after all, the compiler has already planned with it. It may have used the same memory for something else, because you had said it was allowed. The mistake then appears in a completely different place.</p>
''', kw=['torch.library', 'custom_op', 'mutates_args', 'register_fake', 'fake tensor', 'register_autograd', 'setup_context', 'opcheck', 'schema'])

K.lesson('compile', 'torch.compile writes Triton for you', f'''
<h3>The assistant who combines errands</h3>
<p>You write a list: post office, baker, post office, chemist, baker. A good assistant looks at it for a moment and makes three trips out of it. You haven&rsquo;t changed the list. The assistant has read it before setting off.</p>
<p>Without <code>torch.compile</code> PyTorch sets off straight away for each line. That is practical because you see each result immediately. But it can&rsquo;t combine anything, because it doesn&rsquo;t know what comes next. With <code>torch.compile</code> it reads the whole list first.</p>
{sh('See the Triton code that torch.compile writes', '# run any script that uses torch.compile with this variable set\nTORCH_LOGS="output_code" python my_model.py\n# the log shows the generated Python file with @triton.jit kernels in it')}
<p>With this one variable you can look over its shoulder. It writes out the Python file that it has produced, and in it are Triton kernels, readable with comments. It is a wonderful textbook. You see how somebody else solves your problem.</p>
{viz('softmaxfuse')}
<p>Softmax is the best example. Written simply there are five steps: find the maximum, subtract it, take the power, add up, divide. Each one fetches the whole table from memory and puts it back. Then choose the fused one. One trip there, one back.</p>
{fxs(
    fx('Naive softmax traffic (Triton tutorial)', 'read 5MN + 2M, write 3MN + 2M', 'M rows, N columns, in elements.', key=True),
    fx('Fused softmax traffic', 'read MN, write MN', 'So the speed up of a memory bound fused kernel is about (8MN + 4M) ÷ 2MN ≈ 4.', key=True))}
{code('traffic')}
<p>You can work out the numbers yourself. A table with 4,096 rows and 1,024 columns has a little over four million entries, 16.8 megabytes at 4 bytes each. The five steps read it five times and write it three times. That is eight times 16.8, so 134. The fused one reads it once and writes it once. Two times 16.8 is 34. The lists in between, one maximum and one sum per row, are so small that they don&rsquo;t show.</p>
<p>134 megabytes against 34, four times less. And since the calculating hardly plays any part here, it is almost four times as fast. You know why from chapter 9.5. There somebody did it by hand. Here the assistant does it by itself.</p>
<h3>When the list is torn in two</h3>
<p>Sometimes there is something on the list that the assistant can&rsquo;t read. A <code>print</code>, a call to an unknown function. Then it does what stands above it, lets you deal with the unreadable line yourself, and goes on below it. This is called a graph break. It isn&rsquo;t a mistake, but nothing can be combined across this tear.</p>
<p>That is why the label from the last lesson is so valuable. With it your function is readable. Without it there is a tear in the middle of the network. If you want to be sure that there isn&rsquo;t one, write <code>fullgraph=True</code>. Then PyTorch complains instead of quietly tearing.</p>
''', kw=['torch.compile', 'TorchInductor', 'Triton', 'fusion', 'TORCH_LOGS', 'output_code', 'graph break', 'fullgraph', 'softmax'])

K.lesson('triton', 'Writing a Triton kernel: vector add and softmax', f'''
<h3>Your own kernel in thirty lines</h3>
<p>You have already met Triton briefly in chapter 11.2. A program doesn&rsquo;t look after one number but after a whole row. Now we write two complete kernels.</p>
{viz('tritonblock')}
<p>40 numbers in rows of 16. The third row only has 8 real ones, and the mask switches off the rest. Then choose n equal to 1. One program, and 15 of its 16 places are empty. This is silly but correct.</p>
{local('Triton vector add (from the Triton tutorial)', TRITONADD, 'python', 'Run in Colab with a GPU runtime. The first call compiles the kernel, later calls are fast.')}
{table(['CUDA', 'Triton'], [
    ['one thread handles one element', 'one program handles BLOCK_SIZE elements'],
    ['blockIdx.x', 'tl.program_id(axis=0)'],
    ['threadIdx.x', 'tl.arange(0, BLOCK_SIZE), a whole vector of offsets'],
    ['if (i &lt; n)', 'mask = offsets &lt; n, passed to tl.load and tl.store'],
    ['&lt;&lt;&lt;blocks, threads&gt;&gt;&gt;', 'kernel[grid](...), grid = (triton.cdiv(n, BLOCK_SIZE),)']])}
{code('tgrid')}
<p>The first kernel is the addition once more. Go through it with the table next to it. Ask for your number, make a row of places, make a mask, load, add, store. Six lines, and there is no superfluous one among them. In the launch, there is only the number of programs, no number of workers. The compiler decides on that.</p>
{local('Triton fused softmax, one row per program', TRITONSOFTMAX, 'python', 'A shortened form of the Triton tutorial kernel. The tutorial version also loops over rows with tl.range and tunes num_warps and num_stages.')}
<p>Before we look at the second kernel, a word on the choice of the length. In the first one BLOCK_SIZE was something that you may choose freely, 256 or 1,024. You try it out and take what is fastest. In the second one you aren&rsquo;t free. The row has to fit in as a whole, because the maximum has to be known before you can go on. With 1,000 columns you therefore take 1,024. With 1,025 you would have to take 2,048, and nearly half of the places would be empty.</p>
<p>The second is the softmax. Each program looks after one row of the table. It loads the entire row at once, finds the maximum, subtracts it, takes the power, adds up, divides, stores. All five steps, and in between nothing goes back to the big memory.</p>
<p>There is a trick in it that is worth understanding. The length of a row has to be a power of two, 8 or 16 or 1,024. If yours has 5 numbers, there are 3 empty places. What do you put there? With an addition it would be a 0. Here it is minus infinity. For the maximum it doesn&rsquo;t matter, because nothing is smaller. And e to the power of minus infinity is 0, so that it doesn&rsquo;t count in the sum either. One number that does no harm in both steps.</p>
{code('rowsoftmax')}
<p>Check it with the output. The largest was 5 and gets 64 percent. Together it is 1. The three empty places have left no trace.</p>
{local('A Triton kernel as a PyTorch op', TRITONOP, 'python', 'Uses add_kernel from the vector add cell. register_autograd works on it the same way as on custom_op.')}
<p>And in the last box your Triton kernel is given the plug from the lesson before last. With one difference: this time PyTorch can also look inside, since it is written in a language that it understands. With a CUDA kernel it sees only a closed box with a label.</p>
''', kw=['Triton', 'triton.jit', 'program_id', 'tl.arange', 'mask', 'tl.load', 'tl.store', 'BLOCK_SIZE', 'next_power_of_2', 'softmax', 'triton_op', 'wrap_triton'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Name, label, way back, test</h3>
{ladder(
    '<p>Your own kernel can be plugged into PyTorch like a new dish on a menu: it needs a name, a description of what comes out, and a taste test.</p>',
    '<p>Check tensors with TORCH_CHECK, pass data_ptr pointers, launch on the current stream, build with load_inline. Wrap it with custom_op, register_fake and register_autograd, and test with opcheck. Write Triton kernels with program_id, arange and masks.</p>',
    '<p>Build ahead of time with CUDAExtension and TORCH_LIBRARY, keep torch.compile free of graph breaks, read the Triton code Inductor writes, fuse your own kernels where the compiler cannot, and autotune Triton block sizes.</p>',
    '<p>Write attention, quantised matmul and mixture of experts kernels as Triton or CUDA ops, make them work with torch.export and AOTInductor, and study how compilers choose fusions and schedules.</p>')}
{deep('Why Triton is block level', '<p>In CUDA you program one thread and the hardware runs them in warps of 32. In Triton you program a block, and the compiler chooses how many warps run it, how values move through shared memory, how loads are coalesced and pipelined, and on newer GPUs which tensor core instructions to use for <code>tl.dot</code>. You trade some control for much shorter kernels. When you need the last few percent, or a feature Triton does not expose, CUDA C++ or CUTLASS (chapter 11.3) is still the way.</p>')}
<h3>A second example: the ski tour in the Aosta Valley</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a side valley of the Aosta Valley, Corrado has discovered a ski tour that nobody else offers. Through a larch wood, over a saddle, past an old shepherds&rsquo; hut. He has been going there with friends for years. Now he would like the booking office in the village to offer it.</p>
<p>Noemi, who runs the office, has a form. &ldquo;What&rsquo;s it called?&rdquo; &ldquo;It hasn&rsquo;t got a name. It&rsquo;s my tour.&rdquo; &ldquo;Without a name I can&rsquo;t put it in the list.&rdquo; So &ldquo;Larch Wood and Saddle&rdquo;. &ldquo;What do people have to bring?&rdquo; Skis with skins, good stamina, at least two people. &ldquo;And if somebody comes with cross-country skis?&rdquo; &ldquo;Then it won&rsquo;t work.&rdquo; &ldquo;Then you&rsquo;ll have to say so at the start,&rdquo; says Noemi, &ldquo;not up on the saddle.&rdquo;</p>
<p>Then she asks how long it takes. &ldquo;It depends,&rdquo; says Corrado. &ldquo;I don&rsquo;t want to know what it&rsquo;s like,&rdquo; says Noemi. &ldquo;I want to know when they&rsquo;ll be back, so that I can plan the bus. I&rsquo;ve never been on any of the tours in this list, and nevertheless I can put together a week out of them.&rdquo; Five hours, start at the church, end at the church. She writes it down. That is all she needs.</p>
<p>&ldquo;And the way back?&rdquo; Corrado hasn&rsquo;t thought about that. With his friends he had always simply gone down somewhere. On the form there is a separate field for it. He draws the descent on the map.</p>
<p>Before it goes in the list, Noemi sends her brother along with him. He compares everything with the form. Start, end, duration, descent. The tour is lovely, only it ends at the sawmill and not at the church. &ldquo;It&rsquo;s almost the same,&rdquo; says Corrado. &ldquo;The bus is waiting at the church,&rdquo; says Noemi.</p>
<p>And one more thing. Corrado wants to set off at nine with his own car. &ldquo;No,&rdquo; says Noemi. &ldquo;You take the bus that everybody takes. Otherwise you&rsquo;ll be up there, and your guests will still be sitting at breakfast.&rdquo; In February the tour is fully booked every day. Hardly any of the guests know that it is new. In the list it looks exactly like all the others.</p>
<h3>A wrong belief: the kernel is the difficult part</h3>
<p>If you have learned to write kernels for forty chapters, it looks like that. But most custom kernels that disappoint people are fast. They fail because of what is around them. A tensor with gaps in it. The wrong queue. A label that promises a different shape from the one that comes out. A way back with the wrong sign, so that the network learns more slowly and nobody knows why. So always plan as much time for the plug as for the lamp. And run the test before you show it to anybody.</p>
<h3>What you should take with you</h3>
<p>First try whether <code>torch.compile</code> is enough. If you need your own kernel, take the address from the tensor, check beforehand, let PyTorch give you the memory and use its current queue. Then give the thing a name, a fake kernel that only returns the shape, a way back for training and a test. Triton spares you the workers and is readable for PyTorch. And avoid tears in the list, because nothing can be combined across them.</p>
<p>Something for today: take a function that you have written and that somebody else is to use. Write on a card for it what goes in, what comes out and when it fails, without saying how it works. If you can&rsquo;t manage it on one card, the function probably does too much.</p>
''', kw=['ladder', 'torch.export', 'AOTInductor', 'autotune', 'tl.dot', 'block level'])

K.quiz('e', 'A PyTorch GPU tensor is, underneath,', ['A Python list', 'A pointer to GPU memory plus shape, strides and dtype', 'A file', 'A CPU array only'], 1, 'data_ptr.', 'That is why a kernel can use it directly.')
K.quiz('e', 'TORCH_CHECK(cond, msg) does what when cond is false?', ['Nothing', 'Raises a Python error with msg', 'Crashes the GPU', 'Prints a warning'], 1, 'Safe failure.', 'Check before launching.')
K.quiz('e', 'In Triton, one program handles', ['One element', 'A block of BLOCK_SIZE elements', 'One warp only', 'The whole tensor'], 1, 'Block level.', 'The compiler spreads it over threads.')
K.quiz('e', 'What stops a Triton program reading past the end of a vector?', ['A barrier', 'The mask passed to tl.load and tl.store', 'Shared memory', 'Nothing'], 1, 'offsets < n.', 'Like if (i < n) in CUDA.')
K.quiz('m', 'load_inline with only cuda_sources and functions=["vadd"] fails to bind vadd. Why?', ['Wrong name', 'Bindings are not made from cuda_sources alone, declare vadd in cpp_sources', 'nvcc is missing always', 'functions must be a dict'], 1, 'Docs.', 'Declare the wrapper in cpp_sources.')
K.quiz('m', 'Why launch on at::cuda::getCurrentCUDAStream() and not stream 0?', ['It is faster always', 'So the kernel runs in order with the PyTorch work around it', 'Stream 0 is forbidden', 'For autograd'], 1, 'Ordering.', 'Wrong streams cause rare races.')
K.quiz('m', 'register_fake gives torch.compile', ['The gradient', 'The output shape, dtype and device without running the kernel', 'A faster kernel', 'A CPU kernel'], 1, 'Fake tensors.', 'No data, only metadata.')
K.quiz('m', 'mutates_args=() promises', ['The op is fast', 'The op changes none of its inputs', 'The op has no outputs', 'The op runs on CPU'], 1, 'Mutation contract.', 'List mutated inputs if any.')
K.quiz('h', 'Naive 5 call softmax reads and writes about how many times the traffic of a fused kernel?', ['1', '2', 'About 4', '10'], 2, '(8MN + 4M) ÷ 2MN.', 'Triton tutorial.')
K.quiz('h', 'BLOCK_SIZE for a softmax row of 781 columns?', ['781', '512', '1024', '800'], 2, 'next_power_of_2.', 'Padded lanes load −∞.')
K.quiz('h', 'A graph break in torch.compile means', ['An error always', 'The graph is split there, and fusion cannot cross it', 'The GPU stops', 'The model is wrong'], 1, 'Untraceable code.', 'fullgraph=True makes it an error.')
K.quiz('x', 'Why load the padded softmax lanes with other=-inf rather than 0?', ['Speed', 'So they do not change the max, and exp turns them into 0 in the sum', 'Triton needs it', 'To save memory'], 1, 'max and exp.', 'A 0 could be bigger than every real value.')

K.calc('e', 'Triton vector add, n = 98432, BLOCK_SIZE = 1024. Programs?', '97', 'cdiv.',
       ['98432 ÷ 1024 = 96.1.', 'Round up.', eq('97 programs')], check=97)
K.calc('e', 'Lanes masked off in that launch?', '896', '97 × 1024 − 98432.',
       ['97 × 1024 = 99328.', '99328 − 98432.', eq('896 lanes')], check=896)
K.calc('e', 'next_power_of_2(781)?', '1024', 'Smallest power of two ≥ 781.',
       ['512 < 781.', '1024 ≥ 781.', eq('1024')], check=1024)
K.calc('m', 'Naive softmax on M = 4096, N = 1024. Elements read, in millions? (two decimals)', '20.98', '5MN + 2M.',
       ['MN = 4,194,304.', '5MN + 2M = 20,979,712.', eq('20.98 M')], check=(5 * 4096 * 1024 + 2 * 4096) / 1e6, tol=0.005)
K.calc('m', 'Elements written, in millions? (two decimals)', '12.59', '3MN + 2M.',
       ['3MN = 12,582,912.', '+ 8192.', eq('12.59 M')], check=(3 * 4096 * 1024 + 2 * 4096) / 1e6, tol=0.005)
K.calc('m', 'Fused traffic in MB at FP32? (one decimal)', '33.6', '2MN × 4 bytes.',
       ['2 × 4,194,304 = 8,388,608 elements.', '× 4 bytes.', eq('33.6 MB')], check=2 * 4096 * 1024 * 4 / 1e6, tol=0.05)
K.calc('m', 'Ratio naive ÷ fused traffic for that size? (three decimals)', '4.002', '(8MN + 4M) ÷ 2MN.',
       ['8MN + 4M = 33,570,816.', '÷ 8,388,608.', eq('4.002')], check=(8 * 4096 * 1024 + 4 * 4096) / (2 * 4096 * 1024), tol=0.0005)
K.calc('m', 'Fused softmax of 33.6 MB at 2000 GB/s, μs? (one decimal)', '16.8', '33.6 MB ÷ 2000 GB/s.',
       ['0.0336 GB ÷ 2000 GB/s.', '= 1.68 × 10⁻⁵ s.', eq('16.8 μs')], check=2 * 4096 * 1024 * 4 / 2000e9 * 1e6, tol=0.05)
K.calc('h', 'CUDA launcher with 256 threads per block for n = 1,000,000. Blocks?', '3907', 'cdiv(n, 256).',
       ['1,000,000 ÷ 256 = 3906.25.', 'Round up.', eq('3907 blocks')], check=3907)
K.calc('h', 'Softmax on a row of 781 with BLOCK_SIZE 1024. Share of lanes doing no work, percent? (one decimal)', '23.7', '(1024 − 781) ÷ 1024.',
       ['243 idle lanes.', '243 ÷ 1024 = 0.2373.', eq('23.7 percent')], check=100 * 243 / 1024, tol=0.05)
K.calc('h', 'A 4 call element wise chain on 10⁸ FP32 values, each call reads and writes. MB moved?', '3200', '4 × 2 × 400 MB.',
       ['Each call: read 400 MB, write 400 MB.', '× 4 calls.', eq('3200 MB, fused would be 800 MB')], check=3200)
K.calc('x', 'Gradient of z = a × b with respect to a, when b = 3 and the incoming grad is 2?', '6', 'grad × b.',
       ['∂z ÷ ∂a = b.', '2 × 3.', eq('6, so setup_context must save b')], check=6)

K.assign('tblocks', 'e', 'Triton launch plan',
         '<p>Write <code>plan(n, block)</code> that returns <code>[programs, masked]</code>: the number of Triton programs for n elements and the number of lanes the mask switches off.</p>',
         '''
def plan(n, block):
    # your code here
    pass
''', [("plan(40, 16)", [3, 8]), ("plan(64, 32)", [2, 0]), ("plan(1, 16)", [1, 15]), ("plan(98432, 1024)", [97, 896])],
         '''
def plan(n, block):
    p = (n + block - 1) // block
    return [p, p * block - n]
''', 'Ceiling division, then the lanes past n.', '<p>This is triton.cdiv and the mask offsets &lt; n.</p>')
K.assign('tsoftmax', 'm', 'Softmax the Triton way',
         '<p>Write <code>tri_softmax(row)</code> that mimics the Triton kernel: pad the row to the next power of two with minus infinity, subtract the max, take exp, divide by the sum, and return only the first len(row) values, each rounded to 4 decimals.</p>',
         '''
import math
def tri_softmax(row):
    # your code here
    pass
''', [("tri_softmax([0.0, 0.0])", [0.5, 0.5]), ("tri_softmax([1.0, 2.0, 3.0])", [0.09, 0.2447, 0.6652]), ("tri_softmax([1000.0, 1000.0, 1000.0])", [0.3333, 0.3333, 0.3333]), ("tri_softmax([5.0])", [1.0])],
         '''
import math
def tri_softmax(row):
    n, b = len(row), 1
    while b < n:
        b *= 2
    x = row + [-math.inf] * (b - n)
    m = max(x)
    e = [math.exp(v - m) for v in x]
    s = sum(e)
    return [round(v / s, 4) for v in e[:n]]
''', 'exp(-inf) is 0, so the padded lanes vanish from the sum.', '<p>Subtracting the max keeps exp(1000) from overflowing.</p>')
K.assign('fakeshape', 'h', 'A fake kernel for a matmul op',
         '<p>A fake kernel only works out the output metadata. Write <code>fake_mm(a, b)</code> where a and b are shapes as lists, for an op that multiplies a batch of matrices: a is [..., m, k] and b is [..., k, n] with equal leading batch dims. Return the output shape as a list, or the string "error" if the inner sizes or batch dims do not match.</p>',
         '''
def fake_mm(a, b):
    # your code here
    pass
''', [("fake_mm([2, 3], [3, 4])", [2, 4]), ("fake_mm([8, 2, 3], [8, 3, 5])", [8, 2, 5]), ("fake_mm([2, 3], [4, 5])", 'error'), ("fake_mm([8, 2, 3], [4, 3, 5])", 'error')],
         '''
def fake_mm(a, b):
    if len(a) != len(b) or a[-1] != b[-2] or a[:-2] != b[:-2]:
        return 'error'
    return a[:-2] + [a[-2], b[-1]]
''', 'Check the inner size and the batch dims, then build [..., m, n].', '<p>In PyTorch this is a register_fake function that calls torch._check and returns a.new_empty(shape).</p>')

K.must('Route', 'PyTorch ops first, then torch.compile, then Triton, then a CUDA extension. If existing ops can do it, a custom op is usually not needed.')
K.must('CUDA from PyTorch', 'TORCH_CHECK the inputs, contiguous(), empty_like for outputs, data_ptr<float>(), launch on at::cuda::getCurrentCUDAStream().')
K.must('load_inline', 'cpp_sources holds the declaration, cuda_sources the kernel and wrapper, functions the names to bind. CUDAExtension for real builds.')
K.must('custom_op', '@torch.library.custom_op("lib::name", mutates_args=()), @op.register_fake, op.register_autograd(backward, setup_context=...), torch.library.opcheck.')
K.must('torch.compile', 'Inductor writes fused Triton kernels. TORCH_LOGS="output_code" shows them. fullgraph=True turns graph breaks into errors.')
K.must('Triton', 'pid = tl.program_id(0), offsets = pid × BLOCK + tl.arange(0, BLOCK), mask = offsets < n, grid = (triton.cdiv(n, BLOCK),). Softmax: next_power_of_2 and other=-inf.')

T = K.topic(
    slug='pytorch-custom-ops', topic='pytorch-custom-ops', step=(11, 'Tools and Python on the GPU', 'gpu-tools', 'Find bugs and bottlenecks with the CUDA tools, then write GPU code from Python.', 'College'),
    title='Your kernels inside PyTorch: custom ops, torch.compile and Triton', short='PyTorch custom ops', badge='11.4', minutes=55, added='2026-12-24',
    lead='Call your own CUDA kernel from PyTorch with load_inline, turn it into a real operator with torch.library.custom_op, register_fake and register_autograd, test it with opcheck, see the Triton code torch.compile writes, and write Triton kernels for vector add and softmax.',
    desc='Routes from PyTorch to the GPU, a CUDA kernel with a tensor wrapper (TORCH_CHECK, contiguous, data_ptr, the current stream), load_inline and CUDAExtension, TORCH_LIBRARY, torch.library.custom_op with mutates_args, register_fake for torch.compile, register_autograd with setup_context, opcheck, TorchInductor and graph breaks, fused softmax traffic, Triton programs, offsets and masks, a Triton vector add and softmax, and triton_op with wrap_triton.',
    summary='load_inline, custom_op, register_fake, register_autograd, opcheck, torch.compile and Triton, Triton vector add and softmax.',
    keywords=['PyTorch', 'custom op', 'load_inline', 'cpp_extension', 'register_fake', 'opcheck', 'torch.compile', 'Triton', 'softmax', 'triton_op'],
    recap='<p>A kernel becomes useful when people can call it. Check and launch it on the current stream, give it a name and schema with custom_op, a fake kernel for torch.compile, a backward for training, and test it with opcheck. For many fused kernels, Triton is the shortest route.</p>')
