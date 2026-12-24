# Chapter 6.1: Sparse matrices and SpMV. Added in the December 2026 gap round. Follows "Programming Massively Parallel
# Processors" (Hwu, Kirk, El Hajj, 4th edition) chapter 14 "Sparse matrix computation" (COO, CSR, ELL, hybrid ELL-COO
# and JDS), UIUC ECE 408 lecture 17 and lab 8, and Bell and Garland, "Implementing Sparse Matrix-Vector Multiplication
# on Throughput-Oriented Processors" (SC09: scalar and vector CSR kernels, ELL, HYB, on a GTX 285 about 16 GFLOP/s
# double precision for structured matrices and about 10 GFLOP/s for unstructured ones). cuSPARSE generic API names
# (cusparseCreateCsr, cusparseCreateDnVec, cusparseSpMV_bufferSize, cusparseSpMV) checked against the cuSPARSE docs.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq, local
from cudakit import cu, sh, nb, flow

K = Kit()

CSR = r'''
#include <cstdio>

// y = A x with A in CSR form. One thread per row (the "scalar" kernel).
__global__ void spmvCsrScalar(int rows, const int *rowPtr, const int *col, const float *val,
                              const float *x, float *y) {
    int r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r < rows) {
        float sum = 0.0f;
        for (int k = rowPtr[r]; k < rowPtr[r + 1]; ++k)   // this row's non zeros
            sum += val[k] * x[col[k]];                      // x is read by column number: a gather
        y[r] = sum;
    }
}

// One warp per row (the "vector" kernel): 32 lanes share a row, then a shuffle sum.
__global__ void spmvCsrVector(int rows, const int *rowPtr, const int *col, const float *val,
                              const float *x, float *y) {
    int warp = (blockIdx.x * blockDim.x + threadIdx.x) / 32;
    int lane = threadIdx.x & 31;
    if (warp < rows) {                                      // the whole warp takes the same branch
        float sum = 0.0f;
        for (int k = rowPtr[warp] + lane; k < rowPtr[warp + 1]; k += 32)
            sum += val[k] * x[col[k]];                      // neighbouring lanes read neighbouring k
        for (int off = 16; off > 0; off >>= 1)
            sum += __shfl_down_sync(0xffffffffu, sum, off);
        if (lane == 0) y[warp] = sum;
    }
}

int main() {
    // the 4 x 4 example of the lesson: rows have 2, 1, 3 and 1 non zeros
    int   hRow[] = {0, 2, 3, 6, 7};
    int   hCol[] = {0, 2, 1, 0, 2, 3, 3};
    float hVal[] = {3, 1, 4, 2, 5, 9, 6};
    float hX[]   = {1, 2, 3, 4};
    int *dRow, *dCol; float *dVal, *dX, *dY, hY[4];
    cudaMalloc(&dRow, sizeof hRow); cudaMalloc(&dCol, sizeof hCol);
    cudaMalloc(&dVal, sizeof hVal); cudaMalloc(&dX, sizeof hX); cudaMalloc(&dY, sizeof hY);
    cudaMemcpy(dRow, hRow, sizeof hRow, cudaMemcpyHostToDevice);
    cudaMemcpy(dCol, hCol, sizeof hCol, cudaMemcpyHostToDevice);
    cudaMemcpy(dVal, hVal, sizeof hVal, cudaMemcpyHostToDevice);
    cudaMemcpy(dX, hX, sizeof hX, cudaMemcpyHostToDevice);
    spmvCsrScalar<<<1, 32>>>(4, dRow, dCol, dVal, dX, dY);
    cudaMemcpy(hY, dY, sizeof hY, cudaMemcpyDeviceToHost);
    printf("scalar y = %.0f %.0f %.0f %.0f\n", hY[0], hY[1], hY[2], hY[3]);
    spmvCsrVector<<<1, 128>>>(4, dRow, dCol, dVal, dX, dY);
    cudaMemcpy(hY, dY, sizeof hY, cudaMemcpyDeviceToHost);
    printf("vector y = %.0f %.0f %.0f %.0f\n", hY[0], hY[1], hY[2], hY[3]);
    cudaFree(dRow); cudaFree(dCol); cudaFree(dVal); cudaFree(dX); cudaFree(dY);
    return 0;
}
'''

ELL = r'''
// ELL: every row padded to K entries, stored column major so that thread r reads element j of row r
// at index j * rows + r. Neighbouring threads (rows) read neighbouring addresses: coalesced.
__global__ void spmvEll(int rows, int K, const int *col, const float *val, const float *x, float *y) {
    int r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r < rows) {
        float sum = 0.0f;
        for (int j = 0; j < K; ++j) {
            int idx = j * rows + r;                 // column major
            int c = col[idx];
            if (c >= 0) sum += val[idx] * x[c];     // padding is marked with column -1
        }
        y[r] = sum;
    }
}

// COO for the leftovers of a hybrid (HYB) matrix: one thread per stored entry, atomics to add into y
__global__ void spmvCooAdd(int nnz, const int *row, const int *col, const float *val, const float *x, float *y) {
    int k = blockIdx.x * blockDim.x + threadIdx.x;
    if (k < nnz) atomicAdd(&y[row[k]], val[k] * x[col[k]]);
}
'''

K.code('build', r'''
# Build CSR from COO triples with a count, an exclusive scan and a scatter (the GPU way)
rows = int(input("rows ") or 4)
trip = [(0, 0, 3), (0, 2, 1), (1, 1, 4), (2, 0, 2), (2, 2, 5), (2, 3, 9), (3, 3, 6)]
count = [0] * rows
for r, c, v in trip:
    count[r] += 1                       # histogram of row numbers (atomics on a GPU)
rowptr, s = [], 0
for n in count:
    rowptr.append(s)                    # exclusive scan
    s += n
rowptr.append(s)
nxt = rowptr[:-1]
col, val = [0] * s, [0] * s
for r, c, v in trip:
    k = nxt[r]; nxt[r] += 1             # each entry takes the next free slot of its row
    col[k], val[k] = c, v
print("rowPtr", rowptr)
print("col   ", col)
print("val   ", val)
x = [1, 2, 3, 4]
y = [sum(val[k] * x[col[k]] for k in range(rowptr[r], rowptr[r + 1])) for r in range(rows)]
print("y = A x =", y)
''', stdin='4\n')

K.code('storage', r'''
# Storage of one sparse matrix in COO, CSR, ELL and dense form (4 byte values and indices)
m = int(input("rows ") or 1_000_000)
nnz = int(input("non zeros ") or 10_000_000)
K = int(input("longest row (ELL width) ") or 60)
B = 4
dense = m * m * B
coo = 3 * nnz * B
csr = (2 * nnz + m + 1) * B
ell = 2 * m * K * B
for name, b in [("dense", dense), ("COO", coo), ("CSR", csr), ("ELL", ell)]:
    print(f"{name:6s} {b / 2**20:14,.1f} MiB")
print("ELL padding share", round(100 * (m * K - nnz) / (m * K), 1), "%")
''', stdin='1000000\n10000000\n60\n')

K.code('imbalance', r'''
# One thread per row: a warp waits for its longest row. Compare busy lanes with lane time spent.
import random
random.seed(int(input("seed ") or 3))
rows = 1024
# power law rows like a social graph: most short, a few very long
lens = [max(1, int(random.paretovariate(1.2))) for _ in range(rows)]
work = sum(lens)
spent = sum(32 * max(lens[w:w + 32]) for w in range(0, rows, 32))
print("non zeros", work, "longest row", max(lens))
print("lane steps used", work, "of", spent, "->", round(100 * work / spent, 1), "% busy")
''', stdin='3\n', long=True)

K.lesson('why', 'Sparse matrices are everywhere', f'''
<p>Most big matrices in real life are almost empty. A matrix is <b>sparse</b> when nearly all its entries are zero, so we store only the non zeros. Three examples you meet every day:</p>
<ul>
<li><b>Social networks.</b> Row i, column j is 1 if person i follows person j. With a billion people, the full table would have 10¹⁸ cells, but each person follows a few hundred others.</li>
<li><b>Web search.</b> Google's original PageRank (Brin and Page, 1998) treats the web as a matrix of links and multiplies it by a vector again and again. Each multiply is one <b>SpMV</b>: sparse matrix times dense vector.</li>
<li><b>Engineering simulation.</b> The finite element method splits a bridge or a car door into small pieces. Each piece only touches its neighbours, so each row of the stiffness matrix has a handful of non zeros. Solvers such as conjugate gradient spend most of their time in SpMV.</li>
</ul>
{fxs(
    fx('Density', 'density = nnz ÷ (m × n)', 'A 10⁶ × 10⁶ matrix with 10⁷ non zeros has density 10⁻⁵.', key=True),
    fx('Work of SpMV', 'FLOPs = 2 × nnz', 'One multiply and one add per stored entry.', key=True),
    fx('Arithmetic intensity (CSR, float)', 'AI ≈ 2 nnz ÷ (8 nnz + 4 m + reads of x) ≈ 0.25 FLOP per byte or less', 'Far left on the roofline (chapter 4.2): SpMV is memory bound.'))}
<p>Because SpMV does only two FLOPs per stored value and reads at least 8 bytes for it (a 4 byte value and a 4 byte column number), its speed is set by memory bandwidth, not by the cores. Every trick in this chapter is about reading fewer bytes, reading them in coalesced order (chapter 3.2), and keeping all 32 lanes of a warp busy.</p>
{scene('a cricket league table of who played whom', '<p>In a league of 1000 school teams, each team plays maybe 12 matches a season. A table of every pair would have a million boxes, and 994,000 of them would stay empty. The scorer simply writes a list: "team 4 against team 17, team 4 against team 230 ...". That list is a sparse matrix. Asking "how many runs did each team score in total?" walks the list once, and that is exactly what SpMV does.</p>')}
''', kw=['sparse matrix', 'SpMV', 'density', 'PageRank', 'social graph', 'finite element', 'memory bound'])

K.lesson('csr', 'COO and CSR: storing only the non zeros', f'''
<p>Take this 4 × 4 matrix with 7 non zeros:</p>
<p><code>[3 0 1 0]  [0 4 0 0]  [2 0 5 9]  [0 0 0 6]</code></p>
<p><b>COO</b> (coordinate) keeps three arrays of length nnz: row, column and value. It is easy to build and to append to, but it stores the row number of every entry.</p>
<p><b>CSR</b> (compressed sparse row) sorts the entries by row and replaces the row array with <code>rowPtr</code> of length m + 1. Row r owns the entries from <code>rowPtr[r]</code> up to <code>rowPtr[r + 1]</code>. For our matrix: <code>rowPtr = [0, 2, 3, 6, 7]</code>, <code>col = [0, 2, 1, 0, 2, 3, 3]</code>, <code>val = [3, 1, 4, 2, 5, 9, 6]</code>.</p>
{viz('sparsefmt')}
{fxs(
    fx('COO storage', 'S = 3 × nnz words', '7 non zeros: 21 words.'),
    fx('CSR storage', 'S = 2 × nnz + m + 1 words', '7 non zeros, 4 rows: 19 words. The saving grows with nnz per row.', key=True),
    fx('Row length', 'len(r) = rowPtr[r + 1] − rowPtr[r]', 'Row 2: 6 − 3 = 3 non zeros.'))}
<p><b>rowPtr is a scan.</b> On the GPU you build CSR from COO in three parallel steps: count the entries of each row (a histogram, chapter 5.5), take the exclusive scan of the counts (that is rowPtr), then scatter each entry into the next free slot of its row. Press Play below to see the scan of the row lengths 2, 1, 3, 1 become the row pointers.</p>
{viz('scan', vals='2, 1, 3, 1', mode='bl')}
{code('build')}
''', kw=['COO', 'CSR', 'rowPtr', 'col', 'val', 'storage', 'exclusive scan', 'build CSR'])

K.lesson('ell', 'ELL, JDS and hybrid: shapes that suit a warp', f'''
<p>CSR is compact, but rows of different length make threads finish at different times, and a warp reading many rows reads scattered addresses. <b>ELL</b> (from ELLPACK) fixes both by padding every row to the same length K, the longest row. It then stores the K columns <b>column major</b>: first element of every row, then the second element of every row, and so on. Thread r reads entry j at index <code>j × m + r</code>, so the 32 threads of a warp read 32 neighbouring words. That is perfectly coalesced.</p>
{fxs(
    fx('ELL storage', 'S = 2 × m × K words', 'Our 4 × 4 example: K = 3, so 24 words, 5 of them padding.', key=True),
    fx('Padding waste', 'waste = (m × K − nnz) ÷ (m × K)', '(12 − 7) ÷ 12 = 42 percent.'),
    fx('JDS storage', 'S = 2 × nnz + m + (K + 1) words', 'Rows sorted by length, no padding, plus a row permutation and a pointer per jagged diagonal.'))}
<p>The danger of ELL is one very long row. If a single row has 1000 entries and all others have 10, every row is padded to 1000. Two fixes:</p>
<ul>
<li><b>Hybrid (HYB)</b>: keep the first K entries of each row in ELL, with K chosen so most rows fit, and put the overflow of the few long rows in COO. Bell and Garland showed HYB is the fastest choice for many unstructured matrices.</li>
<li><b>JDS</b> (jagged diagonal storage): sort rows by length, longest first, then store them column major without padding. Neighbouring threads get rows of similar length, so warps stay balanced. The price is a permutation array to put y back in order.</li>
</ul>
{cu('spmv_ell_coo.cu', ELL, {7: 'K is the same for every row, so every thread runs the same number of steps: no divergence.', 8: 'Column major: entry j of row r is at j × rows + r. Thread r and thread r + 1 read neighbours.', 10: 'Padding entries carry column −1 and are skipped.', 19: 'The COO part of HYB has one thread per leftover entry. Several threads can add to one row, so the add must be atomic.'})}
{table(['Format', 'Storage', 'Coalesced?', 'Balanced warps?', 'Best for'], [
    ['COO', '3 nnz', 'yes (one thread per entry)', 'yes', 'building, very irregular rows'],
    ['CSR', '2 nnz + m + 1', 'scalar: no, vector: yes', 'no', 'general use, libraries'],
    ['ELL', '2 m K', 'yes (column major)', 'yes', 'rows of similar length (stencils, FEM)'],
    ['HYB', 'ELL part + COO part', 'mostly', 'mostly', 'mostly even rows with a few long ones'],
    ['JDS', '2 nnz + m + K + 1', 'yes', 'yes, after sorting', 'skewed rows, when sorting once pays off']])}
{code('storage')}
''', kw=['ELL', 'ELLPACK', 'padding', 'column major', 'HYB', 'hybrid', 'JDS', 'jagged diagonal'])

K.lesson('kernels', 'SpMV kernels: a thread per row or a warp per row', f'''
<p>The simplest CSR kernel gives each row to one thread. It is correct and short, but look at the memory pattern. Thread r reads <code>val[rowPtr[r]]</code>, thread r + 1 reads <code>val[rowPtr[r + 1]]</code>, which may be dozens of entries away. In one step the 32 threads of a warp touch 32 different places, so almost every 32 byte sector loaded brings one useful word. This is the <b>scalar</b> CSR kernel.</p>
<p>The <b>vector</b> CSR kernel gives each row to a whole warp. Lane l reads entries l, l + 32, l + 64 ... of the row, so the warp reads one contiguous run of the row at a time, coalesced. At the end a shuffle reduction (chapter 5.6) adds the 32 partial sums. It wins when rows are long, but wastes lanes when a row has fewer than 32 entries: a row of 4 entries leaves 28 lanes idle.</p>
{cu('spmv_csr.cu', CSR, {6: 'One thread per row.', 9: 'The loop bounds come from rowPtr: no padding needed.', 10: 'x[col[k]] is a gather: neighbouring entries can point anywhere in x. Caches help when columns repeat.', 18: 'Global warp number: 32 threads share one row.', 20: 'The whole warp tests the same row number, so the branch does not split the warp.', 22: 'Lane l starts at entry l and jumps by 32. The warp reads 32 neighbouring entries at a time.', 24: 'Five shuffles add the 32 partial sums into lane 0.'},
   out="""scalar y = 6 8 53 24
vector y = 6 8 53 24""")}
{steps('Check y = A x by hand for row 2', [
    'Row 2 owns entries rowPtr[2] = 3 to rowPtr[3] = 6: positions 3, 4 and 5.',
    'Columns 0, 2, 3 with values 2, 5, 9.',
    'x = [1, 2, 3, 4], so y[2] = 2 × 1 + 5 × 3 + 9 × 4.',
    eq('y[2] = 2 + 15 + 36 = 53')])}
''', kw=['scalar kernel', 'vector kernel', 'one thread per row', 'one warp per row', 'gather', 'coalescing'])

K.lesson('balance', 'Load imbalance: the long row problem', f'''
<p>In a social graph a few people have millions of followers and most have a few hundred. Rows like that follow a <b>power law</b>. With one thread per row, a warp holds 32 rows and runs for as many steps as its <b>longest</b> row, while the other lanes sit idle. One celebrity row can make its whole warp, and so its whole block, finish thousands of steps late.</p>
{viz('spmvrow')}
{fxs(
    fx('Warp time, one thread per row', 'T_warp = max over its 32 rows of len(r)', 'Rows 3, 3, 3, ..., 3, 300: the warp takes 300 steps.', key=True),
    fx('Warp time, one warp per row', 'T_row = ⌈len(r) ÷ 32⌉ + 5', 'A 300 entry row: 10 steps plus 5 shuffles.'),
    fx('Lane efficiency', 'busy = Σ len(r) ÷ (32 × Σ T_warp)', 'The share of lane steps doing a real multiply.'))}
{code('imbalance')}
<p>So which kernel? Short, even rows: scalar CSR or ELL. Long rows: vector CSR. Mixed: HYB, or sort rows into bins by length and launch a different kernel per bin. Libraries go further with <b>merge based</b> SpMV (Merrill and Garland, 2016), which splits the total work (rows plus non zeros) into equal pieces with the same co-rank search you will meet in chapter 6.2, so every thread does the same amount whatever the row lengths.</p>
{note('Bell and Garland (SC09) measured these kernels on a GTX 285 and reached about 16 GFLOP/s in double precision on structured matrices and about 10 GFLOP/s on unstructured ones, which was close to the memory bandwidth limit of that card. The ranking of formats still holds on new GPUs, the absolute numbers do not.', 'tip')}
''', kw=['load imbalance', 'power law', 'longest row', 'lane efficiency', 'binning', 'merge based SpMV'])

K.lesson('lib', 'cuSPARSE and a PageRank loop', f'''
<p>For real work, call <b>cuSPARSE</b>, NVIDIA's sparse library. Its generic API describes the matrix once (CSR, COO and other formats) and picks a tuned kernel. The pattern is always the same: create a handle, describe the matrix and the vectors, ask how much scratch memory the algorithm needs, then run.</p>
{local('SpMV with the cuSPARSE generic API (link with -lcusparse)', """#include <cusparse.h>
cusparseHandle_t h;               cusparseCreate(&h);
cusparseSpMatDescr_t A;           // m x n CSR matrix, int32 indices, float values
cusparseCreateCsr(&A, m, n, nnz, dRowPtr, dCol, dVal,
                  CUSPARSE_INDEX_32I, CUSPARSE_INDEX_32I, CUSPARSE_INDEX_BASE_ZERO, CUDA_R_32F);
cusparseDnVecDescr_t X, Y;
cusparseCreateDnVec(&X, n, dX, CUDA_R_32F);
cusparseCreateDnVec(&Y, m, dY, CUDA_R_32F);
float alpha = 1.0f, beta = 0.0f;  // y = alpha A x + beta y
size_t bytes;  void *buf;
cusparseSpMV_bufferSize(h, CUSPARSE_OPERATION_NON_TRANSPOSE, &alpha, A, X, &beta, Y,
                        CUDA_R_32F, CUSPARSE_SPMV_ALG_DEFAULT, &bytes);
cudaMalloc(&buf, bytes);
cusparseSpMV(h, CUSPARSE_OPERATION_NON_TRANSPOSE, &alpha, A, X, &beta, Y,
             CUDA_R_32F, CUSPARSE_SPMV_ALG_DEFAULT, buf);""", 'cpp', 'Build with nvcc spmv.cu -lcusparse. In Python, CuPy wraps the same library: cupyx.scipy.sparse.csr_matrix(A) @ x.')}
<p><b>PageRank as repeated SpMV.</b> Let M be the link matrix where column j spreads page j\'s score evenly over the pages it links to. Start with every page at 1 ÷ N and repeat <code>p ← d × M p + (1 − d) ÷ N</code>, with damping d = 0.85 from the original paper. Each round is one SpMV plus a cheap vector update, and it stops when p barely changes. On a GPU the vector update is a one line kernel, and the SpMV is the cuSPARSE call above.</p>
{steps('Three pages, one round of PageRank (d = 0.85)', [
    'Page A links to B and C, B links to C, C links to A. Start p = (1/3, 1/3, 1/3).',
    'A receives all of C: 1/3. B receives half of A: 1/6. C receives half of A plus all of B: 1/6 + 1/3 = 1/2.',
    'Damp and add the jump term 0.15 ÷ 3 = 0.05: A = 0.85 × 0.333 + 0.05 = 0.333, B = 0.85 × 0.167 + 0.05 = 0.192, C = 0.85 × 0.5 + 0.05 = 0.475.',
    eq('After one round p ≈ (0.333, 0.192, 0.475), and it still sums to 1')])}
{deep('going deeper: SpMM, SpGEMM and sparsity in AI', '<p>Multiplying a sparse matrix by a dense matrix (SpMM) reuses each loaded non zero for many columns, so its arithmetic intensity is higher. Sparse times sparse (SpGEMM) must first count the output size, often with a scan. In deep learning, NVIDIA Ampere and later tensor cores support 2:4 structured sparsity, where two of every four weights are zero in a fixed pattern, so the hardware can skip them. Graph neural networks spend most of their time in SpMM.</p>')}
''', kw=['cuSPARSE', 'cusparseSpMV', 'generic API', 'PageRank', 'damping', 'SpMM', '2:4 sparsity'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Most big tables are almost empty, so you write down only the filled boxes, like a list of matches instead of a grid of every pair.</p>',
    '<p>COO, CSR (rowPtr from a scan), ELL (padded, column major), HYB and JDS. Scalar CSR is one thread per row, vector CSR one warp per row. SpMV is memory bound with AI near 0.25 or less.</p>',
    '<p>Pick the format from the row length distribution: ELL for even rows, vector CSR for long rows, HYB or binning for power law graphs. Reorder rows and columns (for example reverse Cuthill McKee) to improve reuse of x in cache.</p>',
    '<p>Merge path SpMV balances work exactly. Compressed formats such as SELL-C-σ (sorted, sliced ELL) and block formats (BSR) are used in HPC solvers. Research targets SpGEMM, mixed precision iterative solvers and sparse attention.</p>')}
''', kw=['ladder', 'SELL-C-sigma', 'BSR', 'reordering', 'SpGEMM'])

K.quiz('e', 'A matrix is sparse when', ['It is square', 'Most entries are zero', 'It is symmetric', 'It is small'], 1, 'Mostly empty.', 'So we store only non zeros.')
K.quiz('e', 'SpMV means', ['Sparse matrix times dense vector', 'Sparse matrix times sparse matrix', 'A sorting step', 'A matrix inverse'], 0, 'The core of PageRank.', 'y = A x with A sparse.')
K.quiz('e', 'In CSR, rowPtr has length', ['nnz', 'm', 'm + 1', '2 nnz'], 2, 'One more than the rows.', 'rowPtr[m] = nnz.')
K.quiz('e', 'Row r of a CSR matrix holds the entries', ['rowPtr[r] to rowPtr[r + 1] − 1', '0 to r', 'r × n to r × n + n', 'col[r] to col[r + 1]'], 0, 'Start and end pointers.', 'Half open range.')
K.quiz('m', 'rowPtr is the exclusive scan of', ['The values', 'The column numbers', 'The row lengths', 'x'], 2, 'Where each row starts.', 'Sum of earlier row lengths.')
K.quiz('m', 'Why is SpMV memory bound?', ['It uses doubles', 'About 2 FLOPs per 8 or more bytes read', 'It needs atomics', 'It cannot be parallel'], 1, 'Low AI.', 'About 0.25 FLOP per byte or less.')
K.quiz('m', 'ELL is stored column major so that', ['It uses less memory', 'Neighbouring threads read neighbouring addresses', 'Rows can be sorted', 'It avoids padding'], 1, 'Coalescing.', 'Index j × m + r.')
K.quiz('m', 'The weak point of ELL is', ['Uncoalesced reads', 'Padding when one row is much longer than the rest', 'It needs atomics', 'It cannot store floats'], 1, 'K is the longest row.', 'HYB moves the overflow to COO.')
K.quiz('h', 'The scalar CSR kernel reads val in a pattern that is', ['Perfectly coalesced', 'Scattered: each thread starts at a different row', 'Broadcast', 'Always cached'], 1, 'One row per thread.', 'The vector kernel fixes it for long rows.')
K.quiz('h', 'With one thread per row, the time of a warp is set by', ['Its shortest row', 'Its average row', 'Its longest row', 'The number of columns'], 2, 'Everyone waits.', 'Load imbalance.')
K.quiz('h', 'The vector (warp per row) kernel wastes most lanes when', ['Rows are long', 'Rows have far fewer than 32 entries', 'The matrix is square', 'x is large'], 1, 'Idle lanes.', 'A 4 entry row uses 4 of 32 lanes.')
K.quiz('x', 'In HYB, the COO part needs atomicAdd into y because', ['COO is slow', 'Several threads can add entries of the same row', 'ELL uses atomics too', 'y is in shared memory'], 1, 'One thread per entry.', 'Entries of one row may land in different threads.')
K.quiz('x', 'JDS keeps warps balanced by', ['Padding', 'Sorting rows by length so neighbours have similar lengths', 'Using atomics', 'Splitting columns'], 1, 'Jagged diagonals.', 'Then storing column major.')
K.quiz('x', 'Merge based SpMV splits work by', ['Rows only', 'Non zeros only', 'Rows plus non zeros, in equal shares found by a co-rank search', 'Columns'], 2, 'Merge path.', 'Every thread gets the same amount of work.')

K.calc('e', 'A 1000 × 1000 matrix has 5000 non zeros. Density in percent? (one decimal)', '0.5', 'nnz ÷ (m × n).',
       ['5000 ÷ 1,000,000 = 0.005.', '× 100.', eq('0.5 percent')], check=100 * 5000 / 10**6, tol=0.05)
K.calc('e', 'FLOPs of one SpMV with 7 non zeros?', '14', '2 × nnz.',
       ['One multiply and one add each.', '2 × 7.', eq('14')], check=14)
K.calc('e', 'CSR words for m = 4, nnz = 7?', '19', '2 nnz + m + 1.',
       ['2 × 7 = 14.', '+ 4 + 1.', eq('19')], check=19)
K.calc('e', 'COO words for nnz = 7?', '21', '3 × nnz.',
       ['Row, column, value.', '3 × 7.', eq('21')], check=21)
K.calc('m', 'Row lengths 2, 1, 3, 1. rowPtr[3]?', '6', 'Exclusive scan.',
       ['rowPtr = [0, 2, 3, 6, 7].', 'Index 3.', eq('6')], check=6)
K.calc('m', 'ELL words for m = 4 and longest row K = 3?', '24', '2 × m × K.',
       ['4 × 3 = 12 slots.', 'Value and column each.', eq('24')], check=24)
K.calc('m', 'Padding share of that ELL matrix in percent? (nearest whole)', '42', '(12 − 7) ÷ 12.',
       ['12 slots, 7 used.', '5 ÷ 12 = 0.417.', eq('42 percent')], check=100 * 5 / 12, tol=0.5)
K.calc('m', 'Row 0 of the example: entries (col 0, 3) and (col 2, 1), x = [1, 2, 3, 4]. y[0]?', '6', '3 × 1 + 1 × 3.',
       ['3 × x[0] = 3.', '1 × x[2] = 3.', eq('6')], check=3 * 1 + 1 * 3)
K.calc('h', 'Row 2: (col 0, 2), (col 2, 5), (col 3, 9). y[2]?', '53', '2 × 1 + 5 × 3 + 9 × 4.',
       ['2 + 15 = 17.', '+ 36.', eq('53')], check=2 * 1 + 5 * 3 + 9 * 4)
K.calc('h', 'm = 10⁶, nnz = 10⁷, 4 byte words. CSR size in MiB? (one decimal)', '80.1', '(2 nnz + m + 1) × 4 ÷ 2²⁰.',
       ['2 × 10⁷ + 10⁶ + 1 = 21,000,001 words.', '× 4 = 84,000,004 bytes.', eq('÷ 1,048,576 = 80.1 MiB')], check=(2 * 10**7 + 10**6 + 1) * 4 / 2**20, tol=0.05)
K.calc('h', 'Same matrix, longest row 60. ELL size in MiB? (one decimal)', '457.8', '2 × m × K × 4.',
       ['2 × 10⁶ × 60 = 1.2 × 10⁸ words.', '× 4 = 4.8 × 10⁸ bytes.', eq('÷ 2²⁰ = 457.8 MiB, almost 6 times CSR')], check=2 * 10**6 * 60 * 4 / 2**20, tol=0.05)
K.calc('h', 'A warp of 32 rows: 31 rows of length 3 and one of 300. Lane efficiency with one thread per row, percent? (one decimal)', '4.1', 'work ÷ (32 × 300).',
       ['Work = 31 × 3 + 300 = 393.', 'Lane steps = 32 × 300 = 9600.', eq('393 ÷ 9600 = 4.1 percent')], check=100 * 393 / 9600, tol=0.05)
K.calc('x', 'Vector kernel, a 300 entry row: loop steps per lane?', '10', '⌈300 ÷ 32⌉.',
       ['300 ÷ 32 = 9.4.', 'Round up.', eq('10 steps, then 5 shuffles')], check=-(-300 // 32))
K.calc('x', 'PageRank with 3 pages, one round from (1/3, 1/3, 1/3), d = 0.85. Score of page C? (three decimals)', '0.475', '0.85 × 0.5 + 0.05.',
       ['C receives 1/6 + 1/3 = 0.5.', '0.85 × 0.5 = 0.425.', eq('+ 0.05 = 0.475')], check=0.85 * 0.5 + 0.05, tol=0.0005)

K.assign('csr', 'e', 'Dense to CSR',
         '<p>Write <code>to_csr(A)</code> for a dense matrix given as a list of rows. Return <code>[rowPtr, col, val]</code> keeping only non zero entries, row by row, columns in order.</p>',
         '''
def to_csr(A):
    # your code here
    pass
''', [("to_csr([[3, 0, 1, 0], [0, 4, 0, 0], [2, 0, 5, 9], [0, 0, 0, 6]])", [[0, 2, 3, 6, 7], [0, 2, 1, 0, 2, 3, 3], [3, 1, 4, 2, 5, 9, 6]]),
      ("to_csr([[0, 0], [0, 0]])", [[0, 0, 0], [], []]), ("to_csr([[7]])", [[0, 1], [0], [7]])],
         '''
def to_csr(A):
    rowptr, col, val = [0], [], []
    for row in A:
        for c, v in enumerate(row):
            if v != 0:
                col.append(c)
                val.append(v)
        rowptr.append(len(val))
    return [rowptr, col, val]
''', 'Append to col and val, then push the running length.', '<p>rowPtr[r + 1] is simply how many non zeros have been stored after row r.</p>')
K.assign('spmv', 'm', 'SpMV from CSR',
         '<p>Write <code>spmv(rowptr, col, val, x)</code> returning y = A x as a list, one entry per row (the scalar kernel, one row at a time).</p>',
         '''
def spmv(rowptr, col, val, x):
    # your code here
    pass
''', [("spmv([0, 2, 3, 6, 7], [0, 2, 1, 0, 2, 3, 3], [3, 1, 4, 2, 5, 9, 6], [1, 2, 3, 4])", [6, 8, 53, 24]),
      ("spmv([0, 0, 1], [1], [5], [2, 3])", [0, 15])],
         '''
def spmv(rowptr, col, val, x):
    return [sum(val[k] * x[col[k]] for k in range(rowptr[r], rowptr[r + 1])) for r in range(len(rowptr) - 1)]
''', 'Loop k from rowptr[r] to rowptr[r + 1].', '<p>An empty row gives 0, which the loop handles with no special case.</p>')
K.assign('ell', 'h', 'CSR to column major ELL',
         '<p>Write <code>to_ell(rowptr, col, val)</code>. K is the longest row. Return <code>[K, ecol, eval]</code> where both lists have m × K entries in column major order (entry j of row r at j × m + r), padding with column −1 and value 0.</p>',
         '''
def to_ell(rowptr, col, val):
    # your code here
    pass
''', [("to_ell([0, 2, 3, 6, 7], [0, 2, 1, 0, 2, 3, 3], [3, 1, 4, 2, 5, 9, 6])", [3, [0, 1, 0, 3, 2, -1, 2, -1, -1, -1, 3, -1], [3, 4, 2, 6, 1, 0, 5, 0, 0, 0, 9, 0]]),
      ("to_ell([0, 1, 1], [0], [8])", [1, [0, -1], [8, 0]])],
         '''
def to_ell(rowptr, col, val):
    m = len(rowptr) - 1
    K = max(rowptr[r + 1] - rowptr[r] for r in range(m))
    ecol, evals = [-1] * (m * K), [0] * (m * K)
    for r in range(m):
        for j, k in enumerate(range(rowptr[r], rowptr[r + 1])):
            ecol[j * m + r] = col[k]
            evals[j * m + r] = val[k]
    return [K, ecol, evals]
''', 'Fill padded lists, then place entry j of row r at j × m + r.', '<p>Column major order is what makes thread r and thread r + 1 read neighbouring addresses.</p>')

K.must('Formats', 'COO 3 nnz. CSR 2 nnz + m + 1 with rowPtr = exclusive scan of row lengths. ELL 2 m K padded, column major. HYB = ELL + COO. JDS = sorted rows, no padding.')
K.must('Work and limit', 'SpMV does 2 nnz FLOPs and reads at least 8 bytes per non zero: memory bound.')
K.must('Kernels', 'Scalar CSR: thread per row, scattered reads. Vector CSR: warp per row, coalesced, shuffle sum, idle lanes on short rows.')
K.must('Imbalance', 'One thread per row: warp time = its longest row. Fix with HYB, JDS, binning or merge based SpMV.')
K.must('Library', 'cuSPARSE generic API: cusparseCreateCsr, cusparseCreateDnVec, cusparseSpMV_bufferSize, cusparseSpMV.')

T = K.topic(
    slug='spmv', topic='spmv', step=(6, 'Irregular parallel patterns', 'gpu-irregular', 'Work that does not fit a neat grid: sparse matrices, merging and sorting, and walking graphs with thousands of threads.', 'College and masters'),
    title='Sparse matrices and SpMV', short='Sparse matrices', badge='6.1', minutes=55, added='2026-12-24',
    lead='Store only the non zeros of huge, mostly empty matrices (social graphs, PageRank, simulations), compare COO, CSR, ELL, HYB and JDS, write SpMV kernels with a thread or a warp per row, and fight load imbalance.',
    desc='Sparse matrices in real life, density and arithmetic intensity, COO and CSR with rowPtr from a scan, building CSR on the GPU, ELL with padding and column major layout, hybrid ELL plus COO, JDS, scalar and vector CSR kernels, load imbalance on power law rows, merge based SpMV, cuSPARSE and PageRank.',
    summary='COO, CSR, ELL, HYB and JDS, SpMV kernels, load imbalance and cuSPARSE.',
    keywords=['sparse matrix', 'SpMV', 'CSR', 'ELL', 'COO', 'JDS', 'HYB', 'cuSPARSE', 'PageRank', 'load imbalance'],
    recap='<p>Sparse matrices store only non zeros. CSR is the general format, ELL and JDS give warps even work, and SpMV is memory bound, so coalesced reads and balanced warps decide the speed.</p>')
