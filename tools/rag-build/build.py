"""Build the RAG and Vector Databases subject (content/rag/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations                 found-topics/  what RAG is, keyword search and BM25, embeddings, similarity, lab setup
  Inside vector search        vec-topics/    exact search, IVF, HNSW, quantisation, benchmarks, filtered search
  pgvector and vector DBs     pgv-topics/    pgvector types and operators, pgvector indexes and tuning, a Python and
                                             TypeScript app, Pinecone, other vector databases, scaling
  Hybrid search and ranking   hyb-topics/    sparse vectors, hybrid search and fusion, reranking, query rewriting,
                                             retrieval metrics
  Building RAG                build-topics/  ingestion, chunking, the RAG pipeline with citations, evaluation, GraphRAG
                                             and agentic RAG
  Production                  prod-topics/   freshness, speed and cost, security, monitoring, a capstone, careers

The pages reuse tools/cv-build/build.py exactly like tools/aisec-build/build.py, with the kits in cvkit, coreaikit,
pykit, mlkit, cykit, gakit and rgkit.py in this folder. Animations live in assets/rgwidgets.js on top of
assets/cvviz.js, MLZ.trace (assets/mlwidgets.js) and ASZ (assets/aswidgets.js). SQL examples run in real PostgreSQL
with pgvector: PGlite at build time (pgrun.mjs, needs npm ci here) and in the browser (assets/pgvlab.js).
TypeScript examples run with Node at build time and open in the Code Playground. The Material 3 layer is added with
tools/md3-build/inject.py.

Every Python program runs with plain Python and NumPy, offline, so it also runs in the browser (Pyodide).

Use Python 3.14 (the browser runs Pyodide 314.0.7) and Node 22 or newer:
  (cd tools/rag-build && npm ci)
  uv venv /tmp/claude-0/rgenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/rgenv uv pip install numpy bs4
  /tmp/claude-0/rgenv/bin/python tools/rag-build/build.py [--part found|vec|pgv|hyb|build|prod] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js rag
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'rag'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'aswidgets.js', 'gawidgets.js', 'pgvlab.js', 'rgwidgets.js']
BASE = {'builder': 'tools/rag-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'aisec.css', 'rag.css'],
        'body': 'cvp aip caip pyp mlp cyp gap asp rgp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'RG',
        'name': 'RAG and Vector Databases', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'rgFoundModules'},
    {'part': 'vec', 'part_name': 'Inside vector search', 'topics': 'vec-topics', 'func': 'rgVecModules'},
    {'part': 'pgv', 'part_name': 'pgvector and vector databases', 'topics': 'pgv-topics', 'func': 'rgPgvModules'},
    {'part': 'hyb', 'part_name': 'Hybrid search and ranking', 'topics': 'hyb-topics', 'func': 'rgHybModules'},
    {'part': 'build', 'part_name': 'Building RAG systems', 'topics': 'build-topics', 'func': 'rgBuildModules'},
    {'part': 'prod', 'part_name': 'Production and careers', 'topics': 'prod-topics', 'func': 'rgProdModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python (and NumPy where imported) on made up data.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/rag-build/build.py */\n'
            f'function {fn}() {{ return []; }}\n')
    if stub in text:
        open(path, 'w', encoding='utf-8').write(text.replace(stub, ''))


def main():
    args = sys.argv[1:]
    only, fast = None, False
    if '--fast' in args:
        fast = True
        args.remove('--fast')
    if args[:1] == ['--part']:
        only, args = args[1], args[2:]
    import pyfiles
    pyfiles.header = header
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='rg-' + P['part'] + '-build')
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
            pyfiles.write_all([T for T in chs if not args or T['slug'] in args], os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
        every += chs
    pages = sorted(glob.glob(os.path.join(B.ROOT, 'content', SUBJECT, '*.html')))
    if pages:
        subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *pages], check=True,
                       stdout=subprocess.DEVNULL)
    if fast or not every:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
