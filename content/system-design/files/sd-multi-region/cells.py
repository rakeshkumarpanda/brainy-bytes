# 7.5 Several regions and disaster recovery
# Program "cells.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A bad release and a poisonous customer, with one big system and with ten cells.
import hashlib

customers = [f"shop-{i}" for i in range(1, 5001)]

def cell_of(name, cells):
    number = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    return number % cells

for cells in (1, 10, 50):
    size = [0] * cells
    for name in customers:
        size[cell_of(name, cells)] += 1
    hit = cell_of("shop-777", cells)
    print(f"{cells:2d} cells: smallest {min(size):4d}, largest {max(size):4d} customers")
    print(f"          shop-777 is poisonous and takes down {size[hit]:4d} of 5000 = {size[hit] / 5000:.1%}")
