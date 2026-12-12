# 1.1 pgvector: vectors inside PostgreSQL
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: pgvector value sizes
# Write pg_size(kind, dims, nonzero=0) returning the bytes for one value: vector 4×dims+8, halfvec
# 2×dims+8, bit dims//8+8, sparsevec 8×nonzero+16.
# Hint: One if per type.

def pg_size(kind, dims, nonzero=0):
    # your code here
    pass


# ================================================================== task 2: Write the sparsevec format
# Write to_sparse(values) that returns the pgvector sparsevec text: non zero entries as index:value
# with indexes from 1, joined by commas, inside braces, then a slash and the length. Format values
# with f"{v:g}".
# Hint: enumerate(values, start=1) gives SQL style positions.

def to_sparse(values):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: pgvector value sizes", [('pg_size("vector", 768)', 3080), ('pg_size("halfvec", 1024)', 2056), ('pg_size("bit", 1024)', 136), ('pg_size("sparsevec", 30000, 50)', 416)]))
    results.append(check("Task 2: Write the sparsevec format", [('to_sparse([1, 0, 2, 0, 3])', '{1:1,3:2,5:3}/5'), ('to_sparse([0, 0])', '{}/2'), ('to_sparse([0, 0.5])', '{2:0.5}/2')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
