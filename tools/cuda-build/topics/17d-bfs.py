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
<h3>How the news travels round the valley</h3>
<p>In a mountain valley there is no telephone. If a child is born in the top farm, the farmer goes to his two neighbours. On the next day these two go to theirs. On the third day those go further. Nobody has a plan of the valley. Everybody only knows their own neighbours. And yet in the end everybody knows, and on top of that the news has reached everyone on the shortest possible path. Whoever hears it on the fourth day lives four farms away.</p>
<p>This spreading in rounds is called breadth first search, BFS for short. The farms are vertices, the paths between them are edges, and the whole is a graph. The day on which somebody hears it is their level.</p>
<p>Friend suggestions. The friends of your friends are exactly the people on level 2. When a network for careers says &ldquo;2nd degree connection&rdquo;, it has counted like this.</p>
<p>Maps. Which connection has the fewest stops? That is the number of rounds from one station to the other. If the distances matter too, it becomes a little more complicated, but it begins like this.</p>
<p>Networks. How many devices does a message pass through before it arrives? How does a search engine find a page that it doesn&rsquo;t know yet? By following links, round by round.</p>
<p>Benchmarks. There is even a ranking list of the largest computers that measures only this one thing, the Graph500. It is counted how many edges are walked per second.</p>
{fxs(
    fx('Work of BFS', 'work = O(V + E)', 'Each vertex enters the frontier once, and each edge is looked at a small number of times.', key=True),
    fx('Levels', 'BFS rounds = largest level + 1', 'Social graphs are "small worlds": a few rounds reach almost everyone.'),
    fx('Speed', 'TEPS = edges traversed ÷ seconds', 'Merrill, Garland and Grimshaw reached more than 3.3 billion per second on one GPU (2012).'))}
<p>The first line says that it isn&rsquo;t a lot of work. Every farm is visited once, every path is walked once or twice. The second says something pretty about people. In networks of people there are hardly any long distances. A few rounds, and nearly everybody has been reached.</p>
<h3>Three reasons why a graphics card doesn&rsquo;t like it</h3>
<p>It is little work, it can be done in parallel, and even so it is one of the most difficult tasks for a card. In the first place the amount changes. On day one there are two people walking, on day four perhaps a hundred thousand. How many workers are you to start? Secondly the neighbours live anywhere. My neighbour 17 and my neighbour 90,000 lie far apart in memory, and no box contains both. Thirdly some know three people, and some know a million.</p>
<p>You know the last two from the chapter on sparse matrices. That is no coincidence. A graph is a sparse matrix.</p>
{viz('sparsefmt', m='0 1 1 0 0 0\n1 0 0 1 0 0\n1 0 0 1 0 0\n0 1 1 0 1 0\n0 0 0 1 0 1\n0 0 0 0 1 0', f='csr')}
<p>Here you see it. The table with six rows and six columns has a 1 wherever there is a path between two. In CSR the register says where the list of neighbours begins for each one, and in the array of the columns are the neighbours themselves. So everything that you have learned about CSR you can use here again.</p>
{scene('the school rumour', '<p>A new pupil tells a secret to her two best friends during the first break. In the second break each of them tells their own friends, and by the end of the day the whole school knows. Nobody hears the rumour twice from the same telling, and the break in which you heard it is your level. A GPU BFS works in breaks: one kernel launch per level, every teller in the frontier working at the same time.</p>')}
''', kw=['graph', 'vertex', 'edge', 'BFS', 'level', 'friend suggestions', 'Graph500', 'TEPS', 'CSR graph'])

K.lesson('vertex', 'Vertex centric BFS: push and pull', f'''
<h3>Calling out and asking around</h3>
<p>There are two ways in which the news can get round. Those who already know go to their neighbours and tell them. Or those who don&rsquo;t yet know go to their neighbours and ask whether anybody has heard anything.</p>
<p>The first is called push, the second pull. In the end everybody knows the same, and on the same day. But the number of paths is quite different, as you will see in the lesson before last.</p>
{viz('bfs')}
<p>Choose the lesson graph and push, and go through it. The orange ones are those who are walking on this day, and that is called the frontier. The bold lines are the paths that are being looked at. Then switch to pull. On the first day now everybody walks who doesn&rsquo;t know anything yet, so nearly everybody, and most of them get no answer. Then try the hub, a person with many friends.</p>
<h3>The same day twice, by hand</h3>
<p>Take the lesson graph from the animation and do two days with a pencil. 0 knows it. On day one 0 tells 1 and 2. Two paths, two new ones. On day two 1 and 2 are walking. 1 goes to 0, who knows already, and to 3, who is new. 2 goes to 0, to 3 and to 6. 3 has now been visited twice, 6 once. So that is five paths for two new ones. Now the same day with asking. The ones who don&rsquo;t know are 3, 4, 5, 6 and 7. 3 asks its first neighbour, that is 1, and has its answer. 4 asks 3 and 5, nobody. 5 asks 4 and 7, nobody. 6 asks 2, yes. 7 asks 5 and 6, nobody. That is eight paths. So on day two telling is still cheaper. It isn&rsquo;t much of a difference with eight farms. With eight million it is.</p>
{cu('bfs_vertex.cu', PUSH, {6: 'Only vertices on the current level do any work. All other threads exit at once: wasted threads when the level is small.', 9: 'level −1 means not visited yet.', 10: 'Several threads may write the same u, but they all write cur + 1, so the result is still right.', 11: 'Tell the host that another level is needed.', 20: 'Pull: only unvisited vertices search.', 22: 'Finding one parent on the current level is enough.', 25: 'The early exit is why pull wins when the frontier is large: most searches end after a few edges.', 43: 'One launch per level. The host loop stops when a level adds nothing.'},
   out="""vertex 0 level 0
vertex 1 level 1
vertex 2 level 1
vertex 3 level 2
vertex 4 level 3
vertex 5 level 4""")}
<p>Both kernels are simple. For every farm a worker is started, on every day. In the first one the worker asks: did my farm hear it yesterday? If not, they go home at once. If it did, they go through the list of neighbours and write tomorrow&rsquo;s day next to everybody who doesn&rsquo;t have one yet.</p>
<p>In line 10 you may flinch. Two workers can find the same neighbour at the same time and both write. In most cases that would be a mistake. Here it isn&rsquo;t, because both write the same thing. It doesn&rsquo;t matter who wins.</p>
<p>In the second kernel the worker asks: does my farm still know nothing? Then I go through my neighbours, and as soon as one of them knew it yesterday, I am finished. Line 25, the early ending, is worth its weight in gold.</p>
<p>In line 43 the loop runs on the CPU, one start for each day. If on some day nobody new has been added, it is over.</p>
<h3>What is wasted here</h3>
<p>With a million farms and twenty days, twenty million workers are started. On the first day only one of them has something to do. The others look at their door, see that nothing concerns them, and go. That costs little each time, but it is twenty million times.</p>
{code('bfslev')}
<p>The program does it differently, and its output shows it. It keeps a list: who is walking today? Day 0: only 0. Day 1: 1 and 2. Day 2: 3 and 6. Only those on the list go to work.</p>
''', kw=['vertex centric', 'top down', 'bottom up', 'push', 'pull', 'one launch per level', 'benign race'])

K.lesson('frontier', 'Frontiers and privatised queues', f'''
<h3>The list for tomorrow</h3>
<p>In the parish hall there hangs a list every evening: who is walking tomorrow. Everybody who has told somebody new today enters that person there. That gives two problems.</p>
<p>In the first place two people may have been at the same farm, and it is on the list twice. Then two walk from there tomorrow, and the day after tomorrow four. So before you write somebody down, you have to be sure that you were the first with them. On the farm there is a slate on the door that says &ldquo;not yet&rdquo;. Whoever comes first wipes it off and writes the day on it. Whoever comes second sees that something is already there. The important thing is that looking and wiping are one single movement. That is <code>atomicCAS</code>: if it still says minus 1, write my number, and tell me what was there. If you get minus 1 back, you were the first.</p>
<p>Secondly, there is only one list and one pencil. If ten thousand people want to enter something in the evening, there is a queue as far as the church.</p>
{fxs(
    fx('Global atomics, naive', 'one per new vertex', '50,000 new vertices: 50,000 atomics on one counter.'),
    fx('Global atomics, privatised', 'one per block = ⌈frontier ÷ B⌉', '20,000 frontier threads in blocks of 256: 79.', key=True))}
<p>For that you already know the solution, from the histogram and from the beer garden. Each block keeps a small list of its own on its table. In the evening one person goes to the parish hall, asks for a piece of the big list that is long enough, and copies the small one there. 50,000 trips become 79.</p>
{cu('bfs_frontier.cu', QUEUE, {7: 'The block\'s private queue lives in fast shared memory.', 12: 'Threads are launched only for frontier vertices.', 16: 'atomicCAS claims u: only the first thread to see −1 changes it, so u is added once.', 17: 'Shared memory atomics are fast and only compete inside this block.', 19: 'If the local queue overflows, fall back to the global queue for the extra vertices.', 25: 'One global atomic reserves space for the whole block\'s queue.', 28: 'Copy out with neighbouring threads writing neighbouring slots.', 32: 'Edge centric: one thread per edge. Every edge is checked every level, but no thread has more work than any other.'})}
<p>Go through the lines with the picture in mind. In line 7 the small list on the table. In line 12 only those are started who are on today&rsquo;s list. In line 16 the slate on the door. In line 17 the entry on the small list. In line 25 the one trip to the parish hall: I need so many lines, where may I begin. In line 28 everybody copies out together, nicely next to each other.</p>
<p>Line 19 deals with an uncomfortable case. What if the small list is full? Its size was decided beforehand, and nobody knew how many would come. Then the extra ones go to the parish hall individually. Slower, but not wrong. Always think of the full list. A program that forgets about it works with every small test and loses people with a large one.</p>
<p>How large should the small list be? On the table in the room there are perhaps 48 kilobytes for each block. A number has four bytes, so 12,000 entries would fit. But a block with a table as large as that fits into the room only once, and then most of the room stands empty, as you know from the chapter about occupancy. A thousand to two thousand entries are usual. If the list overflows more often than now and then, make it larger. If it never overflows, you have probably given away room.</p>
{code('queue')}
<h3>When one person knows a million</h3>
<p>One problem remains. If 256 people walk and one of them has a million neighbours, 255 wait. So better programs don&rsquo;t divide up the people but the paths. Everybody on the list says how many neighbours they have, then you add up as you go along, and after that every single path has a number. Now you can deal out the paths in equal portions. That is a scan again, and it is the third time in this chapter that something from chapter 5 has helped.</p>
<p>The last kernel in the listing goes even further. It simply starts one worker for each path in the whole valley, every day. That is a lot of walking in vain. In return nobody ever has more to do than anybody else.</p>
''', kw=['frontier', 'next frontier', 'atomicCAS', 'privatisation', 'shared memory queue', 'edge centric', 'load balancing'])

K.lesson('dirop', 'Direction optimising BFS', f'''
<h3>When asking becomes cheaper than telling</h3>
<p>Imagine the fifth day. Two thirds of the valley already know it, and nearly all of them only heard it yesterday. So today they all set off and tell their neighbours. At nearly every door they hear: &ldquo;We know.&rdquo; Thousands of walks for a handful of people who hadn&rsquo;t heard yet.</p>
<p>On this day it would be smarter if those few asked. &ldquo;Have you heard anything?&rdquo; The very first neighbour they ask knows, since nearly everybody knows. One walk each, and it is over.</p>
<p>On the first day on the other hand asking would be madness. Everybody in the valley would go round all of their neighbours, and nobody would know anything.</p>
{viz('diropt')}
<p>The bars show for each day how many paths would be walked with telling and how many with asking. At the beginning telling is tiny and asking is huge. Then it turns round. Set the average number of friends to 3, and there are many days with few people, and telling is nearly always better. At 30 everything is over in a few days, and one of them decides everything.</p>
{code('dirop')}
<p>Look at level 4 in the output. A thousand people are walking. Telling: 8,869 paths. Asking: 1,129. The day after, 4,711 against 12. If you always tell, you walk 16,000 paths in all. If you change over at the right moment, it is about 3,500.</p>
{steps('A rule of thumb for switching', [
    'm_f = edges leaving the frontier, m_u = edges touching unvisited vertices.',
    'Push costs about m_f edge checks. Pull costs at most m_u, usually much less because of the early exit.',
    'Switch to pull when m_f becomes larger than m_u ÷ α, with α a tuning constant (Beamer et al. used 14).',
    'Switch back to push when the frontier shrinks below V ÷ β (they used β = 24).',
    eq('Same levels, far fewer edges looked at in the middle levels')])}
<p>This idea is called direction optimising and was published in 2012 by Scott Beamer and his colleagues. The rule is simple: if there are more paths leading out of today&rsquo;s group than a fourteenth of the paths that lead to the unknowing ones, then change over. The fourteen is measured, not calculated. On your computer another number may be better.</p>
<p>And notice what doesn&rsquo;t change. Everybody hears the news on the same day as before. The result is identical. Only the number of walks has shrunk.</p>
{note('Pull needs the edges coming into each vertex. For an undirected graph that is the same CSR. For a directed graph you also store the transpose (CSC), which doubles the memory.', 'warn')}
''', kw=['direction optimising', 'Beamer', 'push to pull switch', 'alpha', 'beta', 'small world'])

K.lesson('lib', 'Libraries and a friend suggestion job', f'''
<h3>Who might you know</h3>
<p>In practice there are libraries for this as well. In Python NVIDIA offers cuGraph. You give it a table with two columns, from and to, and call a function. For research there is Gunrock, which is built entirely round the list for tomorrow.</p>
<p>Let us build something with it that everybody has already seen: &ldquo;People you may know&rdquo;.</p>
<p>You begin with one person and do two rounds. Level 1 are their friends. Level 2 are the friends of those who aren&rsquo;t yet friends themselves. And now not everybody on level 2 is equally interesting. If somebody has only one friend in common with me, it may be a coincidence. If it is twelve, we have probably been to the same school.</p>
{steps('Mutual friends by hand', [
    'Friends of s: a, b, c. Friends of a: s, d, e. Friends of b: s, d. Friends of c: s, e, f.',
    'Level 2 (friends of friends, not s, not already friends): d, e, f.',
    'Count paths: d is reached from a and b, e from a and c, f from c.',
    eq('Suggest d (2 mutual), e (2 mutual), then f (1 mutual)')])}
<p>So for each one on level 2 you count how many paths lead there. That is a histogram, and there you know what to do. D is known to both a and b, that is two. F only to c, that is one. You suggest d and e.</p>
<p>If you want to do this for all users at once, there is a surprising abbreviation. Take the table of friendships and multiply it by itself. In the field &ldquo;Anna, Bert&rdquo; there is afterwards exactly how many friends the two have in common. Two rounds of walking are one multiplication of matrices. Sparse times sparse.</p>
{table(['Approach', 'Work per level', 'Best when'], [
    ['vertex centric push', 'V threads, edges of the frontier', 'tiny graphs, teaching'],
    ['vertex centric pull', 'V threads, early exit', 'huge frontier, few unvisited'],
    ['frontier queue (push)', 'frontier threads, edges of the frontier', 'small to medium frontiers'],
    ['edge centric', 'E threads', 'very skewed degrees, few levels'],
    ['direction optimising', 'push or pull per level', 'small world graphs such as social networks']])}
<p>Five ways, and in the right-hand column is what they are good for. If you don&rsquo;t know how your graph is built, begin with the list for tomorrow. It is never very bad.</p>
{deep('going deeper: weights, many sources and many GPUs', '<p>With weights on the edges, BFS becomes single source shortest paths. Delta stepping groups vertices into distance buckets so each bucket is processed in parallel like a BFS level. Betweenness centrality runs a BFS from many sources and adds up the paths, often batched as sparse matrix products. Graphs too large for one GPU are split across GPUs, and each level ends with an exchange of frontier vertices over NVLink, which is why Merrill et al. reported both one GPU and four GPU numbers.</p>')}
''', kw=['cuGraph', 'RAPIDS', 'Gunrock', 'friend suggestions', 'mutual friends', 'SpGEMM', 'shortest paths'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Day by day through the valley</h3>
{ladder(
    '<p>News spreads in rounds: first your close friends, then their friends. The round in which someone hears it is their level.</p>',
    '<p>Graphs in CSR, one launch per level, push (frontier marks neighbours) and pull (unvisited vertices look for a parent), atomicCAS to claim a vertex, privatised frontier queues with one global atomic per block.</p>',
    '<p>Frontier expansion balanced with a scan over degrees, edge centric kernels for skewed graphs, direction optimising switches with α and β, and the transpose for pull on directed graphs.</p>',
    '<p>Delta stepping shortest paths, multi source BFS as sparse matrix products, distributed BFS across GPUs, and Graph500 style benchmarks measured in TEPS.</p>')}
<h3>A second example: the avalanche warning in Valais</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the winter of a year with a lot of snow the telephone network fails in a side valley in Valais. Annina is in charge of the emergency committee. 180 households have to be told that nobody is allowed to leave the house tomorrow. She has two radios and a great many people with skis.</p>
<p>Her brother Beat draws the houses on a sheet and joins together those that you can get between without danger. &ldquo;In the first hour the two with the radios go,&rdquo; he says. &ldquo;Then everybody who knows goes on.&rdquo; The first hour works well. In the second fourteen people are out, in the third over fifty.</p>
<p>Then somebody comes back and reports that he was at the Rieders&rsquo; and that three others had been there before him. At the Kalbermattens&rsquo; five people were standing in front of the door at the same time. &ldquo;Put a mark on the door,&rdquo; says Annina over the radio. &ldquo;Chalk. Whoever sees a mark turns round.&rdquo; It gets better. But they still walk to every door in order to look whether there is a mark on it.</p>
<p>By the fourth hour 150 houses have been told. All of these are now setting off. Annina looks at the sheet. Thirty are still missing. &ldquo;Stop,&rdquo; she says. &ldquo;Nobody goes any more. Ring the church bell.&rdquo; When the bell rings, everybody who doesn&rsquo;t yet know anything is to go to the nearest house and ask. That was agreed in the autumn. Thirty people open their doors, walk thirty metres, and come back again.</p>
<p>At seven o&rsquo;clock all 180 marks are there. At half past four in the morning the avalanche comes down, across the road, and nobody is on it.</p>
<p>In the summer Beat explains to his students in Fribourg what direction optimising BFS is. He draws a valley, and somebody asks where he got the number at which you have to change over. &ldquo;From my sister,&rdquo; he says.</p>
<h3>A wrong belief: more threads make BFS faster</h3>
<p>In the kernel with one worker for each farm there are a million threads, and most of them do nothing. That looks like parallelism and is only noise. What limits BFS is something else. There are only as many people who can walk today as heard it yesterday, and if the valley is long and narrow, there are never more than three. A long street with ten thousand houses takes ten thousand days, no matter what card you buy. For such graphs a CPU is often the better choice. A card shines when the valley is wide, when after three days a hundred thousand are on their way at the same time.</p>
<h3>What you should take with you</h3>
<p>BFS spreads in rounds, and the round in which somebody is reached is their distance. A graph is a sparse matrix, and in CSR every vertex finds its neighbours. Those who know can tell, or those who don&rsquo;t know can ask. Early on telling is better, in the crowded middle asking is. With a list for tomorrow only those walk who have something to do. Whoever is first claims the door with one single movement. And each block collects its new ones itself and only goes to the big list once.</p>
<p>Something for today: draw eight people as dots and join some of them. Choose one and write the day next to every other dot. Then count for each day how many paths would have been walked with telling and how many with asking. Find the day on which you would have changed over.</p>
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
