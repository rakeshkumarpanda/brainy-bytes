# 8.7 Design payments, a wallet and a stock exchange
# Example "book" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A small stock exchange: best price first, and at the same price whoever came first.
import heapq

buys, sells, number = [], [], 0                          # two heaps, the best offer is always on top


def order(side, who, price, shares):
    global number
    number += 1                                          # the place in the line
    mine, other = (buys, sells) if side == "buy" else (sells, buys)
    while shares and other:
        key, nr, name, left = other[0]
        best = abs(key)
        if (price < best) if side == "buy" else (price > best):
            break                                        # the prices do not meet
        n = min(shares, left)
        print(f"   trade: {n} shares at {best} between {who} and {name}")
        shares -= n
        heapq.heappop(other)
        if left > n:
            heapq.heappush(other, (key, nr, name, left - n))
    if shares:
        heapq.heappush(mine, (-price if side == "buy" else price, number, who, shares))


for line in ["sell Asha 101 50", "sell Bela 100 30", "sell Chen 100 40", "buy Dev 99 20", "buy Esha 101 90", "sell Fay 98 30"]:
    side, who, price, shares = line.split()
    print(line)
    order(side, who, int(price), int(shares))
print("left to buy: ", [(w, -k, s) for k, _, w, s in sorted(buys)])
print("left to sell:", [(w, k, s) for k, _, w, s in sorted(sells)])
