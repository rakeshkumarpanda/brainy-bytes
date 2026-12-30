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
<h3>The screw from the shop</h3>
<p>You are building a shelf. You need forty screws. You could buy a piece of steel, a lathe and a thread cutter and make them yourself. It would be interesting. In three weeks you would have forty screws, no two of which would be alike. Or you go to the shop and buy a packet.</p>
<p>Nobody makes screws for a shelf themselves. But with programs people do just that all the time, because writing is so much fun.</p>
<p>You have learned for many chapters how to write fast kernels. And now comes a chapter that says: in most cases, don&rsquo;t. For the most frequent jobs there are libraries. In them are the years of work of people who do nothing else, for each generation of cards anew, and often they are finished before you can buy the card.</p>
{table(['Job', 'Library', 'Header and link flag'], [
    ['Dense matrix multiply and BLAS', 'cuBLAS (and cuBLASLt)', '<code>cublas_v2.h</code>, <code>-lcublas</code> (<code>-lcublasLt</code>)'],
    ['Convolution, attention, normalisation for deep learning', 'cuDNN', '<code>cudnn.h</code>, <code>-lcudnn</code> (separate download)'],
    ['Fast Fourier transform', 'cuFFT', '<code>cufft.h</code>, <code>-lcufft</code>'],
    ['Random numbers', 'cuRAND', '<code>curand.h</code>, <code>-lcurand</code>'],
    ['Sparse matrices', 'cuSPARSE', '<code>cusparse.h</code>, <code>-lcusparse</code>'],
    ['Sort, scan, reduce, histogram', 'Thrust and CUB (part of CCCL)', 'headers only, no link flag'],
    ['Your own GEMM with a twist', 'CUTLASS and CuTe', 'headers only, no link flag']])}
<p>Look through the left-hand column. Multiplying matrices, convolutions, Fourier transforms, random numbers, sparse matrices, sorting, adding up. That is a large part of this course. If your problem is on this list, begin there.</p>
{code('buildbuy')}
<p>The program does a sober calculation. Suppose your own kernel reaches a quarter of what the card can do. For somebody who does this for the first time that would be very good. The library reaches 80 percent. For two tables with 4,096 rows that is 9.2 milliseconds against 2.9. And you have worked on it for two weeks.</p>
<h3>When it is worth it nevertheless</h3>
{steps('Write your own kernel when', [
    '<b>No library does it.</b> Your step is unusual, for example a custom loss or a strange data layout.',
    '<b>Fusion pays.</b> Three library calls each read and write the whole array. One kernel of your own can do all three steps while the data is in registers (the next animation).',
    '<b>The sizes are odd.</b> Libraries tune for common shapes. Very small or very skinny matrices sometimes run better in a kernel made for them.'])}
<p>There are three good reasons. Nobody sells what you need. Or you need three things in a row, and it is cheaper to do them in one go than to go to three shops. Or your size is so odd that nothing fits.</p>
<p>There is also a reason that has nothing to do with speed. A kernel that you have written yourself belongs to you. When there is a new generation of cards, you have to adapt it. When somebody finds a mistake in it, you have to repair it. When you go on holiday, nobody knows how it works. A library belongs to somebody who looks after it. In a private project you may not care about this. In a company it is often the main reason.</p>
<p>Even then, start with the library. It gives you two things for free. A result that is right and with which you can compare. And a time that you have to beat. Without these two you don&rsquo;t know whether your work was worth anything.</p>
{scene('baking your own bread for a picnic', '<p>You could bake bread at home for a picnic, but the baker down the road makes better bread, faster and cheaper, because baking is all he does. You bake at home only when you want a bread nobody sells, or when you can make the sandwich filling and the bread in one go and save a trip. Libraries are the baker.</p>')}
''', kw=['library', 'cuBLAS', 'cuDNN', 'cuFFT', 'cuRAND', 'cuSPARSE', 'Thrust', 'CUB', 'CUTLASS', 'build or buy'])

K.lesson('cublas', 'cuBLAS and the column major trap', f'''
<h3>The crossword read the wrong way</h3>
<p>Somebody gives you a small grid with numbers and says: &ldquo;I&rsquo;ve written it down for you: 1, 2, 3, 4, 5, 6. Two rows, three columns.&rdquo; You write it row by row. First row 1, 2, 3, second row 4, 5, 6. But they meant it column by column. First column 1, 2, second column 3, 4. Both of you have the same six numbers and a different grid.</p>
<p>This is the famous trap with cuBLAS. C++ and Python write row by row. cuBLAS reads column by column, since it follows a very old tradition from the language Fortran.</p>
{viz('colmajor')}
<p>Step through the first example. The numbers lie in the memory one after another, and on the right you see how cuBLAS puts them together. Out of 2 by 3 becomes 3 by 2, lying on its side. This is called the transpose. Then choose the 4 by 4. Now the shape is the same both times, and that is why it is so dangerous. Nothing complains. Every number is there. Only the wrong ones are in the wrong places.</p>
{code('colmajor')}
<h3>Turning it round twice</h3>
<p>You could turn round all of your tables beforehand, but that would cost time. There is a trick that costs nothing.</p>
{fxs(
    fx('Column major address', 'A(i, j) = A[i + j × lda]', 'lda, the leading dimension, is the number of rows as stored.', key=True),
    fx('Row major address', 'A(i, j) = A[i × lda + j]', 'Here lda is the number of columns.', key=True),
    fx('The swap trick', 'C = AB  ⇔  Cᵀ = BᵀAᵀ', 'A row major C is a column major Cᵀ. Ask cuBLAS for BᵀAᵀ by passing B first.', key=True))}
<p>The third line says: if you lay a product on its side, it is the same as laying both of the factors on their sides and exchanging their order. cuBLAS sees everything lying on its side anyway. So you simply give it B first and then A. It calculates a product lying on its side, writes it down lying on its side, and when you read it row by row, it is standing upright again. Two mistakes that cancel each other out.</p>
{cu('gemm_cublas.cu', SGEMM, {
    2: 'The modern cuBLAS header. The old cublas.h API is kept only for old code.',
    9: 'The swap: cuBLAS computes the column major Cᵀ = BᵀAᵀ, which is exactly our row major C.',
    11: 'm and n are swapped: cuBLAS thinks C has N rows and M columns.',
    13: 'The leading dimension of a row major K × N matrix is N, its row length.',
    26: 'cublasCreate allocates resources inside the library. The guide says to call it as few times as you can, one handle per thread.'},
    check=False, out='done')}
<p>In line 9 you see the exchange. In line 11 the sizes are exchanged too. In line 13 is a number that confuses many people, the leading dimension. It simply says how far it is in the memory from the beginning of one row to the beginning of the next. Usually this is the length of the row. If you only want to use a piece out of a larger table, it is the length of the large one.</p>
<p>Do it once with numbers. A has two rows and three columns, B three rows and two. In the memory of A there are 1, 2, 3, 4, 5, 6. cuBLAS sees in it a table with three rows and two columns, 1 and 4 in the first row, 2 and 5 in the second, 3 and 6 in the third. That is A on its side. With B it is the same. Now B on its side has two rows and three columns, and A on its side three rows and two. If you multiply them in this order, B first, it fits together, and a table of 2 by 2 comes out. Had you left A first, a table of 3 by 3 would have come out, and the result would have been written beyond the end of your C.</p>
<p>In line 26 the library is opened. That takes a moment, so do it once at the beginning and not before every call. It is like unlocking the workshop. You don&rsquo;t lock up again after each screw.</p>
{sh('Build it', 'nvcc gemm_cublas.cu -lcublas -o gemm_cublas\n# static linking, as in the cuBLAS guide\nnvcc gemm_cublas.cu -lcublas_static -lculibos -o gemm_cublas')}
<p>There are more calls of this kind. One of them accepts different number formats and so uses the tensor cores. One does a thousand small multiplications in a single launch. One can add something at the end straight away, a bias for example. If you only know <code>cublasSgemm</code>, look at the list once. Often what you need is there, two lines below.</p>
{note('A square matrix is the nastiest case. The shapes match, nothing crashes, and every answer is quietly the transpose. Test against a CPU result first.', 'warn')}
<p>Take the advice in this note literally. Before you use cuBLAS for the first time in a program, calculate a small example with 2 by 3 and 3 by 2 on the CPU and compare all of the numbers. Not with 4 by 4. With a shape at which the mistake shows.</p>
''', kw=['cuBLAS', 'column major', 'row major', 'leading dimension', 'lda', 'cublasSgemm', 'cublasGemmEx', 'batched', 'cuBLASLt', 'epilogue', 'handle'])

K.lesson('more', 'cuDNN, cuFFT, cuRAND and cuSPARSE', f'''
<h3>A walk through the rest of the shop</h3>
<p>The network shop. cuDNN sits underneath PyTorch and all the others. If you call up a convolution there, it is this library that does it. You describe a small chain, for example convolution, bias, ReLU, and it looks for a kernel that does all of it at once. You will rarely call it yourself. But when there is a message with its name in it, you know who is talking.</p>
<p>The sound shop. cuFFT breaks a signal down into its frequencies. That is what your phone does when it recognises a song.</p>
{cu('fft.cu', CUFFT, {
    7: 'A plan for 64 transforms of 4096 complex points each. Planning can be slow, so keep the plan.',
    8: 'Executing the plan is fast. CUFFT_FORWARD or CUFFT_INVERSE. cuFFT does not scale the inverse by 1 ÷ N.'}, check=False)}
<p>It has a peculiarity. In line 7 a plan is made. For this the library considers which way is the best one for exactly this length. That takes time. In line 8 the plan is carried out, and that is fast. So make the plan once and use it a thousand times. Whoever makes a new one in the loop each time is like somebody who gets out the map again at every corner. And if you go there and back, everything is larger by the factor N afterwards. The library doesn&rsquo;t divide. You have to do that yourself.</p>
<p>The dice shop. cuRAND makes random numbers.</p>
{cu('random.cu', CURAND, {
    9: 'The default pseudo random generator. Quasi random generators are also available.',
    10: 'With the same seed you get the same numbers every run, which makes bugs repeatable.',
    11: 'One call writes n numbers straight into GPU memory. No copy from the CPU.'},
    out='made 16777216 random numbers on the GPU')}
<p>In line 10 there is a seed. With the same seed you always get the same numbers. That sounds like the opposite of random, and it is extremely useful. If a simulation goes wrong, you can repeat it exactly. Only take a different one when you really want new dice.</p>
<p>The shop for things full of holes. cuSPARSE calculates with tables in which nearly everything is zero. You wrote such a kernel yourself in chapter 6.1.</p>
{cu('spmv.cu', SPMV, {
    9: 'A CSR descriptor: row starts, column numbers and values, with 32 bit indices and zero based numbering.',
    16: 'Like CUB below, cuSPARSE first tells you how much scratch memory it needs.',
    19: 'The real work: y = alpha × A × x + beta × y.'}, check=False)}
<p>In line 9 the matrix is described: where each row begins, in which column each number is, and the numbers. You know these three lists. In line 16 the library says how much scratch paper it needs. In line 19 it calculates. That it asks for scratch paper first is the custom with several of these libraries. They don&rsquo;t want to fetch memory behind your back.</p>
{note('cuFFT, cuRAND and cuSPARSE come with the CUDA toolkit. cuDNN is a separate download (or a pip package), so check that it is installed before you link it.', 'tip')}
''', kw=['cuDNN', 'graph API', 'fusion', 'cuFFT', 'plan', 'cuRAND', 'host API', 'device API', 'cuSPARSE', 'CSR', 'SpMV'])

K.lesson('thrustcub', 'Thrust and CUB', f'''
<h3>The toolbox and the spare parts</h3>
<p>Thrust is the most comfortable way of using a card from C++. If you know the standard library, you already know it.</p>
{cu('thrust_demo.cu', THRUST, {
    15: 'The vector frees its GPU memory by itself when it goes out of scope.',
    17: 'A full GPU sort in one line. For numbers, Thrust uses a radix sort from CUB underneath.',
    19: 'transform_reduce squares and sums in one pass, without a temporary array.',
    21: 'Reading v[0] from the host copies one float back from the GPU. Do not do this in a loop.'},
    out='largest 1048575, sum 549755289600, sum of squares 3.843e+17')}
<p>In line 15 there is an array whose memory is on the card. In line 17 it is sorted. One line, a million numbers, and underneath a radix sort is running, over which you racked your brains in chapter 6.2. In line 19 everything is squared and added up, in a single pass. In line 21 it says <code>v[0]</code>, and that looks harmless. But one number is being fetched from the card. If you do this in a loop, you have built the slowest program in the world.</p>
<h3>Two trips or one</h3>
{viz('fusedpass')}
<p>Look at the two ways next to each other. First squaring and then adding up: reading, writing, reading again. In one go: reading. With 100 million numbers that is 1.2 gigabytes against 0.4. The result is the same, and it takes a third of the time.</p>
{code('fused')}
<p>That is the most important rule when using Thrust. Look for the call that does two things at once. They have long names, <code>transform_reduce</code>, <code>inclusive_scan_by_key</code>. The long name saves a journey.</p>
<p>Check the output of the program once with a school trick. The numbers from 0 to 1,048,575 are added up. First plus last is 1,048,575, and there are 524,288 such pairs. That makes 549,755,289,600, exactly what it says there. It is good to have such a calculation up your sleeve for every library that you use for the first time. A sum that you know, a sorted list of which you know the first and the last number. It takes two minutes, and after that you trust it.</p>
<p>CUB is one storey lower down. In it are the parts that Thrust is built from. And the nice thing about it: you can use them in your own kernels. A scan within a block, a sum within a warp. You no longer have to write these yourself, and they are right.</p>
{cu('cub_sum.cu', CUB, {
    14: 'With d_temp == nullptr the call only writes the needed size into temp_bytes.',
    17: 'The same call with real scratch memory does the reduction. You can reuse the scratch for later calls.'},
    out='')}
<p>In line 14 the call is made with nothing as scratch paper. The library calculates nothing and only says how much it needs. In line 17 the same call comes once more, this time with paper, and now it calculates. It is like in a restaurant: first you ask how many there are, then you lay the table.</p>
{note('The scratch size it prints depends on the CUB version and the GPU, so it is not shown here. The sum is 0 because the input was set to zeros.', 'tip')}
''', kw=['Thrust', 'device_vector', 'sort', 'reduce', 'transform_reduce', 'CUB', 'BlockReduce', 'DeviceReduce', 'DeviceRadixSort', 'temp storage', 'CCCL', 'libcu++'])

K.lesson('cutlass', 'CUTLASS and CuTe', f'''
<h3>The kit</h3>
<p>Between buying and making everything yourself there is something in the middle. A kit. The parts are cut to size, the holes are drilled, and you can still decide whether there should be a door in it.</p>
<p>CUTLASS is the kit for matrix multiplication. The parts are the same ones that are used inside cuBLAS. You take them if cuBLAS does nearly what you need, but only nearly. A different number format. An additional step at the end. A multiplication in the middle of an attention.</p>
{viz('cutlasstile')}
<p>Go down the levels one after the other. The large table is divided into tiles for the blocks. Each tile into smaller ones for the warps. Each of these into single instructions for the tensor cores. With 4,096 in all directions and tiles of 128 there are 1,024 blocks, and each of them walks 128 steps along K. You know all of this from chapters 5.2 and 9.3. Here somebody has built it in such a way that each part can be exchanged.</p>
{steps('The CUTLASS hierarchy', [
    '<b>Block tile.</b> Each thread block owns a BM × BN tile of C and walks along K in slices of BK, staging A and B tiles through shared memory.',
    '<b>Warp tile.</b> The block tile is shared out between warps. Each warp computes a smaller tile from shared memory into registers.',
    '<b>Instruction tile.</b> Each warp tile is a set of tensor core instructions (mma on Ampere, wgmma on Hopper, tcgen05 on Blackwell).',
    '<b>Epilogue.</b> When the sum is done, the tile is scaled, given a bias or an activation, converted and written out.'])}
{fxs(
    fx('Block tiles', 'tiles = ⌈M ÷ BM⌉ × ⌈N ÷ BN⌉', 'One thread block per tile. Too few tiles and the SMs sit idle.', key=True),
    fx('Reuse per loaded byte (FP16)', 'FLOP ÷ byte = BM × BN ÷ (BM + BN)', 'From 2 BM BN BK operations on (BM + BN) BK values of 2 bytes.', key=True))}
<p>Compare the two formulas. Larger tiles use each number more often, that is good. But there are fewer of them, and at some point there aren&rsquo;t enough to fill all of the rooms. In the second example of the animation you can see just this.</p>
<h3>The idea with the layout</h3>
<p>At the heart of the newer versions is a small thought with a large effect. Row by row, column by column, in tiles, shifted for the windows: all of this is only a rule that makes a place in the memory out of a position. This rule is called a layout. If you have written it down, you can calculate with rules. You can divide one up, put one inside another. And the long lines full of multiplications and additions in which everybody makes mistakes are gone.</p>
{local('CuTe layouts in a few lines', CUTE, 'cpp', 'Needs the CUTLASS headers: git clone https://github.com/NVIDIA/cutlass, then nvcc -std=c++17 -I cutlass/include layouts.cu. It prints each layout as a table of offsets.')}
{setup('CUTLASS on your own machine', [
    ('Get it', '<code>git clone https://github.com/NVIDIA/cutlass</code>. No build is needed to use the headers.'),
    ('Compile', 'Add <code>-I cutlass/include</code> and <code>-std=c++17</code> to nvcc, and the right <code>-arch</code> for your GPU, for example <code>sm_80</code> for an A100.'),
    ('Examples', 'The <code>examples</code> folder has numbered programs from a basic GEMM up to Hopper and Blackwell kernels. Build them with CMake as the README describes.'),
    ('Python', 'The CuTe DSL is installed with pip. Check the CUTLASS docs for the current package name, as it is in beta.')])}
''', kw=['CUTLASS', 'CuTe', 'layout', 'shape', 'stride', 'block tile', 'warp tile', 'epilogue', 'header only', 'CuTe DSL'])

K.lesson('levels', 'Linking, and from intuition to research', f'''
<h3>Header and library</h3>
<p>One last practical matter that costs beginners a whole afternoon. A library has two parts. One says which names there are. The other contains the actual machine code. You include the first at the top of your program. The second you have to name when putting it together, with a small <code>-l</code>.</p>
{sh('Link flags with nvcc and CMake', '# nvcc: one -l flag per library\nnvcc app.cu -lcublas -lcufft -lcurand -lcusparse -o app\n# cuDNN is installed separately\nnvcc app.cu -lcudnn -o app\n# Thrust, CUB and CUTLASS are headers only: no flag\n\n# CMake (FindCUDAToolkit gives imported targets)\nfind_package(CUDAToolkit REQUIRED)\ntarget_link_libraries(app PRIVATE CUDA::cublas CUDA::cufft CUDA::curand CUDA::cusparse)')}
{table(['Error', 'Cause', 'Fix'], [
    ['fatal error: cublas_v2.h: No such file', 'the include path does not have the toolkit headers', 'use nvcc, or add -I to the CUDA include folder'],
    ['undefined reference to cufftPlan1d', 'the library is not linked', 'add -lcufft'],
    ['error while loading shared libraries: libcudnn...', 'the library is not on the run time path', 'install it, or add its folder to LD_LIBRARY_PATH']])}
<p>If you forget the first one, the compiler complains straight away. If you forget the second, the compiler is satisfied, and only at the very end does it say &ldquo;undefined reference&rdquo;. This means: I know the name, but nobody has given me the thing. It is like a menu on which a dish is printed that the kitchen has never heard of.</p>
{ladder(
    '<p>A library is a ready made tool from experts, like buying bread from a good baker. Use it first, and only make your own when nobody sells what you need.</p>',
    '<p>cuBLAS for GEMM (column major, the Cᵀ = BᵀAᵀ swap), cuFFT plans, cuRAND host and device APIs, cuSPARSE CSR SpMV, Thrust algorithms and CUB two phase calls, with the right -l flags.</p>',
    '<p>Pick data and compute types with cublasGemmEx, batch small GEMMs, fuse epilogues with cuBLASLt or cuDNN graphs, use CUB block primitives inside your own kernels, and adapt CUTLASS kernels for new shapes and types.</p>',
    '<p>Build new kernels from CuTe layouts and the CuTe DSL, fuse GEMMs into attention or mixture of experts, and study how libraries choose kernels with heuristics and autotuning for each GPU.</p>')}
{deep('How cuBLAS picks a kernel', '<p>cuBLAS holds many GEMM kernels with different tile sizes and pipelines. For each call it uses heuristics on the shape, the data types, the alignment and the GPU to choose one. cuBLASLt exposes this choice: you can ask for a list of candidate algorithms and time them yourself, which is a small autotuner. That is why the same call can be much faster on some shapes than on others, and why a padded size such as 4096 often beats 4095.</p>')}
<h3>A second example: the boatyard on Syros</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Greek island of Syros, Stamatis repairs wooden boats. His daughter Fotini has studied in Athens and helps him in the summer. A fishing boat has to have 60 new planks and 900 nails.</p>
<p>Stamatis&rsquo;s father still forged the nails himself. There is a box of them in the corner. &ldquo;They were better,&rdquo; says Stamatis. Fotini takes ten of the old ones and ten from the shop and measures. The bought ones are all equally long, and they don&rsquo;t rust. He says nothing more and orders 900.</p>
<p>For the planks she sends a list to the sawmill on the mainland. She writes down the measurements the way she has always done, a row for each plank: length, width, thickness. A week later the sawmill sends its drawing for the first three. They make no sense at all. One is 4 metres long, 4 metres wide and 3.80 thick. The sawmill had read the list column by column. &ldquo;They might have asked,&rdquo; says Fotini. &ldquo;You might have written it above,&rdquo; says Stamatis. From then on it says at the top of every list what the rows are and what the columns are.</p>
<p>One fitting is missing, a bronze part for the rudder. The boat is from 1954, and nobody makes something like that any more. Stamatis is already heating up the forge. &ldquo;Wait,&rdquo; says Fotini. In a catalogue there is a blank that is almost right, only the holes are missing and one side is too long. He drills three holes and files for an afternoon. Otherwise it would have been a week.</p>
<p>In the evening they sit on the quay. &ldquo;So did you make anything yourself at all this summer?&rdquo; asks a neighbour. Stamatis points to the boat, which is floating. &ldquo;One rudder fitting,&rdquo; he says. &ldquo;And that this is a boat again.&rdquo;</p>
<h3>A wrong belief: whoever uses libraries hasn&rsquo;t understood it</h3>
<p>Some people are almost ashamed when they call a finished function. As if it were cheating. But look at what you needed to know in this chapter in order to use them well. Why the result is lying on its side. Why two calls are slower than one. Why a plan is worth it. Why a scan needs scratch paper. Somebody who doesn&rsquo;t know how a card works uses the same libraries and gets a tenth of the speed out of them. Your knowledge isn&rsquo;t there so that you make every screw yourself. It is there so that you recognise a good one, and know when none fits.</p>
<h3>What you should take with you</h3>
<p>First look whether it already exists. cuBLAS multiplies tables but reads column by column, so exchange A and B. cuDNN, cuFFT, cuRAND and cuSPARSE look after networks, frequencies, dice and tables full of zeros. Thrust is comfortable, CUB gives you parts for your own kernels. Put steps together, because each separate call is a journey. CUTLASS is the kit in between. Write something yourself if nobody has it, if merging pays off, or if the size is odd, and then compare it with the library.</p>
<p>Something for today: open one of your older programs and look for a loop that you wrote yourself although there is a function for it. Replace it, compare the result and the time. If your own one was better, be pleased. If it wasn&rsquo;t, be pleased as well. You have one thing less to look after.</p>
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
