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
<h3>Who owes whom in the village shop</h3>
<p>The shopkeeper in a small village lets people put things on the slate. She could keep a large book for it, a page for each customer, and on each page a line for each of her 600 articles. Anna, flour: nothing. Anna, sugar: nothing. Anna, lamp oil: two bottles. Anna, nails: nothing. By the end of the year she would have written &ldquo;nothing&rdquo; half a million times.</p>
<p>She doesn&rsquo;t do that, of course. For Anna she writes: lamp oil, two. And underneath: soap, one. That&rsquo;s it. Whatever isn&rsquo;t written down is nothing.</p>
<p>A table in which nearly everything is zero is called sparse. And the astonishing thing is that nearly all the large tables in the world are sparse.</p>
<p>Social networks. A row for each person, a column for each person, and a 1 where somebody follows somebody. With a thousand million people that would be a table with a 1 and eighteen zeros of fields. But each follows a few hundred. The remainder is empty.</p>
<p>Web search. The method with which Google began in 1998 looks at the internet as a table: which page links to which one. It multiplies this table by a list of scores, again and again, until the scores no longer change.</p>
<p>Engineering. If you want to know whether a bridge will hold, you divide it into small pieces. Each piece only touches its neighbours. So in each row there are a dozen numbers, and the rest is zero.</p>
<p>In all three cases the same calculation is done: sparse matrix times vector, SpMV for short. It is probably calculated more often than anything else in engineering.</p>
{fxs(
    fx('Density', 'density = nnz ÷ (m × n)', 'A 10⁶ × 10⁶ matrix with 10⁷ non zeros has density 10⁻⁵.', key=True),
    fx('Work of SpMV', 'FLOPs = 2 × nnz', 'One multiply and one add per stored entry.', key=True),
    fx('Arithmetic intensity (CSR, float)', 'AI ≈ 2 nnz ÷ (8 nnz + 4 m + reads of x) ≈ 0.25 FLOP per byte or less', 'Far left on the roofline (chapter 4.2): SpMV is memory bound.'))}
<p>The first line says how empty a table is. The second says how much there is to do: a multiplication and an addition for every entry that really exists. The zeros cost nothing, because they aren&rsquo;t there.</p>
<p>The third line is the bad news. For each entry you have to fetch at least two things, the number itself and the note saying which column it belongs to. That is eight bytes for two calculations, so 0.25 at best. In the room with the sloping roof from chapter 4.2 you are standing right against the wall. The calculating units have next to nothing to do. So everything in this chapter is about one thing only: carrying fewer bytes, and carrying them in full boxes.</p>
{scene('a cricket league table of who played whom', '<p>In a league of 1000 school teams, each team plays maybe 12 matches a season. A table of every pair would have a million boxes, and 994,000 of them would stay empty. The scorer simply writes a list: "team 4 against team 17, team 4 against team 230 ...". That list is a sparse matrix. Asking "how many runs did each team score in total?" walks the list once, and that is exactly what SpMV does.</p>')}
''', kw=['sparse matrix', 'SpMV', 'density', 'PageRank', 'social graph', 'finite element', 'memory bound'])

K.lesson('csr', 'COO and CSR: storing only the non zeros', f'''
<h3>Two ways to keep a slate</h3>
<p>The shopkeeper can keep her notes in two ways. In the first she writes down one line after another as it happens: Anna, lamp oil, 2. Bert, nails, 50. Anna, soap, 1. Each line stands for itself. New ones are simply added at the bottom. But if you want to know what Anna owes, you have to go through everything, and Anna&rsquo;s name is on it a hundred times.</p>
<p>In the second she sorts the slips by person and puts a register in front: Anna from line 1, Bert from line 14, Clara from line 15. Now the name no longer has to stand on every line. And whoever is looking for Anna turns to line 1 and reads as far as Bert begins.</p>
<p>The first way is called COO, the second CSR. Our small example matrix has four rows and seven entries:</p>
<p>[3 0 1 0] [0 4 0 0] [2 0 5 9] [0 0 0 6]</p>
<p>In CSR the register is called <code>rowPtr</code>. It says 0, 2, 3, 6, 7. Row 0 begins at place 0, row 1 at 2, row 2 at 3, row 3 at 6. And the last number, 7, isn&rsquo;t a row at all. It says where everything ends. It is always one longer than the number of rows, and that is practical, because then for each row the same question works: from here to where the next one begins.</p>
{viz('sparsefmt')}
<p>Go through the seven entries with Step and look at how the arrays fill up. Then choose a different format above and go through again. Try a matrix of your own as well, with an empty row in it. In CSR an empty row simply means that two numbers in the register are the same.</p>
{fxs(
    fx('COO storage', 'S = 3 × nnz words', '7 non zeros: 21 words.'),
    fx('CSR storage', 'S = 2 × nnz + m + 1 words', '7 non zeros, 4 rows: 19 words. The saving grows with nnz per row.', key=True),
    fx('Row length', 'len(r) = rowPtr[r + 1] − rowPtr[r]', 'Row 2: 6 − 3 = 3 non zeros.'))}
<p>For such a small matrix the saving is a joke, 19 against 21. With ten entries per row it is 21 against 30. The more there is in a row, the more often the name is saved.</p>
<h3>The register is an old acquaintance</h3>
<p>How do you make a register out of unsorted slips? You count how many slips each person has: 2, 1, 3, 1. Then you add up as you go along, without your own: 0, 2, 3, 6. That is an exclusive scan, exactly as in chapter 5.5 with the seats in the theatre and the photos in the album.</p>
{viz('scan', vals='2, 1, 3, 1', mode='bl')}
<p>Play it through. At the bottom come the numbers that you have just seen in <code>rowPtr</code>.</p>
{code('build')}
<p>The program does it in three steps, and all three can be done by many workers at the same time. Count, that is a histogram. Scan. Put each entry in the next free place of its row. At the end it calculates A times x as a test, and the result is 6, 8, 53, 24. Remember the 53. In the next lesson but one we will work it out by hand.</p>
''', kw=['COO', 'CSR', 'rowPtr', 'col', 'val', 'storage', 'exclusive scan', 'build CSR'])

K.lesson('ell', 'ELL, JDS and hybrid: shapes that suit a warp', f'''
<h3>Egg boxes for eggs of all sizes</h3>
<p>If you want to stack eggs, the easiest thing is to have boxes with the same number of hollows everywhere. If somebody only has seven eggs, three hollows remain empty. In return you can stack them, count them and carry them without looking inside.</p>
<p>CSR has no hollows. Everything lies close together, and that is economical. But each row begins somewhere, and the 32 workers of a warp, who each have a row of their own, reach for 32 places that have nothing to do with each other. Nearly every box from the memory contains one useful number.</p>
<p>ELL makes egg boxes. It looks for the longest row and fills up all of the others to that length. And then comes the real trick. It doesn&rsquo;t store row after row but first the first entry of every row, then the second of every row. So worker 0 and worker 1 reach for places that are next to each other. Four boxes for 32 workers, as it should be.</p>
{fxs(
    fx('ELL storage', 'S = 2 × m × K words', 'Our 4 × 4 example: K = 3, so 24 words, 5 of them padding.', key=True),
    fx('Padding waste', 'waste = (m × K − nnz) ÷ (m × K)', '(12 − 7) ÷ 12 = 42 percent.'),
    fx('JDS storage', 'S = 2 × nnz + m + (K + 1) words', 'Rows sorted by length, no padding, plus a row permutation and a pointer per jagged diagonal.'))}
<p>In our example the longest row has three entries. So 4 times 3 is 12 places for 7 numbers. Nearly half stays empty. Whether that is a lot depends on what you compare it with.</p>
<p>It becomes bad when a single row is far longer than all of the others. If one person has a thousand entries and everybody else has ten, a thousand hollows have to be set up for everybody. There are two ways out of this. In the first, called hybrid, you make the boxes so large that most of them fit in, and the few eggs that are left over are put in a basket of their own, in COO. In the second, JDS, the rows are first sorted by length. Then those of similar length stand next to each other, and one doesn&rsquo;t need any hollows.</p>
{cu('spmv_ell_coo.cu', ELL, {7: 'K is the same for every row, so every thread runs the same number of steps: no divergence.', 8: 'Column major: entry j of row r is at j × rows + r. Thread r and thread r + 1 read neighbours.', 10: 'Padding entries carry column −1 and are skipped.', 19: 'The COO part of HYB has one thread per leftover entry. Several threads can add to one row, so the add must be atomic.'})}
<p>In line 8 there is the index that makes the difference: <code>j * rows + r</code>. The <code>r</code>, the worker&rsquo;s number, stands alone. You know what that means. In line 10 empty hollows are skipped. Below that is the basket. Here several workers can meet at the same row, and so an atomic addition is needed.</p>
{table(['Format', 'Storage', 'Coalesced?', 'Balanced warps?', 'Best for'], [
    ['COO', '3 nnz', 'yes (one thread per entry)', 'yes', 'building, very irregular rows'],
    ['CSR', '2 nnz + m + 1', 'scalar: no, vector: yes', 'no', 'general use, libraries'],
    ['ELL', '2 m K', 'yes (column major)', 'yes', 'rows of similar length (stencils, FEM)'],
    ['HYB', 'ELL part + COO part', 'mostly', 'mostly', 'mostly even rows with a few long ones'],
    ['JDS', '2 nnz + m + K + 1', 'yes', 'yes, after sorting', 'skewed rows, when sorting once pays off']])}
<p>There is no best format in this table. There is only one that suits your rows. If they are all about the same length, as with the bridge, take ELL. If they are wildly different, as with people on the internet, ELL is a disaster.</p>
{code('storage')}
<p>A million rows, ten million entries, the longest row has sixty. As a complete table it would be 3.8 million megabytes. In CSR it is 80, in ELL 458, of which five sixths is air. If the longest row had only twelve entries, ELL would be at 92 and would probably win.</p>
''', kw=['ELL', 'ELLPACK', 'padding', 'column major', 'HYB', 'hybrid', 'JDS', 'jagged diagonal'])

K.lesson('kernels', 'SpMV kernels: a thread per row or a warp per row', f'''
<h3>One postman per street or one team per street</h3>
<p>A town has streets of very different lengths. You can give each postman a street of his own. Or all 32 postmen go into one street together, each takes every thirty-second house, and then they go on to the next street.</p>
<p>If there are long avenues, the second is quicker. If there are only alleys with three houses, 29 postmen are standing around at every corner.</p>
<p>These are the two kernels for CSR. In the first, called scalar, a row belongs to one worker. In the second, called vector, it belongs to an entire warp.</p>
{cu('spmv_csr.cu', CSR, {6: 'One thread per row.', 9: 'The loop bounds come from rowPtr: no padding needed.', 10: 'x[col[k]] is a gather: neighbouring entries can point anywhere in x. Caches help when columns repeat.', 18: 'Global warp number: 32 threads share one row.', 20: 'The whole warp tests the same row number, so the branch does not split the warp.', 22: 'Lane l starts at entry l and jumps by 32. The warp reads 32 neighbouring entries at a time.', 24: 'Five shuffles add the 32 partial sums into lane 0.'},
   out="""scalar y = 6 8 53 24
vector y = 6 8 53 24""")}
<p>Read the first one. It is short and correct. In line 9 you see the loop from here to where the next one begins. In line 10 something happens that you should look at twice: <code>x[col[k]]</code>. First you read which column it is, and only then can you fetch the number from x. The address isn&rsquo;t known until you have fetched something. This is called a gather, and it is the reason why sparse calculations are awkward for every computer. Nobody can foresee where it will go next.</p>
<p>In the second kernel the 32 stand side by side in one row. Lane 0 takes entries 0, 32, 64, lane 1 takes 1, 33, 65. So at every moment they are reading 32 neighbouring values. At the end the 32 partial sums are brought together with five shuffles. You know that part from chapter 5.6, word for word.</p>
{steps('Check y = A x by hand for row 2', [
    'Row 2 owns entries rowPtr[2] = 3 to rowPtr[3] = 6: positions 3, 4 and 5.',
    'Columns 0, 2, 3 with values 2, 5, 9.',
    'x = [1, 2, 3, 4], so y[2] = 2 × 1 + 5 × 3 + 9 × 4.',
    eq('y[2] = 2 + 15 + 36 = 53')])}
<p>Check the number 53 with a pencil. The register says from 3 to 6. There lie the values 2, 5 and 9 with the columns 0, 2 and 3. x is 1, 2, 3, 4. So 2 times 1, 5 times 3, 9 times 4. If you can do this for row 2, you have understood CSR.</p>
<h3>Why x is a problem of its own</h3>
<p>Even if the matrix itself is read beautifully, the values from x come from everywhere. If neighbouring rows use similar columns, as with the bridge, the cache helps. Then the number that my neighbour has just fetched is useful to me as well. If the columns are scattered at random, every access goes into the cellar. People therefore often renumber the rows and columns beforehand so that everything that belongs together also lies together. The matrix stays the same, only the names are different. That can speed the whole thing up by a factor of two, without changing a single line in the kernel.</p>
''', kw=['scalar kernel', 'vector kernel', 'one thread per row', 'one warp per row', 'gather', 'coalescing'])

K.lesson('balance', 'Load imbalance: the long row problem', f'''
<h3>A coach party with one person who photographs everything</h3>
<p>A coach stops at a viewpoint. Thirty-one people look for three minutes and get in again. One takes photos of every flower. The coach leaves after three hundred minutes.</p>
<p>If each worker has a row of their own, a warp waits for its longest one. In social networks that isn&rsquo;t an exception but the rule. Most people have a few hundred followers, and some have fifty million. If such a row falls into a warp, 31 others wait, and with them the entire block, and with that perhaps the entire kernel.</p>
{viz('spmvrow')}
<p>At the start 31 rows have 3 entries and one has 300. At the top each lane has its own row, and nearly all of it is empty waiting. At the bottom the entire warp takes the rows one after another. Then try the row length 5 for everybody. Now the top one wins, because for five entries it isn&rsquo;t worth bringing 32 people. With 200 for everybody it is the other way round again.</p>
{fxs(
    fx('Warp time, one thread per row', 'T_warp = max over its 32 rows of len(r)', 'Rows 3, 3, 3, ..., 3, 300: the warp takes 300 steps.', key=True),
    fx('Warp time, one warp per row', 'T_row = ⌈len(r) ÷ 32⌉ + 5', 'A 300 entry row: 10 steps plus 5 shuffles.'),
    fx('Lane efficiency', 'busy = Σ len(r) ÷ (32 × Σ T_warp)', 'The share of lane steps doing a real multiply.'))}
<p>Work out the example from the animation. At the top it is 300 steps. At the bottom every short row costs one step plus five for the adding up, that is 6, times 31 is 186. The long one takes 10 plus 5. Together 201. Better, but not by a lot. With so many short rows the adding up eats up the advantage.</p>
{code('imbalance')}
<p>The program makes up a thousand rows as they occur in social networks, most of them tiny, one with 226. And then it counts: 8.9 percent of the lanes were doing something useful. For more than nine tenths of the time people were sitting in the coach.</p>
<p>So which one do you take? Short rows of equal length: one each, or ELL. Long rows: a team. All mixed up: sort them into groups by length and start a kernel of its own for each group. Or you take the finest solution, which is called merge based SpMV. Here the work isn&rsquo;t divided up by rows but by quantity. Everybody gets the same number of entries, even if that begins in the middle of one row and ends in the middle of another. For that you have to be able to find quickly where the 5,000th piece of work begins, and that is precisely what the next chapter is about.</p>
{note('Bell and Garland (SC09) measured these kernels on a GTX 285 and reached about 16 GFLOP/s in double precision on structured matrices and about 10 GFLOP/s on unstructured ones, which was close to the memory bandwidth limit of that card. The ranking of formats still holds on new GPUs, the absolute numbers do not.', 'tip')}
''', kw=['load imbalance', 'power law', 'longest row', 'lane efficiency', 'binning', 'merge based SpMV'])

K.lesson('lib', 'cuSPARSE and a PageRank loop', f'''
<h3>Buying bread instead of building an oven</h3>
<p>Now you know what is inside. In a real program you take cuSPARSE, NVIDIA&rsquo;s library for sparse matrices. The people who write it have looked at hundreds of matrices and built a kernel for each kind.</p>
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
<p>It looks like a lot of lines, but it is always the same four steps. Open a workshop. Describe what your matrix and your lists look like and where they are. Ask how much space the library needs for intermediate results. Then calculate. In Python it is a single line, with the same library behind it.</p>
<h3>Who is important on the internet</h3>
<p>And here is the calculation that made a search engine out of a university project. Which page is important? One to which important pages link. That goes round in circles, and that is why it is calculated in rounds. At first everybody is equally important. Then each page passes on its importance to those to which it links, in equal parts. After that everybody has a new number. And again. After a few dozen rounds the numbers hardly change any more.</p>
<p>One round is one SpMV. The table says who links to whom, the vector contains the importance.</p>
{steps('Three pages, one round of PageRank (d = 0.85)', [
    'Page A links to B and C, B links to C, C links to A. Start p = (1/3, 1/3, 1/3).',
    'A receives all of C: 1/3. B receives half of A: 1/6. C receives half of A plus all of B: 1/6 + 1/3 = 1/2.',
    'Damp and add the jump term 0.15 ÷ 3 = 0.05: A = 0.85 × 0.333 + 0.05 = 0.333, B = 0.85 × 0.167 + 0.05 = 0.192, C = 0.85 × 0.5 + 0.05 = 0.475.',
    eq('After one round p ≈ (0.333, 0.192, 0.475), and it still sums to 1')])}
<p>Follow the three pages. C gets something from both A and B and therefore becomes the most important. A gets everything that C has to give, although it is only a single link. The 0.85 means that a person clicking around at random follows a link in 85 percent of cases and otherwise jumps somewhere completely different. Without this jump, a page to which nobody links would never get anything, and a group of pages that only link to each other would swallow up everything over time.</p>
<p>At the end check whether the three numbers add up to 1. 0.333 plus 0.192 plus 0.475 makes 1. If they don&rsquo;t, somewhere importance has got lost.</p>
{deep('going deeper: SpMM, SpGEMM and sparsity in AI', '<p>Multiplying a sparse matrix by a dense matrix (SpMM) reuses each loaded non zero for many columns, so its arithmetic intensity is higher. Sparse times sparse (SpGEMM) must first count the output size, often with a scan. In deep learning, NVIDIA Ampere and later tensor cores support 2:4 structured sparsity, where two of every four weights are zero in a fixed pattern, so the hardware can skip them. Graph neural networks spend most of their time in SpMM.</p>')}
''', kw=['cuSPARSE', 'cusparseSpMV', 'generic API', 'PageRank', 'damping', 'SpMM', '2:4 sparsity'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Write down only what is there</h3>
{ladder(
    '<p>Most big tables are almost empty, so you write down only the filled boxes, like a list of matches instead of a grid of every pair.</p>',
    '<p>COO, CSR (rowPtr from a scan), ELL (padded, column major), HYB and JDS. Scalar CSR is one thread per row, vector CSR one warp per row. SpMV is memory bound with AI near 0.25 or less.</p>',
    '<p>Pick the format from the row length distribution: ELL for even rows, vector CSR for long rows, HYB or binning for power law graphs. Reorder rows and columns (for example reverse Cuthill McKee) to improve reuse of x in cache.</p>',
    '<p>Merge path SpMV balances work exactly. Compressed formats such as SELL-C-σ (sorted, sliced ELL) and block formats (BSR) are used in HPC solvers. Research targets SpGEMM, mixed precision iterative solvers and sparse attention.</p>')}
<h3>A second example: the salt cod of Ålesund</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ålesund on the west coast of Norway, Solveig runs a small dispatch centre for dried and salted fish. 900 restaurants order from her, and there are 400 kinds, sorted by size, age and place. At Christmas every restaurant needs an invoice: quantity times price, added up over everything that it has bought.</p>
<p>Her son-in-law Rafael, who comes from Porto and knows more about cod than she would like to admit, has written a program for it. A table with 900 rows and 400 columns. It is 360,000 fields, and 5,000 of them have something in them. &ldquo;Why do you multiply zero by the price of ling 355,000 times?&rdquo; asks Solveig. He goes red and writes a list with only the entries. Sorted by restaurant, with a register in front.</p>
<p>He distributes the restaurants to the 32 lanes of a graphics card. It isn&rsquo;t as fast as he had expected. He looks into it. 899 restaurants have bought five or six kinds. One, the hotel by the harbour, has bought 210. One lane works, and 31 wait.</p>
<p>&ldquo;In that case, in the past,&rdquo; says Solveig, &ldquo;all of us did the hotel together, and everybody did one page. And the small ones everybody did on their own.&rdquo; He looks at her. That is what the kernel has been called in his textbook for fifteen years. Vector for the long ones, scalar for the short ones, and beforehand you sort them into two piles.</p>
<p>In January he sends her the invoices for the whole year in under a second. She takes a sample, restaurant 412, and adds it up by hand. It is right. She pins it on the wall next to an invoice of her father&rsquo;s from 1961. There, too, only what had been bought is written down.</p>
<h3>A wrong belief: fewer bytes always win</h3>
<p>CSR is the most economical of the common formats, and ELL is wasteful. Nevertheless ELL is often faster, because its bytes are fetched in full boxes and nobody waits. What counts isn&rsquo;t how much is stored but how much has to be moved, and in what condition. The other way round there are matrices in which the same ELL is a hundred times as large and not usable at all. So before you decide on a format, look at one thing: how long are the rows, and how different are they. A small histogram of the row lengths tells you more than any table with recommendations.</p>
<h3>What you should take with you</h3>
<p>Most of the large tables are empty, and one writes down only what is there. COO is the unsorted slate, CSR has a register in front, and the register is a scan of the row lengths. ELL fills up all the rows to the same length and stores them by column so that a warp reads neighbours. One worker per row is good for short rows, a whole warp for long ones. The calculation is always limited by the memory. And one single long row can hold up everybody.</p>
<p>Something for today: take the last ten messages on your telephone and write down who has written to whom, as a table and as a list. Then make a register in front of the list. If you have the numbers 0, something, something and at the end a ten, it is right.</p>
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
