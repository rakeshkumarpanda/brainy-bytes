# 2.1 The EU AI Act: risk tiers, duties, dates and fines
# Example "gpai" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# General purpose AI: models trained with more than 10^25 floating point operations are presumed to have systemic risk
def training_flops(params, tokens):
    return 6 * params * tokens          # a common rule of thumb for transformer training compute

for name, params, tokens in [("small", 7e9, 2e12), ("large", 4e11, 1.5e13)]:
    flops = training_flops(params, tokens)
    print(name, f"{flops:.1e}", "systemic risk presumed" if flops > 1e25 else "standard GPAI duties")
