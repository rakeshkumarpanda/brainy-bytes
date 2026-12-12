# 2.3 Careers and revision
# Example "plan" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A study plan: spread the six parts of this subject over the weeks you have
parts = [("Foundations", 5), ("Inside vector search", 6), ("pgvector and vector databases", 6),
         ("Hybrid search and ranking", 5), ("Building RAG systems", 5), ("Production and careers", 6)]
hours_per_chapter = 2          # reading, animations, labs and exercises, a guide only
hours_per_week = 6

week, left = 1, hours_per_week
for name, chapters in parts:
    need = chapters * hours_per_chapter
    start = week
    while need > 0:
        used = min(need, left)
        need -= used
        left -= used
        if left == 0:
            week, left = week + 1, hours_per_week
    end = week if left < hours_per_week else week - 1
    print(f"weeks {start:2}-{end:2}  {name}")
print(f"about {sum(c for _, c in parts) * hours_per_chapter} hours in total")
