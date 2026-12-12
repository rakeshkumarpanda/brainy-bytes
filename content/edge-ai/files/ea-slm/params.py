# 1.2 Small language models: big ideas in a few billion parameters
# Example "params" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Where do the parameters of a small transformer go? Embeddings versus the layers
def count(vocab, d, layers, ffn_mult=4, kv_share=1.0, tied=True):
    emb = vocab * d * (1 if tied else 2)                  # the input table (and the output table if not shared)
    attn = d * d * 2 + 2 * d * d * kv_share                # query and output, plus key and value (smaller with GQA)
    ffn = 3 * d * (ffn_mult * d)                           # a gated feed forward block has three matrices
    body = layers * (attn + ffn)
    return emb, body

for name, cfg in {"tiny (135M style)": (49152, 576, 30, 2.67, 1/3),
                  "1B style": (128256, 2048, 16, 4, 0.25),
                  "4B style": (262144, 2560, 34, 4, 0.5)}.items():
    emb, body = count(cfg[0], cfg[1], cfg[2], cfg[3], cfg[4])
    total = emb + body
    print(f"{name:18s} total {total/1e9:5.2f} B   embeddings {emb/total:5.1%}   layers {body/total:5.1%}")
