# 3.1 Edge AI case studies: phones, homes, PCs, farms and roads
# Example "spray" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# See and Spray style saving: spray only where a camera sees weeds, instead of the whole field
field_m2 = 100_000                       # a 10 hectare field
weed_share = 0.15                        # weeds cover 15 percent of it
litres_per_m2 = 0.02
miss_rate = 0.05                         # the model misses 5 percent of weeds

broadcast = field_m2 * litres_per_m2
targeted = field_m2 * weed_share * (1 - miss_rate) * litres_per_m2
print(f"spray everything: {broadcast:,.0f} L")
print(f"spray only detected weeds: {targeted:,.0f} L, saving {1 - targeted / broadcast:.0%}")
print(f"weeds missed: {field_m2 * weed_share * miss_rate:,.0f} m2, which a second pass or later check must catch")
