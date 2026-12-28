# 8.5 Design nearby search and ride hailing
# Example "geohash" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# From two numbers to one short word: the geohash of a place, and the edge where the trick fails.
LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz"          # 32 letters, so each one stands for 5 bits


def geohash(lat, lon, length=6):
    bits = length * 5 // 2                             # half of the bits for each direction
    x = int((lon + 180) / 360 * 2 ** bits)             # which column of the world, counted from the west
    y = int((lat + 90) / 180 * 2 ** bits)              # which row, counted from the south
    mixed = "".join(a + b for a, b in zip(f"{x:0{bits}b}", f"{y:0{bits}b}"))
    return "".join(LETTERS[int(mixed[i:i + 5], 2)] for i in range(0, len(mixed), 5))


cafe = (12.9712, 77.6050)
places = {"bank, 60 m away": (12.9716, 77.6054), "park, 3 km away": (12.9760, 77.5790), "Mysuru, 130 km away": (12.2958, 76.6394)}
print("cafe".ljust(22), geohash(*cafe))
for name, spot in places.items():
    print(name.ljust(22), geohash(*spot))

print("two doors of one shop", geohash(12.9712, 77.60741), geohash(12.9712, 77.60743))
