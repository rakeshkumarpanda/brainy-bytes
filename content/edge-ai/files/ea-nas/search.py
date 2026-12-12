# 2.2 Neural architecture search: finding fast designs for each device
# Example "search" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A small evolutionary search with the MnasNet reward: accuracy x (latency / target) ^ w
import math, random

random.seed(3)
lut = {(16, 3): 0.21, (16, 5): 0.34, (24, 3): 0.30, (24, 5): 0.52, (32, 3): 0.41, (32, 5): 0.70}
choices = [(d, w, k) for d in (1, 2, 3) for w in (16, 24, 32) for k in (3, 5)]

def latency(a): return sum(d * lut[(w, k)] for d, w, k in a)
def accuracy(a):          # a made up stand in for "train and test it": bigger and wider helps, with diminishing returns
    cap = sum(d * w * (1.3 if k == 5 else 1.0) for d, w, k in a)
    return 0.60 + 0.20 * (1 - math.exp(-cap / 120))
def reward(a, target=2.5, w=-0.07):
    return accuracy(a) * (latency(a) / target) ** w

pop = [[random.choice(choices) for _ in range(3)] for _ in range(8)]
for gen in range(6):
    pop.sort(key=reward, reverse=True)
    best = pop[0]
    print(f"gen {gen}: best {best}  acc {accuracy(best):.3f}  {latency(best):.2f} ms  reward {reward(best):.4f}")
    children = []
    for p in pop[:4]:
        c = list(p)
        c[random.randrange(3)] = random.choice(choices)    # mutate one stage
        children.append(c)
    pop = pop[:4] + children
