# Chapter 11.3: The CUDA library stack. Added in the Dec 2026 gap round.
# Sources (checked December 2026):
#   cuBLAS library guide (CUDA 13.4.2 archive) https://docs.nvidia.com/cuda/archive/13.4.2/cublas/index.html
#     (column major storage and 1 based indexing for Fortran compatibility, IDX2C macro, cublasCreate allocates resources and
#     should be called rarely, one handle per thread, link with -lcublas or -lcublas_static -lculibos)
#   cuDNN backend docs v9.28.1 (graph API introduced in cuDNN 8, libcudnn_graph.so, legacy API with fixed fusion patterns)
#   cuFFT, cuRAND and cuSPARSE library guides (plans and cufftExecC2C, host and device API of cuRAND, the generic cuSPARSE
#     API with cusparseSpMV), CCCL docs for Thrust, CUB (two phase temp storage) and libcu++
#   CUTLASS README on github.com/NVIDIA/cutlass (header only template library, CuTe layouts, CuTe DSL in Python in public
#     beta, CUTLASS 4.9.0 dated Dec 2026, Volta to Blackwell)
#   CMake FindCUDAToolkit (imported targets CUDA::cublas, CUDA::cufft, CUDA::curand, CUDA::cusparse)
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local
from cudakit import cu, sh

K = Kit()

SGEMM = r'''
#include <cstdio>
#include <cublas_v2.h>

// C = A x B for row major A (M x K), B (K x N), C (M x N), all already on the GPU.
void gemm_row_major(cublasHandle_t h, int M, int N, int K,
                    const float *A, const float *B, float *C) {
    const float alpha = 1.0f, beta = 0.0f;
    // cuBLAS is column major. A row major C is a column major C^T,
    // and C^T = B^T x A^T, so pass B first and swap M and N.
    cublasSgemm(h, CUBLAS_OP_N, CUBLAS_OP_N,
                N, M, K,
                &alpha,
                B, N,                     // "B^T" as cuBLAS sees it, leading dimension N
                A, K,                     // "A^T", leading dimension K
                &beta,
                C, N);                    // "C^T", leading dimension N
}

int main() {
    const int M = 512, N = 256, K = 128;
    float *A, *B, *C;
    cudaMalloc(&A, M * K * sizeof(float));
    cudaMalloc(&B, K * N * sizeof(float));
    cudaMalloc(&C, M * N * sizeof(float));
    cublasHandle_t h;
    cublasCreate(&h);                     // costly: make one handle and keep it
    gemm_row_major(h, M, N, K, A, B, C);
    cudaDeviceSynchronize();
    cublasDestroy(h);
    printf("done\n");
    return 0;
}
'''

THRUST = r'''
#include <cstdio>
#include <thrust/device_vector.h>
#include <thrust/sequence.h>
#include <thrust/sort.h>
#include <thrust/reduce.h>
#include <thrust/transform_reduce.h>
#include <thrust/functional.h>

struct square {
    __host__ __device__ double operator()(double x) const { return x * x; }
};

int main() {
    const int n = 1 << 20;
    thrust::device_vector<double> v(n);           // memory on the GPU, freed automatically
    thrust::sequence(v.begin(), v.end(), 0.0);    // 0, 1, 2, ...
    thrust::sort(v.begin(), v.end(), thrust::greater<double>()); // a GPU sort in one line
    double sum = thrust::reduce(v.begin(), v.end(), 0.0);        // a GPU reduction
    double ss = thrust::transform_reduce(v.begin(), v.end(), square(), 0.0,
                                         thrust::plus<double>());  // fused: one pass
    printf("largest %.0f, sum %.0f, sum of squares %.3e\n", (double)v[0], sum, ss);
    return 0;
}
'''

CUB = r'''
#include <cstdio>
#include <cub/cub.cuh>

int main() {
    const int n = 1 << 20;
    int *d_in, *d_out;
    cudaMalloc(&d_in, n * sizeof(int));
    cudaMalloc(&d_out, sizeof(int));
    cudaMemset(d_in, 0, n * sizeof(int));

    void *d_temp = nullptr;
    size_t temp_bytes = 0;
    // Phase 1: with a null pointer CUB only says how much scratch memory it needs.
    cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_out, n);
    cudaMalloc(&d_temp, temp_bytes);
    // Phase 2: the same call again does the work.
    cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_out, n);

    int sum = -1;
    cudaMemcpy(&sum, d_out, sizeof(int), cudaMemcpyDeviceToHost);
    printf("scratch %zu bytes, sum %d\n", temp_bytes, sum);
    cudaFree(d_temp); cudaFree(d_in); cudaFree(d_out);
    return 0;
}
'''

CURAND = r'''
#include <cstdio>
#include <curand.h>

int main() {
    const size_t n = 1 << 24;
    float *d;
    cudaMalloc(&d, n * sizeof(float));
    curandGenerator_t gen;
    curandCreateGenerator(&gen, CURAND_RNG_PSEUDO_DEFAULT);   // a host API generator
    curandSetPseudoRandomGeneratorSeed(gen, 1234ULL);        // same seed, same numbers
    curandGenerateUniform(gen, d, n);                        // n floats in (0, 1], written on the GPU
    curandGenerateNormal(gen, d, n, 0.0f, 1.0f);             // or a bell curve, mean 0, std 1
    cudaDeviceSynchronize();
    curandDestroyGenerator(gen);
    cudaFree(d);
    printf("made %zu random numbers on the GPU\n", n);
    return 0;
}
'''

CUFFT = r'''
#include <cufft.h>

// A batch of 64 signals, each of 4096 complex samples, already on the GPU.
void forward_fft(cufftComplex *data) {
    const int N = 4096, batch = 64;
    cufftHandle plan;
    cufftPlan1d(&plan, N, CUFFT_C2C, batch);           // plan once: cuFFT picks the algorithm
    cufftExecC2C(plan, data, data, CUFFT_FORWARD);     // in place forward transform
    cufftDestroy(plan);
}
'''

SPMV = r'''
#include <cusparse.h>

// y = A x for a sparse A in CSR form (rows, cols, nnz), arrays already on the GPU.
void spmv(cusparseHandle_t h, int rows, int cols, int nnz,
          int *rowPtr, int *colIdx, float *val, float *x, float *y) {
    float alpha = 1.0f, beta = 0.0f;
    cusparseSpMatDescr_t A;
    cusparseDnVecDescr_t vx, vy;
    cusparseCreateCsr(&A, rows, cols, nnz, rowPtr, colIdx, val,
                      CUSPARSE_INDEX_32I, CUSPARSE_INDEX_32I,
                      CUSPARSE_INDEX_BASE_ZERO, CUDA_R_32F);
    cusparseCreateDnVec(&vx, cols, x, CUDA_R_32F);
    cusparseCreateDnVec(&vy, rows, y, CUDA_R_32F);
    size_t bytes = 0;
    void *buf = nullptr;
    cusparseSpMV_bufferSize(h, CUSPARSE_OPERATION_NON_TRANSPOSE, &alpha, A, vx, &beta, vy,
                            CUDA_R_32F, CUSPARSE_SPMV_ALG_DEFAULT, &bytes);
    cudaMalloc(&buf, bytes);
    cusparseSpMV(h, CUSPARSE_OPERATION_NON_TRANSPOSE, &alpha, A, vx, &beta, vy,
                 CUDA_R_32F, CUSPARSE_SPMV_ALG_DEFAULT, buf);
    cudaFree(buf);
    cusparseDestroySpMat(A); cusparseDestroyDnVec(vx); cusparseDestroyDnVec(vy);
}
'''

CUTE = r'''
#include <cute/tensor.hpp>
using namespace cute;

int main() {
    // A layout is a shape and a stride. It maps a coordinate (i, j) to an offset in memory.
    auto row_major = make_layout(make_shape(4, 8), make_stride(8, 1));   // offset = 8 i + j
    auto col_major = make_layout(make_shape(4, 8), make_stride(1, 4));   // offset = i + 4 j
    print_layout(row_major);
    print_layout(col_major);
    // Tiling a layout cuts it into pieces for blocks, warps and threads without new index maths.
    auto tiles = zipped_divide(row_major, make_shape(2, 4));
    print(tiles);
    return 0;
}
'''

K.code('colmajor', r'''
# Where does element (i, j) live? Row major against column major
rows = int(input("Rows of the matrix: "))
cols = int(input("Columns of the matrix: "))
A = [[i * cols + j + 1 for j in range(cols)] for i in range(rows)]
mem = [A[i][j] for i in range(rows) for j in range(cols)]       # how C and NumPy store it
print("matrix:", A)
print("memory:", mem)
# cuBLAS reads memory column major: element (i, j) of a matrix with ld rows is mem[i + j * ld]
ld = cols
seen = [[mem[i + j * ld] for j in range(rows)] for i in range(cols)]
print(f"cuBLAS sees a {cols} x {rows} matrix:", seen)
print("that is the transpose:", seen == [list(r) for r in zip(*A)])
''', stdin='2\n3\n')

K.code('buildbuy', r'''
# Is writing your own GEMM worth it? Time for C = A x B at a given share of peak
M = int(input("M: "))
N = int(input("N: "))
Kd = int(input("K: "))
peak = float(input("Peak of the GPU in TFLOP/s for this data type: "))
mine = float(input("Share of peak your own kernel reaches (0 to 1): "))
lib = float(input("Share of peak the library reaches (0 to 1): "))
flops = 2 * M * N * Kd
t_mine = flops / (peak * 1e12 * mine) * 1e3
t_lib = flops / (peak * 1e12 * lib) * 1e3
print(f"{flops / 1e9:.1f} GFLOP")
print(f"your kernel {t_mine:.3f} ms, library {t_lib:.3f} ms, library is {t_mine / t_lib:.1f} x faster")
''', stdin='4096\n4096\n4096\n60\n0.25\n0.8\n')

K.code('fused', r'''
# Memory traffic of a chain of library calls against one fused call
n = int(input("Floats in the array: "))
calls = int(input("Element wise calls in the chain (each reads and writes the array): "))
bw = float(input("Memory bandwidth in GB/s: "))
chain = calls * 2 * n * 4 + n * 4          # every call reads and writes, then a reduce reads
fused = n * 4                              # one read, the rest happens in registers
for name, b in [("chain of calls", chain), ("one fused call", fused)]:
    print(f"{name:15s} {b / 1e6:9.1f} MB  {b / 1e9 / bw * 1e3:8.3f} ms")
print(f"fusing saves {100 * (1 - fused / chain):.0f}% of the traffic")
''', stdin='100000000\n1\n2000\n')

K.lesson('when', 'When not to write your own kernel', f'''
<p>You have spent a whole course learning to write fast kernels. Here is a surprise: for many jobs, the professional answer is to write <b>no kernel at all</b>.</p>
<p>NVIDIA and the open source community ship libraries that already solve the common problems, tuned by teams who work on nothing else, for every GPU generation, often before the GPU is in the shops. Matrix multiply, convolution, Fourier transforms, random numbers, sparse matrices, sorting and scanning are all done for you.</p>
{table(['Job', 'Library', 'Header and link flag'], [
    ['Dense matrix multiply and BLAS', 'cuBLAS (and cuBLASLt)', '<code>cublas_v2.h</code>, <code>-lcublas</code> (<code>-lcublasLt</code>)'],
    ['Convolution, attention, normalisation for deep learning', 'cuDNN', '<code>cudnn.h</code>, <code>-lcudnn</code> (separate download)'],
    ['Fast Fourier transform', 'cuFFT', '<code>cufft.h</code>, <code>-lcufft</code>'],
    ['Random numbers', 'cuRAND', '<code>curand.h</code>, <code>-lcurand</code>'],
    ['Sparse matrices', 'cuSPARSE', '<code>cusparse.h</code>, <code>-lcusparse</code>'],
    ['Sort, scan, reduce, histogram', 'Thrust and CUB (part of CCCL)', 'headers only, no link flag'],
    ['Your own GEMM with a twist', 'CUTLASS and CuTe', 'headers only, no link flag']])}
<p>So when should you write your own? There are three good reasons.</p>
{steps('Write your own kernel when', [
    '<b>No library does it.</b> Your step is unusual, for example a custom loss or a strange data layout.',
    '<b>Fusion pays.</b> Three library calls each read and write the whole array. One kernel of your own can do all three steps while the data is in registers (the next animation).',
    '<b>The sizes are odd.</b> Libraries tune for common shapes. Very small or very skinny matrices sometimes run better in a kernel made for them.'])}
<p>Even then, start from the library. Time it, then try to beat it. If you cannot measure a win, keep the library: it will get faster on the next GPU without you changing a line.</p>
{code('buildbuy')}
{scene('baking your own bread for a picnic', '<p>You could bake bread at home for a picnic, but the baker down the road makes better bread, faster and cheaper, because baking is all he does. You bake at home only when you want a bread nobody sells, or when you can make the sandwich filling and the bread in one go and save a trip. Libraries are the baker.</p>')}
''', kw=['library', 'cuBLAS', 'cuDNN', 'cuFFT', 'cuRAND', 'cuSPARSE', 'Thrust', 'CUB', 'CUTLASS', 'build or buy'])

K.lesson('cublas', 'cuBLAS and the column major trap', f'''
<p>cuBLAS is the CUDA version of BLAS, the Basic Linear Algebra Subprograms that scientific code has used since the 1970s. It has three levels: vector operations (level 1, such as <code>axpy</code>), matrix and vector (level 2, such as <code>gemv</code>) and matrix and matrix (level 3, such as <code>gemm</code>). Level 3 is where the GPU shines, because a GEMM does about 2MNK operations on only MK + KN + MN numbers.</p>
<p>The cuBLAS guide says it plainly: cuBLAS uses <b>column major</b> storage and 1 based indexing, for compatibility with Fortran. C, C++ and NumPy store matrices <b>row major</b>. Pass a row major matrix straight in and cuBLAS reads its transpose.</p>
{viz('colmajor')}
{fxs(
    fx('Column major address', 'A(i, j) = A[i + j × lda]', 'lda, the leading dimension, is the number of rows as stored.', key=True),
    fx('Row major address', 'A(i, j) = A[i × lda + j]', 'Here lda is the number of columns.', key=True),
    fx('The swap trick', 'C = AB  ⇔  Cᵀ = BᵀAᵀ', 'A row major C is a column major Cᵀ. Ask cuBLAS for BᵀAᵀ by passing B first.', key=True))}
{code('colmajor')}
<p>The listing uses that trick for row major data. The arguments of <code>cublasSgemm</code> are: the handle, whether to transpose A and B, the sizes m, n, k, a pointer to alpha, A and its leading dimension, B and its leading dimension, a pointer to beta, and C with its leading dimension. It computes C = alpha × op(A) op(B) + beta × C.</p>
{cu('gemm_cublas.cu', SGEMM, {
    2: 'The modern cuBLAS header. The old cublas.h API is kept only for old code.',
    9: 'The swap: cuBLAS computes the column major Cᵀ = BᵀAᵀ, which is exactly our row major C.',
    11: 'm and n are swapped: cuBLAS thinks C has N rows and M columns.',
    13: 'The leading dimension of a row major K × N matrix is N, its row length.',
    26: 'cublasCreate allocates resources inside the library. The guide says to call it as few times as you can, one handle per thread.'},
    check=False, out='done')}
{sh('Build it', 'nvcc gemm_cublas.cu -lcublas -o gemm_cublas\n# static linking, as in the cuBLAS guide\nnvcc gemm_cublas.cu -lcublas_static -lculibos -o gemm_cublas')}
<p>Beyond <code>cublasSgemm</code>: <code>cublasGemmEx</code> takes the data types and the compute type as arguments, so the same call runs FP16, BF16 or TF32 on the tensor cores. <code>cublasSgemmStridedBatched</code> runs many small GEMMs of the same size in one call, as attention heads need. <code>cublasSetStream</code> puts cuBLAS work on your stream. cuBLASLt is a lighter, more flexible API that can also fuse an <b>epilogue</b>, such as adding a bias and a ReLU, into the GEMM.</p>
{note('A square matrix is the nastiest case. The shapes match, nothing crashes, and every answer is quietly the transpose. Test against a CPU result first.', 'warn')}
''', kw=['cuBLAS', 'column major', 'row major', 'leading dimension', 'lda', 'cublasSgemm', 'cublasGemmEx', 'batched', 'cuBLASLt', 'epilogue', 'handle'])

K.lesson('more', 'cuDNN, cuFFT, cuRAND and cuSPARSE', f'''
<p><b>cuDNN</b> is the deep learning library under PyTorch, TensorFlow and JAX on NVIDIA GPUs. It provides convolutions, attention, normalisation and activations. Since cuDNN 8 its main interface is a <b>graph API</b>: you describe a small graph of operations (for example a convolution, then a bias, then a ReLU) and cuDNN finds an engine that runs the whole graph, often as one fused kernel. The older fixed function API is still there as the legacy API. Most people call cuDNN through a framework, or through NVIDIA\'s cudnn-frontend C++ and Python wrappers, rather than by hand.</p>
<p><b>cuFFT</b> computes Fourier transforms in 1, 2 and 3 dimensions, real or complex, single or batched. You make a <b>plan</b> once, which lets cuFFT choose its algorithm for that size, then execute it as often as you like.</p>
{cu('fft.cu', CUFFT, {
    7: 'A plan for 64 transforms of 4096 complex points each. Planning can be slow, so keep the plan.',
    8: 'Executing the plan is fast. CUFFT_FORWARD or CUFFT_INVERSE. cuFFT does not scale the inverse by 1 ÷ N.'}, check=False)}
<p><b>cuRAND</b> makes random numbers. The <b>host API</b> fills an array in GPU memory with one call. The <b>device API</b> (<code>curand_kernel.h</code>) gives every thread its own generator state, so a kernel can draw numbers as it runs, which Monte Carlo simulations need.</p>
{cu('random.cu', CURAND, {
    9: 'The default pseudo random generator. Quasi random generators are also available.',
    10: 'With the same seed you get the same numbers every run, which makes bugs repeatable.',
    11: 'One call writes n numbers straight into GPU memory. No copy from the CPU.'},
    out='made 16777216 random numbers on the GPU')}
<p><b>cuSPARSE</b> works on sparse matrices, where most entries are zero, stored in formats such as CSR (compressed sparse row: values, their column numbers and where each row starts). Its generic API describes a matrix and vectors once, asks how much scratch memory is needed, then runs. The most common operation is SpMV, y = Ax, used in graph algorithms, physics and recommenders.</p>
{cu('spmv.cu', SPMV, {
    9: 'A CSR descriptor: row starts, column numbers and values, with 32 bit indices and zero based numbering.',
    16: 'Like CUB below, cuSPARSE first tells you how much scratch memory it needs.',
    19: 'The real work: y = alpha × A × x + beta × y.'}, check=False)}
{note('cuFFT, cuRAND and cuSPARSE come with the CUDA toolkit. cuDNN is a separate download (or a pip package), so check that it is installed before you link it.', 'tip')}
''', kw=['cuDNN', 'graph API', 'fusion', 'cuFFT', 'plan', 'cuRAND', 'host API', 'device API', 'cuSPARSE', 'CSR', 'SpMV'])

K.lesson('thrustcub', 'Thrust and CUB', f'''
<p><b>Thrust</b> is the C++ standard library for the GPU. A <code>thrust::device_vector</code> is a <code>std::vector</code> whose memory lives on the GPU, and algorithms like <code>sort</code>, <code>reduce</code>, <code>transform</code> and <code>inclusive_scan</code> run there. It is the quickest way to get correct GPU code for the classic parallel patterns of step 5.</p>
{cu('thrust_demo.cu', THRUST, {
    15: 'The vector frees its GPU memory by itself when it goes out of scope.',
    17: 'A full GPU sort in one line. For numbers, Thrust uses a radix sort from CUB underneath.',
    19: 'transform_reduce squares and sums in one pass, without a temporary array.',
    21: 'Reading v[0] from the host copies one float back from the GPU. Do not do this in a loop.'},
    out='largest 1048575, sum 549755289600, sum of squares 3.843e+17')}
<p>Each Thrust call is a full pass over memory. Chaining several calls makes several passes, while a fused call such as <code>transform_reduce</code> does one. That is the same lesson as kernel fusion.</p>
{viz('fusedpass')}
{code('fused')}
<p><b>CUB</b> sits one level lower and gives you building blocks at every level of the GPU: <b>warp</b> level (<code>cub::WarpReduce</code>), <b>block</b> level (<code>cub::BlockReduce</code>, <code>cub::BlockScan</code>, <code>cub::BlockRadixSort</code>) for use inside your own kernels, and <b>device wide</b> algorithms (<code>cub::DeviceReduce</code>, <code>cub::DeviceScan</code>, <code>cub::DeviceRadixSort</code>, <code>cub::DeviceSelect</code>). The device wide calls never allocate memory themselves. You call them twice: once to learn how much scratch memory they need, once to do the work.</p>
{cu('cub_sum.cu', CUB, {
    14: 'With d_temp == nullptr the call only writes the needed size into temp_bytes.',
    17: 'The same call with real scratch memory does the reduction. You can reuse the scratch for later calls.'},
    out='')}
<p>Thrust, CUB and libcu++ (a CUDA version of the C++ standard library, with atomics and barriers) now live together in one project called <b>CCCL</b>, the CUDA C++ Core Libraries. They are headers only, ship with the toolkit, and need no link flag.</p>
{note('The scratch size it prints depends on the CUB version and the GPU, so it is not shown here. The sum is 0 because the input was set to zeros.', 'tip')}
''', kw=['Thrust', 'device_vector', 'sort', 'reduce', 'transform_reduce', 'CUB', 'BlockReduce', 'DeviceReduce', 'DeviceRadixSort', 'temp storage', 'CCCL', 'libcu++'])

K.lesson('cutlass', 'CUTLASS and CuTe', f'''
<p>cuBLAS is a closed box: you call it and it works, but you cannot change what happens inside. Sometimes you need a GEMM with a twist, for example an unusual data type, a special epilogue, or a matrix multiply fused into attention. <b>CUTLASS</b> is NVIDIA\'s open source answer: a <b>header only</b> C++ template library with the same building blocks cuBLAS uses inside. Its README lists Volta, Turing, Ampere, Ada, Hopper and Blackwell, and version 4.9.0 is dated December 2026.</p>
<p>CUTLASS follows the tiling you learnt in chapters 4.2 and 9.3, level by level.</p>
{viz('cutlasstile')}
{steps('The CUTLASS hierarchy', [
    '<b>Block tile.</b> Each thread block owns a BM × BN tile of C and walks along K in slices of BK, staging A and B tiles through shared memory.',
    '<b>Warp tile.</b> The block tile is shared out between warps. Each warp computes a smaller tile from shared memory into registers.',
    '<b>Instruction tile.</b> Each warp tile is a set of tensor core instructions (mma on Ampere, wgmma on Hopper, tcgen05 on Blackwell).',
    '<b>Epilogue.</b> When the sum is done, the tile is scaled, given a bias or an activation, converted and written out.'])}
{fxs(
    fx('Block tiles', 'tiles = ⌈M ÷ BM⌉ × ⌈N ÷ BN⌉', 'One thread block per tile. Too few tiles and the SMs sit idle.', key=True),
    fx('Reuse per loaded byte (FP16)', 'FLOP ÷ byte = BM × BN ÷ (BM + BN)', 'From 2 BM BN BK operations on (BM + BN) BK values of 2 bytes.', key=True))}
<p><b>CuTe</b> is the core of CUTLASS 3 and 4. Its big idea is the <b>layout</b>: a shape and a stride that map a coordinate to a memory offset. Row major and column major are just two layouts. Tiling, splitting work between threads and swizzling shared memory become operations on layouts, instead of pages of hand written index maths.</p>
{local('CuTe layouts in a few lines', CUTE, 'cpp', 'Needs the CUTLASS headers: git clone https://github.com/NVIDIA/cutlass, then nvcc -std=c++17 -I cutlass/include layouts.cu. It prints each layout as a table of offsets.')}
<p>The <b>CuTe DSL</b> brings the same ideas to Python, so you can write CUTLASS style kernels without C++ templates. The README marks it as public beta, so expect changes.</p>
{setup('CUTLASS on your own machine', [
    ('Get it', '<code>git clone https://github.com/NVIDIA/cutlass</code>. No build is needed to use the headers.'),
    ('Compile', 'Add <code>-I cutlass/include</code> and <code>-std=c++17</code> to nvcc, and the right <code>-arch</code> for your GPU, for example <code>sm_80</code> for an A100.'),
    ('Examples', 'The <code>examples</code> folder has numbered programs from a basic GEMM up to Hopper and Blackwell kernels. Build them with CMake as the README describes.'),
    ('Python', 'The CuTe DSL is installed with pip. Check the CUTLASS docs for the current package name, as it is in beta.')])}
''', kw=['CUTLASS', 'CuTe', 'layout', 'shape', 'stride', 'block tile', 'warp tile', 'epilogue', 'header only', 'CuTe DSL'])

K.lesson('levels', 'Linking, and from intuition to research', f'''
<p>A library has two parts: a <b>header</b> you include, which tells the compiler the names, and a <b>library file</b> you link, which holds the machine code. Forget the link flag and the compiler is happy, but the linker fails with an "undefined reference to cublasCreate_v2" style error.</p>
{sh('Link flags with nvcc and CMake', '# nvcc: one -l flag per library\nnvcc app.cu -lcublas -lcufft -lcurand -lcusparse -o app\n# cuDNN is installed separately\nnvcc app.cu -lcudnn -o app\n# Thrust, CUB and CUTLASS are headers only: no flag\n\n# CMake (FindCUDAToolkit gives imported targets)\nfind_package(CUDAToolkit REQUIRED)\ntarget_link_libraries(app PRIVATE CUDA::cublas CUDA::cufft CUDA::curand CUDA::cusparse)')}
{table(['Error', 'Cause', 'Fix'], [
    ['fatal error: cublas_v2.h: No such file', 'the include path does not have the toolkit headers', 'use nvcc, or add -I to the CUDA include folder'],
    ['undefined reference to cufftPlan1d', 'the library is not linked', 'add -lcufft'],
    ['error while loading shared libraries: libcudnn...', 'the library is not on the run time path', 'install it, or add its folder to LD_LIBRARY_PATH']])}
{ladder(
    '<p>A library is a ready made tool from experts, like buying bread from a good baker. Use it first, and only make your own when nobody sells what you need.</p>',
    '<p>cuBLAS for GEMM (column major, the Cᵀ = BᵀAᵀ swap), cuFFT plans, cuRAND host and device APIs, cuSPARSE CSR SpMV, Thrust algorithms and CUB two phase calls, with the right -l flags.</p>',
    '<p>Pick data and compute types with cublasGemmEx, batch small GEMMs, fuse epilogues with cuBLASLt or cuDNN graphs, use CUB block primitives inside your own kernels, and adapt CUTLASS kernels for new shapes and types.</p>',
    '<p>Build new kernels from CuTe layouts and the CuTe DSL, fuse GEMMs into attention or mixture of experts, and study how libraries choose kernels with heuristics and autotuning for each GPU.</p>')}
{deep('How cuBLAS picks a kernel', '<p>cuBLAS holds many GEMM kernels with different tile sizes and pipelines. For each call it uses heuristics on the shape, the data types, the alignment and the GPU to choose one. cuBLASLt exposes this choice: you can ask for a list of candidate algorithms and time them yourself, which is a small autotuner. That is why the same call can be much faster on some shapes than on others, and why a padded size such as 4096 often beats 4095.</p>')}
''', kw=['link', '-lcublas', 'undefined reference', 'CMake', 'CUDA::cublas', 'LD_LIBRARY_PATH', 'ladder', 'heuristics', 'autotuning'])

K.quiz('e', 'cuBLAS stores matrices', ['Row major', 'Column major', 'In CSR', 'In any order'], 1, 'Fortran heritage.', 'Element (i, j) is at i + j × lda.')
K.quiz('e', 'Which library does convolutions for PyTorch on NVIDIA GPUs?', ['cuFFT', 'cuDNN', 'cuRAND', 'Thrust'], 1, 'Deep learning.', 'cuDNN.')
K.quiz('e', 'Thrust and CUB need which link flag?', ['-lthrust', '-lcub', 'None, they are headers only', '-lcudart_thrust'], 2, 'Templates.', 'They ship with the toolkit as headers.')
K.quiz('e', 'Which library makes random numbers on the GPU?', ['cuSPARSE', 'cuRAND', 'cuBLAS', 'cuDNN'], 1, 'R for random.', 'Host and device APIs.')
K.quiz('m', 'You pass row major A, B and C straight to cublasSgemm. What do you get?', ['The right answer', 'A transposed or wrong answer', 'A crash always', 'Nothing'], 1, 'It reads the transpose.', 'Use Cᵀ = BᵀAᵀ.')
K.quiz('m', 'Row major C = AB through column major cuBLAS: pass', ['A then B', 'B then A, with m and n swapped', 'Only A', 'A twice'], 1, 'Cᵀ = BᵀAᵀ.', 'No copy, no transpose kernel.')
K.quiz('m', 'Why call cub::DeviceReduce::Sum twice?', ['To check the answer', 'The first call with a null pointer only reports the scratch size', 'For two GPUs', 'It is a bug'], 1, 'Two phase.', 'CUB never allocates by itself.')
K.quiz('m', 'A cuFFT plan is', ['The FFT result', 'A setup made once for a size and type, then executed many times', 'A file', 'A kernel name'], 1, 'Plan once.', 'Execute many.')
K.quiz('h', 'thrust::transform_reduce instead of transform then reduce saves', ['Nothing', 'A temporary array and two of the three passes over memory', 'Only registers', 'The sort'], 1, 'Fusion.', 'Memory bound work gains about 3 times.')
K.quiz('h', 'cuSPARSE CSR stores', ['Every zero', 'Values, their column numbers and row start offsets', 'Only the diagonal', 'A dense copy'], 1, 'Compressed sparse row.', 'rowPtr has rows + 1 entries.')
K.quiz('h', 'A good reason to write your own kernel instead of cuBLAS is', ['cuBLAS is always slow', 'Fusing several steps so the data stays in registers', 'To avoid headers', 'To use row major'], 1, 'Fusion or no library.', 'Always measure against the library.')
K.quiz('x', 'In CUTLASS, a bigger block tile BM × BN gives', ['Less reuse', 'More FLOP per loaded byte, but fewer blocks for the SMs', 'No change', 'More global memory traffic per FLOP'], 1, 'BM BN ÷ (BM + BN).', 'Small problems may then not fill the GPU.')

K.calc('e', 'Column major, lda = 4. Offset of element (2, 3)?', '14', 'i + j × lda.',
       ['2 + 3 × 4.', '= 14.', eq('offset 14')], check=14)
K.calc('e', 'Row major, 4 columns. Offset of element (2, 3)?', '11', 'i × cols + j.',
       ['2 × 4 + 3.', '= 11.', eq('offset 11')], check=11)
K.calc('e', 'FLOPs of a 4096 × 4096 × 4096 GEMM, in GFLOP? (one decimal)', '137.4', '2MNK.',
       ['2 × 4096³ = 1.374 × 10¹¹.', '÷ 10⁹.', eq('137.4 GFLOP')], check=2 * 4096 ** 3 / 1e9, tol=0.05)
K.calc('m', 'That GEMM at 60 TFLOP/s and 80 percent of peak, ms? (two decimals)', '2.86', 'FLOP ÷ (48 × 10¹²).',
       ['48 TFLOP/s used.', '1.374 × 10¹¹ ÷ 4.8 × 10¹³ = 0.00286 s.', eq('2.86 ms')], check=2 * 4096 ** 3 / 48e12 * 1e3, tol=0.005)
K.calc('m', 'Same GEMM with your kernel at 25 percent of peak. How many times slower than at 80 percent?', '3.2', '0.8 ÷ 0.25.',
       ['Time scales with 1 ÷ share.', '0.8 ÷ 0.25.', eq('3.2 times')], check=3.2)
K.calc('m', 'Row major C (512 × 256) through cuBLAS with the swap trick. What is m in the cublasSgemm call?', '256', 'cuBLAS sees Cᵀ.',
       ['Cᵀ is 256 × 512.', 'm is its number of rows.', eq('m = 256')], check=256)
K.calc('m', 'Sum of squares of 10⁸ floats as transform then reduce. MB moved?', '1200', '3 passes of 400 MB.',
       ['Read x, write y, read y.', '3 × 4 × 10⁸ bytes.', eq('1200 MB')], check=1200)
K.calc('m', 'The same fused at 2000 GB/s, ms?', '0.2', '400 MB ÷ 2000 GB/s.',
       ['0.4 GB ÷ 2000 GB/s.', '= 0.0002 s.', eq('0.2 ms')], check=0.2)
K.calc('h', 'CUTLASS with 128 × 128 block tiles on a 4096 × 4096 C. Thread blocks?', '1024', '32 × 32.',
       ['4096 ÷ 128 = 32.', '32 × 32.', eq('1024 blocks')], check=1024)
K.calc('h', 'FLOP per loaded byte for a 128 × 256 tile in FP16? (two decimals)', '85.33', 'BM BN ÷ (BM + BN).',
       ['128 × 256 = 32768.', '÷ 384.', eq('85.33')], check=128 * 256 / 384, tol=0.005)
K.calc('h', 'CSR SpMV, 1 million rows, 10 million nonzeros, FP32 values and int32 indices. MB to read the matrix? (one decimal)', '84.0', 'values + column numbers + row starts.',
       ['Values and columns 10⁷ × 8 = 80 MB.', 'Row starts (10⁶ + 1) × 4 ≈ 4 MB.', eq('84.0 MB')], check=(1e7 * 8 + (1e6 + 1) * 4) / 1e6, tol=0.05)
K.calc('x', 'Strided batched GEMM, 32 heads, each 128 × 64 FP16 matrix A. Stride between A matrices in elements, if packed?', '8192', '128 × 64.',
       ['One matrix holds 128 × 64 values.', 'Packed one after the other.', eq('strideA = 8192')], check=8192)

K.assign('cmidx', 'e', 'Column major offset',
         '<p>Write <code>offset(i, j, ld, order)</code> that returns where element (i, j) lives in memory. order is "col" (offset i + j × ld) or "row" (offset i × ld + j).</p>',
         '''
def offset(i, j, ld, order):
    # your code here
    pass
''', [("offset(2, 3, 4, 'col')", 14), ("offset(2, 3, 4, 'row')", 11), ("offset(0, 0, 9, 'col')", 0), ("offset(1, 0, 5, 'row')", 5)],
         '''
def offset(i, j, ld, order):
    return i + j * ld if order == 'col' else i * ld + j
''', 'Column major walks down a column first.', '<p>ld is the stored height for column major and the stored width for row major.</p>')
K.assign('swap', 'm', 'Row major GEMM through a column major library',
         '<p>The function <code>sgemm_col(m, n, k, A, lda, B, ldb)</code> below behaves like cuBLAS: it reads flat lists column major and returns C (m × n) as a flat column major list. Write <code>matmul_row(M, N, K, A, B)</code> that takes flat row major A (M × K) and B (K × N) and returns C = AB as a flat row major list, by calling <code>sgemm_col</code> once with the swap trick. Do not transpose anything yourself.</p>',
         '''
def sgemm_col(m, n, k, A, lda, B, ldb):
    C = [0] * (m * n)
    for j in range(n):
        for i in range(m):
            C[i + j * m] = sum(A[i + p * lda] * B[p + j * ldb] for p in range(k))
    return C

def matmul_row(M, N, K, A, B):
    # your code here
    pass
''', [("matmul_row(2, 2, 2, [1, 2, 3, 4], [5, 6, 7, 8])", [19, 22, 43, 50]), ("matmul_row(1, 3, 2, [1, 2], [1, 0, 2, 0, 1, 3])", [1, 2, 8]), ("matmul_row(2, 1, 3, [1, 2, 3, 4, 5, 6], [1, 1, 1])", [6, 15])],
         '''
def sgemm_col(m, n, k, A, lda, B, ldb):
    C = [0] * (m * n)
    for j in range(n):
        for i in range(m):
            C[i + j * m] = sum(A[i + p * lda] * B[p + j * ldb] for p in range(k))
    return C

def matmul_row(M, N, K, A, B):
    return sgemm_col(N, M, K, B, N, A, K)
''', 'Cᵀ = BᵀAᵀ: B goes first, m and n swap, and the leading dimensions are the row lengths.', '<p>The column major Cᵀ that comes back is, byte for byte, the row major C.</p>')
K.assign('csr', 'h', 'SpMV in CSR',
         '<p>Write <code>spmv(row_ptr, col, val, x)</code> that returns y = Ax for a matrix in CSR form. Row r holds the values val[row_ptr[r]] to val[row_ptr[r + 1] − 1] in columns col[...].</p>',
         '''
def spmv(row_ptr, col, val, x):
    # your code here
    pass
''', [("spmv([0, 1, 2], [0, 1], [2, 3], [1, 1])", [2, 3]), ("spmv([0, 2, 2, 3], [0, 2, 1], [1, 4, 5], [1, 2, 3])", [13, 0, 10]), ("spmv([0, 0], [], [], [7])", [0])],
         '''
def spmv(row_ptr, col, val, x):
    y = []
    for r in range(len(row_ptr) - 1):
        y.append(sum(val[p] * x[col[p]] for p in range(row_ptr[r], row_ptr[r + 1])))
    return y
''', 'Loop over rows, then over the values of that row.', '<p>On the GPU a simple version gives one thread (or one warp) to each row, which is what cuSPARSE improves on for uneven rows.</p>')

K.must('Use libraries first', 'Write your own kernel only when no library does it, when fusion pays, or when sizes are odd. Measure against the library.')
K.must('cuBLAS', 'Column major, element (i, j) at i + j × lda. Row major C = AB: call with B first and m, n swapped (Cᵀ = BᵀAᵀ). One handle, kept.')
K.must('More libraries', 'cuDNN (graph API, fused deep learning ops), cuFFT (plan then exec), cuRAND (host and device API), cuSPARSE (CSR, SpMV, buffer size first).')
K.must('Thrust and CUB', 'Thrust: STL style algorithms on device_vector. CUB: warp, block and device primitives, two phase temp storage. Both in CCCL, headers only.')
K.must('CUTLASS and CuTe', 'Open, header only GEMM templates: block, warp and instruction tiles plus an epilogue. CuTe layouts are shape and stride.')
K.must('Link flags', '-lcublas -lcublasLt -lcufft -lcurand -lcusparse -lcudnn. CMake: find_package(CUDAToolkit) and CUDA::cublas.')

T = K.topic(
    slug='library-stack', topic='library-stack', step=(11, 'Tools and Python on the GPU', 'gpu-tools', 'Find bugs and bottlenecks with the CUDA tools, then write GPU code from Python.', 'College'),
    title='The CUDA library stack: cuBLAS, cuDNN, Thrust, CUB and CUTLASS', short='Library stack', badge='11.3', minutes=55, added='2026-12-24',
    lead='Learn when not to write your own kernel, call cuBLAS without falling into the column major trap, meet cuDNN, cuFFT, cuRAND and cuSPARSE, use Thrust and CUB for the classic patterns, see how CUTLASS and CuTe build GEMMs, and link it all.',
    desc='When to use a library, cuBLAS levels, column major storage and leading dimensions, the Cᵀ = BᵀAᵀ swap for row major data, cublasSgemm, cublasGemmEx, batched GEMM and cuBLASLt epilogues, cuDNN graphs, cuFFT plans, cuRAND host and device APIs, cuSPARSE CSR SpMV, Thrust algorithms and fusion, CUB primitives with two phase temp storage, CCCL, CUTLASS tiles, CuTe layouts and the CuTe DSL, and link flags with nvcc and CMake.',
    summary='Build or buy, cuBLAS and column major, cuDNN, cuFFT, cuRAND, cuSPARSE, Thrust and CUB, CUTLASS and CuTe, link flags.',
    keywords=['cuBLAS', 'cuDNN', 'cuFFT', 'cuRAND', 'cuSPARSE', 'Thrust', 'CUB', 'CUTLASS', 'CuTe', 'column major', 'link flags'],
    recap='<p>Most fast GPU programs are mostly library calls. Know which library does what, remember that cuBLAS is column major, call CUB twice, link the right -l flags, and write your own kernel only when you can measure a win.</p>')
