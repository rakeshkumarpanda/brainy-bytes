# 2.2 Configure JMeter: properties, variables, logs and plugins
# Example "save" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Results file settings live in jmeter.save.saveservice.* properties.
# Count how big a results file gets: about 100 bytes per CSV row, much more if response data is saved.
samples = 200 * 60 * 30          # 200 requests per second for 30 minutes
row_csv = 100                    # bytes, default CSV columns
row_xml_with_data = 5_000        # bytes, XML with the response body
print(f"samples: {samples:,}")
print(f"CSV        : {samples * row_csv / 1e6:,.0f} MB")
print(f"XML + data : {samples * row_xml_with_data / 1e9:,.1f} GB")
