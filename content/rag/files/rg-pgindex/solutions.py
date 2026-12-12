# 1.2 Building and running pgvector indexes
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Pick the operator class
# Write opclass(col_type, metric). col_type is vector, halfvec or sparsevec. metric is l2, inner,
# cosine or l1. Return the pgvector operator class, for example vector_cosine_ops or halfvec_ip_ops.
# Inner product uses the short name ip.
# Why it works: bit columns use bit_hamming_ops and bit_jaccard_ops instead.

def opclass(col_type, metric):
    short = {"l2": "l2", "inner": "ip", "cosine": "cosine", "l1": "l1"}[metric]
    return f"{col_type}_{short}_ops"


# ================================================================== task 2: Can this query use the index?
# Write uses_index(order_by, has_limit, index_op). Return True only when has_limit is True and
# order_by is exactly "embedding " + index_op + " :q" (ascending, no expression, no DESC).
# Why it works: A toy version of the planner rule from the pgvector guide.

def uses_index(order_by, has_limit, index_op):
    return has_limit and order_by.strip() == f"embedding {index_op} :q"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick the operator class", [('opclass("vector", "cosine")', 'vector_cosine_ops'), ('opclass("halfvec", "inner")', 'halfvec_ip_ops'), ('opclass("sparsevec", "l2")', 'sparsevec_l2_ops')]))
    results.append(check("Task 2: Can this query use the index?", [('uses_index("embedding <=> :q", True, "<=>")', True), ('uses_index("1 - (embedding <=> :q) DESC", True, "<=>")', False), ('uses_index("embedding <=> :q", False, "<=>")', False), ('uses_index("embedding <-> :q", True, "<=>")', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
