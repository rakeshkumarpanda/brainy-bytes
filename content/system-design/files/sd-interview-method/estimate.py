# 1.5 The design interview method
# Example "estimate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Parcel tracking: from parcels a day to the numbers that shape the design.
parcels_a_day = 10_000_000
scans_per_parcel = 12
looks_per_parcel = 4
bytes_per_scan = 200
keep_days = 90
copies = 3
DAY = 86_400

scans = parcels_a_day * scans_per_parcel
looks = parcels_a_day * looks_per_parcel
print(f"scans a day         {scans:>12,}")
print(f"writes a second     {scans / DAY:>12,.0f} on average")
print(f"writes in the peak  {scans / 2 / (4 * 3600):>12,.0f} when half of them come in 4 hours")
print(f"reads a second      {looks / DAY:>12,.0f} on average")
print(f"reads in the peak   {looks / DAY * 5:>12,.0f} at five times the average")
print(f"new data a day      {scans * bytes_per_scan / 1e9:>12,.0f} GB")
print(f"data for {keep_days} days    {scans * bytes_per_scan * keep_days / 1e12:>12,.2f} TB, with {copies} copies "
      f"{scans * bytes_per_scan * keep_days * copies / 1e12:,.1f} TB")
