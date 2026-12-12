# 3.1 Set up your RAG lab: pgvector, a local embedding model and starter code
# Example "url" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Read the parts of a PostgreSQL connection string, the way client libraries do
from urllib.parse import urlparse

url = "postgresql://postgres:lab@localhost:5432/rag"
u = urlparse(url)
print("user    :", u.username)
print("password:", "*" * len(u.password))      # never print real passwords
print("host    :", u.hostname)
print("port    :", u.port)
print("database:", u.path.lstrip("/"))
