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
<p>Most deep learning code is written in PyTorch, not in CUDA. You call <code>torch.matmul</code> or <code>torch.softmax</code>, and PyTorch runs a library or a built in kernel for you. That is fine until you have a step PyTorch cannot do quickly: a new attention variant, a strange activation, a custom quantised layer. Then you want <b>your</b> kernel, called like any other PyTorch function, with gradients, and working inside <code>torch.compile</code>.</p>
{table(['Route', 'You write', 'Good for'], [
    ['PyTorch operations only', 'Python', 'Most models. Try this first, then torch.compile.'],
    ['torch.compile', 'nothing new', 'Fuses chains of element wise and reduction ops into generated Triton kernels.'],
    ['A Triton kernel', 'Python with tl.* calls', 'Custom fused kernels without CUDA C++. Block level, the compiler handles threads.'],
    ['A CUDA C++ extension', 'CUDA C++ plus a small wrapper', 'Full control: shared memory, warps, tensor core instructions, existing CUDA code.']])}
<p>Whichever kernel you write, the PyTorch tutorials ask for the same things around it: a <b>name and schema</b> so PyTorch knows the inputs and outputs, a <b>fake kernel</b> so <code>torch.compile</code> can trace it, a <b>backward</b> if you train through it, and a <b>test</b> with <code>opcheck</code>. The tutorial also gives one warning: if your operation can be built from existing PyTorch operations, you usually do not need a custom op at all.</p>
{scene('a new dish on a restaurant menu', '<p>A chef invents a new dish. Cooking it once in the kitchen is not enough. It needs a name on the menu, a description so the waiter can tell customers what comes on the plate, and a recipe card so other cooks can make it the same way. A custom op is the same: the kernel is the cooking, the schema is the menu entry, the fake kernel is the description of the plate, and opcheck is the head chef tasting it.</p>')}
{setup('a machine to run this chapter', [
    ('GPU', 'Any NVIDIA GPU with a recent driver, or Google Colab with Runtime, Change runtime type, T4 GPU.'),
    ('PyTorch', '<code>pip install torch</code> with a CUDA build. Check with <code>python -c "import torch; print(torch.__version__, torch.cuda.is_available())"</code>.'),
    ('Triton', 'The Linux PyTorch wheels for CUDA install Triton with them. Check with <code>python -c "import triton; print(triton.__version__)"</code>.'),
    ('Compiler', 'load_inline needs nvcc and a C++ compiler. Colab has both. On your own machine install the CUDA toolkit and check <code>nvcc --version</code>.')])}
''', kw=['PyTorch', 'custom op', 'extension', 'Triton', 'torch.compile', 'schema', 'fake kernel', 'opcheck'])

K.lesson('inline', 'A CUDA kernel called from PyTorch', f'''
<p>A PyTorch tensor on the GPU is just a pointer to GPU memory plus a shape, strides and a dtype. So calling your kernel from PyTorch means three steps: check the tensors, get their raw pointers, and launch on the stream PyTorch is using.</p>
<p>Here is the CUDA part on its own. It is a normal vector add with a launcher that takes a stream.</p>
{cu('vadd.cu', KERNEL, {
    3: 'An ordinary kernel. PyTorch does not change how kernels are written.',
    9: 'The launcher takes a stream, so the kernel runs in order with the other PyTorch work.',
    10: 'Grid size by ceiling division, as in chapter 2.1.'},
    out='no error')}
<p>And here is the C++ wrapper that turns tensors into pointers. It follows the pattern of the PyTorch C++ custom ops tutorial.</p>
{cu('vadd_torch.cpp', WRAP, {
    2: 'Gives at::cuda::getCurrentCUDAStream, the stream PyTorch is using right now.',
    7: 'TORCH_CHECK raises a normal Python error with your message if the condition fails. Never let a wrong tensor reach the kernel.',
    10: 'contiguous() makes sure the elements sit one after the other, as the kernel assumes. It copies only if needed.',
    11: 'Allocate the output through PyTorch, so its caching allocator manages the memory.',
    12: 'data_ptr<float>() is the raw GPU pointer. Launch on the current stream, not on stream 0.'},
    check=False)}
{note('Launching on stream 0 instead of the current PyTorch stream is a classic bug. It works in simple tests and breaks when PyTorch runs work on another stream, for example inside CUDA graphs or with data loading streams.', 'warn')}
<p>The quickest way to build this is <code>torch.utils.cpp_extension.load_inline</code>. It takes C++ and CUDA source strings, compiles them with nvcc the first time you run it, and returns a Python module. The docs explain one catch: no bindings are made for code in <code>cuda_sources</code> by itself, so you declare the wrapper in <code>cpp_sources</code> and list its name in <code>functions</code>.</p>
{local('load_inline: compile and call a CUDA kernel from Python', LOADINLINE, 'python', 'Run it in Colab with a GPU runtime. The first run compiles for a minute and prints the nvcc command because of verbose=True. Later runs reuse the build.')}
<p>For a real project, put the sources in files and build them ahead of time with <code>setup.py</code> and <code>torch.utils.cpp_extension.CUDAExtension</code>. In C++, register the op with <code>TORCH_LIBRARY</code> (the schema, for example <code>"mymuladd(Tensor a, Tensor b, float c) -&gt; Tensor"</code>) and <code>TORCH_LIBRARY_IMPL(mylib, CUDA, m)</code> for the CUDA kernel. Then Python calls it as <code>torch.ops.mylib.mymuladd</code>.</p>
''', kw=['load_inline', 'cpp_extension', 'CUDAExtension', 'TORCH_CHECK', 'data_ptr', 'getCurrentCUDAStream', 'contiguous', 'TORCH_LIBRARY', 'torch.ops'])

K.lesson('customop', 'custom_op, register_fake and opcheck', f'''
<p>The extension from the last lesson works when you call it directly, but PyTorch does not really know it. <code>torch.compile</code> cannot trace through it, autograd has no gradient for it, and nothing checks it. <code>torch.library.custom_op</code> fixes all three by turning a Python function into a real PyTorch operator.</p>
{viz('opdispatch')}
{local('Make the extension a real PyTorch op', CUSTOMOP, 'python', 'Run after the load_inline cell, so ext exists. opcheck prints nothing when all is well.')}
{steps('What each part is for', [
    '<b>custom_op("mylib::vadd", mutates_args=())</b>: the name (library::op) and the promise that no input is changed. The type hints become the schema.',
    '<b>register_fake</b>: a fake (meta) kernel that returns an empty tensor of the right shape, dtype and device. torch.compile and torch.export use it to trace without running the real kernel.',
    '<b>register_autograd(backward, setup_context=...)</b>: setup_context saves what backward needs during the forward pass, and backward returns one gradient per input.',
    '<b>torch.library.opcheck(op, args)</b>: runs a set of tests on the op, including that the fake kernel and the real kernel agree and that the registrations are consistent.'])}
{fxs(
    fx('One rule for the fake kernel', 'fake(x).shape = real(x).shape', 'Same for dtype, device and strides. It must not look at the values.', key=True),
    fx('Gradient of an add', '∂(a + b) ÷ ∂a = ∂(a + b) ÷ ∂b = 1', 'So backward returns grad, grad.'))}
{note('A fake kernel must never read the data. Under torch.compile there is no data, only shapes. If the output shape depends on the values (for example a nonzero count), the docs describe how to mark it as data dependent.', 'warn')}
<p>If your op changes an input in place, list that argument in <code>mutates_args</code>. Lying here is dangerous: the compiler trusts the promise and may reorder or reuse memory around it.</p>
''', kw=['torch.library', 'custom_op', 'mutates_args', 'register_fake', 'fake tensor', 'register_autograd', 'setup_context', 'opcheck', 'schema'])

K.lesson('compile', 'torch.compile writes Triton for you', f'''
<p><code>torch.compile(model)</code> captures the model as a graph and hands it to its default backend, TorchInductor. On NVIDIA GPUs Inductor fuses chains of element wise operations and reductions, and writes them as <b>Triton kernels</b>, which Triton compiles to GPU code. Matrix multiplies usually still go to cuBLAS, or to Triton templates when autotuning chooses them.</p>
{sh('See the Triton code that torch.compile writes', '# run any script that uses torch.compile with this variable set\nTORCH_LOGS="output_code" python my_model.py\n# the log shows the generated Python file with @triton.jit kernels in it')}
<p>Softmax is the classic example. Written as five PyTorch calls, every call is a separate kernel that reads its input from memory and writes its output back. The Triton fused softmax tutorial counts it: the naive version reads 5MN + 2M elements and writes 3MN + 2M. A fused kernel keeps each row on chip and reads and writes it once, about four times less traffic.</p>
{viz('softmaxfuse')}
{fxs(
    fx('Naive softmax traffic (Triton tutorial)', 'read 5MN + 2M, write 3MN + 2M', 'M rows, N columns, in elements.', key=True),
    fx('Fused softmax traffic', 'read MN, write MN', 'So the speed up of a memory bound fused kernel is about (8MN + 4M) ÷ 2MN ≈ 4.', key=True))}
{code('traffic')}
<p><b>Graph breaks.</b> When torch.compile meets code it cannot trace, for example a call into an unregistered extension, it splits the graph there and runs that part in plain Python. Each break stops fusion across it. That is why the custom op of the last lesson matters: with a fake kernel, the compiler traces straight through your op. <code>fullgraph=True</code> turns any break into an error, which makes them easy to find.</p>
''', kw=['torch.compile', 'TorchInductor', 'Triton', 'fusion', 'TORCH_LOGS', 'output_code', 'graph break', 'fullgraph', 'softmax'])

K.lesson('triton', 'Writing a Triton kernel: vector add and softmax', f'''
<p>Triton is a Python language for GPU kernels. The big difference from CUDA: a Triton <b>program</b> works on a whole <b>block</b> of elements at once, written as vector operations. You never write threadIdx or shared memory. The compiler decides how to spread a block over threads, warps and shared memory.</p>
{viz('tritonblock')}
{local('Triton vector add (from the Triton tutorial)', TRITONADD, 'python', 'Run in Colab with a GPU runtime. The first call compiles the kernel, later calls are fast.')}
{table(['CUDA', 'Triton'], [
    ['one thread handles one element', 'one program handles BLOCK_SIZE elements'],
    ['blockIdx.x', 'tl.program_id(axis=0)'],
    ['threadIdx.x', 'tl.arange(0, BLOCK_SIZE), a whole vector of offsets'],
    ['if (i &lt; n)', 'mask = offsets &lt; n, passed to tl.load and tl.store'],
    ['&lt;&lt;&lt;blocks, threads&gt;&gt;&gt;', 'kernel[grid](...), grid = (triton.cdiv(n, BLOCK_SIZE),)']])}
{code('tgrid')}
<p>The fused softmax gives each row to one program. BLOCK_SIZE must be a power of two, so it is <code>triton.next_power_of_2(n_cols)</code>, and the extra lanes are loaded as minus infinity, which the max ignores and exp turns into 0.</p>
{local('Triton fused softmax, one row per program', TRITONSOFTMAX, 'python', 'A shortened form of the Triton tutorial kernel. The tutorial version also loops over rows with tl.range and tunes num_warps and num_stages.')}
{code('rowsoftmax')}
<p>To use a Triton kernel inside <code>torch.compile</code> as a proper op, PyTorch 2.6 added <code>torch.library.triton_op</code> with <code>wrap_triton</code>. The compiler can then see inside the kernel and place it in its graph.</p>
{local('A Triton kernel as a PyTorch op', TRITONOP, 'python', 'Uses add_kernel from the vector add cell. register_autograd works on it the same way as on custom_op.')}
''', kw=['Triton', 'triton.jit', 'program_id', 'tl.arange', 'mask', 'tl.load', 'tl.store', 'BLOCK_SIZE', 'next_power_of_2', 'softmax', 'triton_op', 'wrap_triton'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Your own kernel can be plugged into PyTorch like a new dish on a menu: it needs a name, a description of what comes out, and a taste test.</p>',
    '<p>Check tensors with TORCH_CHECK, pass data_ptr pointers, launch on the current stream, build with load_inline. Wrap it with custom_op, register_fake and register_autograd, and test with opcheck. Write Triton kernels with program_id, arange and masks.</p>',
    '<p>Build ahead of time with CUDAExtension and TORCH_LIBRARY, keep torch.compile free of graph breaks, read the Triton code Inductor writes, fuse your own kernels where the compiler cannot, and autotune Triton block sizes.</p>',
    '<p>Write attention, quantised matmul and mixture of experts kernels as Triton or CUDA ops, make them work with torch.export and AOTInductor, and study how compilers choose fusions and schedules.</p>')}
{deep('Why Triton is block level', '<p>In CUDA you program one thread and the hardware runs them in warps of 32. In Triton you program a block, and the compiler chooses how many warps run it, how values move through shared memory, how loads are coalesced and pipelined, and on newer GPUs which tensor core instructions to use for <code>tl.dot</code>. You trade some control for much shorter kernels. When you need the last few percent, or a feature Triton does not expose, CUDA C++ or CUTLASS (chapter 11.3) is still the way.</p>')}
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
