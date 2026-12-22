# 5.3 On-prem, private cloud and air-gapped deployments
# Example "gpusize" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Will the model fit on the GPUs the customer already bought? Weights plus a rough allowance for the KV cache.
def weights_gb(params_billion, bits):
    return params_billion * bits / 8          # 1 billion parameters at 8 bits is about 1 GB

def fits(params_billion, bits, gpus, gb_per_gpu, cache_share=0.25):
    need = weights_gb(params_billion, bits) * (1 + cache_share)
    have = gpus * gb_per_gpu * 0.9            # keep 10 percent free for the runtime
    return need, have, need <= have

SITE = {"gpus": 2, "gb_per_gpu": 48}          # a made up site with two 48 GB cards
print(f"Site: {SITE['gpus']} GPUs x {SITE['gb_per_gpu']} GB")
for params in (8, 32, 70):
    for bits in (16, 8, 4):
        need, have, ok = fits(params, bits, **SITE)
        print(f"  {params:3d}B at {bits:2d} bit: needs {need:6.1f} GB of {have:5.1f} GB  {'fits' if ok else 'too big'}")
print("Fewer bits fit a bigger model on the same cards. Re-run the acceptance evals: quality can drop, most at 4 bit.")
