# 2.3 Filtered search: nearest, but only these
# Example "expect" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How many rows survive a post filter on average? ef x selectivity
for selectivity in [0.5, 0.1, 0.02, 0.005]:
    for ef in [40, 200]:
        expected = ef * selectivity
        print(f"filter keeps {selectivity:6.1%} of rows, ef {ef:3d}: about {expected:5.1f} rows survive")
