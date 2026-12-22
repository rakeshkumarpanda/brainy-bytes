# 3.3 System design for FDEs
# Example "sizing" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Back of the envelope: from people to requests per second, tokens per minute and workers
staff = 2000            # people who could use the assistant (a made up insurer)
active_share = 0.40     # share who use it on a normal day
asks_per_day = 12       # questions each active user asks
busy_hours = 8          # the working day
peak_factor = 3         # the busiest minute is about 3 times the day's average
tokens_per_ask = 2500   # prompt plus retrieved text plus answer
seconds_per_ask = 4     # how long one request holds a worker

daily = staff * active_share * asks_per_day
avg_rps = daily / (busy_hours * 3600)
peak_rps = avg_rps * peak_factor
peak_tpm = peak_rps * 60 * tokens_per_ask
in_flight = peak_rps * seconds_per_ask          # Little's law: L = lambda x W

print(f"requests a day      {daily:,.0f}")
print(f"average per second  {avg_rps:.2f}")
print(f"peak per second     {peak_rps:.2f}")
print(f"peak tokens/minute  {peak_tpm:,.0f}")
print(f"in flight at peak   {in_flight:.1f} -> plan for {int(in_flight) + 1} concurrent slots")
