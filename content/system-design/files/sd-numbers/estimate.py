# 1.3 Latency numbers, percentiles and estimation
# Example "estimate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Back of the envelope for a photo sharing app. Round hard, write every input next to the answer.
dau = 50_000_000            # daily active users
uploads_each = 2            # photos uploaded per user per day
views_per_upload = 20       # each photo is viewed this many times
photo_kb = 200              # average stored size
peak = 3                    # the busiest hour is about 3 times the average
years = 5
copies = 3                  # stored three times for safety

uploads_day = dau * uploads_each
write_qps = uploads_day / 86_400
read_qps = write_qps * views_per_upload
storage_year = uploads_day * photo_kb * 1_000 * 365 * copies
egress = read_qps * peak * photo_kb * 1_000

print(f"uploads a day      {uploads_day:,.0f}")
print(f"writes per second  {write_qps:,.0f} average, {write_qps * peak:,.0f} at peak")
print(f"reads per second   {read_qps:,.0f} average, {read_qps * peak:,.0f} at peak")
print(f"storage a year     {storage_year / 1e15:.1f} PB with {copies} copies")
print(f"storage in {years} years {storage_year * years / 1e15:.0f} PB")
print(f"peak egress        {egress * 8 / 1e9:.0f} Gbit/s")
