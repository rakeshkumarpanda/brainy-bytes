# Chapter 6.3: Graph traversal (BFS). Added in the December 2026 gap round. Follows "Programming Massively Parallel
# Processors" (4th edition) chapter 15 "Graph traversal" (vertex centric push and pull, edge centric, frontiers and
# privatised frontier queues), Merrill, Garland and Grimshaw, "Scalable GPU Graph Traversal" (PPoPP 2012: O(V + E)
# work with prefix sum based task management, more than 3.3 billion edges per second on one GPU and 8.3 billion on
# four), and Beamer, Asanovic and Patterson, "Direction-Optimizing Breadth-First Search" (SC12: switch from top down to
# bottom up when the frontier is large). Builds on CSR (chapter 6.1), scan (chapter 5.5) and atomics (chapter 8.2).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, sh, nb, flow

K = Kit()

PUSH = r'''
#include <cstdio>

// Vertex centric, top down (push): every vertex on the current level marks its unvisited neighbours.
__global__ void bfsPush(int V, const int *rowPtr, const int *adj, int *level, int cur, int *changed) {
    int v = blockIdx.x * blockDim.x + threadIdx.x;
    if (v < V && level[v] == cur) {
        for (int k = rowPtr[v]; k < rowPtr[v + 1]; ++k) {
            int u = adj[k];
            if (level[u] == -1) {             // not visited yet
                level[u] = cur + 1;           // a race, but every writer writes the same value
                *changed = 1;
            }
        }
    }
}

// Vertex centric, bottom up (pull): every unvisited vertex looks for a parent on the current level.
__global__ void bfsPull(int V, const int *rowPtr, const int *adj, int *level, int cur, int *changed) {
    int v = blockIdx.x * blockDim.x + threadIdx.x;
    if (v < V && level[v] == -1) {
        for (int k = rowPtr[v]; k < rowPtr[v + 1]; ++k) {
            if (level[adj[k]] == cur) {       // one parent is enough
                level[v] = cur + 1;
                *changed = 1;
                break;                        // stop early: the saving of bottom up BFS
            }
        }
    }
}

int main() {
    // undirected graph 0-1, 0-2, 1-3, 2-3, 3-4, 4-5 in CSR
    int hRow[] = {0, 2, 4, 6, 9, 11, 12};
    int hAdj[] = {1, 2, 0, 3, 0, 3, 1, 2, 4, 3, 5, 4};
    int V = 6, hLevel[6] = {0, -1, -1, -1, -1, -1};   // source is vertex 0
    int *row, *adj, *level, *changed;
    cudaMalloc(&row, sizeof hRow); cudaMalloc(&adj, sizeof hAdj);
    cudaMalloc(&level, sizeof hLevel); cudaMalloc(&changed, sizeof(int));
    cudaMemcpy(row, hRow, sizeof hRow, cudaMemcpyHostToDevice);
    cudaMemcpy(adj, hAdj, sizeof hAdj, cudaMemcpyHostToDevice);
    cudaMemcpy(level, hLevel, sizeof hLevel, cudaMemcpyHostToDevice);
    int h = 1;
    for (int cur = 0; h; ++cur) {             // one launch per level until nothing changes
        h = 0;
        cudaMemcpy(changed, &h, sizeof(int), cudaMemcpyHostToDevice);
        bfsPush<<<1, 32>>>(V, row, adj, level, cur, changed);
        cudaMemcpy(&h, changed, sizeof(int), cudaMemcpyDeviceToHost);
    }
    cudaMemcpy(hLevel, level, sizeof hLevel, cudaMemcpyDeviceToHost);
    for (int v = 0; v < V; ++v) printf("vertex %d level %d\n", v, hLevel[v]);
    cudaFree(row); cudaFree(adj); cudaFree(level); cudaFree(changed);
    return 0;
}
'''

QUEUE = r'''
#define LOCAL_CAP 2048

// Frontier based BFS with a privatised queue per block: threads add new vertices to a queue in shared
// memory, and only one global atomic per block reserves space in the next frontier.
__global__ void bfsFrontier(const int *rowPtr, const int *adj, int *level, int cur,
                            const int *front, int frontSize, int *next, int *nextSize) {
    __shared__ int q[LOCAL_CAP];
    __shared__ int qSize, base;
    if (threadIdx.x == 0) qSize = 0;
    __syncthreads();
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t < frontSize) {
        int v = front[t];
        for (int k = rowPtr[v]; k < rowPtr[v + 1]; ++k) {
            int u = adj[k];
            if (atomicCAS(&level[u], -1, cur + 1) == -1) {   // only the first thread claims u
                int slot = atomicAdd(&qSize, 1);              // cheap shared memory atomic
                if (slot < LOCAL_CAP) q[slot] = u;
                else next[atomicAdd(nextSize, 1)] = u;        // local queue full: go global
            }
        }
    }
    __syncthreads();
    int n = qSize < LOCAL_CAP ? qSize : LOCAL_CAP;
    if (threadIdx.x == 0) base = atomicAdd(nextSize, n);     // one global atomic per block
    __syncthreads();
    for (int s = threadIdx.x; s < n; s += blockDim.x)          // coalesced copy out
        next[base + s] = q[s];
}

// Edge centric: one thread per edge of a COO edge list, good when degrees are very uneven
__global__ void bfsEdges(int E, const int *src, const int *dst, int *level, int cur, int *changed) {
    int e = blockIdx.x * blockDim.x + threadIdx.x;
    if (e < E && level[src[e]] == cur && level[dst[e]] == -1) {
        level[dst[e]] = cur + 1;
        *changed = 1;
    }
}
'''

K.code('bfslev', r'''
# BFS levels with frontiers on a small graph (undirected edges), the way a GPU sees it: CSR + one level at a time
edges = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (4, 5), (2, 6), (6, 7), (7, 5)]
V = 8
src = int(input("source vertex ") or 0)
nbr = [[] for _ in range(V)]
for a, b in edges:
    nbr[a].append(b); nbr[b].append(a)
rowptr = [0]
for v in range(V):
    rowptr.append(rowptr[-1] + len(nbr[v]))
adj = [u for v in range(V) for u in sorted(nbr[v])]
print("rowPtr", rowptr)
print("adj   ", adj)
level = [-1] * V
level[src] = 0
front, cur = [src], 0
while front:
    nxt = []
    for v in front:
        for u in adj[rowptr[v]:rowptr[v + 1]]:
            if level[u] == -1:
                level[u] = cur + 1
                nxt.append(u)
    print("level", cur, "frontier", front)
    front, cur = nxt, cur + 1
print("levels", level)
''', stdin='0\n')

K.code('dirop', r'''
# Push against pull: edges looked at per level on a random graph, and Beamer's switch idea
import random
random.seed(int(input("seed ") or 1))
V = int(input("vertices ") or 2000)
deg = int(input("average degree ") or 8)
nbr = [set() for _ in range(V)]
for _ in range(V * deg // 2):
    a, b = random.randrange(V), random.randrange(V)
    if a != b:
        nbr[a].add(b); nbr[b].add(a)
level = [-1] * V
level[0] = 0
front, cur = [0], 0
while front:
    push = sum(len(nbr[v]) for v in front)                # top down: every edge of the frontier
    pull = 0                                              # bottom up: unvisited vertices stop at their first parent
    for v in range(V):
        if level[v] == -1:
            for u in nbr[v]:
                pull += 1
                if level[u] == cur:
                    break
    nxt = [u for v in front for u in nbr[v] if level[u] == -1]
    nxt = list(dict.fromkeys(nxt))
    for u in nxt:
        level[u] = cur + 1
    best = "push" if push <= pull else "pull"
    print(f"level {cur}: frontier {len(front):5d}  push looks at {push:6d}  pull looks at {pull:6d}  -> {best}")
    front, cur = nxt, cur + 1
''', stdin='1\n2000\n8\n', long=True)

K.code('queue', r'''
# Global atomics for the next frontier: one per new vertex, or one per block with a privatised queue
import math
new_vertices = int(input("new vertices found this level ") or 50000)
threads = int(input("frontier size (one thread each) ") or 20000)
block = int(input("threads per block ") or 256)
blocks = math.ceil(threads / block)
print("global atomics, naive     :", new_vertices)
print("global atomics, privatised:", blocks, "(plus", new_vertices, "fast shared memory atomics)")
print("about", round(new_vertices / blocks), "times fewer global atomics")
''', stdin='50000\n20000\n256\n')

K.lesson('why', 'Graphs: friends, maps and the web', f'''
<p>A <b>graph</b> is a set of <b>vertices</b> (people, road junctions, web pages) joined by <b>edges</b> (friendships, roads, links). <b>Breadth first search</b> (BFS) starts at one vertex and visits everything one hop away, then two hops away, and so on. The hop count of each vertex is its <b>level</b>.</p>
<ul>
<li><b>Friend suggestions.</b> Friends of your friends are exactly the vertices at level 2 from you. Professional networks label people as 1st, 2nd and 3rd degree connections, which is a BFS to depth 3.</li>
<li><b>Maps and metro lines.</b> The fewest stops between two stations is a BFS on the station graph. Real road routing adds distances and uses weighted versions (Dijkstra and its cousins), but BFS is the starting point.</li>
<li><b>The web and networks.</b> Crawlers walk links level by level, and network tools find how many hops a packet needs.</li>
<li><b>Benchmarks.</b> The Graph500 list ranks supercomputers by how fast they run BFS on huge graphs, measured in traversed edges per second (TEPS).</li>
</ul>
{fxs(
    fx('Work of BFS', 'work = O(V + E)', 'Each vertex enters the frontier once, and each edge is looked at a small number of times.', key=True),
    fx('Levels', 'BFS rounds = largest level + 1', 'Social graphs are "small worlds": a few rounds reach almost everyone.'),
    fx('Speed', 'TEPS = edges traversed ÷ seconds', 'Merrill, Garland and Grimshaw reached more than 3.3 billion per second on one GPU (2012).'))}
<p>BFS is hard for a GPU for three reasons. The amount of work per level changes wildly (one vertex at level 0, maybe a million at level 3). The neighbours of a vertex sit anywhere in memory, so reads are scattered. And some vertices have millions of edges while most have a few, the same imbalance as the long rows of chapter 6.1. A graph stored in <b>CSR</b> is the same thing as a sparse matrix: rowPtr says where each vertex\'s neighbour list starts.</p>
{viz('sparsefmt', m='0 1 1 0 0 0\n1 0 0 1 0 0\n1 0 0 1 0 0\n0 1 1 0 1 0\n0 0 0 1 0 1\n0 0 0 0 1 0', f='csr')}
{scene('the school rumour', '<p>A new pupil tells a secret to her two best friends during the first break. In the second break each of them tells their own friends, and by the end of the day the whole school knows. Nobody hears the rumour twice from the same telling, and the break in which you heard it is your level. A GPU BFS works in breaks: one kernel launch per level, every teller in the frontier working at the same time.</p>')}
''', kw=['graph', 'vertex', 'edge', 'BFS', 'level', 'friend suggestions', 'Graph500', 'TEPS', 'CSR graph'])

K.lesson('vertex', 'Vertex centric BFS: push and pull', f'''
<p>The simplest GPU BFS launches one thread per vertex, once per level. In <b>top down</b> or <b>push</b> style, a thread whose vertex is on the current level walks its neighbour list and marks every unvisited neighbour with level + 1. In <b>bottom up</b> or <b>pull</b> style, a thread whose vertex is still unvisited walks its own neighbour list looking for any neighbour on the current level, and stops at the first one.</p>
{viz('bfs')}
{cu('bfs_vertex.cu', PUSH, {6: 'Only vertices on the current level do any work. All other threads exit at once: wasted threads when the level is small.', 9: 'level −1 means not visited yet.', 10: 'Several threads may write the same u, but they all write cur + 1, so the result is still right.', 11: 'Tell the host that another level is needed.', 20: 'Pull: only unvisited vertices search.', 22: 'Finding one parent on the current level is enough.', 25: 'The early exit is why pull wins when the frontier is large: most searches end after a few edges.', 43: 'One launch per level. The host loop stops when a level adds nothing.'},
   out="""vertex 0 level 0
vertex 1 level 1
vertex 2 level 1
vertex 3 level 2
vertex 4 level 3
vertex 5 level 4""")}
<p>Both versions launch V threads every level, even when only a handful of vertices are on the frontier. For a graph with a million vertices and twenty levels, that is twenty million thread starts to do work for maybe a million vertices. The fix is to keep an explicit list of the frontier, so only useful threads are launched.</p>
{code('bfslev')}
''', kw=['vertex centric', 'top down', 'bottom up', 'push', 'pull', 'one launch per level', 'benign race'])

K.lesson('frontier', 'Frontiers and privatised queues', f'''
<p>A <b>frontier</b> is the list of vertices on the current level. Launch one thread per frontier vertex. Each thread walks its neighbour list and, for every neighbour it is the first to reach, appends that neighbour to the <b>next frontier</b>. Two problems appear:</p>
<ol>
<li><b>Two threads may find the same neighbour.</b> Use <code>atomicCAS(&amp;level[u], −1, cur + 1)</code>: only the thread that sees −1 and swaps it wins, so each vertex enters the next frontier once.</li>
<li><b>Everyone appends to one list.</b> A global <code>atomicAdd</code> on the list size per new vertex makes all threads queue on one address. The fix is <b>privatisation</b> (chapter 8.2): each block keeps its own small queue in shared memory, threads append there with cheap shared atomics, and at the end the block does <b>one</b> global atomicAdd to reserve space and copies its queue out with coalesced writes.</li>
</ol>
{fxs(
    fx('Global atomics, naive', 'one per new vertex', '50,000 new vertices: 50,000 atomics on one counter.'),
    fx('Global atomics, privatised', 'one per block = ⌈frontier ÷ B⌉', '20,000 frontier threads in blocks of 256: 79.', key=True))}
{cu('bfs_frontier.cu', QUEUE, {7: 'The block\'s private queue lives in fast shared memory.', 12: 'Threads are launched only for frontier vertices.', 16: 'atomicCAS claims u: only the first thread to see −1 changes it, so u is added once.', 17: 'Shared memory atomics are fast and only compete inside this block.', 19: 'If the local queue overflows, fall back to the global queue for the extra vertices.', 25: 'One global atomic reserves space for the whole block\'s queue.', 28: 'Copy out with neighbouring threads writing neighbouring slots.', 32: 'Edge centric: one thread per edge. Every edge is checked every level, but no thread has more work than any other.'})}
{code('queue')}
<p>The <b>edge centric</b> version at the end of the listing gives one thread to each edge. It reads every edge every level, which is wasteful, but no thread ever waits for a celebrity vertex with millions of edges. Merrill, Garland and Grimshaw combined the ideas: a scan over the frontier\'s degrees gives every edge a slot, so the work is spread evenly over threads, warps or whole blocks depending on the degree.</p>
''', kw=['frontier', 'next frontier', 'atomicCAS', 'privatisation', 'shared memory queue', 'edge centric', 'load balancing'])

K.lesson('dirop', 'Direction optimising BFS', f'''
<p>Push and pull do very different amounts of work at different levels. Early on the frontier is small, so push looks at a few edges while pull would make every unvisited vertex search. In the middle levels of a social graph the frontier can hold most of the graph. Then push looks at every edge of that huge frontier, and most of those edges lead to vertices that are already visited. Pull is cheaper there, because each unvisited vertex stops at its first parent and there are few unvisited vertices left.</p>
<p>Beamer, Asanovic and Patterson (SC12) proposed <b>direction optimising BFS</b>: run push while the frontier is small, switch to pull when the frontier\'s edges become a large share of the graph, and switch back to push near the end. It does not change the levels, only how many edges are inspected.</p>
{viz('diropt')}
{code('dirop')}
{steps('A rule of thumb for switching', [
    'm_f = edges leaving the frontier, m_u = edges touching unvisited vertices.',
    'Push costs about m_f edge checks. Pull costs at most m_u, usually much less because of the early exit.',
    'Switch to pull when m_f becomes larger than m_u ÷ α, with α a tuning constant (Beamer et al. used 14).',
    'Switch back to push when the frontier shrinks below V ÷ β (they used β = 24).',
    eq('Same levels, far fewer edges looked at in the middle levels')])}
{note('Pull needs the edges coming into each vertex. For an undirected graph that is the same CSR. For a directed graph you also store the transpose (CSC), which doubles the memory.', 'warn')}
''', kw=['direction optimising', 'Beamer', 'push to pull switch', 'alpha', 'beta', 'small world'])

K.lesson('lib', 'Libraries and a friend suggestion job', f'''
<p>Graph libraries do all of this for you. NVIDIA\'s <b>cuGraph</b> (part of RAPIDS) offers BFS, PageRank, shortest paths and community detection from Python, with a pandas like API. <b>Gunrock</b> is a research library from UC Davis built around frontiers and operators (advance, filter) that run on the GPU.</p>
<p><b>A friend suggestion job.</b> To suggest people for user s, a site runs BFS from s to depth 2. Level 1 is s\'s friends. Level 2 is friends of friends who are not already friends. Counting how many level 1 vertices point to each level 2 vertex ("you have 12 mutual friends") is a histogram over the level 2 edges, with atomics or privatisation (chapter 5.5). For millions of users at once, the same work becomes a sparse matrix product: A² counts paths of length 2 between every pair, which is the SpGEMM mentioned in chapter 6.1.</p>
{steps('Mutual friends by hand', [
    'Friends of s: a, b, c. Friends of a: s, d, e. Friends of b: s, d. Friends of c: s, e, f.',
    'Level 2 (friends of friends, not s, not already friends): d, e, f.',
    'Count paths: d is reached from a and b, e from a and c, f from c.',
    eq('Suggest d (2 mutual), e (2 mutual), then f (1 mutual)')])}
{table(['Approach', 'Work per level', 'Best when'], [
    ['vertex centric push', 'V threads, edges of the frontier', 'tiny graphs, teaching'],
    ['vertex centric pull', 'V threads, early exit', 'huge frontier, few unvisited'],
    ['frontier queue (push)', 'frontier threads, edges of the frontier', 'small to medium frontiers'],
    ['edge centric', 'E threads', 'very skewed degrees, few levels'],
    ['direction optimising', 'push or pull per level', 'small world graphs such as social networks']])}
{deep('going deeper: weights, many sources and many GPUs', '<p>With weights on the edges, BFS becomes single source shortest paths. Delta stepping groups vertices into distance buckets so each bucket is processed in parallel like a BFS level. Betweenness centrality runs a BFS from many sources and adds up the paths, often batched as sparse matrix products. Graphs too large for one GPU are split across GPUs, and each level ends with an exchange of frontier vertices over NVLink, which is why Merrill et al. reported both one GPU and four GPU numbers.</p>')}
''', kw=['cuGraph', 'RAPIDS', 'Gunrock', 'friend suggestions', 'mutual friends', 'SpGEMM', 'shortest paths'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>News spreads in rounds: first your close friends, then their friends. The round in which someone hears it is their level.</p>',
    '<p>Graphs in CSR, one launch per level, push (frontier marks neighbours) and pull (unvisited vertices look for a parent), atomicCAS to claim a vertex, privatised frontier queues with one global atomic per block.</p>',
    '<p>Frontier expansion balanced with a scan over degrees, edge centric kernels for skewed graphs, direction optimising switches with α and β, and the transpose for pull on directed graphs.</p>',
    '<p>Delta stepping shortest paths, multi source BFS as sparse matrix products, distributed BFS across GPUs, and Graph500 style benchmarks measured in TEPS.</p>')}
''', kw=['ladder', 'delta stepping', 'distributed BFS', 'TEPS'])

K.quiz('e', 'BFS visits vertices', ['In random order', 'Level by level, by number of hops from the source', 'By weight', 'Deepest first'], 1, 'Breadth first.', 'Hop count.')
K.quiz('e', 'Friends of friends are at level', ['0', '1', '2', '3'], 2, 'Two hops.', 'Level 2 from you.')
K.quiz('e', 'A graph in CSR is the same as', ['A dense matrix', 'A sparse adjacency matrix in CSR', 'A tree', 'A list of levels'], 1, 'Chapter 6.1.', 'rowPtr and adj.')
K.quiz('m', 'In push BFS, which threads do work?', ['Unvisited vertices', 'Vertices on the current level', 'All vertices', 'Edges only'], 1, 'Top down.', 'They mark their neighbours.')
K.quiz('m', 'In pull BFS, an unvisited vertex stops searching when', ['It reaches the end of its list', 'It finds one neighbour on the current level', 'The kernel ends', 'Never'], 1, 'One parent is enough.', 'The early exit saves work.')
K.quiz('m', 'Why can push BFS write level[u] = cur + 1 without an atomic?', ['It cannot', 'All racing threads write the same value', 'Only one thread runs', 'Levels are in shared memory'], 1, 'Benign race.', 'A frontier queue still needs atomicCAS to add u once.')
K.quiz('m', 'A privatised frontier queue lowers', ['The number of levels', 'The number of global atomics to one per block', 'The number of edges', 'Memory use to zero'], 1, 'Shared memory queue.', 'Then one reservation per block.')
K.quiz('h', 'atomicCAS(&level[u], −1, cur + 1) == −1 means', ['u was already visited', 'This thread is the first to claim u', 'An error', 'u is the source'], 1, 'Compare and swap.', 'Only one thread sees the old −1.')
K.quiz('h', 'Direction optimising BFS switches to pull when', ['The frontier is tiny', 'The frontier\'s edges become a large share of the graph', 'The graph is a tree', 'At level 0'], 1, 'Big middle levels.', 'Pull then does fewer checks.')
K.quiz('h', 'Edge centric BFS is attractive for', ['Even degrees', 'Very skewed degrees, since every thread does the same tiny work', 'Directed graphs only', 'Weighted graphs'], 1, 'No celebrity vertex.', 'At the cost of reading every edge each level.')
K.quiz('x', 'Pull BFS on a directed graph needs', ['Nothing extra', 'The incoming edges (the transpose, CSC)', 'Weights', 'A dense matrix'], 1, 'Who points to me.', 'Doubles the memory.')
K.quiz('x', 'Merrill, Garland and Grimshaw balanced frontier expansion with', ['Sorting', 'A prefix sum over the degrees of the frontier', 'Locks', 'Dense matrices'], 1, 'Scan based.', 'Every edge gets a slot.')
K.quiz('x', 'Counting mutual friends for level 2 vertices is', ['A reduction', 'A histogram over level 2 edges', 'A sort', 'A transpose'], 1, 'How many paths reach each.', 'Atomics or privatisation.')
K.quiz('x', 'Graph500 measures BFS speed in', ['FLOP/s', 'TEPS: traversed edges per second', 'GB/s', 'Levels per second'], 1, 'Edges.', 'TEPS.')

K.calc('e', 'Undirected graph with 9 edges stored both ways. Length of adj?', '18', '2 × E.',
       ['Each edge appears in both lists.', '2 × 9.', eq('18')], check=18)
K.calc('e', '8 vertices. Length of rowPtr?', '9', 'V + 1.',
       ['One start per vertex.', 'Plus the end.', eq('9')], check=9)
K.calc('e', 'Vertex 3 has rowPtr[3] = 6 and rowPtr[4] = 9. Degree?', '3', 'Difference.',
       ['9 − 6.', '= 3.', eq('3 neighbours')], check=3)
K.calc('m', 'The listing graph (0-1, 0-2, 1-3, 2-3, 3-4, 4-5) from 0. Level of vertex 5?', '4', 'Count hops.',
       ['0 → 1 or 2 (level 1).', '→ 3 (2), → 4 (3).', eq('→ 5: level 4')], check=4)
K.calc('m', 'Same graph: kernel launches of the host loop, including the last one that finds nothing?', '5', 'Levels 0 to 4.',
       ['Launches for cur = 0, 1, 2, 3 each add a level.', 'cur = 4 adds nothing and stops the loop.', eq('5 launches')], check=5)
K.calc('m', 'Vertex centric BFS: 10⁶ vertices, 20 levels. Thread starts in total?', '20000000', 'V × levels.',
       ['10⁶ per launch.', '20 launches.', eq('2 × 10⁷')], check=20 * 10**6)
K.calc('m', 'Frontier of 20,000 vertices, blocks of 256. Global atomics with privatised queues?', '79', '⌈20000 ÷ 256⌉.',
       ['20,000 ÷ 256 = 78.1.', 'Round up.', eq('79')], check=-(-20000 // 256))
K.calc('h', 'A frontier of 500,000 vertices with average degree 16. Edges push looks at?', '8000000', 'frontier × degree.',
       ['500,000 × 16.', '= 8,000,000.', eq('8 × 10⁶ edge checks')], check=500000 * 16)
K.calc('h', '100,000 unvisited vertices left, each stops after 2 edges on average. Edges pull looks at?', '200000', '× 2.',
       ['100,000 × 2.', '= 200,000.', eq('40 times fewer than push')], check=200000)
K.calc('h', 'BFS traverses 2 × 10⁹ edges in 0.5 s. GTEPS?', '4', 'edges ÷ s ÷ 10⁹.',
       ['2 × 10⁹ ÷ 0.5 = 4 × 10⁹.', 'In billions.', eq('4 GTEPS')], check=4)
K.calc('x', 'Switch rule m_f > m_u ÷ α with α = 14. m_u = 2.8 × 10⁷. Smallest m_f that switches to pull?', '2000000', 'm_u ÷ 14.',
       ['2.8 × 10⁷ ÷ 14 = 2 × 10⁶.', 'Above that, pull.', eq('2,000,000 edges')], check=28_000_000 // 14)
K.calc('x', 'Directed graph, 10⁸ edges, 4 byte indices. Extra MiB for the transpose adjacency (adj only)? (one decimal)', '381.5', '10⁸ × 4 ÷ 2²⁰.',
       ['4 × 10⁸ bytes.', '÷ 1,048,576.', eq('381.5 MiB, plus the transpose rowPtr')], check=4 * 10**8 / 2**20, tol=0.05)

K.assign('bfs', 'e', 'BFS levels',
         '<p>Write <code>bfs_levels(rowptr, adj, s)</code> returning the level of every vertex (−1 if unreachable), using frontiers one level at a time.</p>',
         '''
def bfs_levels(rowptr, adj, s):
    # your code here
    pass
''', [("bfs_levels([0, 2, 4, 6, 9, 11, 12], [1, 2, 0, 3, 0, 3, 1, 2, 4, 3, 5, 4], 0)", [0, 1, 1, 2, 3, 4]),
      ("bfs_levels([0, 1, 2, 2], [1, 0], 2)", [-1, -1, 0]), ("bfs_levels([0, 2, 4, 6, 9, 11, 12], [1, 2, 0, 3, 0, 3, 1, 2, 4, 3, 5, 4], 5)", [4, 3, 3, 2, 1, 0])],
         '''
def bfs_levels(rowptr, adj, s):
    V = len(rowptr) - 1
    level = [-1] * V
    level[s] = 0
    front, cur = [s], 0
    while front:
        nxt = []
        for v in front:
            for u in adj[rowptr[v]:rowptr[v + 1]]:
                if level[u] == -1:
                    level[u] = cur + 1
                    nxt.append(u)
        front, cur = nxt, cur + 1
    return level
''', 'Keep a list for the current frontier and build the next one.', '<p>An unreachable vertex keeps −1, which is also how the GPU kernels mark unvisited vertices.</p>')
K.assign('pull', 'm', 'One pull step',
         '<p>Write <code>pull_step(rowptr, adj, level, cur)</code>. For every vertex with level −1, look through its neighbours in order and stop at the first with level cur, then give the vertex level cur + 1. Return <code>[new_level, checks]</code> where checks counts the neighbours looked at. Read levels from the input list only (decide every vertex from the old levels).</p>',
         '''
def pull_step(rowptr, adj, level, cur):
    # your code here
    pass
''', [("pull_step([0, 2, 4, 6, 9, 11, 12], [1, 2, 0, 3, 0, 3, 1, 2, 4, 3, 5, 4], [0, -1, -1, -1, -1, -1], 0)", [[0, 1, 1, -1, -1, -1], 8]),
      ("pull_step([0, 1, 2], [1, 0], [0, 1], 1)", [[0, 1], 0])],
         '''
def pull_step(rowptr, adj, level, cur):
    new = list(level)
    checks = 0
    for v in range(len(level)):
        if level[v] != -1:
            continue
        for u in adj[rowptr[v]:rowptr[v + 1]]:
            checks += 1
            if level[u] == cur:
                new[v] = cur + 1
                break
    return [new, checks]
''', 'Skip visited vertices, count every neighbour you inspect, break at the first parent.', '<p>Vertex 1 and 2 find vertex 0 at their first neighbour (1 check each). Vertices 3, 4 and 5 check all their neighbours (3, 2 and 1) and find nothing, so 8 checks in total.</p>')
K.assign('mutual', 'h', 'Friend suggestions',
         '<p>Write <code>suggest(friends, s)</code> where friends is a dict from a person to a list of friends (undirected). Return a list of <code>[person, mutual]</code> pairs for everyone at level 2 from s, sorted by mutual count (high first) then by name.</p>',
         '''
def suggest(friends, s):
    # your code here
    pass
''', [("suggest({'s': ['a', 'b', 'c'], 'a': ['s', 'd', 'e'], 'b': ['s', 'd'], 'c': ['s', 'e', 'f'], 'd': ['a', 'b'], 'e': ['a', 'c'], 'f': ['c']}, 's')", [['d', 2], ['e', 2], ['f', 1]]),
      ("suggest({'x': ['y'], 'y': ['x']}, 'x')", [])],
         '''
def suggest(friends, s):
    first = set(friends.get(s, []))
    count = {}
    for f in first:
        for g in friends.get(f, []):
            if g != s and g not in first:
                count[g] = count.get(g, 0) + 1
    return sorted([[p, c] for p, c in count.items()], key=lambda x: (-x[1], x[0]))
''', 'Count paths of length 2 that end outside s and its friends.', '<p>On a GPU the counting step is a histogram with atomics over the level 2 edges.</p>')

K.must('BFS', 'Levels by hop count, O(V + E) work, one kernel launch per level until nothing changes.')
K.must('Push and pull', 'Push: frontier vertices mark unvisited neighbours. Pull: unvisited vertices stop at the first parent on the current level.')
K.must('Frontier queues', 'atomicCAS(&level[u], −1, cur + 1) claims a vertex once. Privatised queue in shared memory, one global atomicAdd per block.')
K.must('Direction optimising', 'Push for small frontiers, pull for huge ones (Beamer et al., α = 14, β = 24). Pull on directed graphs needs the transpose.')
K.must('Uses', 'Friends of friends = level 2. Mutual friend counts = a histogram. Libraries: cuGraph, Gunrock.')

T = K.topic(
    slug='bfs', topic='bfs', step=(6, 'Irregular parallel patterns', 'gpu-irregular', 'Work that does not fit a neat grid: sparse matrices, merging and sorting, and walking graphs with thousands of threads.', 'College and masters'),
    title='Graph traversal (BFS)', short='Graph BFS', badge='6.3', minutes=55, added='2026-12-24',
    lead='Walk graphs of friends, roads and web pages level by level with thousands of threads: CSR graphs, vertex centric push and pull, frontier queues with privatisation, edge centric kernels and direction optimising BFS.',
    desc='Graphs and BFS in real life (friend suggestions, metro maps, crawlers, Graph500), graphs in CSR, vertex centric push and pull kernels, one launch per level, frontiers with atomicCAS, privatised frontier queues, edge centric BFS, scan based load balancing, direction optimising BFS, cuGraph and a mutual friends job.',
    summary='BFS on the GPU: CSR graphs, push and pull, frontier queues, privatisation and direction optimising BFS.',
    keywords=['BFS', 'graph traversal', 'frontier', 'push', 'pull', 'direction optimising', 'CSR', 'cuGraph', 'atomicCAS'],
    recap='<p>GPU BFS runs one level per launch. Use frontier queues with atomicCAS and privatised shared memory queues, push when the frontier is small and pull when it is huge.</p>')
