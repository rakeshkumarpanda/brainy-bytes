# 8.5 Design nearby search and ride hailing
# Program "nearby.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Half a million places in a real Postgres, and one question: what is within 4 km of me? Four ways to find out.
import json
import os
import random

import psycopg

LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz"


def geohash(lat, lon, length=5):
    n = 5 * length
    x, y = int((lon + 180) / 360 * 2 ** (n - n // 2)), int((lat + 90) / 180 * 2 ** (n // 2))
    bits = "".join(a + b for a, b in zip(f"{x:0{n - n // 2}b}", f"{y:0{n // 2}b}" + " ")).strip()
    return "".join(LETTERS[int(bits[i:i + 5], 2)] for i in range(0, n, 5))


db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE place (id int, lat float8, lon float8, cell text)")
random.seed(5)
with db.cursor().copy("COPY place FROM STDIN") as out:
    for i in range(500_000):                                   # spread over about 1,000 km in each direction
        lat, lon = random.uniform(10, 19), random.uniform(74, 83)
        out.write_row((i, lat, lon, geohash(lat, lon)))
db.execute("CREATE INDEX by_lat ON place (lat)")
db.execute("CREATE INDEX by_cell ON place (cell)")
db.execute("CREATE INDEX by_point ON place USING gist (point(lon, lat))")
db.execute("""CREATE FUNCTION km(a float8, b float8, c float8, d float8) RETURNS float8 IMMUTABLE LANGUAGE sql AS
  'SELECT 12742 * asin(sqrt(sin(radians(c - a) / 2) ^ 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ^ 2))'""")
db.execute("VACUUM ANALYZE place")

LAT, LON, R = 12.97, 77.60, 4
dlat = R / 111.2                                               # one degree of latitude is about 111.2 km
dlon = dlat / 0.9744                                           # degrees of longitude are narrower here: cos(12.97)
me = {"lat": LAT, "lon": LON, "a": LAT - dlat, "b": LAT + dlat, "c": LON - dlon, "d": LON + dlon,
      "nine": sorted({geohash(LAT + i * 180 / 2 ** 12, LON + j * 360 / 2 ** 13) for i in (-1, 0, 1) for j in (-1, 0, 1)})}
RING = "km(%(lat)s, %(lon)s, lat, lon) <= 4"
STRIP = "lat BETWEEN %(a)s AND %(b)s"
WAYS = {"every row": RING,
        "a strip by latitude": f"{STRIP} AND {RING}",
        "nine geohash cells": f"cell = ANY(%(nine)s) AND {RING}",
        "a tree of boxes": f"point(lon, lat) <@ box(point(%(c)s, %(a)s), point(%(d)s, %(b)s)) AND {RING}"}


def total(node, field):
    return node.get(field, 0) * node.get("Actual Loops", 1) + sum(total(n, field) for n in node.get("Plans", []))


print("way                    rows looked at    found    pages read")
for name, where in WAYS.items():
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM place WHERE " + where, me).fetchone()[0][0]["Plan"]
    found = db.execute("SELECT count(*) FROM place WHERE " + where, me).fetchone()[0]
    thrown = total(plan, "Rows Removed by Filter")
    print(f"{name:22s} {round(found + thrown):14,}   {found:6}   {plan['Shared Hit Blocks'] + plan['Shared Read Blocks']:11,}")

near = db.execute("SELECT id, km(%(lat)s, %(lon)s, lat, lon) FROM place ORDER BY point(lon, lat) <-> point(%(lon)s, %(lat)s) LIMIT 3", me).fetchall()
print("the three nearest:", ", ".join(f"{d:.2f} km" for _, d in near))
